# SLO monitoring and controlled fault injection

![End-to-end DevSecOps and SRE architecture](end-to-end.svg)

## Lab architecture and evidence

Application CI runs pytest, builds multi-architecture images, scans with Trivy and publishes SHA-tagged images to GHCR. CI updates the GitOps Helm image tag; Argo CD synchronizes the Rollout. The active ServiceMonitor scrapes FastAPI metrics every 15 seconds. Prometheus evaluates recording rules every 30 seconds, stores the results as time series, evaluates alert rules and sends alerts directly to Alertmanager. Grafana independently queries Prometheus. Alertmanager routes notifications to Slack.

The availability objective is **99.9%**, with an allowed error ratio of 0.001. Five-minute burn rate is observed error ratio divided by 0.001. The five-minute budget consumption percentage is not a cumulative 30-day budget. No traffic is not proof of availability. Lab thresholds: critical burn >14.4 for 1m, warning >6 for 2m; high 5xx rate >5% for 2m.

## Verified experiment — 2 December 2026

- Application commit c702b4cd added opt-in fault injection and tests; CI passed per operator.
- Revision 10 promoted healthy; two ready replicas.
- GitOps commit f05f4ee enabled the flag; revision 11 preview used the same image. Direct pod environment confirmed true; /health returned 200 and /predict returned 500. Restarting port-forward was necessary because existing sessions can remain attached to old pods.
- After deliberate local-lab promotion and failed traffic, Slack screenshot showed SLOCriticalBurnRate, DevSecOpsHighErrorRate and SLOHighBurnRate FIRING at 9:58 PM.
- GitOps recovery commit [5f872fc](https://github.com/k8-consultant/k8-devsecops-gitops/commit/5f872fcdc3a1c143b26c37380538cf04617b4ad5) set the flag false. Preview validation, promotion, successful traffic and RESOLVED notifications remain to be verified.

## Recovery procedure

Check rollout, restart preview port-forward, confirm /predict returns 200, manually promote, restart active port-forward and generate successful traffic. Verify the five-minute availability and burn-rate series and Slack resolution. Never deliberately promote a faulty version in production. Prometheus-driven automated rollback is a future exercise, distinct from the earlier canary smoke-test abort.
