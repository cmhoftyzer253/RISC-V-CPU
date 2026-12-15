import random
from pyuvm import uvm_sequence_item

class AxiLoadTransaction(uvm_sequence_item):
    def __init__(self, name="AxiLoadTransaction"):
        super().__init__(name)

        self.arready_delay = 0
        self.rburst_delay = 0
        self.rvalid_delay = 7*[0]

    def __str__(self):
        return (
            f"arready_delay={self.arready_delay}, "
            f"rburst_delay={self.rburst_delay}, "
            f"rvalid_delay={self.rvalid_delay}"
        )

    def __repr__(self):
        return f"{type(self).__name__}({self})"

    def randomize(self) -> None:
        self.arready_delay = random.choices(
            [0, random.randint(1,3), random.randint(4,10)],
            weights = [70, 25, 5]
        )[0]

        self.rburst_delay = random.choices(
            [0, random.randint(1,5), random.randint(6,30)],
            weights = [20, 50, 30]
        )[0]

        self.rvalid_delay = [random.choices(
            [0, random.randint(1,5), random.randint(6,30)],
            weights = [85, 13, 2]
        )[0] for _ in range(7)]