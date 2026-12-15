import cocotb
from cocotb.triggers import RisingEdge, FallingEdge, First, ReadOnly, Timer
from pyuvm import uvm_driver

class DCacheAxiLoadDriver(uvm_driver):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None
        self.load_active = False

    def end_of_elaboration_phase(self):
        super().end_of_elaboration_phase()

        if self.agent_config is None:
            raise RuntimeError("AXI_LOAD_DRIVER: agent_config is None")

        if self.agent_config.dut is None:
            raise RuntimeError("AXI_LOAD_DRIVER: dut is None")

        if self.agent_config.mem is None:
            raise RuntimeError("AXI_LOAD_DRIVER: mem is None")

    async def run_phase(self):
        dut = self.agent_config.dut
        dut.arready_i.value = 0
        dut.rvalid_i.value = 0

        while True:
            while dut.resetn.value != 1:
                await RisingEdge(dut.resetn)

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            drive_task = cocotb.start_soon(self.drive_transactions())
            reset_task = cocotb.start_soon(self.reset_watch())

            try:
                await First(drive_task, reset_task)

            finally:
                drive_task.cancel()
                reset_task.cancel()

                await drive_task.complete
                await reset_task.complete

            if self.load_active:
                self.seq_item_port.item_done()
                self.load_active = False

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            dut.arready_i.value = 0
            dut.rvalid_i.value = 0

    async def drive_transactions(self):
        dut = self.agent_config.dut
        mem = self.agent_config.mem

        while True:
            load = await self.seq_item_port.get_next_item()
            self.load_active = True

            # arready delay
            if load.arready_delay > 0:
                await FallingEdge(dut.clk)
                await ReadOnly()

                while int(dut.arvalid_o.value) == 0:
                    await FallingEdge(dut.clk)
                    await ReadOnly()

                for _ in range(load.arready_delay):
                    await RisingEdge(dut.clk)
                    await Timer(1, unit="ns")

            dut.arready_i.value = 1 

            # capture araddr, arid during handshake
            await FallingEdge(dut.clk)
            await ReadOnly()

            while int(dut.arvalid_o.value) == 0:
                await FallingEdge(dut.clk)
                await ReadOnly()

            araddr = int(dut.araddr_o.value)
            arid = int(dut.arid_o.value)

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            dut.arready_i.value = 0

            # produce r response
            for _ in range(load.rburst_delay):
                await RisingEdge(dut.clk)
                await Timer(1, unit="ns")

            for i in range(8):
                if i > 0 and load.rvalid_delay[i-1] > 0:
                    dut.rvalid_i.value = 0

                    for _ in range(load.rvalid_delay[i-1]):
                        await RisingEdge(dut.clk)
                    await Timer(1, unit="ns")

                rdataaddr = araddr + 8*i

                dut.rdata_i.value = mem.get(rdataaddr, 0)
                dut.rid_i.value = arid
                dut.rresp_i.value = 0
                dut.rlast_i.value = int(i == 7)
                dut.rvalid_i.value = 1

                # finish beat on r channel handshake
                await FallingEdge(dut.clk)
                await ReadOnly()

                while int(dut.rready_o.value) == 0:
                    await FallingEdge(dut.clk)
                    await ReadOnly()

                await RisingEdge(dut.clk)
                await Timer(1, unit="ns")

            dut.rvalid_i.value = 0
            dut.rlast_i.value = 0

            self.seq_item_port.item_done()
            self.load_active = False

    async def reset_watch(self):
        dut = self.agent_config.dut

        if dut.resetn.value == 1:
            await FallingEdge(dut.resetn)


    