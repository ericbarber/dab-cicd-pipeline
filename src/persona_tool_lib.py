#!/usr/bin/env python3
"""Persona contract storage, revision, and approval helpers."""

from __future__ import annotations

import copy
import json
import os
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

import yaml


ROOT = Path(__file__).resolve().parents[1]
SOUL_INDEX_PATH = "bigeye/soul/index.yaml"
REVISION_ROOT = "bigeye/revisions"

APPROVAL_PENDING = "pending_approval"
APPROVAL_APPROVED = "approved"
APPROVAL_REJECTED = "rejected"

PROMOTION_NOT_READY = "not_ready"
PROMOTION_PENDING = "pending_git_export"
PROMOTION_EXPORTED = "exported_to_git"
PROMOTION_LEGACY = "legacy_unknown"


@dataclass
class RevisionOperation:
    path: str
    value: Any


@dataclass
class PersonaRevision:
    revision_id: str
    revision_path: str
    persona_path: str
    persona_id: str
    author: str
    summary: str
    created_at_utc: str
    base_version: int
    new_version: int
    operations: list[RevisionOperation]
    approval_status: str
    promotion_status: str


class Store(Protocol):
    def read_text(self, path: str) -> str: ...
    def write_text(self, path: str, content: str) -> None: ...
    def exists(self, path: str) -> bool: ...
    def list_paths(self, prefix: str) -> list[str]: ...


class LocalStore:
    def __init__(self, root: Path | None = None) -> None:
        self.root = root or ROOT

    def _resolve(self, path: str) -> Path:
        return (self.root / path).resolve()

    def read_text(self, path: str) -> str:
        return self._resolve(path).read_text()

    def write_text(self, path: str, content: str) -> None:
        resolved = self._resolve(path)
        resolved.parent.mkdir(parents=True, exist_ok=True)
        resolved.write_text(content)

    def exists(self, path: str) -> bool:
        return self._resolve(path).exists()

    def list_paths(self, prefix: str) -> list[str]:
        resolved = self._resolve(prefix)
        if not resolved.exists():
            return []
        paths = []
        for child in resolved.rglob("*"):
            if child.is_file():
                paths.append(str(child.relative_to(self.root).as_posix()))
        return sorted(paths)


class S3Store:
    def __init__(self, bucket: str, prefix: str = "") -> None:
        import boto3

        self.bucket = bucket
        self.prefix = prefix.strip("/")
        self.client = boto3.client("s3")

    def _key(self, path: str) -> str:
        clean = path.strip("/")
        if not self.prefix:
            return clean
        return f"{self.prefix}/{clean}"

    def read_text(self, path: str) -> str:
        obj = self.client.get_object(Bucket=self.bucket, Key=self._key(path))
        return obj["Body"].read().decode("utf-8")

    def write_text(self, path: str, content: str) -> None:
        self.client.put_object(
            Bucket=self.bucket,
            Key=self._key(path),
            Body=content.encode("utf-8"),
            ContentType="text/yaml",
        )

    def exists(self, path: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=self._key(path))
            return True
        except Exception:
            return False

    def list_paths(self, prefix: str) -> list[str]:
        paginator = self.client.get_paginator("list_objects_v2")
        key_prefix = self._key(prefix)
        items: list[str] = []
        for page in paginator.paginate(Bucket=self.bucket, Prefix=key_prefix):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                if self.prefix:
                    key = key[len(self.prefix) + 1 :]
                items.append(key)
        return sorted(items)


def default_store() -> Store:
    backend = os.getenv("PERSONA_STORAGE_BACKEND", "local").strip().lower()
    if backend == "s3":
        bucket = os.getenv("PERSONA_S3_BUCKET", "").strip()
        if not bucket:
            raise ValueError("PERSONA_S3_BUCKET is required for PERSONA_STORAGE_BACKEND=s3")
        prefix = os.getenv("PERSONA_S3_PREFIX", "persona-tool").strip()
        return S3Store(bucket=bucket, prefix=prefix)
    return LocalStore()


def load_yaml(store: Store, path: str) -> dict[str, Any]:
    data = yaml.safe_load(store.read_text(path))
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} must have a top-level mapping")
    return data


def dump_yaml(data: dict[str, Any]) -> str:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=False)


def now_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def list_persona_index(store: Store) -> list[dict[str, Any]]:
    index = load_yaml(store, SOUL_INDEX_PATH)
    personas = index.get("personas", [])
    if not isinstance(personas, list):
        raise ValueError("bigeye/soul/index.yaml personas must be a list")
    return personas


