import cocotb
from cocotb.clock import Clock
from pyuvm import ConfigDB, uvm_root

from ICacheRandomTest import ICacheRandomTest

@cocotb.test()
async def ICacheTestbench(dut):
    dut.clk.value = 0
    dut.resetn.value = 0

    dut.resetn_q_i.value = 0

    dut.pc_i.value = 0

    dut.ifu_ready_i.value = 1

    dut.arready_i.value = 0
    dut.rid_i.value = 0
    dut.rdata_i.value = 0
    dut.rresp_i.value = 0
    dut.rlast_i.value = 0
    dut.rvalid_i.value = 0

    dut.flush_i.value = 0
    dut.stop_fillline_i.value = 0
    dut.invalidate_i.value = 0

    ConfigDB().set(None, "*", "dut", dut)

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start(start_high=False)

    try:
        await uvm_root().run_test(
            ICacheRandomTest,
            keep_set={ConfigDB}
        )

    finally:
        clock.stop()