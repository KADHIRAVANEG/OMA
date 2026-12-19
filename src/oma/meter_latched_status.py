"""Qualify retained read-to-clear status observations, without contacting a meter."""

WT310E_ELEMENT1_CURRENT_PEAK_OVER = 1 << 8


def mask_seen(raw: int, mask: int) -> bool:
    if type(raw) is not int or type(mask) is not int or raw < 0 or mask <= 0:
        raise ValueError("status requires a nonnegative raw integer and a positive mask")
    return bool(raw & mask)
