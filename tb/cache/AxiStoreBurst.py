from pyuvm import uvm_transaction

class AxiStoreBurst(uvm_transaction):
    def __init__(self, name="AxiStoreBurst"):
        super().__init__(name)

        self.awaddr = 0
        self.wdata = []
        self.burst_start = 0
        self.burst_end = 0

    def __str__(self):
        wdata_str = ", ".join(f"0x{w:016x}" for w in self.wdata)

        return (
            f"awaddr=0x{self.awaddr:016x}, "
            f"wdata={[wdata_str]}, "
            f"burst_start={self.burst_start}, "
            f"burst_end={self.burst_end}"
        )

    def __repr__(self):
        return f"{type(self).__name__}({self})"

    def __eq__(self, rhs):
        if not isinstance(rhs, AxiStoreBurst):
            return NotImplemented

        return (
            self.awaddr == rhs.awaddr and
            self.wdata == rhs.wdata
        )