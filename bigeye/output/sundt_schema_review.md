# Snowflake Schema Review

- Generated At (UTC): `2026-03-12T23:46:15.740368+00:00`
- Database.Schema: `BIGEYE.SUNDT`
- Objects Reviewed: `14`
- Total Columns: `298`

## Object Inventory

| Object | Type | Columns | String | Numeric | Temporal | Boolean | Other |
|---|---|---:|---:|---:|---:|---:|---:|
| AGG_WORKSPACE_MONTHLY | VIEW | 11 | 2 | 7 | 2 | 0 | 0 |
| DIM_COLLECTION | VIEW | 11 | 7 | 0 | 3 | 1 | 0 |
| DIM_DELTA | VIEW | 26 | 16 | 6 | 4 | 0 | 0 |
| DIM_ISSUE | VIEW | 26 | 9 | 5 | 7 | 5 | 0 |
| DIM_LINKED_COLUMNS | VIEW | 10 | 6 | 0 | 4 | 0 | 0 |
| DIM_METRIC | VIEW | 49 | 36 | 5 | 5 | 3 | 0 |
| DIM_TEMPLATE | VIEW | 12 | 8 | 0 | 4 | 0 | 0 |
| FACT_COLLECTION_METRIC | VIEW | 4 | 3 | 0 | 1 | 0 | 0 |
| FACT_COLUMN_PROFILE | VIEW | 34 | 23 | 8 | 3 | 0 | 0 |
| FACT_DELTA_RUN | VIEW | 20 | 8 | 9 | 2 | 1 | 0 |
| FACT_METRIC_REVISION_HISTORY | VIEW | 34 | 24 | 5 | 5 | 0 | 0 |
| FACT_METRIC_RUN | VIEW | 27 | 15 | 7 | 4 | 1 | 0 |
| FACT_TABLE_PROFILE | VIEW | 23 | 15 | 5 | 3 | 0 | 0 |
| FACT_WORKSPACE_ACCESS | VIEW | 11 | 8 | 0 | 2 | 1 | 0 |

## Column-Level Review

### AGG_WORKSPACE_MONTHLY (VIEW)

| # | Column | Data Type | Nullable | Source Comment | Suggested Title |
|---:|---|---|---|---|---|
| 1 | WORKSPACE_ID | TEXT | YES |  | Workspace Id |
| 2 | WORKSPACE_NAME | TEXT | YES |  | Workspace Name |
| 3 | METRIC_RUN_MONTH | TIMESTAMP_NTZ | YES |  | Metric Run Month |
| 4 | CNT_METRIC_RUNS | NUMBER | YES |  | Cnt Metric Runs |
| 5 | CNTD_METRICS | NUMBER | YES |  | Cntd Metrics |
| 6 | CNTD_DATASETS | NUMBER | YES |  | Cntd Datasets |
| 7 | CNTD_DELTAS | NUMBER | YES |  | Cntd Deltas |
| 8 | CNTD_DELTA_DATASETS | NUMBER | YES |  | Cntd Delta Datasets |
| 9 | CNT_BILLABLE_METRIC_RUNS | NUMBER | YES |  | Cnt Billable Metric Runs |
| 10 | CNTD_BILLABLE_DATASETS | NUMBER | YES |  | Cntd Billable Datasets |
| 11 | _LOADED_AT_TS | TIMESTAMP_LTZ | YES |  | Loaded At Ts |

### DIM_COLLECTION (VIEW)

| # | Column | Data Type | Nullable | Source Comment | Suggested Title |
|---:|---|---|---|---|---|
| 1 | WORKSPACE_ID | TEXT | YES |  | Workspace Id |
| 2 | COLLECTION_ID | TEXT | YES |  | Collection Id |
| 3 | COLLECTION_NAME | TEXT | YES |  | Collection Name |
| 4 | COLLECTION_DESCRIPTION | TEXT | YES |  | Collection Description |
| 5 | COLLECTION_OWNER_USER_ID | TEXT | YES |  | Collection Owner User Id |
| 6 | COLLECTION_CREATED_BY_USER_ID | TEXT | YES |  | Collection Created By User Id |
| 7 | COLLECTION_CREATED_AT | TIMESTAMP_TZ | YES |  | Collection Created At |
| 8 | COLLECTION_UPDATED_BY_USER_ID | TEXT | YES |  | Collection Updated By User Id |
| 9 | COLLECTION_UPDATED_AT | TIMESTAMP_TZ | YES |  | Collection Updated At |
| 10 | COLLECTION_IS_MUTED | BOOLEAN | YES |  | Collection Is Muted |
| 11 | _LOADED_AT_TS | TIMESTAMP_LTZ | YES |  | Loaded At Ts |

