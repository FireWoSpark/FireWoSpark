"""Fixed GraphQL snapshot used only by tests and budget checks."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from generator.data import Snapshot, from_graphql

DEMO_FILE = Path(__file__).resolve().parent / "fixtures" / "profile_snapshot.json"


def load_demo() -> Snapshot:
    payload = json.loads(DEMO_FILE.read_text(encoding="utf-8"))
    return from_graphql(payload, date.fromisoformat(payload["today"]))
