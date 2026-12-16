# D-cache simulation

Run these commands in Ubuntu/WSL2 from the repository root. Verilator 5.054
and the AMD XPM source shipped with Vivado 2024.2 are the selected tool versions.
Python 3.10 or later is required by the testbench.

## Python environment

```bash
sudo apt install python3-venv python3-dev
python3 -m venv ~/.venvs/riscv
source ~/.venvs/riscv/bin/activate
python -m pip install -r requirements-sim.txt
```

In a VS Code WSL window, select `~/.venvs/riscv/bin/python`.

## Run

```bash
make test-dcache
make test-dcache SEED=123
make test-dcache SEED=123 WAVES=1 JOBS=4
```

The entry point is `DCacheTestbench.DCacheTestbench`, which runs
`DCacheRandomTest`. Its command count and reset/backpressure policies remain
defined by the Python sequences.

By default the root target runs cocotb in
`~/sim_build/RISC-V-CPU/dcache`. Generated C++, the executable, results.xml
and optional dump.fst stay on the WSL filesystem even if the sources live on C:.
Traced and untraced executables have separate build directories. Results and
waveforms in the run directory are overwritten on subsequent runs. Use a
different DCACHE_RUN_DIR for separate checkouts or concurrent simulations.

```bash
make test-dcache DCACHE_RUN_DIR="$HOME/sim_build/dcache-seed-123" SEED=123 WAVES=1
```

## AMD memory source

The default installation is `/mnt/c/Xilinx/Vivado/2024.2`. Override it with:

```bash
make test-dcache VIVADO_HOME=/path/to/Vivado/2024.2
```

Alternatively set XPM_MEMORY to the full path of xpm_memory.sv. The source list
uses the AMD model directly and excludes sim/verilator/xpm_memory_sdpram.sv.
Do not copy the vendor model into this repository. Existing lint and Vivado
targets keep their current source lists.

## Results and limitations

A passing invocation requires cocotb's results check to pass, including the
scoreboard's check phase. A run that stalls will need interruption; this change
does not add a test timeout or modify the sequence policies.

The AMD model currently emits vendor width, timing and deprecation warnings;
warnings are nonfatal, while errors still fail the build. The existing RTL-only
lint flow remains useful for reviewing project warnings separately.

The Makefile integration and Python imports can be checked independently, but
a full WSL/Verilator run is still required to establish that this testbench
passes with AMD's model.
