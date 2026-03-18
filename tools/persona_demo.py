#!/usr/bin/env python3
"""Run an isolated end-to-end persona approval demo."""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.persona_tool_lib import (
    LocalStore,
    RevisionOperation,
    approve_revision,
    create_revision,
    list_pending_revisions,
    list_promotable_revisions,
    load_persona,
    mark_revision_promoted,
    reject_revision,
    revision_history,
)


def print_section(title: str) -> None:
    print(f"\n== {title} ==")


def dump_yaml(data) -> None:
    print(yaml.safe_dump(data, sort_keys=False, allow_unicode=False).strip())


def summarize_revisions(items):
    return [
        {
            "revision_id": item["revision_id"],
            "persona_id": item["persona_id"],
            "summary": item["summary"],
            "approval_status": item["approval_status"],
            "promotion_status": item["promotion_status"],
            "created_at_utc": item["created_at_utc"],
        }
        for item in items
    ]


def build_demo_store() -> tuple[Path, LocalStore]:
    temp_root = Path(tempfile.mkdtemp(prefix="persona-demo-"))
    (temp_root / "bigeye").mkdir(parents=True, exist_ok=True)
    shutil.copytree(PROJECT_ROOT / "bigeye" / "soul", temp_root / "bigeye" / "soul")
    return temp_root, LocalStore(temp_root)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the persona approval workflow demo.")
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="Delete the temporary demo workspace after printing the results.",
    )
    args = parser.parse_args()

    temp_root, store = build_demo_store()
    try:
        print(f"Demo workspace: {temp_root}")

        print_section("Initial Persona")
        _, initial_persona = load_persona(store, "it_director")
        print(f"version={initial_persona['version']}")
        print(f"review_cadence={initial_persona['review_cadence']}")

        print_section("Create Pending Revision")
        revision = create_revision(
            store,
            persona_id="it_director",
            author="demo-author",
            summary="Refine executive wording for review demo",
            operations=[
                RevisionOperation(
                    path="analytic_requests[0].request",
                    value="Show trusted coverage by workspace and business priority.",
                ),
                RevisionOperation(
                    path="review_cadence",
                    value="daily_and_weekly_summary",
                ),
            ],
        )
        dump_yaml(
            {
                "revision_id": revision.revision_id,
                "approval_status": revision.approval_status,
                "promotion_status": revision.promotion_status,
                "base_version": revision.base_version,
                "new_version": revision.new_version,
            }
        )

        print_section("Pending Queue")
        dump_yaml(summarize_revisions(list_pending_revisions(store)))

        print_section("Approve Revision")
        approved = approve_revision(
            store,
            persona_id="it_director",
            revision_id=revision.revision_id,
            approver="demo-reviewer",
            decision_notes="Change is aligned with the executive review standard.",
        )
        dump_yaml(
            {
                "revision_id": approved["revision_id"],
                "approval_status": approved["approval_status"],
                "promotion_status": approved["promotion_status"],
                "approved_by": approved["approval"]["approved_by"],
            }
        )

        print_section("Live Persona After Approval")
        _, approved_persona = load_persona(store, "it_director")
        dump_yaml(
            {
                "version": approved_persona["version"],
                "review_cadence": approved_persona["review_cadence"],
                "request_1": approved_persona["analytic_requests"][0]["request"],
                "revision_metadata": approved_persona["revision_metadata"],
            }
        )

        print_section("Promotable Queue")
        dump_yaml(summarize_revisions(list_promotable_revisions(store)))

        print_section("Mark Promoted")
        promoted = mark_revision_promoted(
            store,
            persona_id="it_director",
            revision_id=revision.revision_id,
            promoter="demo-release-manager",
            promotion_reference="demo/pr/123",
        )
        dump_yaml(
            {
                "revision_id": promoted["revision_id"],
                "promotion_status": promoted["promotion_status"],
                "promotion_reference": promoted["promotion"]["promotion_reference"],
            }
        )

        print_section("Rejected Example")
        rejected_revision = create_revision(
            store,
            persona_id="project_manager",
            author="demo-author",
            summary="Intentionally rejected example",
            operations=[
                RevisionOperation(path="review_cadence", value="hourly"),
            ],
        )
        rejected = reject_revision(
            store,
            persona_id="project_manager",
            revision_id=rejected_revision.revision_id,
            reviewer="demo-reviewer",
            decision_notes="Too aggressive for this persona.",
        )
        dump_yaml(
            {
                "revision_id": rejected["revision_id"],
                "approval_status": rejected["approval_status"],
                "decision_notes": rejected["approval"]["decision_notes"],
            }
        )

        print_section("History Snapshot")
        dump_yaml(summarize_revisions(revision_history(store, "it_director")))

        print_section("Inspect Demo Files")
        print(f"persona_file={temp_root / 'bigeye' / 'soul' / 'it_director.yaml'}")
        print(f"revision_dir={temp_root / 'bigeye' / 'revisions' / 'it_director'}")
    finally:
        if args.cleanup:
            shutil.rmtree(temp_root, ignore_errors=True)


if __name__ == "__main__":
    main()
