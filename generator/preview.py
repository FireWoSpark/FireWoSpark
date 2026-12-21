"""Write one header image per palette so the looks can be compared side by side."""

from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import requests
import yaml

from generator import data, model
from generator.config import ConfigError, validate_config
from generator.plates import innate
from generator.themes import PALETTES, get_theme

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "theme-previews"


def write_previews(out_dir: Optional[Path] = None) -> list[Path]:
    """Draw every palette in dark and light. Returns the files written."""
    config_path = ROOT / "config.yml"
    if not config_path.exists():
        raise FileNotFoundError("config.yml not found. Copy config.example.yml to config.yml and edit it.")
    config = validate_config(yaml.safe_load(config_path.read_text(encoding="utf-8")))
    snap = data.fetch(config["username"], os.environ.get("GITHUB_TOKEN", ""), [],
                      datetime.now(timezone.utc).date())
    view = model.innate(snap, config)
    target = Path(out_dir) if out_dir is not None else OUT
    target.mkdir(parents=True, exist_ok=True)
    written = []
    for palette in PALETTES:
        for mode in ("dark", "light"):
            theme = get_theme(palette, mode)
            svg = innate.render(view, config["profile"], theme, False, False, seed=snap.login)
            suffix = "" if mode == "dark" else "-light"
            path = target / f"{palette}{suffix}.svg"
            path.write_text(svg, encoding="utf-8")
            written.append(path)
    return written


def run_preview() -> None:
    try:
        written = write_previews()
    except FileNotFoundError as error:
        print(error)
        sys.exit(1)
    except ConfigError as error:
        print(f"Invalid config: {error}")
        sys.exit(1)
    except (data.DataError, requests.exceptions.RequestException) as error:
        print(f"Could not read the profile from GitHub: {error}")
        sys.exit(1)
    print(f"wrote {len(written)} previews to {OUT}")
