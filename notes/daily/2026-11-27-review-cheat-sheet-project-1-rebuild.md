# Fri 27 Nov 2026: Review day (cheat sheet, healthchecks, Project 1 rebuild)

Week 8 review day. Desktop (fish). Planned: parking lot 09:00–10:45, Project 1 rebuild 10:45–12:15.
Result: cheat sheet done, healthchecks done (on the Project 1 rebuild), Project 1 rebuilt and explained. Parking-lot items 3–4 moved to next week (Wed: manifests + secrets decisions; Mon: kernel check, freeze item).

## Cheat sheet (fill-in from memory)

Made as a Claude doc: "Wall cheat sheet: DevOps mistakes I keep making". Print it.
Right first time: three places, error gates (first time gate 2 was right), directory `r`/`w`/`x`, post-merge cleanup.
Still wrong:
- data vs resource in IAM (said data = permissions, resource = trust). **Data writes the letter, resource posts it.**
- HCL: said "a name" and "single quotes". `actions`/`resources` = a **list**; references have **no** quotes.
- `vars.ENABLE_OIDC`: 3rd different spelling.
- kubectl "the k8s daemon". It's my **client**.
- S in ACES = **Scheduler** (picks the node), not "sets IP addresses".
- Masking: `sed -E 's/[0-9]{12}/<account>/g'` (forgotten).

## Project 1 rebuild from a clean clone (`/tmp/p1-review`, `-p p1-review`)

- Missing in a clone: `.env` and `secrets/api_key.txt` (`app.env` is committed).
- `up` without them: image built, network, volume and Redis created, then `invalid mount config for type "bind": bind source path does not exist: .../secrets/api_key.txt`. The app container was never created, so it couldn't be "unhealthy".
- `-p p1-review` because Compose names the project after the folder (`visit-counter`): without it, `down -v` would delete my real Redis volume.
- README setup steps worked as written. Counts 1 then 2.

## Healthchecks: shallow vs deep

| Test (Redis stopped, 40 s) | Result |
|---|---|
| `docker compose ps` | app still `healthy` |
| `curl -s -m 3 /health` | `Working fine` (never touches Redis) |
| `curl -s -m 3 /` | empty: hung until curl gave up (no Redis client timeout; `-s` hid the error) |

Healthcheck: `interval 10s`, `retries 3`, `timeout 3s`, `start_period 5s`, a Python `urlopen` on `/health`.

**For Tuesday's probes:**

| | Liveness | Readiness |
|---|---|---|
| Fails → | kubelet restarts the container | pod removed from the Service's endpoints |
| Check | shallow | may be deep |
| Deep + Redis down | restart storm, `CrashLoopBackOff` | pods out of the Service, back when Redis returns |

## Explain every file (what it does + a decision to defend)

| File | Decision |
|---|---|
| `.dockerignore` | `__pycache__/`, `*.pyc`, `.env`. Missing `secrets/`: safe only because the Dockerfile copies `app.py` by name |
| `app.env` | committed because it holds nothing secret; `environment:` overrides it, `.env` fills `${...}` |
| `app.py` | Flask counter in Redis, `/health` separate; the key is read from a **file** (env vars show in `docker inspect`, `/proc/<pid>/environ`, child processes, crash pages) |
| `compose.yaml` | `127.0.0.1` port (only this machine), `read_only` (no tampering with the container's files), `tmpfs noexec` (scratch space can't run anything); also `cap_drop: ALL`, `no-new-privileges`, `init`, limits |
| `Dockerfile` | multi-stage (small, no build tools), uid **10001** (matches no real host user), exec-form `CMD` (gets `SIGTERM`, stops in 0.2 s) |
| `requirements.txt` | `flask` and `redis` **unpinned**: a rebuild can pull different versions. Pin (Weeks 11–12) |
| `test_app.py` | tests `/health` (200 + `Working fine`) with Flask's test client. Fails → CI job red → `build-image` skipped → nothing pushed, PR blocked. Doesn't test the counter (would need `fakeredis`) |
| `README.md` | worked from a clean clone again |

## Tuesday change

ingress-nginx was retired in March 2026 (the Ingress API still exists). Tuesday: probes, then Ingress in brief and **Gateway API** (GatewayClass → Gateway → HTTPRoute) with Envoy Gateway on kind.

## Parking lot

Re-sorted into Week 9 days / Weeks 11–12 polish (Project 1, Project 2) / concepts / January / "Probably drop" (confirm Fri 4 Dec). Answered today: shallow vs deep, `/health` not counting, `plan -out`, `aws_iam_policy_document`, cheat sheet. New: pin requirements, `secrets/` in `.dockerignore`, `fakeredis` test.
