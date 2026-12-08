"""Verify both Blender illustration PNGs and make efficient WebP derivatives."""

from pathlib import Path

from PIL import Image, ImageStat

base = Path(__file__).resolve().parent / "output"
for stem in ("oma-exploded", "oma-link"):
    src = base / f"{stem}.png"
    with Image.open(src) as raw:
        assert raw.size == (1600, 1080), (src, raw.size)
        img = raw.convert("RGB")
        assert max(ImageStat.Stat(img).stddev) > 12, f"blank render: {src}"
        target = base / f"{stem}.webp"
        img.save(target, "WEBP", quality=90, method=6)
        with Image.open(target) as compact:
            assert compact.size == (1600, 1080)
        print(
            f"{stem}: {img.size}, {src.stat().st_size:,} bytes PNG, "
            f"{target.stat().st_size:,} bytes WebP"
        )
