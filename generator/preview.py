"""Write one galaxy header per palette so the looks can be compared side by side."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import yaml

from generator import model
from generator.config import validate_config
from generator.data import load_demo
from generator.plates import galaxy
from generator.themes import PALETTES, get_theme

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "theme-previews"


def write_previews(out_dir: Optional[Path] = None) -> list[Path]:
    """Draw every palette in dark and light. Returns the files written."""
    config_path = ROOT / "config.yml"
    if not config_path.exists():
        config_path = ROOT / "config.example.yml"
    config = validate_config(yaml.safe_load(config_path.read_text(encoding="utf-8")))
    snap = load_demo()
    view = model.galaxy(snap, config)
    target = Path(out_dir) if out_dir is not None else OUT
    target.mkdir(parents=True, exist_ok=True)
    written = []
    for palette in PALETTES:
        for mode in ("dark", "light"):
            theme = get_theme(palette, mode)
            svg = galaxy.render(view, config["profile"], theme, False, False, seed=snap.login)
            suffix = "" if mode == "dark" else "-light"
            path = target / f"{palette}{suffix}.svg"
            path.write_text(svg, encoding="utf-8")
            written.append(path)
    return written


def run_preview() -> None:
    written = write_previews()
    print(f"wrote {len(written)} previews to {OUT}")
