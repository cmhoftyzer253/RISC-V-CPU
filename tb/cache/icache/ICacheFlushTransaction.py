import random
from pyuvm import uvm_transaction

class ICacheFlushTransaction(uvm_transaction):
    def __init__(self, name="ICacheFlushTransaction"):
        super().__init__(name)

        self.flush_len = 1
        self.flush_delay = 0

    def __str__(self):
        return (
            f"flush_len={self.flush_len}, "
            f"flush_delay={self.flush_delay}"
        )

    def __repr__(self):
        return f"{type(self).__name__}({self})"

    def randomize(self) -> None:
        self.flush_len = random.choices(
            [1, random.randint(2, 30)],
            weights=[90, 10]
        )[0]

        self.flush_delay = random.choices(
            [0, random.randint(1, 3), random.randint(4, 25)],
            weights=[60, 30, 10]
        )[0]