import copy
from pyuvm import ConfigDB, uvm_scoreboard, uvm_tlm_analysis_fifo
from enum import Enum, auto

from CacheModel import Cache

from AxiLoadBurst import AxiLoadBurst
from AxiStoreBurst import AxiStoreBurst
from DCacheResetEvent import DCacheResetEvent
from DCacheCommandTransaction import CacheOp
from DCacheResponseTransaction import DCacheResponseTransaction, StatusEnum
from DCacheResultTransaction import CmdOutcome

class ErrorType(Enum):
    MISMATCH = auto()
    PROTOCOL = auto()

class DCacheScoreboard(uvm_scoreboard):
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
            raise RuntimeError("SCOREBOARD: Failed to get model_mem")

        self.model = Cache(bytesperentry=8, numways=8, numsets=64, addrlen=64, taglen=52, mem=model_mem)

    async def run_phase(self):
        while True:
            res = await self.res_fifo.get()

            if isinstance(res, DCacheResetEvent):
                self.handle_reset(res)
                continue

            cmd_exists, cmd = self.cmd_fifo.try_get()
            if not cmd_exists:
                raise RuntimeError(f"SCOREBOARD CRITICAL: DCacheResultTransaction without DCacheCommandTransaction")

            axibursts, invalidbursts = self.handle_bursts(res.cmd_start, res.cmd_end)
            if invalidbursts:
                self.errors[ErrorType.PROTOCOL] += 1
                msg = [
                    "SCOREBOARD ERROR: axiburst not associated with command",
                    f"cmd={cmd}",
                    f"cmd window: ({res.cmd_start} {res.cmd_end})"
                ]
                for burstnum, burst in enumerate(invalidbursts):
                    msg.append(f"invalidburst {burstnum}: {burst}")
                self.logger.error("\n".join(msg))

            match (cmd.op, res.outcome):
                case (CacheOp.CLEAN, CmdOutcome.COMPLETED):
                    self.check_clean(cmd, res, axibursts)
                case (CacheOp.LOAD | CacheOp.STORE, CmdOutcome.COMPLETED):
                    self.check_loadstore(cmd, res, axibursts)
                case (CacheOp.LOAD | CacheOp.STORE, CmdOutcome.STOPPED):
                    self.check_stopped(cmd, res, axibursts)
                case (CacheOp.CLEAN, CmdOutcome.RESET):
                    self.check_clean_reset(cmd, res, axibursts)
                case (CacheOp.LOAD | CacheOp.STORE, CmdOutcome.RESET):
                    self.check_loadstore_reset(cmd, res, axibursts)
                case _:
                    raise RuntimeError("SCOREBOARD CRITICAL: invalid CacheOp-CmdOutcome pair")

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
            causes.append(f"{self.burst_fifo.used()} items remaining in burst_fifo")
            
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

        self.logger.info(f"SCOREBOARD SUMMARY: ran {self.numcmds} test commands with {numerrors} errors")
        assert not fail, f"DCache Testbench Failed: {', '.join(causes)}"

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


    def check_clean(self, cmd, res, axibursts):
        """
        Check RTL against model for completed clean command
        """
        rtl_loadbursts = [b for b in axibursts if isinstance(b, AxiLoadBurst)]
        rtl_storebursts = [(b.awaddr, list(b.wdata)) for b in axibursts if isinstance(b, AxiStoreBurst)]

        model_storebursts = self.model.clean()

        if res.loaddata is not None:
            self.logger.error("\n".join([
                f"SCOREBOARD ERROR: CLEAN CacheOp producing loaddata", 
                f"cmd={cmd}",
                f"res={res}"
            ]))
            self.errors[ErrorType.PROTOCOL] += 1
            return
        
        if rtl_loadbursts:
            msg = [f"SCOREBOARD ERROR: CLEAN Cacheop producing AxiLoadBursts", f"cmd={cmd}"]
            for numburst, burst in enumerate(rtl_loadbursts):
                msg.append(f"axiburst {numburst}: {burst}")
            self.logger.error("\n".join(msg))
            self.errors[ErrorType.PROTOCOL] += 1
            return

        if rtl_storebursts != model_storebursts:
            msg = ["SCOREBOARD ERROR: Clean CacheOp mismatch", f"rtl_storebursts: {len(rtl_storebursts)}, model_storebursts: {len(model_storebursts)}\n"]
            for numburst, (rtl_burst, model_burst) in enumerate(zip(rtl_storebursts, model_storebursts)):
                if rtl_burst != model_burst:
                    rtl_waddr, rtl_wdata = rtl_burst
                    model_waddr, model_wdata = model_burst
                    msg.append(f"Writeback {numburst}:")
                    msg.append(f"rtl_burst: waddr=0x{rtl_waddr:016x}, wdata={[f'0x{w:016x}' for w in rtl_wdata]}")
                    msg.append(f"model_burst: waddr=0x{model_waddr:016x}, wdata={[f'0x{w:016x}' for w in model_wdata]}")
            self.logger.error("\n".join(msg))
            self.errors[ErrorType.MISMATCH] += 1
            return

        return

    def check_loadstore(self, cmd, res, axibursts):
        """
        Check RTL against model for completed load/store command
        """
        rtl_response = self.build_response(res, axibursts)
        model_response = self.model.cacheaccess(cmd.addr, cmd.data, cmd.op == CacheOp.STORE, cmd.mask)

        if rtl_response is None:
            msg = ["SCOREBOARD ERROR: invalid axibursts for LOAD/STORE", f"cmd={cmd}"]
            for axiburstnum, axiburst in enumerate(axibursts):
                msg.append(f"axiburst {axiburstnum}: {axiburst}")

            self.logger.error("\n".join(msg))
            self.errors[ErrorType.PROTOCOL] += 1
            return

        if rtl_response != model_response:
            self.errors[ErrorType.MISMATCH] += 1
            self.logger.error("\n".join([
                "SCOREBOARD ERROR: LOAD/STORE CacheOp mismatch",
                f"cmd={cmd}",
                f"rtl_response:\n{rtl_response}",
                f"model_response:\n{model_response}"
            ]))
        return 
    
    def check_stopped(self, cmd, res, axibursts):
        """
        Check RTL against model for stopped load/store command
        """
        if axibursts:
            msg = ["SCOREBOARD ERROR: axibursts observed for stopped LOAD/STORE", f"cmd={cmd}"]
            for axiburstnum, axiburst in enumerate(axibursts):
                msg.append(f"axiburst {axiburstnum}: {axiburst}")
            self.logger.error("\n".join(msg))
            self.errors[ErrorType.PROTOCOL] += 1
            return

        if res.loaddata is not None:
            self.logger.error("\n".join([
                "SCOREBOARD ERROR: loaddata observed for stopped LOAD/STORE",
                f"cmd={cmd}",
                f"res={res}"
            ]))
            self.errors[ErrorType.PROTOCOL] += 1
            return

        return

    def check_clean_reset(self, cmd, res, axibursts):
        """
        Check RTL against model for reset during clean command
        """
        rtl_loadbursts = [b for b in axibursts if isinstance(b, AxiLoadBurst)]
        rtl_storebursts = [(b.awaddr, list(b.wdata)) for b in axibursts if isinstance(b, AxiStoreBurst)]
        num_storebursts = len(rtl_storebursts)
        
        model_storebursts = copy.deepcopy(self.model).clean()

        self.model.clear_pLRU()
        self.model.invalidate()

        if res.loaddata is not None:
            self.logger.error("\n".join([
                "SCOREBOARD ERROR: Reset CLEAN CacheOp producing loaddata.", 
                f"cmd={cmd}",
                f"loaddata={res.loaddata}"
            ]))
            self.errors[ErrorType.PROTOCOL] += 1


        if rtl_loadbursts:
            msg = ["SCOREBOARD ERROR: Reset CLEAN CacheOp producing AxiLoadBursts"]
            for loadburstnum, loadburst in enumerate(rtl_loadbursts):
                msg.append(f"AxiLoadBurst {loadburstnum}: {loadburst}")

            self.logger.error("\n".join(msg))
            self.errors[ErrorType.PROTOCOL] += 1
            return

        else:
            if rtl_storebursts != model_storebursts[:num_storebursts]:
                msg = ["SCOREBOARD ERROR: Reset CLEAN CacheOp mismatch", f"rtl_storebursts: {len(rtl_storebursts)}, model_storebursts: {len(model_storebursts)}"]

                for numburst, rtl_burst in enumerate(rtl_storebursts):
                    model_burst = model_storebursts[numburst] if numburst < len(model_storebursts) else None
                    if rtl_burst != model_burst:
                        rtl_waddr, rtl_wdata = rtl_burst
                        msg.append(f"rtl_burst: waddr=0x{rtl_waddr:016x}, wdata={[f'0x{w:016x}' for w in rtl_wdata]}")
                        if model_burst is None:
                            msg.append("model_burst: None")
                        else:
                            model_waddr, model_wdata = model_burst
                            msg.append(f"model_burst: waddr=0x{model_waddr:016x}, wdata={[f'0x{w:016x}' for w in model_wdata]}")
                self.logger.error("\n".join(msg))
                self.errors[ErrorType.MISMATCH] += 1
                        
            else:
                for baseaddr, linedata in rtl_storebursts:
                    for beatnum, beat in enumerate(linedata):
                        self.model.mem[baseaddr + beatnum*self.model.bytesperentry] = beat                

    def check_loadstore_reset(self, cmd, res, axibursts):
        """
        Check RTL against model for reset during load/store command
        """
        rtl_storebursts = [b for b in axibursts if isinstance(b, AxiStoreBurst)]

        rtl_response = self.build_response(res, axibursts, interrupted=True)
        model_response = copy.deepcopy(self.model).cacheaccess(cmd.addr, cmd.data, cmd.op == CacheOp.STORE, cmd.mask)

        if rtl_response is None:
            msg = ["SCOREBOARD ERROR: invalid axibursts for Reset LOAD/STORE", f"cmd={cmd}"]
            for burstnum, burst in enumerate(axibursts):
                msg.append(f"burst {burstnum}: {burst}")
            self.logger.error("\n".join(msg))
            self.errors[ErrorType.PROTOCOL] += 1

        else:            
            if rtl_response.refilladdr is not None:
                if model_response.accesstype == StatusEnum.H:
                    self.logger.error("\n".join([
                        "SCOREBOARD ERROR: AxiLoadBurst refill for expected hit",
                        f"cmd={cmd}",
                        f"rtl_response=\n{rtl_response}",
                        f"model_response=\n{model_response}"
                    ]))
                    self.errors[ErrorType.MISMATCH] += 1   

                elif model_response.accesstype == StatusEnum.D and not rtl_storebursts:
                    self.logger.error("\n".join([
                        "SCOREBOARD ERROR: missing writeback AxiStoreBurst",
                        f"cmd={cmd}",
                        f"rtl_response=\n{rtl_response}",
                        f"model_response=\n{model_response}"
                    ]))
                    self.errors[ErrorType.MISMATCH] += 1        

                elif rtl_response.refilladdr != model_response.refilladdr:
                    self.logger.error("\n".join([
                        "SCOREBOARD ERROR: AxiLoadBurst refill mismatch",
                        f"cmd={cmd}",
                        f"rtl_response=\n{rtl_response}",
                        f"model_response=\n{model_response}"
                    ]))
                    self.errors[ErrorType.MISMATCH] += 1     

            if rtl_response.writebackaddr is not None:
                if model_response.accesstype != StatusEnum.D:
                    self.logger.error("\n".join([
                        "SCOREBOARD ERROR: unexpected AxiStoreBurst writeback",
                        f"cmd={cmd}",
                        f"rtl_response=\n{rtl_response}",
                        f"model_response=\n{model_response}"
                    ]))
                    self.errors[ErrorType.MISMATCH] += 1

                elif rtl_response.writebackaddr != model_response.writebackaddr or rtl_response.writebackdata != model_response.writebackdata:
                    self.logger.error("\n".join([
                        "SCOREBOARD ERROR: AxiStoreBurst writeback mismatch",
                        f"cmd={cmd}",
                        f"rtl_response=\n{rtl_response}",
                        f"model_response=\n{model_response}"
                    ]))
                    self.errors[ErrorType.MISMATCH] += 1

                else:
                    for beatnum, beat in enumerate(rtl_response.writebackdata):
                        self.model.mem[rtl_response.writebackaddr + beatnum*self.model.bytesperentry] = beat

            if res.loaddata is not None:
                if cmd.op != CacheOp.LOAD:
                    self.logger.error("\n".join([
                        "SCOREBOARD ERROR: STORE CacheOp producing loaddata",
                        f"cmd={cmd}",
                        f"rtl_response=\n{rtl_response}",
                        f"model_response=\n{model_response}"
                    ]))
                    self.errors[ErrorType.PROTOCOL] += 1
            
                elif res.loaddata != model_response.loaddata:
                    self.logger.error("\n".join([
                        "SCOREBOARD ERROR: LOAD/STORE CacheOp mismatch",
                        f"cmd={cmd}",
                        f"rtl_response=\n{rtl_response}",
                        f"model_response=\n{model_response}"
                    ]))
                    self.errors[ErrorType.MISMATCH] += 1

        self.model.clear_pLRU()
        self.model.invalidate()
        return

    def build_response(self, res, axibursts, interrupted=False) -> DCacheResponseTransaction | None:
        """
        Build DCacheResponseTransaction based on RTL activity to compare with model
        """
        response = DCacheResponseTransaction.create("response")
        response.loaddata = res.loaddata

        if len(axibursts) == 0:
            response.accesstype = StatusEnum.H
            return response

        elif len(axibursts) == 1 and isinstance(axibursts[0], AxiLoadBurst):
            response.accesstype = StatusEnum.R
            response.refilladdr = axibursts[0].araddr
            return response

        elif len(axibursts) == 1 and isinstance(axibursts[0], AxiStoreBurst) and interrupted:
            response.accesstype = StatusEnum.D
            response.refilladdr = None
            response.writebackaddr = axibursts[0].awaddr
            response.writebackdata = list(axibursts[0].wdata)
            return response

        elif len(axibursts) == 2 and isinstance(axibursts[0], AxiStoreBurst) and isinstance(axibursts[1], AxiLoadBurst):
            response.accesstype = StatusEnum.D
            response.refilladdr = axibursts[1].araddr
            response.writebackaddr = axibursts[0].awaddr
            response.writebackdata = list(axibursts[0].wdata)
            return response

        else:
            return None

    def handle_bursts(self, cmd_start, cmd_end) -> tuple[list[AxiLoadBurst | AxiStoreBurst], list[AxiLoadBurst | AxiStoreBurst]]:
        """
        Returns a tuple of (list of Load/Store/Clean bursts associated with a command, list of invalid bursts)
        For Load/Store/Clean commands, returns (bursts associated with commands, invalid bursts)
        For ResetEvents, cmd_start=None, ([], all bursts are invalid)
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