### DIM_DELTA (VIEW)

| # | Column | Data Type | Nullable | Source Comment | Suggested Title |
|---:|---|---|---|---|---|
| 1 | DELTA_ID | TEXT | YES |  | Delta Id |
| 2 | DELTA_NAME | TEXT | YES |  | Delta Name |
| 3 | CREATED_AT | TIMESTAMP_TZ | YES |  | Created At |
| 4 | CREATED_BY_ID | TEXT | YES |  | Created By Id |
| 5 | UPDATED_AT | TIMESTAMP_TZ | YES |  | Updated At |
| 6 | UPDATED_BY_ID | TEXT | YES |  | Updated By Id |
| 7 | LAST_RUN_AT | TIMESTAMP_TZ | YES |  | Last Run At |
| 8 | SOURCE_ROW_COUNT | FLOAT | YES |  | Source Row Count |
| 9 | TARGET_ROW_COUNT | FLOAT | YES |  | Target Row Count |
| 10 | TOTAL_METRIC_COUNT | NUMBER | YES |  | Total Metric Count |
| 11 | ALERTING_METRIC_COUNT | NUMBER | YES |  | Alerting Metric Count |
| 12 | FAILED_METRIC_COUNT | NUMBER | YES |  | Failed Metric Count |
| 13 | WORKSPACE_ID | NUMBER | YES |  | Workspace Id |
| 14 | SOURCE_WAREHOUSE_ID | TEXT | YES |  | Source Warehouse Id |
| 15 | SOURCE_SCHEMA_ID | TEXT | YES |  | Source Schema Id |
| 16 | SOURCE_TABLE_ID | TEXT | YES |  | Source Table Id |
| 17 | SOURCE_WAREHOUSE_NAME | TEXT | YES |  | Source Warehouse Name |
| 18 | SOURCE_SCHEMA_NAME | TEXT | YES |  | Source Schema Name |
| 19 | SOURCE_TABLE_NAME | TEXT | YES |  | Source Table Name |
| 20 | TARGET_WAREHOUSE_ID | TEXT | YES |  | Target Warehouse Id |
| 21 | TARGET_SCHEMA_ID | TEXT | YES |  | Target Schema Id |
| 22 | TARGET_TABLE_ID | TEXT | YES |  | Target Table Id |
| 23 | TARGET_WAREHOUSE_NAME | TEXT | YES |  | Target Warehouse Name |
| 24 | TARGET_SCHEMA_NAME | TEXT | YES |  | Target Schema Name |
| 25 | TARGET_TABLE_NAME | TEXT | YES |  | Target Table Name |
| 26 | _LOADED_AT_TS | TIMESTAMP_LTZ | YES |  | Loaded At Ts |

### DIM_ISSUE (VIEW)

