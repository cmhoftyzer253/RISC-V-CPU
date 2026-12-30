import random
from pyuvm import uvm_sequence_item

from ICacheFlushTransaction import ICacheFlushTransaction

class ICacheCommandTransaction(uvm_sequence_item):
    def __init__(self, name="ICacheCommandTransaction"):
        super().__init__(name)

        self.pc = 0
        self.flush = None

    def __str__(self):
        return (
            f"pc=0x{self.pc:016x}, "
            f"flush={self.flush}"
        )

    def __repr__(self):
        return f"{type(self).__name__}({self})"

    def __eq__(self, rhs):
        if not isinstance(rhs, ICacheCommandTransaction):
            return NotImplemented

        return self.pc == rhs.pc

    def randomize(self) -> None:
        if random.random() < 0.15:
            self.flush = ICacheFlushTransaction.create("flush")
            self.flush.randomize()
            self.pc = 4*random.randrange(16)
        else:
            self.flush = None