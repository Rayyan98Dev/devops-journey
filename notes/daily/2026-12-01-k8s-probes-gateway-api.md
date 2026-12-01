# Tue 1 Dec 2026: Kubernetes 5 (probes, Gateway API)

Week 9, day 2. Desktop (CachyOS, fish), `~/dev/lab/k8s`, kind cluster `lab`, namespace `dev`.

## One-line models

- **Readiness** fails → pod taken **out of the Service** (no restart). Protects users and rollouts.
- **Liveness** fails → kubelet **restarts** the container. Keep it shallow ("is the process stuck?").
- **startupProbe** runs first; liveness and readiness wait until it passes. Budget = `periodSeconds × failureThreshold`.
- **Time to be killed by liveness ≈ periodSeconds × failureThreshold** (defaults 10 × 3 = 30 s).
- **Gateway API** = GatewayClass (which controller) → Gateway (where traffic enters) → HTTPRoute (hostname/path → my Service).

## How a pod goes from `kubectl apply` to serving

| # | Step | Who | What you see | Where it can go wrong |
|---|---|---|---|---|
| 1 | `kubectl apply` sends the YAML | kubectl → **kube-apiserver** | `deployment.apps/web configured` | bad YAML / unknown field (strict decoding) / invalid value (request > limit) → refused, nothing created |
| 2 | Object saved | apiserver → **etcd** | | |
| 3 | Deployment → new ReplicaSet → new Pod objects | **controller-manager** (Deployment + ReplicaSet controllers) | new RS hash in `get rs` | |
| 4 | Pod has no node yet | | `Pending` | |
| 5 | Node chosen using the pod's **requests** | **scheduler** | Event `Scheduled ... to lab-control-plane` | doesn't fit → stays `Pending`, Event `FailedScheduling ... Insufficient memory` |
| 6 | Node prepares the pod: pull image, mount volumes (ConfigMap, Secret) | **kubelet** on that node | `ContainerCreating` | missing ConfigMap/Secret → stuck, Event `FailedMount`; bad image → `ErrImagePull` / `ImagePullBackOff`; missing env key → `CreateContainerConfigError` |
| 7 | Containers created and started | kubelet → **container runtime** (containerd) | `Running`, READY `0/1` | process exits → restart → `CrashLoopBackOff` |
| 8 | startupProbe (if any) until it passes | kubelet | `Running 0/1` | fails past its budget → restart |
| 9 | Readiness passes → pod added to the Service's endpoints | kubelet reports, EndpointSlice controller adds it | `Running 1/1` | readiness fails → `0/1`, out of the Service, no restart |
| 10 | Liveness keeps checking for the pod's whole life | kubelet | RESTARTS stays 0 | fails → restart (RESTARTS +1), repeated → `CrashLoopBackOff` |
| 11 | Rollout continues: Deployment counts the Ready pod, scales the old RS down by one | controller-manager | old pods `Terminating` → `Completed` | new pod never Ready → rollout stalls, old pods keep serving |

Look at **Events** (`kubectl describe pod ... | tail`) for the reason at every step. `From:` tells you which component is talking.

## R1: Break each probe (nginx, `dev`)

| | Broken readiness (`/nope`) | Broken liveness (`/nope`) |
|---|---|---|
| New pods | `Running 0/1`, RESTARTS 0 | `1/1` then restarting every 30 s → `CrashLoopBackOff` at 2m31s |
| Old pods | **kept serving** (maxUnavailable rounds to 0) | **deleted** (new pods went Ready, rollout finished) |
| Rollout | stuck (`ProgressDeadlineExceeded` after 600 s, no auto-rollback) | finished, then outage |
| Event | `Readiness probe failed: ... statuscode: 404` | `Container web failed liveness probe, will be restarted`, `BackOff` |

- maxSurge 25% of 3 → rounds **up** to 1 (max 4 pods). maxUnavailable 25% of 3 → rounds **down** to 0.
- The very first readiness failure was `connection refused`: the probe ran before nginx was listening.
- **Broken readiness = safe. Broken liveness = outage.** That's why deep checks (Redis) belong in readiness only.

## R2: Timing + startupProbe

Fake slow app: `command: ["sh", "-c", "sleep 40; exec nginx -g 'daemon off;'"]`.

**Without a startupProbe** (liveness 10 s × 3):
```
web-768dc6bccf-cqzjf   0/1     Running   0             31s   ← liveness decides to kill (~30 s)
web-768dc6bccf-cqzjf   1/1     Running   0             46s   ← nginx started at 40 s, readiness passed
web-768dc6bccf-cqzjf   0/1     Running   1 (0s ago)    61s   ← SIGKILL after the 30 s grace period
web-768dc6bccf-cqzjf   0/1     Running   2 (0s ago)    2m1s
```
- PID 1 was `sh`, and PID 1 ignores SIGTERM, so the kill waited `terminationGracePeriodSeconds` (30 s). In that gap nginx went Ready, the Deployment counted it, and the rollout replaced the healthy old pods with crash-looping ones.