| # | Column | Data Type | Nullable | Source Comment | Suggested Title |
|---:|---|---|---|---|---|
| 1 | WORKSPACE_ID | TEXT | YES |  | Workspace Id |
| 2 | SOURCE_ID | TEXT | YES |  | Source Id |
| 3 | METRIC_ID | TEXT | YES |  | Metric Id |
| 4 | ISSUE_ID | TEXT | YES |  | Issue Id |
| 5 | ISSUE_CREATED_AT | TIMESTAMP_TZ | YES |  | Issue Created At |
| 6 | ISSUE_CURRENT_STATUS | TEXT | YES |  | Issue Current Status |
| 7 | ISSUE_PRIORITY_SCORE | NUMBER | YES |  | Issue Priority Score |
| 8 | IS_MUTED | BOOLEAN | YES |  | Is Muted |
| 9 | FIRST_ACTIVITY_AT | TIMESTAMP_TZ | YES |  | First Activity At |
| 10 | LAST_ACTIVITY_AT | TIMESTAMP_TZ | YES |  | Last Activity At |
| 11 | ISSUE_ACKED_AT | TIMESTAMP_TZ | YES |  | Issue Acked At |
| 12 | IS_MUTED_BY_ACK | BOOLEAN | YES |  | Is Muted By Ack |
| 13 | ISSUE_MONITORING_AT | TIMESTAMP_TZ | YES |  | Issue Monitoring At |
| 14 | ISSUE_CLOSED_AT | TIMESTAMP_TZ | YES |  | Issue Closed At |
| 15 | ISSUE_CLOSING_LABEL | TEXT | YES |  | Issue Closing Label |
| 16 | IS_AUTO_CLOSED | BOOLEAN | YES |  | Is Auto Closed |
| 17 | CNTD_USERS_INTERACTED | NUMBER | YES |  | Cntd Users Interacted |
| 18 | CNT_COLLECTIONS | NUMBER | YES |  | Cnt Collections |
| 19 | CNT_ACTIVITY | NUMBER | YES |  | Cnt Activity |
| 20 | ISSUE_TYPE | TEXT | YES |  | Issue Type |
| 21 | IS_INCIDENT | BOOLEAN | YES |  | Is Incident |
| 22 | PARENT_ISSUE_ID | TEXT | YES |  | Parent Issue Id |
| 23 | IS_ROOT_CAUSE | BOOLEAN | YES |  | Is Root Cause |
| 24 | NUM_IMPACTED_OBJECTS | NUMBER | YES |  | Num Impacted Objects |
| 25 | DESCRIPTION | TEXT | YES |  | Description |
| 26 | _LOADED_AT_TS | TIMESTAMP_LTZ | YES |  | Loaded At Ts |

### DIM_LINKED_COLUMNS (VIEW)

| # | Column | Data Type | Nullable | Source Comment | Suggested Title |
|---:|---|---|---|---|---|
| 1 | METRIC_ID | TEXT | YES |  | Metric Id |
| 2 | COLUMN_ID | TEXT | YES |  | Column Id |
| 3 | COLUMN_NAME | TEXT | YES |  | Column Name |
| 4 | TABLE_NAME | TEXT | YES |  | Table Name |
| 5 | SCHEMA_NAME | TEXT | YES |  | Schema Name |
| 6 | DB_NAME | TEXT | YES |  | Db Name |
| 7 | CREATED_AT | TIMESTAMP_TZ | YES |  | Created At |
| 8 | UPDATED_AT | TIMESTAMP_TZ | YES |  | Updated At |
| 9 | DELETED_AT | TIMESTAMP_TZ | YES |  | Deleted At |
| 10 | _LOADED_AT_TS | TIMESTAMP_LTZ | YES |  | Loaded At Ts |

### DIM_METRIC (VIEW)

