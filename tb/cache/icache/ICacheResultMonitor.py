from cocotb.triggers import FallingEdge, RisingEdge, ReadOnly
from cocotb.simtime import get_sim_time
from pyuvm import uvm_analysis_port, uvm_component

from ICacheResultTransaction import ICacheResultTransaction, CmdOutcome
from CacheInvalidateEvent import CacheInvalidateEvent
from CacheResetEvent import CacheResetEvent

class ICacheResultMonitor(uvm_component):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None

    def build_phase(self):
        super().build_phase()

        self.res_ap = uvm_analysis_port("res_ap", self)

    def end_of_elaboration_phase(self):
        super().end_of_elaboration_phase()

        if self.agent_config is None:
            raise RuntimeError("RESULT_MONITOR: agent_config is None")

        if self.agent_config.dut is None:
            raise RuntimeError("RESULT_MONITOR: dut is None")

    async def run_phase(self):
        dut = self.agent_config.dut
        invalidate_occurred = False

        await FallingEdge(dut.clk)
        await ReadOnly()

        while True:
            enterF = await self.wait_enterF(dut, invalidate_occurred)
            invalidate_occurred = False
            reset_occurred = False

            if isinstance(enterF, CacheResetEvent):
                res = enterF
                reset_occurred = True

            elif isinstance(enterF, CacheInvalidateEvent):
                res = enterF
                invalidate_occurred = True

            else:
                cmd_start = enterF
                res = await self.wait_res(dut, cmd_start)
                reset_occurred = res.outcome == CmdOutcome.RESET
                invalidate_occurred = res.outcome == CmdOutcome.INVALIDATE

            self.logger.debug("%s", res)
            self.res_ap.write(res)

            if reset_occurred:
                while dut.resetn.value != 1:
                    await RisingEdge(dut.resetn)
                await FallingEdge(dut.clk)
                await ReadOnly()

    async def wait_enterF(self, dut, silence_invalidate=False) -> CacheResetEvent | CacheInvalidateEvent | int:
        while True:
            simtime = get_sim_time("step")

            if dut.resetn.value != 1:
                reset = CacheResetEvent.create("reset")
                reset.reset_time = simtime
                return reset

            if int(dut.invalidate_i.value) == 1 and not silence_invalidate:
                invalidate = CacheInvalidateEvent.create("invalidate")
                invalidate.invalidate_time = simtime
                return invalidate

            if int(dut.ic_ready_o.value) == 1 and int(dut.ifu_ready_i.value) == 1:
                return simtime

            await FallingEdge(dut.clk)
            await ReadOnly()
            silence_invalidate = False

    async def wait_res(self, dut, cmd_start) -> ICacheResultTransaction:
        res = ICacheResultTransaction.create("result")
        res.cmd_start = cmd_start

        invalidate_occurred = False
        flush_occurred = False

        while True:
            await FallingEdge(dut.clk)
            await ReadOnly()
            simtime = get_sim_time("step")

            if dut.resetn.value != 1:
                res.outcome = CmdOutcome.RESET
                res.cmd_end = simtime
                return res

            if int(dut.stop_fillline_i.value) == 1:
                res.outcome = CmdOutcome.STOPPED
                res.pcF = int(dut.pcF_o.value)
                res.cmd_end = simtime
                return res

            if int(dut.invalidate_i.value) == 1:
                invalidate_occurred = True

            if int(dut.flush_i.value) == 1:
                flush_occurred = True

            if int(dut.ic_ready_o.value) == 1 and int(dut.ifu_ready_i.value) == 1:
                if invalidate_occurred:
                    res.outcome = CmdOutcome.INVALIDATE
                elif flush_occurred:
                    res.outcome = CmdOutcome.FLUSHED
                else:
                    res.outcome = CmdOutcome.COMPLETED

                if int(dut.instr_valid_o.value) == 1:
                    res.instr = int(dut.instr_o.value)

                res.pcF = int(dut.pcF_o.value)
                res.cmd_end = simtime
                return res