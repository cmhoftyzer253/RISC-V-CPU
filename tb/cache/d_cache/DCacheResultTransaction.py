from enum import Enum, auto
from pyuvm import uvm_transaction

class CmdOutcome(Enum):
    COMPLETED = auto()
    STOPPED = auto()
    RESET = auto()

class DCacheResultTransaction(uvm_transaction):
    def __init__(self, name="DCacheResultTransaction"):
        super().__init__(name)

        self.outcome = CmdOutcome.COMPLETED
        self.loaddata = None
        self.cmd_start = 0
        self.cmd_end = 0

    def __str__(self):
        loaddata_str = None if self.loaddata is None else f"0x{self.loaddata:016x}"

        return (
            f"outcome={self.outcome.name}, "
            f"loaddata={loaddata_str}, "
            f"cmd_start={self.cmd_start}, "
            f"cmd_end={self.cmd_end}"
        )

    def __repr__(self):
        return f"{type(self).__name__}({self})"