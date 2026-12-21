"""Colour helpers for the 3D contribution plate, matching d3-color closely enough."""

from __future__ import annotations

import re

_HEX = re.compile(r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")
_RGB = re.compile(r"^rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)")
_NAMED = {"gray": (128, 128, 128), "grey": (128, 128, 128), "black": (0, 0, 0), "white": (255, 255, 255)}


def parse(color: str) -> tuple[int, int, int]:
    text = (color or "").strip()
    named = _NAMED.get(text.lower())
    if named:
        return named
    hexed = _HEX.match(text)
    if hexed:
        value = hexed.group(1)
        if len(value) == 3:
            value = "".join(ch * 2 for ch in value)
        return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)
    rgb = _RGB.match(text)
    if rgb:
        return tuple(max(0, min(255, round(float(part)))) for part in rgb.groups())
    return 68, 68, 68


def to_hex(rgb: tuple[int, int, int]) -> str:
    return "#%02x%02x%02x" % rgb


def darker(color: str, amount: float = 1.0) -> str:
    """d3.rgb(color).darker(amount): each channel divided by 0.7 ** amount."""
    factor = 0.7 ** amount
    red, green, blue = parse(color)
    return to_hex(tuple(max(0, min(255, round(channel * factor))) for channel in (red, green, blue)))
