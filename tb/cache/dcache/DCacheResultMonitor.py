from cocotb.triggers import FallingEdge, RisingEdge, ReadOnly
from cocotb.simtime import get_sim_time
from pyuvm import uvm_analysis_port, uvm_component

from DCacheCommandTransaction import CacheOp
from DCacheResultTransaction import DCacheResultTransaction, CmdOutcome
from DCacheResetEvent import DCacheResetEvent

class DCacheResultMonitor(uvm_component):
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

        await FallingEdge(dut.clk)
        await ReadOnly()

        while True:
            enterM = await self.wait_enterM(dut)

            if isinstance(enterM, DCacheResetEvent):
                res = enterM 
                reset_occurred = True

            else:
                op, cmd_start = enterM
                res = await self.wait_res(dut, op, cmd_start)
                reset_occurred = res.outcome == CmdOutcome.RESET

            self.logger.debug("%s", res)
            self.res_ap.write(res)

            if reset_occurred:
                while dut.resetn.value != 1:
                    await RisingEdge(dut.resetn)

                await FallingEdge(dut.clk)
                await ReadOnly()

    async def wait_enterM(self, dut) -> DCacheResetEvent | tuple[CacheOp, int]:
        while True:
            simtime = get_sim_time("step")

            if dut.resetn.value != 1:
                reset = DCacheResetEvent.create("reset")
                reset.reset_time = simtime
                return reset

            if int(dut.clean_i.value) == 1:
                return CacheOp.CLEAN, simtime

            if int(dut.dc_ready_o.value) == 1 and int(dut.dc_advance_i.value) == 1 and int(dut.dc_valid_i.value) == 1:
                op = CacheOp.STORE if int(dut.dc_ls_i.value) == 1 else CacheOp.LOAD
                return op, simtime

            await FallingEdge(dut.clk)
            await ReadOnly()

    async def wait_res(self, dut, op, cmd_start) -> DCacheResultTransaction:
        res = DCacheResultTransaction.create("result")
        res.cmd_start = cmd_start

        while True:
            await FallingEdge(dut.clk)
            await ReadOnly()
            simtime = get_sim_time("step")

            if dut.resetn.value != 1:
                res.outcome = CmdOutcome.RESET
                res.cmd_end = simtime
                return res

            if op == CacheOp.LOAD and res.loaddata is None and int(dut.dc_rvalid_o.value) == 1:
                res.loaddata = int(dut.dc_ldata_o.value)

            if int(dut.dc_ready_o.value) == 1 and int(dut.dc_advance_i.value) == 1:
                stopped = op != CacheOp.CLEAN and int(dut.stop_cacheop_i.value) == 1
                res.outcome = CmdOutcome.STOPPED if stopped else CmdOutcome.COMPLETED
                res.cmd_end = simtime
                return res