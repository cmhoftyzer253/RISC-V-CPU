import cocotb
from cocotb.triggers import FallingEdge, ClockCycles
from pyuvm import ConfigDB, uvm_sequence

from ICacheAxiLoadSequence import ICacheAxiLoadSequence
from ICacheCommandSequence import ICacheCommandSequence
from ICacheFControlSequence import ICacheFControlSequence
from ICacheFinalResetSequence import ICacheFinalResetSequence
from ICacheInvalidateSequence import ICacheInvalidateSequence
from ICacheResetSequence import ICacheResetSequence
from ICacheVirtualSequencer import ICacheVirtualSequencer

class ICacheVirtualSequence(uvm_sequence):
    def __init__(self, name="ICacheVirtualSequence"):
        super().__init__(name)

    async def body(self):
        if not isinstance(self.sequencer, ICacheVirtualSequencer):
            raise TypeError("ICacheVirtualSequence requires ICacheVirtualSequencer")

        seqr = self.sequencer
        dut = ConfigDB().get(seqr, "", "dut", default=None)
        if dut is None:
            raise RuntimeError("VIRTUAL_SEQUENCE: failed to get dut")

        axiload_sequence = ICacheAxiLoadSequence.create("axiload_sequence")
        cmd_sequence = ICacheCommandSequence.create("cmd_sequence")
        fcontrol_sequence = ICacheFControlSequence.create("fcontrol_sequence")
        invalidate_sequence = ICacheInvalidateSequence.create("invalidate_sequence")
        reset_sequence = ICacheResetSequence.create("reset_sequence")

        background_tasks = [
            cocotb.start_soon(axiload_sequence.start(seqr.axiload_sequencer)),
            cocotb.start_soon(fcontrol_sequence.start(seqr.fcontrol_sequencer)),
            cocotb.start_soon(invalidate_sequence.start(seqr.invalidate_sequencer)),
        ]
        reset_task = cocotb.start_soon(reset_sequence.start(seqr.reset_sequencer))

        try:
            await cmd_sequence.start(seqr.cmd_sequencer)

            reset_sequence.running = False
            await reset_task

            final_reset_sequence = ICacheFinalResetSequence.create("final_reset_sequence")
            background_tasks.append(cocotb.start_soon(final_reset_sequence.start(seqr.reset_sequencer)))

            await FallingEdge(dut.resetn)
            await ClockCycles(dut.clk, 3)

        finally:
            reset_task.cancel()
            for task in background_tasks:
                task.cancel()