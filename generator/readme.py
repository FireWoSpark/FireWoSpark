"""Keep the profile README pictures in step with theme.default."""

from __future__ import annotations

import re
from pathlib import Path

from generator.build import RENDERERS

ASSET = r'(?:\./|\.\./)assets/generated/'
PICTURE = re.compile(
    r'(<picture>\n)'
    rf'(?:[ \t]*<source media="[^"]+" srcset="{ASSET}[^"]+">\n)+'
    rf'[ \t]*<img src="{ASSET}[^"]+"([^>]*)>'
    r'(\n[ \t]*</picture>)',
)
STEM = re.compile(rf'{ASSET}([\w-]+?)(?:-mobile)?(?:-light)?\.svg')


def sources_for(stem: str, default: str) -> tuple[list[tuple[str, str]], str]:
    """Media queries and the fallback file for one plate."""
    if default == "light":
        return [
            ("(max-width: 600px) and (prefers-color-scheme: dark)", f"{stem}-mobile.svg"),
            ("(max-width: 600px)", f"{stem}-mobile-light.svg"),
            ("(prefers-color-scheme: dark)", f"{stem}.svg"),
        ], f"{stem}-light.svg"
    return [
        ("(max-width: 600px) and (prefers-color-scheme: light)", f"{stem}-mobile-light.svg"),
        ("(max-width: 600px)", f"{stem}-mobile.svg"),
        ("(prefers-color-scheme: light)", f"{stem}-light.svg"),
    ], f"{stem}.svg"


def _prefix(match: re.Match) -> str:
    return "../" if "../assets/generated/" in match.group(0) else "./"


def _rewrite(match: re.Match, default: str) -> str:
    found = STEM.search(match.group(0))
    if not found or found.group(1) not in RENDERERS:
        return match.group(0)
    stem = found.group(1)
    prefix = _prefix(match)
    sources, fallback = sources_for(stem, default)
    lines = [f'    <source media="{media}" srcset="{prefix}assets/generated/{name}">' for media, name in sources]
    img = f'    <img src="{prefix}assets/generated/{fallback}"{match.group(2)}>'
    return match.group(1) + "\n".join(lines) + "\n" + img + match.group(3)


def sync_pictures(path: Path, default: str) -> bool:
    """Rewrite picture tags in a README. Returns True if the file changed."""
    text = path.read_text(encoding="utf-8")
    updated = PICTURE.sub(lambda match: _rewrite(match, default), text)
    if updated == text:
        return False
    path.write_text(updated, encoding="utf-8")
    return True


def sync_projects(path: Path, projects: list) -> bool:
    """Rewrite the config's projects list. Returns True if the file changed."""
    import yaml

    text = path.read_text(encoding="utf-8")
    loaded = yaml.safe_load(text) or {}
    if (loaded.get("projects") or []) == projects:
        return False
    block = yaml.safe_dump({"projects": projects}, default_flow_style=False, sort_keys=False,
                           allow_unicode=True).rstrip() + "\n"
    updated, count = re.subn(r"^projects:(?: *\[\])?\n(?:(?:[ \t].*|- .*)\n?)*", block, text, count=1, flags=re.M)
    if count == 0:
        updated = text.rstrip() + "\n\n" + block
    if updated == text:
        return False
    path.write_text(updated, encoding="utf-8")
    return True


def sync_readmes(root: Path, default: str) -> list[Path]:
    """Update every profile README that already points at the generated plates."""
    changed = []
    for name in ("README.md", "docs/README.md", "docs/README.profile.md"):
        path = root / name
        if path.exists() and "assets/generated/" in path.read_text(encoding="utf-8"):
            if sync_pictures(path, default):
                changed.append(path)
    return changed
