import random
from pyuvm import uvm_sequence_item

class ICacheInvalidateTransaction(uvm_sequence_item):
    def __init__(self, name="ICacheResetTransaction"):
        super().__init__(name)

        self.invalidate_delay = 1

    def __str__(self):
        return f"invalidate_delay={self.invalidate_delay}"

    def __repr__(self):
        return f"{type(self).__name__}({self})"

    def randomize(self) -> None:
        self.invalidate_delay = random.randint(1000, 5000)