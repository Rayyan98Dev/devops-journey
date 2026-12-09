# Wed 9 Dec 2026: ServiceMonitor, PromQL on my own metrics, alert rules

Desktop (fish), kind `lab`. Three blocks (9:00–10:30, 11:00–12:00, 12:30–14:00). The Grafana dashboard moved to Thursday.

## Words of the week
| Word | Meaning | Where I saw it |
|---|---|---|
| target | one `/metrics` address Prometheus reads | `10.244.0.3:8000/metrics` |
| scrape | Prometheus fetching that page (every 30 s) | "Last scrape 2.14s ago" |
| label | a `key="value"` tag | `pod="..."`, `path="/"` |
| series | metric name + exact labels = one row with values over time | one row per pod |
| counter / gauge | only goes up / goes up and down | `..._requests_total` / `go_goroutines` |
| `rate()` | per-second growth of a counter, averaged over the window | CPU 0.006 = 6m |
| bucket | histogram line counting requests ≤ a limit (`le`) | `le="0.005"` |
| ServiceMonitor | "scrape the pods behind this Service" | R1 |
| alert rule | PromQL + `for:`; inactive → pending → firing | R3 |
| PrometheusRule | CRD holding alert rules; the operator loads it | R3 |

## R1: ServiceMonitor (`templates/servicemonitor.yaml`)
```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: visit-counter
  labels:
    release: mon              # Prometheus's serviceMonitorSelector wants this
spec:
  selector:
    matchLabels:
      app: visit-counter      # a label in the SERVICE's metadata.labels
  endpoints:
  - port: http                # the Service port's NAME
    path: /metrics
    interval: 30s
```
and in the Service:
```yaml
metadata:
  labels:
    app: visit-counter        # what the ServiceMonitor reads
spec:
  selector:
    app: visit-counter        # what picks the pods
  ports:
  - name: http
    port: 80
    targetPort: 8000
```
- Result: `serviceMonitor/project1/visit-counter/0`, 2/2 up. The endpoints are **pod IPs** (`10.244.0.3:8000`): the Service is only used to *find* the pods. Prometheus added `namespace`, `pod`, `service`, `job` labels itself.
- `--reuse-values` on upgrades keeps my `image.tag` (otherwise it falls back to `values.yaml`).

## R2: PromQL on my own metrics
| Query | Result / lesson |
|---|---|
| `visit_counter_requests_total{path="/"}` | 2 series, one per pod (25 + 25 from 50 requests) |
| `sum by (path) (rate(visit_counter_requests_total[5m]))` | `sum by` keeps only `path`, adds the pods. `/health` 0.4/s = 2 pods × 2 probes / 10 s; `/metrics` 0.067/s = 2 pods / 30 s |
| same, right after a burst | 0 if the traffic is older than 5 min: `rate` only sees the window |
| `histogram_quantile(0.95, sum by (le) (rate(..._bucket{path="/"}[5m])))` | NaN with no traffic (0/0); 4.75 ms with traffic = 0.95 × 0.005: everything in the first bucket, so it's an estimate |
- Graph lesson: the y-axis zooms in. My "spike" was 0.009 ms.
- Deleted a pod: its series disappeared with its count; the new pod's series started at 0 (101 after a minute).
- Traffic loop (fish): `while true; curl -s -H "Host: counter.lab.local" http://localhost:8888/ >/dev/null; sleep 0.5; end`

## `/metrics` off the public route
```yaml
  rules:
    - matches:
        - path:
            type: Exact
            value: /
        - path:
            type: Exact
            value: /health
      backendRefs:              # no dash: same rule as matches
        - name: visit-counter
          port: 80
```
- `/metrics` from outside → **404** (no rule matches = "no route", not a refusal). `/` → 200. Prometheus unaffected (scrapes pod IPs).
- Several `matches` in one rule = OR.

## R3: alert rules (`templates/prometheusrule.yaml`, label `release: mon`)
| Alert | expr | for |
|---|---|---|
| RedisDown | `kube_deployment_status_replicas_available{namespace="project1", deployment="redis"} == 0` | 1m |
| VisitCounterDown | `absent(up{job="visit-counter"} == 1)` | 1m |
| VisitCounterRestartLoop | `increase(kube_pod_container_status_restarts_total{namespace="project1"}[10m]) > 2` | 0m |
- `> 2`: a crash loop backs off 10 s, 20 s, 40 s, 80 s… so about 4–5 restarts in 10 min; a PC reboot adds only 1. (`failureThreshold: 3` is failed **probes** per restart, a different count.)
- Broke Redis (`kubectl scale deploy redis -n project1 --replicas=0`):
  - `/` → **500 from my app** (Redis call fails); `/health` → 200 (shallow); `up{job="visit-counter"}` stayed **1**. So `VisitCounterDown` stayed quiet; only `RedisDown` caught it.
  - `RedisDown` came from **kube-state-metrics** data (a dead Redis can't report itself): pending at once, firing after `for: 1m` (+ up to 30 s scrape + 30 s evaluation).
  - `sum by (status) (rate(visit_counter_requests_total{path="/"}[1m]))`: `200` → 0, `500` → 0.1/s. Basis for an error-rate alert (Thu).
- Restored with `--replicas=1`; the count carried on (PVC). The alert cleared without waiting a minute: `for:` only delays **firing**.
- Already firing in the stack: TargetDown + etcd/controller-manager/scheduler/kube-proxy (kind's 127.0.0.1 targets), and **Watchdog**, which always fires on purpose (heartbeat: if it stops, alerting is broken).
