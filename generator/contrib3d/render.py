"""Draw the 3D contribution profile: isometric calendar, radar, language pie and totals.

The layout follows yoshi389111/github-profile-3d-contrib. Colours come from the
current palette so the plate sits with the rest of this profile. Text is set as
glyph outlines, and motion is CSS inside the reduced-motion guard.
"""

from __future__ import annotations

import math
from datetime import date

from generator.contrib3d.colors import darker
from generator.motion import Motion
from generator.svg import esc, frame, num
from generator.themes import mix
from generator.typeset import Typesetter

ANGLE = 30
STAR = ("M8 .25a.75.75 0 01.673.418l1.882 3.815 4.21.612a.75.75 0 01.416 1.279l-3.046 2.97.719 4.192a.75.75 "
        "0 01-1.088.791L8 12.347l-3.766 1.98a.75.75 0 01-1.088-.79l.72-4.194L.818 6.374a.75.75 0 01.416-1.28"
        "l4.21-.611L7.327.668A.75.75 0 018 .25zm0 2.445L6.615 5.5a.75.75 0 01-.564.41l-3.097.45 2.24 2.184a.75"
        ".75 0 01.216.664l-.528 3.084 2.769-1.456a.75.75 0 01.698 0l2.77 1.456-.53-3.084a.75.75 0 01.216-.664"
        "l2.24-2.183-3.096-.45a.75.75 0 01-.564-.41L8 2.694v.001z")
FORK = ("M5 3.25a.75.75 0 11-1.5 0 .75.75 0 011.5 0zm0 2.122a2.25 2.25 0 10-1.5 0v.878A2.25 2.25 0 005.75 8.5"
        "h1.5v2.128a2.251 2.251 0 101.5 0V8.5h1.5a2.25 2.25 0 002.25-2.25v-.878a2.25 2.25 0 10-1.5 0v.878a.75"
        ".75 0 01-.75.75h-4.5A.75.75 0 015 6.25v-.878zm3.75 7.378a.75.75 0 11-1.5 0 .75.75 0 011.5 0zm3-8.75a"
        ".75.75 0 100-1.5.75.75 0 000 1.5z")
HALLOWEEN = ("#efefef", "#ffed4a", "#ffc402", "#fe9400", "#fa6100")
RADAR_LABELS = ("1", "10", "100", "1K", "10K")
OTHER = ("other", "#444444")


def _fixed(value: float) -> str:
    return num(value, 2)


def _sunday(day: date) -> int:
    return (day.weekday() + 1) % 7


def _scale(value: int) -> str:
    if value <= 9999:
        return str(value)
    if value <= 999999:
        return f"{value // 1000}K"
    return "1M+"


def _commas(value: int) -> str:
    if value <= 9999:
        return str(value)
    return f"{value:,}".replace(",", " ")


def _level(value: int) -> float:
    if value < 1:
        return 0.8
    return min(math.log10(value), 5) + 1


def _palette(theme, halloween: bool) -> dict:
    if halloween and not theme.dark:
        bars = HALLOWEEN
    elif halloween:
        bars = tuple(darker(color, 0.4) if i == 0 else color for i, color in enumerate(HALLOWEEN))
    else:
        empty = mix(theme.ink, theme.bg, 0.12)
        bars = (empty,
                mix(theme.now, theme.bg, 0.35),
                mix(theme.now, theme.bg, 0.55),
                mix(theme.now, theme.bg, 0.78),
                theme.now)
    faces = []
    for color in bars:
        faces.append((color, darker(color, 0.5), darker(color, 1)))
    return {
        "bg": theme.bg,
        "fg": theme.ink,
        "strong": theme.now,
        "weak": theme.mute,
        "radar": theme.now,
        "faces": faces,
        "corner": theme.corner,
    }


def _polar(cx: float, cy: float, radius: float, angle: float) -> tuple[float, float]:
    return cx + radius * math.sin(angle), cy - radius * math.cos(angle)


def _donut(cx: float, cy: float, outer: float, inner: float, start: float, end: float) -> str:
    if end - start >= 2 * math.pi - 1e-6:
        end = start + 2 * math.pi - 1e-6
    large = 1 if end - start > math.pi else 0
    x0, y0 = _polar(cx, cy, outer, start)
    x1, y1 = _polar(cx, cy, outer, end)
    x2, y2 = _polar(cx, cy, inner, end)
    x3, y3 = _polar(cx, cy, inner, start)
    return (f"M{_fixed(x0)} {_fixed(y0)} A{_fixed(outer)} {_fixed(outer)} 0 {large} 1 {_fixed(x1)} {_fixed(y1)} "
            f"L{_fixed(x2)} {_fixed(y2)} A{_fixed(inner)} {_fixed(inner)} 0 {large} 0 {_fixed(x3)} {_fixed(y3)} Z")


