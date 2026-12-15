import random
from pyuvm import uvm_sequence_item

UNTIL_RESPONSE = -1

class DCacheMControlTransaction(uvm_sequence_item):
    def __init__(self, name="DCacheMControlTransaction"):
        super().__init__(name)

        self.stop_cacheop = False
        self.dc_advance_delay = 0

    def __str__(self):
        dc_advance_delay_str = "UNTIL_RESPONSE" if self.dc_advance_delay == UNTIL_RESPONSE else self.dc_advance_delay

        return (
            f"stop_cacheop={self.stop_cacheop}, "
            f"dc_advance_delay={dc_advance_delay_str}"
        )

    def __repr__(self):
        return f"{type(self).__name__}({self})"

    def randomize(self) -> None:
        self.stop_cacheop, self.dc_advance_delay = random.choices(
            [
                (False, 0),
                (False, UNTIL_RESPONSE),
                (True, 0),
                (True, 1),
                (True, random.randint(3, 20))
            ],
            weights=[70, 15, 7, 3, 5],
        )[0]