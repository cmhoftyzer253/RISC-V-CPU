from pyuvm import ConfigDB, uvm_active_passive_enum, uvm_agent, uvm_sequencer
from ICacheInvalidateDriver import ICacheInvalidateDriver

class ICacheInvalidateAgent(uvm_agent):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.agent_config = None
        self.sequencer = None
        self.driver = None

    def build_phase(self):
        super().build_phase()

        self.agent_config = ConfigDB().get(self, "", "ICacheInvalidateAgentConfig", default=None)

        if self.agent_config is None:
            raise RuntimeError("INVALIDATE_AGENT: failed to get ICacheInvalidateAgentConfig")

        self.sequencer = uvm_sequencer.create("sequencer", self)

        self.driver = ICacheInvalidateDriver.create("driver", self)
        self.driver.agent_config = self.agent_config

    def connect_phase(self):
        super().connect_phase()

        self.driver.seq_item_port.connect(self.sequencer.seq_item_export)