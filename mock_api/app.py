#!/usr/bin/env python3
"""Protected mock API that validates bearer tokens via Keycloak introspection."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import requests
from flask import Flask, jsonify, request


app = Flask(__name__)

KEYCLOAK_URL = os.getenv("KEYCLOAK_URL", "http://keycloak:8080")
KEYCLOAK_REALM = os.getenv("KEYCLOAK_REALM", "local-pipeline")
INTROSPECT_CLIENT_ID = os.getenv("INTROSPECT_CLIENT_ID", "mock-api")
INTROSPECT_CLIENT_SECRET = os.getenv("INTROSPECT_CLIENT_SECRET", "mock-api-secret")
EXPECTED_CONNECTOR_CLIENT_ID = os.getenv("EXPECTED_CONNECTOR_CLIENT_ID", "connector-client")

INTROSPECT_URL = (
    f"{KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}/protocol/openid-connect/token/introspect"
)


def introspect_token(token: str) -> dict:
    response = requests.post(
        INTROSPECT_URL,
        data={"token": token},
        auth=(INTROSPECT_CLIENT_ID, INTROSPECT_CLIENT_SECRET),
        timeout=8,
    )
    response.raise_for_status()
    payload = response.json()
    if not payload.get("active", False):
        raise ValueError("Token is inactive")
    if payload.get("client_id") != EXPECTED_CONNECTOR_CLIENT_ID:
        raise ValueError("Token client_id is not authorized for this API")
    return payload


def deterministic_value(base: int, region_ix: int, channel_ix: int, entity_ix: int) -> float:
    return float(base + region_ix * 7 + channel_ix * 5 + entity_ix * 11)


@app.get("/health")
def health() -> tuple[str, int]:
    return "ok", 200


@app.get("/v1/events")
def get_events():
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return jsonify({"error": "missing bearer token"}), 401

    token = auth_header.split(" ", 1)[1].strip()
    try:
        claims = introspect_token(token)
    except Exception as exc:  # noqa: BLE001
        return jsonify({"error": f"unauthorized: {exc}"}), 401

    since_days_raw = request.args.get("since_days", "1")
    try:
        since_days = max(1, int(since_days_raw))
    except ValueError:
        return jsonify({"error": "since_days must be an integer"}), 400

    now = datetime.now(timezone.utc)
    regions = ["north_america", "europe", "apac"]
    channels = ["web", "partner"]
    entities = ["orders", "customers", "products"]

    events = []
    for day_offset in range(since_days):
        event_date = (now - timedelta(days=day_offset)).date()
        base = event_date.toordinal() % 100
        for region_ix, region in enumerate(regions, start=1):
            for channel_ix, channel in enumerate(channels, start=1):
                for entity_ix, entity in enumerate(entities, start=1):
                    event_id = f"{event_date.isoformat()}-{region}-{channel}-{entity}"
                    events.append(
                        {
                            "event_id": event_id,
                            "source_api": "mock-api",
                            "metric_date": event_date.isoformat(),
                            "region": region,
                            "channel": channel,
                            "entity": entity,
                            "metric_value": deterministic_value(base, region_ix, channel_ix, entity_ix),
                            "occurred_at": now.isoformat(),
                        }
                    )

    return jsonify(
        {
            "meta": {
                "realm": KEYCLOAK_REALM,
                "authorized_client_id": claims.get("client_id"),
                "since_days": since_days,
                "event_count": len(events),
            },
            "events": events,
        }
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
