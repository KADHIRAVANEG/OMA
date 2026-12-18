"""Offline receiver replay through the same CLI used in the research guide."""

import io
import json
from pathlib import Path

import pytest

from oma.capture_replay import receiver_summary
from oma.receiver_evidence_io import main, read_receipts


def fixture_args(tmp_path):
    sender = tmp_path / "sender.csv"
    sender.write_text("start_sequence,end_sequence_exclusive\n0,4\n")
    receiver = tmp_path / "receiver.csv"
    receiver.write_text("seq,useful_octets,integrity\n0,56,pass\n3,56,pass\n")
    return [
        str(sender),
        str(receiver),
        "--start-sequence",
        "0",
        "--end-sequence",
        "4",
        "--useful-octets",
        "56",
        "--max-missing",
        "2",
        "--max-missing-run",
        "1",
    ]


def test_cli_unknown_capture_does_not_claim_a_burst_loss(tmp_path, capsys):
    args = fixture_args(tmp_path)
    assert main(args) == 0
    assert json.loads(capsys.readouterr().out)["sequence_service"]["outcome"] == "unresolved"
    assert main([*args, "--complete-receiver-capture"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["sequence_service"]["outcome"] == "fail"
    assert report["delivery_evidence"]["useful_bits"] == {"lo": 896, "hi": 896}
    with pytest.raises(ValueError, match="must be pass or fail"):
        read_receipts(io.StringIO("seq,useful_octets,integrity\n0,56,unknown\n"))


def test_receiver_summary_keeps_sequence_and_external_service_gate_separate(tmp_path, capsys):
    args = fixture_args(tmp_path)
    args[-1] = "2"
    assert main([*args, "--receiver-summary"]) == 0
    raw = capsys.readouterr().out.encode()
    assert receiver_summary(raw)[1] is False
    assert main([*args, "--receiver-summary", "--external-service-verified"]) == 0
    assert receiver_summary(capsys.readouterr().out.encode())[1] is True
    args[-1] = "1"
    assert main([*args, "--receiver-summary", "--external-service-verified"]) == 0
    assert receiver_summary(capsys.readouterr().out.encode())[1] is False


def test_documented_paired_fixtures_have_equal_bits_but_different_service(capsys):
    base = Path(__file__).resolve().parents[1] / "docs/research/fixtures"
    for pattern, outcome in (("scattered", "pass"), ("clustered", "fail")):
        assert (
            main(
                [
                    str(base / "pilot-receiver-sender-synthetic.csv"),
                    str(base / f"pilot-receiver-{pattern}-synthetic.csv"),
                    "--start-sequence",
                    "100",
                    "--end-sequence",
                    "106",
                    "--useful-octets",
                    "56",
                    "--max-missing",
                    "2",
                    "--max-missing-run",
                    "1",
                    "--complete-receiver-capture",
                ]
            )
            == 0
        )
        report = json.loads(capsys.readouterr().out)
        assert report["delivery_evidence"]["useful_bits"] == {"lo": 1792, "hi": 1792}
        assert report["sequence_service"]["outcome"] == outcome
