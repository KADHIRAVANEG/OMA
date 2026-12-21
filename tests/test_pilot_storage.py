import pytest

from oma.pilot_storage import CapacityPool, CaptureFile, screen_capture_storage


def test_shared_pool_is_not_counted_twice() -> None:
    a = CaptureFile("A receiver", "shared", 20, 10, 60)
    b = CaptureFile("B receiver", "shared", 20, 10, 60)
    (result,) = screen_capture_storage((CapacityPool("shared", 1200, 200),), (a, b))
    assert result.status == "known_budget_exceeded"
    assert result.usable_bytes == 1000
    assert result.bounded_file_bytes == 1240


def test_separate_pools_can_fit_at_exact_boundary() -> None:
    a = CaptureFile("A receiver", "A", 20, 10, 60)
    b = CaptureFile("B receiver", "B", 20, 10, 60)
    results = screen_capture_storage(
        (CapacityPool("A", 720, 100), CapacityPool("B", 720, 100)), (a, b)
    )
    assert all(r.status == "fits_declared_bounds" for r in results)
    assert all(r.bounded_file_bytes == r.usable_bytes == 620 for r in results)


def test_missing_record_bound_is_not_zero() -> None:
    a = CaptureFile("A receiver", "shared", 0, 10, None)
    b = CaptureFile("meter", "shared", 12, 10, 4)
    (result,) = screen_capture_storage((CapacityPool("shared", 1200, 200),), (a, b))
    assert result.status == "indeterminate"
    assert result.bounded_file_bytes == 52
    assert result.unknown_files == ("A receiver",)


def test_known_overbudget_is_visible_with_an_unbounded_file() -> None:
    a = CaptureFile("A receiver", "shared", 0, 10, None)
    b = CaptureFile("meter", "shared", 12, 10, 4)
    (result,) = screen_capture_storage((CapacityPool("shared", 52, 1),), (a, b))
    assert result.status == "known_budget_exceeded"
    assert result.unknown_files == ("A receiver",)


def test_zero_records_still_cost_header_bytes() -> None:
    f = CaptureFile("meter", "shared", 12, 10, 0)
    (result,) = screen_capture_storage((CapacityPool("shared", 12, 1),), (f,))
    assert result.status == "known_budget_exceeded"
    assert result.bounded_file_bytes == 12


def test_invalid_numeric_inputs_do_not_become_capacity() -> None:
    with pytest.raises(ValueError, match="nonnegative integer"):
        CaptureFile("meter", "shared", 0, 10, True)
    with pytest.raises(ValueError, match="positive"):
        CaptureFile("meter", "shared", 0, 0, 1)
    with pytest.raises(ValueError, match="reserve exceeds"):
        CapacityPool("shared", 100, 101)


def test_inventory_rejects_unmapped_and_twice_listed_files() -> None:
    f = CaptureFile("meter", "wrong pool", 12, 10, 1)
    with pytest.raises(ValueError, match="declared capacity pool"):
        screen_capture_storage((CapacityPool("shared", 80, 1),), (f,))
    with pytest.raises(ValueError, match="distinct capture files"):
        screen_capture_storage((CapacityPool("shared", 80, 1),), (f, f))
