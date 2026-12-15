import cocotb
from cocotb.triggers import RisingEdge, FallingEdge, ReadOnly
from pyuvm import ConfigDB, uvm_sequence

from DCacheAxiLoadSequence import DCacheAxiLoadSequence
from DCacheAxiStoreSequence import DCacheAxiStoreSequence
from DCacheCommandSequence import DCacheCommandSequence
from DCacheMControlSequence import DCacheMControlSequence
from DCacheResetSequence import DCacheResetSequence
from DCacheVirtualSequencer import DCacheVirtualSequencer

class DCacheVirtualSequence(uvm_sequence):
    def __init__(self, name="DCacheVirtualSequence"):
        super().__init__(name)

    async def body(self):
        if not isinstance(self.sequencer, DCacheVirtualSequencer):
            raise TypeError("DCacheVirtualSequence requires DCacheVirtualSequencer")

        seqr = self.sequencer
        dut = ConfigDB().get(seqr, "", "dut", default=None)
        if dut is None:
            raise RuntimeError("VIRTUAL_SEQUENCE: Failed to get dut")

        axiload_sequence = DCacheAxiLoadSequence.create("axiload_sequence")
        axistore_sequence = DCacheAxiStoreSequence.create("axistore_sequence")
        cmd_sequence = DCacheCommandSequence.create("cmd_sequence")
        mcontrol_sequence = DCacheMControlSequence.create("mcontrol_sequence")
        reset_sequence = DCacheResetSequence.create("reset_sequence")

        background_tasks = [
            cocotb.start_soon(axiload_sequence.start(seqr.axiload_sequencer)),
            cocotb.start_soon(axistore_sequence.start(seqr.axistore_sequencer)),
            cocotb.start_soon(mcontrol_sequence.start(seqr.mcontrol_sequencer)),
        ]
        reset_task = cocotb.start_soon(reset_sequence.start(seqr.reset_sequencer))

        try:
            await cmd_sequence.start(seqr.cmd_sequencer)

            reset_task.cancel()
            await self.drain_cmd(dut)

        finally:
            reset_task.cancel()
            for task in background_tasks:
                task.cancel()

    async def drain_cmd(self, dut):
        while dut.resetn.value != 1:
            await RisingEdge(dut.resetn)

        await FallingEdge(dut.clk)
        await ReadOnly()

        while not (
            dut.resetn.value == 1 and int(dut.dc_valid_i.value) == 0 and int(dut.dc_ready_o.value) == 1 and int(dut.dc_advance_i.value) == 1):
            await FallingEdge(dut.clk)
            await ReadOnly()

        await RisingEdge(dut.clk)

