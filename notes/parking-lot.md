# Parking lot

One line per tangent. Sorted on Fri 27 Nov by when it comes up. Friday review days: work the top of "Weeks 11–12 polish" and confirm the "Probably drop" list.

## Open

### Week 9: Wed 2 Dec (Project 1 on kind)

- Probes for Project 1 on kind (1 Dec): liveness on `/health` (shallow, never Redis); readiness may be deep, but `app.py` has no such endpoint yet. Add a `/ready` that pings Redis, or use `/health` for both for now? Decide in the first 10 minutes. Add a startupProbe only if the app is slow to start.
- Reach Project 1 through the Gateway (1 Dec): Envoy Gateway v1.10.0 and Gateway `web-gw` (namespace `dev`) are installed on `lab`. An HTTPRoute for the Flask Service would replace NodePort/port-forward to the app itself.
- Where do Kubernetes manifests live? (24 Nov) `pod.yaml` is in `~/dev/lab/k8s`. Decide before Project 3: a folder in `devops-journey`, or the Project 3 repo. (25 Nov) On the desktop: `~/Dev/lab/k8s/pod.yaml` and `deployment.yaml`.
- Secrets in Git (26 Nov): a Secret's YAML is only base64, so it never goes in Git. What do teams use instead: SOPS, Sealed Secrets, or External Secrets pulling from AWS Secrets Manager? Pick one for Project 3.
- Redis client timeout (29 Oct): `redis.Redis(..., socket_connect_timeout=2)` so a wrong host fails in 2 seconds instead of retrying slowly. (27 Nov) Now a real reason: with Redis stopped, `curl /` hung until curl gave up after 3 s while `/health` said "Working fine".
- `.env.example` (29 Oct): commit one with the same keys and safe values, so a fresh clone works while the real `.env` stays ignored. (17 Nov) The README now tells a stranger to create `.env` and `secrets/api_key.txt` by hand; example files would replace those steps.
- `sec()` (29 Oct): rename to `load_api_key`. It only runs under `if __name__ == "__main__"`, so a production server (Week 5) would skip it and never load the key.
- Redis password (29 Oct): `requirepass` from a Compose secret, and a healthcheck that uses it (needs `CMD-SHELL`). Skipped as the stretch goal.
- Secret file permissions (29 Oct): `chmod 600` on the host vs the container user (uid 10001) reading it. See Kubernetes secrets in Week 8.
- `start_interval` (30 Oct): check the Compose docs for a faster check rate during `start_period`, so a slow starter goes healthy sooner. Then add a README to `pg-health` and decide whether it stays in `projects/` or moves to `docker-labs`.
- `${REDIS_HOST:-redis}` (17 Nov): a default inside `compose.yaml`, so `.env` is optional for that line. `app.py`'s `.get("REDIS_HOST", "redis")` does not fall back when the variable is set but empty.

### Week 9: Thu 3 Dec (Helm)

- Envoy Gateway by Helm vs `install.yaml` (1 Dec): I installed with `kubectl apply --server-side -f install.yaml` (v1.10.0). The docs' main path is the Helm chart `oci://docker.io/envoyproxy/gateway-helm`. What does Helm add (upgrades, `helm uninstall`, values)? Compare with `helm template`.
- `CHANGE-CAUSE` in `rollout history` (26 Nov): set the annotation `kubernetes.io/change-cause` under the Deployment's `metadata.annotations` in the YAML, so each revision says why.
- Roll out on ConfigMap changes (26 Nov): a hash of the ConfigMap in the pod template's annotations makes every config change a rollout (Helm's `checksum/config`). Week 9 Helm.
- Undo vs Git (26 Nov): after `rollout undo` the file still has the bad change. In a real team, is the fix a `git revert` + apply instead of `undo`? (30 Nov) `rollout undo` now warns that it doesn't update the `last-applied-configuration` annotation, so a later `kubectl apply` may behave unexpectedly: another reason to fix the file and apply.

### Week 9: Fri 4 Dec (review day, first slot; moved from Mon 30 Nov)

