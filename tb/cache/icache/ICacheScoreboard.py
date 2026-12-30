from pyuvm import ConfigDB, uvm_scoreboard, uvm_tlm_analysis_fifo
from enum import Enum, auto

from CacheModel import Cache

from AxiLoadBurst import AxiLoadBurst
from CacheResetEvent import CacheResetEvent
from CacheInvalidateEvent import CacheInvalidateEvent
from CacheResponseTransaction import CacheResponseTransaction, StatusEnum
from ICacheResultTransaction import CmdOutcome

class ErrorType(Enum):
    MISMATCH = auto()
    PROTOCOL = auto()

class ICacheScoreboard(uvm_scoreboard):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.model = None

        self.numcmds = 0
        self.errors = {ErrorType.MISMATCH: 0, ErrorType.PROTOCOL: 0}
        self.max_errors = 25

    def build_phase(self):
        super().build_phase()

        self.cmd_fifo = uvm_tlm_analysis_fifo("cmd_fifo", self)
        self.burst_fifo = uvm_tlm_analysis_fifo("burst_fifo", self)
        self.res_fifo = uvm_tlm_analysis_fifo("res_fifo", self)

        self.cmd_export = self.cmd_fifo.analysis_export
        self.burst_export = self.burst_fifo.analysis_export
        self.res_export = self.res_fifo.analysis_export

        model_mem = ConfigDB().get(self, "", "model_mem", default=None)

        if model_mem is None:
            raise RuntimeError("SCOREBOARD: failed to get model_mem")

        self.model = Cache(bytesperentry=8, numways=8, numsets=64, addrlen=64, taglen=52, mem=model_mem)

    async def run_phase(self):
        while True:
            res = await self.res_fifo.get()

            if isinstance(res, CacheResetEvent):
                self.handle_reset(res)
                continue

            if isinstance(res, CacheInvalidateEvent):
                self.handle_invalidate(res)
                continue

            cmd_exists, cmd = self.cmd_fifo.try_get()
            if not cmd_exists:
                raise RuntimeError(f"SCOREBOARD CRITICAL: ICacheResultTransaction without ICacheCommandTransaction")

            if res.pcF is not None and res.pcF != cmd.pc:
                self.logger.error("\n".join([
                    f"SCOREBOARD ERROR: pcF_o not matching ICacheCommandTransaction pc",
                    f"pcF_o={res.pcF}, "
                    f"ICacheCommandTransaction pc={cmd.pc}"
                ]))
                self.errors[ErrorType.MISMATCH] += 1

            axibursts, invalidbursts = self.handle_bursts(res.cmd_start, res.cmd_end)
            if invalidbursts:
                self.errors[ErrorType.PROTOCOL] += 1
                msg = [
                    "SCOREBOARD ERROR: axiburst not associated with command",
                    f"cmd={cmd}",
                    f"cmd_window: ({res.cmd_start} {res.cmd_end})"
                ]
                for burstnum, burst in enumerate(invalidbursts):
                    msg.append(f"invalidburst {burstnum}: {burst}")
                self.logger.error("\n".join(msg))

            match(res.outcome):
                case CmdOutcome.COMPLETED:
                    self.check_fetch(cmd, res, axibursts)
                case CmdOutcome.STOPPED:
                    self.check_stopped(cmd, res, axibursts)
                case CmdOutcome.FLUSHED:
                    self.check_flush(cmd, res, axibursts)
                case CmdOutcome.INVALIDATE:
                    self.check_invalidate(cmd, res, axibursts)
                case CmdOutcome.RESET:
                    self.check_reset(cmd, res, axibursts)
                case _:
                    raise RuntimeError("SCOREBOARD CRITICAL: invalid CmdOutcome")

            self.numcmds += 1

            numerrors = sum(self.errors.values())
            if numerrors >= self.max_errors:
                self.logger.error("\n".join([
                    f"END SCOREBOARD: reached max_errors ({self.max_errors}) after {self.numcmds} commands",
                    f"PROTOCOL ERRORS: {self.errors[ErrorType.PROTOCOL]}",
                    f"MISMATCH ERRORS: {self.errors[ErrorType.MISMATCH]}"
                ]))
                raise RuntimeError(f"END SCOREBOARD: reached max_errors ({self.max_errors})")

    def check_phase(self):
        super().check_phase()

        fail = False
        causes = []

        if self.numcmds == 0:
            self.logger.error(f"SCOREBOARD ERROR: no commands checked by scoreboard")
            fail = True
            causes.append("No commands checked")

        if not self.cmd_fifo.is_empty():
            fail = True
            causes.append(f"{self.cmd_fifo.used()} items remaining in cmd_fifo")

            msg = [f"SCOREBOARD ERROR: cmd_fifo has {self.cmd_fifo.used()} items remaining"]
            for cmdnum in range(self.cmd_fifo.used()):
                _, cmd = self.cmd_fifo.try_get()
                msg.append(f"cmd {cmdnum}: {cmd}")

            self.logger.error("\n".join(msg))

        if not self.res_fifo.is_empty():
            fail = True
            causes.append(f"{self.res_fifo.used()} items remaining in res_fifo")

            msg = [f"SCOREBOARD ERROR: res_fifo has {self.res_fifo.used()} items remaining"]
            for resnum in range(self.res_fifo.used()):
                _, res = self.res_fifo.try_get()
                msg.append(f"res {resnum}: {res}")

            self.logger.error("\n".join(msg))

        if not self.burst_fifo.is_empty():
            fail = True
            causes.append(f"{self.burst_fifo.used()} item remaining in burst_fifo")

            msg = [f"SCOREBOARD ERROR: burst_fifo has {self.burst_fifo.used()} items remaining"]
            for burstnum in range(self.burst_fifo.used()):
                _, burst = self.burst_fifo.try_get()
                msg.append(f"burst {burstnum}: {burst}")

            self.logger.error("\n".join(msg))

        numerrors = sum(self.errors.values())
        if numerrors > 0:
            self.logger.error("\n".join([
                f"SCOREBOARD ERROR: test finished with {numerrors} error(s):",
                f"PROTOCOL ERRORS: {self.errors[ErrorType.PROTOCOL]}",
                f"MISMATCH ERRORS: {self.errors[ErrorType.MISMATCH]}"
            ]))
            fail = True
            causes.append(f"{numerrors} errors found in {self.numcmds} test commands")

        self.logger.info(f"SCOREBOARD SUMMARY: ran {self.numcmds} test commands with {numerrors} error(s)")
        assert not fail, f"ICache Testbench failed: {', '.join(causes)}"

    def handle_reset(self, reset):
        """
        Update model for reset with no active commands
        """
        _, invalidbursts = self.handle_bursts(None, reset.reset_time)

        if invalidbursts:
            msg = [f"SCOREBOARD ERROR: invalid axiburst found at reset ({reset.reset_time})"]
            for burstnum, burst in enumerate(invalidbursts):
                msg.append(f"invalidburst {burstnum}: {burst}")

            self.logger.error("\n".join(msg))
            self.errors[ErrorType.PROTOCOL] += 1

        self.model.clear_pLRU()
        self.model.invalidate()

    def handle_invalidate(self, invalidate):
        """
        Update model for invalidate with no active commands
        """
        _, invalidbursts = self.handle_bursts(None, invalidate.invalidate_time)

        if invalidbursts:
            msg = [f"SCOREBOARD ERROR: invalid axiburst found at invalidate ({invalidate.invalidate_time})"]
            for burstnum, burst in enumerate(invalidbursts):
                msg.append(f"invalidburst {burstnum}: {burst}")

            self.logger.error("\n".join(msg))
            self.errors[ErrorType.PROTOCOL] += 1

        self.model.invalidate()

    def check_fetch(self, cmd, res, axibursts):
        """
        Check RTL against model for completed instruction fetch
        """
        rtl_response = self.build_response(res, axibursts)
        model_response = self.model.cacheaccess(cmd.pc)

        #extract correct 32 instruction bits from 64 bit cacheaccess
        if cmd.pc & 0x4:
            model_response.loaddata >>= 32
        model_response.loaddata &= 0xFFFF_FFFF

        if rtl_response is None:
            msg = ["SCOREBOARD ERROR: invalid axibursts for COMPLETED fetch", f"cmd={cmd}"]
            for axiburstnum, axiburst in enumerate(axibursts):
                msg.append(f"axiburst {axiburstnum}: {axiburst}")

            self.logger.error("\n".join(msg))
            self.errors[ErrorType.PROTOCOL] += 1
            return

        if rtl_response != model_response:
            self.errors[ErrorType.MISMATCH] += 1
            self.logger.error("\n".join([
                "SCOREBOARD ERROR: COMPLETED fetch mismatch",
                f"cmd={cmd}",
                f"rtl_response:\n{rtl_response}",
                f"model_response:\n{model_response}"
            ]))
            return

    def check_stopped(self, cmd, res, axibursts):
        """
        Check RTL against model for stopped instruction fetch
        """
        if axibursts:
            msg = ["SCOREBOARD ERROR: axibursts observed for STOPPED fetch", f"cmd={cmd}"]
            for axiburstnum, axiburst in enumerate(axibursts):
                msg.append(f"axiburst {axiburstnum}: {axiburst}")
            self.logger.error("\n".join(msg))
            self.errors[ErrorType.PROTOCOL] += 1
            return

        if res.instr is not None:
            self.logger.error("\n".join([
                "SCOREBOARD ERROR: instr observed for STOPPED fetch",
                f"cmd={cmd}",
                f"res={res}"
            ]))
            self.errors[ErrorType.PROTOCOL] += 1
            return

    def check_killed(self, cmd, res, axibursts):
        """
        Common checks for killed (FLUSHED, INVALIDATE, RESET) fetches
        1. any AXI Transactions are legal
        2. ICacheResultTransaction instr field is None
        3. if AxiLoadTransaction completes, it matches model cacheaccess with access_killed=True
        """
        rtl_response = self.build_response(res, axibursts)
        
        if rtl_response is None:
            msg = ["SCOREBOARD ERROR: invalid axibursts for {res.outcome.name} fetch", f"cmd={cmd}"]
            for axiburstnum, axiburst in enumerate(axibursts):
                msg.append(f"axiburst {axiburstnum}: {axiburst}")
            self.logger.error("\n".join(msg))
            self.errors[ErrorType.PROTOCOL] += 1
            return
        
        if res.instr is not None:
            self.logger.error("\n".join([
                "SCOREBOARD ERROR: instr observed for {res.outcome.name} fetch",
                f"cmd={cmd}",
                f"res={res}"
            ]))
            self.errors[ErrorType.PROTOCOL] += 1
        
        if rtl_response.accesstype == StatusEnum.R:
            model_response = self.model.cacheaccess(cmd.pc, access_killed=True)
        
            if rtl_response != model_response:
                self.logger.error("\n".join([
                    "SCOREBOARD ERROR: {res.outcome.name} fetch mismatch",
                    f"cmd={cmd}",
                    f"rtl_response:\n{rtl_response}",
                    f"model_response:\n{model_response}"
                ]))
                self.errors[ErrorType.MISMATCH] += 1
                return
        return

    def check_flush(self, cmd, res, axibursts):
        """
        Check RTL against model for flushed instruction fetch
        """
        self.check_killed(cmd, res, axibursts)

    def check_invalidate(self, cmd, res, axibursts):
        """
        Check RTL against model for invalidated instruction fetch
        """
        self.check_killed(cmd, res, axibursts)
        self.model.invalidate()

    def check_reset(self, cmd, res, axibursts):
        """
        Check RTL against model for reset instruction fetch
        """
        self.check_killed(cmd, res, axibursts)

        self.model.invalidate()
        self.model.clear_pLRU()

    def build_response(self, res, axibursts) -> CacheResponseTransaction | None:
        """
        Build CacheResponseTransaction based on RTL activity to compare with model
        """
        response = CacheResponseTransaction.create("response")
        response.loaddata = res.instr

        if len(axibursts) == 0:
            response.accesstype = StatusEnum.H
            return response

        elif len(axibursts) == 1 and isinstance(axibursts[0], AxiLoadBurst):
            response.accesstype = StatusEnum.R
            response.refilladdr = axibursts[0].araddr
            return response

        else:
            return None

    def handle_bursts(self, cmd_start, cmd_end) -> tuple[list[AxiLoadBurst], list[AxiLoadBurst]]:
        """
        Returns a tuple of (list of Load bursts associated wtih a command, list of invalid bursts)
        For Instruction Fetches, return (bursts associated with command, invalid bursts)
        For ResetEvents, InvalidateEvents, cmd_start=None, ([], all bursts are invalid)
        """
        cmdbursts = []
        invalidbursts = []

        while True:
            burst_exists, burst = self.burst_fifo.try_peek()
            if not burst_exists or burst.burst_end > cmd_end:
                break

            _, burst = self.burst_fifo.try_get()
            if cmd_start is None or burst.burst_start < cmd_start:
                invalidbursts.append(burst)

            else:
                cmdbursts.append(burst)

        return cmdbursts, invalidbursts