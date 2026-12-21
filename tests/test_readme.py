"""What the repository tells its users: the example config, the profile README template, the project README."""

import re
from pathlib import Path

import pytest
import yaml

from generator import build
from generator.config import validate_config
from generator.data import load_demo
from generator.plates import VARIANTS
from generator.readme import sync_projects

ROOT = Path(__file__).resolve().parent.parent
FILES = {f"{stem}{suffix}.svg" for stem in build.RENDERERS for suffix, _mode, _mobile in VARIANTS}
PICTURE = re.compile(r"<picture>(.*?)</picture>", re.S)


def pictures(markdown):
    """[(sources as (media, file), the file of the fallback <img>)] for every <picture> block."""
    found = []
    for block in PICTURE.findall(markdown):
        sources = re.findall(r'<source media="([^"]+)" srcset="(?:\./|\.\./)assets/generated/([^"]+)"', block)
        fallback = re.search(r'<img src="(?:\./|\.\./)assets/generated/([^"]+)"', block)
        found.append((sources, fallback.group(1) if fallback else None))
    return found


def default_mode():
    """The README fallback: this profile's config.yml, or dark when that file is absent."""
    path = ROOT / "config.yml"
    if not path.exists():
        return "dark"
    theme = yaml.safe_load(path.read_text(encoding="utf-8")).get("theme") or {}
    return theme.get("default", "dark")


def expected_picture(stem, mode=None):
    mode = default_mode() if mode is None else mode
    if mode == "light":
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


# ── config.example.yml ───────────────────────────────────────────────────────

def example():
    return yaml.safe_load((ROOT / "config.example.yml").read_text(encoding="utf-8"))


def test_the_example_config_shows_the_new_keys_at_their_defaults():
    raw = example()
    assert raw["theme"] == {"default": "dark", "dark": "deep-sky", "light": "deep-sky"}
    assert raw["motion"] is True
    assert all("color" not in arm for arm in raw["innate_vars"])


def test_the_example_config_mentions_every_optional_key_even_if_commented_out():
    text = (ROOT / "config.example.yml").read_text(encoding="utf-8")
    for key in ("repos:", "cyanotype", "mint", "raw", "void:", "text_bright:", "synapse_cyan:", "arm:"):
        assert key in text, key


def test_the_example_config_draws_exactly_what_the_version_one_example_drew():
    """The nine colours it used to carry were the defaults, so dropping them changes nothing."""
    old = yaml.safe_load((ROOT / "tests" / "fixtures" / "config_v1.yml").read_text(encoding="utf-8"))
    assert build.render_all(validate_config(example()), load_demo()) == \
        build.render_all(validate_config(old), load_demo())


# ── docs/README.profile.md ───────────────────────────────────────────────────

PROFILE = ROOT / "docs" / "README.profile.md"


def test_the_profile_readme_has_one_picture_per_plate_in_the_order_of_the_build():
    blocks = pictures(PROFILE.read_text(encoding="utf-8"))
    assert [fallback for _sources, fallback in blocks] == [
        expected_picture(stem)[1] for stem in build.RENDERERS
    ]


def test_each_picture_offers_the_other_scheme_before_the_default():
    for sources, fallback in pictures(PROFILE.read_text(encoding="utf-8")):
        stem = fallback.replace("-light.svg", "").replace(".svg", "")
        assert (sources, fallback) == expected_picture(stem)


def test_every_image_the_profile_readme_points_at_is_one_the_generator_writes():
    text = PROFILE.read_text(encoding="utf-8")
    named = set(re.findall(r"\.\./assets/generated/([\w.-]+\.svg)", text))
    assert named == FILES


def test_every_picture_describes_its_plate_for_who_cannot_see_it():
    text = PROFILE.read_text(encoding="utf-8")
    alts = re.findall(r'<img src="\.\./assets/generated/[^"]+" width="850" alt="([^"]+)"', text)
    assert len(alts) == 4 and len(set(alts)) == 4 and all(len(alt) > 12 for alt in alts)


# ── README.md and what ships with it ─────────────────────────────────────────

