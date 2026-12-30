#!/bin/sh
# Copyright © 2026 Kadhiravan EG. All Rights Reserved.
# Independent Target A and FPGA controls, shared with hosted CI.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
cd "$root"
scratch=$(mktemp -d "${TMPDIR:-/tmp}/oma-digital.XXXXXX")
trap 'rm -rf -- "$scratch"' EXIT HUP INT TERM
cc -O2 -std=c11 -Wall -Wextra -Werror -fsanitize=undefined -Ifirmware/include \
    firmware/src/oma_protocol.c firmware/tests/insertion_sweep.c -o "$scratch/insertion"
"$scratch/insertion"
for top in tb_prbs7 tb_prbs7_phase; do
    if [ -n "${OMA_IVERILOG_LIBDIR:-}" ]; then
        iverilog -B "$OMA_IVERILOG_LIBDIR" -g2012 -s "$top" -o "$scratch/$top.vvp" \
            fpga/rtl/oma_prbs7.v "fpga/testbench/$top.v"
        vvp -M "$OMA_IVERILOG_LIBDIR" "$scratch/$top.vvp"
    else
        iverilog -g2012 -s "$top" -o "$scratch/$top.vvp" \
            fpga/rtl/oma_prbs7.v "fpga/testbench/$top.v"
        vvp "$scratch/$top.vvp"
    fi
done