| # | Column | Data Type | Nullable | Source Comment | Suggested Title |
|---:|---|---|---|---|---|
| 1 | WORKSPACE_ID | TEXT | YES |  | Workspace Id |
| 2 | WORKSPACE_NAME | TEXT | YES |  | Workspace Name |
| 3 | SOURCE_ID | TEXT | YES |  | Source Id |
| 4 | SOURCE_NAME | TEXT | YES |  | Source Name |
| 5 | SOURCE_WAREHOUSEVENDOR | TEXT | YES |  | Source Warehousevendor |
| 6 | SCHEMA_ID | TEXT | YES |  | Schema Id |
| 7 | SCHEMA_NAME | TEXT | YES |  | Schema Name |
| 8 | DATASET_ID | TEXT | YES |  | Dataset Id |
| 9 | DATASET_NAME | TEXT | YES |  | Dataset Name |
| 10 | COLUMN_NAME | TEXT | YES |  | Column Name |
| 11 | METRIC_ID | TEXT | YES |  | Metric Id |
| 12 | CUSTOM_RULE_ID | TEXT | YES |  | Custom Rule Id |
| 13 | METRIC_NAME | TEXT | YES |  | Metric Name |
| 14 | METRIC_GIVEN_NAME | TEXT | YES |  | Metric Given Name |
| 15 | METRIC_DESCRIPTION | TEXT | YES |  | Metric Description |
| 16 | METRIC_TEMPLATE_ID | TEXT | YES |  | Metric Template Id |
| 17 | METRIC_CREATED_BY_ID | TEXT | YES |  | Metric Created By Id |
| 18 | METRIC_CREATED_AT | TIMESTAMP_TZ | YES |  | Metric Created At |
| 19 | METRIC_FIRST_RUN_AT | TIMESTAMP_TZ | YES |  | Metric First Run At |
| 20 | METRIC_UPDATED_BY_ID | TEXT | YES |  | Metric Updated By Id |
| 21 | METRIC_UPDATED_AT | TIMESTAMP_TZ | YES |  | Metric Updated At |
| 22 | METRIC_DELTED_BY_ID | TEXT | YES |  | Metric Delted By Id |
| 23 | METRIC_DELETED_AT | TIMESTAMP_TZ | YES |  | Metric Deleted At |
| 24 | METRIC_OWNER_ID | TEXT | YES |  | Metric Owner Id |
| 25 | METRIC_CREATION_STATE | TEXT | YES |  | Metric Creation State |
| 26 | METRIC_CATEGORY | TEXT | YES |  | Metric Category |
| 27 | NEW_METRIC_CATEGORY | TEXT | YES |  | New Metric Category |
| 28 | DEFAULT_DATA_DIMENSION | TEXT | YES |  | Default Data Dimension |
| 29 | ASSIGNED_DATA_DIMENSION | TEXT | YES |  | Assigned Data Dimension |
| 30 | METRIC_TYPE | TEXT | YES |  | Metric Type |
| 31 | METRIC_AGGREGATIONTYPE | TEXT | YES |  | Metric Aggregationtype |
| 32 | METRIC_LOOKBACK_TYPE | TEXT | YES |  | Metric Lookback Type |
| 33 | METRIC_INTERVAL_TYPE | TEXT | YES |  | Metric Interval Type |
| 34 | METRIC_INTERVAL_VALUE | NUMBER | YES |  | Metric Interval Value |
| 35 | METRIC_SCHEDULE | TEXT | YES |  | Metric Schedule |
| 36 | METRIC_CONDITIONS | TEXT | YES |  | Metric Conditions |
| 37 | RCT_COLUMN | TEXT | YES |  | Rct Column |
| 38 | THRESHOLD_TYPE | TEXT | YES |  | Threshold Type |
| 39 | THRESHOLD_BOUND | TEXT | YES |  | Threshold Bound |
| 40 | THRESHOLD_SENSITIVITY | TEXT | YES |  | Threshold Sensitivity |
| 41 | METRIC_IS_DEPLOYED | BOOLEAN | YES |  | Metric Is Deployed |
| 42 | METRIC_IS_DEPLOYED_BIGCONFIG | BOOLEAN | YES |  | Metric Is Deployed Bigconfig |
| 43 | METRIC_GRAIN_SIZE | NUMBER | YES |  | Metric Grain Size |
| 44 | METRIC_PARTITIONSTOLOOKBACK | NUMBER | YES |  | Metric Partitionstolookback |
| 45 | METRIC_GROUP_COUNT_TOTAL | NUMBER | YES |  | Metric Group Count Total |
| 46 | METRIC_GROUP_COUNT_CRITICAL | NUMBER | YES |  | Metric Group Count Critical |
| 47 | METRIC_STATUS | TEXT | YES |  | Metric Status |
| 48 | IS_MUTED | BOOLEAN | YES |  | Is Muted |
| 49 | _LOADED_AT_TS | TIMESTAMP_LTZ | YES |  | Loaded At Ts |

### DIM_TEMPLATE (VIEW)

