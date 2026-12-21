#!/usr/bin/env python3
"""Rasterize profile SVGs and compose a ≤20s intro GIF/MP4 with camera zoom."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_STORYBOARD = SKILL_DIR / "storyboard.json"
CHROME_CANDIDATES = [
    Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    Path("/Applications/Chromium.app/Contents/MacOS/Chromium"),
    Path("/usr/bin/google-chrome"),
    Path("/usr/bin/chromium"),
    Path("/usr/bin/chromium-browser"),
]
FONT_CANDIDATES = [
    Path("/System/Library/Fonts/Hiragino Sans GB.ttc"),
    Path("/System/Library/Fonts/STHeiti Light.ttc"),
    Path("/Library/Fonts/Arial Unicode.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
    Path("/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc"),
]
BG = (242, 250, 246, 255)
BAR = (16, 36, 28, 220)
CAPTION_TOP = 64
CAPTION_BOTTOM = 78

# Do not set transform:none. Typeset glyphs live on <g transform="... scale(...)">
# and CSS transform would override the SVG attribute, exploding the paths.
RASTER_CSS = """
html, body { margin: 0; overflow: hidden; }
svg { display: block; overflow: hidden; }
svg * { animation: none !important; transition: none !important; }
.mo, .comet, .edge { opacity: 0 !important; }
.soft, .arrive, .ignite, .pop, .rise3d { opacity: 1 !important; }
.ldraw { stroke-dasharray: none !important; stroke-dashoffset: 0 !important; }
"""
THEME_BG = (18, 22, 24, 255)


def fail(message: str) -> None:
    print(json.dumps({"ok": False, "error": message}, ensure_ascii=False), file=sys.stderr)
    raise SystemExit(1)


def find_chrome(explicit: str | None) -> Path:
    if explicit:
        path = Path(explicit)
        if path.is_file():
            return path
        fail(f"chrome not found: {explicit}")
    which = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    if which:
        return Path(which)
    for candidate in CHROME_CANDIDATES:
        if candidate.is_file():
            return candidate
    fail("Chrome/Chromium not found; pass --chrome")


def find_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in FONT_CANDIDATES:
        if candidate.is_file():
            try:
                return ImageFont.truetype(str(candidate), size=size, index=0)
            except OSError:
                continue
    return ImageFont.load_default()


def load_storyboard(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    duration = float(data["duration_s"])
    if duration <= 0 or duration > 20:
        fail(f"storyboard duration_s must be in (0, 20], got {duration}")
    shots = data.get("shots") or []
    if not shots:
        fail("storyboard has no shots")
    if abs(float(shots[-1]["end"]) - duration) > 0.05:
        fail("last shot end must match duration_s")
    return data


def svg_background(svg_text: str) -> str:
    marker = '<rect width="'
    start = svg_text.find(marker)
    if start < 0:
        start = svg_text.find("<rect ")
    if start < 0:
        return "#f2faf6"
    chunk = svg_text[start : start + 180]
    fill_at = chunk.find('fill="')
    if fill_at < 0:
        return "#f2faf6"
    fill = chunk[fill_at + 6 : chunk.find('"', fill_at + 6)]
    return fill or "#f2faf6"


def parse_viewbox(svg_text: str) -> tuple[int, int]:
    marker = 'viewBox="'
    start = svg_text.find(marker)
    if start < 0:
        fail("SVG is missing viewBox")
    raw = svg_text[start + len(marker) : svg_text.find('"', start + len(marker))]
    parts = raw.replace(",", " ").split()
    if len(parts) != 4:
        fail(f"invalid viewBox: {raw}")
    return int(float(parts[2])), int(float(parts[3]))


def write_plate_html(svg_path: Path, html_path: Path, width: int, height: int) -> None:
    svg = svg_path.read_text(encoding="utf-8")
    background = svg_background(svg)
    html = f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
{RASTER_CSS}
html, body {{ width: {width}px; height: {height}px; background: {background}; }}
svg {{ width: {width}px; height: {height}px; }}
</style>
</head>
<body>
{svg}
</body>
</html>
"""
    html_path.write_text(html, encoding="utf-8")


