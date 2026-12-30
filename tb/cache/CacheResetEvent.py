from pyuvm import uvm_transaction

class CacheResetEvent(uvm_transaction):
    def __init__(self, name="CacheResetEvent"):
        super().__init__(name)

        self.reset_time = 0

    def __str__(self):
        return f"reset_time={self.reset_time}"

    def __repr__(self):
        return f"{type(self).__name__}({self})"