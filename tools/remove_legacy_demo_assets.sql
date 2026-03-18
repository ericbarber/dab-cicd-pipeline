DROP TABLE IF EXISTS analytics.gold_daily_kpis;

DO $$
BEGIN
  IF to_regclass('public.dashboard_slices') IS NOT NULL
     AND to_regclass('public.dashboards') IS NOT NULL
     AND to_regclass('public.slices') IS NOT NULL THEN
    DELETE FROM dashboard_slices
    WHERE dashboard_id IN (
      SELECT id FROM dashboards WHERE dashboard_title = 'Executive Pipeline Pulse'
    )
       OR slice_id IN (
      SELECT id FROM slices WHERE slice_name LIKE 'Executive:%'
    );

    DELETE FROM dashboards
    WHERE dashboard_title = 'Executive Pipeline Pulse';

    DELETE FROM slices
    WHERE slice_name LIKE 'Executive:%';
  END IF;

  IF to_regclass('public.tables') IS NOT NULL THEN
    DELETE FROM tables
    WHERE schema = 'analytics'
      AND table_name = 'gold_daily_kpis';
  END IF;
END $$;
