# Physical constraints deliberately not assigned

Target A currently selects a purchased AVR UART endpoint, not a specific FPGA
board. The portable PRBS7/checker RTL is a verification building block. It has no
board I/O, vendor constraints, serial PHY, synchronizer or transceiver interface.
A future FPGA selection must supply official package pin/voltage/bank/clock
constraints; no guessed pin assignments or empty constraints file is delivered.
