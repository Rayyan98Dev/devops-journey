# Mon 30 Nov 2026: Kubernetes 4 (namespaces, requests/limits) + bootstrap DR test

Week 9, day 1. Desktop (CachyOS, fish), `~/dev/lab/k8s`, kind cluster `lab`.

## One-line models

- **Namespace** = a named folder inside one cluster. Names only need to be unique inside it; `-n` picks the folder.
- **Request** = what the **scheduler** reserves on a node for the pod (placement only).
- **Limit** = the ceiling, enforced by the **kernel** (cgroups) on the node.
- Memory over the limit = **killed** (`OOMKilled`, exit 137). CPU over the limit = **throttled** (slower).
- **Scheduler** = picks the node for a new pod. Nothing else.

## Namespaces

| Per namespace | Cluster-wide |
|---|---|
| Deployments, ReplicaSets, Pods, Services (names), ConfigMaps, Secrets | Nodes, Namespaces themselves, **NodePorts** |

- A fresh kind cluster has 5: `default`, `kube-system`, `kube-public`, `kube-node-lease`, `local-path-storage` (kind's).
- `kubectl apply -f deployment.yaml -n dev` worked with no clash, but the pods sat at `ContainerCreating`: `web-config` and `web-secret` only existed in `default`. Events: `FailedMount ... configmap "web-config" not found`. Fixed by creating both in `dev`.
- `service.yaml` (NodePort 30080) into `dev` → `provided port is already allocated`. Used `kubectl expose deployment web -n dev --port 80` (ClusterIP) instead.
- DNS: from a pod in `dev`, `web` → `web.dev.svc.cluster.local` (10.96.115.221). Another namespace: `web.default.svc.cluster.local` (10.96.42.19). Pattern `<service>.<namespace>.svc.cluster.local`. The NXDOMAIN lines are the search list being tried in order.

## Requests and limits

Added to the container (same column as `image:`):
```yaml
resources:
  requests: {cpu: 50m, memory: 32Mi}
  limits:   {cpu: 100m, memory: 64Mi}
```
- New ReplicaSet (`web-99c6fbb6`): resources are in the pod template, so the hash changes.
- QoS `Burstable` (request < limit).

| QoS class | When | Evicted |
|---|---|---|
| Guaranteed | requests == limits, CPU and memory, every container | last |
| Burstable | something set, but not Guaranteed | middle |
| BestEffort | nothing set (my Deployment before today) | first |

- `--requests=memory=100Gi` alone → refused: a request can't exceed its limit (64Mi). With `--limits=memory=100Gi` too → new pod `Pending`, `FailedScheduling ... 1 Insufficient memory` from `default-scheduler`. The 3 old pods kept running (maxUnavailable 25% of 3 = 0). `rollout undo` back.
- `describe node` → "Allocated resources" = the **sum of what the pods reserved** (requests 1100m CPU / 386Mi = 1% of ~32 GB). Not real usage (`kubectl top` + metrics-server) and not a control-plane limit.
- OOM test: a python pod making 200 MB of bytes with a 64Mi limit → `OOMKilled`, `Exit Code: 137` (128 + SIGKILL 9), killed by the kernel. (The first `dd` version exited 0: it never really filled the memory.)

## Pod states, who is behind them

| STATUS | Meaning | Look at |
|---|---|---|
| `Pending` | no node picked yet | scheduler Events (`FailedScheduling`) |
| `ContainerCreating` | on a node, kubelet still preparing (mounts, image) | kubelet Events (`FailedMount`) |
| `OOMKilled` | kernel killed it over the memory limit | `describe` → `Last State` / exit 137 |

## Desktop steps C and D (Project 2)

- **C, bootstrap DR test:** fresh clone, no state file (gitignored). `terraform init`, then the 4 imports from the README (`set B <bucket>` in fish; empty `$B` gave `identity attribute "bucket" is required`). `plan` → **No changes.** Imports record into state; AWS is untouched. Laptop can now be wiped.
- **D, root plan:** `init` (S3 backend) + `plan` → **6 to add, 0 to change, 0 to destroy.** No apply. OIDC resources have `count = 0`, so they're not in the plan.
- To do: the clone is in `/tmp/step-c`; back up its `terraform.tfstate` outside Git before rebooting.

## Quiz and teach-back results

- ✓: kubelet restarts containers; Scheduler rework; `ENABLE_OIDC` rework; HCL lists; namespaces and NodePort; CPU throttled vs memory killed.
- Still weak: the mask command (`sed -E 's/[0-9]{12}/<account>/g'`, extra slash on the rework), the liveness → restart storm consequence, `Pending` vs `ContainerCreating`, cross-namespace DNS name, QoS rules stated exactly.

## Commands

```
kubectl get ns
kubectl create namespace dev
kubectl apply -f deployment.yaml -n dev
kubectl get svc -A
kubectl expose deployment web -n dev --port 80
kubectl run tmp -n dev --rm -it --restart=Never --image=busybox:1.37 -- sh -c 'nslookup web; nslookup web.default.svc.cluster.local'
kubectl set resources deployment web -n dev --requests=memory=100Gi --limits=memory=100Gi
kubectl describe node lab-control-plane | grep -A 8 "Allocated resources"
kubectl describe pod hog -n dev | grep -A 4 "State:"
```
