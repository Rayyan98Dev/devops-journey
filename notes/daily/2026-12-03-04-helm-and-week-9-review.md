# Thu 3 + Fri 4 Dec 2026: Helm, and the Week 9 review day

Desktop (fish), kind `lab`. Thu was cut short by the heat (Helm R1 only); Fri finished Helm R2, then drills, the Compose → Kubernetes exercise, the parking lot, and Week 10 planning.

## Helm in one-liners
- **Chart** = templates + `values.yaml`. **Release** = one install of a chart. **Revision** = each install/upgrade/rollback of a release.
- `helm template` fills the templates with values **on my machine** and prints plain YAML. Nothing reaches the cluster. `install` / `upgrade` send that YAML to the API server.
- Release records live in **Secrets in the release's namespace**: `sh.helm.release.v1.<release>.v<revision>`. `helm uninstall` deletes them.
- `helm rollback demo 1` makes a **new** revision (3, "Rollback to 1") with revision 1's settings. History never rewinds: like `git revert`, not `git reset`.
- I'm on **Helm 4** (v4.3.0); everything today works as in Helm 3.

## R1: podinfo (public chart)
```
helm repo add podinfo https://stefanprodan.github.io/podinfo
helm search repo podinfo                          # 6.17.0
helm template demo podinfo/podinfo --version 6.17.0 -n helm-demo | grep "^kind:"
helm install demo podinfo/podinfo --version 6.17.0 -n helm-demo --create-namespace
helm upgrade demo podinfo/podinfo --version 6.17.0 -n helm-demo --set replicaCount=3
helm rollback demo 1 -n helm-demo
helm history demo -n helm-demo                    # 1 superseded, 2 superseded, 3 deployed "Rollback to 1"
```
- The 3 `kind: Pod` in `template` output are the chart's **test hooks** (`helm.sh/hook: test`): they run only with `helm test`, not on install.
- `--version X` (not a real version) didn't error. Open question (parking lot).

