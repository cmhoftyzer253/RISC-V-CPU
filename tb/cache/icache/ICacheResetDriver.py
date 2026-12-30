import cocotb
from cocotb.triggers import RisingEdge, FallingEdge, ReadOnly, Timer
from pyuvm import uvm_driver

class ICacheResetDriver(uvm_driver):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None

    def end_of_elaboration_phase(self):
        if self.agent_config is None:
            raise RuntimeError("RESET_DRIVER: agent_config is None")

        if self.agent_config.dut is None:
            raise RuntimeError("RESET_DRIVER: dut is None")

    async def run_phase(self):
        dut = self.agent_config.dut

        dut.resetn.value = 0

        dut.resetn_q_i.value = 0
        cocotb.start_soon(self.drive_resetn_q())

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

    async def drive_resetn_q(self):
        dut = self.agent_config.dut

        while True:
            await FallingEdge(dut.clk)
            await ReadOnly()
            resetn = int(dut.resetn.value)

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")
            dut.resetn_q_i.value = resetn