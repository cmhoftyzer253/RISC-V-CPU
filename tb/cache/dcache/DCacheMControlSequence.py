from pyuvm import uvm_sequence

from DCacheMControlTransaction import DCacheMControlTransaction

class DCacheMControlSequence(uvm_sequence):
    def __init__(self, name="DCacheMControlSequence"):
        super().__init__(name)

    async def body(self):
        while True:
            mcontrol = DCacheMControlTransaction.create("mcontrol")

            await self.start_item(mcontrol)
            mcontrol.randomize()
            await self.finish_item(mcontrol)