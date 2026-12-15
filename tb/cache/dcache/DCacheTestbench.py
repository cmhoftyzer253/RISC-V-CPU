import cocotb
from cocotb.clock import Clock
from pyuvm import ConfigDB, uvm_root

from DCacheRandomTest import DCacheRandomTest

@cocotb.test()
async def DCacheTestbench(dut):
    dut.clk.value = 0
    dut.resetn.value = 0

    dut.dc_valid_i.value = 0
    dut.dc_data_i.value = 0
    dut.dc_ls_i.value = 0
    dut.dc_addr_i.value = 0
    dut.dc_mask_i.value = 0

    dut.dc_advance_i.value = 1

    dut.arready_i.value = 0
    dut.rid_i.value = 0
    dut.rdata_i.value = 0
    dut.rresp_i.value = 0
    dut.rlast_i.value = 0
    dut.rvalid_i.value = 0

    dut.awready_i.value = 0
    dut.wready_i.value = 0
    dut.bresp_i.value = 0
    dut.bvalid_i.value = 0
    dut.bid_i.value = 0

    dut.stop_cacheop_i.value = 0
    dut.clean_i.value = 0

    ConfigDB().set(None, "*", "dut", dut)

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start(start_high=False)

    try:
        await uvm_root().run_test(
            DCacheRandomTest,
            keep_set={ConfigDB},
        )

    finally:
        clock.stop()