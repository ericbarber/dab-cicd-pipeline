\echo '== Bigeye Value | ROI Scorecard =='
TABLE analytics.bigeye_value_roi_scorecard;

\echo '== Bigeye Value | Monthly Realization Trend (latest 12) =='
SELECT *
FROM analytics.bigeye_value_realization_monthly
ORDER BY value_month DESC
LIMIT 12;

\echo '== Bigeye Value | Driver Breakdown =='
SELECT *
FROM analytics.bigeye_value_driver_breakdown_current
ORDER BY driver_weight DESC, driver_value_pct DESC;

\echo '== Bigeye Value | Billable Asset Rank (top 15) =='
SELECT *
FROM analytics.bigeye_value_billable_asset_rank_current
ORDER BY billable_attention_score DESC, open_issue_count DESC
LIMIT 15;

\echo '== Bigeye Stability | Scorecard =='
TABLE analytics.bigeye_stability_scorecard;

\echo '== Bigeye Stability | Daily Control Tower (latest 14) =='
SELECT *
FROM analytics.bigeye_stability_daily_control_tower_30d
ORDER BY control_day DESC
LIMIT 14;

\echo '== Bigeye Stability | Pipeline Recovery =='
SELECT *
FROM analytics.bigeye_stability_pipeline_recovery_30d
ORDER BY recovery_status DESC, non_successful_runs_30d DESC, pipeline_name;

\echo '== Bigeye Stability | Monitor Debt =='
TABLE analytics.bigeye_stability_monitor_debt_current;
