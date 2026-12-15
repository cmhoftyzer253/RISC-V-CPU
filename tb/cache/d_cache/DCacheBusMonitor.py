from cocotb.triggers import FallingEdge, ReadOnly
from cocotb.simtime import get_sim_time
from pyuvm import uvm_analysis_port, uvm_monitor

from tb.cache.AxiLoadBurst import AxiLoadBurst
from tb.cache.AxiStoreBurst import AxiStoreBurst

class DCacheBusMonitor(uvm_monitor):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None

    def build_phase(self):
        super().build_phase()

        self.bus_ap = uvm_analysis_port("bus_ap", self)

    def end_of_elaboration_phase(self):
        super().end_of_elaboration_phase()

        if self.agent_config is None:
            raise RuntimeError("BUS_MONITOR: agent_config is None")

        if self.agent_config.dut is None:
            raise RuntimeError("BUS_MONITOR: dut is None")

    async def run_phase(self):
        dut = self.agent_config.dut

        while True:
            burst = await self.monitor_bus(dut)

            self.logger.debug("%s", burst)
            self.bus_ap.write(burst)

    async def monitor_bus(self, dut):
        burst = None
        beats = 0

        while True:
            await FallingEdge(dut.clk)
            await ReadOnly()
            simtime = get_sim_time("step")

            if dut.resetn.value != 1:
                burst = None
                beats = 0
                continue

            if burst is None:
                if int(dut.arvalid_o.value) == 1 and int(dut.arready_i.value) == 1:
                    burst = AxiLoadBurst.create("load")
                    burst.araddr = int(dut.araddr_o.value)
                    burst.burst_start = simtime

                elif int(dut.awvalid_o.value) == 1 and int(dut.awready_i.value) == 1:
                    burst = AxiStoreBurst.create("store")
                    burst.awaddr = int(dut.awaddr_o.value)
                    burst.burst_start = simtime

            if isinstance(burst, AxiLoadBurst):
                if int(dut.rvalid_i.value) == 1 and int(dut.rready_o.value) == 1:
                    beats += 1

            if isinstance(burst, AxiStoreBurst):
                if int(dut.wvalid_o.value) == 1 and int(dut.wready_i.value) == 1:
                    burst.wdata.append(int(dut.wdata_o.value))
                    beats += 1

            if beats == 8:
                burst.burst_end = simtime
                return burst