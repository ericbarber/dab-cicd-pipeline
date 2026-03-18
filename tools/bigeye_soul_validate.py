#!/usr/bin/env python3
"""Validate Bigeye soul request contracts and referenced assets."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
SOUL_DIR = ROOT / "bigeye" / "soul"
RETIRED_SUPERSET_ROOT = "superset/bigeye_bootstrap/"


def load_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text())
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} must have a top-level mapping")
    return data


def ensure(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def is_retired_asset(path: str) -> bool:
    return path.startswith(RETIRED_SUPERSET_ROOT)


def validate_rules(path: Path, errors: list[str]) -> dict[str, Any]:
    data = load_yaml(path)
    required = [
        "document_id",
        "source_of_truth_precedence",
        "generation_principles",
        "persona_package_order",
        "dashboard_generation_rules",
        "chart_generation_rules",
        "metadata_generation_rules",
        "request_to_report_mapping",
    ]
    for key in required:
        ensure(key in data, f"{path}: missing required key '{key}'", errors)
    return data


def validate_index(path: Path, errors: list[str]) -> dict[str, Any]:
    data = load_yaml(path)
    ensure(data.get("document_id") == "bigeye_persona_soul_index", f"{path}: unexpected document_id", errors)
    rules_ref = data.get("generator_rules")
    ensure(isinstance(rules_ref, str), f"{path}: generator_rules must be a string path", errors)
    if isinstance(rules_ref, str):
        ensure((ROOT / rules_ref).exists(), f"{path}: generator_rules target does not exist: {rules_ref}", errors)
    personas = data.get("personas")
    ensure(isinstance(personas, list) and personas, f"{path}: personas must be a non-empty list", errors)
    return data


def validate_persona_contract(path: Path, index_entry: dict[str, Any], errors: list[str]) -> None:
    data = load_yaml(path)
    required = [
        "document_id",
        "persona_id",
        "display_name",
        "role_intent",
        "review_standard",
        "dashboard_assets",
        "primary_decisions",
        "canonical_metrics",
        "analytic_requests",
        "report_generation_hints",
    ]
    for key in required:
        ensure(key in data, f"{path}: missing required key '{key}'", errors)

    persona_id = data.get("persona_id")
    ensure(persona_id == index_entry.get("persona_id"), f"{path}: persona_id does not match index entry", errors)

    dashboard_assets = data.get("dashboard_assets", {})
    ensure(isinstance(dashboard_assets, dict), f"{path}: dashboard_assets must be a mapping", errors)
    persona_dashboard = dashboard_assets.get("persona_dashboard")
    ensure(isinstance(persona_dashboard, str), f"{path}: persona_dashboard must be a string path", errors)
    if isinstance(persona_dashboard, str):
        ensure((ROOT / persona_dashboard).exists(), f"{path}: missing persona dashboard asset {persona_dashboard}", errors)
        ensure(
            persona_dashboard == index_entry.get("dashboard_asset"),
            f"{path}: persona_dashboard does not match index dashboard_asset",
            errors,
        )

    shared_support = dashboard_assets.get("shared_support", [])
    ensure(isinstance(shared_support, list), f"{path}: shared_support must be a list", errors)
    for support_asset in shared_support:
        ensure(isinstance(support_asset, str), f"{path}: shared_support entries must be string paths", errors)
        if isinstance(support_asset, str):
            if not is_retired_asset(support_asset):
                ensure((ROOT / support_asset).exists(), f"{path}: missing shared dashboard asset {support_asset}", errors)

    canonical_metrics = data.get("canonical_metrics", [])
    ensure(isinstance(canonical_metrics, list) and canonical_metrics, f"{path}: canonical_metrics must be non-empty", errors)
    metric_ids: set[str] = set()
    priorities: set[int] = set()
    for metric in canonical_metrics:
        ensure(isinstance(metric, dict), f"{path}: canonical_metrics entries must be mappings", errors)
        if not isinstance(metric, dict):
            continue
        metric_id = metric.get("metric_id")
        priority = metric.get("priority")
        ensure(isinstance(metric_id, str) and metric_id, f"{path}: canonical metric missing metric_id", errors)
        ensure(isinstance(priority, int), f"{path}: canonical metric '{metric_id}' missing integer priority", errors)
        if isinstance(metric_id, str):
            ensure(metric_id not in metric_ids, f"{path}: duplicate canonical metric_id '{metric_id}'", errors)
            metric_ids.add(metric_id)
        if isinstance(priority, int):
            ensure(priority not in priorities, f"{path}: duplicate canonical priority '{priority}'", errors)
            priorities.add(priority)
        ensure(isinstance(metric.get("source_view"), str), f"{path}: metric '{metric_id}' missing source_view", errors)
        ensure(isinstance(metric.get("visual"), str), f"{path}: metric '{metric_id}' missing visual", errors)

    requests = data.get("analytic_requests", [])
    ensure(isinstance(requests, list) and requests, f"{path}: analytic_requests must be non-empty", errors)
    request_ids: set[str] = set()
    request_priorities: set[int] = set()
    for request in requests:
        ensure(isinstance(request, dict), f"{path}: analytic_requests entries must be mappings", errors)
        if not isinstance(request, dict):
            continue
        request_id = request.get("request_id")
        priority = request.get("priority")
        ensure(isinstance(request_id, str) and request_id, f"{path}: request missing request_id", errors)
        ensure(isinstance(priority, int), f"{path}: request '{request_id}' missing integer priority", errors)
        if isinstance(request_id, str):
            ensure(request_id not in request_ids, f"{path}: duplicate request_id '{request_id}'", errors)
            request_ids.add(request_id)
        if isinstance(priority, int):
            ensure(priority not in request_priorities, f"{path}: duplicate request priority '{priority}'", errors)
            request_priorities.add(priority)

        supported_metrics = request.get("supported_by_metrics", [])
        ensure(
            isinstance(supported_metrics, list) and supported_metrics,
            f"{path}: request '{request_id}' must reference at least one supported metric",
            errors,
        )
        for metric_id in supported_metrics:
            ensure(
                isinstance(metric_id, str) and metric_id in metric_ids,
                f"{path}: request '{request_id}' references unsupported metric '{metric_id}'",
                errors,
            )

        chart_assets = request.get("chart_assets", [])
        ensure(
            isinstance(chart_assets, list) and chart_assets,
            f"{path}: request '{request_id}' must reference at least one chart asset",
            errors,
        )
        for chart_asset in chart_assets:
            ensure(isinstance(chart_asset, str), f"{path}: request '{request_id}' chart asset must be a string path", errors)
            if isinstance(chart_asset, str):
                if not is_retired_asset(chart_asset):
                    ensure((ROOT / chart_asset).exists(), f"{path}: missing chart asset {chart_asset}", errors)


def main() -> int:
    errors: list[str] = []
    index_path = SOUL_DIR / "index.yaml"
    rules_path = SOUL_DIR / "report_generation_rules.yaml"

    validate_rules(rules_path, errors)
    index_data = validate_index(index_path, errors)
    personas = index_data.get("personas", [])

    seen_personas: set[str] = set()
    seen_orders: set[int] = set()
    for entry in personas:
        ensure(isinstance(entry, dict), f"{index_path}: personas entries must be mappings", errors)
        if not isinstance(entry, dict):
            continue
        persona_id = entry.get("persona_id")
        pack_order = entry.get("pack_order")
        file_ref = entry.get("file")
        ensure(isinstance(persona_id, str) and persona_id, f"{index_path}: persona entry missing persona_id", errors)
        ensure(isinstance(pack_order, int), f"{index_path}: persona '{persona_id}' missing integer pack_order", errors)
        ensure(isinstance(file_ref, str), f"{index_path}: persona '{persona_id}' missing file path", errors)
        if isinstance(persona_id, str):
            ensure(persona_id not in seen_personas, f"{index_path}: duplicate persona_id '{persona_id}'", errors)
            seen_personas.add(persona_id)
        if isinstance(pack_order, int):
            ensure(pack_order not in seen_orders, f"{index_path}: duplicate pack_order '{pack_order}'", errors)
            seen_orders.add(pack_order)
        if isinstance(file_ref, str):
            contract_path = ROOT / file_ref
            ensure(contract_path.exists(), f"{index_path}: missing persona contract {file_ref}", errors)
            if contract_path.exists():
                validate_persona_contract(contract_path, entry, errors)

    if errors:
        print("Bigeye soul validation failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1

    print(f"Validated Bigeye soul contracts for {len(personas)} personas.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