## R2: my own chart (`~/dev/lab/k8s/charts/visit-counter`)
```
visit-counter/
  Chart.yaml        apiVersion v2, version 0.1.0, appVersion "5ee38fd"
  values.yaml       replicaCount, image.repository/tag, redisHost, hostname, gateway.name/namespace
  templates/
    configmap.yaml  REDIS_HOST: {{ .Values.redisHost | quote }}
    app.yaml        Deployment (replicas, image from values, checksum/config annotation) + Service
    route.yaml      HTTPRoute (hostname + parentRef from values)
```
- No `namespace:` in templates: `-n` decides.
- `checksum/config: {{ include (print $.Template.BasePath "/configmap.yaml") . | sha256sum }}` in the **pod template's** annotations: a ConfigMap change changes the hash, the pod template changes, so you get a rollout. Without it the ConfigMap updates but pods keep the old env until `rollout restart`.
- `helm install` over the hand-made objects failed: `invalid ownership metadata ... missing key "app.kubernetes.io/managed-by": must be set to "Helm"`. Helm won't take over objects it didn't create. I deleted them and installed (short downtime; first `curl` empty). No-downtime way: add those label/annotations so Helm adopts them.
- `helm upgrade vc visit-counter -n project1 --set redisHost=redis.project1.svc.cluster.local --description "Redis by full DNS name"` → new ReplicaSet `9b6d454b4`, history shows the description (Helm's version of CHANGE-CAUSE). Count went on: 126 → 127.
- Redis + the Secret stay outside the chart (they hold data / the key).

## Drills (Fri), with my own lines
**Drill 1: Envoy 404 / 500 and the two arrows**
- `Host: nope.lab.local` → 404. Deleting `grant.yaml` → `default.lab.local` gave 500. Removing `project1` from the Gateway's `allowedRoutes` → `NotAllowedByListeners`, 404.
- *My lines:* 404 = no route for that hostname. 500 = route found, but its backend (a Service in another namespace) was refused; Envoy answered, nginx never saw it. **The Gateway is the bouncer** (`allowedRoutes`: which namespaces' routes may attach). **The ReferenceGrant is for using Services from other namespaces**: a permission slip kept in the Service's namespace.

| | Route in | Gateway in | Service in | What crossed | Fix |
|---|---|---|---|---|---|
| Tue 1 Dec | dev | dev | **default** | route → Service | ReferenceGrant in `default` |
| Wed 2 Dec | **project1** | **dev** | project1 | route → Gateway | `allowedRoutes` on the Gateway |

**Drill 2: a PVC with no pod**: `Pending`, then `Bound` the moment a pod used it.
- *My line:* a PVC is pending until the scheduler picks a node for the pod, because the disk is made on that node.

**Drill 3: who am I, who is PID 1**
- visit-counter: `uid=10001(appuser)`, PID 1 = `/pause`. dev nginx: `uid=0(root)` (nothing sets `runAsUser`), PID 1 = `nginx: master process`.
- *My lines:* `runAsUser` decides the uid; root is 0. PID 1 is the first process in the container and ignores signals it has no handler for. The slow-delete fix was `shareProcessNamespace` (pause becomes PID 1).
- Same 31 s seen 3 times: python (Wed), `sleep 300` in busybox (drill 2 cleanup). nginx is PID 1 too but handles SIGTERM itself, so it's fast.

**Drill 4: actors from events** (`kubectl rollout restart deployment web -n dev`, then `kubectl get events -n dev --sort-by=.lastTimestamp`)

| REASON | Written by |
|---|---|
| `ScalingReplicaSet` | controller-manager (Deployment controller) |
| `SuccessfulCreate` / `SuccessfulDelete` | controller-manager (ReplicaSet controller) |
| `Scheduled` | scheduler |
| `Pulled`, `Created`, `Started`, `Killing` | kubelet (asks containerd) |
- *My chain:* apply → API server → controller-manager → scheduler (Pending) → kubelet (ContainerCreating) → kubelet/container runtime → readiness → 1/1.
- The rolling update rhythm: +1 new, −1 old every ~6 s (maxSurge 1, maxUnavailable 0).

## Compose → Kubernetes (open book, `kubectl explain`)
Lesson: compose.yaml says **what** is needed; `kubectl explain pod.spec...` finds **what Kubernetes calls it**.

| Compose | Kubernetes (where) | My slip |
|---|---|---|
| `user: redis` | `runAsUser: 999` + `runAsNonRoot: true` (securityContext) | named a user, not a field |
| `read_only: true` | `readOnlyRootFilesystem: true` (container securityContext) | capital S |
| `cap_drop: [ALL]` | `capabilities: drop: ["ALL"]` | missing `drop:` |
| `no-new-privileges` | `allowPrivilegeEscalation: false` | ✓ |
| `mem_limit: 256m` | `resources.limits.memory: 256Mi` | **`256m` in Kubernetes = 0.256 bytes** |
| `tmpfs: /tmp` | `volumes: emptyDir: {medium: Memory}` + `volumeMounts: mountPath: /tmp` | only half |
| `redis-data:/data` | PVC + `volumes: persistentVolumeClaim: {claimName}` + `volumeMounts: /data` | only half |
| `secrets: api_key` | `volumes: secret: {secretName}` + `volumeMounts: /run/secrets` | only half |
| `env_file` / `environment` | `envFrom: - configMapRef: name:` | typo `envForm` |
| `healthcheck` | `readinessProbe`/`livenessProbe` (`httpGet` or `exec` without `"CMD"`); interval → `periodSeconds`, retries → `failureThreshold`, timeout → `timeoutSeconds`, start_period → `startupProbe` | kept Docker's `"CMD"` |
| `init: true` | `shareProcessNamespace: true` | ✓ |
| `depends_on: service_healthy` | no field: the app copes (readiness, retries) or an initContainer waits | ✓ |
| `ports:` | Service (inside) + HTTPRoute (outside) | didn't name them |

**Volumes always have two halves:** `volumes:` on the pod = **what** it is; `volumeMounts:` on the container = **where** it appears.

## Week 10 (in ClickUp, quiz 08:00, main 08:10–11:30, wrap-up 11:30–12:00)
Mon kube-prometheus-stack + PromQL · Tue `/metrics` + ServiceMonitor · Wed Grafana dashboard + alerts · Thu Project 3 repo + CI, decide CD, plan Week 11 · Fri 09:00–12:30 review + Project 3 README.
