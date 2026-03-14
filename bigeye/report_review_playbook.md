# Bigeye Report Review Playbook

## Objective
Create a repeatable process to review Snowflake-share data quality, define trusted KPIs, and publish reports that are clear for stakeholders, engineers, and management.

## Scope
Applies to all Bigeye reporting assets in this repo:
- SQL views in `analytics.*`
- SQL report packs in `tools/bigeye_*_report.sql`
- Superset assets in `superset/bigeye_bootstrap/`
- KPI definitions in `bigeye/kpi_dictionary.yaml`

## Release Cadence
- Weekly minor cycle: review + improve top 2-3 visuals/KPIs.
- Monthly major cycle: full KPI and dashboard governance review.

## Workflow (Mandatory Gates)

### Gate 1: Source Profile Review
Run:
```bash
just bigeye-profile
```
Review:
- `bigeye/output/bigeye_share_profile.md`

Checklist:
- Required objects are present.
- Freshness windows are acceptable.
- Join keys required for target reports exist.
- Unexpected schema changes are documented.

Exit criteria:
- Data source is viable for planned report updates.

### Gate 2: Opportunity Prioritization
Run:
```bash
just bigeye-report-catalog
```
Review:
- `bigeye/output/report_opportunities.md`

Checklist:
- Choose top opportunities by `priority_score`.
- Confirm each chosen report has clear audience and owner.
- Define what decision each report should enable.

Exit criteria:
- Iteration scope approved (max 3 opportunities per cycle).

### Gate 3: KPI Contracting
Artifacts:
- `bigeye/kpi_dictionary.yaml`
- `bigeye/kpi_change_request_template.md`

Checklist:
- Every KPI has formula, grain, range, owner, and action owner.
- KPI names are unique and non-overlapping.
- Any changed KPI includes migration note.

Exit criteria:
- KPI contract reviewed by engineering + business owner.

### Gate 4: Data Quality Validation
Run:
```bash
just bigeye-kpi-validate
```

Optional:
```bash
just bigeye-describe
```

Checklist:
- Freshness checks pass or have accepted exceptions.
- Coverage bounds are valid (0-100 where expected).
- Duplicate key checks do not break assumptions.
- Exception list is captured in review notes.

Exit criteria:
- Validation status is PASS or PASS_WITH_EXCEPTIONS.

### Gate 5: Report/Visual Build
Run:
```bash
just bigeye-ingest
just bigeye-report-pack
```

Checklist:
- Build only visuals tied to approved KPI contracts.
- Prefer trend visuals first; tables only for drill-down.
- Chart titles and descriptions are decision-oriented.
- Dataset metric/column descriptions are present.

Exit criteria:
- Reports answer the stated business questions clearly.

### Gate 6: Stakeholder Review
Artifact:
- `bigeye/report_review_template.md`

Checklist:
- Engineering confirms operational utility.
- Management confirms decision clarity.
- Governance/DataOps confirms ownership and reliability context.
- Feedback items are triaged (must-have / next-cycle / reject).

Exit criteria:
- Sign-off from required stakeholders.

### Gate 7: Publish and Communicate
Run:
```bash
just bigeye-superset-publish
```

Checklist:
- Dashboard versions imported successfully.
- Release summary sent with KPI changes, caveats, and actions.
- Rollback plan known (prior YAML version in git).

Exit criteria:
- Release announced with clear interpretation guide.

## Roles and Responsibilities (RACI)
- Data Engineering: Responsible for source viability, transformations, and validation.
- Analytics Engineer: Responsible for KPI contracts and dashboard implementation.
- Product/Business Owner: Accountable for priority and decision relevance.
- Governance/DataOps Leads: Consulted on ownership, freshness, and operational risk.

## Definition of Done (Report Change)
A report change is done only if:
1. KPI is defined in `bigeye/kpi_dictionary.yaml`.
2. Quality checks run and reviewed.
3. Visualization has clear title/description and metric metadata.
4. Stakeholder sign-off captured.
5. Release summary logged.

## Anti-Patterns To Avoid
- Building charts before KPI definitions are finalized.
- Shipping table-only dashboards without trend summaries.
- Mixing multiple grains in one KPI without explicit label.
- Ignoring source freshness and then interpreting trends as product changes.

## Standard Release Summary Template
- Release date/time (UTC)
- Dashboards changed
- KPIs added/changed/deprecated
- Validation status
- Known caveats
- Actions expected from each audience

