import random
from pyuvm import uvm_sequence_item

class DCacheResetTransaction(uvm_sequence_item):
    def __init__(self, name="DCacheResetTransaction"):
        super().__init__(name)

        self.reset_delay = 1
        self.reset_duration = 1

    def __str__(self):
        return (
            f"reset_delay={self.reset_delay}, "
            f"reset_duration={self.reset_duration}"
        )

    def __repr__(self):
        return f"{type(self).__name__}({self})"

    def randomize(self) -> None:
        self.reset_delay = random.randint(100, 1000)
        self.reset_duration = random.randint(1, 5)