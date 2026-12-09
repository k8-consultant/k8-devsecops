# Operational runbook — failed progressive deployment

Scope: devsecops-api local lab. Adapt namespace, access, incident severity and escalation policies before production use.

## Detect and triage
Confirm customer-facing symptoms independently. In production declare severity based on actual impact, assign incident commander and communications owner, preserve evidence and pause unrelated releases.

```sh
kubectl exec -n devsecops active-traffic-generator -- curl -i --max-time 10 http://devsecops-api:8000/predict
kubectl argo rollouts get rollout devsecops-api -n devsecops
kubectl get analysisrun -n devsecops
kubectl get application devsecops-api -n argocd
kubectl get svc devsecops-api -n devsecops -o jsonpath='{.spec.selector.rollouts-pod-template-hash}'
kubectl get endpointslice -n devsecops -l kubernetes.io/service-name=devsecops-api
kubectl get pods -n devsecops -L rollouts-pod-template-hash
```

Inspect relevant AnalysisRun with kubectl describe analysisrun NAME -n devsecops (replace NAME). Review logs, scrape targets, candidate hash, query windows and request volume. Do not equate healthy scrape targets with business success.

## Mitigate
If automated rollback is progressing, verify stable selector and endpoints rather than issuing conflicting changes. If a candidate is still active and automatic mitigation has failed, authorised operator may use kubectl argo rollouts abort devsecops-api -n devsecops after checking rollout state and coordinating with incident command. Do not assume abort will undo a completed deployment. Use reviewed GitOps revert or verified fix for durable recovery; avoid blind manual edits under auto-sync. Do not delete historical AnalysisRuns to hide failures.

If stable application still fails, check direct responses, logs, DNS, network, configuration, credentials, database migrations and shared dependencies. A database replica can replicate destructive changes; recovery requires an approved data recovery plan and consideration of data loss. Avoid changing liveness probes to dependency checks that cause restart storms.

## Verify and close
Repeat application tests, check service endpoints, stable replica readiness, rollout health, Argo CD sync/health, and error-rate trend over relevant windows. Confirm Git desired state matches intended stable configuration. Record detection, selector change and first verified successful request separately. Escalate if symptoms persist. Save evidence before events expire.

```sh
kubectl get events -n devsecops --field-selector involvedObject.kind=Rollout,involvedObject.name=devsecops-api --sort-by=.metadata.creationTimestamp -o custom-columns='FIRST:.firstTimestamp,LAST:.lastTimestamp,REASON:.reason,MESSAGE:.message'
```

Complete a blameless postmortem with impact, timeline, root cause, mitigation, evidence limitations and corrective actions. See [lab postmortem](README.md).
