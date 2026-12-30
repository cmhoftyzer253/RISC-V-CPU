from pyuvm import uvm_sequencer

class ICacheVirtualSequencer(uvm_sequencer):
    def __init__(self, name, parent):
        super().__init__(name, parent)

        self.axiload_sequencer = None
        self.cmd_sequencer = None
        self.fcontrol_sequencer = None
        self.invalidate_sequencer = None
        self.reset_sequencer = None