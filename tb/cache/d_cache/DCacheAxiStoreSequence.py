from pyuvm import uvm_sequence
from tb.cache.AxiStoreTransaction import AxiStoreTransaction

class DCacheAxiStoreSequence(uvm_sequence):
    def __init__(self, name="DCacheAxiStoreSequence"):
        super().__init__(name)

    async def body(self):
        while True:
            axistore = AxiStoreTransaction.create("axistore")

            await self.start_item(axistore)
            axistore.randomize()
            await self.finish_item(axistore)