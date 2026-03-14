### 5.5 Fully Transcribed Data Models (From `images/` Screenshots)
Source images:
- `images/metrics.png`
- `images/collections.png`
- `images/Deltas.png`
- `images/monthly-workspace-aggregate.png`

`DIM_METRIC`:
- `WORKSPACE_ID` (`string`)
- `WORKSPACE_NAME` (`string`)
- `SOURCE_ID` (`string`)
- `SOURCE_NAME` (`string`)
- `SOURCE_WAREHOUSE_VENDOR` (`string`)
- `SCHEMA_ID` (`string`)
- `SCHEMA_NAME` (`string`)
- `DATASET_ID` (`string`)
- `DATASET_NAME` (`string`)
- `COLUMN_NAME` (`string`)
- `METRIC_ID (PK)` (`string`)
- `METRIC_NAME` (`string`)
- `METRIC_GIVEN_NAME` (`string`)
- `METRIC_DESCRIPTION` (`string`)
- `METRIC_TEMPLATE_ID` (`string`)
- `METRIC_CREATED_BY_ID` (`string`)
- `METRIC_CREATED_AT` (`timestamp`)
- `METRIC_FIRST_RUN_AT` (`timestamp`)
- `METRIC_UPDATED_BY_ID` (`string`)
- `METRIC_DELETED_BY_ID` (`string`)
- `METRIC_DELETED_AT` (`timestamp`)
- `METRIC_METRIC_CREATION_STATE` (`string`)
- `METRIC_CATEGORY` (`string`)
- `NEW_METRIC_CATEGORY` (`string`)
- `METRIC_TYPE` (`string`)
- `METRIC_AGGREGATION_TYPE` (`string`)
- `METRIC_LOOKBACK_TYPE` (`string`)
- `METRIC_INTERVAL_TYPE` (`string`)
- `METRIC_INTERVAL_VALUE` (`int`)
- `THRESHOLD_TYPE` (`string`)
- `THRESHOLD_BOUND` (`string`)
- `THRESHOLD_SENSITIVITY` (`string`)
- `METRIC_IS_DEPLOYED` (`boolean`)
- `METRIC_IS_DEPLOYED_BIGCONFIG` (`boolean`)
- `METRIC_PARTITIONSTOLOOKBACK` (`string`)
- `METRIC_GROUP_COUNT_TOTAL` (`int`)
- `METRIC_GROUP_COUNT_CRITICAL` (`int`)
- `METRIC_STATUS` (`string`)
- `IS_MUTED` (`boolean`)
- `_LOADED_AT_TS` (`timestamp`)

`FACT_METRIC_RUN`:
- `WORKSPACE_ID` (`string`)
- `WORKSPACE_NAME` (`string`)
- `SOURCE_ID` (`string`)
- `SOURCE_WAREHOUSE_VENDOR` (`string`)
- `SCHEMA_ID` (`string`)
- `DATASET_ID` (`string`)
- `METRIC_ID` (`string`)
- `METRIC_EVENT_ID` (`string`)
- `METRIC_RUN_ID (PK)` (`string`)
- `ISSUE_ID` (`string`)
- `METRIC_RUN_STATUS` (`string`)
- `METRIC_RUN_AT` (`timestamp`)
- `METRIC_RUN_FAILURE_REASON` (`string`)
- `METRIC_RUN_GRAIN_START` (`timestamp`)
- `METRIC_RUN_GRAIN_END` (`timestamp`)
- `THRESHOLD_IS_POST_HOC` (`boolean`)
- `METRIC_STATUS` (`string`)
- `METRIC_ACTUAL_VALUE` (`float`)
- `METRIC_ACTUAL_VALUE_CONVERTED` (`float`)
- `THRESHOLD_LOWER_CRIT` (`float`)
- `THRESHOLD_UPPER_CRIT` (`float`)
- `METRIC_GROUP_COUNT_TOTAL` (`int`)
- `METRIC_GROUP_COUNT_CRITICAL` (`int`)
- `ROWS_MATCHED` (`int`)
- `ROWS_SCANNED` (`int`)
- `_LOADED_AT_TS` (`field`)

