from pyuvm import uvm_sequence
from ICacheResetTransaction import ICacheResetTransaction

class ICacheFinalResetSequence(uvm_sequence):
    def __init__(self, name="ICacheFinalResetSequence"):
        super().__init__(name)

    async def body(self):
        reset = ICacheResetTransaction.create("finalreset")

        #TODO: decide how to generate ICacheResetTransaction fields for final reset
        #TODO: self.start_item(reset), set fields, self.finish_item(reset)
