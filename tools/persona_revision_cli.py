#!/usr/bin/env python3
"""CLI for listing and revising persona contracts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.persona_tool_lib import (
    approve_revision,
    create_revision,
    default_store,
    get_revision,
    list_pending_revisions,
    list_personas,
    list_promotable_revisions,
    load_persona,
    mark_revision_promoted,
    parse_operation,
    reject_revision,
    revision_history,
)


def dump(data: Any, as_json: bool) -> None:
    if as_json:
        print(json.dumps(data, indent=2, sort_keys=False))
        return
    print(yaml.safe_dump(data, sort_keys=False, allow_unicode=False))


def command_list(args: argparse.Namespace) -> None:
    dump(list_personas(default_store()), as_json=args.json)


def command_show(args: argparse.Namespace) -> None:
    path, persona = load_persona(default_store(), args.persona_id)
    payload = {"persona_path": path, "persona": persona}
    dump(payload, as_json=args.json)


def command_history(args: argparse.Namespace) -> None:
    dump(revision_history(default_store(), args.persona_id), as_json=args.json)


def command_revision(args: argparse.Namespace) -> None:
    dump(
        get_revision(default_store(), args.persona_id, args.revision_id),
        as_json=args.json,
    )


def command_pending(args: argparse.Namespace) -> None:
    dump(list_pending_revisions(default_store()), as_json=args.json)


def command_promotable(args: argparse.Namespace) -> None:
    dump(list_promotable_revisions(default_store()), as_json=args.json)


def command_revise(args: argparse.Namespace) -> None:
    operations = [parse_operation(raw) for raw in args.set_values]
    revision = create_revision(
        default_store(),
        persona_id=args.persona_id,
        author=args.author,
        summary=args.summary,
        operations=operations,
        expected_version=args.expected_version,
    )
    payload = {
        "persona_id": revision.persona_id,
        "persona_path": revision.persona_path,
        "revision_id": revision.revision_id,
        "revision_path": revision.revision_path,
        "created_at_utc": revision.created_at_utc,
        "base_version": revision.base_version,
        "new_version": revision.new_version,
        "summary": revision.summary,
        "author": revision.author,
        "operations": [{"path": op.path, "value": op.value} for op in revision.operations],
    }
    dump(payload, as_json=args.json)


def command_approve(args: argparse.Namespace) -> None:
    dump(
        approve_revision(
            default_store(),
            persona_id=args.persona_id,
            revision_id=args.revision_id,
            approver=args.reviewer,
            decision_notes=args.decision_notes,
            expected_persona_version=args.expected_persona_version,
        ),
        as_json=args.json,
    )


def command_reject(args: argparse.Namespace) -> None:
    dump(
        reject_revision(
            default_store(),
            persona_id=args.persona_id,
            revision_id=args.revision_id,
            reviewer=args.reviewer,
            decision_notes=args.decision_notes,
        ),
        as_json=args.json,
    )


def command_promote(args: argparse.Namespace) -> None:
    dump(
        mark_revision_promoted(
            default_store(),
            persona_id=args.persona_id,
            revision_id=args.revision_id,
            promoter=args.promoter,
            promotion_reference=args.promotion_reference,
        ),
        as_json=args.json,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Manage Bigeye persona contracts and revisions."
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of YAML.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("list", help="List personas").set_defaults(func=command_list)

    show = subparsers.add_parser("show", help="Show a persona contract")
    show.add_argument("--persona-id", required=True)
    show.set_defaults(func=command_show)

    history = subparsers.add_parser("history", help="List persona revisions")
    history.add_argument("--persona-id", required=True)
    history.set_defaults(func=command_history)

    subparsers.add_parser("pending", help="List pending revisions").set_defaults(
        func=command_pending
    )

    subparsers.add_parser("promotable", help="List approved revisions pending promotion").set_defaults(
        func=command_promotable
    )

    revision = subparsers.add_parser("revision", help="Show one revision")
    revision.add_argument("--persona-id", required=True)
    revision.add_argument("--revision-id", required=True)
    revision.set_defaults(func=command_revision)

    revise = subparsers.add_parser("revise", help="Create a persona revision")
    revise.add_argument("--persona-id", required=True)
    revise.add_argument("--author", required=True)
    revise.add_argument("--summary", required=True)
    revise.add_argument(
        "--expected-version",
        type=int,
        help="Fail if the current persona version does not match.",
    )
    revise.add_argument(
        "--set",
        dest="set_values",
        action="append",
        required=True,
        help="Mutation in path=value form. Value accepts JSON.",
    )
    revise.set_defaults(func=command_revise)

    approve = subparsers.add_parser("approve", help="Approve a pending revision")
    approve.add_argument("--persona-id", required=True)
    approve.add_argument("--revision-id", required=True)
    approve.add_argument("--reviewer", required=True)
    approve.add_argument("--decision-notes")
    approve.add_argument("--expected-persona-version", type=int)
    approve.set_defaults(func=command_approve)

    reject = subparsers.add_parser("reject", help="Reject a pending revision")
    reject.add_argument("--persona-id", required=True)
    reject.add_argument("--revision-id", required=True)
    reject.add_argument("--reviewer", required=True)
    reject.add_argument("--decision-notes")
    reject.set_defaults(func=command_reject)

    promote = subparsers.add_parser("promote", help="Mark an approved revision as promoted")
    promote.add_argument("--persona-id", required=True)
    promote.add_argument("--revision-id", required=True)
    promote.add_argument("--promoter", required=True)
    promote.add_argument("--promotion-reference")
    promote.set_defaults(func=command_promote)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