def _calendar(days, width, height, colors, motion: Motion) -> str:
    if not days:
        return ""
    first = days[0][0]
    sunday = first.toordinal() - _sunday(first)
    weeks = math.ceil((len(days) + _sunday(first)) / 7)
    dx = width / 64
    dy = dx * math.tan(math.radians(ANGLE))
    dxx, dyy = dx * 0.9, dy * 0.9
    offset_x = dx * 7
    offset_y = height - (weeks + 7) * dy
    skew = math.degrees(math.atan(dxx / 2 / dyy))
    parts = []
    if motion.enabled:
        motion.define("rise3d", ".rise3d{animation:rise3d 3s ease-out both}"
                      "@keyframes rise3d{from{transform:translateY(var(--d))}}")
    for day, count, level in days:
        week = (day.toordinal() - sunday) // 7
        dow = _sunday(day)
        base_x = offset_x + (week - dow) * dx
        base_y = offset_y + (week + dow) * dy
        bar_h = math.log10(count / 20 + 1) * 144 + 3
        top, left, right = colors["faces"][max(0, min(4, level))]
        rise = ""
        if motion.enabled and level:
            rise = motion.cls("rise3d", vars={"d": _fixed(bar_h - 3)})
        group = [f'<g transform="translate({_fixed(base_x)} {_fixed(base_y - bar_h)})"><g{rise}>']
        group.append(
            f'<rect stroke="none" width="{_fixed(dxx)}" height="{_fixed(dxx)}" fill="{top}" '
            f'transform="skewY({-ANGLE}) skewX({_fixed(skew)}) scale(1 { _fixed((2 * dyy) / dxx) })"/>')
        scale_left = math.sqrt(dxx ** 2 + dyy ** 2) / dxx
        group.append(
            f'<rect stroke="none" width="{_fixed(dxx)}" height="{_fixed(bar_h / scale_left)}" fill="{left}" '
            f'transform="skewY({ANGLE}) scale(1 {_fixed(scale_left)})"/>')
        group.append(
            f'<rect stroke="none" width="{_fixed(dxx)}" height="{_fixed(bar_h / scale_left)}" fill="{right}" '
            f'transform="translate({_fixed(dxx)} {_fixed(dyy)}) skewY({-ANGLE}) scale(1 {_fixed(scale_left)})"/>')
        group.append("</g></g>")
        parts.append("".join(group))
    return "".join(parts)


def _radar(snap, x, y, width, height, colors, pen: Typesetter, motion: Motion) -> str:
    radius = (height / 2) * 0.8
    cx, cy = width / 2, (height / 2) * 1.1
    contrib = snap.contrib or {}
    data = (
        ("Commit", int(contrib.get("commit") or 0)),
        ("Issue", int(contrib.get("issue") or 0)),
        ("PullReq", int(contrib.get("pull_request") or 0)),
        ("Review", int(contrib.get("review") or 0)),
        ("Repo", int(contrib.get("repository") or 0)),
    )
    total = len(data)
    levels = len(RADAR_LABELS)

    def pos(level, index):
        angle = (index / total) * 2 * math.pi
        return (radius * (level / levels) * math.sin(angle),
                radius * (level / levels) * -math.cos(angle))

    out = [f'<g transform="translate({_fixed(x + cx)} {_fixed(y + cy)})">']
    for ring in range(levels):
        for i in range(total):
            x1, y1 = pos(ring + 1, i)
            x2, y2 = pos(ring + 1, i + 1)
            out.append(f'<line x1="{_fixed(x1)}" y1="{_fixed(y1)}" x2="{_fixed(x2)}" y2="{_fixed(y2)}" '
                       f'stroke="{colors["weak"]}" stroke-dasharray="4 4" stroke-width="1"/>')
    size = radius / 12
    for i, label in enumerate(RADAR_LABELS):
        out.append(pen.line(radius / 50, -radius * ((i + 1) / levels), label, size, colors["weak"]))
    for i, (name, value) in enumerate(data):
        x1, y1 = pos(1, i)
        x2, y2 = pos(levels, i)
        out.append(f'<line x1="{_fixed(x1)}" y1="{_fixed(y1)}" x2="{_fixed(x2)}" y2="{_fixed(y2)}" '
                   f'stroke="{colors["weak"]}" stroke-dasharray="4 4" stroke-width="1"/>')
        lx, ly = pos(1.25 * levels, i)
        out.append(pen.line(lx, ly, name, radius / 7.5, colors["fg"], anchor="middle"))
        out.append(f'<title>{esc(name)} {value}</title>')
    points = " ".join(f"{_fixed(pos(_level(value), i)[0])},{_fixed(pos(_level(value), i)[1])}"
                      for i, (_name, value) in enumerate(data))
    fade = motion.cls("soft") if motion.enabled else ""
    out.append(f'<polygon points="{points}" fill="{colors["radar"]}" fill-opacity=".5" '
               f'stroke="{colors["radar"]}" stroke-width="4"{fade}/>')
    out.append("</g>")
    return "".join(out)


