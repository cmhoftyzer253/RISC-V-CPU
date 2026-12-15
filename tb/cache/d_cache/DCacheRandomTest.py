from DCacheBaseTest import DCacheBaseTest
from DCacheVirtualSequence import DCacheVirtualSequence

class DCacheRandomTest(DCacheBaseTest):
    async def run_phase(self):
        virtual_sequence = DCacheVirtualSequence.create("virtual_sequence")

        self.raise_objection()

        try:
            await virtual_sequence.start(self.env.virtual_sequencer)

        finally:
            self.drop_objection()