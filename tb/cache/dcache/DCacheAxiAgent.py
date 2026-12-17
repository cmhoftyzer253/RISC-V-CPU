from pyuvm import ConfigDB, uvm_active_passive_enum, uvm_agent, uvm_analysis_port, uvm_sequencer

from DCacheAxiLoadDriver import DCacheAxiLoadDriver
from DCacheAxiStoreDriver import DCacheAxiStoreDriver
from DCacheBusMonitor import DCacheBusMonitor

class DCacheAxiAgent(uvm_agent):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None

        self.load_sequencer = None
        self.load_driver = None
        self.store_sequencer = None
        self.store_driver = None

    def build_phase(self):
        super().build_phase()

        self.agent_config = ConfigDB().get(self, "", "DCacheAxiAgentConfig", default=None)

        if self.agent_config is None:
            raise RuntimeError("AXI_AGENT: Failed to get DCacheAxiAgentConfig")

        if self.agent_config.is_active == uvm_active_passive_enum.UVM_ACTIVE:
            self.load_sequencer = uvm_sequencer.create("load_sequencer", self)
            self.store_sequencer = uvm_sequencer.create("store_sequencer", self)

            self.load_driver = DCacheAxiLoadDriver.create("load_driver", self)
            self.load_driver.agent_config = self.agent_config

            self.store_driver = DCacheAxiStoreDriver.create("store_driver", self)
            self.store_driver.agent_config = self.agent_config

        self.bus_monitor = DCacheBusMonitor.create("bus_monitor", self)
        self.bus_monitor.agent_config = self.agent_config

        self.bus_mon_ap = uvm_analysis_port("bus_mon_ap", self)

    def connect_phase(self):
        super().connect_phase()

        if self.agent_config.is_active == uvm_active_passive_enum.UVM_ACTIVE:
            self.load_driver.seq_item_port.connect(self.load_sequencer.seq_item_export)
            self.store_driver.seq_item_port.connect(self.store_sequencer.seq_item_export)

        self.bus_monitor.bus_ap.connect(self.bus_mon_ap)