- README import commands (30 Nov): they use bash `B=...`, which fails in fish, and an unset `$B` gives `identity attribute "bucket" is required`. Say the block is bash (or add the fish `set B ...` line). Small PR with the Weeks 11–12 Project 2 polish if not before.
- Kernel check in `desktop-setup.sh` (25 Nov): stop with "reboot first" when `/usr/lib/modules/$(uname -r)` doesn't exist (the Docker iptables bug from 24 Nov).
- Desktop freezes (24 Nov): froze then powered off twice, both right after Brave started automatically. The log stops about 1 s after Brave starts, with no error. Ruled out: NVIDIA driver, CPU cooling (<60 °C), GPU under glmark2 (64 °C), file handles. If it happens again: `brave --disable-gpu`, check the PCIe power cables, XMP off + memtest, PSU; check `pacman -Qs brave` for a bad install. (26 Nov) No freezes since the XMP change; close it on Friday if it stays that way.
- Odd directory modes in `lab` (25 Nov): on the desktop, `lab` was `rw-r--r--` and `lab/terraform` was `--x--x--x` (fixed with `chmod -R u+rwX,go+rX,go-w`). Run `ls -ld ~/dev/lab ~/dev/lab/terraform` on the laptop: same modes = old `chmod` experiments, not the USB. Also: the `.sh` files have no `x` (I run them with `bash`); add `u+x` only to the ones I run as `./script`. (30 Nov) Do it before the laptop is wiped (step C passed, so the wipe is now allowed).
- Which pods does a scale-down remove? (25 Nov) Going from 5 to 3 removed the two newest pods. Read the ReplicaSet docs for the order it picks in.
- Can a ReplicaSet adopt a pod it didn't create? (25 Nov) My un-labelled pod was released. If a bare pod got **both** labels (`app=web` and the right `pod-template-hash`), would the ReplicaSet adopt it and delete one of its own? Try it once.

### Weeks 11–12 polish: Project 1 and CI

