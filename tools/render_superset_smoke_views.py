#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

import yaml

TYPE_MAP = {
    'DATE': 'date',
    'DATETIME': 'timestamptz',
    'TIMESTAMP': 'timestamptz',
    'NUMERIC': 'numeric',
    'FLOAT': 'numeric',
    'DOUBLE': 'double precision',
    'DOUBLE PRECISION': 'double precision',
    'INTEGER': 'integer',
    'BIGINT': 'bigint',
    'BOOLEAN': 'boolean',
    'TEXT': 'text',
    'STRING': 'text',
    'VARCHAR': 'text',
    'JSON': 'jsonb',
    'JSONB': 'jsonb',
}


def sql_type(raw: str | None) -> str:
    if not raw:
        return 'text'
    cleaned = raw.strip().upper()
    return TYPE_MAP.get(cleaned, 'text')


def render_dataset(path: Path) -> str:
    data = yaml.safe_load(path.read_text())
    schema = data.get('schema', 'analytics')
    table_name = data['table_name']
    columns = data.get('columns', []) or []
    if not columns:
        select_sql = 'SELECT 1 AS smoke_placeholder WHERE false'
    else:
        projected = []
        for column in columns:
            column_name = column['column_name']
            projected.append(f"NULL::{sql_type(column.get('type'))} AS {column_name}")
        select_sql = 'SELECT\n  ' + ',\n  '.join(projected) + '\nWHERE false'
    return f'CREATE OR REPLACE VIEW {schema}.{table_name} AS\n{select_sql};\n'


def main() -> int:
    parser = argparse.ArgumentParser(description='Render placeholder analytics views for Superset import smoke tests.')
    parser.add_argument('dataset_roots', nargs='+', help='Directories containing dataset YAML files')
    args = parser.parse_args()

    print('CREATE SCHEMA IF NOT EXISTS analytics;')
    seen: set[tuple[str, str]] = set()
    for root in args.dataset_roots:
        for path in sorted(Path(root).rglob('*.yaml')):
            data = yaml.safe_load(path.read_text())
            key = (data.get('schema', 'analytics'), data['table_name'])
            if key in seen:
                continue
            seen.add(key)
            print(render_dataset(path))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
