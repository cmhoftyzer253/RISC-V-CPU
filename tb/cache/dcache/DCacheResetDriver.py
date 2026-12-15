from cocotb.triggers import RisingEdge, Timer
from pyuvm import uvm_driver

class DCacheResetDriver(uvm_driver):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None

    def end_of_elaboration_phase(self):
        super().end_of_elaboration_phase()

        if self.agent_config is None:
            raise RuntimeError("RESET_DRIVER: agent_config is None")

        if self.agent_config.dut is None:
            raise RuntimeError("RESET_DRIVER: dut is None")

    async def run_phase(self):
        dut = self.agent_config.dut

        dut.resetn.value = 0

        for _ in range(5):
            await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        dut.resetn.value = 1

        while True:
            reset = await self.seq_item_port.get_next_item()

            for _ in range(reset.reset_delay):
                await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            dut.resetn.value = 0

            for _ in range(reset.reset_duration):
                await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            dut.resetn.value = 1

            self.seq_item_port.item_done()