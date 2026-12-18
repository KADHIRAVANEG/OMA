"""Replay integrated energy-bin coverage from an explicitly labeled CSV."""

import argparse
import csv
import hashlib
import io
import json
from dataclasses import asdict
from pathlib import Path
from typing import TextIO

from oma.meter_coverage import EnergyBin, MeterInterval, assess_coverage, total_energy
from oma.paired_link import IntegerBounds

_FIELDS = ["start_us", "end_us", "integrated_energy_lo_uj", "integrated_energy_hi_uj"]


def read_bins(source: TextIO) -> tuple[EnergyBin, ...]:
    rows = csv.reader(source, strict=True)
    if next(rows, None) != _FIELDS:
        raise ValueError("expected explicit integrated energy CSV header: " + ",".join(_FIELDS))
    result = []
    for line, row in enumerate(rows, start=2):
        if len(row) != 4:
            raise ValueError(f"bin CSV row {line}: expected four fields")
        try:
            start, end, lo, hi = map(int, row)
            result.append(EnergyBin(MeterInterval(start, end), IntegerBounds(lo, hi)))
        except ValueError as error:
            raise ValueError(f"bin CSV row {line}: {error}") from error
    return tuple(result)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--start-us", type=int, required=True)
    parser.add_argument("--end-us", type=int, required=True)
    parser.add_argument("--gap-power-uw", type=int, nargs=2, metavar=("LOW", "HIGH"))
    args = parser.parse_args(argv)
    try:
        data = args.csv.read_bytes()
        bins = read_bins(io.StringIO(data.decode("utf-8"), newline=""))
        window = MeterInterval(args.start_us, args.end_us)
        coverage = assess_coverage(window, bins)
        bound = None if args.gap_power_uw is None else IntegerBounds(*args.gap_power_uw)
        energy = total_energy(coverage, missing_power_uw=bound)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(
        json.dumps(
            {
                "schema": 1,
                "input_sha256": hashlib.sha256(data).hexdigest(),
                "window_us": asdict(window),
                "coverage": asdict(coverage),
                "missing_us": coverage.missing_us,
                "gap_power_uw": asdict(bound) if bound is not None else None,
                "total_energy_uj": asdict(energy) if energy is not None else None,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
