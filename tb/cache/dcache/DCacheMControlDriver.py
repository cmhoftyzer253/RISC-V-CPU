import cocotb
from cocotb.triggers import FallingEdge, RisingEdge, First, ReadOnly, Timer
from pyuvm import uvm_driver

from DCacheCommandTransaction import CacheOp
from DCacheMControlTransaction import DCacheMControlTransaction, UNTIL_RESPONSE

class DCacheMControlDriver(uvm_driver):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None
        self.mcontrol_active = False

    def end_of_elaboration_phase(self):
        super().end_of_elaboration_phase()

        if self.agent_config is None:
            raise RuntimeError("MCONTROL_DRIVER: agent_config is None")

        if self.agent_config.dut is None:
            raise RuntimeError("MCONTROL_DRIVER: dut is None")

    async def run_phase(self):
        dut = self.agent_config.dut
        dut.stop_cacheop_i.value = 0
        dut.dc_advance_i.value = 1

        while True:
            while dut.resetn.value != 1:
                await RisingEdge(dut.resetn)
            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            drive_task = cocotb.start_soon(self.drive_mcontrol())
            reset_task = cocotb.start_soon(self.reset_watch())

            try: 
                await First(drive_task, reset_task)

            finally:
                drive_task.cancel()
                reset_task.cancel()

                await drive_task.complete
                await reset_task.complete

            if self.mcontrol_active:
                self.seq_item_port.item_done()
                self.mcontrol_active = False

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            dut.stop_cacheop_i.value = 0
            dut.dc_advance_i.value = 1

    async def drive_mcontrol(self):
        dut = self.agent_config.dut

        M_cmd = await self.cmd_watch()

        while True:
            mcontrol = await self.seq_item_port.get_next_item()
            self.mcontrol_active = True

            # remove illegal advance_delay combinations - UNTIL_RESPONSE, 1 only apply to AMO loads
            advance_delay = mcontrol.dc_advance_delay
            if M_cmd == CacheOp.STORE and mcontrol.dc_advance_delay in (UNTIL_RESPONSE, 1):
                advance_delay = 0

            dut.stop_cacheop_i.value = int(mcontrol.stop_cacheop)

            if advance_delay == UNTIL_RESPONSE:
                dut.dc_advance_i.value = 0

                while True:
                    await FallingEdge(dut.clk)
                    await ReadOnly()

                    if int(dut.dc_rvalid_o.value) == 1 and int(dut.dc_ready_o.value) == 1:
                        await RisingEdge(dut.clk)
                        await Timer(1, unit="ns")

                        dut.dc_advance_i.value = 1
                        break

            elif advance_delay > 0:
                dut.dc_advance_i.value = 0

                for _ in range(advance_delay):
                    await RisingEdge(dut.clk)
                    await Timer(1, unit="ns")

                dut.dc_advance_i.value = 1

            self.seq_item_port.item_done()
            self.mcontrol_active = False

            M_cmd = await self.cmd_watch()

    async def cmd_watch(self) -> CacheOp:
        """
        Wait for command to enter M, return type of command (CacheOp - Load, Store)
        """
        dut = self.agent_config.dut

        while True:
            await FallingEdge(dut.clk)
            await ReadOnly()

            if int(dut.dc_ready_o.value) == 1 and int(dut.dc_advance_i.value) == 1 and int(dut.dc_valid_i.value) == 1:
                ls = CacheOp.STORE if int(dut.dc_ls_i.value) == 1 else CacheOp.LOAD

                await RisingEdge(dut.clk)
                await Timer(1, unit="ns")

                return ls

    async def reset_watch(self):
        dut = self.agent_config.dut

        if dut.resetn.value == 1:
            await FallingEdge(dut.resetn)