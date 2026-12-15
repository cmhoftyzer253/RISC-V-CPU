import random
from pyuvm import ConfigDB, uvm_test

from DCacheEnv import DCacheEnv

MEMSIZE = 0x0010_0000

class DCacheBaseTest(uvm_test):    
    def build_phase(self):
        super().build_phase()

        mem = {addr: random.getrandbits(64) for addr in range(0, MEMSIZE, 8)}

        ConfigDB().set(None, "*", "mem", mem)
        ConfigDB().set(None, "*", "model_mem", dict(mem))

        self.env = DCacheEnv.create("env", self)