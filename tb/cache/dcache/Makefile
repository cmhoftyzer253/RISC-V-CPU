# Invoke through "make test-dcache" at the repository root.
.DEFAULT_GOAL := sim

REPO_ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../../..)

SIM := verilator
TOPLEVEL_LANG := verilog
COCOTB_TOPLEVEL := d_cache
COCOTB_TEST_MODULES := DCacheTestbench

VIVADO_HOME ?= /mnt/c/Xilinx/Vivado/2024.2
XPM_MEMORY ?= $(VIVADO_HOME)/data/ip/xpm/xpm_memory/hdl/xpm_memory.sv
VERILATOR ?= verilator
JOBS ?= 2
SEED ?= 1
WAVES ?= 0

# Separate traced/untraced builds: changing WAVES must rebuild the executable.
SIM_BUILD ?= $(CURDIR)/build-waves-$(WAVES)
COCOTB_RESULTS_FILE := $(CURDIR)/results.xml
export COCOTB_RANDOM_SEED := $(SEED)

# The existing testbench uses sibling imports and shared cache helpers.
export PYTHONPATH := $(REPO_ROOT)/tb/cache/dcache:$(REPO_ROOT)/tb/cache:$(REPO_ROOT)$(if $(PYTHONPATH),:$(PYTHONPATH))

VERILOG_INCLUDE_DIRS := $(REPO_ROOT)/rtl/utils
VERILOG_SOURCES := \
    $(REPO_ROOT)/rtl/utils/cpu_defines.sv \
    $(REPO_ROOT)/rtl/utils/cpu_types.sv \
    $(REPO_ROOT)/rtl/utils/cpu_utils.sv \
    $(XPM_MEMORY) \
    $(REPO_ROOT)/rtl/mem/d_cache.sv

# AMD's implementation replaces the simulation stub; never include both.
COMPILE_ARGS += --timing --sched-zero-delay -Wno-fatal
BUILD_ARGS += -j$(JOBS)
CUSTOM_COMPILE_DEPS += $(REPO_ROOT)/tb/cache/dcache/Makefile
CUSTOM_COMPILE_DEPS += $(wildcard $(REPO_ROOT)/rtl/utils/*.svh)

ifeq ($(WAVES),1)
    COMPILE_ARGS += --trace-fst --trace-structs
    SIM_ARGS += --trace
endif

ifeq ($(wildcard $(XPM_MEMORY)),)
    $(error AMD XPM model not found at $(XPM_MEMORY); set VIVADO_HOME or XPM_MEMORY)
endif

VERILATOR_PATH := $(shell command -v "$(VERILATOR)" 2>/dev/null)
ifeq ($(VERILATOR_PATH),)
    $(error Verilator not found: $(VERILATOR))
endif
VERILATOR_BIN_DIR := $(patsubst %/,%,$(dir $(VERILATOR_PATH)))

COCOTB_MAKEFILES := $(shell cocotb-config --makefiles 2>/dev/null)
ifeq ($(COCOTB_MAKEFILES),)
    $(error cocotb-config not found; activate the WSL simulation virtual environment)
endif

include $(COCOTB_MAKEFILES)/Makefile.sim
