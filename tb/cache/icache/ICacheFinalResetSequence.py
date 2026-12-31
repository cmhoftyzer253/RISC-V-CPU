from pyuvm import uvm_sequence
from ICacheResetTransaction import ICacheResetTransaction

class ICacheFinalResetSequence(uvm_sequence):
    def __init__(self, name="ICacheFinalResetSequence"):
        super().__init__(name)

    async def body(self):
        reset = ICacheResetTransaction.create("finalreset")

        await self.start_item(reset)
        reset.reset_delay = 1
        reset.reset_duration = 100
        await self.finish_item(reset)
