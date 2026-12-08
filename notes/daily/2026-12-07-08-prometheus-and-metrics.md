# Mon 7 + Tue 8 Dec 2026: OpenSSL fix, kube-prometheus-stack, PromQL, /metrics

Desktop (fish), kind `lab`. Mon started late (09:35) and the unplanned OpenSSL fix took the first hour, so Mon did R1 only and no notes. Tue did Mon's leftovers (quiz, R2, R3) plus R4 (`/metrics`).

## OpenSSL fix (devops-journey, Mon)
- Trivy: **6 HIGH = 2 CVEs × 3 packages** (`libssl3t64`, `openssl`, `openssl-provider-legacy`), all built from one OpenSSL source. CVE-2026-107494 and CVE-2026-124709, both QUIC denial of service (my app doesn't use QUIC, but a fix exists, so my gate says fix it).
- How I chose the fix: check the base image first.
```
docker pull python:3.12-slim
docker run --rm python:3.12-slim dpkg-query -W libssl3t64 openssl   # still 3.5.9
```
  3.5.10 there → just `docker build --pull`. Still 3.5.9 → upgrade in the Dockerfile's **final stage, before `USER appuser`** (appuser can't install):
```
RUN apt-get update \
    && apt-get install -y --only-upgrade zlib1g libzstd1 libssl3t64 openssl openssl-provider-legacy \
    && rm -rf /var/lib/apt/lists/*
```
- **Commit before building**: the tag is the commit's short SHA, so it must point at code that has the fix.
- **`--no-cache` for a security rebuild**: `--pull` refreshes the base, but if the base didn't change Docker reuses the cached `RUN apt-get` layer with the old OpenSSL.
- Branch `fix/openssl-3.5.10` → PR → gate green → merged. Image `1074fc3` is 13 MB bigger: upgraded files are written again in a new layer; the old ones stay underneath.
- Rolled out Tue: `helm upgrade vc ... --set image.tag=1074fc3 --description "OpenSSL 3.5.10"` → revision 3; `kubectl exec ... -- dpkg-query -W libssl3t64` → `3.5.10-1~deb13u1`. `redisHost` now lives in `values.yaml`, not only in `--set`.

## kube-prometheus-stack (Mon R1)
```
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install mon prometheus-community/kube-prometheus-stack -n monitoring --create-namespace --version 94.5.0
```
- **6 pods**, not 46 (46 was the number of charts in the repo).

| Pod | Made by | Job |
|---|---|---|
| prometheus-...-0 | StatefulSet (made by the operator) | scrapes + stores metrics |
| alertmanager-...-0 | StatefulSet (made by the operator) | sends alerts |
| mon-grafana | Deployment | dashboards |
| mon-kube-prometheus-stack-operator | Deployment | turns `Prometheus`/`Alertmanager` objects into StatefulSets |
| mon-kube-state-metrics | Deployment | metrics about Kubernetes objects (restarts, replicas) |
| mon-prometheus-node-exporter | **DaemonSet**, 1 pod (1 node), hostNetwork IP 172.18.0.2 | metrics about the machine |
- 10 new CRDs (`*.monitoring.coreos.com`). Mine this week: **ServiceMonitor** (Wed) and **PrometheusRule** (Wed).
- Grafana isn't reachable through Envoy because **no HTTPRoute exists for it**, not because of namespaces. Use `port-forward`.
- **The chain:** helm install → `Prometheus` object → operator → StatefulSet → controller-manager (makes the Pod) → scheduler → kubelet. Every arrow = "someone watches X and makes Y". Proof: `ownerReferences` on the StatefulSet = `kind: Prometheus`; `helm get manifest mon` has no StatefulSet.

