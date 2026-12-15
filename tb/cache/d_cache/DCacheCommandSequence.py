import random
from enum import Enum, auto
from pyuvm import uvm_sequence

from DCacheBaseTest import MEMSIZE
from DCacheCommandTransaction import DCacheCommandTransaction, CacheOp

class AddrMode(Enum):
    REPEAT_DOUBLEWORD = auto()
    REPEAT_LINE = auto()
    HOT_LINE = auto()
    CONFLICT_LINE = auto()
    RANDOM_LINE = auto()

class DCacheCommandSequence(uvm_sequence):
    def __init__(self, name="DCacheCommandSequence"):
        super().__init__(name)

        self.num_commands = 1000

    async def body(self):
        hotlines, conflictlines = self.build_linepools()
        prevupperaddr = None

        for _ in range(self.num_commands):
            cmd = DCacheCommandTransaction.create("cmd")

            await self.start_item(cmd)
            cmd.randomize()

            if cmd.op != CacheOp.CLEAN:
                addrmode = random.choices(
                    [AddrMode.REPEAT_DOUBLEWORD, AddrMode.REPEAT_LINE, AddrMode.HOT_LINE, AddrMode.CONFLICT_LINE, AddrMode.RANDOM_LINE],
                    weights=[15, 10, 25, 30, 20]
                )[0]

                if prevupperaddr is None and addrmode in (AddrMode.REPEAT_DOUBLEWORD, AddrMode.REPEAT_LINE):
                    addrmode = AddrMode.RANDOM_LINE

                match addrmode:
                    case AddrMode.REPEAT_DOUBLEWORD:
                        upperaddr = prevupperaddr
                    case AddrMode.REPEAT_LINE:
                        upperaddr = (prevupperaddr & ~0x3F) | (random.randrange(8) << 3)
                    case AddrMode.HOT_LINE:
                        upperaddr = random.choice(hotlines) | (random.randrange(8) << 3)
                    case AddrMode.CONFLICT_LINE:
                        upperaddr = random.choice(conflictlines) | (random.randrange(8) << 3)
                    case AddrMode.RANDOM_LINE:
                        upperaddr = random.randrange(MEMSIZE >> 3) << 3
                    case _:
                        raise RuntimeError(f"COMMAND_SEQUENCE: invalid AddrMode {addrmode}")

                if addrmode in (AddrMode.REPEAT_DOUBLEWORD, AddrMode.REPEAT_LINE):
                    cmd.valid_delay = 0

                prevupperaddr = upperaddr
                cmd.addr = upperaddr | cmd.addr

            await self.finish_item(cmd)

    def build_linepools(self) -> tuple[list[int], list[int]]:
        num_hotlines = random.randint(4, 8)
        hotlines = [hotline << 6 for hotline in random.sample(range(MEMSIZE >> 6), num_hotlines)]

        conflictsets = random.sample(range(64), 2)
        conflict_lines = [(tag << 12) | (setindex << 6) for setindex in conflictsets for tag in random.sample(range(MEMSIZE), random.randint(10,12))]

        return hotlines, conflict_lines