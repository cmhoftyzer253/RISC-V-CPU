from pyuvm import uvm_transaction

class AxiLoadBurst(uvm_transaction):
    def __init__(self, name="AxiLoadBurst"):
        super().__init__(name)

        self.araddr = 0
        self.burst_start = 0
        self.burst_end = 0

    def __str__(self):
        return (
            f"araddr=0x{self.araddr:016x}, "
            f"burst_start={self.burst_start}, "
            f"burst_end={self.burst_end}"
        )

    def __repr__(self):
        return f"{type(self).__name__}{self})"

    def __eq__(self, rhs):
        if not isinstance(rhs, AxiLoadBurst):
            return NotImplemented

        return self.araddr == rhs.araddr