- Compose variables, hands-on (17 Nov): put the same variable in the shell, `.env`, `app.env` and `environment:` one at a time, predict which value reaches the container, then check with `docker compose config` and `docker compose exec app env`.
- README sections 5 and 6 (17 Nov): security decisions (read-only, tmpfs `noexec`, `cap_drop: ALL`, `no-new-privileges`, memory and pid limits, healthchecks, `init`, port on `127.0.0.1`, Compose secret, commit-SHA tag, Trivy gate, SHA-pinned action, protected `main`) and what I learned. A second small PR.
- Friendlier 404 page in Flask (28 Oct): `@app.errorhandler(404)` can return a custom page, but it must still send status 404 so checks and clients see the real error.
- Make a step run even after a failure (2 Nov): `if: always()`, and what `continue-on-error: true` does.
- Cache pip in the workflow (2 Nov): `setup-python` has a `cache: pip` option, so the install step is faster.
- Better names (2 Nov): rename `simple-job` and `devops-journey-workflow` to what they do, and clean the `ls` and Python-version steps out of the workflow once I don't need them.
- Test on more than one Python (2 Nov): a matrix, for example 3.12 and 3.14.
- Renaming the job (3 Nov): when I give `simple-job` a better name, the ruleset must change in the same PR, or `main` gets stuck waiting for a check that never reports.
- Other ruleset options (3 Nov): "require branches to be up to date before merging", requiring approvals (pointless alone), and "require linear history". What does each change, and which would a team turn on?
- Merge button choices (3 Nov): merge commit vs squash vs rebase. How do they change the history `git log --graph` shows?
- `paths:` filter for a workflow (3 Nov): run CI only when code changes, not for a notes-only PR. But a skipped required check can block the merge, so check how GitHub treats it. (5 Nov: now there's a reason, since every notes PR that merges to `main` rebuilds and pushes an image.)
- Does a skipped required check count as passing? (5 Nov) When `simple-job` fails, `build-image` is skipped. The PR is blocked by `simple-job` anyway, but test what GitHub does with a skipped required check on its own.
- Build cache for the image (5 Nov): each runner starts empty, so pip reinstalls every time (about 40 s). Look at `cache-from` and `cache-to` with `type=gha` on the build action.
- Link the package to the repo (5 Nov): I used **Manage Actions access**. The other ways are the **Connect Repository** button and `LABEL org.opencontainers.image.source` in the Dockerfile. What does each one change?
- Pin actions by commit SHA (5 Nov): a tag like `@v7` can be moved by whoever owns the action. Pinning to a full SHA is safer. Look at what that does to updates.
- Where did `COPY --from=builder /install /usr` land? (5 Nov) I expected Python not to find the packages there (`/usr/local` is where Python looks), but I fixed it before testing. Rebuild with `/usr` and read `sys.path` to see.
- Update the Trivy version CI runs (14 Nov): the action pins Trivy 0.70.0 and 0.76.2 exists. How do I bump it (a newer action release, or the action's version input), how do I verify the new release, and why not just chase "newest" after the March attack? (18 Nov) Project 2's CI also ran 0.70.0, and the scan said a CloudFront rule was skipped, so the old version misses checks too.
- `.trivyignore` (14 Nov): the file format, and when ignoring a CVE is acceptable. Rule: the CVE ID, a written reason and a review date.
- Weekly scheduled scan of the published image (14 Nov): a `schedule:` trigger, so a new CVE shows up without waiting for a PR.
- Dockerfile layer order for the cache (14 Nov): move the `apt-get install --only-upgrade zlib1g` line above `COPY app.py .` so it isn't rerun on every code change. Also: is a more reproducible way to patch the base image better than upgrading on build day?
- Pin `requirements.txt` (27 Nov): it lists `flask` and `redis` with no versions, so a rebuild can quietly pull different ones. Pin from the built image (`pip freeze`) and update on purpose.
- `secrets/` in `.dockerignore` (27 Nov): only `__pycache__/`, `*.pyc` and `.env` are ignored. Safe today because the Dockerfile copies `app.py` by name; one `COPY . .` would put the API key in the image.
- Test the counter in CI (27 Nov): `test_app.py` only checks `/health`. A fake Redis (`fakeredis`) would let CI test `/` too.

### Weeks 11–12 polish: Project 2

- `profile = "lab"` in the backend block (18 Nov): it ties the code to my laptop's profile name. Use `AWS_PROFILE=lab` or `-backend-config` instead. (20 Nov) Now also in the `provider` block; change both together. (21 Nov) Also blocks OIDC: on a runner `init` fails with "failed to get shared config profile, lab".
- `prevent_destroy` on the state bucket (18 Nov): a `lifecycle` setting that makes any plan to delete it fail. Worth it, and how does it fit the Saturday `destroy` rehearsal? (23 Nov) Stronger reason now: a bootstrap `destroy` today would remove versioning and the public-access block first, then fail on the bucket with `BucketNotEmpty`. Add it in a small PR.
- Narrower Trivy ignore (18 Nov): `AWS-0132` in `.trivyignore` skips that rule for the whole repo, so a future bucket is skipped silently. A `.trivyignore.yaml` can limit it to one path.
- `moved` blocks (19 Nov): rename a resource label without destroy + create. Try one on a throwaway resource.
- Link `aws-serverless-visit-counter` from `devops-journey/projects/README.md` (18 Nov).
- One name for the function (19 Nov): put `visit-counter` in a `local` used by both the function and the log group, so a typo can't split them.
- `lambda:InvokedViaFunctionUrl` (19 Nov): the condition behind `invoked_via_function_url = true`. Read the policy Terraform creates (`aws lambda get-policy`) after the apply.
- Logging from my own code (20 Nov): the log group only has Lambda's `START`/`END`/`REPORT` lines. Add a `print()` or `logging` line per request and see it in `aws logs tail`.
- Project 2 README wording (24 Nov): it says the plan goes into the PR, but it was pasted only once. Fix the line to match what happened, and paste full masked plans (collapsible block) from the next Terraform PR on.
- Narrow the CI role's read permissions (23 Nov): replace `ReadOnlyAccess` with only what `plan` needs for DynamoDB, Lambda, IAM, logs and the state key. How do I find that list (the error messages from a too-narrow role, or IAM Access Analyzer policy generation)?
- Trivy on the laptop (20 Nov): not installed (`command not found`). Run it through Docker with a pinned, verified image to see the MEDIUM/LOW findings CI filters out, then sort them: fix, ignore with a reason, or park.
- Which credentials did the provider use with no provider block? (20 Nov) It got the `lab` role but the `default` profile's region. Plain `aws sts get-caller-identity` (default profile) now fails with `signin:CreateOAuth2Token`. Is `default` pointing at my brother's account too? Fix or remove that profile.
- Lambda memory (20 Nov): `Max Memory Used: 90 MB` of 128. Watch it if the handler grows.
- `aws login` with Terraform (12 Nov): it worked directly with provider v6.73.0 and no fallback command. Record the version if it ever stops working. (17 Nov) Worked again with `profile = "lab"` on v6.73.0.

### Weeks 11–12 or January: concepts to revisit

- LoadBalancer on kind (1 Dec): the Gateway's Envoy Service stays `<pending>` (no cloud), so the Gateway shows `PROGRAMMED False`. Try `cloud-provider-kind` (or MetalLB) once, pinned and verified, to get a real address instead of port-forward.
- Stalled rollouts in CI (1 Dec): a broken readiness probe leaves a rollout stuck forever (`ProgressDeadlineExceeded` after 600 s, no auto-rollback). In a pipeline, `kubectl rollout status --timeout=...` fails the job; then who rolls back? Project 3.
- HTTPS on the Gateway (1 Dec): an HTTPS listener with a TLS Secret, and cert-manager to issue it. Project 3 or later.
- Verifying `install.yaml` (1 Dec): I checked the version, CRD count and image tags, but not a checksum or signature. Does Envoy Gateway publish one? Part of the "signed releases" item above.
- Envoy Gateway's own CRDs (1 Dec): `ClientTrafficPolicy`, `BackendTrafficPolicy`, `SecurityPolicy` (rate limits, timeouts, auth). This is where the old ingress-nginx annotations went. Look at one, e.g. a rate limit.
- Real usage vs reserved (30 Nov): "Allocated resources" is what pods *reserved*. `kubectl top pods` / `top nodes` shows real usage but needs metrics-server. Week 10 (Prometheus) may cover it; else install metrics-server on kind (needs `--kubelet-insecure-tls`, check the docs).
- CPU throttling, hands-on (30 Nov): I only saw the memory side (OOMKilled). Run a CPU-busy pod with `limits.cpu: 100m` and watch it stay at 0.1 core instead of dying.
- Per-namespace guard rails (30 Nov): `ResourceQuota` (a total cap for a namespace) and `LimitRange` (default requests/limits for pods that set none, so nothing is BestEffort by accident). CKA material.
- Default namespace for kubectl (30 Nov): `kubectl config set-context --current --namespace dev` so I stop typing `-n dev`. Risk: forgetting which one I'm in; check with `kubectl config view --minify | grep namespace`.
- QoS and eviction order (30 Nov): when a node runs short of memory, BestEffort pods go first, then Burstable over their requests, Guaranteed last. Read the "node-pressure eviction" docs page.

- Why does `local_file` plan a *create* (not an update) after I edit the file by hand? (11 Nov) Its `id` is the SHA1 of the content; check the provider docs.
- Variable `validation` blocks (12 Nov): reject a bad value before the plan.
- `*.auto.tfvars` and `-var-file` (12 Nov): when to use each instead of `terraform.tfvars`.
- `terraform providers lock` (12 Nov): lock hashes for other platforms, so CI on a different OS accepts the same lock file.
- Roles and assuming a role (12 Nov): how a person or service takes on a role temporarily, and what `sts:AssumeRole` does.
- Signed releases (24 Nov): a `.sha256` file from the same server only catches corruption or tampering on the way; a compromised release would ship a matching checksum. How do signatures (e.g. cosign, which Kubernetes uses) close that gap, and how do I verify one?
- Limiting *who* can reach a published port (not just which address): Docker's rules skip the firewalld zones, so look at the `DOCKER-USER` chain, binding to a VPN address, and nginx `allow`/`deny`.
- Safe remote access: SSH from a library, or Jellyfin from another house, without opening ports to everyone. Look at a private VPN (WireGuard or Tailscale), SSH keys only (no passwords, no root login), and a reverse proxy with HTTPS and a login.
- After Week 4: "build your own container" from the `build-your-own-x` repo (Docker section), to see what containers really are underneath.

### January and later

- January CKA prep: use Class Central to pick one free Kubernetes course (for example a Linux Foundation intro).
- Account Access / `settings.aws.com` (16 Nov): how are other people invited to a new-style account, and what identity do they get?
- What changes at upgrade (16 Nov): reportedly a root user appears. What else changes (billing, IAM console sign-in)? Never click Upgrade; read only.
- Keep or delete IAM user `learning` (16 Nov): it has AdministratorAccess but no credentials and can't sign in to the console in this account type.
- Free Tier usage (17 Nov): watch Lambda and DynamoDB against their limits with the Billing console's Free Tier page or the `GetFreeTierUsage` API.
- What happens on 16 May 2027 (17 Nov): the Free plan ends, with 90 days to upgrade before the account closes. Where does Project 2 live afterwards (my own account)? (19 Nov) The URL is public, so on a Paid plan abuse could cost real money: destroy it or add a budget alarm before May.
- Song metadata service (17 Nov): after Project 2. The phone detects new songs and sends names to a Lambda, which looks up metadata (for example MusicBrainz; check its rate limits) and stores it in DynamoDB. The phone does the tagging. No audio uploads.
- boto3 basics (19 Nov): the handler was given, not written by me. Learn `boto3.resource` vs `boto3.client`, what `update_item` and `UpdateExpression` (`ADD`, `SET`) do, and `ReturnValues`. Why did the zip need no `requirements.txt`? (The Python runtime already includes boto3; check which version.)
- boto3 handles (23 Nov): `boto3.resource(...).Table(...)` creates nothing; what other boto3 calls are "just a handle" vs real API calls? Part of boto3 basics above.
- Writing JSON safely: write to a temporary file, then rename, so a crash can't leave a half-written original. Why not append (`a`) to JSON?
- `requests` in more depth: headers, authentication, POST, retries, paging. Building my own API is a separate topic for later.
- Setting permissions from Python: `os.chmod(path, 0o755)`. Why the `0o` prefix? (Plain `755` would be read as decimal.) Try it on `hello.sh`.
- Getting better at reading technical docs: the `requests` reference page was hard to use. Reference docs say what exists, tutorials say how to use it. Find good sources for each, and test any answer by experiment.
- `push.autoSetupRemote` (3 Nov): a Git setting that makes plain `git push` create and link a new branch, so no `-u` is needed. Is it worth it, or is `-u` a better habit while I learn?

### Probably drop (confirm on Fri 4 Dec)

- `git.autofetch` in VSCodium: is it on, and what does it change? (It updates `origin/main` in the background, but doesn't fix a divergence.)
- Packet can't run in the background or start at login on Sway (no background portal for Flatpaks). Try starting it from the Sway config with an `exec` line; check the right command first.
- Ideas from the old `sysinfo.sh` (retired `devops-journey-old` repo): a "top 3 memory users" section (`ps -eo pid,comm,%mem --sort=-%mem | head -n 4`) and a small `section()` helper for printing headings.
- Did auto-delete of merged branches work on PR #5? (5 Nov) After the merge, run `git fetch --prune` and `git branch -a`.
- "Close account" button (10 Nov): why is it visible to my IAM admin `Learning` on a standalone account, when AWS docs say only root can close it? Never click it; look only.
- "1 notice" in the Annotations of CI run #20 (10 Nov): what does it say? (14 Nov) Run #26's notice was the Trivy version notice; check whether run #20's is the same kind.
- Cross-zone traffic in AWS (12 Nov): what it costs and when it matters (zone IDs vs names).
- CVE titles that don't match the library (14 Nov): CVE-2026-76844's title talked about `webpack-dev-middleware` for a zlib finding. Check the avd.aquasec.com page and the Debian security tracker to see which is right.
- Lambda credit activity (16 Nov): the Free plan gives extra credits for completing activities. Is the Lambda one worth doing, and can it be part of Project 2 without creating anything I don't need?
- NodePort on `localhost` (26 Nov): kind's `extraPortMappings` in a cluster config file maps a node port to the desktop. Needs the cluster recreated.

## Answered

- Shallow vs deep healthchecks (27 Oct → Fri 27 Nov): tested on a clean clone of Project 1. Redis stopped → `/health` (shallow) still 200 and the container stayed `healthy`, while `curl /` hung. In Kubernetes: **liveness shallow** (a failed liveness restarts the container, which can't fix Redis → restart storm), **readiness may be deep** (a failed readiness takes the pod out of the Service until Redis is back).
- `/health` must not count visits (27 Oct → Fri 27 Nov): the healthcheck runs every 10 s; pointing it at `/` would add a visit each time. `/health` returns `("Working fine", 200)` without touching Redis, and `test_app.py` checks exactly that.
- `terraform plan -out` (11 Nov → used from 19 Nov): `plan -out=tfplan`, review, `apply tfplan` with no prompt. A plan is tied to the state it was made from (stale plan → re-plan).
- `aws_iam_policy_document` (12 Nov → 19 Nov): a data block that only writes policy JSON, no AWS call. "Data writes the letter, resource posts it."
- Wall cheat sheet (21 Nov → Fri 27 Nov): made as a Claude doc, "Wall cheat sheet: DevOps mistakes I keep making" (Terraform, AWS/CI, Kubernetes, Linux/Git). Print it; add lines when a mistake repeats.
- Why `string = string.strip()` but `data["tools"].append(tool)` with no assignment? (Fri 9 Oct) Strings can't change in place, so `strip()` returns a new one. `append` changes the list in place and returns `None`, so `data = data["tools"].append(tool)` leaves `data` as `None`.
- How do sets and dicts jump straight to an item? (Sat 10 Oct) The slot is calculated from the item (its hash) every time, and nothing stores where it lives. The cost is spare memory, so they're bigger than a list. Keys must be unchangeable types so the hash stays the same.
- When is a dict the right tool? (Sat 10 Oct) Counting, "have I seen this before?" (two-sum) and lookup by key. It's not for sorting, and searching by *value* is still a scan.
- Uses of the `2>&1 >file` order? (Mon 12 Oct) With a pipe, `cmd 2>&1 >/dev/null | wc -l` counts only the error lines: stdout is thrown away, and stderr copies the pipe.
- Would 15 branches of 1 GB take 15 GB? (Mon 12 Oct) No. A branch is a tiny file holding one hash, and Git stores each file version once. Big binary files are what make a repo grow.
- What is `origin/main` for? (Mon 12 Oct) A local bookmark of the remote's `main`, updated only on push or fetch. It's used to compare with `git status` ("ahead", "behind", "diverged") and `git log origin/main..`, and it makes `pull` safe to split into a fetch and a merge.
- Why does `git push` need a fetch first, and why not auto-fetch? (Mon 12 Oct) The remote refuses a push that would lose commits, since its tip must already be in my history. A fetch alone wouldn't fix it, because someone still has to combine the two histories.
- Detached `HEAD`? (Tue 13 Oct) `HEAD` points straight at a commit instead of a branch. Git does this during a rebase while it replays commits one at a time, then moves the branch label and re-attaches `HEAD` at the end. `git branch` shows `(no branch, rebasing ...)`.
- What happens to commits no branch points to? (Tue 13 Oct) They stay in Git's storage for weeks (roughly 30-90 days by default). `git reflog` lists where my labels used to point (local only), and `git branch <name> <hash>` rescues one.
- Could a 404 be caught in the `except` instead of an `if`? (Fri 23 Oct) Yes: `requests.get` only raises when it can't talk to the server; `r.raise_for_status()` turns a 4xx or 5xx answer into `requests.HTTPError`, with the response in `e.response.status_code`. If `requests.get` itself fails, `r` is never assigned (`UnboundLocalError`), so `return` in the `except` or use `else:`. Redirects are followed by default, so a redirect to a home page shows as 200.
- What does `-p 127.0.0.1:8081:80` change, and what does `EXPOSE` do? (Fri 23 Oct) The host IP picks which of the laptop's addresses accept connections: `127.0.0.1` only the laptop itself, none at all means every address (so the Wi-Fi can connect). `EXPOSE` is only a note in the image (`80/tcp`); it opens nothing, and `-p` works without it. Only `-P` uses it, publishing each exposed port to a random high host port (`0.0.0.0:32768`).
- Is `ssh` in the `public` zone a risk? (Thu 15 Oct) Not right now: `sshd` is `disabled` and `inactive (dead)`, so nothing listens on port 22. Being allowed and listening are two separate checks.
- What do `terraform fmt` and `terraform validate` do? (Thu 12 Nov) `fmt` rewrites the files into the standard layout and prints the names it changed (mine: `variables.tf`, tabs to spaces). `validate` checks syntax and references only, without touching state or real infrastructure, so passing it doesn't mean `apply` will work. Habit: `fmt`, `validate`, `plan`.
- Delete the deactivated root access key? (Mon 16 Nov) Done: deleted after a week inactive (deactivated 9 Nov). A deleted key can't be switched back on by someone who gets into root, and root should have no access keys at all.
- Does GitHub Actions OIDC work in this account type? (Tue 17 Nov) No. The account's guardrail SCP has an explicit Deny on `iam:*Provider*`, so the OIDC provider can't be created (`aws iam list-open-id-connect-providers` → `AccessDenied ... explicit deny in a service control policy`). An explicit Deny above the account beats any Allow inside it. Project 2 uses the "A+" workflow: CI without an AWS login, `plan` and `apply` by hand, OIDC code written but off.
- `local_sensitive_file`: what does it hide? (Tue 17 Nov) The same as `sensitive = true`: it keeps the content out of plan and apply output, but the state still holds it in clear text. I tested this with a sensitive variable, not with that resource. State never goes in Git.
- Remote state backends (11 Nov → built Wed 18 Nov): an S3 bucket with versioning, all public access blocked and encryption, and `use_lockfile = true` (a `.tflock` object next to the state during plan/apply; no DynamoDB, Terraform 1.10+). The bucket is made by a small `bootstrap/` config with local state, because a config can't keep its state in a bucket it creates.
- `.gitignore` for Terraform (12 Nov → done Wed 18 Nov): written before the first commit of `aws-serverless-visit-counter`: `.terraform/`, `*.tfstate`, `*.tfstate.backup`, `*.tfvars`, plus `tfplan`. `.terraform.lock.hcl` is committed.
- `trivy config` (17 Nov → in CI Wed 18 Nov): scans the Terraform without an AWS login, fails on HIGH/CRITICAL (`exit-code 1`). `AWS-0132` (customer-managed KMS key) ignored with a written reason: about USD 1 a month, for a learning bucket.
- Does the provider count in `Plan: N to add`? (Wed 18 Nov) No. Only resources are counted; a provider is a plugin, not something that's created.
- When does an output show a value at plan time? (Wed 18 Nov) When it comes from something I wrote (a literal like the bucket name). `(known after apply)` only when AWS generates it (ARN, ID).
- Least-privilege IAM policy (12 Nov → written Thu 19 Nov): the Lambda role allows only `dynamodb:UpdateItem` on the `visits` table and `logs:CreateLogStream`/`PutLogEvents` on its own log group. `GetItem` was dropped because the code never reads, and `CreateLogGroup` isn't needed because Terraform makes the group.
- DynamoDB billing mode (17 Nov → Thu 19 Nov): the always-free 25 RCU / 25 WCU are **provisioned** capacity only, per Region and payer account (pricing page checked). On-demand gets free storage but no free requests. Table is `PROVISIONED`, 1/1.
- Public function URL (17 Nov → Thu 19 Nov): `authorization_type = "NONE"` with `reserved_concurrent_executions = 2`. The cap limits damage (extra requests are throttled), it doesn't stop requests arriving. Since Oct 2025 a public URL needs two permissions: `lambda:InvokeFunctionUrl` and `lambda:InvokeFunction` (via the URL).
- Why is `table = ...` outside `handler`? (Thu 19 Nov) Code outside the handler runs once when a new copy of the function starts; later requests to that copy reuse the connection.
- Cold starts (19 Nov → measured Fri 20 Nov): first request `Init Duration: 470 ms` + `Duration: 292 ms` (billed 762 ms, startup included); second request on the same copy 23 ms, no init. About 20× faster warm, because the copy (and the `table` object outside `handler`) is reused. One log stream = one copy served both.
- Why tag resources? (Fri 20 Nov) Cost per project in billing, finding everything with Tag Editor (useful before `destroy`), ownership in a shared account, `managed-by = terraform` warns people not to edit by hand, and automation can act on tags. `default_tags` on the provider means a new resource can't be forgotten; a resource's own tag wins on the same key.
- Duplicate URL permissions (20 Nov → Sat 21 Nov): yes, 4 statements in two pairs. The URL resource with `NONE` adds both itself; removed my two `aws_lambda_permission` resources and left a comment. `get-policy` now lists only `FunctionURLAllowPublicAccess` and `FunctionURLAllowInvokeAction`.
- Finish OIDC (20 Nov → Sat 21 Nov): CI role permissions (state key, `.tflock` read/write/delete, `ReadOnlyAccess`) and job `terraform-plan-oidc` (`needs: terraform-checks`, `if: vars.ENABLE_OIDC == 'true'`, `id-token: write`, `configure-aws-credentials` pinned to v6.3.0 by SHA, `-input=false`). Off twice: Terraform `count` and the repo variable. The PR showed the job as Skipped.
- Stale plan vs drift (Sat 21 Nov): stale = the **state** changed after the plan was saved (Terraform refuses it, re-plan). Drift = the **real infrastructure** changed outside Terraform. The config is the source of truth for both.
- Ctrl+V in the VSCodium terminal (Sat 21 Nov): in bash Ctrl+V is "insert the next key literally", hence the garbage. Keybinding `{ "key": "ctrl+v", "command": "workbench.action.terminal.paste", "when": "terminalFocus" }`.
- Keep or destroy Project 2 (17 Nov → Sat 21 Nov): **destroyed**. Nothing public left running; Kubernetes weeks run locally. Rebuild with one plan + apply from `main` (new URL, count from 1). The state bucket stays.
- Why Terraform, and what came before it? (Mon 23 Nov) Docker packages the **app**; Terraform describes the **infrastructure** it runs on, in files that can be reviewed and rebuilt with one command. Before it: clicking in the console or AWS CLI scripts (hard to repeat, no review). AWS's own tool, CloudFormation, does a similar job for AWS only; Terraform works across many providers. It's a "contained manager": it only manages what it created or was given through `import`, and changes managed things back if someone edits them by hand (drift).
- Why two policies on the OIDC CI role? (Mon 23 Nov) `ReadOnlyAccess` is AWS's ready-made policy so `plan` can read real resources, but it can't write or delete the `.tflock` file. `github_ci_state` is my own small policy for exactly that: list the one bucket, read the state key, read/write/delete the lock key. Narrow the read part later and both could merge into one.
- Does Terraform unzip the Lambda zip? (Mon 23 Nov) No. `archive_file` builds the zip on my laptop, Terraform uploads it as it is (`filename`), and Lambda unpacks it when the function starts. `source_code_hash` is how Terraform notices the code changed. Zip (or a container image) is what Lambda wants; other targets use other tools, and bigger projects build the zip in CI.
- Why a function URL and not API Gateway? (Tue 24 Nov) Simplicity: one endpoint needs no routing, stages or API keys, and a function URL gives HTTPS with no extra service to set up or pay for. API Gateway is *better* at abuse control (per-second rate limits, usage plans, keys); add it if the app ever needs those or several routes. Its free allowance isn't permanent like Lambda's, so check the pricing page before claiming it's free.
- Why `authorization_type = "NONE"`? (Tue 24 Nov) A public page: anyone with a browser or plain `curl` can call it. `AWS_IAM` would only accept requests signed with AWS credentials. Abuse is limited by reserved concurrency 2 (how many copies run at once, not the monthly total).
- kind and reboots (24 Nov → Thu 26 Nov): yes. The desktop was off overnight, and the next morning the same 3 pods were there with `RESTARTS 4`. Docker restarts the node container, the control plane comes back with the records in etcd, and the kubelet restarts the containers in the same pods (no new pods).
- What's the point of a Service if I can reach the node? (Thu 26 Nov) The NodePort on the node only exists because a Service opened it. The Service gives one stable IP and name (`web`), keeps the current ready pods behind it (EndpointSlice), and spreads the load. Without it I'd chase pod IPs that change (`.10` → `.13`) and only work inside the node. Production puts a load balancer or Ingress in front.
- Rootless Docker and kind (23 Oct → Tue 24 Nov): rootless was dropped on 26 Oct, so kind runs on rootful Docker. Only kind needs root (it reaches the Docker socket): `sudo "$(command -v kind)" ...`, because `sudo` drops `~/.local/bin` from `PATH`. kubectl needs no `sudo`; it talks to the API server with the certificate in my `~/.kube/config`.
- What would a KMS key add over SSE-S3? (Tue 24 Nov) Not "more encrypted": control. A key policy decides who may decrypt, every decrypt is in an audit log, and the key can be switched off. With SSE-S3 the data is encrypted but AWS controls the key. The Trivy-ignore risk is a separate point.

- Bootstrap disaster recovery (19 Nov → tested Mon 30 Nov): on the desktop with no state file, `terraform init` + the 4 imports (bucket, versioning, public access block, encryption, all with the bucket name as ID) → `plan` said `No changes.` Import only records into state; nothing changed in AWS. Root `plan` (S3 backend) said `6 to add` (OIDC resources have `count = 0`). The laptop can be wiped.
- Why does a NodePort clash across namespaces but a Deployment name doesn't? (Mon 30 Nov) A NodePort is opened on every node for the whole cluster (`provided port is already allocated`); names only have to be unique inside a namespace.
- QoS classes (Mon 30 Nov): Guaranteed = requests == limits for CPU and memory in every container; Burstable = something set but not that; BestEffort = nothing set (first evicted).

- Liveness shallow, readiness deep, proven in Kubernetes (27 Oct → Tue 1 Dec): broke each on purpose. Broken readiness → new pod `0/1`, no restarts, rollout stuck, old pods kept serving. Broken liveness → rollout finished, then every pod restarted every 30 s → `CrashLoopBackOff`.
- Ingress vs Gateway API (Tue 1 Dec): Ingress = one built-in resource (host/path → Service), needs a controller, extras through annotations; ingress-nginx retired March 2026. Gateway API = CRDs split by role (GatewayClass / Gateway / HTTPRoute), typed fields, cross-namespace safety via ReferenceGrant. Ran it with Envoy Gateway v1.10.0 on kind.
- ClickUp Tue 1 Dec renamed to "Probes + Gateway API (Ingress in brief)" (30 Nov).
- Back up the desktop's bootstrap state (30 Nov → done 30 Nov): redid step C in a clone under `~/dev` instead of `/tmp`, so the state file survives reboots.
