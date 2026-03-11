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

DROP TABLE IF EXISTS analytics.gold_daily_kpis;

CREATE TABLE analytics.gold_daily_kpis (
  metric_date date NOT NULL,
  region text NOT NULL,
  channel text NOT NULL,
  orders_count integer NOT NULL,
  customers_count integer NOT NULL,
  products_count integer NOT NULL,
  gross_revenue numeric(12, 2) NOT NULL,
  conversion_rate numeric(8, 4) NOT NULL,
  refunds_count integer NOT NULL,
  failed_jobs integer NOT NULL,
  sla_breach_minutes integer NOT NULL,
  new_customers integer NOT NULL,
  returning_customers integer NOT NULL,
  pipeline_status text NOT NULL,
  PRIMARY KEY (metric_date, region, channel)
);

WITH d AS (
  SELECT
    gs::date AS metric_date,
    EXTRACT(DOY FROM gs)::int AS doy
  FROM generate_series(CURRENT_DATE - INTERVAL '119 day', CURRENT_DATE, INTERVAL '1 day') gs
),
dim AS (
  SELECT *
  FROM (VALUES
    ('north_america', 'web', 1.00::numeric),
    ('north_america', 'partner', 0.72::numeric),
    ('europe', 'web', 0.84::numeric),
    ('europe', 'partner', 0.62::numeric),
    ('apac', 'web', 0.78::numeric),
    ('apac', 'partner', 0.56::numeric)
  ) AS t(region, channel, weight)
),
base AS (
  SELECT
    d.metric_date,
    dim.region,
    dim.channel,
    dim.weight,
    (130 + (d.doy % 17) * 3 + floor(18 * sin(d.doy / 5.0)))::int AS demand_index,
    CASE WHEN EXTRACT(DOW FROM d.metric_date) IN (0, 6) THEN 0.85 ELSE 1.00 END AS dow_factor
  FROM d
  CROSS JOIN dim
)
INSERT INTO analytics.gold_daily_kpis (
  metric_date,
  region,
  channel,
  orders_count,
  customers_count,
  products_count,
  gross_revenue,
  conversion_rate,
  refunds_count,
  failed_jobs,
  sla_breach_minutes,
  new_customers,
  returning_customers,
  pipeline_status
)
SELECT
  metric_date,
  region,
  channel,
  GREATEST(20, floor(demand_index * dow_factor * weight))::int AS orders_count,
  GREATEST(15, floor(demand_index * dow_factor * weight * 0.58))::int AS customers_count,
  GREATEST(8, floor(demand_index * dow_factor * weight * 0.28))::int AS products_count,
  ROUND((demand_index * dow_factor * weight * (78 + (demand_index % 9)))::numeric, 2) AS gross_revenue,
  ROUND((0.026 + ((demand_index % 13) * 0.0011) + weight * 0.0032)::numeric, 4) AS conversion_rate,
  GREATEST(0, floor((demand_index * weight) / 20) - CASE WHEN channel = 'partner' THEN 1 ELSE 0 END)::int AS refunds_count,
  CASE WHEN (demand_index + length(region) + length(channel)) % 19 = 0 THEN 1 ELSE 0 END AS failed_jobs,
  CASE WHEN (demand_index + length(region) * 2 + length(channel)) % 11 = 0 THEN 20 ELSE 0 END AS sla_breach_minutes,
  GREATEST(5, floor(demand_index * dow_factor * weight * 0.23))::int AS new_customers,
  GREATEST(9, floor(demand_index * dow_factor * weight * 0.35))::int AS returning_customers,
  CASE
    WHEN (demand_index + length(region) + length(channel)) % 19 = 0 THEN 'degraded'
    ELSE 'success'
  END AS pipeline_status
FROM base;
