import random
from pyuvm import uvm_sequence_item

class ICacheFControlTransaction(uvm_sequence_item):
    def __init__(self, name="ICacheFControlTransaction"):
        super().__init__(name)

        self.stop_fillline = False
        self.ready_delay = 0

    def __str__(self):
        return (
            f"stop_fillline={self.stop_fillline}, "
            f"ready_delay={self.ready_delay}"
        )

    def __repr__(self):
        return f"{type(self).__name__}({self})"

    def randomize(self) -> None:
        self.stop_fillline = random.random() < 0.05

        self.ready_delay = random.choices(
            [0, random.randint(1, 2), random.randint(3, 15), random.randint(16, 50)],
            weights = [70, 18, 8, 4]
        )[0]