def find_persona_entry(store: Store, persona_id: str) -> dict[str, Any]:
    for persona in list_persona_index(store):
        if persona.get("persona_id") == persona_id:
            return persona
    raise ValueError(f"Unknown persona_id: {persona_id}")


def load_persona(store: Store, persona_id: str) -> tuple[str, dict[str, Any]]:
    entry = find_persona_entry(store, persona_id)
    path = str(entry["file"])
    return path, load_yaml(store, path)


def revision_paths(store: Store, persona_id: str) -> list[str]:
    return store.list_paths(f"{REVISION_ROOT}/{persona_id}")


def path_tokens(path: str) -> list[str | int]:
    parts: list[str | int] = []
    for segment in path.split("."):
        if not segment:
            raise ValueError(f"Invalid empty path segment in '{path}'")
        matches = re.finditer(r"([^\[\]]+)|\[(\d+)\]", segment)
        found_any = False
        for match in matches:
            found_any = True
            key = match.group(1)
            idx = match.group(2)
            if key is not None:
                parts.append(key)
            elif idx is not None:
                parts.append(int(idx))
        if not found_any:
            raise ValueError(f"Invalid path segment '{segment}' in '{path}'")
    return parts


def set_path_value(target: Any, dotted_path: str, value: Any) -> None:
    tokens = path_tokens(dotted_path)
    current = target
    for token in tokens[:-1]:
        if isinstance(token, int):
            if not isinstance(current, list):
                raise ValueError(f"Path '{dotted_path}' expected list before index {token}")
            if token >= len(current):
                raise ValueError(f"Path '{dotted_path}' index {token} out of range")
            current = current[token]
        else:
            if not isinstance(current, dict):
                raise ValueError(f"Path '{dotted_path}' expected mapping before key '{token}'")
            if token not in current:
                current[token] = {}
            current = current[token]

    last = tokens[-1]
    if isinstance(last, int):
        if not isinstance(current, list):
            raise ValueError(f"Path '{dotted_path}' expected list for final index {last}")
        if last >= len(current):
            raise ValueError(f"Path '{dotted_path}' index {last} out of range")
        current[last] = value
    else:
        if not isinstance(current, dict):
            raise ValueError(f"Path '{dotted_path}' expected mapping for final key '{last}'")
        current[last] = value


def apply_operations(document: dict[str, Any], operations: list[RevisionOperation]) -> dict[str, Any]:
    updated = copy.deepcopy(document)
    for operation in operations:
        set_path_value(updated, operation.path, operation.value)
    return updated


def normalize_revision_payload(data: dict[str, Any]) -> dict[str, Any]:
    approval = data.get("approval")
    if not isinstance(approval, dict):
        approval = {
            "status": APPROVAL_APPROVED,
            "submitted_by": data.get("author"),
            "submitted_at_utc": data.get("created_at_utc"),
            "approved_by": data.get("author"),
            "approved_at_utc": data.get("created_at_utc"),
            "decision_notes": "legacy revision applied before approval workflow",
        }
        data["approval"] = approval

    approval.setdefault("status", APPROVAL_PENDING)
    approval.setdefault("submitted_by", data.get("author"))
    approval.setdefault("submitted_at_utc", data.get("created_at_utc"))
    approval.setdefault("approved_by", None)
    approval.setdefault("approved_at_utc", None)
    approval.setdefault("rejected_by", None)
    approval.setdefault("rejected_at_utc", None)
    approval.setdefault("decision_notes", None)

    promotion = data.get("promotion")
    if not isinstance(promotion, dict):
        promotion = {
            "status": PROMOTION_PENDING if approval["status"] == APPROVAL_APPROVED else PROMOTION_NOT_READY
        }
        if "legacy" in str(approval.get("decision_notes", "")):
            promotion["status"] = PROMOTION_LEGACY
        data["promotion"] = promotion

    promotion.setdefault(
        "status",
        PROMOTION_PENDING if approval["status"] == APPROVAL_APPROVED else PROMOTION_NOT_READY,
    )
    promotion.setdefault("promoted_by", None)
    promotion.setdefault("promoted_at_utc", None)
    promotion.setdefault("promotion_reference", None)

    data.setdefault("applied_at_utc", approval.get("approved_at_utc"))
    return data


def revision_summary(data: dict[str, Any]) -> dict[str, Any]:
    payload = copy.deepcopy(data)
    normalize_revision_payload(payload)
    payload["approval_status"] = payload["approval"]["status"]
    payload["promotion_status"] = payload["promotion"]["status"]
    return payload


