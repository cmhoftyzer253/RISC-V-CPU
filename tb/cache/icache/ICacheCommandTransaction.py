import random
from pyuvm import uvm_sequence_item

class ICacheCommandTransaction(uvm_sequence_item):
    def __init__(self, name="ICacheCommandTransaction"):
        super().__init__(name)

