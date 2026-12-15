from pyuvm import uvm_sequence
from DCacheResetTransaction import DCacheResetTransaction

class DCacheResetSequence(uvm_sequence):
    def __init__(self, name="DCacheResetSequence"):
        super().__init__(name)

    async def body(self):
        while True:
            reset = DCacheResetTransaction.create("reset")

            await self.start_item(reset)
            reset.randomize()
            await self.finish_item(reset)