from cocotb.triggers import RisingEdge, Timer
from pyuvm import uvm_driver

class ICacheInvalidateDriver(uvm_driver):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None

    def end_of_elaboration_phase(self):
        super().end_of_elaboration_phase()

        if self.agent_config is None:
            raise RuntimeError("INVALIDATE_DRIVER: agent_config is None")

        if self.agent_config.dut is None:
            raise RuntimeError("INVALIDATE_DRIVER: dut is None")

    async def run_phase(self):
        dut = self.agent_config.dut

        dut.invalidate_i.value = 0

        while True:
            invalidate = await self.seq_item_port.get_next_item()

            for _ in range(invalidate.invalidate_delay):
                await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            dut.invalidate_i.value = 1

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")
            dut.invalidate_i.value = 0

            self.seq_item_port.item_done()