from pyuvm import uvm_object, uvm_active_passive_enum

class ICacheAxiAgentConfig(uvm_object):
    def __init__(self, name="ICacheAxiAgentConfig"):
        super().__init__(name)

        self.dut = None
        self.mem = None
        self.is_active = uvm_active_passive_enum.UVM_ACTIVE