# Blameless postmortem — controlled prediction failure

Date: 2026-12-07 UTC. Environment: local Kubernetes lab. Status: resolved. No demonstrated customer impact; not a production incident.

## Summary and impact
Revision 17 passed pre-promotion analysis, then deliberate runtime fault injection caused /predict to return HTTP 500 while /health remained healthy. Post-promotion analysis measured 100% non-2xx against a 0.1% limit, target availability 1 (two of two targets), and estimated request volume 557.333/min against minimum 100. Both scrape jobs can observe overlapping pod counters; volume is an estimate, not a count of distinct customer requests.

## Timeline (UTC)
| Time | Evidence |
|---|---|
|22:22:29|Revision 17 created|
|22:22:36|Pre-analysis started|
|22:26:06|Pre-analysis successful|
|22:44:18|Active selector switched from 64bdd9b8df to 6fbd674996; post-analysis started|
|22:45:48|Analysis failed; rollout aborted; active selector restored to 64bdd9b8df|
|22:46:18|Faulty ReplicaSet scaled from two to zero|
|22:50:41|HTTP 200 verified|
|22:52:01|HTTP 200 verified again|
|22:55:10|Revision 18 reconciled; preview selector restored|
|Later|Argo CD Synced/Healthy confirmed|

Cutover to selector rollback: 90 seconds. Detection and selector rollback share the same second-resolution timestamp. Scale-down followed 30 seconds later. GitOps revision update followed rollback by 9m22s. Exact fault onset, data-plane recovery and first successful request are unknown; do not claim exact outage duration, MTTD or MTTR.

## Root cause and contributing conditions
Deliberate creation of /tmp/devsecops-runtime-fault in both candidate pods with RUNTIME_FAULT_ENABLED=true. Health probes check /health rather than business predictions. Pre-analysis preceded fault activation. These are experimental conditions, not an unexplained software defect. Restarting might clear this temporary marker, but does not reliably fix persistent defects.

## What worked
Revision-specific Prometheus gates, retention of stable replicas, automatic rollback without manual rollback command, independent HTTP verification and GitOps recovery. Recovery commit 10f4f4538b88b2fb2bd8139a0b4a773c45a2f73a restored stable image and pod template.

## Proposed follow-up actions (not implemented)
- SRE: add timestamped external synthetic probes to measure data-plane recovery.
- SRE: audit dashboard queries for duplicate scrape series and implement production multi-window burn-rate alerts.
- Platform: validate realistic thresholds, latency and traffic coverage; test controller/provider errors.
- Application: keep fault injection lab-only; use backward-compatible expand/contract database migrations and test rollback compatibility.
- Operations: retain incident evidence and exercise the runbook. Assign owners and due dates before production adoption.

## Evidence
AnalysisRun devsecops-api-6fbd674996-17-post and Rollout events supplied by lab operator. See [rollback implementation](../20-prometheus-automated-rollback/README.md) and [runbook](runbook.md).
