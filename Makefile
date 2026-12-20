# FireWoSpark profile — uv manages the environment, the CLI, and the build
.PHONY: install test lint generate demo preview build fonts

install:
	uv sync

test:
	uv run pytest -q

lint:
	uv run python -m compileall -q generator tools tests
	uv run pytest -q --collect-only > /dev/null

generate:
	uv run profile generate

demo:
	uv run profile generate --demo

preview:
	uv run profile preview

build:
	uv build

fonts:
	uv sync --group fonts
	uv run python tools/build_font_atlas.py
