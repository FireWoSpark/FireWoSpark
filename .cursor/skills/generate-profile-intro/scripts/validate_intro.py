#!/usr/bin/env python3
"""Validate intro GIF/MP4 outputs listed in profile-intro.json."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image


def fail(message: str) -> None:
    print(json.dumps({"ok": False, "error": message}, ensure_ascii=False))
    raise SystemExit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate profile intro outputs")
    parser.add_argument("--report", required=True, help="path to profile-intro.json")
    args = parser.parse_args()

    report_path = Path(args.report)
    if not report_path.is_file():
        fail(f"report not found: {report_path}")

    report = json.loads(report_path.read_text(encoding="utf-8"))
    duration = float(report.get("duration_s", 0))
    if duration <= 0 or duration > 20:
        fail(f"duration_s must be in (0, 20], got {duration}")

    gif = report.get("gif")
    mp4 = report.get("mp4")
    if not gif and not mp4:
        fail("report has neither gif nor mp4")

    width = int(report["width"])
    height = int(report["height"])

    if gif:
        gif_path = Path(gif)
        if not gif_path.is_file():
            fail(f"gif not found: {gif_path}")
        with Image.open(gif_path) as image:
            if image.size != (width, height):
                fail(f"gif size {image.size} != {(width, height)}")
            frames = getattr(image, "n_frames", 1)
            if frames < 2:
                fail("gif has fewer than 2 frames")
            image.seek(0)
            extrema = image.convert("RGB").getextrema()
            if all(lo == hi for lo, hi in extrema):
                fail("first gif frame is a solid color")

    if mp4:
        mp4_path = Path(mp4)
        if not mp4_path.is_file() or mp4_path.stat().st_size < 1000:
            fail(f"mp4 missing or too small: {mp4_path}")

    palettes = report.get("palettes") or []
    if len(palettes) < 7:
        fail(f"report palettes must list every theme, got {palettes}")
    shots = report.get("shots") or []
    if "config" in shots:
        fail("config shot should not appear in the intro")
    if "themes" not in shots:
        fail("themes shot missing")

    print(json.dumps({"ok": True, "duration_s": duration, "gif": gif, "mp4": mp4, "palettes": palettes}, ensure_ascii=False))


if __name__ == "__main__":
    main()