| # | Column | Data Type | Nullable | Source Comment | Suggested Title |
|---:|---|---|---|---|---|
| 1 | TEMPLATE_ID | TEXT | YES |  | Template Id |
| 2 | TEMPLATE_NAME | TEXT | YES |  | Template Name |
| 3 | TEMPLATE_EXPRESSION | TEXT | YES |  | Template Expression |
| 4 | TEMPLATE_RESULT_TYPE | TEXT | YES |  | Template Result Type |
| 5 | TEMPLATE_SOURCE | TEXT | YES |  | Template Source |
| 6 | SOURCE_ID | TEXT | YES |  | Source Id |
| 7 | SOURCE_WAREHOUSE_VENDOR | TEXT | YES |  | Source Warehouse Vendor |
| 8 | WORKSPACE_ID | TEXT | YES |  | Workspace Id |
| 9 | TEMPLATE_CREATED_AT | TIMESTAMP_TZ | YES |  | Template Created At |
| 10 | TEMPLATE_UPDATED_AT | TIMESTAMP_TZ | YES |  | Template Updated At |
| 11 | TEMPLATE_DELETED_AT | TIMESTAMP_TZ | YES |  | Template Deleted At |
| 12 | _LOADED_AT_TS | TIMESTAMP_LTZ | YES |  | Loaded At Ts |

### FACT_COLLECTION_METRIC (VIEW)

| # | Column | Data Type | Nullable | Source Comment | Suggested Title |
|---:|---|---|---|---|---|
| 1 | WORKSPACE_ID | TEXT | YES |  | Workspace Id |
| 2 | COLLECTION_ID | TEXT | YES |  | Collection Id |
| 3 | METRIC_ID | TEXT | YES |  | Metric Id |
| 4 | _LOADED_AT_TS | TIMESTAMP_LTZ | YES |  | Loaded At Ts |

### FACT_COLUMN_PROFILE (VIEW)

| # | Column | Data Type | Nullable | Source Comment | Suggested Title |
|---:|---|---|---|---|---|
| 1 | COLUMN_PROFILE_ID | TEXT | YES |  | Column Profile Id |
| 2 | COLUMN_PROFILE_TYPE | TEXT | YES |  | Column Profile Type |
| 3 | COLUMN_PROFILE_EXTENDED_TYPE | TEXT | YES |  | Column Profile Extended Type |
| 4 | MEAN | FLOAT | YES |  | Mean |
| 5 | STANDARD_DEVIATION | FLOAT | YES |  | Standard Deviation |
| 6 | NUM_OUTLIERS | NUMBER | YES |  | Num Outliers |
| 7 | OBSERVED_REGEX | TEXT | YES |  | Observed Regex |
| 8 | OBSERVED_REGEX_PERCENT_MATCH | FLOAT | YES |  | Observed Regex Percent Match |
| 9 | COLUMN_PROFILE_CREATED_AT | TIMESTAMP_NTZ | YES |  | Column Profile Created At |
| 10 | COLUMN_PROFILE_CREATED_BY_ID | TEXT | YES |  | Column Profile Created By Id |
| 11 | TABLE_PROFILE_ID | TEXT | YES |  | Table Profile Id |
| 12 | TABLE_PROFILE_RUN_AT | TIMESTAMP_NTZ | YES |  | Table Profile Run At |
| 13 | TABLE_PROFILE_STATUS | TEXT | YES |  | Table Profile Status |
| 14 | TABLE_PROFILE_FULL_ROW_COUNT | NUMBER | YES |  | Table Profile Full Row Count |
| 15 | TABLE_PROFILE_SAMPLE_ROW_COUNT | NUMBER | YES |  | Table Profile Sample Row Count |
| 16 | TABLE_PROFILE_SAMPLE_METHOD | TEXT | YES |  | Table Profile Sample Method |
| 17 | DATASET_FIELD_ID | TEXT | YES |  | Dataset Field Id |
| 18 | DATASET_FIELD_NAME | TEXT | YES |  | Dataset Field Name |
| 19 | DATASET_FIELD_TYPE | TEXT | YES |  | Dataset Field Type |
| 20 | DATASET_FIELD_SEMANTIC_TYPE | TEXT | YES |  | Dataset Field Semantic Type |
| 21 | DATASET_FIELD_FULL_TYPE | TEXT | YES |  | Dataset Field Full Type |
| 22 | DATASET_FIELD_IS_NULLABLE | NUMBER | YES |  | Dataset Field Is Nullable |
| 23 | DATASET_FIELD_IS_PARTITION_FIELD | NUMBER | YES |  | Dataset Field Is Partition Field |
| 24 | DATASET_ID | TEXT | YES |  | Dataset Id |
| 25 | DATASET_NAME | TEXT | YES |  | Dataset Name |
| 26 | SCHEMA_ID | TEXT | YES |  | Schema Id |
| 27 | SCHEMA_NAME | TEXT | YES |  | Schema Name |
| 28 | DATASET_TABLE_TYPE | TEXT | YES |  | Dataset Table Type |
| 29 | SOURCE_ID | TEXT | YES |  | Source Id |
| 30 | SOURCE_NAME | TEXT | YES |  | Source Name |
| 31 | SOURCE_WAREHOUSE_VENDOR | TEXT | YES |  | Source Warehouse Vendor |
| 32 | WORKSPACE_ID | TEXT | YES |  | Workspace Id |
| 33 | WORKSPACE_NAME | TEXT | YES |  | Workspace Name |
| 34 | _LOADED_AT_TS | TIMESTAMP_LTZ | YES |  | Loaded At Ts |

