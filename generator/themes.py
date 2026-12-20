"""Colour themes: seven palettes, each in a dark and a light mode.

deep-sky is a night sky with stars in their real colour sequence. cyanotype is
two inks, Prussian blue and paper white, plus one warm colour for what is
alive; in light mode the two inks swap. mint is a fresh green field. raw is
high-contrast ink on paper, with square corners and almost no glow. ember,
ink and moss are extra looks in the same system.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

PALETTES = ("deep-sky", "cyanotype", "mint", "raw", "ember", "ink", "moss")
MODES = ("dark", "light")


def mix(a: str, b: str, t: float) -> str:
    """Blend hex colour a over hex colour b; t=1 gives a, t=0 gives b."""
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x * t + y * (1 - t)) for x, y in zip(pa, pb))


@dataclass(frozen=True)
class Theme:
    palette: str
    mode: str
    bg: str
    ink: str
    mute: str                              # secondary text
    faint: str                             # hairlines
    now: str                               # pushed within a month; also the travelling light
    year: str                              # pushed within a year
    dorm: str                              # dormant
    haze: str                              # core glow and the background star field
    dust: tuple[tuple[str, float], ...]    # particle colours and their shares
    glow: float                            # bloom strength around bright particles
    ramp: tuple[str, ...]                  # the eight steps of the language band
    chip: tuple[str, float]                # backdrop behind a star's name: colour, opacity
    corner: float = 10                     # plate corner radius; raw uses square corners

    @property
    def dark(self) -> bool:
        return self.mode == "dark"


def _derived(bg: str, ink: str, dark: bool) -> dict:
    return {
        "mute": mix(ink, bg, 0.64),
        "faint": mix(ink, bg, 0.22),
        "chip": (mix("#000000", bg, 0.3), 0.5) if dark else (bg, 0.8),
    }


def _ink_ramp(ink: str, bg: str) -> tuple[str, ...]:
    return tuple(mix(ink, bg, a) for a in (1, 0.8, 0.64, 0.5, 0.4, 0.32, 0.26, 0.2))


# Each palette is (bg, ink) plus the colours that are not derived from them.
# Two-ink palettes leave year, dorm and haze as the ink, and build the ramp from it.
_LOOKS = {
    ("deep-sky", "dark"): dict(
        bg="#0b1020", ink="#eef1f6", now="#9fbcff", year="#fff3dc", dorm="#e0946a", haze="#b4c6f5",
        dust=(("#a9c7ff", 0.5), ("#f3f6ff", 0.32), ("#ffb98a", 0.18)), glow=1.0, corner=10,
        ramp=("#9fbcff", "#c9d8ff", "#f4f2ec", "#ffe3b8", "#ffc584", "#f0a066", "#d18a5c", "#a86a4a")),
    ("deep-sky", "light"): dict(
        bg="#f6f7f9", ink="#151a24", now="#2447b3", year="#151a24", dorm="#a3502a", haze="#151a24",
        dust=(("#1b2233", 0.55), ("#3b5bc4", 0.28), ("#b5653a", 0.17)), glow=0.6, corner=10,
        ramp=("#2447b3", "#4f6fd0", "#8a96b8", "#b9a27e", "#c98a4a", "#b8692f", "#a3502a", "#7d3d20")),
    ("cyanotype", "dark"): dict(
        bg="#11305a", ink="#f5f2e9", now="#ffb454", year="#f5f2e9", dorm="#f5f2e9", haze="#f5f2e9",
        dust=(("#f5f2e9", 0.8), ("#ffd9a0", 0.2)), glow=1.0, corner=10, ramp=None),
    ("cyanotype", "light"): dict(
        bg="#f1f4f9", ink="#11305a", now="#c9560b", year="#11305a", dorm="#11305a", haze="#11305a",
        dust=(("#11305a", 0.85), ("#c9560b", 0.15)), glow=0.6, corner=10, ramp=None),
    ("mint", "dark"): dict(
        bg="#0b1612", ink="#e8f6ef", now="#6ee7c5", year="#d7f5e6", dorm="#d4a574", haze="#8fdfc4",
        dust=(("#7ddec0", 0.5), ("#e8f6ef", 0.32), ("#d4a574", 0.18)), glow=1.0, corner=10,
        ramp=("#6ee7c5", "#9aefd4", "#e8f6ef", "#d7f5e6", "#d4a574", "#c4895a", "#a86b42", "#7d4e30")),
    ("mint", "light"): dict(
        bg="#f2faf6", ink="#10241c", now="#0d7a58", year="#10241c", dorm="#9a5b32", haze="#10241c",
        dust=(("#1a2e26", 0.55), ("#0d7a58", 0.28), ("#9a5b32", 0.17)), glow=0.6, corner=10,
        ramp=("#0d7a58", "#2f9a74", "#6aa88c", "#b7a27a", "#c4895a", "#a86b42", "#9a5b32", "#6e3f22")),
    ("raw", "dark"): dict(
        bg="#0d0d0d", ink="#f5f5f5", now="#ffffff", year="#f5f5f5", dorm="#9a9a9a", haze="#f5f5f5",
        dust=(("#f5f5f5", 0.88), ("#ffffff", 0.12)), glow=0.12, corner=0, ramp=None),
    ("raw", "light"): dict(
        bg="#f4f1ea", ink="#111111", now="#111111", year="#111111", dorm="#6e6e6e", haze="#111111",
        dust=(("#111111", 0.9), ("#6e6e6e", 0.1)), glow=0.08, corner=0, ramp=None),
    ("ember", "dark"): dict(
        bg="#140e0c", ink="#f6eee6", now="#ff8a4c", year="#ffe0c2", dorm="#c46a4a", haze="#ffb089",
        dust=(("#ff8a4c", 0.48), ("#f6eee6", 0.32), ("#c46a4a", 0.2)), glow=1.0, corner=10,
        ramp=("#ff8a4c", "#ffb089", "#f6eee6", "#ffe0c2", "#e0a070", "#c46a4a", "#a35238", "#7a3b28")),
    ("ember", "light"): dict(
        bg="#faf4ee", ink="#241610", now="#c4511a", year="#241610", dorm="#8a3d24", haze="#241610",
        dust=(("#2a1a14", 0.55), ("#c4511a", 0.28), ("#8a3d24", 0.17)), glow=0.6, corner=10,
        ramp=("#c4511a", "#d46a32", "#b08970", "#c4a07a", "#c4511a", "#a34418", "#8a3d24", "#5e2918")),
    ("ink", "dark"): dict(
        bg="#0a0a0a", ink="#f3efe6", now="#f3efe6", year="#f3efe6", dorm="#f3efe6", haze="#f3efe6",
        dust=(("#f3efe6", 0.82), ("#d8cfc0", 0.18)), glow=0.7, corner=10, ramp=None),
    ("ink", "light"): dict(
        bg="#f3efe6", ink="#1a1814", now="#1a1814", year="#1a1814", dorm="#1a1814", haze="#1a1814",
        dust=(("#1a1814", 0.88), ("#6a6258", 0.12)), glow=0.45, corner=10, ramp=None),
    ("moss", "dark"): dict(
        bg="#10140e", ink="#eef3e6", now="#a3c585", year="#e4edd4", dorm="#c4a06a", haze="#b7c9a0",
        dust=(("#a3c585", 0.5), ("#eef3e6", 0.3), ("#c4a06a", 0.2)), glow=0.9, corner=10,
        ramp=("#a3c585", "#c0d6a4", "#eef3e6", "#e4edd4", "#c4a06a", "#a88850", "#8a6a3c", "#65502c")),
    ("moss", "light"): dict(
        bg="#f4f6ef", ink="#1a2116", now="#3f6b32", year="#1a2116", dorm="#8a6230", haze="#1a2116",
        dust=(("#1e261a", 0.55), ("#3f6b32", 0.28), ("#8a6230", 0.17)), glow=0.55, corner=10,
        ramp=("#3f6b32", "#5d8648", "#7d9470", "#b0a078", "#a88850", "#8a6230", "#6e4c24", "#4e3618")),
}


def _base(palette: str, mode: str, bg: str = "", ink: str = "") -> Theme:
    """The palette in one mode. bg and ink, when given, replace the palette's own before anything is derived."""
    look = dict(_LOOKS[(palette, mode)])
    own_bg, own_ink = look.pop("bg"), look.pop("ink")
    bg, ink = bg or own_bg, ink or own_ink
    ramp = look.pop("ramp")
    if ramp is None:
        ramp = _ink_ramp(ink, bg)
        look["year"] = look["dorm"] = look["haze"] = ink
        dust = list(look["dust"])
        dust[0] = (ink, dust[0][1])
        look["dust"] = tuple(dust)
    elif bg != own_bg or ink != own_ink:
        # star-colour palettes keep their accents; only derived text follows a replaced background or ink
        pass
    dark = mode == "dark"
    return Theme(palette=palette, mode=mode, bg=bg, ink=ink, ramp=ramp, **_derived(bg, ink, dark), **look)