**With a startupProbe** (period 5 × threshold 12 = 60 s budget):
```
web-57fc9fc876-z9lxc   0/1     Running   0             6s
web-57fc9fc876-z9lxc   1/1     Running   0             45s   ← 0 restarts
```

**Why a startupProbe beats a big `initialDelaySeconds` on liveness** (teach-back answer):
- `initialDelaySeconds` is **one guessed number**. Guess 30 for this app → the restart loop above. Guess 120 to be safe → every new pod's liveness is blind for 2 minutes, even when the app is up after 2 s.
- A startupProbe **ends as soon as the app answers** (here at 45 s, not at 60) and still allows up to 60 s on a slow day. After that, liveness runs with its normal tight 30 s detection.
- So: generous ceiling for starting, fast detection once running. One number can't do both.

Probe settings (defaults): `initialDelaySeconds` 0, `periodSeconds` 10, `timeoutSeconds` 1, `failureThreshold` 3, `successThreshold` 1.

## R3: Ingress in brief, then Gateway API

- **Ingress:** one built-in resource, host/path → Service, needs a controller. ingress-nginx retired March 2026. Anything extra through controller-specific annotations.
- **Gateway API:** not built in. `kubectl get gatewayclass` → `the server doesn't have a resource type`. It's CRDs.

| Resource | Says | Written by |
|---|---|---|
| GatewayClass `eg` | which controller (`gateway.envoyproxy.io/gatewayclass-controller`) | platform / infra team |
| Gateway `web-gw` (dev) | listener: port 80, HTTP | cluster operator |
| HTTPRoute `web` (dev) | `web.lab.local` → Service `web:80` | app team (me) |

Install (Envoy Gateway **v1.10.0**, the release marked "Latest"; the page sorts by date, so check the badge):
```
set EG v1.10.0
curl -fsSLO https://github.com/envoyproxy/gateway/releases/download/$EG/install.yaml
grep -c "kind: CustomResourceDefinition" install.yaml     # 21
grep "image:" install.yaml | sort -u                      # envoyproxy/gateway:v1.10.0
kubectl apply --server-side -f install.yaml               # CRDs too big for client-side apply
kubectl wait --timeout=5m -n envoy-gateway-system deployment/envoy-gateway --for=condition=Available
```
- Gateway `ADDRESS` empty, `PROGRAMMED False`: Envoy's Service is `LoadBalancer`, and kind has no cloud to hand out an IP (`<pending>`). Reached it with port-forward to `localhost:8888`.
- `curl -H "Host: web.lab.local"` → **200** (dev's page). No Host header → **404**: no route matched.

### Cross-namespace route + ReferenceGrant
- HTTPRoute `web-default` in `dev` → Service `web` in `default` → **500**, route status `ResolvedRefs False, RefNotPermitted`. The route matched, but its only backend was refused.
- `ReferenceGrant` **in `default`** (`from: HTTPRoute in dev`, `to: Service`) → **200**. `last-modified: Thu 26 Nov` = default's ConfigMap.
- Why in the target's namespace: the **owner of the target** gives consent. Otherwise anyone who can write a route anywhere could publish any Service to the outside. It's one-way, and it's not pod-to-pod security (that's NetworkPolicy).

| Envoy answer | Meaning |
|---|---|
| 200 | route matched, backend answered |
| 404 | no route matched (hostname/path) |
| 500 | route matched, no usable backend (refused, or no endpoints) |

## Quiz and teach-back results

- ✓: kubelet restarts containers; CPU throttled / memory OOM-killed; startupProbe budget; PID 1 grace period; readiness stops bad rollouts, liveness walks through them; reworks on pod order and lost state.
- Corrected today (see bug journal): mask command `[0-9]` (wrote `[0-1]`); liveness restarts the **app**, not Redis, with no restart limit; pod order (pod first, then node, then containers); `.local` and "any namespace can reach any Service"; QoS is fixed at creation; readiness never restarts; pods don't infect each other; LoadBalancer `<pending>` on kind; Envoy 404 vs 500; ReferenceGrant = target owner's consent; Gateway roles are people (platform / operator / app team); readiness takes the pod out of the **Service**, it doesn't "pull the container away".

## Files in `~/dev/lab/k8s`
`deployment.yaml` (resources + readiness/liveness/startupProbe), `gateway.yaml` (GatewayClass, Gateway, 2 HTTPRoutes), `grant.yaml`, `hog.yaml`, `install.yaml` (Envoy Gateway v1.10.0).
