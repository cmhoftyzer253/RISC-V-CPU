from ICacheBaseTest import ICacheBaseTest
from ICacheVirtualSequence import ICacheVirtualSequence

class ICacheRandomTest(ICacheBaseTest):
    async def run_phase(self):
        virtual_sequence = ICacheVirtualSequence.create("virtual_sequence")

        self.raise_objection()

        try:
            await virtual_sequence.start(self.env.virtual_sequencer)

        finally:
            self.drop_objection()