from pyuvm import uvm_transaction

class CacheInvalidateEvent(uvm_transaction):
    def __init__(self, name="CacheInvalidateEvent"):
        super().__init__(name)

        self.invalidate_time = 0

    def __str__(self):
        return f"invalidate_time={self.invalidate_time}"

    def __repr__(self):
        return f"{type(self).__name__}({self})"