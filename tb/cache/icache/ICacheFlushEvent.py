import random
from pyuvm import uvm_transaction

class ICacheFlushTransaction(uvm_transaction):
    def __init__(self, name="ICacheFlushTransaction"):
        super().__init__(name)

        self.flush_delay = 0
        self.flush_len = 1

    def __str__(self):
        return (
            f"flush_delay={self.flush_delay}, "
            f"flush_len={self.flush_len}"
        )

    def __repr__(self):
        return f"{type(self).__name__}({self})"

    #TODO
    def randomize(self) -> None:
        pass