## Scrapes (Tue R2)
- Prometheus **pulls**: every 30 s it does exactly `curl <target>/metrics`, stamps each line with the time, adds `job` + `instance`.
- `/metrics` is **plain text**, not JSON:
```
# HELP go_goroutines Number of goroutines that currently exist.   ← comment: description
# TYPE go_goroutines gauge                                        ← comment: name + type
go_goroutines 8                                                   ← sample: name value
go_gc_duration_seconds{quantile="0.5"} 3.9149e-05                 ← sample: name {labels} value
```
- Labels are optional; when present they're always in `{}` as `key="value"`.
- **Gauge** goes up and down. **Counter** only goes up (0 again after a restart).
- One line = one **time series** (name + exact labels). node-exporter had 1635 `node_` series per scrape: my PC's numbers (kind's node shares my kernel).
- Targets: 18, of which **4 down** on kind (kube-proxy, etcd, scheduler, controller-manager): they listen only on the node's `127.0.0.1`, Prometheus calls from a pod IP → connection refused. A kind default.

## First PromQL (Tue R3)
| Query | What I learnt |
|---|---|
| `up` / `up == 0` | one series per target, 1 or 0. `== 0` is a filter; the value stays 0, so the line lies on the axis |
| `node_memory_MemAvailable_bytes / 1024^3` | free memory in GiB |
| `container_memory_working_set_bytes{namespace="project1", container!=""}` | app pods ~33 MB each, Redis ~9 MB. `container!=""` drops the pod-level total (a cgroup, not a container) and `pause` (not in my spec) |
| `rate(container_cpu_usage_seconds_total{...}[5m])` | CPU seconds per second = **cores**. Redis 0.006 = **6m**, app 0.0004 = 0.4m: the same `m` as `resources.requests` |
| `kube_pod_container_status_restarts_total{namespace="project1"}` | counts restarts **inside one pod**. Deleting a pod makes a new pod = a new series at 0 |
- `rate(x[5m])`: look back 5 min, average increase **per second**. Needed because a counter's raw value only climbs.
- Grafana (`port-forward svc/mon-grafana 3000:80`): Kubernetes / Compute Resources / Namespace (Pods) shows the same numbers; panel → Explore shows its PromQL.

## /metrics in my app (Tue R4, branch `feat/metrics`)
```python
REQUESTS = Counter("visit_counter_requests_total", "HTTP requests", ["path", "status"])
LATENCY  = Histogram("visit_counter_request_duration_seconds", "Request time", ["path"])

@app.before_request
def start_timer():
    g.start = time.perf_counter()

@app.after_request
def record(response):
    REQUESTS.labels(path=request.path, status=response.status_code).inc()
    LATENCY.labels(path=request.path).observe(time.perf_counter() - g.start)
    return response

@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)
```
- The first argument is the **metric name**, the second is the `# HELP` text. The library adds the suffixes: `_total` lines for the counter, `_bucket`, `_count`, `_sum` for the histogram, plus `_created` gauges (when each series started).
- **Histogram = 17 lines per label set**: 15 `_bucket` (default limits 0.005 … 10 + `+Inf`) + `_count` + `_sum`. `le` = "less than or equal". Each `observe(t)` adds 1 to every bucket with limit ≥ t, 1 to `_count`, t to `_sum`. My 88 `/health` probes all landed in `le="0.005"`; average = `_sum / _count` ≈ 0.13 ms.
- Buckets exist so `histogram_quantile()` can say "95 % were faster than X"; an average can't.
- Prometheus does **not** scrape `/metrics` yet: that needs a ServiceMonitor (Wed).
- Build cache: only the builder (`COPY requirements.txt` onward) and the two final `COPY` lines re-ran.

## Rollout that protected me
- Missing `request` import → `NameError` in `record()`, which runs on **every** request → `/health` returned 500 → readiness failed (no traffic) and liveness failed (kubelet restarted the container, `RESTARTS 4`). The two old pods kept serving because maxUnavailable is 0.
- Events read as a story: `connection refused`/`EOF` (starting) → `statuscode: 500` (up but broken) → `Killing ... failed liveness probe`.
- `kubectl logs <pod> --previous` showed the error from the crashed container.

## Telling failures apart
| What curl shows | Meaning |
|---|---|
| nothing at all (`curl -v`: Connection refused) | nothing listening: my port-forward to Envoy was down |
| 404 from Envoy | no route for that hostname, or route not attached (`allowedRoutes`) |
| 500 from Envoy | route found, backend refused (Service in another namespace without a ReferenceGrant) |
- Crossing namespaces: compare the route's namespace with each ref's `namespace:`. No `namespace:` on a ref = same namespace.
