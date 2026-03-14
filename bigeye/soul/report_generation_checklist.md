# Bigeye Soul Report Generation Checklist

## Purpose
Use this checklist before approving a new or revised Bigeye dashboard, chart set, or persona report. The goal is to confirm that the report answers the stakeholder request recorded in `bigeye/soul/*.yaml`, not just that the assets render.

## Inputs
- [ ] `bigeye/soul/index.yaml` is current.
- [ ] The relevant persona file in `bigeye/soul/*.yaml` is current.
- [ ] `bigeye/soul/report_generation_rules.yaml` has been reviewed for applicable constraints.
- [ ] `bigeye/report_metric_catalog.yaml` reflects the metrics used by the report.

## Request Fidelity
- [ ] Each analytic request in the persona contract maps to at least one chart.
- [ ] The lead chart answers the highest-priority request.
- [ ] No major stakeholder request is left unsupported.
- [ ] Shared charts are only reused when they directly support the persona request.

## Metric Quality
- [ ] Every metric used has a clear denominator, grain, and interpretation.
- [ ] Metrics with mixed units are split into separate charts.
- [ ] Freshness trust is checked before downstream interpretation.
- [ ] Persona-specific metrics are not replaced by weaker generic proxies without approval.

## Asset Traceability
- [ ] Dashboard asset path is valid.
- [ ] Chart asset paths are valid.
- [ ] Chart descriptions explain what is calculated and why it matters.
- [ ] Dataset descriptions align with the dashboard narrative.

## Dashboard Structure
- [ ] Dashboard title follows the pack convention.
- [ ] Intro markdown block exists and explains purpose and value.
- [ ] Section markdown blocks exist and guide interpretation.
- [ ] Row order follows lead signal, trend, hotspot, and exceptions where appropriate.
- [ ] The dashboard does not collapse into table-heavy output without explanation.

## Operational Trust
- [ ] Freshness or reporting-trust logic is visible where needed.
- [ ] Governance or mute posture is visible where hidden risk matters.
- [ ] Escalation paths are clear from the reported signals.

## Approval Questions
- [ ] Can the stakeholder answer their main decision question from this dashboard?
- [ ] Does the dashboard communicate value delivered by Bigeye, not just internal system activity?
- [ ] Would a reviewer understand what to do next after seeing a bad signal?

## Signoff
- [ ] `just bigeye-soul-validate`
- [ ] `just bigeye-superset-publish`
- [ ] Stakeholder review complete
