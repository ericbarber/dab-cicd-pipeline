#!/usr/bin/env python3
"""HTTP API for persona contract revision workflows."""

from __future__ import annotations

import os
from typing import Any

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from src.persona_tool_lib import (
    RevisionOperation,
    approve_revision,
    create_revision,
    default_store,
    get_revision,
    list_pending_revisions,
    list_personas,
    list_promotable_revisions,
    load_persona,
    mark_revision_promoted,
    reject_revision,
    revision_history,
)


app = FastAPI(
    title="Persona Tool API",
    version="0.1.0",
    description="Manage versioned Bigeye persona contracts.",
)
bearer = HTTPBearer(auto_error=False)


class RevisionOperationPayload(BaseModel):
    path: str = Field(..., examples=["analytic_requests[0].request"])
    value: Any


class CreateRevisionPayload(BaseModel):
    author: str
    summary: str
    expected_version: int | None = None
    operations: list[RevisionOperationPayload]


class ReviewDecisionPayload(BaseModel):
    reviewer: str
    decision_notes: str | None = None
    expected_persona_version: int | None = None


class PromotionPayload(BaseModel):
    promoter: str
    promotion_reference: str | None = None


def require_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> None:
    expected = os.getenv("PERSONA_TOOL_API_TOKEN", "").strip()
    if not expected:
        return
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
        )
    if credentials.credentials != expected:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid bearer token",
        )


def with_store() -> Any:
    return default_store()


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def root() -> dict[str, str]:
    return {
        "service": "persona-tool",
        "docs": "/docs",
        "health": "/health",
    }


@app.get("/personas", dependencies=[Depends(require_token)])
def personas() -> list[dict[str, Any]]:
    return list_personas(with_store())


@app.get("/revisions/pending", dependencies=[Depends(require_token)])
def pending_revisions() -> list[dict[str, Any]]:
    return list_pending_revisions(with_store())


@app.get("/revisions/promotable", dependencies=[Depends(require_token)])
def promotable_revisions() -> list[dict[str, Any]]:
    return list_promotable_revisions(with_store())


@app.get("/personas/{persona_id}", dependencies=[Depends(require_token)])
def persona_detail(persona_id: str) -> dict[str, Any]:
    try:
        persona_path, persona = load_persona(with_store(), persona_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"persona_path": persona_path, "persona": persona}


@app.get("/personas/{persona_id}/revisions", dependencies=[Depends(require_token)])
def persona_revisions(persona_id: str) -> list[dict[str, Any]]:
    try:
        return revision_history(with_store(), persona_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get(
    "/personas/{persona_id}/revisions/{revision_id}",
    dependencies=[Depends(require_token)],
)
def persona_revision(persona_id: str, revision_id: str) -> dict[str, Any]:
    try:
        return get_revision(with_store(), persona_id, revision_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post(
    "/personas/{persona_id}/revisions",
    dependencies=[Depends(require_token)],
    status_code=status.HTTP_201_CREATED,
)
def create_persona_revision(persona_id: str, payload: CreateRevisionPayload) -> dict[str, Any]:
    try:
        revision = create_revision(
            with_store(),
            persona_id=persona_id,
            author=payload.author,
            summary=payload.summary,
            operations=[
                RevisionOperation(path=item.path, value=item.value)
                for item in payload.operations
            ],
            expected_version=payload.expected_version,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "revision_id": revision.revision_id,
        "revision_path": revision.revision_path,
        "persona_path": revision.persona_path,
        "persona_id": revision.persona_id,
        "author": revision.author,
        "summary": revision.summary,
        "created_at_utc": revision.created_at_utc,
        "base_version": revision.base_version,
        "new_version": revision.new_version,
        "approval_status": revision.approval_status,
        "promotion_status": revision.promotion_status,
        "operations": [{"path": op.path, "value": op.value} for op in revision.operations],
    }


@app.post(
    "/personas/{persona_id}/revisions/{revision_id}/approve",
    dependencies=[Depends(require_token)],
)
def approve_persona_revision(
    persona_id: str,
    revision_id: str,
    payload: ReviewDecisionPayload,
) -> dict[str, Any]:
    try:
        return approve_revision(
            with_store(),
            persona_id=persona_id,
            revision_id=revision_id,
            approver=payload.reviewer,
            decision_notes=payload.decision_notes,
            expected_persona_version=payload.expected_persona_version,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post(
    "/personas/{persona_id}/revisions/{revision_id}/reject",
    dependencies=[Depends(require_token)],
)
def reject_persona_revision(
    persona_id: str,
    revision_id: str,
    payload: ReviewDecisionPayload,
) -> dict[str, Any]:
    try:
        return reject_revision(
            with_store(),
            persona_id=persona_id,
            revision_id=revision_id,
            reviewer=payload.reviewer,
            decision_notes=payload.decision_notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post(
    "/personas/{persona_id}/revisions/{revision_id}/promote",
    dependencies=[Depends(require_token)],
)
def promote_persona_revision(
    persona_id: str,
    revision_id: str,
    payload: PromotionPayload,
) -> dict[str, Any]:
    try:
        return mark_revision_promoted(
            with_store(),
            persona_id=persona_id,
            revision_id=revision_id,
            promoter=payload.promoter,
            promotion_reference=payload.promotion_reference,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
