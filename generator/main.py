"""Entry point for the GitHub profile README generator."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import requests
import yaml

from generator import board, build, data, model
from generator.config import ConfigError, full_key, validate_config
from generator.readme import sync_projects, sync_readmes

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = Path("assets") / "generated"


def run(config_path, out_dir, token: str, today: date, http=requests) -> list:
    """Read the config, get the profile's data, draw every plate and write the files.

    Returns the paths written. Everything is drawn before anything is written,
    so a failure (ConfigError, data.DataError, a network error) leaves the
    images of the last good run untouched.
    """
    try:
        with open(config_path, encoding="utf-8") as handle:
            raw = yaml.safe_load(handle)
    except (yaml.YAMLError, UnicodeDecodeError) as error:
        raise ConfigError(f"the config file could not be read as YAML: {error}") from error
    config = validate_config(raw)

    featured = {}                                    # each featured project once, as first written
    for project in config["projects"]:
        featured.setdefault(full_key(project["repo"], config["username"]), str(project["repo"]).strip())
    snap = data.fetch(config["username"], token, list(featured.values()), today, http=http)
    missing, pins = model.unmatched(snap, config)
    for name in missing:
        logger.warning("Featured project '%s' was not found on GitHub; it is left out.", name)
    for name in pins:
        logger.warning("innate_vars lists the repository '%s', which is not one of the stars drawn; "
                       "check its spelling.", name)
    config["projects"] = model.auto_projects(snap, config)
    files = build.render_all(config, snap)

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, svg in files.items():
        path = out_dir / name
        path.write_text(svg, encoding="utf-8")
        written.append(path)
    if sync_projects(Path(config_path), config["projects"]):
        logger.info("config.yml projects now follow the live repositories.")
    for stale in out_dir.glob("stats-card*.svg"):
        stale.unlink()
    return written


def generate(args) -> None:
    """The `generate` command: config.yml into assets/generated."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    config_path = ROOT / "config.yml"
    if not config_path.exists():
        logger.error("config.yml not found. Copy config.example.yml to config.yml and edit it.")
        sys.exit(1)

    try:
        written = run(config_path, ROOT / OUTPUT, os.environ.get("GITHUB_TOKEN", ""),
                      datetime.now(timezone.utc).date())
    except ConfigError as error:
        logger.error("Invalid config: %s", error)
        sys.exit(1)
    except (data.DataError, requests.exceptions.RequestException) as error:
        logger.error("Could not read the profile from GitHub: %s. The existing images were left as they were.", error)
        sys.exit(1)
    with open(config_path, encoding="utf-8") as handle:
        default = validate_config(yaml.safe_load(handle))["themes"]["default"]
    changed = sync_readmes(ROOT, default)
    if changed:
        logger.info("README pictures now fall back to the %s theme.", default)
    logger.info("Done: %d SVGs written to %s.", len(written), ROOT / OUTPUT)


def generate_contrib3d(args) -> None:
    """The `contrib3d` command: write only the 3D contribution plate."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    config_path = ROOT / "config.yml"
    if not config_path.exists():
        logger.error("config.yml not found. Copy config.example.yml to config.yml and edit it.")
        sys.exit(1)
    try:
        with open(config_path, encoding="utf-8") as handle:
            config = validate_config(yaml.safe_load(handle))
        snap = data.fetch(config["username"], os.environ.get("GITHUB_TOKEN", ""), [],
                          datetime.now(timezone.utc).date())
        files = {name: svg for name, svg in build.render_all(config, snap).items() if name.startswith("contrib-3d")}
        out_dir = ROOT / OUTPUT
        out_dir.mkdir(parents=True, exist_ok=True)
        for name, svg in files.items():
            (out_dir / name).write_text(svg, encoding="utf-8")
    except ConfigError as error:
        logger.error("Invalid config: %s", error)
        sys.exit(1)
    except (data.DataError, requests.exceptions.RequestException) as error:
        logger.error("Could not read the profile from GitHub: %s. The existing images were left as they were.", error)
        sys.exit(1)
    changed = sync_readmes(ROOT, config["themes"]["default"])
    if changed:
        logger.info("README pictures now fall back to the %s theme.", config["themes"]["default"])
    logger.info("Done: %d 3D contribution SVGs written to %s.", len(files), ROOT / OUTPUT)


def generate_pages(args) -> None:
    """The `pages` command: write the static status board to site/."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    config_path = ROOT / "config.yml"
    if not config_path.exists():
        logger.error("config.yml not found. Copy config.example.yml to config.yml and edit it.")
        sys.exit(1)
    try:
        with open(config_path, encoding="utf-8") as handle:
            config = validate_config(yaml.safe_load(handle))
        payload = board.fetch_board(config["username"], os.environ.get("GITHUB_TOKEN", ""),
                                    config.get("projects") or [])
        page = board.write_site(payload, ROOT / board.OUT)
    except ConfigError as error:
        logger.error("Invalid config: %s", error)
        sys.exit(1)
    except (data.DataError, requests.exceptions.RequestException) as error:
        logger.error("Could not read the repositories from GitHub: %s. The existing page was left as it was.", error)
        sys.exit(1)
    logger.info("Done: status board written to %s.", page)


def main(argv=None) -> None:
    invoked = Path(sys.argv[0]).name
    prog = invoked if invoked in ("profile", "readme") else "profile"
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Generate the GitHub profile SVGs from config.yml",
    )
    subparsers = parser.add_subparsers(dest="command")

    subparsers.add_parser("init", help="Interactive setup wizard to create config.yml")
    subparsers.add_parser("generate", help="Generate SVGs from config.yml and live GitHub data")
    subparsers.add_parser("preview", help="Write one header image per palette to assets/theme-previews")
    subparsers.add_parser("contrib3d", help="Generate only the 3D contribution profile SVGs")
    subparsers.add_parser("pages", help="Write the static issue and pull request board to site/")

    args = parser.parse_args(argv)

    if args.command == "init":
        from generator.cli_init import run_init
        run_init()
    elif args.command == "preview":
        from generator.preview import run_preview
        run_preview()
    elif args.command == "contrib3d":
        generate_contrib3d(args)
    elif args.command == "pages":
        generate_pages(args)
    else:
        generate(args)


if __name__ == "__main__":
    main()
