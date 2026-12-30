from cocotb.triggers import FallingEdge, ReadOnly
from pyuvm import uvm_analysis_port, uvm_component

from ICacheCommandTransaction import ICacheCommandTransaction
from ICacheFlushTransaction import ICacheFlushTransaction

class ICacheCommandMonitor(uvm_component):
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

    async def monitor_commands(self, dut) -> ICacheCommandTransaction:
        while True:
            await FallingEdge(dut.clk)
            await ReadOnly()

            if dut.resetn.value != 1:
                continue

            accepted = int(dut.ic_ready_o.value) == 1 and int(dut.ifu_ready_i.value) == 1

            if accepted:
                cmd = ICacheCommandTransaction.create("cmd")
                cmd.pc = int(dut.pc_i.value)
                return cmd