def _apply_legacy(theme: Theme, overrides: dict) -> Theme:
    """Map the nine colours of the old config onto the dark theme. nebula and star_dust have no meaning now."""
    # rebuild from the new background and ink, so everything the palette derives from them follows
    theme = _base(theme.palette, "dark", overrides.get("void", ""), overrides.get("text_bright", ""))
    changes = {}
    if "text_dim" in overrides:
        changes["mute"] = overrides["text_dim"]
    if "text_faint" in overrides:
        changes["faint"] = overrides["text_faint"]
    dust = list(theme.dust)
    for index, key in enumerate(("synapse_cyan", "dendrite_violet", "axon_amber")):
        if key in overrides and index < len(dust):
            dust[index] = (overrides[key], dust[index][1])
    changes["dust"] = tuple(dust)
    if "synapse_cyan" in overrides:
        changes["now"] = overrides["synapse_cyan"]
    if "axon_amber" in overrides:
        changes["dorm"] = overrides["axon_amber"]
    return replace(theme, **changes)


def get_theme(palette: str, mode: str, overrides: dict | None = None) -> Theme:
    """The theme for a palette and mode. Legacy hex overrides only adjust the dark mode."""
    if palette not in PALETTES:
        raise ValueError(f"unknown palette '{palette}' (expected one of {', '.join(PALETTES)})")
    if mode not in MODES:
        raise ValueError(f"unknown mode '{mode}' (expected dark or light)")
    theme = _base(palette, mode)
    if overrides and mode == "dark":
        theme = _apply_legacy(theme, overrides)
    return theme
