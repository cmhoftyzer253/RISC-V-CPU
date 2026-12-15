import cocotb
from cocotb.triggers import FallingEdge, RisingEdge, First, ReadOnly, Timer
from pyuvm import uvm_driver

from DCacheCommandTransaction import CacheOp

class DCacheCommandDriver(uvm_driver):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None
        self.cmd_active = False

    def end_of_elaboration_phase(self):
        super().end_of_elaboration_phase()

        if self.agent_config is None:
            raise RuntimeError("COMMAND_DRIVER: agent_config is None")

        if self.agent_config.dut is None:
            raise RuntimeError("COMMAND_DRIVER: dut is None")

    async def run_phase(self):
        dut = self.agent_config.dut
        dut.dc_valid_i.value = 0
        dut.clean_i.value = 0

        while True:
            while dut.resetn.value != 1:
                await RisingEdge(dut.resetn)
            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            drive_task = cocotb.start_soon(self.drive_commands())
            reset_task = cocotb.start_soon(self.reset_watch())

            try:
                await First(drive_task, reset_task)

            finally:
                drive_task.cancel()
                reset_task.cancel()

                await drive_task.complete
                await reset_task.complete

            if self.cmd_active:
                self.seq_item_port.item_done()
                self.cmd_active = False

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            dut.dc_valid_i.value = 0
            dut.clean_i.value = 0

    async def drive_commands(self):
        dut = self.agent_config.dut

        while True:
            cmd = await self.seq_item_port.get_next_item()
            self.cmd_active = True

            if cmd.valid_delay > 1:
                for _ in range(cmd.valid_delay):
                    await RisingEdge(dut.clk)
                await Timer(1, unit="ns")
                
            if cmd.op == CacheOp.CLEAN:
                dut.dc_valid_i.value = 0

                await self.wait_advance()

                dut.clean_i.value = 1
                await RisingEdge(dut.clk)
                await Timer(1, unit="ns")
                dut.clean_i.value = 0

            else:
                dut.dc_valid_i.value = 1
                dut.dc_data_i.value = cmd.data
                dut.dc_ls_i.value = 1 if cmd.op == CacheOp.STORE else 0
                dut.dc_addr_i.value = cmd.addr 
                dut.dc_mask_i.value = cmd.mask

                await self.wait_advance()

                dut.dc_valid_i.value = 0

            self.seq_item_port.item_done()
            self.cmd_active = False

    async def wait_advance(self):
        dut = self.agent_config.dut

        await FallingEdge(dut.clk)
        await ReadOnly()

        while not (int(dut.dc_ready_o.value) == 1 and int(dut.dc_advance_i.value) == 1):
            await FallingEdge(dut.clk)
            await ReadOnly()

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    async def reset_watch(self):
        dut = self.agent_config.dut

        if dut.resetn.value == 1:
            await FallingEdge(dut.resetn)