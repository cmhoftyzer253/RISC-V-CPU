from pyuvm import uvm_object

class DCacheResetAgentConfig(uvm_object):
    def __init__(self, name="DCacheResetAgentConfig"):
        super().__init__(name)

        self.dut = None