#!/usr/bin/env python3
"""Validate the Bigeye v2 redesign scaffold."""

from __future__ import annotations

import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
INDEX_PATH = ROOT / 'bigeye' / 'persona_v2' / 'index.yaml'
KPI_PATH = ROOT / 'bigeye' / 'kpi_contracts_v2.yaml'
SUPERSET_ROOT = ROOT / 'superset' / 'bigeye_bootstrap_v2'


def load_yaml(path: Path):
    return yaml.safe_load(path.read_text())


def main() -> int:
    errors: list[str] = []

    if not INDEX_PATH.exists():
        errors.append(f'missing index: {INDEX_PATH}')
    if not KPI_PATH.exists():
        errors.append(f'missing KPI contract file: {KPI_PATH}')
    if not SUPERSET_ROOT.exists():
        errors.append(f'missing Superset v2 root: {SUPERSET_ROOT}')

    if errors:
        for err in errors:
            print(f'error: {err}', file=sys.stderr)
        return 1

    index = load_yaml(INDEX_PATH)
    kpi_contracts = load_yaml(KPI_PATH)
    metrics = {item['metric_id'] for item in kpi_contracts.get('metrics', [])}

    for required in [
        SUPERSET_ROOT / 'metadata.yaml',
        SUPERSET_ROOT / 'databases' / 'PostgreSQL.yaml',
        SUPERSET_ROOT / 'charts' / 'chart_family_catalog.yaml',
        SUPERSET_ROOT / 'datasets' / 'PostgreSQL' / 'view_contracts.yaml',
    ]:
        if not required.exists():
            errors.append(f'missing scaffold file: {required.relative_to(ROOT)}')

    for persona in index.get('persona_packages', []):
        persona_id = persona['persona_id']
        persona_file = ROOT / persona['file']
        if not persona_file.exists():
            errors.append(f'{persona_id}: missing contract file {persona_file.relative_to(ROOT)}')
            continue
        contract = load_yaml(persona_file)
        if contract.get('persona_id') != persona_id:
            errors.append(f'{persona_id}: persona_id mismatch in {persona_file.relative_to(ROOT)}')
        for metric_id in contract.get('metric_contracts', []):
            if metric_id not in metrics:
                errors.append(f'{persona_id}: unknown metric contract {metric_id}')
        for asset_key in ['primary_dashboard_asset', 'appendix_dashboard_asset']:
            asset_path = ROOT / contract[asset_key]
            if not asset_path.exists():
                errors.append(f'{persona_id}: missing asset {asset_path.relative_to(ROOT)}')

    if errors:
        for err in errors:
            print(f'error: {err}', file=sys.stderr)
        return 1

    print('Bigeye v2 redesign scaffold validation passed.')
    print(f'persona packages: {len(index.get("persona_packages", []))}')
    print(f'kpi contracts: {len(metrics)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