def rasterize_html(chrome: Path, html_path: Path, png_path: Path, width: int, height: int, scale: int) -> None:
    # Chrome headless can enforce a minimum window; pad, then crop with Pillow.
    win_w = max(width, 900)
    win_h = max(height, 700)
    user_dir = Path(tempfile.mkdtemp(prefix="chrome-intro-"))
    try:
        cmd = [
            str(chrome),
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={user_dir}",
            f"--force-device-scale-factor={scale}",
            f"--window-size={win_w},{win_h}",
            f"--screenshot={png_path}",
            html_path.resolve().as_uri(),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0 or not png_path.is_file():
            fail(f"chrome screenshot failed for {html_path.name}: {result.stderr[-400:]}")
    finally:
        shutil.rmtree(user_dir, ignore_errors=True)

    with Image.open(png_path) as image:
        cropped = image.convert("RGBA").crop((0, 0, width * scale, height * scale))
        cropped.save(png_path)


def rasterize_plates(
    chrome: Path,
    svg_dir: Path,
    plates: list[dict],
    work: Path,
    scale: int,
    prefix: str = "",
) -> dict[str, Image.Image]:
    html_dir = work / "html"
    png_dir = work / "png"
    html_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(parents=True, exist_ok=True)
    images: dict[str, Image.Image] = {}
    for plate in plates:
        svg_path = svg_dir / plate["file"]
        if not svg_path.is_file():
            fail(f"missing SVG: {svg_path}")
        width = int(plate.get("width") or 0)
        height = int(plate.get("height") or 0)
        if width <= 0 or height <= 0:
            width, height = parse_viewbox(svg_path.read_text(encoding="utf-8"))
        stem = f"{prefix}{plate['id']}"
        html_path = html_dir / f"{stem}.html"
        png_path = png_dir / f"{stem}.png"
        write_plate_html(svg_path, html_path, width, height)
        rasterize_html(chrome, html_path, png_path, width, height, scale)
        images[plate["id"]] = Image.open(png_path).convert("RGBA")
    return images


def wrap_text(text: str, font: ImageFont.ImageFont, max_width: int, draw: ImageDraw.ImageDraw) -> list[str]:
    lines: list[str] = []
    current = ""
    for char in text:
        trial = current + char
        if draw.textlength(trial, font=font) <= max_width:
            current = trial
        else:
            if current:
                lines.append(current)
            current = char
    if current:
        lines.append(current)
    return lines or [text]


def render_theme_strip(theme_images: dict[str, Image.Image], palettes: list[str], gap: int = 28) -> Image.Image:
    sample = next(iter(theme_images.values()))
    plate_w, plate_h = sample.size
    label_h = 56
    row_h = label_h + plate_h
    width = plate_w * 2 + gap * 3
    height = gap + len(palettes) * (row_h + gap)
    canvas = Image.new("RGBA", (width, height), THEME_BG)
    draw = ImageDraw.Draw(canvas)
    label_font = find_font(32)
    y = gap
    for palette in palettes:
        light = theme_images[f"{palette}-light"]
        dark = theme_images[palette]
        draw.text((gap, y + 10), f"{palette}  light", font=label_font, fill=(232, 236, 234, 255))
        draw.text((gap * 2 + plate_w, y + 10), f"{palette}  dark", font=label_font, fill=(232, 236, 234, 255))
        canvas.paste(light, (gap, y + label_h), light)
        canvas.paste(dark, (gap * 2 + plate_w, y + label_h), dark)
        y += row_h + gap
    return canvas


def render_stack(plates: dict[str, Image.Image], order: list[str], gap: int = 28) -> Image.Image:
    widths = [plates[name].width for name in order]
    heights = [plates[name].height for name in order]
    width = max(widths)
    height = sum(heights) + gap * (len(order) - 1) + 48
    canvas = Image.new("RGBA", (width, height), BG)
    y = 24
    for name in order:
        plate = plates[name]
        x = (width - plate.width) // 2
        canvas.paste(plate, (x, y), plate)
        y += plate.height + gap
    return canvas


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smooth(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def camera_at(shot: dict, local_t: float) -> tuple[float, tuple[float, float]]:
    keys = shot["camera"]
    if local_t <= keys[0]["t"]:
        key = keys[0]
        return float(key["zoom"]), (float(key["focus"][0]), float(key["focus"][1]))
    for left, right in zip(keys, keys[1:]):
        if local_t <= right["t"] or right is keys[-1]:
            span = max(1e-6, float(right["t"]) - float(left["t"]))
            u = smooth((local_t - float(left["t"])) / span)
            zoom = lerp(float(left["zoom"]), float(right["zoom"]), u)
            focus = (
                lerp(float(left["focus"][0]), float(right["focus"][0]), u),
                lerp(float(left["focus"][1]), float(right["focus"][1]), u),
            )
            return zoom, focus
    key = keys[-1]
    return float(key["zoom"]), (float(key["focus"][0]), float(key["focus"][1]))


def crop_camera(source: Image.Image, zoom: float, focus: tuple[float, float], out_w: int, out_h: int) -> Image.Image:
    """zoom=1 covers the frame; zoom>1 crops closer; zoom<1 pulls back toward a full contain view."""
    zoom = max(0.45, zoom)
    src_w, src_h = source.size
    contain = min(out_w / src_w, out_h / src_h)
    cover = max(out_w / src_w, out_h / src_h)
    if zoom >= 1:
        scale = cover * zoom
    else:
        pull = (1 - zoom) / 0.55
        scale = cover + (contain - cover) * min(1.0, max(0.0, pull))
        if zoom < 0.45 + 1e-6:
            scale = contain
    scaled_w = max(1, int(round(src_w * scale)))
    scaled_h = max(1, int(round(src_h * scale)))
    scaled = source.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (out_w, out_h), source.getpixel((0, 0)))
    cx = focus[0] * scaled_w
    cy = focus[1] * scaled_h
    left = int(round(cx - out_w / 2))
    top = int(round(cy - out_h / 2))
    if scaled_w <= out_w:
        paste_x = (out_w - scaled_w) // 2
        crop_left = 0
    else:
        paste_x = 0
        crop_left = min(max(0, left), scaled_w - out_w)
    if scaled_h <= out_h:
        paste_y = (out_h - scaled_h) // 2
        crop_top = 0
    else:
        paste_y = 0
        crop_top = min(max(0, top), scaled_h - out_h)
    crop_right = scaled_w if scaled_w <= out_w else crop_left + out_w
    crop_bottom = scaled_h if scaled_h <= out_h else crop_top + out_h
    piece = scaled.crop((crop_left, crop_top, crop_right, crop_bottom))
    canvas.paste(piece, (paste_x, paste_y), piece)
    return canvas


def draw_captions(frame: Image.Image, title: str, caption: str) -> Image.Image:
    overlay = frame.copy()
    draw = ImageDraw.Draw(overlay)
    w, h = overlay.size
    title_font = find_font(28)
    caption_font = find_font(20)
    draw.rectangle((0, 0, w, CAPTION_TOP), fill=BAR)
    draw.rectangle((0, h - CAPTION_BOTTOM, w, h), fill=BAR)
    draw.text((28, 16), title, font=title_font, fill=(242, 250, 246, 255))
    lines = wrap_text(caption, caption_font, w - 56, draw)
    y = h - 66
    for line in lines[:2]:
        draw.text((28, y), line, font=caption_font, fill=(220, 236, 228, 255))
        y += 26
    return overlay


def shot_for_time(shots: list[dict], t: float) -> dict:
    for shot in shots:
        if float(shot["start"]) <= t < float(shot["end"]) or shot is shots[-1]:
            if t <= float(shot["end"]) + 1e-6:
                return shot
    return shots[-1]


def compose_frames(
    storyboard: dict,
    plates: dict[str, Image.Image],
    theme_strip: Image.Image,
    frames_dir: Path,
    duration: float,
    fps: int,
    width: int,
    height: int,
) -> int:
    frames_dir.mkdir(parents=True, exist_ok=True)
    order = [plate["id"] for plate in storyboard["plates"]]
    stack = render_stack(plates, order)
    targets = {
        "stack": stack,
        "themes": theme_strip,
        **plates,
    }
    total = int(round(duration * fps))
    shots = storyboard["shots"]
    for index in range(total):
        t = index / fps
        shot = shot_for_time(shots, t)
        start = float(shot["start"])
        end = float(shot["end"])
        local_t = 0.0 if end <= start else (t - start) / (end - start)
        zoom, focus = camera_at(shot, local_t)
        source = targets[shot["target"]]
        content_h = height - CAPTION_TOP - CAPTION_BOTTOM
        content = crop_camera(source, zoom, focus, width, content_h)
        frame = Image.new("RGBA", (width, height), source.getpixel((0, 0)))
        frame.paste(content, (0, CAPTION_TOP))
        frame = draw_captions(frame, shot["title"], shot["caption"])
        frame.convert("RGB").save(frames_dir / f"{index:04d}.png")
    return total


def encode(ffmpeg: str, frames_dir: Path, fps: int, gif_path: Path | None, mp4_path: Path | None) -> None:
    pattern = str(frames_dir / "%04d.png")
    if gif_path:
        gif_path.parent.mkdir(parents=True, exist_ok=True)
        palette = frames_dir / "palette.png"
        subprocess.run(
            [ffmpeg, "-y", "-framerate", str(fps), "-i", pattern, "-vf", "palettegen=max_colors=160:stats_mode=diff", str(palette)],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            [
                ffmpeg, "-y", "-framerate", str(fps), "-i", pattern, "-i", str(palette),
                "-lavfi", "paletteuse=dither=bayer:bayer_scale=3",
                "-loop", "0", str(gif_path),
            ],
            check=True,
            capture_output=True,
        )
    if mp4_path:
        mp4_path.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                ffmpeg, "-y", "-framerate", str(fps), "-i", pattern,
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                "-movflags", "+faststart", str(mp4_path),
            ],
            check=True,
            capture_output=True,
        )


