from pyuvm import ConfigDB, uvm_active_passive_enum, uvm_agent, uvm_analysis_port, uvm_sequencer

from DCacheMControlDriver import DCacheMControlDriver
from DCacheResultMonitor import DCacheResultMonitor

class DCacheResultAgent(uvm_agent):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None
        self.sequencer = None
        self.driver = None

    def build_phase(self):
        super().build_phase()

        self.agent_config = ConfigDB().get(self, "", "DCacheResultAgentConfig", default=None)

        if self.agent_config is None:
            raise RuntimeError("RESULT_AGENT: Failed to get DCacheResultAgentConfig")

        if self.agent_config.is_active == uvm_active_passive_enum.UVM_ACTIVE:
            self.sequencer = uvm_sequencer.create("sequencer", self)

            self.driver = DCacheMControlDriver.create("driver", self)
            self.driver.agent_config = self.agent_config

        self.monitor = DCacheResultMonitor.create("monitor", self)
        self.monitor.agent_config = self.agent_config

        self.res_ap = uvm_analysis_port("res_ap", self)

    def connect_phase(self):
        super().connect_phase()

        if self.agent_config.is_active == uvm_active_passive_enum.UVM_ACTIVE:
            self.driver.seq_item_port.connect(self.sequencer.seq_item_export)

        self.monitor.res_ap.connect(self.res_ap)
