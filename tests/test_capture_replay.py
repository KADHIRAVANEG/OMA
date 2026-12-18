"""Use only synthetic fixture bytes to verify the acquisition replay."""

import json
from dataclasses import asdict, replace

import pytest

from oma.capture_identity import (
    BoundCapture,
    CapturedInput,
    CaptureIdentity,
    CaptureWindow,
    PairPlan,
    TrialPlan,
)
from oma.capture_replay import compare_captures, receiver_summary
from oma.capture_replay_io import main
from oma.meter_coverage import MeterInterval
from oma.paired_link import IntegerBounds


def test_receiver_summary_rejects_ambiguous_duplicate_and_wrong_service_type():
    assert receiver_summary(
        b'{"unique_payload_bits_lo":100,"unique_payload_bits_hi":101,"service_qualified":true}'
    ) == (IntegerBounds(100, 101), True)
    with pytest.raises(ValueError, match="duplicate JSON"):
        receiver_summary(b'{"service_qualified":true,"service_qualified":false}')
    with pytest.raises(ValueError, match="must be boolean"):
        receiver_summary(
            b'{"unique_payload_bits_lo":100,"unique_payload_bits_hi":101,"service_qualified":1}'
        )


def test_correct_association_ranks_and_both_types_of_swap_are_rejected():
    pair, copper, optical = synthetic_pair()
    assert (
        compare_captures(pair, copper, optical, minimum_bps=800_000_000, tolerance_ppm=0).outcome
        == "optical_lower"
    )
    with pytest.raises(ValueError, match="raw bytes"):
        compare_captures(
            pair,
            (replace(copper[0], raw=optical[0].raw), *copper[1:]),
            optical,
            minimum_bps=800_000_000,
            tolerance_ppm=0,
        )
    with pytest.raises(ValueError, match="planned role"):
        compare_captures(
            pair,
            (optical[0], *copper[1:]),
            optical,
            minimum_bps=800_000_000,
            tolerance_ppm=0,
        )


def synthetic_pair():
    raw_rx = (
        b'{"unique_payload_bits_lo":480000000000,"unique_payload_bits_hi":480000000000,'
        b'"service_qualified":true}'
    )
    header = b"start_us,end_us,integrated_energy_lo_uj,integrated_energy_hi_uj\n"
    local = MeterInterval(0, 600_000_000)
    result = []
    captures = []
    for medium, run, offset, energy in (
        ("copper", "cu", 10, b"4799000000,4801000000"),
        ("fiber", "op", 800_000_000, b"4739000000,4741000000"),
    ):
        sources = tuple(
            CaptureWindow(
                CaptureIdentity("synthetic", run, medium, role, role, "host", run), local, offset
            )
            for role in ("meter", "forward_receiver", "reverse_receiver")
        )
        result.append(TrialPlan(sources[0].mapped, sources))
        payloads = (header + b"0,600000000," + energy + b"\n", raw_rx, raw_rx)
        captures.append(
            tuple(
                CapturedInput(BoundCapture.from_bytes(window, payload), payload)
                for window, payload in zip(sources, payloads, strict=True)
            )
        )
    return PairPlan(*result), *captures


def test_replay_cli_uses_predeclared_plan_and_rejects_unknown_manifest_version(tmp_path, capsys):
    pair, copper, optical = synthetic_pair()
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"schema": 1, **asdict(pair)}))
    args = [str(plan), "--minimum-bps", "800000000", "--tolerance-ppm", "0"]
    for flag, leg in (("--copper", copper), ("--optical", optical)):
        for item in leg:
            side = tmp_path / (
                item.binding.window.identity.run + "-" + item.binding.window.identity.role
            )
            raw = side.with_suffix(".raw")
            side.write_text(json.dumps({"schema": 1, **asdict(item.binding)}))
            raw.write_bytes(item.raw)
            args += [flag, str(side), str(raw)]
    assert main(args) == 0
    assert json.loads(capsys.readouterr().out)["outcome"] == "optical_lower"
    plan.write_text(json.dumps({"schema": 2, **asdict(pair)}))
    with pytest.raises(SystemExit, match="2"):
        main(args)
    assert "schema version 1" in capsys.readouterr().err
