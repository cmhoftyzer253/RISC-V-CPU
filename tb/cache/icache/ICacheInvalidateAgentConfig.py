from pyuvm import uvm_object

class ICacheInvalidateAgentConfig(uvm_object):
    def __init__(self, name="ICacheInvalidateAgentConfig"):
        super().__init__(name)

        self.dut = None