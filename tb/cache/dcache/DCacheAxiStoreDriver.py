import cocotb
from cocotb.triggers import FallingEdge, RisingEdge, First, ReadOnly, Timer
from pyuvm import uvm_driver

class DCacheAxiStoreDriver(uvm_driver):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None
        self.store_active = False

    def end_of_elaboration_phase(self):
        super().end_of_elaboration_phase()

        if self.agent_config is None:
            raise RuntimeError("AXI_STORE_DRIVER: agent_config is None")

        if self.agent_config.dut is None:
            raise RuntimeError("AXI_STORE_DRIVER: dut is None")

        if self.agent_config.mem is None:
            raise RuntimeError("AXI_STORE_DRIVER: mem is None")

    async def run_phase(self):
        dut = self.agent_config.dut
        dut.awready_i.value = 0
        dut.wready_i.value = 0
        dut.bvalid_i.value = 0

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

            if self.store_active:
                self.seq_item_port.item_done()
                self.store_active = False

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            dut.awready_i.value = 0
            dut.wready_i.value = 0
            dut.bvalid_i.value = 0

    async def drive_transactions(self):
        dut = self.agent_config.dut
        mem = self.agent_config.mem

        while True:
            store = await self.seq_item_port.get_next_item()
            self.store_active = True

            # awready delay
            if store.awready_delay > 0:
                await FallingEdge(dut.clk)
                await ReadOnly()

                while int(dut.awvalid_o.value) == 0:
                    await FallingEdge(dut.clk)
                    await ReadOnly()

                for _ in range(store.awready_delay):
                    await RisingEdge(dut.clk)
                await Timer(1, unit="ns")

            dut.awready_i.value = 1

            # capture awaddr, awid during handshake
            await FallingEdge(dut.clk)
            await ReadOnly()

            while int(dut.awvalid_o.value) == 0:
                await FallingEdge(dut.clk)
                await ReadOnly()

            awaddr = int(dut.awaddr_o.value)
            awid = int(dut.awid_o.value)

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            dut.awready_i.value = 0

            # receive wdata beats
            wdata = []
            for i in range(8):
                if store.wready_delay[i] > 0:
                    dut.wready_i.value = 0

                    for _ in range(store.wready_delay[i]):
                        await RisingEdge(dut.clk)
                    await Timer(1, unit="ns")

                dut.wready_i.value = 1

                # finish beat on w channel handshake
                await FallingEdge(dut.clk)
                await ReadOnly()

                while int(dut.wvalid_o.value) == 0:
                    await FallingEdge(dut.clk)
                    await ReadOnly()

                wdata.append(int(dut.wdata_o.value))

                await RisingEdge(dut.clk)
                await Timer(1, unit="ns")

            dut.wready_i.value = 0

            # commit wdata to mem
            for i in range(8):
                wdataaddr = awaddr + 8*i
                mem[wdataaddr] = wdata[i]

            # produce b response
            if store.bvalid_delay > 0:
                for _ in range(store.bvalid_delay):
                    await RisingEdge(dut.clk)
                await Timer(1, unit="ns")

            dut.bid_i.value = awid
            dut.bresp_i.value = 0
            dut.bvalid_i.value = 1

            await FallingEdge(dut.clk)
            await ReadOnly()

            while int(dut.bready_o.value) == 0:
                await FallingEdge(dut.clk)
                await ReadOnly()

            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")

            dut.bvalid_i.value = 0

            self.seq_item_port.item_done()
            self.store_active = False

    async def reset_watch(self):
        dut = self.agent_config.dut 

        if dut.resetn.value == 1:
            await FallingEdge(dut.resetn)
