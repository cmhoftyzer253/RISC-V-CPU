VERILATOR 			?= verilator
VIVADO 				?= vivado 
JOBS 				?= 
BUILD_ARGS 			?= 

RTL_PKG_SRCS		:= rtl/utils/cpu_defines.sv rtl/utils/cpu_types.sv rtl/utils/cpu_utils.sv
TESTS 				:= dcache icache

.PHONY: lint lint-strict lint-top lint-strict-top lint-core lint-strict-core lint-bus lint-strict-bus \
		project synth impl bit clean-vivado \
		test list-tests clean-sim clean \
		$(addprefix test-,$(TESTS)) $(addprefix clean-test-,$(TESTS))

# Linting
# -----------------------------------------------------------------------------------------------------------------------
lint: lint-top

lint-strict: lint-strict-top

lint-top:
	python3 scripts/lint.py top --verilator $(VERILATOR)

lint-strict-top:
	python3 scripts/lint.py top --strict --verilator $(VERILATOR)
	
lint-core:
	python3 scripts/lint.py core --verilator $(VERILATOR)

lint-strict-core:
	python3 scripts/lint.py core --strict --verilator $(VERILATOR)

lint-bus:
	python3 scripts/lint.py bus --verilator $(VERILATOR)

lint-strict-bus:
	python3 scripts/lint.py bus --strict --verilator $(VERILATOR)

# Create tests
# -----------------------------------------------------------------------------------------------------------------------
VIVADOPATH			?= /mnt/c/Xilinx/Vivado/2024.2
XPMMEM_MODEL		:= $(VIVADOPATH)/data/ip/xpm/xpm_memory/hdl/xpm_memory.sv

dcache_TOP			:= d_cache
dcache_SOURCES		:= sim/verilator/lint.vlt $(RTL_PKG_SRCS) $(XPMMEM_MODEL) rtl/mem/d_cache.sv
dcache_PYTHONPATHS	:= tb/cache/dcache tb/cache
dcache_MODULES 		:= DCacheTestbench
dcache_EXTRA_ARGS	:= --timing

icache_TOP			:= i_cache
icache_SOURCES 		:= sim/verilator/lint.vlt $(RTL_PKG_SRCS) $(XPMMEM_MODEL) rtl/fetch/i_cache.sv
icache_PYTHONPATHS	:= tb/cache/icache tb/cache
icache_MODULES 		:= ICacheTestbench
icache_EXTRA_ARGS	:= --timing

# Vivado flow
# -----------------------------------------------------------------------------------------------------------------------
XPR 		:= build/vivado/riscv_cpu.xpr 
VIVADO_RUN 	= $(VIVADO) -mode batch -notrace -log build/logs/$@.log -journal build/logs/$@.jou
JOBS_ARG 	:= $(if $(JOBS), -jobs $(JOBS))

$(XPR): scripts/project.tcl rtl/rtl.f $(wildcard ip/*.tcl) $(wildcard ip/*.prj) $(wildcard fpga/*.xdc)
	@mkdir -p build/logs
	$(VIVADO) -mode batch -notrace -log build/logs/project.log -journal build/logs/project.jou -source scripts/project.tcl

project: $(XPR)

synth impl bit: $(XPR)
	@mkdir -p build/logs
	$(VIVADO_RUN) -source scripts/build.tcl -tclargs -to $@ $(JOBS_ARG) $(BUILD_ARGS)

clean-vivado:
	rm -rf build/vivado build/reports build/logs build/riscv_cpu.bit build/riscv_cpu.ltx .Xil

# Cocotb simulation
# -----------------------------------------------------------------------------------------------------------------------
SIM 					?= verilator
WAVES 					?= 0
WAVE_FORMAT 			?= fst
TEST_FILTER 			?= 
TEST_MODULES 			?=
COCOTB_ARGS 			?=
SIM_BUILD_DIR 			?= $(HOME)/sim_build
SIM_EXTRA_ARGS 			?= -I$(abspath rtl/utils) $(if $(filter verilator,$(SIM)),-Wno-fatal)

VERILATOR_WAVE_ARGS 	:= $(if $(filter 1 true yes,$(WAVES)), $(if $(filter vcd,$(WAVE_FORMAT)),--trace --trace-structs,--trace --trace-fst --trace-structs))

EMPTY 					:=
SPACE 					:= $(EMPTY) $(EMPTY)
JOIN_COLON 				= $(subst $(SPACE),:,$(strip $(1)))

define ADD_TEST_SUITE
test-$(1):
	@COCOTB_MK=$$$$(cocotb-config --makefiles 2>/dev/null); \
	if [ -z "$$$$COCOTB_MK" ]; then \
		echo "Error: cocotb-config not found in PATH. Activate your WSL venv first."; \
		exit 1; \
	fi; \
	 $(if $(filter $(XPMMEM_MODEL),$($(1)_SOURCES)),if [ ! -f "$(XPMMEM_MODEL)" ]; then echo "Error: AMD XPM model not found at $(XPMMEM_MODEL). Override VIVADOPATH=<path>."; exit 1; fi;) \
	BUILD_DIR="$(abspath $(SIM_BUILD_DIR)/$(1))"; \
	mkdir -p "$$$$BUILD_DIR"; \
	cd "$$$$BUILD_DIR" && \
	PYTHONPATH="$(call JOIN_COLON,$(abspath $($(1)_PYTHONPATHS)))$$$$(if [ -n "$$$$PYTHONPATH" ]; then echo ":$$$$PYTHONPATH"; fi)" \
	$(MAKE) -f "$$$$COCOTB_MK/Makefile.sim" \
		SIM="$(SIM)" \
		TOPLEVEL_LANG=verilog \
		TOPLEVEL="$($(1)_TOP)" \
		VERILOG_SOURCES="$(abspath $($(1)_SOURCES))" \
		COCOTB_TEST_MODULES="$(if $(TEST_MODULES),$(TEST_MODULES),$($(1)_MODULES))" \
		SIM_BUILD="$$$$BUILD_DIR" \
		COCOTB_RESULTS_FILE="$$$$BUILD_DIR/results.xml" \
		EXTRA_ARGS="$(SIM_EXTRA_ARGS) $(if $(filter verilator,$(SIM)),$(VERILATOR_WAVE_ARGS)) $($(1)_EXTRA_ARGS)" \
		$(if $(TEST_FILTER),COCOTB_TEST_FILTER="$(TEST_FILTER)") \
		$(COCOTB_ARGS)

clean-test-$(1):
	rm -rf "$(abspath $(SIM_BUILD_DIR)/$(1))"
endef

$(foreach t,$(TESTS),$(eval $(call ADD_TEST_SUITE,$(t))))

test: $(addprefix test-,$(TESTS))

list-tests:
	@echo "Registered test suites: $(TESTS)"

clean-sim:
	rm -rf "$(abspath $(SIM_BUILD_DIR))"

clean: clean-vivado clean-sim