from enum import Enum, auto
from pyuvm import uvm_transaction

class StatusEnum(Enum):
    H = auto()
    R = auto()
    D = auto()

class DCacheResponseTransaction(uvm_transaction):
    def __init__(self, name="CacheResponseTransaction"):
        super().__init__(name)

        self.accesstype = StatusEnum.H
        self.loaddata = None
        self.refilladdr = None
        self.writebackaddr = None
        self.writebackdata = None

    def __str__(self):
        return(
            f"Access type: {self.accesstype.name}\n"
            f"Loaddata: {self.printhex(self.loaddata)}\n"
            f"Refill Address: {self.printhex(self.refilladdr)}\n"
            f"Writeback Address: {self.printhex(self.writebackaddr)}\n"
            f"Writeback Data: {'None' if self.writebackdata is None else ' '.join(f'{v:016x}' for v in self.writebackdata)}"
        )

    @staticmethod
    def printhex(value):
        return None if value is None else f"{value:016x}"

    def __eq__(self, rhs):
        if not isinstance(rhs, DCacheResponseTransaction):
            return NotImplemented

        return (
            self.accesstype == rhs.accesstype and
            self.loaddata == rhs.loaddata and 
            self.refilladdr == rhs.refilladdr and
            self.writebackaddr == rhs.writebackaddr and
            self.writebackdata == rhs.writebackdata
        )