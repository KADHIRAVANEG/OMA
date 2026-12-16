"""Describe a successfully replayed matched-link report by its exact file digests."""

import argparse
import hashlib
import json
import platform
from pathlib import Path

from oma import __version__
from oma.matched_link_audit import verify

SOURCE_FILES = (
    "__init__.py",
    "matched_link.py",
    "matched_link_audit.py",
    "matched_link_manifest.py",
    "models.py",
)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def manifest(config_bytes: bytes, report_bytes: bytes) -> dict[str, object]:
    """Verify first; emit no timestamps, machine details, user names, or absolute paths."""
    cases = verify(config_bytes, report_bytes)
    package_dir = Path(__file__).resolve().parent
    return {
        "schema": "oma.matched_link_manifest.v1",
        "classification": "hypothetical_sensitivity",
        "verification": "matched_link_replay",
        "case_count": cases,
        "oma_version": __version__,
        "python_implementation": platform.python_implementation(),
        "python_version": platform.python_version(),
        "config_sha256": digest(config_bytes),
        "report_sha256": digest(report_bytes),
        "package_source_sha256": {
            name: digest((package_dir / name).read_bytes()) for name in SOURCE_FILES
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    try:
        result = manifest(args.config.read_bytes(), args.report.read_bytes())
    except (OSError, OverflowError, ValueError) as error:
        parser.exit(2, f"oma matched-link manifest: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