### FACT_DELTA_RUN (VIEW)

| # | Column | Data Type | Nullable | Source Comment | Suggested Title |
|---:|---|---|---|---|---|
| 1 | DELTA_METRIC_RUN_ID | TEXT | YES |  | Delta Metric Run Id |
| 2 | DELTA_METRIC_ID | TEXT | YES |  | Delta Metric Id |
| 3 | DELTA_METRIC_RUN_AT | TIMESTAMP_NTZ | YES |  | Delta Metric Run At |
| 4 | WORKSPACE_ID | TEXT | YES |  | Workspace Id |
| 5 | DELTA_ID | TEXT | YES |  | Delta Id |
| 6 | DELTA_NAME | TEXT | YES |  | Delta Name |
| 7 | TOTAL_METRIC_COUNT | NUMBER | YES |  | Total Metric Count |
| 8 | ALERTING_METRIC_COUNT | NUMBER | YES |  | Alerting Metric Count |
| 9 | FAILED_METRIC_COUNT | NUMBER | YES |  | Failed Metric Count |
| 10 | METRIC_NAME | TEXT | YES |  | Metric Name |
| 11 | GROUP_COUNT | NUMBER | YES |  | Group Count |
| 12 | TOLERANCE | FLOAT | YES |  | Tolerance |
| 13 | USER_SPECIFIED | BOOLEAN | YES |  | User Specified |
| 14 | SOURCE_TABLE_ID | TEXT | YES |  | Source Table Id |
| 15 | SOURCE_VALUE | FLOAT | YES |  | Source Value |
| 16 | SOURCE_ROW_COUNT | FLOAT | YES |  | Source Row Count |
| 17 | TARGET_TABLE_ID | TEXT | YES |  | Target Table Id |
| 18 | TARGET_VALUE | FLOAT | YES |  | Target Value |
| 19 | TARGET_ROW_COUNT | FLOAT | YES |  | Target Row Count |
| 20 | _LOADED_AT_TS | TIMESTAMP_LTZ | YES |  | Loaded At Ts |

### FACT_METRIC_REVISION_HISTORY (VIEW)

