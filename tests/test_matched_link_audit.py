import json
from pathlib import Path

import pytest

from oma.matched_link import run
from oma.matched_link_audit import verify

FIXTURE = Path(__file__).resolve().parents[1] / "benchmarks/matched-link-hypothetical.json"


@pytest.fixture
def case():
    input_bytes = FIXTURE.read_bytes()
    return input_bytes, run(json.loads(input_bytes))


def test_audit_ignores_json_layout(case):
    config, report = case
    assert verify(config, json.dumps(report, sort_keys=True).encode()) == 20


@pytest.mark.parametrize(
    "field, replacement, location",
    [
        ("comparison", "made_up", '$["cases"][0]["comparison"]'),
        ("utilization_per_direction", False, '$["cases"][0]["utilization_per_direction"]'),
    ],
)
def test_audit_detects_changed_row_with_location(case, field, replacement, location):
    config, report = case
    report["cases"][0][field] = replacement
    with pytest.raises(ValueError) as error:
        verify(config, json.dumps(report).encode())
    assert location in str(error.value)


def test_audit_does_not_trust_saved_assumptions(case):
    config, report = case
    report["assumptions"]["frame_bits"] = 1
    with pytest.raises(ValueError, match="frame_bits"):
        verify(config, json.dumps(report).encode())


def test_audit_rejects_duplicate_report_keys(case):
    config, report = case
    encoded = json.dumps(report).encode()
    ambiguous = encoded.replace(
        b'{"classification":', b'{"classification": null, "classification":'
    )
    with pytest.raises(ValueError, match="report: duplicate"):
        verify(config, ambiguous)


def test_audit_rejects_truncated_report(case):
    config, report = case
    report["cases"].pop()
    with pytest.raises(ValueError, match="length"):
        verify(config, json.dumps(report).encode())
