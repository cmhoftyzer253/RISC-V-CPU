import random
from enum import Enum, auto
from pyuvm import uvm_sequence

from ICacheBaseTest import MEMSIZE
from ICacheCommandTransaction import ICacheCommandTransaction

class TargetPcMode(Enum):
    LOOP = auto()
    NEAR = auto()
    HOT = auto()
    CONFLICT = auto()
    FAR = auto()

class ICacheCommandSequence(uvm_sequence):
    def __init__(self, name="ICacheCommandSequence"):
        super().__init__(name)

        self.num_commands = 1000
        self.start_pc = 0

    async def body(self):
        hotlines, conflictlines = self.build_linepools()
        next_pc = self.start_pc
        last_pc = None

        for _ in range(self.num_commands):
            cmd = ICacheCommandTransaction.create("cmd")

            await self.start_item(cmd)
            cmd.randomize()

            if cmd.flush is None:
                cmd.pc = next_pc
            else:
                targetpc_mode = random.choices(
                    [TargetPcMode.LOOP, TargetPcMode.NEAR, TargetPcMode.HOT, TargetPcMode.CONFLICT, TargetPcMode.FAR],
                    weights=[15, 10, 20, 40, 15]
                )[0]

                if last_pc is None and targetpc_mode in (TargetPcMode.LOOP, TargetPcMode.NEAR):
                    targetpc_mode = TargetPcMode.FAR

                match targetpc_mode:
                    case TargetPcMode.LOOP:
                        cmd.pc = last_pc - 4*random.randint(1, 20)
                    case TargetPcMode.NEAR:
                        cmd.pc = (last_pc & ~0x3F) | cmd.pc
                    case TargetPcMode.HOT:
                        cmd.pc = random.choice(hotlines) | cmd.pc
                    case TargetPcMode.CONFLICT:
                        cmd.pc = random.choice(conflictlines) | cmd.pc
                    case TargetPcMode.FAR:
                        cmd.pc = (random.randrange(MEMSIZE >> 6) << 6) | cmd.pc
                    case _:
                        raise RuntimeError(f"COMMAND_SEQUENCE: invalid TargetPcMode {targetpc_mode}")

                cmd.pc = cmd.pc % MEMSIZE

            last_pc = cmd.pc
            next_pc = (cmd.pc + 4) % MEMSIZE
            await self.finish_item(cmd)

    def build_linepools(self) -> tuple[list[int], list[int]]:
        num_hotlines = random.randint(4, 8)
        hotlines = [hotline << 6 for hotline in random.sample(range(MEMSIZE >> 6), num_hotlines)]

        conflictset = random.randrange(64)
        conflict_lines = [(tag << 12) | (conflictset << 6) for tag in random.sample(range(MEMSIZE >> 12), random.randint(10, 12))]

        return hotlines, conflict_lines