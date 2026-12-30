from pyuvm import ConfigDB, uvm_env

from ICacheAxiAgent import ICacheAxiAgent
from ICacheAxiAgentConfig import ICacheAxiAgentConfig
from ICacheCommandAgent import ICacheCommandAgent
from ICacheCommandAgentConfig import ICacheCommandAgentConfig
from ICacheInvalidateAgent import ICacheInvalidateAgent
from ICacheInvalidateAgentConfig import ICacheInvalidateAgentConfig
from ICacheResetAgent import ICacheResetAgent
from ICacheResetAgentConfig import ICacheResetAgentConfig
from ICacheResultAgent import ICacheResultAgent
from ICacheResultAgentConfig import ICacheResultAgentConfig
from ICacheScoreboard import ICacheScoreboard
from ICacheVirtualSequencer import ICacheVirtualSequencer

class ICacheEnv(uvm_env):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.dut = None

    def build_phase(self):
        super().build_phase()

        self.dut = ConfigDB().get(self, "", "dut", default=None)
        if self.dut is None:
            raise RuntimeError("ENV: failed to get dut")

        mem = ConfigDB().get(self, "", "mem", default=None)
        if mem is None:
            raise RuntimeError("ENV: failed to get mem")

        self.axi_config = ICacheAxiAgentConfig.create("axi_config")
        self.cmd_config = ICacheCommandAgentConfig.create("cmd_config")
        self.invalidate_config = ICacheInvalidateAgentConfig.create("invalidate_config")
        self.reset_config = ICacheResetAgentConfig.create("reset_config")
        self.result_config = ICacheResultAgentConfig.create("result_config")

        self.axi_config.dut = self.dut
        self.cmd_config.dut = self.dut
        self.invalidate_config.dut = self.dut
        self.reset_config.dut = self.dut
        self.result_config.dut = self.dut

        self.axi_config.mem = mem

        ConfigDB().set(self, "axi_agent", "ICacheAxiAgentConfig", self.axi_config)
        ConfigDB().set(self, "cmd_agent", "ICacheCommandAgentConfig", self.cmd_config)
        ConfigDB().set(self, "invalidate_agent", "ICacheInvalidateAgentConfig", self.invalidate_config)
        ConfigDB().set(self, "reset_agent", "ICacheResetAgentConfig", self.reset_config)
        ConfigDB().set(self, "result_agent", "ICacheResultAgentConfig", self.result_config)

        self.virtual_sequencer = ICacheVirtualSequencer.create("virtual_sequencer", self)

        self.axi_agent = ICacheAxiAgent.create("axi_agent", self)
        self.cmd_agent = ICacheCommandAgent.create("cmd_agent", self)
        self.invalidate_agent = ICacheInvalidateAgent.create("invalidate_agent", self)
        self.reset_agent = ICacheResetAgent.create("reset_agent", self)
        self.result_agent = ICacheResultAgent.create("result_agent", self)

        self.scoreboard = ICacheScoreboard.create("scoreboard", self)

    def connect_phase(self):
        super().connect_phase()

        self.axi_agent.bus_mon_ap.connect(self.scoreboard.burst_export)
        self.cmd_agent.cmd_mon_ap.connect(self.scoreboard.cmd_export)
        self.result_agent.res_ap.connect(self.scoreboard.res_export)

        self.virtual_sequencer.axiload_sequencer = self.axi_agent.load_sequencer
        self.virtual_sequencer.cmd_sequencer = self.cmd_agent.sequencer
        self.virtual_sequencer.fcontrol_sequencer = self.result_agent.sequencer
        self.virtual_sequencer.invalidate_sequencer = self.invalidate_agent.sequencer
        self.virtual_sequencer.reset_sequencer = self.reset_agent.sequencer


