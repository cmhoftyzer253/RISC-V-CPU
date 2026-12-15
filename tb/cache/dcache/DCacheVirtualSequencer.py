from pyuvm import uvm_sequencer

class DCacheVirtualSequencer(uvm_sequencer):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.axiload_sequencer = None
        self.axistore_sequencer = None
        self.cmd_sequencer = None
        self.mcontrol_sequencer = None
        self.reset_sequencer = None