def list_personas(store: Store) -> list[dict[str, Any]]:
    personas: list[dict[str, Any]] = []
    for entry in list_persona_index(store):
        persona_id = str(entry["persona_id"])
        persona_path, persona = load_persona(store, persona_id)
        pending_count = sum(
            1
            for revision in revision_history(store, persona_id)
            if revision.get("approval_status") == APPROVAL_PENDING
        )
        personas.append(
            {
                "persona_id": persona_id,
                "persona_path": persona_path,
                "display_name": persona.get("display_name", persona_id),
                "status": persona.get("status"),
                "version": persona.get("version", 1),
                "last_updated_utc": persona.get("last_updated_utc"),
                "dashboard_asset": entry.get("dashboard_asset"),
                "pending_revision_count": pending_count,
            }
        )
    return personas


def create_revision(
    store: Store,
    *,
    persona_id: str,
    author: str,
    summary: str,
    operations: list[RevisionOperation],
    expected_version: int | None = None,
) -> PersonaRevision:
    persona_path, persona = load_persona(store, persona_id)
    before = copy.deepcopy(persona)
    base_version = int(persona.get("version", 1))
    if expected_version is not None and base_version != expected_version:
        raise ValueError(
            f"Version mismatch for {persona_id}: expected {expected_version}, found {base_version}"
        )

    after = apply_operations(persona, operations)
    revision_id = uuid.uuid4().hex[:12]
    created_at = now_utc()
    after["version"] = base_version + 1
    after["last_updated_utc"] = created_at
    after["revision_metadata"] = {
        "last_revision_id": revision_id,
        "last_revision_summary": summary,
        "last_revision_author": author,
        "last_revision_at_utc": created_at,
        "approval_status": APPROVAL_PENDING,
    }

    revision_path = (
        f"{REVISION_ROOT}/{persona_id}/"
        f"{created_at.replace(':', '').replace('-', '')}_{revision_id}.yaml"
    )
    revision_payload = {
        "revision_id": revision_id,
        "persona_id": persona_id,
        "persona_path": persona_path,
        "author": author,
        "summary": summary,
        "created_at_utc": created_at,
        "base_version": base_version,
        "new_version": base_version + 1,
        "operations": [{"path": op.path, "value": op.value} for op in operations],
        "approval": {
            "status": APPROVAL_PENDING,
            "submitted_by": author,
            "submitted_at_utc": created_at,
            "approved_by": None,
            "approved_at_utc": None,
            "rejected_by": None,
            "rejected_at_utc": None,
            "decision_notes": None,
        },
        "promotion": {
            "status": PROMOTION_NOT_READY,
            "promoted_by": None,
            "promoted_at_utc": None,
            "promotion_reference": None,
        },
        "before": before,
        "after": after,
        "applied_at_utc": None,
    }

    store.write_text(revision_path, dump_yaml(revision_payload))

    return PersonaRevision(
        revision_id=revision_id,
        revision_path=revision_path,
        persona_path=persona_path,
        persona_id=persona_id,
        author=author,
        summary=summary,
        created_at_utc=created_at,
        base_version=base_version,
        new_version=base_version + 1,
        operations=operations,
        approval_status=APPROVAL_PENDING,
        promotion_status=PROMOTION_NOT_READY,
    )


def revision_history(store: Store, persona_id: str) -> list[dict[str, Any]]:
    history = []
    for path in revision_paths(store, persona_id):
        data = revision_summary(load_yaml(store, path))
        data["revision_path"] = path
        history.append(data)
    history.sort(key=lambda item: item.get("created_at_utc", ""), reverse=True)
    return history


def get_revision(store: Store, persona_id: str, revision_id: str) -> dict[str, Any]:
    for revision in revision_history(store, persona_id):
        if revision.get("revision_id") == revision_id:
            return revision
    raise ValueError(f"Unknown revision_id '{revision_id}' for persona '{persona_id}'")


def update_live_persona_from_revision(
    persona: dict[str, Any],
    revision: dict[str, Any],
    approver: str,
    approved_at: str,
    decision_notes: str | None,
) -> dict[str, Any]:
    updated = copy.deepcopy(revision["after"])
    updated["last_updated_utc"] = approved_at
    updated["revision_metadata"] = {
        "last_revision_id": revision["revision_id"],
        "last_revision_summary": revision["summary"],
        "last_revision_author": revision["author"],
        "last_revision_at_utc": revision["created_at_utc"],
        "approval_status": APPROVAL_APPROVED,
        "approved_by": approver,
        "approved_at_utc": approved_at,
        "promotion_status": PROMOTION_PENDING,
    }
    if decision_notes:
        updated["revision_metadata"]["approval_notes"] = decision_notes
    return updated


