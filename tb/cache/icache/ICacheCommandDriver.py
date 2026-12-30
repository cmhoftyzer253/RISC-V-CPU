import cocotb
from cocotb.triggers import FallingEdge, RisingEdge, select, ReadOnly, Timer
from pyuvm import uvm_driver

class ICacheCommandDriver(uvm_driver):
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
        dut.pc_i.value = 0
        dut.flush_i.value = 0

        while True:
            while dut.resetn.value != 1:
                await RisingEdge(dut.resetn)
            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            await select(self.drive_commands(), self.reset_watch())

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            dut.pc_i.value = 0
            dut.flush_i.value = 0

    async def drive_commands(self):
        dut = self.agent_config.dut
        pc_wait = False

        while True:
            cmd = await self.seq_item_port.get_next_item()
            self.seq_item_port.item_done()

            if pc_wait:
                flush_wait_cycles = None if cmd.flush is None else cmd.flush.flush_delay
                accepted = False

                while not accepted and not flush_wait_cycles == 0:
                    await FallingEdge(dut.clk)
                    await ReadOnly()
                    accepted = int(dut.ic_ready_o.value) == 1 and int(dut.ifu_ready_i.value) == 1

                    await RisingEdge(dut.clk)
                    await Timer(1, unit="ns")

                    if flush_wait_cycles is not None:
                        flush_wait_cycles -= 1

            dut.pc_i.value = cmd.pc

            if cmd.flush is None:
                pc_wait = True

            else:
                dut.flush_i.value = 1
                for _ in range(cmd.flush.flush_len-1):
                    await RisingEdge(dut.clk)

                await FallingEdge(dut.clk)
                await ReadOnly()

                accepted = int(dut.ic_ready_o.value) == 1 and int(dut.ifu_ready_i.value) == 1
                pc_wait = not accepted

                await RisingEdge(dut.clk)
                await Timer(1, unit="ns")

                dut.flush_i.value = 0
                    

    async def reset_watch(self):
        dut = self.agent_config.dut

        if dut.resetn.value == 1:
            await FallingEdge(dut.resetn)