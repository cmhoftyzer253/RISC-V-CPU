import cocotb
from cocotb.triggers import FallingEdge, RisingEdge, select, ReadOnly, Timer
from pyuvm import uvm_driver

from ICacheFControlTransaction import ICacheFControlTransaction

class ICacheFControlDriver(uvm_driver):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None
        self.fcontrol_active = False

    def end_of_elaboration_phase(self):
        super().end_of_elaboration_phase()

        if self.agent_config is None:
            raise RuntimeError("FCONTROL_DRIVER: agent_config is None")

        if self.agent_config.dut is None:
            raise RuntimeError("FCONTROL_DRIVER: dut is None")

    async def run_phase(self):
        dut = self.agent_config.dut

        dut.stop_fillline_i.value = 0
        dut.ifu_ready_i.value = 1

        while True:
            while dut.resetn.value != 1:
                await RisingEdge(dut.resetn)
            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            await select(self.drive_fcontrol(), self.reset_watch())

            if self.fcontrol_active:
                self.seq_item_port.item_done()
                self.fcontrol_active = False

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            dut.stop_fillline_i.value = 0
            dut.ifu_ready_i.value = 1

    async def drive_fcontrol(self):
        dut = self.agent_config.dut

        stop_fillline = False
        ready_delay = 0

        while True:
            await FallingEdge(dut.clk)
            await ReadOnly()

            accepted = int(dut.ic_ready_o.value) == 1 and int(dut.ifu_ready_i.value) == 1
            ic_ready = int(dut.ic_ready_o.value)

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            if accepted:
                if self.fcontrol_active:
                    self.seq_item_port.item_done()

                fcontrol = await self.seq_item_port.get_next_item()
                self.fcontrol_active = True

                stop_fillline = fcontrol.stop_fillline
                ready_delay = fcontrol.ready_delay

            elif ic_ready == 1 and ready_delay > 0:
                ready_delay -= 1

            dut.stop_fillline_i.value = int(stop_fillline)
            dut.ifu_ready_i.value = int(ready_delay == 0)

    async def reset_watch(self):
        dut = self.agent_config.dut

        if dut.resetn.value == 1:
            await FallingEdge(dut.resetn)