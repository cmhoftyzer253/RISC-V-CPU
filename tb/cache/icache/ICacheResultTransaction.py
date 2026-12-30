from enum import Enum, auto
from pyuvm import uvm_transaction

class CmdOutcome(Enum):
    COMPLETED = auto()
    STOPPED = auto()
    FLUSHED = auto()
    INVALIDATE = auto()
    RESET = auto()

class ICacheResultTransaction(uvm_transaction):
    def __init__(self, name="ICacheResultTransaction"):
        super().__init__(name)

        self.outcome = CmdOutcome.COMPLETED
        self.instr = None
        self.pcF = None
        self.cmd_start = 0
        self.cmd_end = 0

    def __str__(self):
        instr_str = None if self.instr is None else f"0x{self.instr:016x}"
        pcF_str = None if self.pcF is None else f"0x{self.pcF:016x}"

        return (
            f"outcome={self.outcome.name}, "
            f"instr={instr_str}, "
            f"pcF={pcF_str}, "
            f"cmd_start={self.cmd_start}, "
            f"cmd_end={self.cmd_end}"
        )

    def __repr__(self):
        return f"{type(self).__name__}({self})"

    