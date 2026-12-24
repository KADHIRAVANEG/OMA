#!/bin/sh
# Copyright © 2026 Kadhiravan EG. All Rights Reserved.
# Refresh local firmware evidence only after both independent build checks pass.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
scratch=$(mktemp -d "$root/docs/verification/.firmware-checks.XXXXXX")
trap 'rm -rf -- "$scratch"' EXIT HUP INT TERM
cd "$root/firmware"
if ! {
    printf '%s\n' "Target A host software controls; not a hardware test."
    printf 'ASAN_OPTIONS=%s\n' "${ASAN_OPTIONS:-unset}"
    make --no-print-directory test
} > "$scratch/host.txt" 2>&1; then
    cat "$scratch/host.txt" >&2
    exit 1
fi
if ! {
    printf '%s\n' "Target A AVR compiler evidence; not a hardware test."
    "${AVR_PREFIX:-avr-}gcc" --version | head -n 1
    make --no-print-directory avr
} > "$scratch/build.txt" 2>&1; then
    cat "$scratch/build.txt" >&2
    exit 1
fi
# Preserve command lines and interior output; normalize trailing blank lines
# so checked report diffs stay clean.
for name in host build; do
    awk 'NF {while (blank > 0) {print ""; blank--}; print; next} {blank++}' \
        "$scratch/$name.txt" > "$scratch/$name.clean"
    mv "$scratch/$name.clean" "$scratch/$name.txt"
done
cat "$scratch/host.txt" "$scratch/build.txt"
mv "$scratch/host.txt" "$root/docs/verification/firmware-host-test.txt"
mv "$scratch/build.txt" "$root/docs/verification/firmware-build.txt"
printf '%s\n' "Firmware tool execution: PASS (host controls and cross-compile only)."