`DIM_ISSUE`:
- `WORKSPACE_ID` (`string`)
- `SOURCE_ID` (`string`)
- `METRIC_ID` (`string`)
- `ISSUE_ID (PK)` (`string`)
- `ISSUE_CREATED_AT` (`timestamp`)
- `ISSUE_CURRENT_STATUS` (`string`)
- `ISSUE_PRIORITY_SCORE` (`int`)
- `IS_MUTED` (`boolean`)
- `FIRST_ACTIVITY_AT` (`timestamp`)
- `LAST_ACTIVITY_AT` (`timestamp`)
- `ISSUE_ACKED_AT` (`timestamp`)
- `IS_MUTED_BY_ACK` (`boolean`)
- `ISSUE_MONITORING_AT` (`timestamp`)
- `ISSUE_CLOSED_AT` (`timestamp`)
- `ISSUE_CLOSING_LABEL` (`string`)
- `IS_AUTO_CLOSED` (`boolean`)
- `CNTD_USERS_INTERACTED` (`int`)
- `CNT_COLLECTIONS` (`int`)
- `CNT_ACTIVITY` (`int`)
- `ISSUE_TYPE` (`string`)
- `IS_INCIDENT` (`boolean`)
- `PARENT_ISSUE_ID` (`string`)
- `IS_ROOT_CAUSE` (`boolean`)
- `NUM_IMPACTED_OBJECTS` (`int`)
- `DESCRIPTION` (`string`)
- `_LOADED_AT_TS` (`timestamp`)

`DIM_COLLECTION`:
- `WORKSPACE_ID` (`string`)
- `COLLECTION_ID (PK)` (`string`)
- `COLLECTION_NAME` (`string`)
- `COLLECTION_DESCRIPTION` (`string`)
- `COLLECTION_OWNER_USER_ID` (`string`)
- `COLLECTION_CREATED_BY_USER_ID` (`string`)
- `COLLECTION_CREATED_AT` (`timestamp`)
- `COLLECTION_UPDATED_BY_USER_ID` (`string`)
- `COLLECTION_UPDATED_AT` (`timestamp`)
- `COLLECTION_IS_MUTED` (`boolean`)
- `_LOADED_AT_TS` (`timestamp`)

`FACT_COLLECTION_METRIC`:
- `WORKSPACE_ID` (`string`)
- `COLLECTION_ID (PK)` (`string`)
- `METRIC_ID` (`string`)
- `_LOADED_AT_TS` (`timestamp`)

`DIM_DELTA`:
- `DELTA_ID (PK)` (`string`)
- `DELTA_NAME` (`string`)
- `CREATED_AT` (`timestamp`)
- `CREATED_BY_ID` (`string`)
- `UPDATED_AT` (`timestamp`)
- `UPDATED_BY_ID` (`string`)
- `LAST_RUN_AT` (`timestamp`)
- `SOURCE_ROW_COUNT` (`int`)
- `TARGET_ROW_COUNT` (`int`)
- `TOTAL_METRIC_COUNT` (`int`)
- `ALERTING_METRIC_COUNT` (`int`)
- `FAILED_METRIC_COUNT` (`int`)
- `SOURCE_WAREHOUSE_ID` (`string`)
- `SOURCE_SCHEMA_ID` (`string`)
- `SOURCE_TABLE_ID` (`string`)
- `SOURCE_WAREHOUSE_NAME` (`string`)
- `SOURCE_SCHEMA_NAME` (`string`)
- `SOURCE_TABLE_NAME` (`string`)
- `TARGET_WAREHOUSE_ID` (`string`)
- `TARGET_SCHEMA_ID` (`string`)
- `TARGET_TABLE_ID` (`string`)
- `TARGET_WAREHOUSE_NAME` (`string`)
- `TARGET_SCHEMA_NAME` (`string`)
- `TARGET_TABLE_NAME` (`string`)
- `_LOADED_AT_TS` (`timestamp`)

