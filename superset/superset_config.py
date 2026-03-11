"""Superset config for local MVP."""

import os


SQLALCHEMY_DATABASE_URI = os.getenv(
    "SUPERSET_METADATA_DB_URI",
    "postgresql+psycopg2://pipeline:pipeline@postgres:5432/pipeline",
)
SECRET_KEY = os.getenv("SUPERSET_SECRET_KEY", "dev-only-change-me")
TALISMAN_ENABLED = False