def probe_duration(path: Path) -> float:
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(result.stdout.strip())


def default_repo() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "config.yml").is_file() and (parent / "assets" / "generated").is_dir():
            return parent
    return Path.cwd()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate the profile intro GIF/MP4")
    parser.add_argument("--repo", default=str(default_repo()))
    parser.add_argument("--storyboard", default=str(DEFAULT_STORYBOARD))
    parser.add_argument("--svg-dir", default="")
    parser.add_argument("--theme-dir", default="")
    parser.add_argument("--out", default="")
    parser.add_argument("--format", choices=("gif", "mp4", "both"), default="gif")
    parser.add_argument("--duration", type=float, default=0)
    parser.add_argument("--fps", type=int, default=0)
    parser.add_argument("--width", type=int, default=0)
    parser.add_argument("--height", type=int, default=0)
    parser.add_argument("--work-dir", default="")
    parser.add_argument("--chrome", default="")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    storyboard = load_storyboard(Path(args.storyboard))
    duration = float(args.duration or storyboard["duration_s"])
    if duration <= 0 or duration > 20:
        fail(f"--duration must be in (0, 20], got {duration}")
    fps = int(args.fps or storyboard["fps"])
    width = int(args.width or storyboard["width"])
    height = int(args.height or storyboard["height"])
    scale = int(storyboard.get("scale") or 2)
    svg_dir = Path(args.svg_dir).resolve() if args.svg_dir else repo / "assets" / "generated"
    theme_dir = Path(args.theme_dir).resolve() if args.theme_dir else repo / "assets" / "theme-previews"
    out = Path(args.out).resolve() if args.out else repo / "assets" / "intro" / "profile-intro.gif"
    work = Path(args.work_dir).resolve() if args.work_dir else repo / ".intro-work"
    if not svg_dir.is_dir():
        fail(f"svg dir not found: {svg_dir}")
    if not theme_dir.is_dir():
        fail(f"theme dir not found: {theme_dir}")
    if shutil.which(args.ffmpeg) is None and not Path(args.ffmpeg).is_file():
        fail(f"ffmpeg not found: {args.ffmpeg}")

    chrome = find_chrome(args.chrome or None)
    work.mkdir(parents=True, exist_ok=True)
    plates = rasterize_plates(chrome, svg_dir, storyboard["plates"], work, scale)
    palettes = list(storyboard.get("palettes") or [])
    if not palettes:
        fail("storyboard palettes is empty")
    theme_plates = []
    for palette in palettes:
        theme_plates.append({"id": f"{palette}-light", "file": f"{palette}-light.svg"})
        theme_plates.append({"id": palette, "file": f"{palette}.svg"})
    theme_images = rasterize_plates(chrome, theme_dir, theme_plates, work, scale, prefix="theme-")
    theme_strip = render_theme_strip(theme_images, palettes)
    frames_dir = work / "frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frame_count = compose_frames(storyboard, plates, theme_strip, frames_dir, duration, fps, width, height)

    gif_path = None
    mp4_path = None
    if args.format in ("gif", "both"):
        gif_path = out if out.suffix.lower() == ".gif" else out.with_suffix(".gif")
    if args.format in ("mp4", "both"):
        mp4_path = out.with_suffix(".mp4") if out.suffix.lower() == ".gif" else (
            out if out.suffix.lower() == ".mp4" else out.with_suffix(".mp4")
        )
        if args.format == "mp4":
            gif_path = None
            mp4_path = out if out.suffix.lower() == ".mp4" else out.with_suffix(".mp4")

    encode(args.ffmpeg, frames_dir, fps, gif_path, mp4_path)
    measured = probe_duration(gif_path or mp4_path)
    if measured > 20.05:
        fail(f"encoded duration {measured:.2f}s exceeds 20s")

    report = {
        "ok": True,
        "gif": str(gif_path) if gif_path else None,
        "mp4": str(mp4_path) if mp4_path else None,
        "report": str((gif_path or mp4_path).with_name("profile-intro.json")),
        "duration_s": round(measured, 3),
        "fps": fps,
        "frames": frame_count,
        "width": width,
        "height": height,
        "plates": [plate["file"] for plate in storyboard["plates"]],
        "palettes": palettes,
        "shots": [shot["id"] for shot in storyboard["shots"]],
        "inputs": {
            "repo": str(repo),
            "storyboard": str(Path(args.storyboard).resolve()),
            "svg_dir": str(svg_dir),
            "theme_dir": str(theme_dir),
            "format": args.format,
        },
    }
    report_path = Path(report["report"])
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
