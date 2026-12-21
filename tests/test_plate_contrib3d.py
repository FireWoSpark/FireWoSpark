"""The 3D contribution plate, ported from github-profile-3d-contrib."""

import xml.etree.ElementTree as ET
from dataclasses import replace

import yaml

from generator.contrib3d.colors import darker, parse
from generator.contrib3d.render import render
from generator.config import validate_config
from tests.snapshot import load_demo
from generator.themes import get_theme


def demo_theme(mode="light"):
    with open("config.example.yml", encoding="utf-8") as handle:
        config = validate_config(yaml.safe_load(handle))
    return get_theme(config["themes"][mode], mode, config["themes"]["overrides"])


def test_darker_matches_the_d3_factor():
    assert parse("#ffffff") == (255, 255, 255)
    assert darker("#ffffff", 1) == "#b2b2b2"


def test_the_plate_is_well_formed_and_names_the_account():
    svg = render(load_demo(), demo_theme(), mobile=False, motion=True)
    root = ET.fromstring(svg)
    assert root.attrib["viewBox"] == "0 0 850 564"
    assert "3D contributions of innate-dev" in svg
    assert "contributions" in svg
    assert svg.count("<rect") > 300


def test_mobile_uses_the_narrow_viewbox():
    svg = render(load_demo(), demo_theme("dark"), mobile=True, motion=False)
    assert 'viewBox="0 0 640 425"' in svg
    assert "<style" not in svg


def test_without_days_the_plate_says_the_calendar_is_missing():
    snap = replace(load_demo(), days=None, weeks=None, total_contributions=None)
    svg = render(snap, demo_theme(), motion=False)
    assert "Contribution calendar is unavailable" in svg
