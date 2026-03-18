#!/usr/bin/env python3
"""Seed persona contract files into the configured backing store."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.persona_tool_lib import ROOT, default_store


DEFAULT_INCLUDE = [
    "bigeye/soul/index.yaml",
    "bigeye/soul/report_generation_rules.yaml",
]


def seed_file(store, path: str) -> None:
    source = (ROOT / path).resolve()
    if not source.exists():
        raise FileNotFoundError(f"Missing source file: {path}")
    store.write_text(path, source.read_text())
    print(f"seeded {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed persona files into the configured store.")
    parser.add_argument(
        "--include-revisions",
        action="store_true",
        help="Seed existing local revision snapshots as well.",
    )
    args = parser.parse_args()

    store = default_store()
    for path in DEFAULT_INCLUDE:
        seed_file(store, path)

    for persona_file in sorted((ROOT / "bigeye" / "soul").glob("*.yaml")):
        seed_file(store, persona_file.relative_to(ROOT).as_posix())

    if args.include_revisions:
        revision_root = ROOT / "bigeye" / "revisions"
        if revision_root.exists():
            for revision in sorted(revision_root.rglob("*.yaml")):
                seed_file(store, revision.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    main()
