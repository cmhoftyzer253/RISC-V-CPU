from pyuvm import uvm_sequence
from AxiLoadTransaction import AxiLoadTransaction

class ICacheAxiLoadSequence(uvm_sequence):
    def __init__(self, name="ICacheAxiLoadSequence"):
        super().__init__(name)

    async def body(self):
        while True:
            axiload = AxiLoadTransaction.create("axiload")

            await self.start_item(axiload)
            axiload.randomize()
            await self.finish_item(axiload)