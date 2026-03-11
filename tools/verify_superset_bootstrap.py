#!/usr/bin/env python3
"""Verify Superset BI bootstrap assets are present."""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request


BASE_URL = os.getenv("SUPERSET_BASE_URL", "http://127.0.0.1:8090")
EXPECTED_DASHBOARD_TITLE = "Executive Pipeline Pulse"
MIN_NATIVE_FILTERS = 3
MIN_CHARTS = 8
TIMEOUT_SECONDS = 180


def wait_for_health() -> None:
    deadline = time.time() + TIMEOUT_SECONDS
    health_url = urllib.parse.urljoin(BASE_URL, "/health")
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(health_url, timeout=3) as resp:
                if resp.status == 200:
                    return
        except urllib.error.URLError:
            pass
        time.sleep(2)
    raise RuntimeError(f"Superset did not become healthy at {health_url} within {TIMEOUT_SECONDS}s")


def post_json(path: str, payload: dict[str, object]) -> dict[str, object]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        urllib.parse.urljoin(BASE_URL, path),
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_json(path: str, token: str) -> dict[str, object]:
    req = urllib.request.Request(
        urllib.parse.urljoin(BASE_URL, path),
        headers={"Authorization": f"Bearer {token}"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> int:
    wait_for_health()

    login = post_json(
        "/api/v1/security/login",
        {
            "username": "admin",
            "password": "admin",
            "provider": "db",
            "refresh": True,
        },
    )
    token = str(login["access_token"])

    dashboards = get_json("/api/v1/dashboard/", token)
    results = dashboards.get("result", [])
    if not isinstance(results, list) or not results:
        raise RuntimeError("No dashboards found in Superset")

    dashboard = results[0]
    title = str(dashboard.get("dashboard_title", ""))
    if title != EXPECTED_DASHBOARD_TITLE:
        raise RuntimeError(f"Unexpected dashboard title: {title!r}")

    metadata_text = str(dashboard.get("json_metadata", "{}"))
    metadata = json.loads(metadata_text)
    native_filters = metadata.get("native_filter_configuration", [])
    if not isinstance(native_filters, list):
        raise RuntimeError("native_filter_configuration is not a list")
    if len(native_filters) < MIN_NATIVE_FILTERS:
        raise RuntimeError(
            f"Expected at least {MIN_NATIVE_FILTERS} native filters, found {len(native_filters)}"
        )

    charts = get_json("/api/v1/chart/?q=(page:0,page_size:100)", token)
    chart_count = int(charts.get("count", 0))
    if chart_count < MIN_CHARTS:
        raise RuntimeError(f"Expected at least {MIN_CHARTS} charts, found {chart_count}")

    filter_names = [str(f.get("name", "")) for f in native_filters]
    print(f"Dashboard: {title}")
    print(f"Native filters ({len(filter_names)}): {', '.join(filter_names)}")
    print(f"Charts: {chart_count}")
    print("Superset bootstrap verification passed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"Verification failed: {exc}", file=sys.stderr)
        raise SystemExit(1)