| # | Column | Data Type | Nullable | Source Comment | Suggested Title |
|---:|---|---|---|---|---|
| 1 | METRIC_ID | TEXT | YES |  | Metric Id |
| 2 | REV_ID | TEXT | YES |  | Rev Id |
| 3 | REVISION_TIMESTAMP | TIMESTAMP_NTZ | YES |  | Revision Timestamp |
| 4 | REVISION_TYPE | TEXT | YES |  | Revision Type |
| 5 | REVISED_BY_USER_ID | TEXT | YES |  | Revised By User Id |
| 6 | METRIC_NAME | TEXT | YES |  | Metric Name |
| 7 | METRIC_DESCRIPTION | TEXT | YES |  | Metric Description |
| 8 | METRIC_TYPE | TEXT | YES |  | Metric Type |
| 9 | METRIC_STATUS | TEXT | YES |  | Metric Status |
| 10 | METRIC_AGGREGATIONTYPE | TEXT | YES |  | Metric Aggregationtype |
| 11 | METRIC_CREATION_STATE | TEXT | YES |  | Metric Creation State |
| 12 | METRIC_LOOKBACK_TYPE | TEXT | YES |  | Metric Lookback Type |
| 13 | METRIC_INTERVAL_TYPE | TEXT | YES |  | Metric Interval Type |
| 14 | METRIC_INTERVAL_VALUE | NUMBER | YES |  | Metric Interval Value |
| 15 | METRIC_GRAIN_SIZE | NUMBER | YES |  | Metric Grain Size |
| 16 | METRIC_PARTITIONSTOLOOKBACK | NUMBER | YES |  | Metric Partitionstolookback |
| 17 | METRIC_GROUP_COUNT_TOTAL | NUMBER | YES |  | Metric Group Count Total |
| 18 | METRIC_GROUP_COUNT_CRITICAL | NUMBER | YES |  | Metric Group Count Critical |
| 19 | RCT_COLUMN_NAMES | TEXT | YES |  | Rct Column Names |
| 20 | CUSTOM_RULE_ID | TEXT | YES |  | Custom Rule Id |
| 21 | CREATED_BY_ID | TEXT | YES |  | Created By Id |
| 22 | UPDATED_BY_ID | TEXT | YES |  | Updated By Id |
| 23 | DELETED_BY_ID | TEXT | YES |  | Deleted By Id |
| 24 | CREATED_AT | TIMESTAMP_TZ | YES |  | Created At |
| 25 | UPDATED_AT | TIMESTAMP_TZ | YES |  | Updated At |
| 26 | DELETED_AT | TIMESTAMP_TZ | YES |  | Deleted At |
| 27 | DATASET_ID | TEXT | YES |  | Dataset Id |
| 28 | DATASET_NAME | TEXT | YES |  | Dataset Name |
| 29 | SCHEMA_NAME | TEXT | YES |  | Schema Name |
| 30 | SOURCE_ID | TEXT | YES |  | Source Id |
| 31 | SOURCE_NAME | TEXT | YES |  | Source Name |
| 32 | WORKSPACE_ID | TEXT | YES |  | Workspace Id |
| 33 | WORKSPACE_NAME | TEXT | YES |  | Workspace Name |
| 34 | _LOADED_AT_TS | TIMESTAMP_LTZ | YES |  | Loaded At Ts |

### FACT_METRIC_RUN (VIEW)

| # | Column | Data Type | Nullable | Source Comment | Suggested Title |
|---:|---|---|---|---|---|
| 1 | WORKSPACE_ID | TEXT | YES |  | Workspace Id |
| 2 | WORKSPACE_NAME | TEXT | YES |  | Workspace Name |
| 3 | SOURCE_ID | TEXT | YES |  | Source Id |
| 4 | SOURCE_WAREHOUSEVENDOR | TEXT | YES |  | Source Warehousevendor |
| 5 | SCHEMA_ID | TEXT | YES |  | Schema Id |
| 6 | DATASET_ID | TEXT | YES |  | Dataset Id |
| 7 | METRIC_ID | TEXT | YES |  | Metric Id |
| 8 | METRIC_EVENT_ID | TEXT | YES |  | Metric Event Id |
| 9 | METRIC_RUN_ID | TEXT | YES |  | Metric Run Id |
| 10 | ISSUE_ID | TEXT | YES |  | Issue Id |
| 11 | METRIC_RUN_STATUS | TEXT | YES |  | Metric Run Status |
| 12 | METRIC_FAILED_MESSAGE | TEXT | YES |  | Metric Failed Message |
| 13 | METRIC_RUN_AT | TIMESTAMP_NTZ | YES |  | Metric Run At |
| 14 | METRIC_RUN_FAILURE_REASON | TEXT | YES |  | Metric Run Failure Reason |
| 15 | METRIC_RUN_GRAIN_START | TIMESTAMP_TZ | YES |  | Metric Run Grain Start |
| 16 | METRIC_RUN_GRAIN_END | TIMESTAMP_TZ | YES |  | Metric Run Grain End |
| 17 | THRESHOLD_IS_POST_HOC | BOOLEAN | YES |  | Threshold Is Post Hoc |
| 18 | METRIC_STATUS | TEXT | YES |  | Metric Status |
| 19 | METRIC_ACTUAL_VALUE | FLOAT | YES |  | Metric Actual Value |
| 20 | METRIC_ACTUAL_VALUE_CONVERTED | TEXT | YES |  | Metric Actual Value Converted |
| 21 | THRESHOLD_LOWER_CRIT | FLOAT | YES |  | Threshold Lower Crit |
| 22 | THRESHOLD_UPPER_CRIT | FLOAT | YES |  | Threshold Upper Crit |
| 23 | METRIC_GROUP_COUNT_TOTAL | NUMBER | YES |  | Metric Group Count Total |
| 24 | METRIC_GROUP_COUNT_CRITICAL | NUMBER | YES |  | Metric Group Count Critical |
| 25 | ROWS_MATCHED | NUMBER | YES |  | Rows Matched |
| 26 | ROWS_SCANNED | NUMBER | YES |  | Rows Scanned |
| 27 | _LOADED_AT_TS | TIMESTAMP_LTZ | YES |  | Loaded At Ts |

