DO $$
BEGIN
  IF to_regclass('public.dashboard_slices') IS NOT NULL
     AND to_regclass('public.dashboards') IS NOT NULL THEN
    DELETE FROM dashboard_slices
    WHERE dashboard_id IN (
      SELECT id
      FROM dashboards
      WHERE dashboard_title LIKE 'Bigeye Pack %'
         OR dashboard_title LIKE '%Appendix%'
         OR dashboard_title LIKE 'Bigeye Value |%'
         OR dashboard_title LIKE 'Bigeye Stability |%'
    );

    DELETE FROM dashboards
    WHERE dashboard_title LIKE 'Bigeye Pack %'
       OR dashboard_title LIKE '%Appendix%'
       OR dashboard_title LIKE 'Bigeye Value |%'
       OR dashboard_title LIKE 'Bigeye Stability |%';
  END IF;

  IF to_regclass('public.slices') IS NOT NULL THEN
    DELETE FROM slices
    WHERE slice_name LIKE 'Bigeye Value |%'
       OR slice_name LIKE 'Bigeye Stability |%'
       OR slice_name LIKE 'V2 % Appendix |%';
  END IF;
END $$;