def approve_revision(
    store: Store,
    *,
    persona_id: str,
    revision_id: str,
    approver: str,
    decision_notes: str | None = None,
    expected_persona_version: int | None = None,
) -> dict[str, Any]:
    revision = get_revision(store, persona_id, revision_id)
    if revision["approval"]["status"] != APPROVAL_PENDING:
        raise ValueError(
            f"Revision '{revision_id}' is not pending approval; current status is "
            f"'{revision['approval']['status']}'"
        )

    persona_path, persona = load_persona(store, persona_id)
    live_version = int(persona.get("version", 1))
    if expected_persona_version is not None and live_version != expected_persona_version:
        raise ValueError(
            f"Live persona version mismatch for {persona_id}: expected "
            f"{expected_persona_version}, found {live_version}"
        )
    if live_version != int(revision["base_version"]):
        raise ValueError(
            f"Revision '{revision_id}' is stale. It was based on version "
            f"{revision['base_version']}, but live persona is version {live_version}."
        )

    approved_at = now_utc()
    updated_persona = update_live_persona_from_revision(
        persona,
        revision,
        approver=approver,
        approved_at=approved_at,
        decision_notes=decision_notes,
    )
    revision["approval"]["status"] = APPROVAL_APPROVED
    revision["approval"]["approved_by"] = approver
    revision["approval"]["approved_at_utc"] = approved_at
    revision["approval"]["decision_notes"] = decision_notes
    revision["promotion"]["status"] = PROMOTION_PENDING
    revision["applied_at_utc"] = approved_at

    store.write_text(persona_path, dump_yaml(updated_persona))
    store.write_text(revision["revision_path"], dump_yaml(revision))
    return revision_summary(revision)


def reject_revision(
    store: Store,
    *,
    persona_id: str,
    revision_id: str,
    reviewer: str,
    decision_notes: str | None = None,
) -> dict[str, Any]:
    revision = get_revision(store, persona_id, revision_id)
    if revision["approval"]["status"] != APPROVAL_PENDING:
        raise ValueError(
            f"Revision '{revision_id}' is not pending approval; current status is "
            f"'{revision['approval']['status']}'"
        )

    rejected_at = now_utc()
    revision["approval"]["status"] = APPROVAL_REJECTED
    revision["approval"]["rejected_by"] = reviewer
    revision["approval"]["rejected_at_utc"] = rejected_at
    revision["approval"]["decision_notes"] = decision_notes
    revision["promotion"]["status"] = PROMOTION_NOT_READY
    store.write_text(revision["revision_path"], dump_yaml(revision))
    return revision_summary(revision)


def mark_revision_promoted(
    store: Store,
    *,
    persona_id: str,
    revision_id: str,
    promoter: str,
    promotion_reference: str | None = None,
) -> dict[str, Any]:
    revision = get_revision(store, persona_id, revision_id)
    if revision["approval"]["status"] != APPROVAL_APPROVED:
        raise ValueError(
            f"Revision '{revision_id}' must be approved before marking it promoted"
        )

    promoted_at = now_utc()
    revision["promotion"]["status"] = PROMOTION_EXPORTED
    revision["promotion"]["promoted_by"] = promoter
    revision["promotion"]["promoted_at_utc"] = promoted_at
    revision["promotion"]["promotion_reference"] = promotion_reference
    store.write_text(revision["revision_path"], dump_yaml(revision))
    return revision_summary(revision)


def list_pending_revisions(store: Store) -> list[dict[str, Any]]:
    pending: list[dict[str, Any]] = []
    for persona in list_persona_index(store):
        persona_id = str(persona["persona_id"])
        for revision in revision_history(store, persona_id):
            if revision.get("approval_status") == APPROVAL_PENDING:
                pending.append(revision)
    pending.sort(key=lambda item: item.get("created_at_utc", ""), reverse=True)
    return pending


def list_promotable_revisions(store: Store) -> list[dict[str, Any]]:
    promotable: list[dict[str, Any]] = []
    for persona in list_persona_index(store):
        persona_id = str(persona["persona_id"])
        for revision in revision_history(store, persona_id):
            if revision.get("promotion_status") == PROMOTION_PENDING:
                promotable.append(revision)
    promotable.sort(key=lambda item: item.get("created_at_utc", ""), reverse=True)
    return promotable


def parse_operation(raw: str) -> RevisionOperation:
    if "=" not in raw:
        raise ValueError(f"Operation must be path=value, got '{raw}'")
    path, raw_value = raw.split("=", 1)
    path = path.strip()
    raw_value = raw_value.strip()
    try:
        value = json.loads(raw_value)
    except json.JSONDecodeError:
        value = raw_value
    return RevisionOperation(path=path, value=value)
