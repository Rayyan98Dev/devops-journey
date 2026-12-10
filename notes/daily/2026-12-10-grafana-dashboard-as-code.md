# Thu 10 Dec 2026: Prometheus and Grafana basics, dashboard as code

Desktop (fish), kind `lab`. Started with concept rounds (I asked for the basics before more hands-on), then the dashboard. Project 3 repo + CI moved to Friday.

## The whole picture
1. My app writes its numbers as text at `/metrics`.
2. Prometheus fetches that page every 30 s (a scrape) and stores every number with its time.
3. PromQL = how I ask Prometheus questions.
4. Grafana asks Prometheus those questions and draws the answers. It stores no data itself.
5. Alert rules = PromQL questions Prometheus checks every 30 s; bad for the `for:` time → fires → Alertmanager.
6. Kubernetes glue: the operator reads ServiceMonitors and PrometheusRules; Grafana's sidecar reads dashboard ConfigMaps.

## One-line models
| Idea | Model | Implication | In my setup |
|---|---|---|---|
| Scrape | Prometheus is a reader visiting every `/metrics` page every 30 s | `up = 1` only means "the page could be read" | Redis down: `up` 1, `/` 500 |
| Series | one line in the reader's notebook: name + exact labels + values over time | a new label value (new pod) = a new line starting at 0 | 2 pods = 2 series; deleted pod's line stopped |
| Counter + `rate()` | counter = odometer, `rate()` = speedometer | the total alone says little; `[5m]` = how far back to average | Redis CPU 0.006 = 6m |
| Grafana | a TV screen; Prometheus is the channel | Prometheus down = "No data"; Grafana keeps no copy | Mon: Grafana matched my query |
| Panel | one PromQL question + one chart type | building a panel = PromQL I know + a picture | my 3 panels |
| Dashboard | a page of panels saved as one JSON recipe | only in Grafana's database = lost on a new cluster | JSON in my chart |
| Sidecar | a mail sorter picking up ConfigMaps with a sticker | no sticker = the dashboard doesn't exist at all | `grafana_dashboard: "1"` |

## Look-alike tables
**Three "it's fine" signals**
| Signal | Means | Who checks | Redis test |
|---|---|---|---|
| `up = 1` | Prometheus could read `/metrics` | Prometheus | 1 |
| pod Ready | readiness probe passes, gets traffic | kubelet | Ready |
| app works | `/` returns 200 | users | 500 |
- Not Ready but `up = 1`: a **deep** readiness probe that checks Redis fails, but `/metrics` still answers.

**The sticker pattern (I've built all three)**
| I create | Sticker (label) | Who's watching | Result |
|---|---|---|---|
| ServiceMonitor | `release: mon` | operator | Prometheus scrapes my pods |
| PrometheusRule | `release: mon` | operator | my rules on `/alerts` |
| ConfigMap | `grafana_dashboard: "1"` | Grafana sidecar | my dashboard appears |
- A second sidecar looks for `grafana_datasource: "1"`: that's how Grafana got its Prometheus connection without clicks.

## Dashboard as code
1. Sidecar settings (fish: **single** quotes so `$` isn't expanded):
```
kubectl get deploy mon-grafana -n monitoring -o yaml | grep -A1 -E 'name: (LABEL|LABEL_VALUE|NAMESPACE)$'
```
   → `LABEL=grafana_dashboard`, `LABEL_VALUE="1"`, `NAMESPACE=ALL` (any namespace, so no `namespace:` in my template).
2. Built 3 panels in the UI: Requests/s `sum by (path) (rate(visit_counter_requests_total[5m]))`, p95 `histogram_quantile(0.95, sum by (le) (rate(visit_counter_request_duration_seconds_bucket{path="/"}[5m])))`, Restarts `sum by (pod) (kube_pod_container_status_restarts_total{namespace="project1"})`. Exported as JSON ("share externally" off) to `charts/visit-counter/dashboards/visit-counter.json`.
3. `templates/dashboard.yaml`:
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: visit-counter-dashboard
  labels:
    grafana_dashboard: "1"      # a string; a bare 1 is a number
data:
  visit-counter.json: |-
{{ .Files.Get "dashboards/visit-counter.json" | indent 4 }}
```
   - `.Files.Get` reads a file from the chart folder; `indent 4` lines it up under the key.
   - No `namespace:`: `-n` decides, like every other template (one release, one namespace).
4. Checked link by link:
```
kubectl get cm -n project1 -l grafana_dashboard=1            # the ConfigMap with its sticker
kubectl logs -n monitoring deploy/mon-grafana -c grafana-sc-dashboard --tail=20 | grep -i visit
#  → "Writing /tmp/dashboards/visit-counter.json"
```
   then Dashboards → visit-counter.
- With "as code", the **code** is in charge: the UI copy can't remove the ConfigMap (Grafana refuses or the sidecar restores it).

## Reading my dashboard
- Requests/s: no `/` line when nobody visits; shading is **stacked** (top edge = 0.4 + 0.067).
- p95 "No data": no homepage requests in the last 5 min (same as Wed's NaN).
- Restarts 5–6: PC reboots adding up over days. `VisitCounterRestartLoop` counts only the last 10 min, so it's correctly silent.

## Also today
- Alert **clearing** waits only for the next scrape + rule check (~30–60 s), not `for:`.
- `rm -- --description`: `--` ends options, so a name starting with dashes can be removed.
