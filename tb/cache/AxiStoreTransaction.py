import random
from pyuvm import uvm_sequence_item

class AxiStoreTransaction(uvm_sequence_item):
    def __init__(self, name="AxiStoreTransaction"):
        super().__init__(name)

        self.awready_delay = 0
        self.wready_delay = 8*[0]
        self.bvalid_delay = 0

    def __str__(self):
        return (
            f"awready_delay={self.awready_delay}, "
            f"wready_delay={self.wready_delay}, "
            f"bvalid_delay={self.bvalid_delay}"
        )

    def __repr__(self):
        return f"{type(self).__name__}({self})"

    def randomize(self) -> None:
        self.awready_delay = random.choices(
            [0, random.randint(1,3), random.randint(4,10)],
            weights = [70, 25, 5]
        )[0]

        self.wready_delay = [random.choices(
                [0, random.randint(1,3), random.randint(4,10)],
                weights = [70, 25, 5]
            )[0] for _ in range(8)]

        self.bvalid_delay = random.choices(
            [0, random.randint(1,5), random.randint(6,30)],
            weights = [20, 50, 30]
        )[0]