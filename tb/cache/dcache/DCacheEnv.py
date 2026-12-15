from pyuvm import ConfigDB, uvm_env

from DCacheAxiAgent import DCacheAxiAgent
from DCacheAxiAgentConfig import DCacheAxiAgentConfig
from DCacheCommandAgent import DCacheCommandAgent
from DCacheCommandAgentConfig import DCacheCommandAgentConfig
from DCacheResetAgentConfig import DCacheResetAgentConfig
from DCacheResetAgent import DCacheResetAgent
from DCacheResultAgentConfig import DCacheResultAgentConfig
from DCacheResultAgent import DCacheResultAgent
from DCacheScoreboard import DCacheScoreboard
from DCacheVirtualSequencer import DCacheVirtualSequencer

class DCacheEnv(uvm_env):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.dut = None

    def build_phase(self):
        super().build_phase()

        self.dut = ConfigDB().get(self, "", "dut", default=None)
        if self.dut is None:
            raise RuntimeError("ENV: Failed to get dut")

        mem = ConfigDB().get(self, "", "mem", default=None)
        if mem is None:
            raise RuntimeError("ENV: Failed to get mem")

        self.axi_config = DCacheAxiAgentConfig.create("axi_config")
        self.cmd_config = DCacheCommandAgentConfig.create("cmd_config")
        self.reset_config = DCacheResetAgentConfig.create("reset_config")
        self.result_config = DCacheResultAgentConfig.create("result_config")

        self.axi_config.dut = self.dut
        self.cmd_config.dut = self.dut
        self.reset_config.dut = self.dut
        self.result_config.dut = self.dut

        self.axi_config.mem = mem

        ConfigDB().set(self, "axi_agent", "DCacheAxiAgentConfig", self.axi_config)
        ConfigDB().set(self, "cmd_agent", "DCacheCommandAgentConfig", self.cmd_config)
        ConfigDB().set(self, "reset_agent", "DCacheResetAgentConfig", self.reset_config)
        ConfigDB().set(self, "result_agent", "DCacheResultAgentConfig", self.result_config)

        self.virtual_sequencer = DCacheVirtualSequencer.create("virtual_sequencer", self)

        self.axi_agent = DCacheAxiAgent.create("axi_agent", self)
        self.cmd_agent = DCacheCommandAgent.create("cmd_agent", self)
        self.reset_agent = DCacheResetAgent.create("reset_agent", self)
        self.result_agent = DCacheResultAgent.create("result_agent", self)

        self.scoreboard = DCacheScoreboard.create("scoreboard", self)

    def connect_phase(self):
        super().connect_phase()

        self.axi_agent.bus_mon_ap.connect(self.scoreboard.burst_export)
        self.cmd_agent.cmd_mon_ap.connect(self.scoreboard.cmd_export)
        self.result_agent.res_ap.connect(self.scoreboard.res_export)

        self.virtual_sequencer.axiload_sequencer = self.axi_agent.load_sequencer
        self.virtual_sequencer.axistore_sequencer = self.axi_agent.store_sequencer
        self.virtual_sequencer.cmd_sequencer = self.cmd_agent.sequencer
        self.virtual_sequencer.mcontrol_sequencer = self.result_agent.sequencer
        self.virtual_sequencer.reset_sequencer = self.reset_agent.sequencer