def test_the_github_profile_readme_keeps_the_generated_pictures():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    blocks = pictures(text)
    assert [fallback for _sources, fallback in blocks] == [
        expected_picture(stem)[1] for stem in build.RENDERERS
    ]
    assert "assets/generated/" in text
    assert "uv sync" not in text


def test_the_project_readme_previews_every_plate_with_the_same_picture_blocks():
    if "## Architecture" not in (ROOT / "README.md").read_text(encoding="utf-8"):
        pytest.skip("README.md is a profile README here, not the project's")
    blocks = pictures((ROOT / "README.md").read_text(encoding="utf-8"))
    assert [fallback for _sources, fallback in blocks] == [f"{stem}.svg" for stem in build.RENDERERS]
    for sources, fallback in blocks:
        stem = fallback[:-len(".svg")]
        assert [name for _media, name in sources] == [f"{stem}-mobile-light.svg", f"{stem}-mobile.svg",
                                                      f"{stem}-light.svg"]


def test_every_file_the_readmes_point_at_exists_in_the_repository():
    for readme in ("README.md", "docs/README.md", "docs/README.profile.md", "docs/USE_CASE.md"):
        path = ROOT / readme
        text = path.read_text(encoding="utf-8")
        assets = set(re.findall(r'(?:src|srcset)="([^"]+)"', text))
        links = set(re.findall(r"\]\(([^)]+)\)", text))
        for target in assets | {link for link in links if not link.startswith("http")}:
            resolved = (path.parent / target).resolve()
            assert resolved.exists(), f"{readme} points at {target}"


def test_the_preview_images_are_what_the_demo_mode_draws_today():
    """`make demo` refreshes them. A fork that has its own config.yml shows its own profile instead."""
    if (ROOT / "config.yml").exists():
        pytest.skip("this checkout has its own config.yml: its images are its profile's, not the demo's")
    config = validate_config(example())
    for name, svg in build.render_all(config, load_demo()).items():
        path = ROOT / "assets" / "generated" / name
        assert path.exists(), f"{name} is missing: run `make demo`"
        assert path.read_text(encoding="utf-8") == svg, f"{name} is stale: run `make demo`"
    assert {p.name for p in (ROOT / "assets" / "generated").glob("*.svg")} == FILES


def test_sync_projects_rewrites_the_list_and_leaves_the_rest_of_the_file(tmp_path):
    path = tmp_path / "config.yml"
    path.write_text("username: ada\n\nprojects:\n- repo: ada/engine\n\ntheme:\n  default: light\n",
                    encoding="utf-8")
    projects = [{"repo": "ada/engine", "description": "Notes", "arm": 0}]
    assert sync_projects(path, projects) is True
    text = path.read_text(encoding="utf-8")
    assert yaml.safe_load(text)["projects"] == projects
    assert "username: ada" in text and "default: light" in text
    assert sync_projects(path, projects) is False
    empty = tmp_path / "empty.yml"
    empty.write_text("username: ada\nprojects: []\ntheme:\n  default: light\n", encoding="utf-8")
    assert sync_projects(empty, projects) is True
    assert yaml.safe_load(empty.read_text(encoding="utf-8"))["projects"] == projects
    assert empty.read_text(encoding="utf-8").count("projects:") == 1


def test_the_version_is_two():
    import generator
    assert generator.__version__ == "2.0.0"
    assert "## 2.0.0" in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")


def test_the_readme_describes_the_modules_that_exist():
    text = (ROOT / "docs" / "README.md").read_text(encoding="utf-8")
    if "## Architecture" not in text:
        pytest.skip("docs/README.md is a profile guide here, not the upstream project README")
    tree = text[text.index("## Architecture"):]
    for module in re.findall(r"[├└]── (\w+\.py)", tree):
        assert list((ROOT / "generator").rglob(module)), f"README lists {module}, which is not there"
    for path in sorted((ROOT / "generator").glob("*.py")) + sorted((ROOT / "generator" / "plates").glob("*.py")):
        if path.name not in ("__init__.py", "tech_catalog.py"):
            assert path.name in tree, f"{path.name} is missing from the README's architecture"
