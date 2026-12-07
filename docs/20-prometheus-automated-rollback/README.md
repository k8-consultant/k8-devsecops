# Lesson 23 — Prometheus-driven automated rollback

## Scope
Controlled local Kubernetes lab using Argo CD, Argo Rollouts blue-green, Helm, FastAPI and Prometheus. Not a production incident.

## Implementation
Active and preview Services have separate ServiceMonitors, with pod template hash relabelled as rollout_hash. Both prePromotionAnalysis and postPromotionAnalysis use the reliability AnalysisTemplate, with the Latest candidate hash and the appropriate monitoring job. Manual promotion remains enabled (autoPromotionEnabled: false).

Three metrics: two available scrape targets, at least 100 estimated /predict requests per minute, and non-2xx rate between 0 and 0.1 percent. Each metric has initialDelay 90s, interval 30s, count 5, failureLimit 0. Independent active and preview synthetic traffic generators supply requests. Missing volume fails closed. Scrape job identifies discovery path, not HTTP request origin; when both Services target the same pods their counters overlap.

## Verified experiments — 7 December 2026
- Revision 13: 15 successful pre-promotion measurements; manual promotion.
- Revision 14: static fault injection; error-rate gate failed; previous stable revision retained.
- Revision 15: stable configuration restored; hash 64bdd9b8df.
- Revision 16: image ebee8b3ff0e6eadadd93640fd4dd586c542654f4; CI success (run 47928176310); 15 successful pre-promotion measurements. First recorded measurement was unexpectedly delayed; cause unverified.
- Revision 17: runtime fault mode enabled on both candidate pods, hash 6fbd674996. Pre-analysis passed 15/15. After promotion, post-analysis failed on error-rate (2 successful, 1 failed; failureLimit 0). Rollout aborted and candidate scaled down. Active selector independently verified as 64bdd9b8df. /predict returned HTTP 200 with successful prediction at 22:50:41 UTC.
- Revision 18: GitOps recovery commit 10f4f4538b88b2fb2bd8139a0b4a773c45a2f73a restored original image and pod template, retaining both analysis gates. Original two pods reused. Argo Rollouts Healthy; Argo CD initially Synced/Degraded, subsequently Synced/Healthy. Exact failed error-rate value and outage duration were not captured.

## Runtime fault mechanism
Application commit ebee8b3ff0e6eadadd93640fd4dd586c542654f4 adds opt-in RUNTIME_FAULT_ENABLED and /tmp/devsecops-runtime-fault marker. /health remains healthy while /predict returns 500 when marker exists and mode is enabled. Tests cover activation, removal and disabled mode. GitOps commit 775ce15b7fd2223bfd7ed745603bcfaaf11d4036 enabled lab mode. Only use in an isolated lab; no public fault endpoint.

## Verification commands
```sh
kubectl argo rollouts get rollout devsecops-api -n devsecops
kubectl get analysisrun -n devsecops
kubectl describe analysisrun devsecops-api-6fbd674996-17-post -n devsecops
kubectl get svc devsecops-api -n devsecops -o jsonpath='{.spec.selector.rollouts-pod-template-hash}'
kubectl exec -n devsecops active-traffic-generator -- curl -i http://devsecops-api:8000/predict
kubectl get application devsecops-api -n argocd
```

## Recovery and production considerations
Argo Rollouts restores traffic to the previous stable ReplicaSet; it does not revert Git. Reconcile desired state by reverting the faulty configuration or deploying a verified fix. Preserve the old ReplicaSet until post-analysis finishes. Verify service selector, application response and Argo CD health independently. Production thresholds should be based on real SLOs, representative traffic, latency, external monitoring and adequate sample size. Restrict exec permissions and remove lab-only fault controls from production builds. No claim of zero downtime or measured MTTR.

## Practical CV evidence
Implemented revision-specific Prometheus pre/post-promotion reliability gates with Argo Rollouts, validated automated candidate rejection and post-cutover rollback through controlled fault injection, and restored GitOps desired state while reusing healthy replicas.
