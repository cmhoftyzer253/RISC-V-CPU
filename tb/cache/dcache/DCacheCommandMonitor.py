from cocotb.triggers import FallingEdge, ReadOnly
from pyuvm import uvm_analysis_port, uvm_component

from DCacheCommandTransaction import DCacheCommandTransaction, CacheOp

class DCacheCommandMonitor(uvm_component):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None

    def build_phase(self):
        super().build_phase()

        self.cmd_ap = uvm_analysis_port("cmd_ap", self)

    def end_of_elaboration_phase(self):
        super().end_of_elaboration_phase()

        if self.agent_config is None:
            raise RuntimeError("COMMAND_MONITOR: agent_config is None")

        if self.agent_config.dut is None:
            raise RuntimeError("COMMAND_MONITOR: dut is None")

    async def run_phase(self):
        dut = self.agent_config.dut

        while True:
            cmd = await self.monitor_commands(dut)

            self.logger.debug("%s", cmd)
            self.cmd_ap.write(cmd)

    async def monitor_commands(self, dut) -> DCacheCommandTransaction:
        while True:
            await FallingEdge(dut.clk)
            await ReadOnly()

            if dut.resetn.value != 1:
                continue

            loadstore = int(dut.dc_ready_o.value) == 1 and int(dut.dc_advance_i.value) == 1 and int(dut.dc_valid_i.value) == 1
            clean = int(dut.clean_i.value) == 1

            if clean:
                cmd = DCacheCommandTransaction.create("cmd")
                cmd.op = CacheOp.CLEAN
                return cmd

            if loadstore:
                cmd = DCacheCommandTransaction.create("cmd")
                cmd.data = int(dut.dc_data_i.value)
                cmd.op = CacheOp.STORE if int(dut.dc_ls_i.value) == 1 else CacheOp.LOAD
                cmd.addr = int(dut.dc_addr_i.value)
                cmd.mask = int(dut.dc_mask_i.value)
                return cmd