`FACT_DELTA_RUN`:
- `DELTA_METRIC_RUN_ID (PK)` (`string`)
- `DELTA_METRIC_ID` (`string`)
- `DELTA_METRIC_RUN_AT` (`timestamp`)
- `DELTA_ID` (`string`)
- `DELTA_NAME` (`string`)
- `TOTAL_METRIC_COUNT` (`int`)
- `ALERTING_METRIC_COUNT` (`int`)
- `FAILED_METRIC_COUNT` (`int`)
- `METRIC_NAME` (`string`)
- `GROUP_COUNT` (`int`)
- `TOLERANCE` (`float`)
- `USER_SPECIFIED` (`boolean`)
- `SOURCE_TABLE_ID` (`string`)
- `SOURCE_VALUE` (`float`)
- `SOURCE_ROW_COUNT` (`int`)
- `TARGET_TABLE_ID` (`string`)
- `TARGET_VALUE` (`float`)
- `TARGET_ROW_COUNT` (`int`)
- `_LOADED_AT_TS` (`timestamp`)

`AGG_WORKSPACE_MONTHLY`:
- `WORKSPACE_ID` (`string`)
- `WORKSPACE_NAME` (`string`)
- `METRIC_RUN_MONTH` (`string`)
- `CNT_METRIC_RUNS` (`int`)
- `CNTD_METRICS` (`int`)
- `CNTD_DATASETS` (`int`)
- `CNTD_DELTAS` (`int`)
- `CNTD_DELTA_DATASETS` (`int`)
- `CNTD_BILLABLE_METRIC_RUNS` (`int`)
- `CNTD_BILLABLE_DATASETS` (`int`)
- `_LOADED_AT_TS` (`timestamp`)

### 5.6 Relationship View (Mermaid ER Diagrams)
```mermaid
erDiagram
  DIM_METRIC {
    string METRIC_ID PK
    string WORKSPACE_ID
    string SOURCE_ID
    string SCHEMA_ID
    string DATASET_ID
  }

  FACT_METRIC_RUN {
    string METRIC_RUN_ID PK
    string METRIC_ID FK
    string ISSUE_ID FK
    timestamp METRIC_RUN_AT
    string METRIC_RUN_STATUS
  }

  DIM_ISSUE {
    string ISSUE_ID PK
    string METRIC_ID FK
    string ISSUE_CURRENT_STATUS
    int ISSUE_PRIORITY_SCORE
  }

  DIM_COLLECTION {
    string COLLECTION_ID PK
    string WORKSPACE_ID
    string COLLECTION_NAME
  }

  FACT_COLLECTION_METRIC {
    string COLLECTION_ID FK
    string METRIC_ID FK
    string WORKSPACE_ID
  }

  DIM_DELTA {
    string DELTA_ID PK
    string DELTA_NAME
    timestamp LAST_RUN_AT
  }

  FACT_DELTA_RUN {
    string DELTA_METRIC_RUN_ID PK
    string DELTA_ID FK
    timestamp DELTA_METRIC_RUN_AT
    int FAILED_METRIC_COUNT
  }

  AGG_WORKSPACE_MONTHLY {
    string WORKSPACE_ID
    string METRIC_RUN_MONTH
    int CNT_METRIC_RUNS
    int CNTD_BILLABLE_METRIC_RUNS
    int CNTD_BILLABLE_DATASETS
  }

  DIM_METRIC ||--o{ FACT_METRIC_RUN : "METRIC_ID"
  DIM_METRIC ||--o{ DIM_ISSUE : "METRIC_ID"
  DIM_COLLECTION ||--o{ FACT_COLLECTION_METRIC : "COLLECTION_ID"
  DIM_METRIC ||--o{ FACT_COLLECTION_METRIC : "METRIC_ID"
  DIM_DELTA ||--o{ FACT_DELTA_RUN : "DELTA_ID"
```
