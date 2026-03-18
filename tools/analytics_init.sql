CREATE SCHEMA IF NOT EXISTS analytics;

CREATE TABLE IF NOT EXISTS analytics.pipeline_watermarks (
  pipeline_name text PRIMARY KEY,
  watermark_value date NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS analytics.pipeline_runs (
  run_id uuid PRIMARY KEY,
  pipeline_name text NOT NULL,
  status text NOT NULL,
  started_at timestamptz NOT NULL,
  finished_at timestamptz NOT NULL,
  window_start date NULL,
  window_end date NULL,
  rows_in_batch integer NOT NULL DEFAULT 0,
  rows_in_target integer NOT NULL DEFAULT 0,
  error_message text NULL
);

CREATE TABLE IF NOT EXISTS analytics.fact_entity_events (
  pipeline_name text NOT NULL,
  metric_date date NOT NULL,
  region text NOT NULL,
  channel text NOT NULL,
  entity text NOT NULL,
  event_type text NOT NULL,
  event_value double precision NOT NULL,
  event_ts timestamptz NOT NULL,
  batch_id text NOT NULL,
  ingested_at timestamptz NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics.connector_events (
  event_id text PRIMARY KEY,
  source_api text NOT NULL,
  region text NOT NULL,
  channel text NOT NULL,
  entity text NOT NULL,
  metric_date date NOT NULL,
  metric_value double precision NOT NULL,
  payload jsonb NOT NULL,
  received_at timestamptz NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_pipeline_runs_pipeline_name_started_at
  ON analytics.pipeline_runs (pipeline_name, started_at DESC);

CREATE INDEX IF NOT EXISTS idx_fact_entity_events_business_key
  ON analytics.fact_entity_events (metric_date, region, channel, entity);

CREATE INDEX IF NOT EXISTS idx_connector_events_metric_date
  ON analytics.connector_events (metric_date DESC);
