import random
from enum import Enum, auto
from pyuvm import uvm_sequence_item

class CacheOp(Enum):
    LOAD = auto()
    STORE = auto()
    CLEAN = auto()

class DCacheCommandTransaction(uvm_sequence_item):
    def __init__(self, name="DCacheCommandTransaction"):
        super().__init__(name)

        self.op = CacheOp.LOAD
        self.addr = 0
        self.data = 0
        self.mask = 0xFF

        self.valid_delay = 0

    def __str__(self):
        if self.op == CacheOp.LOAD:
            return (
                f"op=LOAD, "
                f"addr=0x{self.addr:016x}, "
                f"valid_delay={self.valid_delay}"
            )

        elif self.op == CacheOp.STORE:
            return (
                f"op=STORE, "
                f"addr=0x{self.addr:016x}, "
                f"data=0x{self.data:016x}, "
                f"mask=0x{self.mask:02x}, "
                f"valid_delay={self.valid_delay}"
            )

        elif self.op == CacheOp.CLEAN:
            return (
                f"op=CLEAN, "
                f"valid_delay={self.valid_delay}"
            )

    def __repr__(self):
        return f"{type(self).__name__}({self})"

    def __eq__(self, rhs):
        if not isinstance(rhs, DCacheCommandTransaction):
            return NotImplemented
        
        if self.op == CacheOp.LOAD:
            return (
                self.op == rhs.op and
                self.addr == rhs.addr
            )

        elif self.op == CacheOp.STORE:
            return (
                self.op == rhs.op and
                self.addr == rhs.addr and
                self.data == rhs.data and
                self.mask == rhs.mask
            )

        elif self.op == CacheOp.CLEAN:
            return (
                self.op == rhs.op
            )

    def randomize(self) -> None:
        self.op = random.choices(
            [CacheOp.LOAD, CacheOp.STORE, CacheOp.CLEAN],
            weights=[100, 99, 1]
        )[0]

        self.valid_delay = random.choices(
            [0, random.randint(1,3), random.randint(4,10)],
            weights=[75, 20, 5]
        )[0]
        
        if self.op == CacheOp.CLEAN:
            return

        bytesize = random.choice([1, 2, 4, 8])
        byteoffset = random.randrange(0, 8, bytesize)
        rawdata = random.getrandbits(8 * bytesize)

        self.addr = byteoffset
        self.mask = ((1 << bytesize) - 1) << byteoffset
        self.data = 0
        for bytelane in range(8 // bytesize):
            self.data |= rawdata << (8 * bytesize * bytelane)
