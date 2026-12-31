from pyuvm import uvm_sequence
from ICacheInvalidateTransaction import ICacheInvalidateTransaction

class ICacheInvalidateSequence(uvm_sequence):
    def __init__(self, name="ICacheInvalidateSequence"):
        super().__init__(name)

    async def body(self):
        while True:
            invalidate = ICacheInvalidateTransaction.create("invalidate")

            await self.start_item(invalidate)
            invalidate.randomize()
            await self.finish_item(invalidate)