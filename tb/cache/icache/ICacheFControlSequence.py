from pyuvm import uvm_sequence

from ICacheFControlTransaction import ICacheFControlTransaction

class ICacheFControlSequence(uvm_sequence):
    def __init__(self, name="ICacheFControlSequence"):
        super().__init__(name)

    async def body(self):
        while True:
            fcontrol = ICacheFControlTransaction.create("fcontrol")

            await self.start_item(fcontrol)
            fcontrol.randomize()
            await self.finish_item(fcontrol)