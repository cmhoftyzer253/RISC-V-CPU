from pyuvm import ConfigDB, uvm_active_passive_enum, uvm_agent, uvm_analysis_port, uvm_sequencer

from ICacheAxiLoadDriver import ICacheAxiLoadDriver
from ICacheBusMonitor import ICacheBusMonitor

class ICacheAxiAgent(uvm_agent):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None

        self.load_sequencer = None
        self.load_driver = None

    def build_phase(self):
        super().build_phase()

        self.agent_config = ConfigDB().get(self, "", "ICacheAxiAgentConfig", default=None)

        if self.agent_config is None:
            raise RuntimeError("AXI_AGENT: failed to get ICacheAxiAgentConfig")

        if self.agent_config.is_active == uvm_active_passive_enum.UVM_ACTIVE:
            self.load_sequencer = uvm_sequencer.create("load_sequencer", self)

            self.load_driver = ICacheAxiLoadDriver.create("load_driver", self)
            self.load_driver.agent_config = self.agent_config

        self.bus_monitor = ICacheBusMonitor.create("bus_monitor", self)
        self.bus_monitor.agent_config = self.agent_config

        self.bus_mon_ap = uvm_analysis_port("bus_mon_ap", self)

    def connect_phase(self):
        super().connect_phase()

        if self.agent_config.is_active == uvm_active_passive_enum.UVM_ACTIVE:
            self.load_driver.seq_item_port.connect(self.load_sequencer.seq_item_export)

        self.bus_monitor.bus_ap.connect(self.bus_mon_ap)