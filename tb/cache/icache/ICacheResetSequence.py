from pyuvm import uvm_sequence
from ICacheResetTransaction import ICacheResetTransaction

class ICacheResetSequence(uvm_sequence):
    def __init__(self, name="ICacheResetSequence"):
        super().__init__(name)

        self.running = True

    async def body(self):
        while self.running:
            reset = ICacheResetTransaction.create("reset")

            await self.start_item(reset)
            reset.randomize()
            await self.finish_item(reset)