def _pie(snap, x, y, width, height, colors, pen: Typesetter, motion: Motion) -> str:
    languages = [list(item) for item in (snap.commit_languages or ())[:5]]
    committed = sum(item[2] for item in languages)
    total_commit = int((snap.contrib or {}).get("commit") or committed)
    other = total_commit - committed
    if other > 0:
        languages.append([OTHER[0], OTHER[1], other])
    if not languages or (snap.total_contributions or 0) == 0:
        return ""
    radius = height / 2
    margin = radius / 10
    row = 8
    offset = (row - len(languages)) / 2 + 0.5
    font = height / row / 1.5
    values = [item[2] for item in languages]
    whole = sum(values) or 1
    out = [f'<g transform="translate({_fixed(x)} {_fixed(y)})">']
    angle = 0.0
    slices = [f'<g transform="translate({_fixed(radius)} {_fixed(radius)})">']
    for i, ((name, color, count), value) in enumerate(zip(languages, values)):
        sweep = 2 * math.pi * value / whole
        fade = motion.cls("soft", delay=0.12 * i) if motion.enabled else ""
        slices.append(f'<path d="{_donut(0, 0, radius - margin, radius / 2, angle, angle + sweep)}" '
                      f'fill="{color}" stroke="{colors["bg"]}" stroke-width="2"{fade}>'
                      f'<title>{esc(name)} {count}</title></path>')
        ly = (i + offset) * (height / row)
        out.append(f'<rect x="{_fixed(radius * 2.1)}" y="{_fixed(ly - font / 2)}" width="{_fixed(font)}" '
                   f'height="{_fixed(font)}" fill="{color}" stroke="{colors["bg"]}" stroke-width="1"{fade}/>')
        out.append(pen.line(radius * 2.1 + font * 1.2, ly + font * 0.35, name, font, colors["fg"]))
        angle += sweep
    slices.append("</g>")
    out.extend(slices)
    out.append("</g>")
    return "".join(out)


def render(snap, theme, mobile: bool = False, motion: bool = True) -> str:
    """The 3D contribution plate for one theme and layout."""
    width, height = (640, 425) if mobile else (850, 564)
    colors = _palette(theme, bool(getattr(snap, "is_halloween", False)))
    move = Motion(motion)
    pen = Typesetter()
    days = snap.days
    body = []
    if not days:
        body.append(pen.line(width / 2, height / 2, "No contribution data yet", 22, colors["fg"],
                             anchor="middle"))
        title = f"3D contributions of {snap.login}"
        desc = "Contribution calendar is unavailable without a GitHub token."
        return frame(theme, width, height, "".join(body), title, desc, defs=pen.defs(), motion=move)

    scale = width / 1280
    inner = [f'<g transform="scale({num(scale, 4)})">']
    inner.append(_calendar(days, 1280, 850, colors, move))
    inner.append(_radar(snap, 1280 - 520 - 40, 70, 520, 390, colors, pen, move))
    pie_h = 200 * 1.3
    inner.append(_pie(snap, 40, 850 - pie_h - 70, pie_h * 2, pie_h, colors, pen, move))

    total = snap.total_contributions or 0
    stars = snap.counters.get("stars") or 0
    forks = snap.forks or 0
    inner.append(pen.line(1280 * 3 / 10, 830, _commas(total), 32, colors["strong"], style="medium", anchor="end"))
    inner.append(pen.line(1280 * 3 / 10 + 10, 830, "contributions", 24, colors["fg"]))
    inner.append(f'<g transform="translate({_fixed(1280 * 5 / 10 - 32)} 802) scale(2)" fill="{colors["fg"]}">'
                 f'<path fill-rule="evenodd" d="{STAR}"/></g>')
    inner.append(pen.line(1280 * 5 / 10 + 10, 830, _scale(stars), 32, colors["fg"], style="medium"))
    inner.append(f'<g transform="translate({_fixed(1280 * 6 / 10 - 32)} 802) scale(2)" fill="{colors["fg"]}">'
                 f'<path fill-rule="evenodd" d="{FORK}"/></g>')
    inner.append(pen.line(1280 * 6 / 10 + 4, 830, _scale(forks), 32, colors["fg"], style="medium"))
    period = f"{days[0][0].isoformat()} / {days[-1][0].isoformat()}"
    inner.append(pen.line(1260, 28, period, 16, colors["weak"], anchor="end"))
    inner.append("</g>")
    body.append("".join(inner))
    title = f"3D contributions of {snap.login}"
    desc = (f"{total} contributions from {days[0][0].isoformat()} to {days[-1][0].isoformat()}, "
            f"drawn as a 3D calendar with commit, issue, pull request, review and repository totals.")
    return frame(theme, width, height, "".join(body), title, desc, defs=pen.defs(), motion=move)
