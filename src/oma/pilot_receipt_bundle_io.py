"""Verify an offline receipt bundle before emitting its normalized CSV."""

import argparse
import csv
import sys
from pathlib import Path

from oma.pilot_receipt_bundle import replay_bundle


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    for name in ("capture", "direction", "epoch"):
        parser.add_argument(f"--{name}", required=True)
    parser.add_argument("--stream-id", type=int, required=True)
    parser.add_argument("--local-duplex-payload-octets", type=int)
    args = parser.parse_args()
    try:
        result = replay_bundle(
            args.directory, local_duplex_payload_octets=args.local_duplex_payload_octets
        )
        scope = result.scope
        if (scope.capture, scope.direction, scope.epoch, scope.stream_id) != (
            args.capture,
            args.direction,
            args.epoch,
            args.stream_id,
        ):
            raise ValueError("bundle scope differs from the independent replay plan")
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    sys.stdout.write(result.csv)


if __name__ == "__main__":
    main()