### FACT_TABLE_PROFILE (VIEW)

| # | Column | Data Type | Nullable | Source Comment | Suggested Title |
|---:|---|---|---|---|---|
| 1 | TABLE_PROFILE_ID | TEXT | YES |  | Table Profile Id |
| 2 | TABLE_PROFILE_RUN_AT | TIMESTAMP_NTZ | YES |  | Table Profile Run At |
| 3 | TABLE_PROFILE_STATUS | TEXT | YES |  | Table Profile Status |
| 4 | EXECUTION_DURATION_SECONDS | NUMBER | YES |  | Execution Duration Seconds |
| 5 | FULL_ROW_COUNT | NUMBER | YES |  | Full Row Count |
| 6 | FULL_COLUMN_COUNT | NUMBER | YES |  | Full Column Count |
| 7 | SAMPLE_ROW_COUNT | NUMBER | YES |  | Sample Row Count |
| 8 | SAMPLE_METHOD | TEXT | YES |  | Sample Method |
| 9 | ROW_LIMIT | NUMBER | YES |  | Row Limit |
| 10 | WHERE_CLAUSE | TEXT | YES |  | Where Clause |
| 11 | TABLE_PROFILE_CREATED_AT | TIMESTAMP_NTZ | YES |  | Table Profile Created At |
| 12 | TABLE_PROFILE_CREATED_BY_ID | TEXT | YES |  | Table Profile Created By Id |
| 13 | DATASET_ID | TEXT | YES |  | Dataset Id |
| 14 | DATASET_NAME | TEXT | YES |  | Dataset Name |
| 15 | SCHEMA_ID | TEXT | YES |  | Schema Id |
| 16 | SCHEMA_NAME | TEXT | YES |  | Schema Name |
| 17 | DATASET_TABLE_TYPE | TEXT | YES |  | Dataset Table Type |
| 18 | SOURCE_ID | TEXT | YES |  | Source Id |
| 19 | SOURCE_NAME | TEXT | YES |  | Source Name |
| 20 | SOURCE_WAREHOUSE_VENDOR | TEXT | YES |  | Source Warehouse Vendor |
| 21 | WORKSPACE_ID | TEXT | YES |  | Workspace Id |
| 22 | WORKSPACE_NAME | TEXT | YES |  | Workspace Name |
| 23 | _LOADED_AT_TS | TIMESTAMP_LTZ | YES |  | Loaded At Ts |

### FACT_WORKSPACE_ACCESS (VIEW)

| # | Column | Data Type | Nullable | Source Comment | Suggested Title |
|---:|---|---|---|---|---|
| 1 | WORKSPACE_ID | TEXT | YES |  | Workspace Id |
| 2 | WORKSPACE_NAME | TEXT | YES |  | Workspace Name |
| 3 | GROUP_ID | TEXT | YES |  | Group Id |
| 4 | GROUP_NAME | TEXT | YES |  | Group Name |
| 5 | IDP_GROUP | TEXT | YES |  | Idp Group |
| 6 | IS_DEFAULT_GROUP | BOOLEAN | YES |  | Is Default Group |
| 7 | ROLE_ID | TEXT | YES |  | Role Id |
| 8 | ROLE_TYPE | TEXT | YES |  | Role Type |
| 9 | GRANTED_AT | TIMESTAMP_TZ | YES |  | Granted At |
| 10 | GRANTED_BY_ID | TEXT | YES |  | Granted By Id |
| 11 | _LOADED_AT_TS | TIMESTAMP_LTZ | YES |  | Loaded At Ts |
