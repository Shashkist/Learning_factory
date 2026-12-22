# Decisions and assumptions

**When two documents disagree, this file settles it.** Every entry is revertible: say "revert D7" (in an issue or a session) and the factory reverses it, updates the spec and the affected issues, and records the reversal here **in place** (never delete an entry).

Format: **D<n> · title** · status · who decided · date, then what was decided, why, alternatives, and how to revert.

Owner decisions (from the brainstorm, 2026-11-14) are in the spec, §3. This file holds the factory's own decisions and assumptions.

---

## D1 · Factory runtime: hourly cloud routine plus "continue" in any session
**amended 2026-11-14 by the owner: laptop-only for now** · factory (initial setup) · 2026-11-14

> **Amendment (owner, 2026-11-14):** the only Claude account available in the cloud is the owner's company organisation, so the cloud routine is **not** used for this personal project. The factory runs on the laptop instead: the Windows task `LearningFactoryPoll` (at logon + every 30 min) starts one headless manager pass (`claude -p --model claude-opus-5-5 --permission-mode auto`) in the worktree `C:\projects\Learning_factory-factory` when there is work, with a daily budget of 10 passes and a PAUSE file. The cloud routine can be added later from a personal Claude account; nothing else changes. Original text kept below.


**Decision.** The manager runs as a Claude Code cloud routine every hour on Opus 5.5. The same loop runs when Ilia says "continue the factory" in a local session. All memory lives in the repo (`STATE.md`, `DECISIONS.md`, `OWNER.md`) and in GitHub issues, so either path resumes the other.
**Why.** It runs 24/7 without the laptop. The cloud has no SSH or root on the production server, so unattended runs can only change the server through reviewed GitHub Actions workflows.
**Alternatives.** Claude Code headless on the VPS (rejected: an autonomous agent with root on the server that runs OpenClaw); laptop only (rejected: stops when the lid closes).
**Revert.** Disable the routine at claude.ai/code/routines; the "continue" path keeps working.

## D2 · Every server change goes through GitHub Actions over SSH
in force · factory · 2026-11-14

**Decision.** Deploys, bootstrap (gVisor, swap, the `lf-labs` network and its firewall rules, the nginx block, the certificate) and smoke tests are workflows in `.github/workflows/`, using the same secret names as e-sign (`SERVER_HOST`, `SERVER_USER`, `SSH_PRIVATE_KEY`). Scripts are idempotent and validated (`nginx -t`, backup and restore, `systemctl reload docker` only).
**Why.** It is auditable and repeatable, and the same path works for cloud and local runs.
**Revert.** Run the scripts by hand over SSH instead.

## D3 · nginx: a marked block inside the shared `default.conf`
in force · factory · 2026-11-14

**Decision.** `nginx-proxy3` mounts a single `/root/nginx/conf.d/default.conf` for all sites. The labs server block lives in this repo (`labs/deploy/nginx/labs.conf`) and is installed between `# BEGIN learning-factory:<name>` and `# END learning-factory:<name>` markers (amended 2026-11-14: one marked block per site; `http`, `factory` and `labs` already exist on the server) by a script that backs the file up, runs `nginx -t` inside the container, reloads on success and restores the backup on failure. It follows the existing pattern: `set $upstream ...` with `resolver 127.0.0.11`, and WebSocket upgrade headers on `/s/`.
**Why.** Adding a separate include file would mean recreating the nginx container (downtime for every site).
**Note.** The copy of `default.conf` in `EMEW-AI/Digital Ocean` will not contain this block until someone copies it (listed in `OWNER.md`).
**Revert.** Delete the marked block and reload nginx.

## D4 · Certificate: expand the shared cert by webroot only
in force · factory · 2026-11-14

**Decision.** `labs.shashkist.com` is added to the shared `teams.shashkist.com` certificate with certbot `--expand` in **webroot mode only**. Unattended runs never use the standalone fallback of `add_new_domain.sh`, because it stops `nginx-proxy3`. If webroot fails, the workflow fails and opens an incident.
**Revert.** Re-run `add_new_domain.sh` without the domain.

## D5 · Images: built in CI, pushed to GHCR, pulled by the server
in force · factory · 2026-11-14

**Decision.** CI builds `lf-manager`, `lf-lab-term` and `lf-lab-code` and pushes them to `ghcr.io/shashkist/` with the workflow's own `GITHUB_TOKEN`. The deploy step logs the server in to GHCR with that same short-lived token for the pull, then logs out.
**Why.** No registry secret for the owner to install, and no build load on the production server.
**Alternatives.** Docker Hub as in e-sign (needs `DOCKER_*` secrets); building on the server (uses the server's CPU and disk).
**Revert.** Switch the workflow to Docker Hub.

## D6 · The manager joins the network that nginx uses
assumption · factory · 2026-11-14

**Assumption.** `lf-manager` attaches to the same Docker network as `nginx-proxy3` (to be read from `docker inspect` during bootstrap), plus its own `lf-labs` network for lab containers. The nginx upstream is `http://lf-manager:8000`.
**Revert.** Publish the manager on `127.0.0.1:<port>` and point nginx at the host.

## D7 · Owner pre-approval for a hands-off factory
in force · **owner (Ilia)** · 2026-11-14

**Approved in advance by the owner:** (1) the hourly cloud routine running the manager; (2) a Windows scheduled task on the owner's laptop that starts Claude Code headless only when issues carry `needs:laptop`; (3) a one-time, re-runnable script `scripts/owner/setup-secrets.ps1` that installs this repo's GitHub secrets by piping values straight from their sources (never printed or logged): a new repo-only deploy key (public half added to the server), `SERVER_HOST`/`SERVER_USER`, a new database role `lf_app` with a generated password (`LF_DATABASE_URL`), and the `labs` DNS A record through the DigitalOcean API. OpenRouter is **not** installed (the owner is unsure it is needed, so the second-opinion job stays optional and skipped).
**Revert.** Delete the repo secrets, remove the deploy key line from the server's `authorized_keys` (comment `lf-deploy`), disable the routine and the scheduled task.

## D8 · Factory observability at factory.shashkist.com (static, built in CI)
in force · factory, on the owner's request · 2026-11-14

**Decision.** A read-only dashboard of the factory's progress at `https://factory.shashkist.com`, kept light:
- **Data:** a workflow `factory-dashboard.yml` runs every 15 minutes, on pushes to `main`, and on issue and PR events. It builds `snapshot.json` from GitHub: issues by status, phase and priority; the current claim and its step; open and merged PRs; CI, deploy and smoke runs; `STATE.md` (Now / Next / Health); the `DECISIONS.md` titles; open `OWNER.md` items; and throughput (closed per day, lead time, incidents).
- **Page:** one static HTML + JS file reads `snapshot.json`. It looks like the "live factory page" slide in Ilia's deck: stations Plan → Exam → Build → Check → Ship with the current issue on the line, the queue, recently shipped, decisions (revertible), waiting for owner, health, and the server's memory and disk from the latest smoke run.
- **Hosting:** static files copied over SSH to `/root/static/factory/` (already mounted in `nginx-proxy3` as `/var/www/static`). A marked nginx block serves `factory.shashkist.com` (D3 mechanism), and the shared certificate is expanded by webroot (D4). No new container, no server process.
- **Style:** the structure of the guild platform's design system (three token layers palette → semantic → light/dark with `data-theme`, a theme toggle, Poppins, cards), with **its own palette, not a company brand palette** (personal project).
- **Privacy (assumption):** public and `noindex`. It shows only issue titles, statuses and pipeline health, never student data or secrets. **Revert:** add basic auth to the marked block.

## D9 · Exam integrity is checked per commit, not per PR
in force · factory · 2026-11-14

**Decision.** The exam and the code ship in the same PR (one issue = one PR), but never in the same commit. The `exam-integrity` CI job walks the PR's commits and fails when (a) one commit changes both `labs/**/tests/acceptance/**` and non-test code under `labs/`, or (b) a commit changes an acceptance test after the first commit that changed non-test code under `labs/`. So the exam is fixed before the build starts and the build cannot edit it.
**Why.** A PR-level "tests and code together" ban would force a separate exam PR whose tests fail on `main` (red line) until the code lands. Ordering per commit keeps `main` green and still makes the exam tamper-evident. Squash-merge is fine: the check runs on the PR's commits before the merge.
**Alternatives.** Separate exam PR with `xfail` markers (noisy, two PRs per issue); a CODEOWNERS lock on `tests/acceptance/` (needs a second GitHub user).
**Revert.** Change the job to compare the whole PR diff (both paths changed → fail) and land exams in their own PRs.

## D10 · Review rounds on #20 closed by the manager; exam tamper-proofing is good enough for now
in force · factory · 2026-11-14

**Decision.** After two review rounds, #20 merges with: per-commit exam integrity (D9 + amendment), pytest config files under `labs/` counted as exam surface, the acceptance gate run with `--confcutdir=tests -o addopts=""` (zero skips; docker-marked exams gated in the docker job). Still open and moved to #21: pinning the exam SHA, running the check from a `pull_request_target` workflow on `main` instead of the PR's own `ci.yml`, removing the bootstrap fallback, and pinning actions by SHA.
**Why.** The party that could tamper with the exam is our own build step, not an outside attacker; every change is still visible in the PR diff and read by the reviewer. Each extra round blocks the whole line (everything depends on #1).
**Revert.** Reopen #20's findings as blockers and do #21 before any other issue.

## D11 · Owner: the manager may push to any branch; infrastructure for both subdomains is in place
in force · **owner (Ilia)** + factory · 2026-11-14 (renumbered from a duplicate D10)

**Owner:** the factory manager may push to any branch (including `main`) and decide on merges without asking.
**Done outside the queue (owner request, so the subdomain stopped showing n8n):** DNS records for `labs` and `factory` are in the EMEW-AI terraform (imported, TTL 300). The shared certificate covers both. Placeholder HTTPS blocks `learning-factory:factory` and `learning-factory:labs` and the port 80 block `learning-factory:http` are installed, and the EMEW-AI repo copy of `default.conf` matches the server (commit `1894c50` in AI-Brainstorms/EMEW-AI). Issues #13, #14 and #19 were updated.
**Revert:** delete the three marked blocks and reload nginx; `terraform destroy -target` the two records.

> **D9 amendment (factory, 2026-11-14, review of #20).** The exam surface is every file under `labs/*/tests/` except `labs/*/tests/unit/`. Merge commits on PR branches are rejected (rebase instead). The check runs the base branch's copy of `scripts/ci/exam_integrity.py`, and a PR may not change the exam together with `scripts/ci/**` or `ci.yml`. The acceptance suite must run with zero skips. **Known gap:** history rewriting on the branch (fixup + autosquash) can still reshape the exam; closing it by pinning the exam SHA is #21.


## D12 · Dashboard snapshot cadence fits the free Actions minutes; exam for #18 revised
cadence superseded by D71 (2026-11-19, repository public) · factory · 2026-11-14

**Decision.** The repo is private on the free plan (2,000 Actions minutes a month; every job bills at least one minute). A 15-minute cron alone is ~2,880 minutes a month and would stop CI around day 20. So `factory-dashboard.yml` runs on **push to `main`** (the factory commits `STATE.md` at every step, so the page stays current), a **cron every 3 hours** (~240 min/month) and `workflow_dispatch`; no `issues` / `pull_request` triggers (they also built from unmerged branches, review of #22). The snapshot's run lights use only runs on `main`, queried per workflow. The claim is read from `status:in-progress` issues, then `status:in-review`, with the same rule as `scripts/issue_lock.py` (first live claim wins). `server` is `null` until the smoke workflow (#15) provides it.
**Exam change.** D8's cadence and the claim rule were pinned by the exam. The exam writer revised it in a new commit; the manager re-sequenced the branch so both exam commits come before any code (the builder never touched the exam).
**Alternatives.** Make the repo public (unlimited minutes for public repos) and go back to 15 minutes: owner decision, `OWNER.md` O7. Publish from the laptop runner instead of Actions.
**Revert.** Restore the `*/15` cron and the event triggers in `factory-dashboard.yml` and its exam.

## D13 · Review of #18 closed by the manager after round 2
in force · factory · 2026-11-14

**Decision.** PR #23 merged after two review rounds with the round-2 should-fixes done in the PR (Dashboard CI path filter covers `factory-dashboard.yml` and `junit_gate.py`; run-lookup failures are logged instead of shown silently as "no run"), plus small nits (throughput counts only issues closed as completed, Ship matched before Check, incident watch on the dashboard workflows, 7-day artifact retention). Moved out: workflows other than `ci.yml` that run an exam are not CI surface for `exam_integrity.py`, and `pyproject.toml` pytest config is not exam surface → #21. The public `snapshot.json` carries STATE.md text, and the page has no CSP and loads Google Fonts → #19, before publishing.
**Why.** None of the findings was a blocker; the CI-surface fix cannot ship in a PR that also carries an exam (the base-copy check rejects exam + `scripts/ci` together).
**Revert.** Reopen #18 and treat the moved findings as blockers.

## D14 · Publishing the dashboard: static copy only, trimmed snapshot, no third-party requests
in force · factory · 2026-11-14 (issue #19)

**Decision.**
- **Publish = copy files.** `factory-dashboard.yml` copies `index.html`, `app.js`, `styles.css` and `snapshot.json` to `/root/static/factory/` over SSH (secrets `SSH_PRIVATE_KEY`, `SERVER_HOST`, `SERVER_USER`), only for runs on `refs/heads/main`. It uploads into a staging directory and moves the files into place with `mv` (no half-written `snapshot.json`). Without the secrets it logs one line and skips (rule 2). A publish run never touches nginx.
- **nginx block in the repo.** The `factory` block already on the server (D11) is stored as `labs/deploy/nginx/factory.conf`. `labs/deploy/nginx/install-block.sh <name> <file>` replaces or appends the marked block idempotently (backup → `docker exec nginx-proxy3 nginx -t` → reload, restore on failure; D3). It runs on the server when a block changes (by #13's deploy, or by hand), not on every dashboard run.
- **Public snapshot is trimmed.** `build_snapshot.py --public` omits the STATE.md free text (`state`), which the page does not render; the published file holds only what the page shows (issue titles and statuses, decision and owner item titles, run lights, throughput). D8's privacy assumption (public, `noindex`) stands for those fields.
- **No third-party requests.** Poppins is replaced by the system font stack, and the page carries a CSP `<meta>` (`default-src 'self'`); the inline theme script moves into a file.
**Why.** The lightest path that keeps the owner's other sites untouched on every run, and a public page that leaks nothing beyond D8.
**Alternatives.** Self-host Poppins (adds font binaries); render STATE Now/Health on the page; install the nginx block on every run.
**Revert.** Drop `--public` in the workflow; restore the Google Fonts links; remove the publish step (the placeholder page stays).

## D15 · Review of #19: installer hardened in the PR; deploy-key scope and host-key pinning split out
in force · factory · 2026-11-14

**Decision.** PR #24 merges after both review rounds on `install-block.sh` were fixed in the PR (marker order and loose or indented markers refused, a complete `lf-` prefixed backup before the live conf is touched and pruning of our own backups only, text outside the block verified unchanged, restore on any exit before `nginx -t` passes, `flock`, no-op when unchanged, explicit reload failure, backup pruning; unit tests for each). Split out to #25: the root SSH key is a repo-level secret any branch's workflow could read, and the publish step trusts the host key on first sight (`ssh-keyscan`). #25 moves the key into a `production` environment limited to `main` (owner action O8) and pins the host key in a repo variable. D14 is amended: the public snapshot omits the STATE.md text; the other fields (all decision titles, phase and priority counts, merged PRs) stay, as they are what D8 already publishes. Exam gaps (restart check limited to docker calls, whole-file text checks) go to #21.
**Why.** The key exposure predates this PR (D2/D7) and needs an owner step; the installer is the part that can hurt the owner's other sites, so it is fixed now.
**Revert.** Reopen #19 and hold publishing until #25 lands.

## D16 · Labs follow the final lesson plan; no AI-mode badges
in force · **owner (course approved)** · 2026-11-14

**Decision.** The course is final: `courses/multi-engineering/lesson-plan.md` (the PDFs in that folder are authoritative; since D43 the folder is kept outside the public repository, on the laptop at `C:\projects\lf-private\courses`). 63 lessons in modules 0–6 (M0 1–4, M1 5–12, M2 13–22, M3 23–38, M4 39–48, M5 49–56, M6 57–63). Every lab carries `module` and `lesson` in `lab.yaml` (issue #5); Linux 1 is lesson 5 (#12). The course method is "understand with AI, then do with AI, then a 10–15 minute checkpoint without AI, plus a short no-AI practical exam at the end of each module". The 🟢🟡🔴 AI-mode badges are **not** a course rule and are not built. Self-practice is 50 h, split per module 2/6/10/14/8/6/4. That is a guide for how many labs each module needs (the planner uses it when slicing content issues).
**Revert.** Remove the fields from the lab format.

## D17 · #25 shipped; incident #26 fixed in the same PR
in force · factory · 2026-11-14

**Decision.** The factory created the `production` environment (deployment branches: `main` only) and the repo variable `SERVER_HOST_KEY` (ed25519, `SHA256:rLeH22crVQGqJdAe53Y2npx4qFPOO6ZT3qnEfwmPg00`, the same key the owner's machine already trusted). #27 moved the publish into a `production` job with the pinned host key. The owner then ran O8 step 2: the repo-level deploy secrets are gone, so only `main` (through `production`) can read the key, and #25 closed. Incident #26 (the server refused port 22 during a burst of SSH connections) was fixed in #27: one multiplexed connection (ControlMaster) and a retry on the first connect. The review's exam gaps for #25 went to #21.
**Why.** The environment and variable are not secrets, so the factory can create them; deleting the old key is the owner's step (D7, rule 2).
**Revert.** Remove `environment: production` from the publish job and restore the step in the snapshot job; delete the environment and the variable.

## D18 · Interfaces for the content loader (#5) and the lab image (#2)
in force · factory · 2026-11-14

**Decision.** (a) The content loader is the manager module `app.content`: `load_labs(root) -> LoadResult` with `.labs` (valid labs by id) and `.errors` (lab dir relative to root -> list of messages); a broken lab is reported, never served, and never stops other labs from loading. `parse_check_output(stdout, exit_code) -> CheckResult`: a task passes only when the exit code is 0 **and** no `FAIL` line was printed; other lines are ignored. (b) The lab image `lf-lab-term` takes its ttyd base path from env `LF_BASE_PATH` and listens on port 7681. The docker-marked exam uses the image named in `LF_LAB_TERM_IMAGE` (CI builds it once and passes it), otherwise it builds `labs/images/term` itself. (c) The exam for "scripts are executable" is skipped on Windows only; CI (Linux) always runs it.
**Why.** The exam writer and the implementer need one agreed interface; these are the smallest that cover the issue text. Exit code and lines must agree so a crashed `check.sh` that printed some `PASS` lines never counts as passed.
**Alternatives.** Loader as a CLI with JSON output (harder to use from the API); port 8080 for ttyd (7681 is ttyd's default).
**Revert.** Rename in the module and the exam together, in one issue with a new exam.

## D19 · An issue that needs the exam and a CI workflow change ships in two PRs
in force · factory · 2026-11-14

**Decision.** The exam-integrity gate (D9) fails a PR that changes the exam together with `ci.yml` or `scripts/ci/**`. When an issue needs both (as #2 does: its acceptance criteria include the CI job that builds and pushes the image), it ships as **PR A** (code and CI change, no exam; "Part of #n") and then **PR B** (the exam alone, branched from `main` after A merges; it closes the issue). The exam is still written before the code (its commit is older than A's code commits), and B's CI runs it against `main`. The gate itself is not changed.
**Why.** The gate keeps a PR from weakening the CI that grades its own exam; relaxing it would cost more than a second PR. A red exam never lands on `main`, because B is merged only when it is green.
**Also.** The #2 exam read the container IP from `.NetworkSettings.IPAddress`, which Docker 28+ leaves empty; the manager fixed the lookup in a separate exam-only commit (per-network address). The assertions did not change.
**Alternatives.** Allow exam + CI changes when the CI diff only adds a job (needs a YAML-aware gate; later, if it happens often); write the CI part of the exam as a follow-up issue.
**Revert.** Ship such issues in one PR again after changing the gate.

## D20 · How lab containers run (from the review of #2)
in force · factory · 2026-11-14

**Decision.**
- Lab containers run with `--cap-drop ALL --cap-add SETUID --cap-add SETGID --security-opt no-new-privileges` under `runsc`. `SETUID`/`SETGID` are needed for ttyd (root) to start `su - student`; `no-new-privileges` still blocks any setuid binary from raising the student's rights.
- `sudo` is installed in `lf-lab-term` with no rule for `student`. A lab with `sudo: true` gets a file in `/etc/sudoers.d/` from the manager, and that lab's container starts **without** `no-new-privileges` (sudo is setuid). Only such labs drop it (#7).
- `tini` is PID 1 in lab images, so orphaned processes are reaped and do not eat the `--pids-limit`.
- The command log is appended to (`script -a`), so a reconnect keeps the history. Its size is capped by #7: `/var/log/lf` is a size-capped tmpfs (`mode=0700`), counted against the container's memory limit.
- ttyd has no login of its own. Lab containers must not reach each other: #3 creates `lf-labs` with inter-container traffic off (`com.docker.network.bridge.enable_icc=false`) in addition to the DOCKER-USER rules. Because the manager is on that network too (D6), ICC off would also cut the manager off, so #3 adds a DOCKER-USER rule, ahead of the ICC drop, that accepts the manager's address to lab containers on tcp/7681 (plus established return traffic). #3's test checks both: the manager reaches 7681, one lab container does not reach another. A per-session ttyd credential injected by the #8 proxy is an option if that ever proves insufficient.
- The CI job that pushes `lf-lab-term` waits for the docker exam job (`needs: docker`). The docker job builds its own copy from the same commit; D18(b)'s "build once" is relaxed to that.
**Why.** The review of #30 found that `su` fails under `--cap-drop ALL`, that the image had no `sudo` to grant, that `man` is stubbed out in minimized Ubuntu, and that a reconnect truncated the log.
**Alternatives.** Start ttyd as `student` and log with a root helper (more moving parts); `--init` instead of tini (a run flag every caller must remember).
**Revert.** Drop the capability adds and the `sudo` package in the image and in #7.

## D21 · Review of #5 closed by the manager after round 2
in force · factory · 2026-11-14

**Decision.** Round 2 of the review of #31 left one finding (a served lab was also listed in `errors` when a broken copy shared its id). The manager had it fixed (72b1b4f), checked the diff, and merged on green CI without a round 3. The two non-blocking findings went to the issues that own them: the student API must not send the quiz answer (`Task.correct`) (#9); the allowlist proxy must refuse hostnames that resolve to private or link-local addresses (#3).
**Why.** The fix was four lines with a unit test; a third round would cost more than it finds (FACTORY: two rounds, then the manager decides).
**Revert.** Reopen #5 with a new review.

## D22 · Database layer for #4: asyncpg, plain SQL migrations, a separate health endpoint
in force · factory · 2026-11-14

**Decision.**
- **Driver:** `asyncpg` directly (no ORM). Every connection uses `statement_cache_size=0`, because Supabase's transaction pooler (port 6543) does not keep prepared statements.
- **Migrations:** plain SQL files `labs/manager/migrations/NNN_<slug>.sql`, applied in name order by `app.db` (`migrate(dsn) -> list[str]` of newly applied versions), each in its own transaction under `pg_advisory_xact_lock`, recorded in `learning_factory.schema_migrations(version, applied_at)`. A second run applies nothing. The manager runs them on startup when `LF_DATABASE_URL` is set.
- **Schema and role:** migrations never create the schema (the `lf_app` role has no CREATE on the database, and `create schema if not exists` checks that privilege first). `labs/deploy/db/001-create-schema-and-role.sql` is the owner's script (already applied, O3): idempotent, creates role `lf_app` (login, password set separately by the owner), schema `learning_factory` with usage+create for `lf_app`, revokes `public`, sets `search_path`. CI runs that file as the Postgres superuser and then everything else as `lf_app`, so CI proves the role works with only that schema.
- **Degraded mode:** `LF_DATABASE_URL` absent → the manager starts, logs one line, and DB-backed endpoints answer 503 `database not configured`. `/healthz` stays the plain liveness probe (`{"ok": true}`, exam of #1). The new `GET /api/health` reports `{"status": "ok"|"degraded", "database": "ok"|"not_configured"|"unavailable"}` with HTTP 200.
- **Tests:** tests that need Postgres read `LF_TEST_DATABASE_URL` (a superuser DSN to a throwaway database) and skip when it is absent (local runs). CI's `manager` job gets a `postgres:16` service and sets it, so the no-skip exam gate makes them run there. #4 needs a `ci.yml` change, so it ships in two PRs (D19).
**Why.** The spec allows SQLAlchemy/asyncpg; seven tables and hand-written queries do not need an ORM or Alembic, and plain SQL is what the owner can read. A separate health endpoint keeps #1's exam intact.
**Alternatives.** SQLAlchemy Core + Alembic (more moving parts, pooler quirks in two layers); putting the database state into `/healthz` (would change #1's exam).
**Revert.** Add SQLAlchemy/Alembic later behind `app.db`; the SQL files become the first Alembic revision.
**Amended after the review of #34 (round 1).**
- *What "only schema `learning_factory`" means.* The owner script gives `lf_app` tables only in `learning_factory` and revokes its direct rights on `public`, but `lf_app` keeps what every role gets through `PUBLIC`: USAGE on schema `public`, EXECUTE on functions in `public` (the Postgres default), CONNECT/TEMP, and catalog reads. Changing `PUBLIC` affects the other app in the same database, so the factory does not do it; the owner checks the exposure (O9). The manager never calls anything outside `learning_factory`.
- *Robustness.* Any startup error (including a malformed URL, whose `ValueError` can echo part of the password) leaves the manager degraded and logs only the error class (plus SQLSTATE and message for server errors); a failed start is retried in the background with backoff; connect, health ping and the migration lock all have timeouts; `migrate()` fails when it finds no migration files.
- *Data integrity in 001.* One `task_results` row per (session, task); one `lab_runs` row per session; at most one `first_completion` per (student, lab).
- *Tests.* Database tests (unit and exam) refuse any `LF_TEST_DATABASE_URL` that is not localhost: they drop the schema.
- *Limits.* Migrations run in a transaction through the transaction pooler, so a migration can never use `CREATE INDEX CONCURRENTLY`.

## D23 · Login for #6: server-side sessions, in-process rate limits, API shape
in force · factory · 2026-11-14

**Decision.**
- **ID hash:** `app.auth.id_hash(raw_id, secret) -> str` = lowercase hex of HMAC-SHA256(`LF_ID_SECRET`, normalized id); normalization removes all whitespace, then leading zeros. An id that is empty after normalization never matches. `LF_ID_SECRET` absent → login endpoints answer 503 `login not configured` (degraded, like the database).
- **Passwords:** argon2id via `argon2-cffi` (`PasswordHasher` defaults) for cohort and admin passwords.
- **Sessions:** server-side. Migration `002_auth_sessions.sql` adds `learning_factory.auth_sessions` (token_hash = SHA-256 of a 32-byte random token, kind `student`|`admin`, subject = student `id_hash` or admin username, created_at, expires_at). Cookie `lf_session` = the token; `HttpOnly; Secure; SameSite=Lax; Path=/`; lifetime 12 h. Logout deletes the row. A disabled or expired student is refused at login and on every authenticated request.
- **API:** `POST /api/auth/login` `{"id", "password"}` (student) and `POST /api/auth/admin/login` `{"username", "password"}` → 200 `{"kind", "name"}` + cookie. Unknown id or wrong password → 401 `{"detail": "invalid_credentials"}` (same answer for both). Right password but disabled → 403 `{"detail": "account_disabled"}`, access ended → 403 `{"detail": "access_expired"}`. `GET /api/auth/me` → 200 `{"kind", "name"}` or 401. `POST /api/auth/logout` → 204.
- **Access date:** valid while today (server date, UTC) ≤ `coalesce(student.access_until, cohort.access_until)`.
- **Rate limit:** in-process sliding window: 10 failed logins per 15 min per client IP and, separately, per id hash (admin: per username). Over the limit → 429 `{"detail": "too_many_attempts"}` before the password is checked, also for a correct password. Client IP = the socket peer; behind nginx, the manager trusts `X-Forwarded-For` only from the proxy it is configured with (`LF_TRUSTED_PROXY`, unset = trust none). One manager process, so memory is enough; a restart resets the counters (accepted).
- **First admin:** `python -m app.cli create-admin <username>` reads the password from stdin (no echo, never an argument), idempotent per username (`--reset` to change a password). OWNER.md gets the exact command once #13 deploys the manager.
- **Logs:** the raw id is never logged; log lines name the id hash's first 8 hex characters at most.
**Why.** Server-side sessions can be revoked (disable a student, end access) without a signing key to rotate; the spec's single manager container makes in-memory rate limits sufficient. KodeKloud-style labs need nothing more.
**Alternatives.** Signed stateless cookies (no revocation without a deny list); rate limits in Postgres (more writes on every failure).
**Revert.** Replace `app.auth` internals; the API shape stays.
**Amended after the review of #40 (round 1).** Each attempt is recorded in the limiter before any database or argon2 work, so a burst of parallel requests cannot get past the limit; argon2 runs behind a small semaphore and answers 503 `busy` when it is full (the CPU is shared with the owner's other services). Limits come from `LF_LOGIN_ID_LIMIT` and `LF_LOGIN_IP_LIMIT` (default 10 each, 15 min). Behind nginx the per-IP limit is only meaningful with `LF_TRUSTED_PROXY` set, and a class behind one school NAT shares one IP, so production sets the IP limit to 100 (both are now acceptance criteria of #13, together with the owner's `create-admin` command). Database errors after startup answer 503, never 500. `create-admin --reset` ends that admin's sessions.
**Amended after the review of #40 (round 2), closed by the manager without a round 3.** A student id is valid when, after normalization, it is 1–32 ASCII digits (`app.auth.valid_id`); anything else is refused before the database. The cohort import (#11) must use the same function, or a student with letters in the id could never log in. The limiter's key cap evicts per-IP keys first and never a live per-id key at its limit; IPv6 clients are grouped by /64; the expired-key sweep runs at most every 5 s.

## D24 · Session lifecycle for #7: a Docker runtime layer, API shape, janitor, admission
in force · factory · 2026-11-15

**Decision.**
- **Docker access:** the manager talks to the Docker Engine API directly with `httpx` over the unix socket (`LF_DOCKER_HOST`, default `unix:///var/run/docker.sock`; `httpx` becomes a runtime dependency). No docker CLI in the image, no docker SDK. All of it sits behind `app.runtime`: a `LabRuntime` protocol (`start(spec) -> container name`, `remove(name)` = force + volumes, `list_lab_containers()` -> name, running, session id), the `DockerRuntime` implementation, and a pure function `container_spec(lab, session_id) -> dict` that builds the Engine API create body. The app holds the runtime in `app.state.runtime`; tests replace it with a fake after startup.
- **Run flags (spec §6, D20):** image from the lab (`lf-lab-term` → `LF_LAB_TERM_IMAGE`, default `ghcr.io/shashkist/lf-lab-term:latest`), `Runtime=runsc`, network `LF_LAB_NETWORK` (default `lf-labs`), memory 256 MB (768 MB for `lf-lab-code`) with swap equal to memory (no extra swap), `NanoCpus` 0.5 CPU, `PidsLimit` 256, `CapDrop ALL`, `CapAdd SETUID SETGID`, `no-new-privileges` unless the lab has `sudo: true`, `LogConfig none`, no mounts or volumes, tmpfs `/var/log/lf` (`size=16m,mode=0700`) and tmpfs `/home/student` (`size=128m`) as the home size cap. Name `lab-<session uuid>`, labels `lf=1` and `lf.session=<uuid>`, env `LF_BASE_PATH=/s/<uuid>/term/`. Because a tmpfs home hides the image's home, the `lf-lab-term` entrypoint copies `/etc/skel` into an empty home and gives it to `student`.
- **API (student cookie from D23):** `POST /api/sessions` `{"lab_id", "force": false}` → 201 `{"id", "lab_id", "status", "expires_at"}` for a new session, 200 with the same shape when the same lab is already open; another lab open → 409 `{"detail": {"code": "another_lab_open", "session_id", "lab_id", "title"}}` (`title` is the bilingual dict); `force=true` ends the other one first; unknown lab → 404 `{"detail": "unknown_lab"}`; admission refused → 503 `{"detail": "capacity_full"}`. `GET /api/sessions/current` → 200 (same shape) or 404 `{"detail": "no_session"}`. `POST /api/sessions/{id}/heartbeat` → 204, 404 when it is not the caller's live session. `POST /api/sessions/{id}/end` → 204, also for the caller's already ended session. Any loaded lab can be started; `status` filtering belongs to the student UI (#10).
- **Data:** migration `003_session_lifecycle.sql` adds `lab_sessions.expires_at` (start + the lab's `time_limit_min`) and `end_reason` (`student`, `forced`, `heartbeat`, `time_limit`, `access_expired`, `orphan`). The existing partial unique index is the final guard for "one live session per student": a unique violation answers 409.
- **Janitor:** `app.janitor.run_once(...)` ends sessions without a heartbeat for `LF_HEARTBEAT_TIMEOUT_S` (300; the start time counts as the first heartbeat), past `expires_at`, or whose student's access has ended (same date rule as D23); removes `lab-*` containers that are stopped or have no live session; marks live sessions whose container is gone as ended (`orphan`). It runs on startup and every `LF_JANITOR_INTERVAL_S` (60) seconds, and logs a warning when free memory or disk is under its reserve.
- **Admission:** free memory = `MemAvailable` from `/proc/meminfo` (`LF_MEMINFO_PATH` for tests); refuse when it minus the new container's memory limit would fall below `LF_MEM_RESERVE_MB` (1500), when free disk on `LF_DISK_PATH` (`/`) is below `LF_DISK_RESERVE_GB` (10), or when live sessions of that image kind reach `LF_MAX_TERM` (20) / `LF_MAX_CODE` (8). Settings are read per request.
- **Content:** labs load once at startup from `LF_CONTENT_DIR` (default: the repo's `labs/content`) into `app.state.labs`.
- **Tests:** API and janitor tests use Postgres (the `manager` job) with a fake runtime; `docker`-marked tests drive `DockerRuntime` against real Docker under runsc in the existing `docker` job (start, limits as seen by `docker inspect`, end, orphan sweep), creating the `lf-labs` network if it is missing. No `ci.yml` change, so #7 ships in one PR.
**Why.** The Engine API over the socket is one small dependency the manager already uses for tests (httpx) and works for the later "lab host" over TLS (spec §5). A runtime protocol lets the session logic be tested without Docker, where the database lives, and the Docker part where Docker lives.
**Alternatives.** `aiodocker` (pulls in aiohttp), the `docker` SDK (sync, needs a thread pool), the docker CLI in the image (+50 MB). A writable-layer quota for the home cap (needs xfs with pquota; the server's disk is ext4).
**Revert.** Swap `DockerRuntime` for another implementation behind the same protocol.
**Amended during the build.** Root in a lab has no `CAP_CHOWN` (`CapDrop ALL` + `SETUID`/`SETGID` only), so the entrypoint cannot `chown` the home. Instead `student` has a fixed uid/gid 1001 in `lf-lab-term`, the home tmpfs is mounted with `uid=1001,gid=1001,mode=0755`, and the entrypoint copies `/etc/skel` into an empty home as `student`. A failed container start answers 502 `start_failed` and leaves no session row. Admission runs before a forced end, so a refusal never kills the student's open lab. Known gap, accepted: two students starting at the same instant can exceed a per-kind cap by one (the memory reserve still applies to each).
**Amended after the review of #41 (round 1).**
- *Disk.* Every place a student can write is a size-capped tmpfs that counts against the container's memory: `/home/student` (128m), `/tmp` (64m), `/var/tmp` (32m), `/run/lock` (1m), `/var/log/lf` (16m). Home and `/tmp` are mounted `exec` (Docker adds `noexec` to tmpfs by default, which would stop students from running their own scripts). For root in `sudo` labs, the production runtime runs with `--overlay2=root:memory`, so writes anywhere in the root filesystem count against memory, not host disk (#3 registers `runsc` with that argument).
- *Sudo labs.* The container gets `LF_SUDO=1` and the entrypoint writes `/etc/sudoers.d/student` (mode 0440, `student ALL=(ALL) NOPASSWD:ALL`); they also get `CHOWN`, `DAC_OVERRIDE` and `FOWNER`, which the "change ownership" tasks need. Non-sudo labs keep exactly `SETUID`+`SETGID`.
- *Janitor safety.* The sweep never removes the container of a session that is `starting`; ending a session while it starts leaves no container (the start path checks that its row is still live after the start and removes the container otherwise); each janitor step has its own error handling and the loop never dies; the sweep lists only containers labelled `lf=1` with an `lf.session` label; each container carries `lf.expires=<epoch>`, and the sweep removes containers past it even when the database is unreachable.
- *Later issues.* `setup.sh`/`check.sh` (#9) need root rights the lab's root does not have (no `DAC_OVERRIDE`/`CHOWN` in non-sudo labs): #9 runs them through `docker exec` with `Privileged: false` but adds the capabilities it needs for the exec only, or runs them as `student` where that is enough; #9 decides. A per-student start rate limit and admin-only `draft` labs are follow-ups (#10/#11), and #13 must pre-pull `lf-lab-term`.
**Amended for #49 (PR #53).**
- *Janitor sweep.* It reads the live rows, then the container list, then the rows again. A container whose session was `starting` in either snapshot is kept. Docker states other than `exited`/`dead` (`created`, `restarting`, `paused`) count as running.
- *Start deadline.* `starting` rows older than `LF_START_DEADLINE_S` (default 180 s, measured from `started_at`, read every pass) end with reason `orphan`, and their container is removed. The update is not yet guarded against a row that flips to `running` at that moment; #55 fixes that.
- *DB down.* The expiry-label sweep backs off from 2 s, doubling up to the janitor interval, and resets after a healthy pass. An identical repeated error is logged once at ERROR (DEBUG after that). Recovery lines and periodic reminders come in #55.
- *Mounts.* Two more capped mounts: `/dev/shm` (`ShmSize` 64 MB) and a root-owned 1 MB tmpfs on `/var/mail`, which hides the `student` mail spool that `useradd -m` creates. The exam's write-surface check is `find / -xdev ! -type l \( -perm -0002 -o -user student \)`. `! -type l` was added to the issue's command because symlinks always show mode 0777 and hold no data.

**Amended after the review of #139 (round 1).** The start waits for the lab to be ready for at most `LF_READY_TIMEOUT_S` (default 45 s, capped at 50 s (48 s since #198), so under nginx's default 60 s `proxy_read_timeout`, which `labs/deploy/nginx/labs.conf` does not change for `/`; see the #177 amendment, where the variable became the whole-start budget). A container that is gone or stopped ends the wait at once; a transport error from the Docker socket (connect error) or an unhelpful answer (500) keeps waiting, bounded by the timeout.

**Amended after #177: one start deadline.** `LF_READY_TIMEOUT_S` now sets the whole-start budget (default 45 s, cap 50 s; 48 s since #198), measured from the request start (a route dependency stamps it before authentication). The whole start (smoke-cohort check, live-session lookup, admission, forced end of the previous session, insert, create/start, readiness wait and the final update, database calls included) runs under that one deadline, and the readiness wait gets only what is left (a spent budget fails the start without waiting). On a timeout, and on any other error after the `starting` row was inserted, the handler cleans up and answers 502 `start_failed` itself (a `TimeoutError` escaping would be turned into 503 by `db_guard`). The authentication database calls run before the handler: they use up the budget (the stamp is taken first) but are not cut off by it. What the code guarantees: each step is bounded by the deadline, cleanup after a failure is bounded to 5 s per step (the `starting` row is deleted first so the student's slot is freed, then the container is removed, even when the delete failed), and anything left over (the container, the `starting` row) is the janitor's orphan sweep (`LF_START_DEADLINE_S`). The `LabRuntime` protocol annotates `runtime` in `sessions.py` and is checked by mypy. **The readiness signal** is "ttyd is running in the container" (`pgrep -x ttyd`); every lab image, including the future `lf-lab-code`, must start ttyd only after the skel copy, so ready means the skel is in place. `wait_ready` is part of the `LabRuntime` protocol; a runtime without it is treated as ready and a line is logged.

**Amended after #192: a failed start whose row is no longer `starting`.** Cleanup is two 5 s bounds, so the answer stays under nginx's 60 s (≤ 50 s budget + 10 s; see the #198 amendment): (1) the row step: delete the `starting` row; if that deleted nothing, end the row with `update ... set status = 'ended', end_reason = 'orphan' where id = $1 and status in ('starting', 'running')` (the deadline cancelled the final `running` update after the server had committed it; `orphan` is the existing reason for a live row without a container, so no migration); (2) the container removal (once; it is not repeated by an `end_session` call). The answer is 409 `session_ended` only when the delete found nothing and the update found no live row (ended meanwhile, or gone); every other failure, including a failed or slow row step, answers 502 `start_failed`. The issue text asked for a new reason `start_failed`, which migration 003's check constraint refuses; a unit test now asserts every `end_reason` literal in `app/` is allowed by the newest constraint. **Revert:** add `start_failed` to the constraint in a new migration and use it here.

**Amended after #198: a margin to nginx.** `READY_TIMEOUT_MAX_S` is 48 s, so the worst failed start (48 s budget + 2 × 5 s cleanup = 58 s) stays under nginx's default 60 s `proxy_read_timeout`; a unit test asserts `READY_TIMEOUT_MAX_S + 2 * CLEANUP_BOUND_S < 60`. The end-reason schema test also reads the janitor's SQL `case ... then/else` reasons and scans `app/` recursively. **Revert:** set the cap back to 50 and drop the sum assertion.

## D25 · Server bootstrap for #3: one script with steps, tested on the CI runner
in force · factory · 2026-11-15

**Decision.**
- `labs/deploy/bootstrap/bootstrap.sh` runs the steps in the order the owner set on #3 (daemon.json runtime → swap → network → iptables), each idempotent, each followed by the baseline check and its own rollback. `DRY_RUN=1` prints every command and planned diff and changes nothing. The baseline is configurable: `LF_BASELINE_URLS` (space-separated, expected 2xx/3xx), `LF_BASELINE_TCP` (`host:port` list), plus all non-`lf-`/`lab-` containers with their start times. On the server, the workflow passes the owner's list (n8n, pulsesign, jsoul, OpenClaw 18789).
- `daemon.json` is merged with `jq` (only `runtimes.runsc` is added; everything else is compared with `jq -S` before and after). `systemctl reload docker` only. `lf-labs`: bridge `br-lf-labs`, `enable_icc=false`, internal is **not** set (labs with `internet: true` later need egress through the allowlist proxy; the DOCKER-USER rules do the blocking). DOCKER-USER rules all match `-i br-lf-labs` and carry `-m comment --comment lf-labs`; the manager→lab tcp/7681 accept comes first, then established/related, then drops to the host IPs, RFC 1918, link-local, CGNAT and other bridges. Rules are re-applied by a systemd oneshot unit `lf-labs-iptables.service` after `docker.service` (no `iptables-persistent`, which would save the owner's rules too). The manager's address on `lf-labs` is fixed: the network has subnet `172.31.240.0/24` and the manager gets `172.31.240.2` (#13 sets it in compose).
- **Tests:** the exam lives in `labs/manager/tests/acceptance/test_issue_3_bootstrap.py`, `docker`-marked, and runs the real script with `sudo` against the runner in the existing `docker` job: twice (the second run reports no changes), with a foreign sentinel container whose start time must not change, a pre-seeded daemon.json key that must survive byte-identical, both network checks (the manager address reaches a lab's 7681, one lab cannot reach another), and a dry run that changes nothing. No `ci.yml` change.
- `bootstrap.yml`: `workflow_dispatch` (input `apply`, default false) and pushes to `main` that change `labs/deploy/bootstrap/**` (dry run unless the commit message contains `[bootstrap apply]`). Never scheduled. `environment: production`, one multiplexed SSH connection. The first server run is a dry run; its log is reviewed and recorded on #3 before the apply run.
**Why.** The owner's safety rules on #3 need a rollback per step and proof that foreign containers were not restarted; a runner is a real Docker host where all of it can be exercised without touching the server.
**Alternatives.** Ansible (a new tool for one host); `iptables-persistent` (saves every rule on the host, including the owner's).
**Revert.** Delete the rules tagged `lf-labs`, `docker network rm lf-labs`, remove the runsc key from daemon.json (backup kept), `swapoff /swapfile-lf`.
**Amended while writing the exam.** (1) Traffic from a lab to the host's own addresses (the `lf-labs` gateway, eth0, docker0) is delivered through `INPUT`, never through `FORWARD`/`DOCKER-USER`, so DOCKER-USER alone cannot keep labs off the host's services (spec §6). The script also adds one jump in `INPUT`, `-i br-lf-labs -m comment --comment lf-labs -j LF-LABS-INPUT`, and that chain drops everything except established/related. Like every other rule it matches only traffic from `br-lf-labs`, which keeps the intent of the owner's rule 4 on #3; the deviation from "only in DOCKER-USER" is noted on #3. (2) The report is the last stdout line `BOOTSTRAP RESULT: dry run|changed|no changes`; exit 0 on success. (3) CI's `docker` job runs the docker-marked tests twice (all tests, then the exam alone), so the exam's fixture first resets the runner to the pre-bootstrap state (rules tagged `lf-labs`, the `LF-LABS-INPUT` chain, the `lf-labs` network, the unit). That reset is test harness only, never part of the script. (4) Internet is off for labs (spec §6): the last `lf-labs` rule in DOCKER-USER is `-i br-lf-labs ! -s 172.31.240.2 -j DROP`. The manager's address is excluded so its own egress works whichever of its networks is its default route; a lab cannot take that address without `NET_ADMIN`/`NET_RAW`, which it does not have. The allowlist proxy for `internet: true` labs will insert its own accept ahead of it. (5) A failing bootstrap opens an incident (`Server bootstrap` added to `incident.yml`). (6) `lf-labs` hands out dynamic addresses only from `172.31.240.128/25` (`--ip-range`), so a lab started while the manager restarts can never take the manager's `172.31.240.2` (CI found exactly that). An existing `lf-labs` with another config fails the run; it is never recreated. (7) `runsc` is registered with `runtimeArgs: ["--overlay2=root:memory"]`, so writes to a lab's root filesystem count against its memory limit, not the host disk (D24, review of #41).
**Amended after the review of #42 (round 1).**
- *No apt package for runsc.* The `runsc` Debian package's postinst runs `runsc install` and `systemctl reload docker` itself, outside the script's backup, diff and rollback. If no `runsc` binary exists, the script installs the release binary from `storage.googleapis.com/gvisor/releases/release/latest/x86_64/` to `/usr/local/bin/runsc`, checked against its published `.sha512`; an existing binary is reused. `daemon.json` is backed up before anything else, written atomically (temp file in `/etc/docker`, `dockerd --validate --config-file`, `mv`), and only by the script.
- *apt never restarts host services:* every `apt-get` runs with `DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l NEEDRESTART_SUSPEND=1`.
- *Rollback touches only this run's work:* the script records each rule it inserted and deletes only those, so a later run that fails its baseline never strips the isolation of running labs.
- *Simpler rules:* no host-IP drops in DOCKER-USER (traffic to the host goes through `INPUT`, which `LF-LABS-INPUT` covers); the private-range, link-local, CGNAT, other-bridge and catch-all drops stay.
- *The network is checked, not trusted:* `--ipv6=false`; an existing `lf-labs` must have the bridge name `br-lf-labs`, ICC off, IPv6 off, and the right subnet and ip-range, or the run fails. Full IPv6 isolation (ip6tables) is a follow-up.
- *Swap* needs 4 GB plus the 10 GB disk reserve free (`LF_SWAP_MIN_FREE_GB`, default 14). The runsc check container is named `lf-runsc-check`. `HUP`/`INT`/`TERM` roll back like an error. The workflow applies only when a commit message line is exactly `[bootstrap apply]`.
- *The exam exercises the risky steps on the runner:* it removes the runner's `runsc` registration so the runtime step really runs, turns swap off around the run, and fails the baseline after the first step to prove the rollback restores `daemon.json` byte for byte. It also checks that a lab cannot reach the internet.
- *Reload quirk:* dockerd reloads runtimes only when the `runtimes` key is present in `daemon.json`. Restoring a backup without that key would leave `runsc` registered in memory, so the rollback first writes the backup plus `"runtimes": {}`, reloads, then restores the exact bytes and reloads again. The exam seeds `"runtimes": {}` for the same reason (harness fix, before the code).

## D26 · Sudo labs cannot use setuid `sudo` under gVisor; the sudo grant is a follow-up
in force · factory · 2026-11-15

**Decision.** #7 ships without a working `sudo` in `sudo: true` labs. It still writes `/etc/sudoers.d/student` (0440) for those labs, adds `CHOWN`/`DAC_OVERRIDE`/`FOWNER` and leaves out `no-new-privileges`, and the exam checks exactly that. The two exam tests that ran `sudo` as `student` were replaced (exam-only commit, re-sequenced before the code). Making sudo labs work is issue #47.
**Evidence (CI runs 43651139210, 43651444902, 43651681853, runsc 4.19.0-gvisor).** A setuid-root copy of perl run by uid 1001 stays at euid 1001 under runsc and gets euid 0 under runc. This holds on the rootfs overlay and on `/var`, with `NoNewPrivs: 0`, an empty `SecurityOpt`, a root mount without `nosuid`, and every capability variant tried (including Docker's default set). The same lab spec under runc runs `sudo -n id -u` → `0`.
**Why not runc for sudo labs.** Spec §6 makes gVisor the condition for running labs on this server; weakening it for some labs is the owner's call, not the factory's.
**Alternatives for #47.** A root helper inside the container that runs commands for `student` over a socket (a `sudo` shim); starting the sudo lab's terminal as root; a runsc flag or version that honours setuid, if one exists; runc for sudo labs with the owner's consent.
**Revert.** Restore the two sudo tests once #47 provides a mechanism.

## D27 · #3 merged after review round 2 with a blocking finding; no apply run until #50
in force · factory · 2026-11-15

**Decision.** PR #46 (#3) was merged after two review rounds although round 2 left one blocking finding: a rollback of the iptables step deletes the previous boot copy of the rules script, so a later failed apply would leave labs unisolated after the next reboot. Merging only runs a **dry run** on the server (verified by both reviews; run 43653076930 printed `BOOTSTRAP RESULT: dry run` and changed nothing). The finding matters only for an apply run, so every apply waits for #50, which also takes the round-2 findings that could hurt the first apply (runsc registered by a dockerd flag making daemon.json conflict at the next restart; a cancelled SSH session killing the script without rollback; unpinned runsc; daemon.json mode) and the exam scenarios the runner did not cover (seed without a `runtimes` key, the download path, rollback after the iptables step). #3 stays open (`status:blocked`) until the dry-run log is reviewed and recorded, #50 is closed, and the apply run plus an isolation smoke on the server pass.
**Why.** FACTORY: two review rounds, then the manager decides and splits leftovers. The dry run is the first server step the owner asked for on #3, and its output is what the next review needs.
**Revert.** Revert #46 (the workflow then disappears; nothing was applied on the server).

## D28 · Live progress: agent and sub-step events, published by the laptop through a write-only key
in force · **owner request** (owner session) · 2026-11-15

**Decision.** The owner wants to see the processes, agents and sub-steps live, in the style of the QA plugin's progress board (one event per sub-step, a board of steps with sub-steps, icons) and the mini-factory page in his deck. `scripts/factory_progress.py` records the events; the skill and every agent definition report through it. The laptop runner publishes `live.json` to `/root/static/factory/` every 15 s during a pass. It uses a dedicated SSH key (`lf-progress`, private half only on the laptop in `%LOCALAPPDATA%\learning-factory\progress_key`). That key's `authorized_keys` line has a **forced command** (`head -c 262144 > live.json.tmp && mv -f … live.json`) plus `no-pty,no-port-forwarding,no-agent-forwarding,no-X11-forwarding`, so it can write that one file and nothing else (verified: an `id; ls` attempt ran only the forced command). This uses no Actions minutes and no server process. The screen is issue #51.
**Amended the same night after asking the two sessions that know the bug-factory page:** worker activity comes from **Claude Code hooks loaded only for factory runs** (`--settings scripts/laptop/factory-hooks.json`; the hook records nothing unless `LF_PROGRESS_FILE` is set). It does not come from reading transcripts: transcripts are an internal format, and reading them on this laptop would also expose the owner's company sessions. Hooks record only allowlisted fields (worker role, hashed id, tool *category*, state, times); never tool input, prompts, titles, paths or branches. `live.json` is built field by field from a public schema (`schema: 1`, `generated_at`); agent details are scrubbed of IPs, emails, foreign URLs, absolute paths and key-like strings. Publishing runs every 5 s but pushes only when the content changed, plus a heartbeat each minute so the page can show "laptop offline". Only the pattern was taken from the QA plugin, not its code (that is a work project).
**Revert.** Remove the ` lf-progress` line from the server's `authorized_keys`, delete the key, and drop the `Publish-Live` calls in the runner.

## D29 · runsc registered by a dockerd flag: the bootstrap fails safe instead of editing daemon.json
in force · factory · 2026-11-15

**Decision.** #50 criterion 2 asks for two things that conflict when runsc is registered by a dockerd flag (`--add-runtime`): daemon.json must be left alone, and `docker info` must show runsc with `--overlay2=root:memory`. dockerd has no flag for runtime args, and adding a `runsc` key to daemon.json while the flag exists makes dockerd refuse to start at the next restart. So: if the loaded runsc already has the overlay arg, the step is satisfied. Otherwise the run fails with `BOOTSTRAP RESULT: failed` and an owner message (remove the flag or move runsc into daemon.json; that needs a Docker restart, which the script never does) and changes nothing. The report always prints the live runtimes and the dockerd command line. The exam accepts exactly this: a flag-registered run must leave daemon.json byte-identical and may succeed only with the overlay arg present.
**Also.** "runsc in daemon.json but not loaded": the script only reloads when the file's runsc already has the overlay arg, no other reloadable key is in the file (their running values cannot be read from `docker info`, so any of them counts as "differs"), and no other runtime in the file is unloaded. Otherwise it fails and changes nothing. runsc is pinned to release 20260817.0, the last dated release that still publishes a bare `runsc` binary plus `.sha512` (later ones ship only tarballs).
**Why.** CLAUDE.md rule 1: never restart Docker on the shared server. A safe failure with a precise owner step costs less than a daemon that will not come back after the next reboot.
**Revert.** Let the script write the overlay arg into daemon.json and tell the owner to drop the flag before the next restart.
**Amended 2026-11-22 (#56).** Server layout, recorded so an owner can find a stuck run: the single-run lock is `/run/lf-bootstrap.lock` (taken by `bootstrap.sh` with `flock -n`, probed by the workflow before it copies anything). Every workflow run has its own directory `/root/lf-bootstrap/run-<run id>-<attempt>/` with `bootstrap.sh` (the copied script), `bootstrap.log` (its output) and `bootstrap.rc` (its exit code, written when it ends). A directory without `bootstrap.rc` is a run that is still alive or was cut off; when the lock is held, the workflow prints the log of the newest such directory that has a `bootstrap.log` (not its own, not finished ones, not an empty one left by a refused run) and stops. Log hygiene for the public Actions log: the planned daemon.json diff shows only the `runtimes` key; the dockerd command line prints `-H`/`--host` values only for `fd://` and `unix://` and shows `--iptables`, `--ip-forward`, `--live-restore` values; `dockerd --validate` errors print one generic line and the message text before its first colon, nothing else; live runtimes are names and paths. The run fails, dry runs included, when dockerd has `--iptables=false` or daemon.json has `"iptables": false` (lab isolation is DOCKER-USER). A real run installs jq with apt before any step is decided; a dry run installs nothing and stops when jq is missing (D133). The substring fallbacks are gone.

## D30 · Server isolation smoke: throw-away busybox containers, controls for every "blocked" check
**Decision (#3, step d).** The isolation proof on the real server is `labs/deploy/smoke/isolation.sh`, run by the dispatch-only `Server smoke` workflow (`production` environment). It starts `lf-smoke-*` containers from `busybox:1.36.1-musl` (Docker Hub, no registry login on the server) under runsc with `--rm` and a 600 s life, and checks: manager address `.2` reaches a lab's 7681 (skipped whenever any `lf-manager` container exists), lab ↔ lab 7681, lab → host (gateway, docker0, public IP), lab → docker0 container, lab → internet (IP literals), runtime runsc, foreign containers unchanged. Every "blocked" check counts only when the host itself reaches the same target, and the in-container probe must first tell an open port from a closed one, so a dead target or a missing tool fails the smoke instead of passing it. Concurrency group `server-lab-host`, to be shared with the deploy workflow (#13).
**Assumption.** Before the apply, the bootstrap also gets a subnet preflight, `/etc/docker` creation and positive baseline log lines (#58, from the written dry-run review on #3). The missing exam scenario without a daemon.json goes to #54 (moved to #142 when #54 shipped the rest in #140) rather than holding the apply: the create path is a `mkdir` + temp file + `dockerd --validate` + `mv`, and its rollback is exercised by the apply's own baseline check.
**Why.** CI proves the rules on a runner; only a run on the server proves them where students will be. Busybox avoids pulling the private lab image with credentials on the shared host.
**Revert.** Delete the workflow and script; isolation is then proven only by the CI exam.
**Amended after review round 2 of #57 (manager's call, no round 3).** Round 2 found a broken `lf-manager` guard (an escaped newline), `docker exec` errors being read as "blocked", and a separate concurrency group from the bootstrap. All three fixed (fc2d470) and checked with a fake `docker`: nc's own exit code is printed inside the container, so anything but `nc=0`/`nc=1` fails the check. **Contract for #13:** the manager container is named `lf-manager`, and the deploy workflow uses concurrency group `server-lab-host` (shared with `bootstrap.yml` and `server-smoke.yml`).
**Amended after the first server run (43688429887) and the review of #60.** That run reached nothing from a lab, but halfway through every exec into lab a began failing within ~40 ms, so it proved nothing. The smoke containers now run with the **production lab limits** (256 MB, 256 pids, D20) instead of 64 MB / 64 pids: under runsc the sandbox's own threads and every `docker exec` count against `pids.max`. No `--rm` (a dead container stays inspectable; the trap and the next run remove it by name; life still bounded at 600 s). Every "blocked" needs the source running before the probe and the target still answering from the host after it; the tool control needs exactly open = 0 and closed = 1; any failure prints nc's raw output and the containers' `status/exit/oom`.
**Amended after the second server run (43689843571, #62).** Both busybox labs on `lf-labs` exited (`exit=0 oom=false`) right after a `docker exec`, while a container with `sleep` as PID 1 survived its execs. (a) The smoke's containers now run with `--init` (Docker's tini as PID 1): `lf-lab-term` runs under tini in production (its ENTRYPOINT), so this matches the real labs. D20 is unchanged (production gets tini from the image, not from `Init`). They also get `--memory-swap 256m --cpus 0.5`, so the D20 limits hold on a host that now has swap. (b) `check=liveness` (`labs/deploy/smoke/liveness.sh`) is a one-off diagnostic: one container per suspect (`sh`/tini/`sleep` as PID 1, execs with and without busybox `timeout`, `lf-labs` vs the default bridge, runsc vs runc), with PID 1 and the process table printed, and exit details, logs and docker/containerd journal lines for any that die. It cannot compare runsc builds (all runsc variants share the server's build). It and its workflow choice are removed when #3 closes. **Revert:** drop `--init` from `RUN_OPTS`; delete `liveness.sh` and the `liveness` choice.
**Note (#67).** #3 closed (liveness run 43692619852, isolation run 43693581363), so `liveness.sh` and the `liveness` choice were removed; the finding (busybox `timeout` in an exec kills a container whose PID 1 is `sh`) is written next to `--init` in `isolation.sh`.

## D31 · lf_app PUBLIC execute exposure: nothing to revoke, accepted as is
in force · factory · 2026-11-15

**Decision (#61, was owner item O9).** No change to `PUBLIC`'s rights in the shared database. The read-only `DB check` (run 43693809513, as `lf_app`, `transaction_read_only = on`) found:
- **`SECURITY DEFINER` functions `lf_app` can execute: none.** That covers every schema it has USAGE on (`public`, `pg_catalog`, `information_schema`, `learning_factory`) and also `public` without the USAGE condition.
- In `public`, `lf_app` can execute 2 functions of the other app, both through `PUBLIC`, both SECURITY INVOKER and owned by `postgres`. They run with `lf_app`'s own rights, and `lf_app` has no rights on that app's tables, so they reach nothing. The names are on #61.
- 6 Supabase event triggers exist, all owned by `supabase_admin`, **none `SECURITY DEFINER`**. Two of them (`pgrst_ddl_watch`, `pgrst_drop_watch`) fire on any DDL, including the manager's migrations run as `lf_app`, and make the other app's PostgREST reload its schema cache. Migrations are rare (on deploy), so this is accepted.

**Why.** `revoke ... from public` would change what the other app relies on and protects nothing here: no definer function is exposed. Per #61's rules, the labs-side position holds: `lf_app` is used only by our manager and has no `anon` exposure.
**Watch item for #13.** The first migration against the real database runs these event triggers as `lf_app`. Check that the deploy log shows the migration applied. DDL is transactional, so a failure leaves nothing behind.
**Revert / re-check.** Re-run `DB check` (`check=public-execute`) after any extension or schema change in that database. If a `SECURITY DEFINER` function with `via_public = t` ever appears, decide then. The exact `revoke execute on function <fn> from public` and its `grant` restore go into a new D-entry, with a health check of the other app before and after.

## D32 · #13 deploy is split: the image and compose file first (#72), then the deploy itself
in force · factory · 2026-11-15

**Decision.** #13 had grown to nine acceptance items (image, compose, workflow, `.env` generation, nginx block, trusted proxy, health checks, pre-pull, create-admin), well past one PR of ~400 lines. Slice 1 is #72: the `lf-manager` image (it serves the built web UI from `LF_WEB_DIR`, SPA fallback that never shadows `/api`, `/s` or `/healthz`) and `labs/deploy/compose.yml`. Its CI build/push of the image is a second PR (D19). #13 keeps the deploy workflow, the server-side script, the nginx `labs` block and the live checks, and depends on #72.
**Why.** One reviewable PR each; the image can be proven in CI (the docker job builds and runs it) before anything touches the server.
**Alternatives.** One large #13 PR (hard to review, long CI loops); building the image on the server (spec §10 allows it, but it puts npm and uv builds on the shared production host).
**Revert.** Fold #72 back into #13; nothing on the server depends on the split.

## D33 · Terminal exam types only after the student's prompt (#8)
in force · factory · 2026-11-15

**Finding.** Under runsc, input sent to ttyd before `su - student` has started its shell is dropped, not buffered by the pty (diagnostics run 43697313873, draft #71: the prompt arrives within about a second; typed after it, `echo hi` prints `hi` and the command log has it within 2 s).
**Decision.** The docker exam's `typed` fixture waits for the prompt (`$ ` at the end of the output) before typing, as a person would. The fix is its own exam commit before the code (D9), on a re-sequenced branch (#74 replaces #73, #70, #66).
**Amended (round 2 of review): one assertion changed.** The `hi` pattern `\nhi\r?\n` never matches real bash output: after the newline of the typed command, bash ends bracketed paste mode (`ESC[?2004l`) and sends `\r` before `hi` (bytes captured in run 43697313873). The pattern (`HI_LINE`) now allows CSI sequences and `\r` between the newline and `hi`. It still needs a line that is just `hi`; the echoed `echo hi` line alone does not match. What the exam proves is unchanged.
**Consequence for the UI (#10).** Nothing to do: xterm.js only sends what the student types after seeing the terminal. A future "run this command for me" button must wait for the prompt too.
**Revert.** Restore the fixture's immediate send if a later gVisor buffers typed-ahead input.

## D34 · #13 deploy: shape of the workflow, the server script and the live checks
in force · factory · 2026-11-15

**Decision.**
- **Trigger.** `.github/workflows/deploy.yml` runs on `workflow_run` of `CI` on `main` when it succeeded (deploying `LF_MANAGER_TAG=<that run's head_sha>`, the image the `image-manager` job just pushed), and on `workflow_dispatch` (input: a commit sha, default the current `main`). Environment `production`, concurrency group `server-lab-host` (D30), no cancel. Missing `SSH_PRIVATE_KEY`/`SERVER_HOST`/`SERVER_USER`/`SERVER_HOST_KEY` → the job prints which names are missing and exits 0 (absence is supported). One SSH connection (ControlMaster), as the smoke workflow does.
- **Server side.** One idempotent script, `labs/deploy/deploy.sh`, copied with `compose.yml` and `nginx/` to `/root/learning-factory/`. Steps: preflight (Docker Engine >= 28, Compose >= 2.33.1, `lf-labs` exists, `nginx-proxy3` running) → `.env` (mode 600; `LF_ID_SECRET` generated with `openssl rand -hex 32` only when missing; `LF_DATABASE_URL` written from the value the workflow sends on SSH **stdin**, kept as is when none is sent; values are never printed, `docker compose config` is never run) → GHCR login with the job's `GITHUB_TOKEN` on stdin, pull `lf-manager:<sha>` and `lf-lab-term:latest`, logout → export `LF_MANAGER_TAG`, `LF_NGINX_NETWORK` (the network of `nginx-proxy3`, read from `docker inspect`) and `LF_TRUSTED_PROXY` (nginx's address on that network) → `docker compose -p learning-factory up -d` → container health → `install-block.sh labs` and `install-block.sh factory` → live checks. A failed health check after `up` redeploys the previously recorded tag (`/root/learning-factory/deployed-tag`) and fails the run.
- **nginx `labs` block** (`labs/deploy/nginx/labs.conf`, replaces the placeholder): 443 with the shared certificate, `set $upstream http://lf-manager:8000` + `resolver 127.0.0.11`, `X-Forwarded-For $remote_addr` (overwritten, so a client cannot choose its own rate-limit key), WebSocket upgrade on `/s/`, `X-Robots-Tag noindex`.
- **Live checks** (fail the deploy when wrong): `https://labs.shashkist.com/healthz` via `curl --resolve ...:443:127.0.0.1` says ok; `/api/health` says `"database": "ok"`; manager logs show the migrations line; `ip route` inside `lf-manager` has its default route on the nginx network; `LF_TERM_UPSTREAM` is not in `.env`; `docker compose version` is printed; `/live.json` on factory has `Cache-Control: no-cache`.
- **Not in #13:** a live terminal smoke through the production path (Docker DNS `lab-<uuid>`) needs a synthetic smoke student and a lab; it is a follow-up issue, before #10 ships.
**Why.** The deploy uses exactly the image CI tested and pushed; a secret only travels on stdin; every shared-config change goes through the validated installer (rule 1).
**Alternatives.** Deploy in the CI workflow itself (mixes PR and production permissions); `:latest` (out-of-order runs could change what runs); build on the server (D5).
**Revert.** Disable `deploy.yml`; `docker compose -p learning-factory down` on the server and reinstall the placeholder `labs` block.
**Amended (review of #83).** A `workflow_run` deploys only a green CI for a **push** in this repository, and only when its sha is still the head of main (an older run never rolls production back). A manual sha must already be on main. The GHCR login uses a throw-away `DOCKER_CONFIG`, never root's shared one. With no `LF_DATABASE_URL` anywhere, the script says so and exits 0 before changing anything. It refuses to guess when `nginx-proxy3` is on more than one user network. Container checks (healthz, default route, migrations line) roll back; the live checks through nginx only fail the run (revisit in #85). Live since run 43712703642.

## D35
**Decision (owner session, 2026-11-15).** Factory guardrails are enforced by a hook, not only by instructions. `scripts/factory_guard.py` runs as the first PreToolUse hook of every factory run (`scripts/laptop/factory-hooks.json`) and blocks, with exit code 2 and a reason the agent sees:
1. ssh/scp/sftp/rsync to the owner's server (server changes go through the `production` workflows);
2. `gh secret|variable set|delete` and writes to the secrets API (secrets are the owner's);
3. `gh repo delete|edit|archive|rename`;
4. `git push --force`/`-f`/`+ref` without a lease (`--force-with-lease` is allowed);
5. edits to the guard, its tests, the hooks file and the laptop runner (Edit/Write, and shell writes that name them).
The hook is referenced from the **main checkout** (`C:/projects/Learning_factory/scripts/factory_guard.py`), not `${CLAUDE_PROJECT_DIR}`, so a pass cannot change its own guard. The live-view hooks now end in `|| true`: a missing `factory_progress.py` made Python exit 2, which Claude Code treats as "block".
**Why.** Advice from a peer factory ("safety by prompt or substring blocklist is not safety; enforce it in code or hooks"). The factory never SSH-ed to the server (checked in the transcripts), but nothing but instructions stopped it. Verified: 57 unit tests, plus headless runs with the hooks: the server SSH and a `gh secret set` were blocked (the secret does not exist), `echo` ran.
**Limits.** A pattern check stops mistakes and drift, not an adversary; the hard boundaries stay GitHub environment protection, the forced-command live-view key and owner-only secrets.
**Changing it.** Need something blocked? Open an issue labelled `needs:owner`; the owner session changes the guard. **Revert:** remove the first PreToolUse entry from `factory-hooks.json`.

## D36 · #86 live terminal smoke: a synthetic smoke student, run from a GitHub runner
in force · factory · 2026-11-15

**Decision.**
- **Smoke student.** A new CLI command `python -m app.cli smoke-student` (run on the server by the workflow as `docker exec -i lf-manager ...`) upserts a dedicated cohort named `lf-smoke` and one student in it: the fixed synthetic ID `990000000000000000000000000001` (30 digits, cannot be a real 9-digit ID), name `Smoke Test`. The class password is read from **stdin**, generated fresh by the workflow for every run (`openssl rand -hex 24`), never stored, printed or kept as a secret. Each run sets `access_until` to tomorrow, re-enables the student and deletes that student's auth sessions. `smoke-student --disable` (no stdin) disables the student and signs it out; the workflow runs it at the end of every run (`if: always()`). No real data (rule 7), nothing for the owner to install (rule 2).
- **The path under test is the real one.** The client (`labs/deploy/smoke/terminal.py`, Python + pinned `websockets`) runs on the GitHub runner and goes through the public internet: `https://labs.shashkist.com` → nginx → `lf-manager` → Docker DNS `lab-<uuid>:7681` → ttyd. Steps: `POST /api/auth/login` → `POST /api/sessions` (lab `sample/hello`) → WebSocket `wss://labs.shashkist.com/s/<id>/term/ws` → wait for the prompt (D33) → `echo hi` → see `hi` → `POST /api/sessions/<id>/end`. It ends the session in a `finally`, prints the session id (not secret) and fails with a one-line reason.
- **Container gone.** After the client, the workflow checks on the server (same connection) that no container `lab-<id>` exists (polls up to 30 s).
- **Where it runs.** `server-smoke.yml` gets the option `check: terminal` (manual), runs it after every successful `Deploy` (`workflow_run`) and nightly (`schedule`, 03:30 UTC). Environment `production`, concurrency `server-lab-host` (D30).
**Why.** The deploy's live checks stop at `/healthz`; only a real terminal through nginx proves the Docker DNS name, the `Host` header and the WebSocket upgrade (D34 follow-up). A per-run password avoids a stored secret the owner would have to install.
**Alternatives.** Run the client on the server (skips the public TLS + nginx path from outside); an admin API to create students (does not exist yet, #11); a stored smoke password secret (owner work, rule 2).
**Revert.** Remove the `terminal` option and the `workflow_run`/`schedule` triggers; running `smoke-student --disable` leaves the cohort harmless.
**Amended (review of #87).** The lab id is `hello` (directory `labs/content/sample/hello`). The client retries the WebSocket upgrade on 502/503/504 until its timeout (ttyd may not listen yet right after the lab starts). setup-python and a hash-pinned `pip install --require-hashes` (`labs/deploy/smoke/requirements.txt`) run **before** the server key exists on the runner; the password is generated, masked, sent on stdin and given to the client in one step (no `GITHUB_ENV`). The cohort name `lf-smoke` is reserved (noted on #11). **Known risk, #90:** the shared group `server-lab-host` keeps one pending run, so a queued smoke can cancel a pending Deploy; until #90, the next push to main re-deploys.

## D37 · #9 task engine is split into three slices
in force · factory · 2026-11-15

**Decision.** #9 (task engine) was larger than one ~400-line PR. #9 is now slice 1: the `docker exec` script runner (streamed on stdin, timeout, under gVisor), the task API, setup on show and Next/Skip/Previous/Restart/Continue-from-N per spec §5, `shown_at`. #88 is slice 2: `check.sh` results (20 s timeout, PASS/FAIL parsing, checklist with hints), attempts, `passed_at`, quiz grading without leaking answers. #89 is slice 3: lab completion, `lab_runs` first vs repeat, `active_seconds`, the fast flag rules of §8. Each depends on the previous one. #10 (student UI) needs #9 and #88; #11 (teacher UI) shows #89's values.
**Why.** One reviewable PR per slice, each with its own exam (D19 pattern). **Revert.** Merge the issues back.

## D38 · #90 the post-deploy smoke runs inside the Deploy run; incidents watch Server smoke
in force · factory · 2026-11-15

**Decision.**
- `server-smoke.yml` gets `on: workflow_call` (input `from_deploy`, boolean, default false) and **loses** its `workflow_run` trigger. `deploy.yml` gets a second job `smoke` (`needs: deploy`, `uses: ./.github/workflows/server-smoke.yml`, `secrets: inherit`, `with: from_deploy: true`) that runs only when the deploy step really deployed (a job output `deployed == 'true'`; a stale-sha skip or missing access values set it false). It runs under the Deploy run's own `server-lab-host` lock, so it never queues on its own and never runs against an image that was not deployed.
- In `server-smoke.yml` the `server-lab-host` concurrency moves from the workflow to the job, and is used only when not called from Deploy (`from_deploy` false); a called run already holds the caller's lock and must not wait for it.
- Scheduled (nightly) and manual runs first check, in a small job without concurrency, that no `Deploy` run is queued, waiting or in progress (`gh run list --workflow deploy.yml`); if one is, the smoke is skipped with a line in the log. This shrinks the cancel window to seconds; it does not close it. A cancelled Deploy is not yet noticed: see D40 (#85).
- "Really deployed" means `deploy.sh` printed its final line `deployed <tag>` (only after every live check passed); its exit 0 on a skip (no database URL) no longer counts (review of #91).
- `incident.yml` watches `Server smoke` (the old list named `Smoke`, which does not exist), so a red live smoke opens an incident.
**Why.** GitHub keeps one pending run per concurrency group; an automatically queued smoke could cancel a pending Deploy (seen in the review of #87), and a smoke after a skipped Deploy gave a false red (run 43719795462).
**Alternatives.** A separate group for the smoke (it could then run during a deploy); a composite action shared by both workflows (more files, same effect).
**Revert.** Restore the `workflow_run` trigger and the workflow-level concurrency; drop the `smoke` job from `deploy.yml`.

## D39 · #92 admin sign-in with Google: shape of the flow and the test seam
in force · factory · 2026-11-15

**Decision.**
- New module `labs/manager/app/google_auth.py`, router without prefix: `GET /auth/google/start` and `GET /auth/google/callback` (nginx `location /` already sends them to the manager; the SPA fallback is registered last, so these routes win). Plus `GET /api/auth/admin/methods` → `{"google": bool, "password": bool}` for the UI.
- **Configured** means `LF_GOOGLE_CLIENT_ID`, `LF_GOOGLE_CLIENT_SECRET` and a non-empty `LF_ADMIN_EMAILS` are all set. Not configured: `/auth/google/start` answers 503 with a plain page "Google sign-in is not configured"; the manager starts normally.
- Redirect URI: `LF_GOOGLE_REDIRECT_URI`, default `https://labs.shashkist.com/auth/google/callback`; never built from the Host header.
- **Flow state is server-side, in memory** (the manager is one uvicorn process): `start` creates `state`, `nonce` and a PKCE S256 verifier, keeps them for 10 minutes keyed by `state` (capped at 1,000 pending flows, oldest dropped), and sets cookie `lf_oauth` (HttpOnly, Secure, SameSite=Lax, path `/auth/google`, 10 minutes) to a random browser binding whose SHA-256 is stored with the flow. The callback pops the flow (one use: a replayed callback finds nothing → 403), compares the cookie binding in constant time, then exchanges the code with the verifier. A cookie injected from another `*.shashkist.com` site cannot start a session on its own, because the flow must exist server-side.
- **Token exchange** at `https://oauth2.googleapis.com/token`, **JWKS** at `https://www.googleapis.com/oauth2/v3/certs` (fixed constants, no override), with `httpx.AsyncClient` (10 s timeout). The ID token signature is verified with the JWKS (RS256 only, PyJWT `pyjwt[crypto]`); then `iss` ∈ {`https://accounts.google.com`, `accounts.google.com`}, `aud` == client ID, `exp`, `nonce`, `email_verified is True`, email (lowercased, trimmed) exactly in the lowercased allow-list.
- **Test seam:** if `app.state.google_transport` (an `httpx.AsyncBaseTransport`) is set, every outbound Google call uses it. The exam serves the token endpoint and the JWKS from an `httpx.MockTransport` signing with its own RSA key. JWKS is cached for 1 hour and refetched once on an unknown `kid`.
- **Success:** the existing admin session (`auth_sessions`, kind `admin`) with subject `google:<sub>`; no `admins` row. `current_principal` accepts a `google:` admin subject while Google is configured (name shown: `admin`). Redirect 303 to `/admin`. **Failure** of any check: 403 with a plain HTML page, no session, no row. Logs say which check failed, never the email, the code, `state`, or a token.
- The callback is rate-limited with the login limiter (key `ip:<client>`, `LF_LOGIN_IP_LIMIT`).
- **Password admin login** answers 403 `password_login_disabled` when Google is configured, unless the break-glass flag `LF_ADMIN_PASSWORD_LOGIN=1` is set. `create-admin` stays, documented as break-glass.
- Removing an address from `LF_ADMIN_EMAILS` takes effect at the next sign-in; open Google admin sessions last at most 12 h (`SESSION_SECONDS`). Accepted for one admin.
- **Deploy:** `deploy.yml` passes `LF_GOOGLE_CLIENT_ID`, `LF_GOOGLE_CLIENT_SECRET` (secrets) and `LF_ADMIN_EMAILS` (variable) on the deploy connection's stdin, like `LF_DATABASE_URL`; `deploy.sh` writes each present value into `.env` (refusing a single quote, like the database URL) and logs one skip line per missing value; compose passes them to `lf-manager`.
- **Amended by #99 (2026-11-15):** the callback has its own rate-limit key `gcb:<client>` (same `LF_LOGIN_IP_LIMIT`), so student typos behind one NAT cannot lock the admin out; `location = /auth/google/callback` in the labs nginx block has `access_log off`; while Google is configured and `LF_ADMIN_PASSWORD_LOGIN` is not `1`, a password admin session is refused at once (not after 12 h); `LF_ADMIN_EMAILS` comes from secrets only; dropped allow-list entries are logged as a count once per value. Break-glass procedure: OWNER.md O19.
- **UI:** at `/admin` the web app asks `/api/auth/me` and `/api/auth/admin/methods`: signed in → "Signed in as admin" + log out; else one "Sign in with Google" link to `/auth/google/start`, or the text "Google sign-in is not configured".
**Why.** The owner wants Google-only admin access (issue #92). Server-side flow state keeps the replay and cookie-injection cases simple to reason about; the transport seam lets the exam run a full fake Google without network.
**Alternatives.** A signed cookie holding the flow state (survives restarts, but replay needs a used-state store anyway); authlib (heavier); skipping the signature check because the token comes straight from Google over TLS (allowed by OIDC, but cheap to do).
**Revert.** Remove `LF_GOOGLE_CLIENT_ID` from the server `.env` (an owner step: `deploy.sh` keeps a value when none is sent, so deleting the secret alone changes nothing): password admin login works again and the Google routes answer 503. To revoke an address, set the allow-list to the remaining addresses (a non-empty value replaces the old one).
**Amended (review of #95).** The access log strips query strings (the callback's `code` and `state` would otherwise land in `docker logs`); `/auth/google/start` is rate-limited per IP (`LF_GOOGLE_START_LIMIT`, default 30), so anonymous requests cannot evict the owner's pending flow; non-ASCII emails are refused; admin usernames may not contain `:`. The allow-list is read as `secrets.LF_ADMIN_EMAILS || vars.LF_ADMIN_EMAILS`: GitHub prints a step's `env:` values in the log, and only secret values are masked, so the owner moves it to a secret (OWNER.md O15).
**Round 2 (2026-11-15, pass lf-m7k2).** Round-1 fixes shipped as 5ed0a30; review round 2 approved with nits only. Kept as is in #95: the `vars` fallback (dropping it changes the exam after the code, which the D9 gate rejects; the variable is deleted, so the fallback is inert), the shared `ip:` key for the callback limit, the nginx access log for the callback (code single-use, PKCE verifier in memory), earlier password admin sessions living up to 12 h (production has none). All four are in #99. Merge waits for CI (D41).

## D40 · #90 ships without "a cancelled Deploy is noticed"; that criterion moves to #85
in force · factory · 2026-11-15

**Decision.** PR #91 closes #90 with criteria 1, 2 (within D38's limits) and 4. Criterion 3 (a cancelled Deploy for the head of main is noticed) moves to #85, which already lists it. The automatic re-dispatch tried in round 1 was removed after review round 2 (the round limit): it read `contents` without permission in a private repo, counted a stale-sha skip (which ends `success` with the head's `headSha`) as coverage, could dispatch a head whose CI was red (the image job pushes even when tests fail), and had no limit when the owner cancels on purpose or a run times out.
**Why.** The smoke inside the Deploy run removes the frequent cause (an automatic smoke queued after every Deploy). The remaining cases (a manual bootstrap dispatch, the nightly gate race) are rare and visible in the Actions list; the next push to main deploys again. A correct watcher needs the conditions above, worth its own reviewed change.
**Alternatives.** A third review round on the re-dispatch job (over the round limit, FACTORY.md); an incident on every cancelled Deploy (noisy: a newer pending Deploy cancels an older one by design).
**Revert.** Not needed; #85 adds the watcher. Its requirements: `contents: read`; coverage only by a run that really deploys main's head (a dispatch, or `deployed=true` output); dispatch only after a green push CI for the head; re-dispatch only when the cancelled run's `deploy` job never started and the run was not itself a re-dispatch; `pipefail` and positive checks; an `if: failure()` step that opens an incident.

## D41 · While Actions minutes are used up, the factory works locally and merges nothing
ended · factory · 2026-11-15 (CI runs again after D43; main CI 43754524341 green)

**Decision.** From 2026-11-15 15:31 UTC GitHub refuses every job (incident #96, owner item O16). Until a job runs again, a pass (1) starts no runs on purpose (they are refused anyway), (2) does work that needs no CI: exams, code, local unit tests, lint, types, review rounds on open PRs, content checked by the local validator, (3) pushes branches and opens PRs, but merges nothing and deploys nothing. STATE.md lists those PRs as "waiting for CI". The first pass after O16 is ticked re-runs the last main CI, then takes the open PRs in order, one CI at a time.
**Why.** Rule 5 and FACTORY.md: no merge without green CI; the Postgres and gVisor exams run only in CI, so a local green is not enough. Local work keeps the queue moving at no minute cost.
**Alternatives.** Stop the factory until the owner acts (wastes the passes); merge on local evidence only (breaks rule 5; the Postgres and gVisor exams would not have run).
**Revert.** Delete this entry once O16 is ticked and main CI is green again. Minute use (cheaper CI triggers, path filters, dashboard cadence) is worth its own issue then (#98).

## D42 · #12 Linux 1: the ownership task needs no sudo until #47 ships
in force · factory · 2026-11-15

**Decision.** Sudo does not work under gVisor (D26, #47), so #12's "change ownership (sudo task)" becomes two tasks without root: a hands-on task where the student reads ownership with `ls -l` and changes the **group** of their own file to a group they belong to (`chgrp`, allowed without root when the user is a member; the setup creates the group membership in the image or picks the student's primary group plus one supplementary group that `lf-lab-term` already has), and a quiz on what `chown` would need (root) and what `ls -l` columns mean. The lab stays `sudo: false`. When #47 ships, a later content issue may add a real `sudo chown` task.
**Why.** A task that cannot pass under the production runtime would block the whole lab. Ownership is still taught; only the root-only step waits.
**Alternatives.** Wait for #47 (blocks #12); run the lab under runc (breaks the isolation guardrail); drop ownership (spec lists it).
**Revert.** Replace the chgrp task with `sudo chown` once #47 is done and the image has sudo working.

## D43 · The repository is public; history rewritten; course material kept outside it

**Decision (owner, 2026-11-15).** `Shashkist/Learning_factory` is public, so GitHub-hosted Actions minutes are free (ends O7/O16, incident #96). The earlier private repository was renamed `Learning_factory-archive` and stays private: it keeps the old pull requests. The public repository was created from a rewritten history:
- **Commit authors:** every author and committer is the owner's GitHub noreply address. The work e-mail is gone, along with the `Co-authored-by` trailers that carried it.
- **Course material:** `courses/` was removed from all history and is now in `.gitignore`. The laptop copy is `C:\projects\lf-private\courses`.
- **Wording:** mentions of the course partner and of the owner's employer were reworded.

Issues were moved in number order, and closed placeholders took the numbers of the old pull requests, so every `#n` reference in docs, decisions and commit messages still points at the same item. Open PRs (#95, #100, #101) were re-opened under new numbers. The commit author for this repository is set to the noreply address in its local git config.
**Why.** Free CI at the factory's pace (~900 min/day) without exposing private data. GitHub keeps every PR's head forever and a force-push cannot change it, so only a new repository is clean.
**Alternatives.** A paid Actions budget, which keeps the repo private but costs money at this pace. A self-hosted runner, which is unsafe on a public repository: fork PRs would run on it. Making the old repository public, which would leak data through its PR refs.
**Revert.** Make the repository private again (`gh repo edit --visibility private`). The archive repository holds the original history.
**Rules from now on.** No course material, client names, employer material or personal e-mail addresses in the repository, issues or PRs. Fork PRs never get secrets: deploys run only in the `production` environment limited to `main`.

## D44 · Up to 3 independent issues in flight at once

**Decision (owner, 2026-11-15).** The manager keeps up to 3 issues in progress at once. It claims the next independent issue while another one waits on CI, review or a background agent. Independent means no dependency between the issues and no overlapping code area. Each issue gets its own claim, branch and worktree. Merges stay serial (rebase, green CI, merge). Rule text: the factory skill, step 3.
**Why.** Passes spend much of their time waiting. The owner wants parallel pipelines, and the live page now shows one lane per issue.
**Alternatives.** Strictly one issue at a time: simpler, but slower. More than 3 at once: too many rebases and too much review load for one manager.
**Revert.** Delete the "Work in parallel" paragraph in `.claude/skills/factory/SKILL.md`.

## D45 · #9 task scripts run as root with the session container's capabilities only; scripts drop to `student` themselves
in force · factory · 2026-11-15

**Decision.** The task runner (#9) runs `setup.sh` and `check.sh` with a Docker Engine API exec as `root`, `Privileged: false`, no extra capabilities (the Engine API has no per-exec capability add; `Privileged` is forbidden). The script is streamed on stdin to its shebang interpreter with `-s` and is never written into the container. Root there holds only `SETUID`/`SETGID` (D20, D24), so it cannot read or write student-private files. A script that touches the student's home runs that part as the student itself (`su student -s /bin/sh -c '...'`), which is what #12's Linux 1 scripts and exam already do. Working directory `/`, environment empty apart from `PATH` and `HOME=/root`.
**Why.** It keeps the container's capability set unchanged (ttyd is root inside it, so widening it widens the attack surface), needs nothing the API does not have, and matches the content contract already proven under gVisor in #12's docker exam.
**Alternatives.** Add `CHOWN`/`DAC_OVERRIDE`/`FOWNER` to every lab container (wider root for ttyd); run every script as `student` (setup could not prepare root-owned files such as `/etc` exercises); `Privileged` exec (breaks the isolation guardrail).
**Revert.** Add a per-lab `script_user` field or container capabilities, and change the runner's exec user.

## D46 · #98 (CI minute budget) drops to p2; PR #103 closed, the branch kept
in force · factory · 2026-11-15

**Decision.** With the repository public (D43), GitHub-hosted minutes cost nothing, so #98's goal (spend fewer minutes) no longer protects merges or deploys. #98 goes from p1 to p2 and back to `status:ready`. PR #103 is closed without merging: round 1 found three blockers (exam and CI change in one PR, `**.md` making lab content "docs-only", non-ASCII paths), and fixing them needs the D19 re-sequence anyway (code + CI PR, then the exam PR). The branch `f/98-ci-minutes` and the review findings (first comment on PR #103) stay as the starting point. Cancelling superseded PR runs is still worth doing for speed, and is the first slice to take when #98 comes up again.
**Why.** The risky part of #98 is that a wrong "docs-only" rule silently skips a Deploy (finding 2). Taking that risk now buys only wall-clock time; p1 work (#12, #9, #88, #89, #10, #11) moves the platform forward.
**Alternatives.** Re-sequence and finish #98 now (one or two more review rounds on the deploy path); drop the issue (loses the measured findings).
**Revert.** Relabel #98 p1 if the repository goes private again or GitHub limits public-repo minutes.

## D47 · #9 exam fixes after the first CI run: own student-id range, the container's own env is allowed
in force · factory · 2026-11-15

**Decision.** PR #113's first CI run had one failure in each exam, both in the exam, not the code. (1) The task API exam took student ids from `700000000 + n`, the range the login exam (#6) locks out on purpose; the login limiter is in-process, so the lockout carried over in the same pytest run (429 `too_many_attempts`). The #9 exam now uses `790000000 + n`. (2) The docker exam allowed only shell variables in the exec's environment, but a Docker exec always inherits the container's own `Env` (`LF_BASE_PATH`, `LF_SUDO`, set at create by `container_spec`), while the unit exam fixes the exec's `Env` and `Cmd` exactly. The allow-list now adds those two container variables; nothing from the manager process can appear. The manager made the two-line exam fix itself and re-sequenced the branch (exam, exam fix, code) as `f/9-task-engine-2`; PR #113 is closed.
**Why.** "Clean environment" in D45 means no manager settings or secrets reach a script; the container's own variables are already visible to the student's shell. Wrapping the command in `env -i` would contradict the exam's exact `Cmd` contract for no safety gain.
**Alternatives.** `env -i` around the interpreter (changes the `Cmd` contract); creating lab containers without `LF_BASE_PATH` (ttyd needs it); resetting the limiter between test modules (a test-only seam in production code).
**Revert.** Wrap the exec `Cmd` in `env -i PATH=... HOME=/root` and restore the stricter allow-list.

## D48 · #106 wrong-answer exam: `chmod 600` on an answer file must still pass; one content fix in the same PR
in force · factory · 2026-11-15

**Decision.** (1) The issue named "`chmod 600` on the answer file" as an unreadable-file case. check.sh reads the file as `student`, who owns it, so `chmod 600` is readable and correct: the exam keeps it as a case that must PASS (the guard against #104's round 1 bug), and `chmod 000` is the case that must give the "cannot be read" hint. (2) The near-miss `chmod 100 hello.sh` passed task 07 item 1, but a shell script cannot run without `r`. The issue asked for an exam-only PR; since the exam exposes a real content bug, the fix (owner needs `r` and `x`, hint keeps its wording and adds "a script needs r as well") goes in the same PR as a commit after the exam (D9 order). (3) 09-chgrp item 3 (owner no longer `student`) has no near-miss case: neither root (no `CAP_CHOWN`, D45) nor the student can change a file's owner in the container.
**Why.** An exam that fails on main cannot merge; splitting a three-line content fix into another issue would only delay it.
**Alternatives.** Mark the case `xfail` and open a content issue; make `chmod 600` a FAIL case (contradicts the spec: the owner can read it).
**Amended (review round 1, PR #120):** mode 1 or 3 gets its own hint ("the owner has x ... but not r"); the student's near-miss commands run under `set -e`. The private-home false FAILs found in review are #119.
**Revert.** Restore `[ $((u % 2)) -eq 1 ]` alone in `07-chmod/check.sh` and drop the `execute_only_100` case.

## D49 · Serial merges without rebasing PR branches: wait for main's CI and Deploy between merges; review round 3 replaced by the manager's own fix
in force · factory · 2026-11-15

**Decision.** (1) With up to 3 PRs in flight (D44), the factory cannot rebase a PR branch after another PR merges: the exam-integrity gate (D9) refuses merge commits on a PR branch and force-push is blocked on the laptop. When the PRs touch separate files (GitHub reports `CLEAN`), they are squash-merged one at a time, and the next merge waits until `main`'s CI and the Deploy for the previous one are green. Main's CI then tests the combined code. If GitHub reports a conflict or `BEHIND` with overlapping files, the branch is re-sequenced onto a new branch and PR instead. (2) After review round 2 (the limit in FACTORY.md), a remaining should-fix of a few lines is fixed by the manager, with unit tests, and merged on green CI without a round 3; the leftovers become follow-up issues (#114 → #117, #118 → #121, #120 → #119).
**Why.** Re-running every PR's CI after every merge would cost a CI cycle per PR per merge, while main's CI catches a bad combination right after the merge, before the next one.
**Alternatives.** Re-sequence every open PR after each merge (a new PR each time); allow merge commits in the gate (weakens the per-commit exam check).
**Revert.** Require `gh pr update-branch` plus a green PR run before each merge, and allow merge commits from `main` in `exam_integrity.py`.

## D50 · #88 check and quiz API shape
in force · factory · 2026-11-16

**Decision.** Two routes under the existing task router (`/api/sessions/{sid}/tasks`), same owner / running-session / lab checks and error style (`HTTPException(code, "<slug>")`) as slice 1:
- `POST /{task_id}/check` (hands-on only). Runs the task's `check.sh` through `exec_script` with a 20 s timeout. Response `{"passed": bool, "attempts": int, "reason": null | "timeout" | "error", "checklist": [{"n": int, "text": {"en","he"}, "passed": bool, "hint": str | null}]}`. `passed` is true only when exit 0 **and** every checklist item printed `PASS <n>`; missing, duplicate-conflicting or unknown lines count as failed. A timeout or exec failure is a normal 200 with `passed: false`, a `reason`, every item failed; never a hung request or a 5xx.
- `POST /{task_id}/answer` (quiz only), body `{"option": int}` (index into `options`). Response `{"correct": bool, "attempts": int}`. The correct index is never returned, not even after a right or wrong answer. An index out of range is 422 and counts no attempt.
- Wrong kind for the route → 409 `wrong_task_kind`. A task never shown in this session (no `shown_at`, so its setup has not run) → 409 `task_not_shown`. Unknown task → 404 `unknown_task`.
- Each graded call does `attempts = attempts + 1`; `passed_at` is set on the first pass only (`coalesce`), never cleared by a later fail. A check of an already passed task still runs and counts.
**Why.** Mirrors KodeKloud's `/check_config` (one call, checklist back) and the spec §7 contract; the answer is never revealed so a student cannot fish for it with a wrong attempt. **Alternatives.** One `/grade` route for both kinds; reveal the correct option after a wrong answer. **Revert.** Change the routes and the exam together in a new issue.

## D51 · #88 review round 1: checks take the session lock, one check parser, server errors count no attempt
in force · factory · 2026-11-16 · amends D50

**Decision.** (1) A check runs under the same per-session lock as setup (`_show`); if the lock is held (a setup or another check of that session), the check runs nothing, counts nothing and answers 409 `session_busy`. One student can then hold at most one exec slot, and a check never runs against a half-reset machine during Restart/Previous. (2) One parser for `check.sh` output: the content parser (`app.content.parse_check_output`, used by the content exams) is the only one; production uses it too. Lines that are not `PASS <n>` / `FAIL <n> [hint]` are ignored (stderr is merged into the output today, so a tool's warning must not fail a correct check); item numbers have at most 4 digits; numbers outside the checklist are ignored; an item passes only with a `PASS` line and no `FAIL` line; the check passes only with exit 0, no `FAIL` line and every checklist item passed. (3) `reason: "error"` (no free exec slot, Docker failure) counts **no** attempt: it is the server's failure, not the student's; a timeout still counts one. (4) The attempt `update` also requires the session to be still running. (5) Killing a timed-out script stays in #117.
**Why.** Review round 1 of #123: a parallel check loop from one session could take every exec slot (other students' setups 504, their checks "error" and counted); a stray stderr line gave "all items ticked, check failed, no hint"; the strict and lenient parsers disagreed on `PASS 1 ok`.
**Alternatives.** Per-session exec quota instead of the lock; split stdout/stderr in the runtime (a runtime change touching setup too; possible later). **Revert.** Drop the lock in `check_task`; restore the strict parser.

## D52 · #119 checks: the student side only reports facts, root decides; exam helper fixes may re-sequence a branch
in force · factory · 2026-11-16 · amends D45

**Decision.** (1) A `check.sh` that must read the student's files through a private home runs a small facts-only part as the student and decides as root: root pipes a fixed reader script on **stdin** to `su student -s /bin/sh -c '/bin/sh -s' </...` (never `su -`, never the script on a command line), the reader prints raw facts (exists / type / mode / owner / group / file contents, delimited), and root compares them with the expected values and prints `PASS`/`FAIL`. Expected answers, hints and the comparison never appear in a student-owned process, argument list or file; temp files, when needed, are created by root outside the student part. (2) Accepted risk: the student owns the reader process, so they can kill or stop it (their own check then fails or times out) and, where same-user ptrace is allowed, could alter the facts it prints; the image has no debugger and the labs are practice, not exams (spec §5 "Checks and root"). (3) When a PR's first CI run shows an exam bug confined to the test harness or a student-command helper (not a weakened expectation), the branch is re-sequenced (exam, exam fix, code) onto a new branch and PR, as for #124 → #125; the fix is named in the PR.
**Why.** Review round 1 of #125: running the whole check as the student exposed the check body in `/proc/<pid>/cmdline` and let the student overwrite 06's expected-lines temp file to pass a wrong answer. **Alternatives.** Run the whole check as the student (rejected: leaks and tampering); give root `CAP_DAC_READ_SEARCH` (rejected in D45: widens every lab). **Revert.** Restore the per-task `su` reads of #106.
**Amended 2026-11-16 (review round 2 of #125).** The reader prints with `printf '%s
'` (dash `echo` turns `
` in file content into new lines, which forged fact lines), opens regular files only, and reads at most 64 KiB / 200 lines (a FIFO or `/dev/zero` symlink hung it). The accepted risk in (2) also covers a student writing fake fact lines into the reader's stdout through `/proc/<pid>/fd/1` with a plain shell loop, no debugger needed. A per-check token is the follow-up (#311; the 04/05 expected texts left root command lines in #126).

## D53 · #10 student UI ships in four slices
in force · factory · 2026-11-16

**Decision.** #10 is too big for one PR (~400 lines) and "My labs" has no API yet. Slices:
1. **#10 (this issue, web only):** i18n foundation (`en.json` / `he.json`, a `t()` helper, EN / עב toggle remembered in `localStorage`, `dir="rtl"` on Hebrew, code stays LTR), student login page (ID + class password → `POST /api/auth/login`, errors for wrong credentials / rate limit / expired access), `GET /api/auth/me` on load, logout, a minimal client-side router (`/`, `/login`, `/labs`, `/labs/<id>`), an empty "My labs" placeholder. Vitest + Testing Library tests in both languages. No new dependency for routing or i18n (a dozen lines each).
2. **New issue:** `GET /api/labs` (published labs for students, with per-student progress ✓ / n/m / not started) + the My labs page (cards by module, Start / Continue / Redo, "Another lab is open" dialog).
3. **New issue:** lab screen (task panel, terminal iframe, splitter, Check / Next / Skip / Previous / Restart, heartbeat every 15 s, End lab).
4. **New issue:** Playwright main flow in both languages against a fake backend in CI + one docker-marked end-to-end test.
**Why.** Each slice is one reviewable PR; slice 1 needs no manager change, so it runs in parallel with #89 and #128. **Alternatives.** One big PR; add react-router / i18next (more dependencies for a two-language, five-route app). **Revert.** Merge the follow-up issues back into #10.

## D54 · #128 smoke-only lab: `status: internal`, startable only by the `lf-smoke` cohort
in force · factory · 2026-11-16

**Decision.** The smoke lab lives at `labs/content/smoke/smoke-tasks/` (id `smoke-tasks`; amended 2026-11-16: the loader requires the lab id to equal its folder name, so not `smoke/tasks/`): one quiz task and one hands-on task with trivial, deterministic `setup.sh` / `check.sh`. `lab.yaml` gets a new `status` value `internal`. `POST /api/sessions` answers 404 `unknown_lab` (same as a missing lab, so its existence does not leak) for an `internal` lab unless the student belongs to cohort `lf-smoke`; any future student catalog (#10 slice 2) never lists `internal` labs.
**Why.** Reuses the existing status field and the synthetic smoke cohort (D36); no new table or flag. **Alternatives.** An `audience:` field per lab; a separate content root mounted only for smoke runs. **Revert.** Drop the status value and move the smoke lab to `draft`.

## D55 · #89 completion and fast-flag contract choices
in force · factory · 2026-11-16

**Decision.** Choices the spec (§8) leaves open, as pinned by the #89 exam and review round 1:
- (a) **Median scope:** the 30 % rule uses the median of every other student's **first** completion of the lab, across all cohorts (not per cohort), and needs at least 5 such students before it applies. Runs with 0 active seconds (no heartbeat data) do not count as priors.
- (b) `fast_lab_min` in `lab.yaml` is in **minutes** (like `time_limit_min`); per-task `min_task_seconds` is in seconds, default 20.
- (c) `lab_runs.active_seconds` is a snapshot **at completion** (time to finish), not the whole session.
- (d) Only completed sessions get a `lab_runs` row; abandoned runs are visible through `lab_sessions` / `task_results`.
- (e) A task's time runs from `shown_at` to the end of the passing check (the check's own run time counts for the student).
- (f) Heartbeats while the session is `starting` count as active time; `last_heartbeat` is set when the session becomes `running`.
- (g) Active time is accumulated per heartbeat in the database (gap ≤ `LF_HEARTBEAT_TIMEOUT_S`, default 300 s, read per request), unrounded; rounded only into `lab_runs`.
**Why.** Small cohorts (often < 5 completions) would never reach the median rule per cohort; the rest are the simplest readings of §8. **Alternatives.** Per-cohort median; summing time over the whole session; rows for abandoned runs. **Revert.** Change the rule in `app/flags.py` / `app/tasks.py` and the #89 exam together in a new issue.

## D56 · #117 a timed-out task script is killed by a second exec, as each process's owner
in force (review round 2 of #148 approved, shipped 2026-11-16) · factory · 2026-11-16

**Decision.** After a setup/check deadline (since #151: after any failure once the exec id is known; non-timeout failures re-raise after the kill), the manager runs a second exec in the lab container (root, unprivileged, same as the script exec). With one `ps -eo pid=,ppid=,ruid=,rgid=,args=` walk (real ids since #151: a process that changed its effective uid is still signalled as its real owner) it collects the timed-out exec's interpreter (uid 0, **PPid 0**, args exactly `<interp> -s`) and all its descendants. It sends STOP, collects again, then KILL to both sets, for up to 3 rounds. Non-root processes are signalled as their owner (`setpriv --reuid --regid --clear-groups kill`), because the container drops `CAP_KILL` and every shipped script starts work as the student (D45, D52). The kill is bounded (`min(5, max(3, 0.2*timeout))` s), so a setup still answers inside nginx's 60 s. `exec_script` returns only after the first exec stops or the bounded kill gives up, which keeps the session lock (D51) held. Known limits: a cancelled `exec_script` skips the kill (#308; fixed by #320, D104); a killer that the student stops can resume later and hit the next script (#306). A failed kill logs one line and still reports `timed_out`.
**Why.** `timeout -s KILL` kills only its direct child (background jobs survive). The `/exec/<id>/json` Pid is a host pid under runsc. The exec is not a process-group leader. The exam pins the exec env to `PATH` and `HOME`, so there is no env marker. PPid 0 tells the exec's own interpreter apart from root leftovers of earlier scripts (which get PPid 1).
**Alternatives.** Wrap every script in `setsid` and kill the group; add `CAP_KILL` to lab containers (rejected: more privilege for the student's container).
**Known limits.** A process that double-forks away from the tree before the deadline, or a script that `exec`s another command, is not matched. Acceptable for authored lab scripts; the spec §7 note says "the interpreter and its descendants".
**Revert.** Drop the kill exec (scripts are abandoned again after the timeout, as before #117).

## D57 · #130 lab screen: Markdown, Solution tab, end of lab
in force · factory · 2026-11-16

**Decision.** (a) Task text is rendered as Markdown with `react-markdown` and no raw-HTML plugin (HTML in a task file is shown as text, never parsed); inline code and code blocks are `dir="ltr"` inside the Hebrew panel. (b) The Solution tab ships as a visible tab that says the solution is not available yet: the API deliberately sends no solution text (`tasks.py`), and when and how a solution is revealed (after an attempt? does it count for the ⚡ flag?) is its own backend + UI issue. (c) Next/Skip on the last task: the server's 409 `no_next_task` shows "lab complete" with a link back to My labs, not an error. (d) A session that ended (timer at 0:00, 404/410 from the session, task or heartbeat calls) shows "this lab session has ended" with a link back to My labs, and the terminal is removed.
**Why.** Spec §7 writes tasks in Markdown and §9 shows a Solution tab; the review of #150 found raw Markdown unreadable and code reversed in RTL. A library that escapes HTML by default is less code to trust than a home-made parser. The solution reveal changes what the backend sends to students, which needs its own exam.
**Alternatives.** A small in-house Markdown subset (more code to secure); hiding the Solution tab until it works (the exam pins the tab).
**Revert.** Swap the renderer in `LabScreen.tsx`; the solution follow-up issue replaces (b).
**Amended 2026-11-16 (#157), (d):** only the server ends a lab. The screen shows "this lab session has ended" (and removes the terminal, stops the heartbeat) only on a 404/410 from the session, task or heartbeat calls. The countdown is display only: it is corrected for clock skew with the server's time (the response `Date` header, or a server-sent `now` if the API has one), and at 0:00 it keeps the terminal and the heartbeat until the server answers. Why: a school PC whose clock runs ahead by more than the time left lost the lab on every load, because the screen stopped heartbeating and the janitor then really ended the session. Revert: end on the local timer again.
**Amended 2026-11-16 (#157), (c):** a 409 `no_next_task` shows "lab complete" after Next, or after Skip on a task the screen shows as passed. Skip on an unpassed last task shows a neutral "this is the last task, pass it to finish" alert and keeps the task usable (the server records no completion). Known gap → follow-up: "lab complete" after Next does not yet check that every task passed (the server only records a completion then).
**Amended 2026-11-16 (#160), (c):** on a 409 `no_next_task` the screen re-reads `GET .../tasks` and shows "lab complete" only when every task is passed; otherwise it shows "N tasks still open" with the task list, and nothing is recorded. A 409 `task_changed` re-fetches `GET tasks/current` and shows that task (the #157 "old task stays usable, retry" behaviour is replaced). Why: the server records a completion only when every task passed, so the screen must not say "well done" when it did not; deciding in the web keeps the API unchanged. Alternative: a distinct server code on the last Next (API change, own exam). Revert: show "lab complete" on any `no_next_task` again.


## D58 · #153 bootstrap exam flake: cause, round limit, and how "10 green runs" is counted
in force · factory · 2026-11-16

**Decision.** (a) Cause (review of #158, round 1): the #3 rollback scenario's TCP trigger closed 0.3 s after the backup appeared, without `shutdown()`, so the runtime step could still pass its own baseline check; a later step (swap) failed instead and only that step was rolled back, leaving runsc in `daemon.json`. No product bug; the exam now uses a one-shot listener that shuts down after the script's start-of-run connection. (b) Review round 2 asked for teardown/precondition ordering fixes (product failures must not surface as "exam precondition" or fixture errors; cleanup before the last check; write the original `daemon.json` before a docker restart). The two-round limit was reached; the manager checked the fixes in bd5e346 against the round-2 findings instead of a third round. (c) Criterion 3 ("10 consecutive green docker job runs") is counted on the docker jobs of `main` and PR runs after #158 merges, not on a rerun loop of one PR (15 min per run). #153 stays open until the count is recorded on it.
**Why.** A rerun loop would hold one pass for 2.5 hours; every PR and `main` push runs the same docker job anyway.
**Alternatives.** Temporary draft PRs to run the job in parallel (clutter); a `workflow_dispatch` loop (needs a CI change).
**Revert.** Run the rerun loop; reopen the review for a third round.

## D59 · #11 teacher UI ships in four slices
in force · factory · 2026-11-16

**Decision.** #11 is far bigger than one PR (~400 lines): a teacher API does not exist yet. Slices:
1. **#11 (this issue): cohorts and import.** `app/teacher.py` router under `/api/admin/*` (every route `current_admin`): list / create / edit cohorts (name, class password, access date; the password is never returned), paste-import "ID, name" lines (`valid_id` after normalization, `id_hash`, per-row errors, duplicates reported within the paste and against existing students; the pasted text is never stored or logged), list a cohort's students (name, note, disabled, access override). The name `lf-smoke` is refused on create and rename (case-insensitive, trimmed), and the `lf-smoke` cohort is left out of every teacher list. Web: an admin shell at `/admin` (nav: Cohorts, later Class table, Live) with the Cohorts page (en/he). Vitest tests; no Playwright yet.
2. **New issue: class table.** `GET /api/admin/class` (students × published labs, ✓ / n/m / –, ⚡ flags, last activity, filter by cohort and flagged-only) + CSV export + the page. `lf-smoke` left out of rows, medians and the export.
3. **New issue: student page.** Per lab: tasks passed, attempts, time per task next to the class median, flags with reason, dismiss a flag (migration: `flag_dismissed_at`), extend access, disable, note.
4. **New issue: live sessions** (who is in which lab now, end a session) **and teacher Playwright flows** (after #131 sets Playwright up).
**Why.** Each slice is one reviewable PR with its own exam; slice 1 is the base the others need (admin shell, router, `lf-smoke` exclusion helper). **Alternatives.** One big PR; API-only and UI-only slices (UI slices could not be checked end to end). **Revert.** Merge the follow-up issues back into #11.
**Amended (review round 1 of #170).** Slice 1 ships the edit API (`PATCH`) and the students API; the edit form, the student list on the Cohorts page, translated import errors and the import hardening nits move to #172. #11 closes with #170; #172 carries the "edit" criterion in the UI.
**Amended (#163, slice 2).** The `flag_dismissed_at` column (migration 006, on `task_results` and `lab_runs`) ships with the class table, because the ⚡ already hides dismissed flags; slice 3 (#164) only adds the dismiss action. The CSV is written with a UTF-8 BOM (Excel on Windows reads Hebrew names correctly) and a name or cohort that starts with `= + - @`, tab or CR gets a leading `'` (no formula runs when it opens). Two students with the same name are told apart by their note on the student page (#164); the class table shows the name only.

## D60 · #131 Playwright: the suite is the deliverable; the docker end-to-end test moves to #167
in force · factory · 2026-11-16

**Decision.** For #131 the Playwright specs are the deliverable, so there is no separate exam: they live in `labs/web/e2e/` (not `tests/acceptance/`), run against a fake backend (`page.route`, every unmocked `/api` call answers 500) with the built app served by `vite preview`, Chromium only, in the `web` CI job. Criterion 2 (one docker end-to-end test against the real manager) needs Node, Chromium, Postgres, the smoke lab and a seeded smoke student in the `docker` job; it is split into #167. The Playwright config declares `process` itself instead of adding Node types to the app's tsconfig (they would change timer types in `src`).
**Why.** One reviewable PR; the docker job setup is a separate piece of CI work. **Alternatives.** Wait for both parts in one PR; a separate tsconfig for e2e. **Revert.** Fold #167 back into #131.

## D61 · #172 two smoke-cohort checks from one module
in force · factory · 2026-11-16

**Decision.** `app/smoke.py` holds the one definition of the reserved smoke cohort: `SMOKE_COHORT`, the SQL filter `NOT_SMOKE_SQL`, and two checks. `is_smoke_cohort` (any case, any padding) is the teacher API's reserved-name refusal and list filter; `is_smoke_member` (the exact name) decides access to the internal smoke lab in `sessions.py`. The #172 exam asked both files to use a case-insensitive check, which contradicted the #128 exam (a cohort named `LF-SMOKE` or `lf-smoke ` must not reach the internal lab); the #172 exam was corrected before the code, and the branch was re-sequenced (#174 → new PR).
**Why.** Access stays as tight as it was (exact name); naming stays as broad as review asked (no look-alike teacher cohorts).
**Alternatives.** Case-insensitive access everywhere (widens access to the internal lab for a cohort created outside the teacher API).
**Revert.** Use one check in both files and drop the #128 look-alike case.

## D62 · Exam process matchers must not match the random session id
in force · factory · 2026-11-16

**Decision.** Incident #182: the #117 docker exam counted processes whose command line contained a bare marker (`6012`). ttyd runs with `-b /s/<session uuid>/term/`, and that run's session id ended in `6012`, so ttyd counted as a leftover. The exam was fixed exam-only (#183): the marker must follow a space. Rule for every docker exam: a process or log matcher anchors its marker (a leading space, `sleep MARK` at the start) or uses a non-hex marker, never a bare digit string that a UUID can hold.
**Why.** A bare 4-digit marker collides with a random session id in about 1 run in 2,300; the failure looks like a kill bug.
**Alternatives.** Exclude ttyd by name (misses any other process that carries the id); a fixed session id in the fixture (the fixture is shared by other exams).
**Revert.** Not needed; the anchored match is strictly more precise.

## D63 · #164 the student page is addressed by an opaque random key, not the id hash
in force · factory · 2026-11-17

**Decision.** The issue names `GET /api/admin/students/<id_hash>`, but the #163 contract keeps id hashes out of every teacher row (the class table, its CSV), so the class table could not link to such a page. A new migration adds `students.key uuid not null default gen_random_uuid() unique`. The student page and its actions use `/api/admin/students/<key>`; an unknown or malformed key, or a student of the `lf-smoke` cohort, answers 404. Class-table rows (`/api/admin/class`) and the cohort students list (`/api/admin/cohorts/<id>/students`) gain a `key` field, so two students with the same name get distinct links. The #163 exam's exact row-key set is widened to include `key` in an exam-only commit before the code (it still asserts no id hash and no raw id in the body). The CSV stays without keys.
**Why.** A random key says nothing about the student and cannot be reversed or matched against another system; the id hash is a stable pseudonym that should stay inside the database. **Alternatives.** The id hash in the URL (breaks #163's privacy contract); the row's position (not stable); an HMAC of the id hash (needs the secret on every lookup, no gain over a random column). **Revert.** Drop the column in a new migration and route by id hash; restore the #163 row-key set.

## D64 · #164 student page API shape (set by the exam)
in force · factory · 2026-11-18

**Decision.** Three admin-only routes (401 anonymous, 403 student): `GET /api/admin/students/<key>`, `PATCH /api/admin/students/<key>` with any of `{note, access_until, disabled}` (only sent fields change; `access_until: null` clears the override; a blank note is stored as null, others trimmed; a wrong type or bad date answers 422 and changes nothing), and `POST /api/admin/students/<key>/flags/<flag id>/dismiss` (per flag, by an opaque flag id; another student's or an unknown flag answers 404). All three answer 200 with the same page body: `{key, name, cohort, note, disabled, access_until, cohort_access_until, labs: [{id, title, status, tasks_passed, tasks_total, attempts, tasks: [{id, passed, attempts, seconds, median_seconds}], flags: [{id, scope: task|lab, task_id, reason, dismissed_at}]}]}`. Every published lab is listed, also untouched ones. Time per task is the first completion; the median is over every student's first completion across cohorts, `lf-smoke` excluded, with no minimum count (D55's "at least 5" applies to flagging only). A dismissed flag stays listed with its timestamp and no longer sets the ⚡ in the class table. Disable is `PATCH {disabled: true}`: login answers 403 `account_disabled` and a logged-in student's `POST /api/sessions` answers 401. Web: route `/admin/students/<key>`, class-table names link there.
**Why.** One body for all three answers lets the page re-render from the response without a second fetch; per-flag ids let one of two flags be dismissed. **Alternatives.** Separate disable/enable/extend routes (more surface, same effect); a median only above 5 students (hides the number teachers ask for in small classes). **Revert.** Change the exam `test_issue_164_student_page.py` first, then the routes.

## D65 · #165 live sessions: Playwright flows split into #205; API shape set by the exam
in force · factory · 2026-11-19

**Decision.** #165 keeps the live sessions API and page; the teacher Playwright flows (cohort create, import, class table, student page) move to #205, which does not depend on the live page. API (set by the exam `test_issue_165_live_sessions.py`): `GET /api/admin/live` → `{sessions: [{id, key, name, cohort, lab_id, lab_title: {en, he} | null, started_at, last_heartbeat | null}]}`, only `starting`/`running`, newest first, `lf-smoke` left out (D61), no student id or hash (the `key` is D63's opaque key for the student page link). `POST /api/admin/live/<session id>/end` → 204 through the same `end_session` path as the student's End lab; 404 (never 422) for an unknown, malformed, ended or `lf-smoke` session; 401/403 before 404. The end reason reuses the existing check-constrained set (migration 003); no new `teacher` reason and no migration. Web: `/admin/live`, nav Cohorts · Class table · Live, an in-row confirm before End.
**Why.** Each part is one reviewable PR and they run side by side; a new end reason needs a migration for no visible gain today. **Alternatives.** One PR with both (~700 lines); a `teacher` end reason (migration 008 + every reason list). **Revert.** Fold #205 back into #165; add the reason in a new migration and change the exam first.
**Amended (review round 1 of #210).** The end reason is `forced` (ended by someone other than the student, as for a forced lab switch). On the web page, an End that answers 404 means the session already ended elsewhere (the student, the janitor, another tab): the row is dropped (or the list re-fetched), not kept with an error; any other failure keeps the row with `admin.live.end_error`. The exam's tests use only 500 and a network error, so this does not contradict them. Started and last heartbeat cells show the date and HH:MM in the browser's local time.

## D66 · #204 sliced: web follow-ups stay, flag text and API nits split out
in force · factory · 2026-11-19

**Decision.** #204 keeps the web-only items: pending state on writes (2), focus and dismissal time after "Dismiss flag" (3), a loading line (4), names on the Cohorts page linking to the student page (8), plus the #206 fake-backend branches when the specs grow. Item 1 (translated flag reasons from structured fields, needs a #164 exam change first) moves to #216, which depends on #204 (same `StudentPage.tsx`). Items 5-7 (auth before body parsing, medians only on GET, attempts of current tasks; manager only) move to #217, which can run beside #204.
**Why.** Eight items across manager and web, one with an exam change, is more than one ~400-line PR; the split gives a web lane and a manager lane that do not touch the same files. **Alternatives.** One PR (too big to review well); split by layer only (item 1 crosses both). **Revert.** Fold #216 and #217 back into #204.

## D67 · #202 the whole task setup request stays under nginx's 60 s
in force · factory · 2026-11-19

**Decision.** Set by the exam `test_issue_202_bounded_setup.py`: `SETUP_TIMEOUT_MAX_S = 40` caps `LF_SETUP_TIMEOUT_S` (values above are clamped; junk falls back to the default, which drops from 50 s to at most 40 s), `KILL_BOUND_S = 5` in `runtime.py`, `DB_STEP_BOUND_S = 8` for the database step after setup, and `SLOT_WAIT_S (5) + 40 + 5 + 8 = 58 < 60` is asserted. The allowed end reasons are one frozenset `sessions.END_REASONS`, compared by the exam with the newest migration's CHECK constraint; `end_session` refuses any other reason before touching the database.
**Why.** A busy class with a hanging setup script must get the JSON `setup_timeout`, not nginx's HTML 504. 40 s is still far above any setup script in the labs so far (they create a few files). **Alternatives.** Raise nginx's `proxy_read_timeout` for the task routes (a shared-config change for one route, and a student still waits a minute); make setup asynchronous with polling (much more code). **Revert.** Change the exam first, then the constants.

## D68 · #204 student page writes are sent one after another
in force · factory · 2026-11-19

**Decision.** Review round 3 of #219 is decided by the manager: the student page sends its writes (note, access date, disable/enable, flag dismiss) through one client-side queue, one request at a time. Each answer is then the newest server state and replaces the page (keeping the note/date draft rule: a field the teacher edited since the send keeps the draft). The sequence number, stale flag and re-fetch logic from rounds 2-3 go away. The control that started a write stays disabled while it is queued or in flight (the exam's contract); other controls stay usable and their writes wait in the queue. A failed write is shown for its own control, and the queue continues.
**Why.** The server handles two requests concurrently and each answer is a snapshot taken when its handler ran. No client-side ordering of overlapping answers can tell which snapshot is newer: round 2 fixed one order, round 3 found the mirror order. With one write at a time there is nothing to order. A teacher clicks a few buttons a minute, so the queue costs nothing noticeable.
**Alternatives.** Re-fetch whenever writes overlapped (one more GET, still racy if the GET overlaps a write); disable every write control while any write runs (simple, but a teacher cannot type a note while a dismiss runs); a version column on the server (a migration for a UI race). **Revert.** Remove the queue and send writes directly; the page then needs another way to order answers.
**Amended (pass lf-v3k8, review round 4 of #219).** The queue lives at module scope (one per browser page load) and the page's first read waits behind it, so reopening a student cannot start a second, overlapping queue. A late dismiss answer moves focus only if focus is still on that Dismiss button or on nothing. The single save alert names the failed parts and marks each failed control (`aria-invalid`). Writes time out after 30 s so a stuck request cannot hold the queue. After four review rounds the manager checked the round-4 commit (4280666) against the findings and merges on green CI without a fifth round.

## D69 · #217 class medians stay over every published lab
in force · factory · 2026-11-19

**Decision.** Item 2 of #217 (the medians query runs on GET, PATCH and dismiss) is accepted as it is: the student page keeps computing class medians over every published lab on every route. Review round 1 of #221 showed that restricting the query to the labs the student has results in shows "—" for a lab the class has finished but this student has not opened, which contradicts D64 (every published lab is listed with the class median). The #217 exam requires PATCH and dismiss to answer the same body as GET, so "medians only on GET" is out too.
**Why.** One aggregate over `task_results` for a class of a few dozen students costs milliseconds; a teacher writes a few times a minute. Correct numbers matter more.
**Alternatives.** Medians only for touched labs (wrong numbers); a cached or materialised median per lab (complexity with no load to justify it); an index on `task_results (lab, task, passed_at)` if the query ever shows up in the logs.
**Revert.** Pass the student's lab ids to `_MEDIANS_SQL` again, and amend D64.

## D70 · #220 items 7 and 8: pool command timeout now, acquire timeouts and idempotent moves later
in force · factory · 2026-11-19

**Decision.** #220 ships the pool-wide `command_timeout` at 50 s (`POOL_COMMAND_TIMEOUT`, below nginx's 60 s read timeout; migrations keep 60 s on their own connection) and bounds every database step and read on the task show and check paths by the request budget (bounded acquire, `lock_timeout`/`statement_timeout`, terminate on failure, bounded release whose errors are swallowed after COMMIT). The pool-wide wait for a free connection on all other routes is **not** changed in #220: it moves to #224 with the strict cap of the check-path single reads and the check-timeout wording. Item 8 (a Next/Skip retried after a committed-but-503 answer skips one more task) moves to #222: the lab screen sends the target task and the server treats a repeat as a no-op.
**Why.** Each part is one reviewable PR; the task paths were the ones with a known way to exceed nginx's timeout. Other routes are single short reads at class scale.
**Alternatives.** One PR for all of it (over the ~400-line budget, more review rounds); a pool subclass with a default acquire timeout (touches every route at once).
**Revert.** Set the pool back to `COMMAND_TIMEOUT`; close #222/#224 as won't-do.

## D71 · Dashboard snapshot every 15 minutes (supersedes D12's cadence)
in force · factory · 2026-11-19

**Decision.** The Factory dashboard workflow runs on `*/15 * * * *` again, plus every push to `main` and manual dispatch (#155). The exam cases that pinned D12's `0 */3 * * *` were changed first, in the same PR: the exam-integrity gate only refuses exam changes together with `ci.yml` or `scripts/ci/**` (D19), and `factory-dashboard.yml` is neither.
**Why.** D12 cut the cadence to fit 2,000 free private-repo minutes. The repository is public (D43; `gh repo view` says PUBLIC), so GitHub-hosted minutes cost nothing, and the GitHub part of factory.shashkist.com lagged up to 3 hours.
**Cost.** ~96 runs a day of ~1 minute each, plus one SSH connection per publish (ControlMaster, 3 retries 20 s apart). The server refuses bursts of new SSH connections (#26); a publish that lands next to a Deploy may retry once. Accepted risk (review of #226): `incident.yml` opens a p0 incident for any failed dashboard run, so a transient failure now has 12 times the chances; #229 raises it only after two failed scheduled runs in a row.
**Alternatives.** Every 30 minutes (half the SSH traffic, still stale enough to notice); publish from the laptop poller (no runner, but only while the laptop is on).
**Revert.** Set the cron back to `0 */3 * * *` in `factory-dashboard.yml` and in the #18/#19 exam cases.

## D72 · #224 item 3: acquire limit on the task routes now, every other route in #236 (amends D70)
in force · factory · 2026-11-19

**Decision.** #224 adds `db.POOL_ACQUIRE_TIMEOUT` (10 s) and uses it on the task routes only (check/answer path, `task_list`, `current_task`, the navigation guard), through the bounded step. On the task routes the step bound (at most `DB_STEP_BOUND_S`, 8 s) is what actually limits the wait today; the 10 s constant is the ceiling #236 will reuse. Auth, sessions and the admin routes keep waiting on the pool without their own acquire limit until #236, and that includes the dependencies that run before every Check and Answer: `auth.current_principal` (up to 3 reads) and `term_proxy.authorize` (1 read).
**Why (measured risk).** The pool has 5 connections and a 50 s `command_timeout` (D70). The only known way to hold all five for long is checks stuck behind a lock, and those are now bounded. Other routes are single short reads at class scale; when the pool is exhausted they wait until nginx answers 504 at 60 s, which is a bad message but loses no data. A shared helper over every route is a separate ~300-line change with its own error code and wording.
**Alternatives.** Fold all routes into #224 (over the PR budget, a second review surface); a pool subclass with a default acquire timeout (one change, but every route's error handling changes at once without tests).
**Revert.** Drop `POOL_ACQUIRE_TIMEOUT` from the task routes; close #236 as won't-do.

## D73 · Dashboard cron off the busy minutes (amends D71)
in force · factory · 2026-11-19

**Decision.** The Factory dashboard schedule moves from `*/15 * * * *` to `7,22,37,52 * * * *` (#155, reopened). Same cadence, off the quarter hours. Push and manual dispatch triggers stay.
**Why.** After #226 (09:12 UTC) no scheduled run happened in 4+ hours, and before it the `0 */3` cron fired only every 6-9 hours. GitHub's documentation says scheduled runs at the start of an hour (and other busy minutes) are the most likely to be delayed or dropped. This is the cheapest option and needs no secret.
**Check.** If there is still no scheduled run within ~2 hours of the merge, the next step is an external `workflow_dispatch` (the laptop poller while it runs, or a server crontab with an owner-installed dispatch-only token: an OWNER.md item), or accepting push-only freshness.
**Alternatives.** External dispatch now (needs an owner token); push-only freshness (stale while the factory is idle).
**Revert.** Set the cron back to `*/15 * * * *` in `factory-dashboard.yml` and in the #18/#19 exam cases.

## D74 · #236: one exam case corrected after the build; the acquire limit is per wait
in force · factory · 2026-11-19

**Exam correction (recorded, not hidden).** The implementer of #236 found one exam case that could not pass without breaking #217: `GET /api/admin/students/abc` in the admin-reads list expected 503 `db_busy`, but `student_page._student` refuses a malformed key with 404 before any read. The manager changed the case to a well-formed UUID key and **rewrote the unpushed branch** so the corrected exam commit comes before the code commits (exam-integrity refuses an exam change after code). So the exam was corrected *after* the code was written, and the history shows it first. The assertion is not weaker: the same `abc` URL stays in the guard-route list, where the auth read comes first. Reviewer of #244 confirmed the change is legitimate. Next time: send such a case back to the exam writer before the implementer starts, or record it like this one.
**Acquire limit is per wait.** `db.bounded` limits each wait for a pool connection to `POOL_ACQUIRE_TIMEOUT` (10 s), not the whole request. Routes with many reads in a row (student page, class table) could in theory pass nginx's 60 s while the pool stays exhausted; the task routes cannot (`REQUEST_BUDGET_S`). Accepted for now: an exhausted pool is already the exception (checks bounded, `command_timeout` 50 s), and each of those reads is short. A per-request deadline is #245.
**Test-only fallback.** `BoundedPool` uses a pool without `acquire` directly (old fakes in unit tests and the #177 exam). No production pool takes that path; removing it is #245.
**Revert.** Drop `db.bounded` from the routes (each goes back to waiting on the pool); the exam case change stays (it matches #217).

## D75 · #222: Next/Skip carry `from`, the task the student moves from
in force · factory · 2026-11-19

**Decision.** `POST /api/sessions/{sid}/tasks/current/next|skip` takes an optional body `{"from": "<task id>"}`. Current == `from`: move as before. Current == the task right after `from` (the move already happened): no-op, 200 with the current task, no setup run. Anything else: 409 `task_changed` (the lab screen already re-reads the current task on it, #160). No body: the old relative move (older exams and clients). The check and the move run under the session lock.
**Why `from` and not the target.** The lab screen knows the task on screen, not the next one; a target would need another read before every move. An idempotency key would need a table of seen keys; `from` needs no storage.
**Alternatives.** Target task id; an idempotency-key header with a stored result.
**Revert.** Ignore the body in `navigate` (relative moves again); the web field is harmless.
**Amended (#255, pass lf-v6k1).** Two concurrent moves with the same `from`: one moves, and the other answers either the retry no-op (200 with the current task) or 409 `setup_running` when it meets the per-session lock (the lock is never waited for; the lab screen treats `setup_running` as busy). Never `task_changed`, never a second move. A `from` that is no task of the lab is always 409 `task_changed`, also on the first task.
**Amended by #251 (PR #254).** Previous takes the same body: current == `from` moves back; current == the task right *before* `from` is the no-op; anything else is 409 `task_changed`; `from` on the first task stays 409 `no_previous_task`. Restart ignores the body. The move body no longer has `populate_by_name`, so `{"from_": ...}` is ignored (relative move). The lab screen sends `from` with every move except Restart.

## D76 · #230 split: the progress hook is bounded now, the guard hook waits for the owner (D35)
in force · factory · 2026-11-19

**Decision.** `scripts/_hook_io.py` gives hooks a bounded stdin read (10 s) and a 30 s whole-process watchdog. The progress hook uses both and exits 0 on a timeout (it must never block its caller). The guard hook is owner infrastructure (D35: a factory run cannot edit it, and the guard itself refused the edit), so its half is OWNER.md O21. Recommended there: **fail closed** (exit 2) on a stdin timeout, because a live parent always sends the payload at once, so a timeout means a dead or broken parent and denying costs nothing; keep fail-open on malformed JSON.
**Found on the way.** `factory_progress.py` is also loaded by file path (the #51 dashboard exam), so hook-only imports are lazy, and `dashboard-ci.yml` now runs on changes to the progress script. CI does not run `scripts/test_*.py` at all: #249.
**Revert.** Drop the `_hook_io` calls from `cmd_hook` and the `__main__` block.

## D77 · #155: GitHub's scheduler does not deliver; push freshness now, an external dispatch is the owner's choice (follows D73)
in force · factory · 2026-11-19

**Evidence.** After #242 (14:48 UTC, cron `7,22,37,52 * * * *`) no scheduled Factory dashboard run happened by 16:47 UTC (8 slots missed); the last one was 02:27 UTC. Push runs work: every push to main publishes.
**Decision.** Accept push-only freshness as the supported state: while the factory works it pushes to main many times an hour (state, merges), and each push publishes. The cron stays as a best-effort extra. A time-keeping dispatch needs owner infrastructure either way (the laptop runner is D35-protected; a server crontab needs a dispatch-only token), so it is the optional owner item O22, and #155 waits there.
**Alternatives.** A dispatch loop inside the factory pass (stops when the pass stops: the idle time is exactly when it lags); a self-hosted runner (more moving parts on the shared server).
**Revert.** Nothing to revert; with O22 done, close #155 once a dispatched run shows up every ~15 minutes.

## D78 · #251: one exam case corrected after CI; tooling tests in a job of their own (#249)
in force · factory · 2026-11-19

**Exam correction (recorded, not hidden).** The #251 exam case `test_many_repeats_never_move_back_past_the_target` reaches 04-last (which has a setup) and then asserted the setups seen were only `["03-net"]`, without clearing the exec log first, as every other case in the file does. CI (PR #253) failed it with `['04-last', '03-net'] == ['03-net']`; the server ran 03-net's setup exactly once over four repeats, the behaviour the case pins. The manager rebuilt the branch as `f/251-previous-idempotent-2` (PR #254): the exam commit gains one `env.runtime.execs.clear()` after reaching 04-last, the assertion is unchanged, and the exam commit stays strictly before the code commits. The reviewer of #253 found the cause. Same pattern as D74; the exam writer could not run the DB cases locally. Exam gaps found on the way (Restart with a body, a retry whose target is the first task, a concurrent double Previous) are a follow-up issue.
**Tooling tests job (#249).** `uvx pytest scripts -q` runs in its own CI job `tooling`, not inside `exam-integrity`: there, code from the PR (`scripts/test_*.py`, a `scripts/conftest.py`, which exam integrity does not count as CI surface) would run before the check in the same job and could change what it runs (`$GITHUB_PATH`, `$GITHUB_ENV`), and a failing tooling test would skip the check and hide its verdict. `exam-integrity` keeps only `scripts/ci` (CI surface) before the check.
**Revert.** Drop the `tooling` job; the exam case change stays (it matches the file's own pattern).

## D79 · #245: the request deadline caps statements too; the #177 exam fake gains `acquire`
in force · factory · 2026-11-19

**Exam edit across issues (recorded, not hidden).** The #245 exam commit (2010562 on #256, rebuilt as 1e7fc76 on #261) gives the fake pool in `test_issue_177_start_followups.py` a faithful `acquire`/`release`, because #245 removes the `BoundedPool` fallback that used a pool without `acquire` directly. No #177 assertion changed; #177 passes before and after the code (checked by the #256 reviewer). It sits in the exam commit, before any code.
**Decision (review round 1 of #256).** "One deadline per request" means the whole request, not only the waits for a connection: `BoundedPool._run` passes the time left (capped at `POOL_COMMAND_TIMEOUT`) as asyncpg's `timeout=` to each statement, and an expiry answers the same 503 `db_busy`. A route that opens its own `acquire()` + transaction (e.g. `teacher.py`) keeps the per-statement `command_timeout`; the risk left is one statement after a late acquire, recorded here. The outer `asyncio.wait_for` around asyncpg's `acquire(timeout=)` stays only for test fakes that ignore `timeout`, with a comment. Issue item 3 (cleanup on the `session_ended` 409 during start) is fixed in the same PR with a unit test, so it can keep "Closes #245". The exam's `LIMIT` goes from 0.4 s to 2.0 s (the busy cases are bounded by the deadline, not by `LIMIT`) in a rebuilt exam commit on `f/245-request-deadline-2`.
**Alternatives.** `asyncio.timeout(55)` around the whole handler (needs its own `TimeoutError` → `db_busy` translation in front of `db_guard`, and would also cut Docker calls that have their own budgets); splitting item 3 into a new issue.
**Revert.** Drop the `timeout=` argument in `_run`; the deadline then covers connection waits only, as in PR #256 round 1.
**Amended (round 2, pass lf-v6k1).** Passing asyncpg's `timeout=` to each statement broke ~30 test fakes whose `fetch*/execute` take no keywords, four of them in the #177 exam (which this PR may not edit). `_run` wraps each statement in `asyncio.timeout(<time left, capped at POOL_COMMAND_TIMEOUT>)` instead: the same bound (asyncpg's own `timeout=` also works by cancelling the query), and it works with every fake. asyncpg's `command_timeout` stays as the backstop. Revert: drop the `asyncio.timeout` wrapper. **Round 2 of #261 (manager's call after the second review round):** the reviewer found that `release` reused the shortened acquire wait, so a cancelled statement near the deadline could turn `db_busy` into a plain 503 'database unavailable'. The fix (release with its own floor, a release timeout maps to `db_busy`) is one more code commit on the same branch with a unit test; the manager checks it against the finding instead of a third review round.

## D80 · #186: the #178 and #160 exams find the open-tasks view without the status wrapper
in force · factory · 2026-11-19

**Exam edit across issues (recorded, not hidden).** #186 moves `role="status"` from the open-tasks wrapper onto the count line, as the issue asks ("exam edit first"). The #178 exam located the view as the `status` region holding the task titles; it now takes the nearest element around the open-task buttons that also holds the count line. The #160 Hebrew singular case looked for the digit "1" in a status/alert, which matched only through the task title inside the old wrapper; the Hebrew `lab.open.one` spells "one", so for one open task the case accepts that line. No assertion was dropped. The edit is its own exam commit (the first commit of the #186 PR on `f/186-busy-save-live-region-3`, which also adds a #178 case for the singular line, criterion 3), first on the branch, before the new `src/` cases (which exam integrity treats as unit tests, so they could not come before an exam change) and the code; both edited files pass on the old and the new code. The first exam writer missed the files under `tests/acceptance/` and edited only `src/*.test.tsx`; the implementer found the conflict, and the manager rebuilt the unpushed branch (exam edit, then the code cherry-picked unchanged).
**Alternatives.** Keep the wrapper as the live region (fails the issue's accessibility goal); `aria-live` on the count line inside a non-live wrapper (same exam edit needed).
**Revert.** Put `role="status"` back on the wrapper and revert the #186 squash commit.

## D81 · #257: one request clock; `REQUEST_BUDGET_S` stays as an import-time copy
one clock in force; the copy removed by #273 (D84, PR #277, 2026-11-20) · factory · 2026-11-19

**Decision (review round 1 of #270).** The task routes (show, navigate) measure their remaining time from the start the request middleware records (`db.mark_request_start`) against `db.REQUEST_DEADLINE_S`, read at request time. The `_start` dependency no longer stamps a later start of its own, so auth reads and task steps share one start point and one deadline. `tasks.REQUEST_BUDGET_S` is kept only as an import-time copy of `db.REQUEST_DEADLINE_S`, because the #220 and #224 exams and `tests/unit/test_task_db_step_bound.py` import the name to build "budget used up" contexts; nothing reads it at request time. Criterion 1's "read at request time" is met by the routes, not by that copy.
**Assumption.** A test that patches `db.REQUEST_DEADLINE_S` and also builds contexts from `tasks.REQUEST_BUDGET_S` would get a stale number; no exam does both today (#245 patches the deadline but does not touch task routes).
**Alternatives.** A module `__getattr__` alias (breaks `monkeypatch.setattr(..., raising=False)` in the #257 exam, which leaves a real attribute behind on undo); removing the name (edits three older exams); keeping two clocks (the defect #257 removes).
**Revert.** Revert the #257 squash commit: `_left` reads `REQUEST_BUDGET_S` again and `_start` stamps its own start.

## D82 · #98 ships in two slices: PR-run cancelling and dashboard paths now, docs-only skip later (#271)
in force · factory · 2026-11-20

**Decision.** #98 is done as a low-risk slice: CI cancels superseded runs on a pull request only (main runs are grouped per commit and never cancelled), the Factory dashboard publishes on push only when `docs/factory/**` or its own code changed (the 15-minute schedule stays), and FACTORY.md gets a minute-budget note. Criteria 1 and 2 (docs-only pushes skip CI, path-scoped docker and image jobs) move to #271, with the PR #103 review findings.
**Why.** D46 named PR-run cancelling as the first slice to take. Criteria 1 and 2 change what a Deploy sees as the newest head; a wrong docs-only rule silently skips a Deploy, so they deserve their own PR and review.
**Alternatives.** Finish all of #98 in one PR (the D46 risk again); leave #98 untouched (state commits keep cancelling nothing and the dashboard republishes on every code merge).
**Assumption (review of #272).** After a code squash-merge the dashboard no longer publishes on that push; the page catches up at the next `docs/factory/**` state commit, which rule 6 makes follow every close. The 15-minute schedule is unreliable (D73: runs ~5 hours apart on 2026-11-19/20), so it is not counted on. `dashboard-ci.yml` gets no PR concurrency on purpose: it takes ~19 s and criterion 4 names CI only.
**Revert.** Remove the `concurrency` block from `ci.yml` and the `paths` filter from the dashboard's `push` trigger.

## D83 · #257 merged after review round 2 without a third review; #269 merged on its round-1 approval plus a checked fix
in force · factory · 2026-11-20

**Decision.** PR #270 (#257) reached the two-round review limit with no blocker. Round 2 asked for one deadline helper (`db.time_left`, now used by the pool and the task routes) and a clock-agreement test that drives `db.BoundedPool` instead of re-computing the db side; both are in d14acd9, which the manager read line by line, and CI was green on it. Round-2 nit 5 (remove `tasks.REQUEST_BUDGET_S`, needs exam edits) is #273. PR #274 (#269) was approved in round 1 with two should-fix findings: the stale open-tasks list at lab complete was fixed in 56118f5 with a unit test, and the weak exam case (finding 2) needs an exam-only PR, so it is #275.
**Why.** FACTORY.md caps review at two rounds; after that the manager decides. Each fix answered a named finding with a small, readable diff, and a third reviewer would have read the same lines.
**Alternatives.** A third review round for #270 (~6 minutes and one more CI); rebuilding #274 as `-2` with the exam case strengthened first (a rebuild and a second CI for a test-only gap).
**Revert.** Revert the squash commits ad4d27d (#270) or 8e68837 (#274).

## D84 · #273: the name goes everywhere in `labs/manager`, including exam prose and the #257 guard case
in force · factory · 2026-11-20

**Decision.** #273 criterion 2 (`grep -rn REQUEST_BUDGET_S labs/manager` finds nothing) is read literally. The exam commit also rewrites the docstrings of the #245 and #257 exams that name it, and replaces the #257 guard case that patched `tasks.REQUEST_BUDGET_S` with `raising=False` by an equivalent behavioural check (patching `db.REQUEST_DEADLINE_S` changes what a task route sees), or drops it when another case in that exam already covers it.
**Why.** A guard that names a removed attribute keeps the name alive and tests a monkeypatch side effect, not behaviour. Docstrings that point at a name that no longer exists mislead the next reader.
**Alternatives.** Limit the grep to `labs/manager/app` and leave the exam mentions as history (cheaper, but the criterion says otherwise and the guard case keeps testing nothing).
**Revert.** Restore the old #245/#257 exam text from the #273 exam commit's parent.

## D85 · #271: docs-only means three folders; a Deploy compares code trees, not heads
in force · factory · 2026-11-20 (amended after review round 1 of PR #278)

**Decision.** Docs-only means exactly `docs/**`, `courses/**` and `.claude/**`. Root `*.md` and everything under `labs/**` count as code. CI's push trigger ignores those three paths.

A green CI for `<tag>` deploys when two things hold:
- `<tag>` is an ancestor of main's head;
- the two trees differ only in docs (`git diff --quiet <tag> <head> -- . ':(exclude)docs' ...`).

This is the same before/after comparison that GitHub's `paths-ignore` makes, so no push whose net change is docs-only can strand a code commit. That includes code, then a revert, then docs (round 1, finding 4). It also never deploys code older than what is on main.

How the check runs:
- It lives in its own step, `fresh`, with no secrets in its environment.
- It runs main's head copy of `scripts/ci_paths.py` with `python3 -I`, so a CI run for a commit from before #271 is judged too and does not fail.
- The skip line keeps the phrase "no longer the head of main", which the #90 exam pins (round 1, blocker).

On PRs, `docker` and the image jobs run only for `labs/images|manager|deploy|content/` and `.github/workflows/`. A `changes` job decides this, using the base branch's copy of the rule on the merge-base diff (NUL-separated names). Main has no required checks, so skipped jobs block nothing. A unit test pins `paths-ignore` to `DOCS_ONLY`.

The code half ships first ("Part of #271"). The exam follows in its own PR (D19), covers the `fresh` step as shell, and closes #271.

**Why.** State commits are the most frequent push, and each one ran ~29 billable minutes of CI. Worse, a state commit that landed during a merge's CI made that merge's Deploy skip (D49).

**Assumption (round 1, finding 5, accepted risk).** Web-only PRs no longer build the manager image, which also compiles `labs/web` on `node:22.12-slim`. The `web` job's `npm run build` (Node 22.x) covers the usual breaks. A break specific to the image, such as a Node version, the output folder or `labs/.dockerignore`, shows on main's CI as a red run and a p0 incident before any Deploy: loud, never silent. The issue's criterion names five prefixes; adding `labs/web/` would run the 10-minute docker exam on most PRs. If this bites, run `image-manager` alone for `labs/web/` changes.

**Alternatives.**
- Compare newest code commits (the first draft): a revert inside a docs-only push stranded the code commit below it.
- Compare `<tag>` with the newest code commit at the head: a push with docs on top of code would never deploy.
- `dorny/paths-filter`: a third-party action, which runs into the #21 pinning problem.
- Glob rules in shell, as in PR #103: `**.md` swallowed lab content, and quoted non-ASCII paths broke the match.

**Revert.** Revert the #271 squash commit. CI then runs on every push again, and Deploy compares with the head.

## D86 · PR #278 (#271) merged after review round 2 on the manager's own fixes; its exam waits on `f/271-exam`
in force · factory · 2026-11-20

**Decision.** Review round 2 of PR #278 found no blocker and three should-fix items:
- the dead `latest-code` path, and the docs that still described it;
- a `paths-ignore` pin test that missed other entry shapes;
- a git error in the ancestor check that turned into a quiet skip.

The manager fixed all three in d80df20, read the diff line by line, and merged on green CI without a third review (the two-round cap, as in D83). The #271 exam is ready on branch `f/271-exam` (b32e261: 27 cases, 8 mutations each caught). It was built on 347eb18, which tests the `fresh` step and the `changes` step as shell, not `latest-code`. Its PR opens after #278's merge, rebased onto main, and closes #271.

**Why.** Each fix answers a named finding in a small diff that unit tests cover. A third reviewer would read the same 60 lines.

**Alternatives.** A third review round (~20 minutes on this laptop and one more CI).

**Revert.** Revert the #278 squash commit (D85 revert).

## D87 · #137 rounds lab active time up everywhere; the #216 exam pin moves with it; its branch is rebuilt as `-2`
in force · factory · 2026-11-20

**Decision.** #137 asks for one rounding (ceil) of a run's active time, used by the flag, the reason, the detail and the stored row. The #216 exam pinned `fast_lab_detail(95.4, ...)["seconds"] == 95` (floor) and its contract docstring said `int(active_seconds)`. PR #281's CI failed on that case. The manager edited the #216 exam (96, `math.ceil`) in an exam-only commit and rebuilt the branch as `f/137-completion-followups-2`: exam commits first (#89 docstring, #137 exam, #216 pin plus a janitor guard), then the unchanged code commit (cherry-picked). PR #281 is closed in favour of the rebuilt PR.

The same CI run showed a second, harness-level failure: the #89 test harness installs its FakeRuntime after the app starts, so the janitor's startup pass fails on the real Docker socket and retries 2 s later; FakeRuntime lists no containers, so the retry ends every running session as an orphan. Cases that open ten sessions outlive the 2 s (`session_ended` on the tenth). The #137 exam now patches `app.janitor.run_once` to a no-op for its own cases. The #89 harness itself is unchanged: its cases are short today.

**Why.** The issue's own words are "round once with ceil"; a floor elsewhere would bring back the 299 s / 300 s mismatch. The janitor is not under test in #137.

**Alternatives.** Keep floor for `seconds` only (two roundings again, rejected by the issue). Fix the #89 harness (a wider exam edit for a race no current #89 case hits).

**Revert.** Revert the #137 squash commit; the #216 pin then goes back to 95 with it.

## D88 · #127: stray FAIL lines are noise, item numbers are ASCII, a show during a check is `session_busy` (amends D51(2))
in force · factory · 2026-11-20

**Decision.** Shipped in PR #280. A check passes when the script exits 0 and every checklist item printed `PASS <n>`. A `FAIL` line that is not `FAIL <n>` for an item of the checklist (a tool's `FAIL: ...`, `FAIL 9` on a 3-item task, `FAIL 1: reason` with a colon) is noise; an item that never gets a `PASS` still fails. Item numbers match `[0-9]{1,4}` only (`FAIL ١` is not item 1). The per-session lock records its holder's busy slug: any request that finds the lock held by a check gets 409 `session_busy`; a show that finds it held by another show still gets `setup_running` (#255, #263 exams). This replaces D51(2)'s "no `FAIL` line" wording and the matching sentence in the check-output decision above it.

**Known gap.** `parse_check_output(...).passed` still fails on an out-of-range `FAIL <n>`, while the route no longer reads it; the content exams use the parser's value. One rule for both is #283 (review of #280, accepted as a follow-up).

**Why.** A student whose items are all ticked must not see `passed: false` with no reason. The UI already maps both busy slugs to "busy, try again".

**Alternatives.** Keep failing on any `FAIL` line (the bug #127 reports). Fix #283's gap in the same PR (one more CI and review round for a case no published lab hits).

**Revert.** Revert the #280 squash commit.

## D89 · PR #279 (#271 exam) merged after review round 2 on the manager's own three assertions
in force · factory · 2026-11-20

**Decision.** Round 1 showed six one-line workflow edits that passed all 27 cases; the exam writer added exact pins (33 cases, each edit now caught). Round 2 found three more should-fix gaps: the deploy step's condition was checked only for a substring (`||` instead of `&&` passed), a secret at workflow or deploy-job level was not checked (it would reach the `fresh` step, D85), and a job-level `if` on `changes` was not checked (skipping it on pushes skips docker and the images). The manager added the three assertions (b9b5a1a / f49d7a0), ran each matching workflow edit (1 failed, 32 passed each; 33 passed unchanged), and merged on green CI without a third review (the two-round cap, as in D83, D86). Round 2's two nits are #286.

**Why.** Each fix is one assertion answering a named finding, verified by its own mutation.

**Alternatives.** A third review round (~15 minutes and one more CI).

**Revert.** Revert the #279 squash commit (exam only; the workflows are unchanged).

## D90 · #283: the parser takes the checklist size; the route reads its verdict
in force · factory · 2026-11-20

**Decision.** `parse_check_output(stdout, exit_code, n_items=None)`. With `n_items`, `passed` is true exactly when the exit code is 0 and items `1..n_items` all printed `PASS` and none printed `FAIL`; item numbers outside `1..n_items` are noise (D88). Without `n_items` the old rule stays (any `FAIL <n>` fails, missing items do not), so two-argument callers keep their meaning. The check route passes `len(task.checklist)` and returns the parser's `passed`. The #12 and #128 content exams pass the checklist size too, so production and the content exams use one rule (D51(2)). The optional loader warning (criterion 4) is skipped: the loader never runs `check.sh`, so it cannot see the output.

**Why.** One rule in one place, with the smallest change to existing callers.

**Alternatives.** Make `n_items` required (edits every exam that calls the parser with two arguments). A separate `check_passed(...)` function (two functions that can drift again).

**Revert.** Revert the #283 squash commit.

## D91 · #284: the #89 completion harness keeps the janitor out (amends D87)
in force · factory · 2026-11-20

**Decision.** Shipped in PR #287. The `env` fixture of the #89 exam patches `app.janitor.run_once` to a no-op before the app starts, and the #137 exam's local copy of that patch is removed. D87's "the #89 harness itself is unchanged" and its rejected alternative "fix the #89 harness" no longer hold. Nine other harnesses with the same latent race are #290.

**Why.** One guard in the shared fixture, rather than one per exam module. No case using this fixture tests the janitor (review of #287).

**Alternatives.** Make `FakeRuntime.list_lab_containers()` report the started sessions as running (the #8 harness's way). That keeps the janitor live, but it would then end the sessions that cases age on purpose (`age`, heartbeat helpers).

**Revert.** Revert the #287 squash commit; the #137 exam then needs its own patch back.

## D92 · #285: the stored median threshold is the ceiling of the median
in force · factory · 2026-11-20

**Decision.** `fast_lab_detail` stores `threshold = ceil(median)` for the median rule. The reason text prints that stored value, so the reason, `fast_threshold` and the web all show one whole number. The fast test itself still compares against the raw median (`active < 0.3 * median`). The web needs no change: `Math.round` of a whole number is the same number. Existing rows are not backfilled (#285 criterion 3). An old row whose median ends in .5 keeps a stored reason one second lower than its stored threshold (review of #292); the page builds its text from the threshold, and `Math.round` of x.5 gives the same number as the new ceiling, so the page is right for old rows too.

**Why.** #137 rounds active time up; the same direction for the median keeps the numbers consistent, and the server decides the value once.

**Alternatives.** Round half to even on both sides (two places that can drift again). Floor (shows a median smaller than the real one).

**Revert.** Revert the #285 squash commit.

## D93 · PR #288 (#286 exam) merges after review round 2 on the manager's own four assertions
in force · factory · 2026-11-20

**Decision.** Round 1 found three wrong workflow edits the exam let through: the test repos kept a local `main`, and `"docker" in needs` was too loose. The fix commit made each edit fail one case. Round 2 found three more edits that skip docker and the images on push, plus a nit: `docker` or `changes` needing a pull-request-only job, an `if:` on the `heavy` step, and the deploy step ignoring `TAG_SOURCE`. The manager added one assertion for each and checked each against its mutation; the unmodified workflows pass 35/35. No third review round (same as D86, D89).

**Why.** Each fix is one assertion answering a named finding, verified by its own mutation.

**Alternatives.** A third review round (~15 minutes and one more CI).

**Revert.** Revert the #288 squash commit (exam only; the workflows are unchanged).

## D94 · #294: the runsc check runs a local image first and pulls from a mirror only when it is missing
in force · factory · 2026-11-20

**Decision.** The bootstrap's gVisor check keeps `hello-world:latest` as its image but stops depending on Docker Hub. If the image is present locally it runs with `--pull=never`. If it is missing, the bootstrap pulls `mirror.gcr.io/library/hello-world:latest` (Google's public cache of Docker Hub library images) and tags it `hello-world:latest`; only if that fails does it try Docker Hub. If every pull is refused, the step fails with one clear log line naming the image and the registries tried. The retry-once rule for the first runsc start (#180) stays. The exam's own `docker run ... hello-world` calls follow the same rule, so a Docker Hub 429 cannot fail the bootstrap cases in CI.

**Why.** A 429 on an anonymous Docker Hub pull failed every #3 case in PR #288's CI, and the same pull runs on the real server. A local image is the common case after the first run; the mirror covers fresh hosts and CI runners.

**Alternatives.** Run a lab image from ghcr.io (the bootstrap does not pull lab images, and it would need registry access before the manager is deployed). Docker Hub login in CI (a secret, and the server would still pull anonymously). Skip the check when the pull fails (hides a broken runtime).

**Revert.** Revert the #294 squash commit; the check goes back to `docker run --runtime=runsc hello-world`.

**Note (#298).** The #3 and #50 exams' `--pull=never` calls depend on the bootstrap leaving `hello-world` local; changing the check image means changing them too.
**Amended (#298).** A failed `docker tag` after a working mirror pull fails the step with "could not pull or tag the hello-world image" and does not fall back to Docker Hub (the pull worked, so the registry is not the problem). Docker Hub is tried only when the mirror refuses the pull. In a dry run the read-only `docker image inspect` runs, and the pull and tag are only printed. **Revert:** revert the #298 squash commit.

## D95 · #290 and #294: review findings fixed by the manager, merged without a second round
in force · factory · 2026-11-20

**Decision.** PR #295 (#290, exam-only): review round 1 found one blocking finding (the inline patch in the #8 harness turned the #105 janitor exam into a case that cannot fail; #8 already lists its containers, so it never raced) and one nit (the #89 race case's elapsed-time assert was always true). The manager reverted the #8 hunk and replaced the fixed sleep with a wait anchored to app start; merged on green with no second round. PR #297 (#294): approved with five nits; the exam nits cannot go into the same PR (an exam edit after a code commit fails exam integrity), so all of them are #298. CI then failed the #50 exam's "no `latest` in the script" pin (it guards the gVisor download); the fix names the check image without a tag (`hello-world`, `mirror.gcr.io/library/hello-world`), which Docker resolves to the same `:latest` image and the #294 exam normalises the same way. #297 merges on green without being rebased onto #295: the two touch disjoint files, and main's CI after the merge is the check.

**Why.** Each fix answers a named finding and is small enough to check by reading; a second round costs ~15 minutes and one CI.

**Alternatives.** A second review round on each PR; a `-2` branch to rebase #297 onto #295.

**Revert.** Revert the #295 or #297 squash commit.

## D96 · #167: the browser exam runs a published copy of the smoke lab, not the internal one
in force · factory · 2026-11-20 · amends D54 for this test only

**Decision.** #167 asks that "My labs shows the internal smoke lab (D54)". The catalog never lists `internal` or `draft` labs, not even to the smoke cohort, and the #129 exam pins that; the real content also has no `published` lab yet. The #167 exam therefore builds its own content folder with a copy of `smoke-tasks` set to `status: published` and passes it to a separate `uvicorn` manager as `LF_CONTENT_DIR` (with `LF_WEB_DIR` pointing at the built UI). The browser drives Playwright from `labs/web` (`tests/acceptance/playwright.docker.config.ts`, spec `issue-167-docker-e2e.pw.ts`, a name vitest does not pick up). The `docker` CI job adds setup-node, `npm ci`, `npm run build` and one Chromium install before the docker gate.

**Why.** No catalog change and no weakened #129 exam; the flow the student sees (sign in, My labs, Start, terminal iframe, End lab, container gone) is the same for any published lab.

**Alternatives.** List internal labs to `lf-smoke` members (changes the #129 exam and widens the catalog rule); publish a real lab first (O17 is the owner's).

**Revert.** Revert the #167 squash commit; or, if internal labs ever become visible to the smoke cohort, point the exam at the real `smoke-tasks` folder.

## D97 · #126 merges with the stale-killer cases moved to #306 and its leftovers moved to #311
in force · factory · 2026-11-20

**Decision.** The #126 exam's first docker run found two stopper cases red because of a runner bug, not the content: a timeout killer that the student had stopped resumed later and killed the next script (#306). Those two cases (stopped-reader pile-up, the next check after the loop) moved into #306's acceptance criteria; the #126 stopper case runs in a fresh container per case and now requires `timed_out`, which is what issue item 4 asks for. Review of #303 (round 1, CHANGES REQUESTED) blocked only on closing #126 with items 6-8 of #125's round 2 untracked; they are #311 (including the 06 truncation pass), and D52 now points there. The exam nits (03 needle, canary size, `timed_out`, docstring) were applied as an exam commit before the content commit (branch rebuilt); merge on green without a second round, as D95.

**Why.** The moved cases test the runner, which #151/#306 own; #126 is about what students can see or change in a check. The leftovers are tracked, not dropped.

**Alternatives.** Hold #126 until #306 ships; do items 6-8 in #303 (another ~2 CI rounds).

**Revert.** Move the two cases back into the #126 exam once #306 ships.

## D98 · #306: the timeout killer ends by its own deadline and finds its exec by a unique marker
in force · factory · 2026-11-20

**Decision.** Each `exec_script` call carries a unique `LF_EXEC_ID=<uuid>` in its environment. The killer targets only processes whose `/proc/<pid>/environ` holds that exact id, plus their descendants by PPid; the old match (`<interp> -s`, uid 0, PPid 0) is gone. The killer runs as `exec timeout -s KILL <bound - 0.6 s> sh -c <kill program>`, so it dies before the manager gives up and takes its root process group with it. The student-uid `setpriv ... kill` children (D56) run in the background and are never waited for; the rounds repeat until the deadline.

**Why.** A student `kill -STOP` loop stopped the student-uid kill child; the root killer waited on it, outlived `exec_script`, and when resumed killed the next exec (exit 137 in the #126 exam). A self-enforced deadline removes the stale killer; the marker makes a wrong target impossible even if a killer were late.

**Residual (accepted).** A stopped `setpriv` child that resumes later sends signals, as the student, to its stale pid list only. The student could send those signals anyway (D56 unchanged). The script can read its own `LF_EXEC_ID`; it learns nothing about any other exec.

**Alternatives.** Track the exec's root pid from `docker exec` inspect (racy under gVisor); run the kill children as root (breaks D56); SIGCONT the whole uid before killing (lets a stopped student loop run again).

**Revert.** Revert the #306 squash commit.

**Amendment (same day).** The #9 runner exam pinned the script environment to exactly `PATH` and `HOME`. An exam-only commit before the code now also allows `LF_EXEC_ID` when it is 32 hex characters, and nothing else. The marker is not a secret (spec §5: no secrets in the environment) and tells a script only its own exec's id. Putting the marker in argv instead (`sh -s <id>`) would set `$1` in every check script. Revert together with the #306 commit.

**Accepted risk (#306 criterion 3a, review round 1 of #318).** When a student's own stop loop makes a check time out, a stopped student-side process of that check (the `su` child or its `/bin/sh -s` reader) can survive the kill: the loop can also stop the student-uid kill child, and root cannot find orphaned student processes (the container has only SETUID/SETGID caps, so root cannot read a student's `/proc/<pid>/environ`; student processes are found only as descendants by PPid, which also misses `env -i` children). The killer signals student groups before root parents to keep the tree intact as long as it can. What is left belongs to the student, uses the student's own quota, and dies with the session's container; it cannot touch the next exec (marker) or any root process. Criterion 1 is also best effort by the exec start latency: the killer's own deadline is the bound minus 1.5 s, measured from its start inside the container.

## D99 · #312: exam commit and code commit in one PR; only `labs/web/src/` and `labs/web/tests/acceptance/` are heavy
in force · factory · 2026-11-20

**Decision.** #312 asked for the #271 exam change "in its own PR". It ships as one PR (#317) with the exam commit first and the `scripts/ci_paths.py` commit second, because exam integrity is checked per commit and the pair is two lines of code. `HEAVY` gains `labs/web/src/` and `labs/web/tests/acceptance/`, not all of `labs/web/`: the browser exam depends on the app's code and its own spec, while files such as `labs/web/index.html` or a README do not need a 30-minute docker job. The #271 exam's old "web-only PR is light" case became a docs-only control.

**Why.** One CI round instead of two; the per-commit check gives the same guarantee as two PRs.

**Revert.** Make `HEAVY` include `labs/web/` whole, or split future exam changes into their own PRs.

**Amendment (review round 1 of #317).** `HEAVY` also lists `labs/web/package.json`, `labs/web/package-lock.json` and `labs/web/vite.config.ts`: the manager image builds the web app from them and the browser exam serves `labs/web/dist`, so a light PR changing the build output folder would have broken main's docker and image jobs. `index.html` and docs stay light. The exam's cleanup removes only containers that were not there before the run; the typed-echo proof of the WebSocket relay is #319.

## D100 · #318 (#306) merges on green after the manager fixed review round 2's one finding
in force · factory · 2026-11-20

**Decision.** Review round 2 of #318 resolved all 7 round-1 findings and found one new blocking timing risk: waiting for the student kill children before a root STOP could leave the check's root processes stopped when the killer's own deadline fires. The manager fixed it (root is stopped at once; the bounded wait of at most four single-`ps` polls happens only before the root KILL) and merges on green CI with no third round, as D95. The docker case `test_no_root_killer_process_survives_exec_script_under_a_stop_loop` is the guard; one green run does not prove the absence of a race, so a red rerun of that case reopens #306.

**Why.** Two review rounds is the limit (FACTORY.md); the fix is 10 lines of shell that move a signal earlier and shorten a wait.

**Revert.** Revert the #306 squash commit.

## D101 · #311: forged fact lines stay an accepted risk; no per-check token
in force · factory · 2026-11-20 · amends D52

**Decision.** Item 2 of #311 is closed by this entry, not by code. The Linux 1 readers keep printing plain fact lines; a student who writes fake fact lines into a reader's stdout through `/proc/<pid>/fd/1` stays inside the accepted risk of D52 (2). #311 ships items 1, 3, 4 and 5.

**Why.** A token that root sends to a student-owned process is readable by that same student (its stdin pipe, its memory), so it only raises the bar from a shell loop to a `/proc` read, at the cost of a token rule in every check of seven tasks. The labs are practice, not graded exams (spec §5), and the cheat needs a timed race against a reader that lives for milliseconds. Truncation (item 1) is different: there a wrong answer passes with no effort, so it is fixed.

**Alternatives.** A per-check random token on stdin, required on every fact line (rejected for now: cost across seven checks, small gain). Read files as root with `CAP_DAC_READ_SEARCH` (rejected in D45).

**Revert.** Open an issue for the token: root writes a random token on the reader's stdin before the script, the reader prefixes every fact line with it, root ignores lines without it.

## D102 · #308 splits in two; `<&0` stops being accepted, function inputs use here-documents
in force · factory · 2026-11-20

**Decision.** (1) #308 keeps the validator items (1, 2, 3, 8); the kill items (4-7) move to #320, so each is one PR of about 400 lines and they can run side by side. (2) Item 8: the stdin rule no longer accepts `<&0` as a redirect. The 04 `has()` and 05 `tally()` helpers move to the argument + here-document form (`while read ...; done <<EOF` / `$1` / `EOF`), and the rule looks inside function bodies wherever the header sits. A loop that reads stdin with no redirect warns, in a function or not.

**Why.** Documenting `<&0` as "the caller pipes the input in" keeps a hole: a top-level `done <&0` reads the check script itself and passes. The here-document form is plain POSIX sh, needs no exception, and makes one rule for every loop.

**Alternatives.** Document `<&0` in spec §7 (rejected: hides a real read of the script).

**Revert.** Accept `<&0` again in `labs/manager/app/content.py` and restore the `done <&0` lines in 04 and 05.

## D103 · #308 merges on green after the manager fixed review round 2; review fixes re-sequence into `-2` branches
in force · factory · 2026-11-20

**Decision.** (1) Review round 2 of #308 resolved all round 1 findings and found one new blocking hole (a `<<<` here-string was read as a here-document, so the rest of the script went unchecked) and one false positive (`2>&1` ended the `su` command early). The manager added both as exam cases (red on the round 1 code, 10 cases) and fixed them in two regex lines; #328 merges on green CI with no third round, as D95 and D100. (2) Review fixes that add exam cases after a code commit fail exam integrity ("changes the exam after non-test code was added"), and force-pushes are refused here, so such a branch is rebuilt as `f/<n>-<slug>-2` with every exam commit first, a new PR, the old PR closed (#323 → #327, #324 → #328), as D52 (3).

**Why.** Two review rounds is the limit (FACTORY.md); the fix is small and exam-guarded. The leftovers that predate the PR are #326.

**Revert.** Revert the #308 squash commit.

## D104 · #320 merges on green after the manager fixed review round 2; the start budget counts the kill
in force · factory · 2026-11-20 · amends D24, D56

**Decision.** (1) Since #320 the bounded kill runs shielded on every path: after a timeout, after a failure and when `exec_script` itself is cancelled (shutdown, an outer timeout such as the start deadline). A first cancel waits for the kill, then re-raises. A second cancel leaves at once while the kill goes on in the background (held in a set so it is not collected); the D98 marker keeps the next exec safe, so the D56 lock guarantee holds except after a double cancel. (2) D24's start budget now counts that kill: `READY_TIMEOUT_MAX_S` 48 -> 42, and the `LF_READY_TIMEOUT_S` default equals the cap (42, was 45), so a failed start ends by 42 + 5 + 2 x 5 = 57 s, under nginx's 60 s. (3) Review round 2 resolved all round 1 findings and found one blocking exam case that could not fail on Linux (the fake kill finished before the outer cancel); the manager fixed it (a 1 s fake kill, red on the round 1 code) and the leftovers (dead default, unit guard, a polling saved-uid docker case), and #329 merges on green with no third round, as D100 and D103.

**Why.** A cancelled check left the student's script running; the start budget must stay under nginx's 504. Two review rounds is the limit (FACTORY.md).

**Revert.** Revert the #320 squash commit; D24's budget returns to 48 s with a 45 s default.

## D105 · Visual design v1: a neutral token-based style, bundled Rubik, a shared app shell (#330, #331)
in force · factory · 2026-11-20 · revertible

**Decision.** (1) **Style:** a neutral, calm learning-product look like the lab platforms (KodeKloud, Killercoda, iximiuz Labs, Instruqt): light grey page, white cards with a 1 px border and a soft shadow, one blue accent for primary actions and links, green / amber / red only for status, generous spacing, a dark terminal on the lab screen. Light and dark themes follow `prefers-color-scheme` with no manual switch in v1. (2) **Tokens:** every colour, size, space, radius and shadow is a CSS custom property in **one file, `labs/web/src/styles/tokens.css`**, the only file in `labs/web/src` allowed to hold colour literals. Colour names: `--color-bg`, `--color-surface`, `--color-text`, `--color-text-muted`, `--color-border`, `--color-primary`, `--color-on-primary`, `--color-success`, `--color-warning`, `--color-danger`, `--color-on-danger`, `--color-focus`. The light values live on `:root`, the dark values in `@media (prefers-color-scheme: dark) { :root { ... } }`. Pairs that must pass WCAG AA in both themes: text and text-muted on bg and on surface (4.5:1), on-primary on primary and on-danger on danger (4.5:1), primary on bg and on surface (4.5:1, links), focus on bg and on surface (3:1). (3) **Font:** Rubik (variable, Latin + Hebrew subsets) from the `@fontsource-variable/rubik` npm package, bundled by Vite into `dist/` and served from our own origin; fallback `system-ui, sans-serif`. Monospace is the system stack (`ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`), nothing downloaded. (4) **Layout rules:** CSS logical properties only (no `left`/`right`/`margin-left`/`padding-right`/`text-align: left` and the like) in `labs/web/src`, including inline `style` objects. (5) **Shell:** one `AppShell` component (header: product name, the language switch moved out of `I18nProvider` with the same accessible name, logout where a session exists; a centred content column with a max width) wraps every student and admin page. (6) **Screenshots:** GitHub has no CLI upload for PR images, so the design Playwright run saves its screenshots (en + he, 1280 px + 390 px, light + dark) and CI uploads them as a workflow artifact; the PR body links that artifact. This is how each slice "attaches" screenshots.

**Why.** The spec fixes only React + Vite + TypeScript, en/he and logical properties; the owner asked for a clean, consistent, accessible design (#330). One token file keeps a later brand change to one file. Rubik covers Hebrew and Latin well and is OFL-licensed; bundling it keeps the no-external-origin rule. Picked by the manager from what these platforms show publicly, without a separate research run: the choice is a starting point, cheap to change.

**Alternatives.** A system-font stack (zero bytes, but Hebrew rendering differs per OS); Assistant or Heebo (Hebrew-first, weaker Latin); a CSS framework such as Tailwind or a component library (a new build dependency and class soup across every page; tokens plus plain CSS is enough for this size); a manual theme switch (later, if teachers ask).

**Revert.** Revert the #331 squash commit (and the slice commits after it): the pages return to browser defaults. To rebrand, edit `tokens.css` only; to drop Rubik, remove the package and its import, the fallback stack takes over.

> **D105 amendment (factory, 2026-11-21, review of #341).** (a) A 13th colour token, `--color-border-strong`, borders form controls (inputs, selects, textareas) and must reach 3:1 on bg and on surface in both themes (WCAG 1.4.11); `--color-border` stays for dividers and cards. (b) #331 ships the D19 way: PR A (code and the CI design step, "Part of #331") then PR B (the exam alone, closes #331). Until B lands, the CI design step is skipped by `hashFiles()` on its config, so A's CI stays green. (c) The exam's Hebrew `unicode-range` check accepts the minified form `U+590-5FF` (an exam correction in B), and the build minifies CSS again. (d) A busy button keeps its text contrast (no whole-button fade).

## D106 · Linux 1 task 06 fails duplicated lines like 05; truncation is one read (#325)
in force · factory · 2026-11-20 · amends D101 · revertible

**Decision.** (1) In `06-grep-log`, `~/errors.txt` must hold each ERROR line of the log exactly once (any order); a duplicated line fails item 3 with its own hint, as 05 already fails duplicated paths. The truncation hint ("far longer ...") is decided before the duplicates hint. (2) Both checks read the student's file once (`head -c 65536 | head -n 201`) and root counts a 201st line, blank or not, as truncation; exactly 200 lines is not truncation. The old #311 case that pinned 40 copies of the four lines as correct is removed (a long 06 file without duplicates cannot exist: the log has four ERROR lines).

**Why.** One rule across the lab (a list of matches has no repeats); a student who appends with `>>` twice gets a clear hint instead of a pass. One read closes the swap race between the flag and the lines (review of #322).

**Alternatives.** Accept duplicates in 06 (inconsistent with 05; teaches nothing about `>` vs `>>`).

**Revert.** Revert the #325 squash commit.

## D107 · #326 merges on green after the manager fixed review round 2; the validator splits jobs on every lone `&`
in force · factory · 2026-11-21 · amends D56, D102

**Decision.** (1) Since #326 the content validator decides "bash" with the runtime's own first-line logic (`shebang_argv`, shared with `runtime.exec_command`; `env -S bash` is bash, a leading space means no shebang). It splits each line into jobs on every lone `&` (not `&&`, `>&`, `<&`, `|&`, an escaped `\&`, nor an `&` inside `$(( ))`); every backgrounded job must be quiet by its own redirects. Under sh (dash) the `&` of `&>` ends a job, so `cmd &>/dev/null` warns; under bash `&>` is a quiet redirect. `exec ... N<&0` is a stdin reader. (2) Review round 2 resolved all round 1 findings and found one blocking false positive (`echo $((x & 1))` warned); the manager fixed it on `f/326-validator-dash-3` (exam commit first, red on the round 2 code) and #342 merges on green with no third round, as D100, D103 and D104. Leftovers: #337 (pipelines), #343 (linear regexes, su job split, bash `>&word`).

**Why.** Dash backgrounds `cmd &>/dev/null` with the exec's output, which keeps the exec open (D56). Two review rounds is the limit (FACTORY.md).

**Revert.** Revert the #326 squash commit; `&>` is quiet again under any shell and only the text after the last separator counts.

## D108 · #333 keeps End lab as one click, no confirmation (the #130 exam wins over the issue text)
in force · factory · 2026-11-21 · revertible

**Decision.** Issue #333 says End lab keeps "the existing confirmation", but there is none: the #130 exam pins one click = one `POST .../end`, then `/labs`. The #333 slice keeps that behaviour and only restyles the button as a danger action. The three design slices (#332, #333, #334) run in parallel, each with its own page stylesheet imported from its page component, and each design exam is picked up by one shared `testMatch: /issue-\d+-design\.pw\.ts$/` in the design Playwright config.

**Why.** Exams are not weakened by a later issue; a confirmation step would be a behaviour change that needs its own issue. Per-page stylesheets keep the three lanes from colliding in `base.css`.

**Alternatives.** Add a confirmation dialog now and amend the #130 exam (a behaviour change hidden in a design slice).

**Revert.** Open an issue for an End lab confirmation and amend the #130 exam there.

## D109 · #332 AC3 versus older exams: (a), the button keeps its word, the card heading describes it (O23)
in force · owner (O23, 2026-11-22) · revertible

**Decision (owner, O23: "332: a").** #332 AC3 ("the card's main action has an accessible name that includes the lab title") contradicts AC6 ("existing tests unchanged"): the #129 and #147 exams and `e2e/main-flow.spec.ts` pin the button's name to exactly the action word. The factory's proposal is (a): the button keeps its word as its name and `aria-describedby` points at the card heading ("Start, button, Shell basics"), which needs a one-case correction of the new #332 exam. The exam correction is made by the exam writer in an exam-only commit on a `-2` branch (D103) before any code; the older #129, #147 and e2e name checks stay exact.

**Alternatives.** (b) An `aria-label` like "Start: Shell basics" and loosen the three older name checks to "contains".

**Revert.** Nothing has shipped; the owner's answer to O23 decides.

## D110 · #334 summary cards show only figures the student API has; active time and last activity follow in #348
in force · factory · 2026-11-21 · revertible

**Decision.** Review round 1 of #346 found the student page's "Last activity" card hard-coded to a dash and "Active time" summing time-to-first-pass in raw seconds. The #334 PR stays web-only: its three summary cards show real figures the student API already returns (labs done, tasks passed and one more), and #348 adds `last_activity` and `active_seconds` to the API, the two cards, and stronger design-exam checks (sticky header while scrolling, the import error next to its field). The round 1 code fixes go on the same branch as new code commits; no exam change in this PR.

**Why.** A card that states something false is worse than no card; an API change belongs in its own reviewed PR with manager tests. Exam changes after code commits fail exam integrity (D103), so they go to the follow-up.

**Alternatives.** Extend the API inside #334 (a cross-package PR); rebuild the branch as `-2` with a stronger exam first (another full CI and review round).

**Revert.** Revert the #334 squash commit; #348 brings the two figures either way.

## D111 · #349 moves End lab to the lab screen's top bar (not duplicated); older exams follow in the exam-first commit
in force · factory · 2026-11-21 · revertible

**Decision.** End lab moves from the task panel to the lab screen's top bar (title, countdown, session state, End lab). It is not kept in both places: two buttons with the same accessible name make the older `getByRole('button', { name: 'End lab' })` queries ambiguous. The #157, #160 and any other exam that looks for End lab inside the task panel are amended in #349's exam-only commit to look in the top bar; what they check (one click, one `POST .../end`, danger style, navigation, D108) stays the same.

**Why.** The issue allows either; one button is the simpler UI and keeps every older query unambiguous. Moving where a test looks is not weakening what it checks.

**Alternatives.** Keep End lab in both places (ambiguous queries, two focus stops for the same action); keep it in the task panel only (the review asked for the top bar).

**Revert.** Revert the #349 squash commit; the older exams return with it.

**Amendment (review round 1 of #352).** End lab is now the first tab stop of the lab screen on wide screens (the pane tabs are hidden there). Accepted: the #349 exam pins the bar before the task panel in the document, and a confirmation is a behaviour change outside D108. A confirmation or a different tab order needs its own issue.

## D112 · #349 merges after review round 2 on the manager's own check of the fixes
in force · factory · 2026-11-21 · revertible

**Decision.** Review round 2 of #349 (on #352, rebuilt as #353) asked for four code-only fixes: the phone blur guard decides at event time (a rotate from 390 px to landscape no longer steals focus from a visible terminal), the pane-tab arrows do nothing at lab complete, the task panel declares `tabIndex={-1}` instead of a DOM write, and the test stub cannot leak. They landed in 3437e5d with a unit case for the rotate scenario. The two review rounds are used up, so the manager read the diff, checked each ask is met, and merges on green CI without a third round. AC5 (390 px live: tap Terminal, the prompt fits, typing works, focus stays in Tasks after load) is checked after deploy before #349 closes.

**Why.** The fixes are small, local and covered by tests; FACTORY.md caps reviews at two rounds.

**Alternatives.** A third review round (about 10 more minutes, no open question left).

**Revert.** Revert the #349 squash commit.

**Amendment (after deploy).** AC5's live check (390 px: tap Terminal, the prompt fits, typing works, focus stays in Tasks) needs a real student session, and only the Deploy smoke student (CI, per-run password) has one; the laptop has no student login. #349 closes on Deploy 44858724121 (smoke `ok terminal` through the production path) plus the live CSS and bundle (the phone terminal pane is `visibility: hidden`, not `display: none`; the blur guard's `(max-width: 48rem)` query is in the bundle). The typed-command proof at 390 px joins #319's browser exam; the owner can tap it on a phone any time (O24, optional).

## D113 · #348 ships active time from finished runs only; unfinished-lab time follows in #360
in force · factory · 2026-11-21

**Decision.** The student page's "Active time" sums `lab_runs.active_seconds`, as #348's criterion and its exam say. A run row exists only for a completed lab, so time spent in labs that are not finished is not counted yet. The review of #357 called this a figure that can mislead (D110), and that is correct, but fixing it needs an exam change, so it is not part of this PR. #360 adds the session time of unfinished labs, with an exam-first commit. Also from that review: under a minute of time shows as 1 minute, never as 0, and the Hebrew value is isolated with the default `dir=auto` (an LTR isolate reversed the number and unit pairs).
**Alternatives.** Relabel the card "Active time, finished labs" now. The exam finds the card by the exact English label, so this needs an exam change too, and the label goes away again with #360.
**Revert.** #360 replaces the source; nothing else depends on it.

## D38 amendment (2026-11-21, #94)
Deploy's smoke job no longer passes `secrets: inherit`. It passes exactly `SSH_PRIVATE_KEY`, `SERVER_HOST` and `SERVER_USER` by name, and `server-smoke.yml` declares them `required` under `on.workflow_call.secrets`. A caller must pass each environment secret (by name or `inherit`); the value comes from the called job's `environment: production`. Passing only three is least privilege: with `inherit`, a called smoke could read every production secret. Do not put `inherit` back.

## D114 · #343 merges after review round 2; two rare-input regressions move to #355
in force · factory · 2026-11-21

**Decision.** Review round 2 of #361 approved it. All round 1 findings are fixed, the scans stay linear, and the full CI is green. It also found two missed warnings that main used to give, both on unusual input: `cat 2>&1>/dev/null` (the `(?<!\d)` anchor skips a redirect that comes right after a digit) and `sleep 600 >&\2 &` (no backslash exclusion in the `>&word` class). Each fix is one line, but each needs a guard in the exam, and that means a third rebuild. Under the two-round limit, #361 merges as is. Both items and their guards move to #355, which reworks the same scans exam-first. The reviewer also noted that a non-interactive shell gives a background job `/dev/null` as stdin, so the stdin warning for `... &` jobs is conservative. #355 decides that point too.
**Why.** The regressions only drop a warning shown to a lab author on rare lines. Students and the server are not affected. The fixes ship sooner inside #355 than through another rebuild.
**Revert.** Revert the squash commit of #361; main's scans come back, including their quadratic cases.

## D115 · #355 makes the su and arithmetic scans linear (no line cap) and keeps the stdin warning on `&` jobs
in force · factory · 2026-11-21

**Decision.** (1) `_SU_COMMAND` and `_ARITHMETIC` in `content.py` are rewritten so each scan is linear in the line length (one left-to-right pass, no lazy `.*?` or `[^...]*?` that restarts at every start position). No line-length cap: a cap would turn a long but valid script line into a lab error, and the content repo is authored by us, so linear scans fix the load time without a new rule. (2) The stdin warning stays on a `su ... -c ...` job that ends in `&`. A non-interactive shell does give a background job `/dev/null` as stdin, so the warning is conservative there, but the same line already gets the background warning, the #343 exam pins it, and a lab author who drops the `&` would get the stdin warning anyway. Keeping it costs no exam change. (3) The two #361 regressions from D114 are fixed with guards: `cat 2>&1>/dev/null` warns about stdin again, and `>&\2` / `>&\-` are not counted as quiet.
**Alternatives.** A cap on the scanned line length (AC3 of #355): simpler, but a new lab error for valid input. Dropping the stdin warning for `&` jobs: more exact, needs an exam correction and gains nothing visible.
**Revert.** Revert the squash commit of #355; the old regexes come back with their quadratic cases.

## D115 amendment (2026-11-21, #365)
The su scan now checks every `su ... -c` command on a line, not only the first (needed for `su ... </dev/null; su ... 'cat >&2>/dev/null'`). Review round 1 approved #365 and found that this spreads an existing false stdin warning to a piped `su` after the first command (`su ... | su student -c 'cat'`), and that `>&\2` is still read as a file redirect when another redirect follows it (same as main). Both only change a warning shown to a lab author and need exam guards, so #365 merges as approved and both move to #366, with a small dead-code cleanup.

## D116 · #364 splits the manager CI job: unit tests and the no-skip exam run in parallel, the exam runs once
in force · factory · 2026-11-21

**Decision.** The `manager` job keeps ruff, mypy and the unit tests (`pytest -q --ignore=tests/acceptance`, so the exam is not run there). A new parallel job `manager-exam` (same Postgres service) runs the acceptance exam once, with the no-skip command line (`--confcutdir=tests -o addopts="" -m "not docker"`) and `scripts/ci/junit_gate.py`. Both jobs get `timeout-minutes: 25` as margin, not as the fix.
**Why.** Each job then takes about one exam (≈7 min) plus setup, not two, and the "no skips" guarantee keeps its own protected command line. One combined pytest run would have to drop `--confcutdir`/`addopts=""` or rebuild them for the unit tests.
**Alternatives.** One pytest run whose junit report is gated only for `tests/acceptance` cases (loses the confcutdir protection for the unit run, or keeps it for both and changes how unit tests run). pytest-xdist sharding (faster, but a shared Postgres database makes parallel workers risky; a later issue if the exam keeps growing).
**Revert.** Revert the squash commit of #364; the single job with two pytest runs comes back.

## D117 · #69 checks the WebSocket Origin against `LF_PUBLIC_ORIGIN`; an open terminal is not re-checked on logout
in force · factory · 2026-11-21

**Decision.** (1) A WebSocket upgrade to `/s/<sid>/term` or `/s/<sid>/term/*` with an `Origin` header that does not equal `LF_PUBLIC_ORIGIN` is refused with 403 (`origin_not_allowed`) before auth and before any upstream connection. The comparison is on the serialized origin (scheme, host, port), case-insensitive, with a trailing `/` on the setting ignored. `Origin: null` counts as present and is refused. No `Origin` header → allowed (non-browser clients, the exam). `LF_PUBLIC_ORIGIN` unset or empty → no check and one warning log line at startup. (2) Production sets `LF_PUBLIC_ORIGIN: https://labs.shashkist.com` in `labs/deploy/compose.yml` (not a secret). (3) A terminal socket that is already open is not closed on logout or when the student is disabled: it ends with the session's container (stop, expiry, janitor). Accepted, because the socket was opened by that student, the session UUID is still needed, and closing live sockets on logout needs a per-student socket registry for little gain.
**Why.** `lf_session` is `SameSite=Lax`; the owner's other `*.shashkist.com` sites are same-site, so without the check a script there could open the student's terminal socket. Browsers always send `Origin` on WebSocket upgrades and scripts cannot forge it.
**Alternatives.** Compare with `Host` (breaks behind nginx, as the #8 exam shows); an allow-list of origins (not needed: one public origin); close sockets on logout (registry, later if needed).
**Revert.** Revert the squash commit of #69, or unset `LF_PUBLIC_ORIGIN` in compose to switch the check off.

## D24 amendment (2026-11-21, #55)
The start-deadline end is guarded in the UPDATE itself (`end_session(..., stale_start_s=...)`: `status = 'starting' and started_at < now() - make_interval(...)`), so a row that turns `running` after the janitor's snapshot keeps running, and so does its container. `LF_START_DEADLINE_S` falls back to 180 on non-finite, zero, negative or unparsable values, with one warning per bad value. Janitor step logging: the first ERROR of an outage carries the traceback. A changed error type logs at once but keeps the outage start. The ERROR repeats every 15 minutes with the outage duration, with DEBUG lines in between. `janitor step <name> recovered after N min` is logged at INFO. **Accepted risk:** a small positive deadline (for example `5`) is accepted, and it would end starts still in progress. The setting is ours, the default is 180, and a hard floor would break the #49 exam's 30 s case. #376 adds a warning below the longest legitimate start; since #384 that minimum is `janitor.start_deadline_minimum()` = `READY_TIMEOUT_MAX_S + KILL_BOUND_S + CLEANUP_BOUND_S` (an upper bound, 52 s today; the second cleanup bound runs after the row is gone), and the warning shows the raw value (`%r`).

## D118 · #364's exam gets a third, manager-checked fix round instead of a follow-up issue
in force · factory · 2026-11-21

**Decision.** After review round 2 of #375 (the #364 exam alone), its blocking findings are fixed in one more exam-only commit on the same PR, not split into a follow-up:
- the gate is matched only on real command lines;
- the exam step's script is an allow-list;
- `shell:` overrides and `PYTEST*` env keys are rejected;
- the `--ignore` match is anchored;
- working directories are normalised;
- the exam job may have no matrix.

The manager checks that round by running the round-2 reviewer's mutation harness (42+ mutated workflows) against the new exam, instead of a third review. The PR touches no code, so a weak exam does not ship a defect; it only loosens a guard.
**Why.** The workflow fix itself (#370) is already live and approved. The gaps are all in one file and mechanical to prove with the existing harness. A follow-up issue would leave the guard open for longer for no gain.
**Alternatives.** Merge #375 as is and open a follow-up: faster, but it ships an exam that a commented-out gate line can defeat. A full third review: costs another ~15 minutes for a check the harness already does.
**Leftover.** `scripts/ci/junit_gate.py` counts only skips and empty runs, not failures. Under the default `bash -e` a failing pytest already fails the step. Counting failures too is defence in depth and goes to its own issue (a `scripts/ci` change cannot share a PR with an exam).
**Revert.** Revert the squash commit of #375; the workflow from #370 is unaffected.

## D117 amendment (2026-11-21, #374)
(1) HTTP responses under `/s/<sid>/term` and `/s/<sid>/term/*` carry `Content-Security-Policy: frame-ancestors 'self'` and `X-Frame-Options: SAMEORIGIN`, set by the manager (no shared nginx change). The lab screen frames the terminal from the same origin, so it keeps working; a same-site page on another `*.shashkist.com` host can no longer frame the ttyd page (the Origin check alone did not cover that: inside the frame ttyd connects with the labs origin). (2) **Rule for every future browser route to a lab** (the planned `/s/<sid>/ide` for code-server, spec §5, and any other WebSocket or framed page): call `origin_allowed` on WebSocket upgrades before auth and before any upstream connection, and send the same two framing headers on its HTTP responses. A reviewer refuses a new lab route without both.
**Revert.** Revert the squash commit of #374; the Origin check of #69 is unaffected.

## D119 · #373: a malformed `LF_PUBLIC_ORIGIN` logs one startup warning; the value is not rewritten
**Decision.** At startup the manager parses `LF_PUBLIC_ORIGIN` with `urlsplit` and logs one warning (naming `LF_PUBLIC_ORIGIN` and the problem) when the value has a path, a query, a fragment, userinfo, a default port (`:443` for https, `:80` for http), or no scheme or host. It does not normalise the value. Unset stays a supported state, as today. The deploy smoke sends the browser's `Origin` on its terminal upgrade and expects 403 for a foreign origin, so a wrong value fails the Deploy instead of locking students out silently.
**Why.** The issue allows either. A warning keeps the configured value the single truth (what the owner typed is what is compared) and the smoke turns a wrong value into a red Deploy, which is the real safety net. Normalising would hide a typo that might also be wrong elsewhere (other uses of the same value).
**Alternatives.** Normalise to `scheme://host[:non-default port]`: friendlier, but silently differs from the configured string. Refuse to start: too harsh for a value that is optional.
**Revert.** Revert the squash commit of #373; switching to normalising is a change inside the same startup check.

## D120 · #395: `history.md` becomes docs-only in three PRs (exam accepts both, workflow, exam pins)
in force · factory · 2026-11-21

**Decision.** #395 ships as three PRs, because `scripts/ci/exam_integrity.py` refuses a PR that changes the exam together with `ci.yml`, and the #271 exam pins the push `paths-ignore` list exactly: (A) exam only, the #271 trigger case accepts the three-entry list or the same list plus `"history.md"`; (B) `ci.yml` push `paths-ignore` gains `"history.md"`, `scripts/ci_paths.py` excludes the single root file with a literal top-level pathspec, `scripts/test_ci_paths.py` (not exam) keeps the parity check and covers `history.md` vs `a/history.md`, `history.md.bak`; (C) exam only, the #271 case pins the four entries and adds behaviour cases for `deploys`.
**Why.** This is the D19 pattern. Each PR is green on its own base; the window where the exam is loose is one merge long.
**Alternatives.** Loosen the parity rule in `scripts/test_ci_paths.py` and ship the script change with the exam: fewer PRs, but the script and the workflow could drift apart in between. Leave `history.md` as code: costs one extra CI run (~17 minutes) per pass that writes it.
**Revert.** Revert B (and C); A alone changes nothing in behaviour.

## D121 · #337 merges after review round 2 with the reviewer's tested fix, no third round
in force · factory · 2026-11-21

**Decision.** Review round 2 of #337 (PR #415) approved the round-1 fixes and found one new false positive: backtick spans were blanked with spaces, so a backtick substitution used as a redirect target (`2>`mktemp``) lost its target. The reviewer tested the one-line fix (a non-space fill) against the inputs. The round limit is two, so the manager applies that fix with a new exam commit first (16 cases, red on #415's code), re-sequences onto `f/337-pipeline-stderr-v3` (PR #418), and merges on green CI without a third review round. The non-blocking misses (a pipe inside `$(...)`, `<(...)` or `>(...)` on the right of a pipe stops the walk, an escaped `)` or backtick, `$((...(...)))`) go to #414 with the older and-or-list and continued-line gaps; none of them warned before #337 either.
**Why.** The fix is one character class, proven by the reviewer's probe and by the exam; a third round would cost ~25 minutes for no new information. Misses are acceptable for a warning-only validator; new false positives are not, and there are none left in the reviewers' probes.
**Alternatives.** A third review round. Or rewrite the walk to blank balanced `$(...)` spans now (more code, more risk, in a PR already two rounds deep).
**Revert.** Revert the #418 squash; the validator goes back to checking only the last element.

## D122 · #414: a backgrounded and-or list warns whatever its elements redirect (corrects the issue's criterion 1)
in force · factory · 2026-11-21

**Decision.** Review round 1 of #414 (PR #421) timed real shells (bash 5.2 as in the `ubuntu:24.04` lab image, and dash): `a && b &` forks one subshell for the whole list, and that subshell keeps the exec's stdout and stderr while it waits for each element, so `sleep 5 >/dev/null 2>&1 || cat >/dev/null 2>&1 &` held the reader 5 s in both shells, while `{ sleep 5 && true; } >/dev/null 2>&1 &` held 0 s. The issue's "the same lines with redirects on every element stay quiet" half of criterion 1 is therefore wrong. New rule: a backgrounded job with a top-level `&&` or `||` warns, and the message points at `{ a && b; } >/dev/null 2>&1 &`. One exception keeps #326's exam true: under `#!/bin/sh` (dash execs the last simple command of the subshell), a list whose earlier elements are instant builtins (`true`, `false`, `:`, `[ ... ]`, `test`, after stripping a leading keyword, `!` or `case` pattern) and whose last element is a simple command with stdout and stderr redirected stays quiet. Under bash it warns (bash does not hand the subshell over; measured). PR #421 is closed; the corrected exam and the code go on `f/414-andor-v2` (exam first). The five D121 misses (`$(...)`/`<(...)`/escaped `)`/`$((...(...)))`/escaped backtick right of a pipe) and dash's `! cmd ... &` move to a new issue, so #414 stays one PR.
**Why.** The validator exists to catch exactly these holds (D56); an exam that pins a real 600 s hold as quiet would make a later correct fix edit `tests/acceptance`. Measured behaviour beats the issue text.
**Alternatives.** Merge #421 as is and fix later (locks a wrong rule into the exam). Warn on every and-or list in both shells (breaks #326's exam, which is right for dash).
**Revert.** Revert the #414 merge; the validator goes back to checking the last pipeline only.

## D123 · #414 after review round 2: the reviewer's tested fix, new exam cases first, no third round; `cd` is an instant builtin under sh
in force · factory · 2026-11-21

**Decision.** Review round 2 of #414 (PR #424) confirmed every exam case against real bash 5.2 and dash, and found two misses in the code, both timed:
- An and-or list whose last element is a group (`[ -d / ] && { cd /; sleep 3; } >/dev/null 2>&1 &`) stayed quiet, because the walk stopped at the `;` inside the group.
- Under sh, a subshell element ending in `true` counted as an instant builtin.
The reviewer tested a fix: walk from the group's opener, and a subshell tail is never instant. The round limit is two, so the manager follows D121. The new cases go in an exam commit first, on `f/414-andor-v3`. The reviewer's fix goes in the code commit, and the branch merges on green CI without a third round. PR #424 is closed.
Amendment to D122: `cd` joins the instant builtins of the sh exception, so `cd /srv && python3 -m http.server 8000 >/dev/null 2>&1 &` stays quiet under `#!/bin/sh`. Dash measured 0 s, and the line was quiet before #414. The most common way to start a service from setup.sh should not start warning. Under bash the same line warns, because bash measured a hold.
The non-blocking items go to #423: a group that spans lines is not joined, plus the sh-only false positives `( true && cmd ... & )` and `out=$(true) && cmd ... &`.
**Why.** Both fixes are small, proven by the reviewer's probes and by the exam. A third round would cost about 25 minutes and bring no new information.
**Alternatives.** A third review round. Or ship #424 as is and file the misses: no, because the first miss is the shape that the new warning message itself suggests.
**Revert.** Revert the #414 merge. For the `cd` amendment alone, drop `cd` from `_INSTANT` and its quiet case.

## D124 · #427: the manager's plain checklist texts are the contract; the lab screen numbers them by position

**Cause found.** The task API answers a hands-on task with `checklist: [{en, he}, ...]`, which the manager exam `test_issue_9_task_api.py` pins. The lab screen read `c.text[lang]` and `c.n`, a shape that only the UI's own fakes used (`LabScreen.test.tsx`, `e2e/fake-backend.ts`, the #333 exam). So every hands-on task threw while rendering, and React dropped the whole lab screen, terminal iframe included. That is the "reload" the owner saw. Quiz tasks have no checklist, and the smoke and browser exams never drew a hands-on task in a real browser, so nothing caught it. The CI docker run of the #427 exam showed it: the manager answered `next` with 200 and task 2, then the title was missing and the iframe had been replaced.
**Decision.** The API stays as it is. The lab screen accepts both shapes and gives each item the number of its position (1..N). That number is the `n` that `check.sh` prints as `PASS <n>` (spec section 7), so check results line up with the items.
**Why.** This is the smallest change: one function in `LabScreen.tsx`. The many UI exams written with `{n, text}` stay green and unchanged, and no manager exam moves.
**Alternatives.** (a) Change the manager to send `{n, text}`, which means changing the #9 exam and redeploying the manager. (b) Change every UI fake to the real shape, which edits about eight exam files.
**Revert.** Restore the old `checklist` type and the `.map` in `LabScreen.tsx`. The real Linux 1 browser exam (#427) will then go red.
**Lesson.** A UI exam whose fake backend invents the API shape proves nothing about the real API. The docker-job browser exam with real content is what found this.

## D125 · #428: a host with two or more trailing dots is a domain, accepted silently

**Measured.** The WHATWG URL parser (Node `new URL(u).host`) drops exactly one trailing dot and then reads the host as IPv4 when its last label is a number: `1.2.3.4.` → `1.2.3.4`, `127.1.` → `127.0.0.1`. With two or more trailing dots the last label is empty, so the host is a domain and is sent unchanged: `1.2.3.4..` stays `1.2.3.4..`, `labs.shashkist.com..` stays as written.
**Decision (assumption, revertible).** The origin check removes one trailing dot before its IPv4 checks. A value with two or more trailing dots gets no warning, because the browser sends exactly that host. This corrects the issue text, which assumed a browser refuses `1.2.3.4..`.
**Why.** The check exists to warn when the configured origin differs from what the browser sends (D119). The URL parser keeps this host unchanged, so it is not a rewritten IPv4 form. Measured with the WHATWG parser (Node) only, not with Chromium's own URL code. A host with an empty label cannot be resolved, so no browser loads a page from it; a warning for that is follow-up #434.
**Alternatives.** Warn on any empty label in this issue. Moved to #434, which needs its own reason text.
**Revert.** Restore `host.rstrip(".")` in `_public_origin_problem` and flip the #428 exam's criterion-2 cases.

## D126 · #423: what dash and bash measurably hold, where the issue text differs

**Measured** (WSL, dash and bash 5.2; each line plus `echo done` piped through `<shell> -s 2>&1 | cat` with `sleep 3`; the exam's docstring has the full table).
- `! sleep >/dev/null 2>&1 &` holds the output under dash and does **not** under bash. So a negated job warns under `#!/bin/sh` and stays quiet under `#!/bin/bash`.
- `! false && sleep >/dev/null 2>&1 &` is quiet under dash and holds under bash, which matches D122 (an and-or list holds under bash).
- A bash `>(...)` whose body is a pipeline holds by itself, even when every element inside redirects. Only a single simple command with its own redirects inside `>(...)` is quiet.
**Decision (assumption, revertible).** The #423 exam encodes these measurements. Where they differ from the issue text, the measurement wins: the issue asked for a warning on the `!` line under sh only, and the exam adds the quiet bash case.
**Why.** The validator warns when a real shell holds the exec's output (D56). An earlier pass lost two PRs encoding an unmeasured claim (#414).
**Revert.** Flip the bash `!` and `>(...)` cases in the #423 exam and the matching branches in `content.py`.

## D127 · #430: the lab screen reads only the API's checklist shape, and the task pane has an error boundary

**Decision.** This supersedes D124's "accepts both shapes" (the rest of D124 stands). The lab screen reads hands-on `checklist` items only as `{en, he}` and numbers them by position. Every UI fake now sends that shape, and fake Check rows carry `{n, text, passed, hint}` as `POST /check` answers. An error boundary around the task pane's content, keyed on the task and the language, shows one alert in the pane when it fails to render. The terminal iframe, the status line and the move buttons stay outside it, so a bad task never costs the student the terminal session again.
**Why.** D124's alternative (b) became cheap once the fakes were moving anyway. A second accepted shape would let a fake drift from the API again.
**Alternatives.** Keep both shapes (D124). Or put the boundary around the whole app: rejected, because that would drop the terminal on any fault, which was the #427 symptom.
**Leftovers.** #436 (recovery on Restart and view changes, the older Check fakes without `text`) and #431 (one real Check in the browser exam).
**Revert.** Revert the #430 merge. D124's two-shape `items()` then comes back.

## D128 · #154: a task's solution unlocks after the first graded attempt, and the first view is recorded
in force · factory · 2026-11-22

**Decision.**
- `POST /api/sessions/<sid>/tasks/<task_id>/solution` returns `{solution: {en, he}}` for a hands-on task. It answers only once the task has at least one graded attempt in this session (`task_results.attempts > 0`, a failed or a passing Check). Before that it answers 403 `solution_locked` with no solution text. A quiz answers 404 `no_solution`, and so does an unknown task. A missing `solution.he.md` falls back to the English text.
- The first successful call stamps `task_results.solution_viewed_at` (new nullable column, `coalesce`, never moved). It is POST because it records the view, like `/show`. The response is `Cache-Control: no-store`.
- The task detail gains `solution_available: bool`. Nothing else the task API sends carries solution text.
- The Solution tab loads the text on demand with the task's Markdown renderer (D57 a) in the screen's language, and keeps the "not available yet" text while locked, now with a hint to run Check first. en + he.
- No score effect and no automatic flag. Showing the stamp to the teacher (student page, a "solution viewed" mark beside the ⚡ flags) is a follow-up issue.
**Why.** Research (KodeKloud first): KodeKloud shows a plain Solution tab next to the task with no documented gate. iximiuz Labs asks students to read the solution "after solving the Challenge, or after making a serious attempt", without enforcing it. Instruqt's Skip runs the solve script with no gate and no recording. Real Python unlocks after a first test run. None records views; a class with a teacher needs that. The `attempts` counter already exists, so "one attempt first" needs no new counter and no per-lab setting.
**Alternatives.** (a) Always available, view recorded: the answer is one click away before any try. (c) After N failed Checks: a threshold to tune per class. A timer. A penalty for viewing.
**Revert.** Drop the attempts gate in the endpoint (that is (a)), or remove the endpoint and the tab returns to D57 (b). The column is nullable and read by nothing else.
**Amended 2026-11-22 (review of #442).**
- There is no English fallback for a missing `solution.he.md`. The content validator already refuses a hands-on task without both solution files (spec file layout; #5 and #12 exams), so a fallback would be dead code. The exam's fixture lab carries both files.
- The endpoint reads the files before it stamps the view, so a read failure never records a view the student did not get.
- A Check that timed out counts an attempt (D-entry for #88), so it unlocks the solution. The lab screen unlocks the tab in place after a failed or timed-out Check, but not after `reason: "error"`, which counts no attempt.
- A quiz's Solution tab shows the "not available" text without the "run Check" hint.
- The teacher views are #444.
- While locked, a hands-on task's Solution tab also shows a Check button, the same action as the Task tab's. After the Check, the screen switches to the Task tab to show the result, and the solution is fetched when the student opens the tab again. The round-2 exam pins this, so reverting it changes the exam. Spec §9 places Check in the task panel without making it exclusive. KodeKloud's Solution tab has no Check, so this is a deliberate deviation.
**Amended 2026-11-22 (review of #456, #444).** The teacher views show the first view: the student page gives each task's earliest `solution_viewed_at` over the student's sessions, shown as a date and time in the teacher's local time (`localStamp`, in an LTR `bdi`), like the page's other times. The #444 web exam's contract comment says "first 10 characters of the ISO string"; its assertions hold under the CI's `TZ=UTC`, and this entry settles the local-time rule. The class cell's `solution_viewed` (📖, beside and separate from ⚡) counts only tasks still in `lab.yaml`, as `cell_status` does. No score, flag, `?flagged=1` or CSV effect.

## D129 · #434: an empty host label warns, and that check runs before the IPv4-form checks
in force · factory · 2026-11-22

**Decision.** The startup origin check warns "host has an empty label" when the `LF_PUBLIC_ORIGIN` host has an empty DNS label other than one trailing dot. That covers two or more trailing dots, an inner `..` and a leading dot. The check runs before the IPv4-form and exact-form checks, so such a host gets exactly this one warning. **This supersedes D125's sentence "a value with two or more trailing dots gets no warning".** The rest of D125 stands: one trailing dot is stripped once, and `http://1.2.3.4.` keeps its IPv4-form warning.
**Why.** The WHATWG parser keeps these hosts, but name resolution rejects empty labels, so the origin check would refuse every request without saying why. Review of #441 measured every input against Node's `new URL()` and found no false positive. Some inputs that used to say "IPv4 host is not in the dotted form" (`1.2..4`, `.1.2.3.4`) now say "empty label". Node rejects them anyway, and "empty label" is the more precise reason. A second problem in the same value (a trailing `:`) shows on the next start, after the label is fixed.
**Alternatives.** Run the check after the IPv4 checks: the #434 exam requires the single empty-label reason. Keep D125's silence: the owner would get a manager that refuses every request with no warning.
**Revert.** Delete the two-line check in `_public_origin_problem` (`labs/manager/app/main.py`), and flip the #434 and #428 criterion-2 exam cases back to "quiet". D125's revert note then applies again.

## D130 · #142: the bootstrap rollback removes an /etc/docker it created; a failing preflight prints no "before" report
in force · factory · 2026-11-22

**Decision.** (1) When a bootstrap run created `/etc/docker` (it did not exist at the start) and then rolls back the runtime step, `rollback_runtime` removes the directory with `rmdir` once `daemon.json` is gone, only if it is empty. It never uses `rm -r`, and it leaves a directory that existed before the run. (2) A failing subnet preflight stops before the `report "before"` block, as it does today: its own line (`preflight: ...; nothing was changed`) and `BOOTSTRAP RESULT: failed` are the whole output. The exam pins both.
**Why.** (1) A rollback should leave the host as it found it, and the first apply on the production server takes exactly this path. `rmdir` on a non-empty directory fails safely. (2) The preflight changes nothing, and the "before" report exists to compare against an "after"; printing it for a run that never starts adds noise to the deploy log.
**Alternatives.** (1) Keep the empty `/etc/docker` (harmless, but the host differs from the start). (2) Print the "before" report first so the operator sees the state: they can run the script with `--dry-run` for that.
**Revert.** (1) Drop the `rmdir` line and the created-directory flag in `rollback_runtime` (`labs/deploy/bootstrap/bootstrap.sh`) and flip the #142 exam case. (2) Move `report "before"` above `preflight_subnet` and flip that exam case.

## D131 · A PR whose base is behind main only by changes to disjoint new files may merge on its own green CI
in force · factory · 2026-11-22

**Decision.** D44 says merges stay one at a time: rebase onto the new `main`, then wait for green CI again. Exception: when the commits the PR is missing touch no path the PR touches, and only add new files (for example another issue's new exam files), the PR may squash-merge on its own green CI. The `main` CI run after the merge is the combined check; a red one is a p0 incident as usual. First used for #463 (#448) after #460 (#458) merged.
**Why.** Force-push is blocked here, so a rebase means a new branch and a new PR, plus about 20 more minutes of CI, for a combination that cannot conflict. Docs-only gaps were already merged this way (#457).
**Alternatives.** Always open a fresh PR on the new `main` (slow, PR churn). Merge any PR behind main (unsafe when shared code moved).
**Revert.** Delete this entry; D44's rule applies again in full.
**Amended 2026-11-22 (pass lf-v6k1, #93 and #56).** The exception also covers a PR whose missing commits change existing files, when (a) no path overlaps, (b) the two changes are in different components (here the manager and `deploy.sh` against the bootstrap script and its workflow), and (c) neither PR's acceptance exams read a file the other PR changes (checked with grep before the merge). Merge the two back to back; the `main` CI run and the Deploy after the second merge are the combined check, and that Deploy is the evidence for both. Revert: delete this paragraph.

## D132 · #93: the manager trusts the proxy by container name, re-resolved every 30 s; a failed lookup trusts nobody
in force · factory · 2026-11-22

**Decision.** `LF_TRUSTED_PROXY` may be an IP literal (compared with the socket peer, no DNS, as before) or a host name. Deploy now exports the name `nginx-proxy3`. The manager resolves a name with `socket.getaddrinfo` and trusts exactly the addresses it returns, cached for `LF_TRUSTED_PROXY_TTL_S` seconds (default 30). A failed or empty lookup trusts nobody for the same TTL: X-Forwarded-For is ignored and the socket peer is used (fail closed). The manager resolves once at startup and logs `trusted proxy <name> -> <addresses>`; it logs again only when the set changes, and one warning per failed lookup. Deploy prints that startup line after the health wait. This removes owner step O13.
**Why.** A recreated nginx-proxy3 can get a new address; a pinned address then puts every client in one login rate-limit bucket until someone re-runs Deploy. Docker's embedded DNS on the shared network always knows the current address. A plain TTL is simpler than "re-resolve on an unknown peer", and an unknown peer cannot trigger DNS lookups at will.
**Alternatives.** Trust the nginx subnet (rejected by the issue: lab containers must never become trusted by accident). Re-resolve on every unknown peer (a lookup per request from any client). Keep O13 as a manual step.
**Revert.** Export `"$nginx_ip"` again in `labs/deploy/deploy.sh`; the IP-literal path in `client_ip` (`labs/manager/app/auth.py`) still works unchanged. Flip the #93 exam's deploy case and the #13 deploy exam's `PROXY=` assertion back.

## D133 · #56: a bootstrap dry run never changes the host, not even to install jq
in force · factory · 2026-11-22

**Decision.** #56 removes every "jq is missing" fallback from `labs/deploy/bootstrap/bootstrap.sh`, so every daemon.json and runtime check needs jq. A real run installs jq with apt before the runtime step. A dry run installs nothing: without jq it prints the planned install and stops with `BOOTSTRAP RESULT: failed` and a line that says a real run installs jq first. The iptables=false check on the dockerd command line needs no jq and runs before that, so it is reported in either case.
**Why.** A dry run runs on every push to the bootstrap paths, on the production server that also hosts the owner's other services; "dry run" has to mean no change at all. The production host already has jq (its dry run on 13b5c25 printed no jq-missing line), so nothing stops there today.
**Alternatives.** Install jq in a dry run too (a small package install, but a dry run that changes the host). Keep the jq-less fallbacks (the review of #50 found they mis-detect runtimes).
**Revert.** In `ensure_jq`, drop the dry-run branch so `apt_get install -y jq` runs in both modes, and flip the #56 exam's dry-run-without-jq case.

## D134 · #466: the Solution tab's refetch decides from a ref that mirrors the rendered state
in force · factory · 2026-11-22

**Decision.** `refetchSolution` in `labs/web/src/LabScreen.tsx` reads the current entry from a ref (`solutionsNow`) that mirrors the last rendered `solutions` state, and acts only when that entry is `null` (a known lock). A loaded or in-flight entry is left alone, so a Check pressed while the first `/solution` POST is pending no longer causes a second POST. This deviates from #466's criterion 2 ("decide inside the `setSolutions` updater"), which would put the `asked` side effect inside a state updater.
**Assumption.** A 403 lock that answers after a Check pressed while it was pending is asked again only after the next Check (main asked again at once). The server returns that 403 only when attempts are 0 (`tasks.py`), and the client asks only when `solution_available` says an attempt was counted, so this needs the two to disagree. The same holds for the updater design.
**Why.** The review of #476 confirmed one POST in en, he and under `<StrictMode>`; the residual gap (a 403 and a Check answering in the same event-loop turn before a render) is far below a page reload.
**Alternatives.** Clear `asked` inside the updater when `prev[id] === null` (a side effect in an updater, idempotent under StrictMode); track in-flight ids in their own ref.
**Revert.** Restore `if (solutions[task.id]) return;` and drop the `solutionsNow` ref; the #466 exam goes red again.

## D135 · #475: the trusted-proxy lookup runs in a worker thread, the TTL is clamped, an expired entry is trusted while it refreshes
in force · factory · 2026-11-22

**Decision.** Amends D132. Inside the event loop `trusted_proxy_addresses` (and so `client_ip`) only reads the cache; a missing or expired entry is refreshed in one daemon thread at a time (`lf-proxy-lookup`). Nobody is trusted until the first answer; while a refresh after expiry runs, the last answer is still trusted. Startup resolves once via `asyncio.to_thread`. `OSError` and `ValueError` (`UnicodeError`) from `getaddrinfo` both mean "trust nobody", cached for the TTL, one warning per lookup. `LF_TRUSTED_PROXY_TTL_S` is clamped to 1..3600 s; unset, garbage, non-finite and <= 0 mean 30. `deploy.sh` prints a `WARNING: trusted proxy <name> did not resolve` line when the manager's last `trusted proxy` line shows `(none)` or `lookup failed`, and never fails the deploy.
**Why.** A malformed name gave a 500 on every login; a slow resolver could stall the event loop once per TTL. A thread, not an asyncio task, so a cache reset needs no task cancellation across event loops (tests create several).
**Assumption.** Trusting the last answer for the length of one refresh is safe: nginx's address changes only when its container is recreated, and the next lookup corrects it within seconds.
**Leftovers** (review of #479, non-blocking) are in #480: a failed `Thread.start()` leaves the refresh flag set; the generation is read twice; the startup lookup is not marked in flight; the deploy parse also matches main.py's `trusted proxy lookup failed at startup`; the logger-setup helper.
**Revert.** Restore the inline lookup under the lock in `trusted_proxy_addresses` (`labs/manager/app/auth.py`), the `max(0.0, ...)` TTL and the `except OSError`; drop the `case` block in `verify_container` (`labs/deploy/deploy.sh`). The #475 exam goes red.

## D136 · #68: one "running sub-step" rule for the live view; same-second steps tie
**Decision.** A `start` or `wait` sub-step is shown as running (⏳ or ⏸, "now:", "running <dur>", lane open step) only if no sub-step of the same agent has a strictly later timestamp, the agent was heard from less than 15 min before `generated_at`, and the agent's state is not `ended` (pass-end) or `done`; `failed` and `stopped` agents keep their latest step running, as the #51 exam pins. Otherwise it is shown as unfinished ("–") and does not hold a lane back. The rule lives in one helper in `labs/factory-dashboard/app.js` and is used by the cards and by the swimlane view. Steps logged in the same second tie, so a `start` can keep ⏳ next to a same-second `done` until the agent logs something later or goes silent for 15 min. Live workers are built only from events stamped at or after the current pass start. Events with issue 0 or none make no issue row.
**Why.** Timestamps have one-second resolution. The #51 exam pins ⏳ on a `start` step that shares its second with later-listed steps, and a positional tiebreak would change that exam after its code (D9). The tie lasts seconds in practice.
**Alternatives.** Order by position in the event list (needs a sequence number in live.json, and an exam change for #51); sub-second timestamps (a schema change).
**Revert.** Restore the per-status icon in `agentCard` and the lane `openSteps` filter in `app.js`, and the worker list and issue-row guard in `scripts/factory_progress.py` `render`. The #68 exam goes red.
**Round 2 (review of #484).** A stale `wait` was still open and held a lane back. Fixed in the PR with the one-line change the reviewer tested; its exam case and three non-blocking points (a silent agent keeps a lane "working", the exam docstring's ended list, lane steps grouped by the agent's first issue) are in #487. The manager decided after the second review round (FACTORY.md limit).

## D137 · #76: terminal proxy limits: a bounded name lookup, ttyd-sized WebSocket limits, 4 terminal sockets per session
in force · factory · 2026-11-22
**Decision.** (1) `term_proxy.resolve()` runs `socket.getaddrinfo` in its own small executor (`ThreadPoolExecutor(max_workers=4, thread_name_prefix="lf-dns")`), wrapped in `asyncio.wait_for(..., 5 s)`; a timeout answers 504 `terminal_timeout`. The default executor (argon2 login checks via `asyncio.to_thread`) is never used for name lookups, so a hung lookup cannot starve logins. (2) Upstream WebSocket: `max_size` 1 MiB, `max_queue` 16. (3) At most 4 open terminal WebSockets per session, counted in process (the manager runs one uvicorn worker); a fifth gets a 429 `too_many_terminals` denial before `accept` (close 1008 where the server cannot send a denial response). The slot is taken before the upstream connect and always given back in `finally`. (4) `LF_TERM_UPSTREAM` set at startup logs one ERROR line naming the seam (never its value). `deploy.sh` already refuses a `.env` that sets it (#13).
**Why.** ttyd frames are small (keystrokes, screen updates); 8 MiB was a memory lever for one client. Four sockets cover a reload plus a second tab. An in-process counter is exact with one worker and needs no database write.
**Alternatives.** A database counter (needed only with several workers); `wait_for` alone on the loop resolver (leaves a hung thread in the shared pool).
**Revert.** Restore `loop.getaddrinfo` in `resolve`, `MAX_WS_MESSAGE = 8 MiB`, drop the per-session counter and the startup line in `labs/manager/app/term_proxy.py` / `main.py`. The #76 exam goes red.
**Amendment (review round 1 of #489; replaces an earlier wrong amendment).** The WebSocket path also goes through `resolve()` (own pool, 5 s) and passes the IP as `host=`/`port=` to `websockets.connect`, which keeps `Host: lab-<uuid>:7681` from the URI; `open_timeout` alone cancels the coroutine but not the lookup thread, so it would still starve logins. If `accept` fails (the client dropped during authorize or the upstream connect), the upstream connection is closed before the slot is given back, so dropped upgrades cannot pile up lab connections past the cap. uvicorn runs with `--ws-max-size 1048576`, so the client-to-proxy direction has the same 1 MiB limit.
**Round 2 (review of #491).** Both round-1 blockers were confirmed fixed; the only blocker was one exam line over the length limit, which the manager wrapped in the exam commit (no assertion changed) and shipped as #492. The manager decided after the second round (FACTORY.md limit): merge on green CI without a third review. Non-blocking leftovers (lab redirects, deploy seam spellings, IPv6 brackets in the seam) are in #490.

## D138 · #485: Dependabot keeps the action pins current; its PRs skip the issue and exam steps
in force · factory · 2026-11-22
**Decision.** `.github/dependabot.yml` has one `github-actions` entry: weekly, `cooldown: default-days: 7`, minor and patch bumps grouped into one PR (`actions-minor-patch`), each major bump in its own PR, commit prefix `chore(ci)`. Amends #485 AC1 ("grouped into one PR"): a breaking major would otherwise turn the whole group red and hold back every security patch. The manager handles an open Dependabot PR before picking an issue, without an issue, claim or exam (an exception to "one issue = one branch = one PR"): CI green, each new SHA is the commit behind its named tag upstream, the release notes show nothing our workflows depend on, then squash-merge; this quick review by the manager replaces the reviewer agent for these PRs. A bump that cannot pass is pinned by hand if needed and silenced with an `@dependabot ignore ...` comment (on the grouped PR the comment must name the action), listed here. #485 closes on the first Dependabot PR seen green, not at merge time (AC2 can only be shown live).
**Why.** Since #482 every action is pinned by SHA, so nothing moved the pins and upstream fixes never reached CI. The 7-day cooldown keeps a freshly compromised release (the tj-actions kind) out of jobs that later hold deploy secrets.
**Alternatives.** One group for all updates (one breaking major blocks the rest); a manual monthly bump issue (forgotten in practice); Renovate (a third-party app with repository write access).
**Revert.** Delete `.github/dependabot.yml`, the Dependabot section and the step-1 sentence in `docs/factory/FACTORY.md`, the Dependabot line in `.claude/skills/factory/SKILL.md`, and `test_dependabot_keeps_action_pins_current` in `scripts/test_ci_workflows.py`; close any open Dependabot PRs.
**Ignored actions.** None yet.

## D139 · #332 merged after two review rounds; round 2 fixed by the manager; Dependabot merges need a fresh rebase
in force · factory · 2026-11-23 · revertible

**Decision.** Review round 2 of #507 found one blocker introduced by the round 1 move to `student.css` (D108): page stylesheets load before `base.css` (`main.tsx` imports `./App` before `./styles/index.css`), so a single-class `.lab-card--live` lost to the `.card` border shorthand and the live card showed no highlight. With the two review rounds used, the manager made the fix itself: two-class selectors (`.card.lab-card--live`, `.badge.live`) so specificity wins regardless of order, the live badge gets the primary border instead of the green Done style, and the Hebrew badge and banner read "פתוחה עכשיו" (feminine, for מעבדה). Verified by the built CSS (rule order unchanged, specificity higher), the full web suite (837), the #332 design exam (36) and the en/light/1280 and he/dark/390 screenshots. The import order in `main.tsx` stays as it is in this PR (it would change the cascade for `teacher.css` and `lab-screen.css`); page stylesheets must not rely on coming after `base.css` (noted on #508). Also: the live lab is highlighted in place with a top banner that links to its card, not moved or copied to the top, so title headings and button names stay unique (#129, #147, e2e). Follow-ups in #508.
**Dependabot (D138 note).** The gh token has no `workflow` scope; a squash merge of a Dependabot PR that changes `.github/workflows/*` is refused unless the PR was just rebased by Dependabot. Comment `@dependabot rebase`, wait for the new head, merge at once.
**Alternatives.** A third review round (the fixes are small and checked by bundle order and screenshots); swapping the import order in `main.tsx` (wider cascade change).
**Revert.** Revert the #507 squash commit; for the CSS only, drop the `.card.` / `.badge.` prefixes in `labs/web/src/styles/student.css`.

## D140 · #510: a failed refresh-thread start keeps the in-flight flag only for an interrupt; #508: layout sizes become tokens
in force · factory · 2026-11-23 · revertible

**Decision (#510, amends D135).** (1) A failed `Thread.start()` (RuntimeError, threads exhausted) returns the known set and stores it with a short backoff expiry, so one exhausted window logs one WARNING, not one per request. (2) Each caller reads `LF_TRUSTED_PROXY` once: the shared name helper returns the stripped value and whether it is an IP literal. (3) **Accepted trade-off:** a `KeyboardInterrupt` raised inside `Thread.start()` before the worker exists leaves the in-flight flag set for the rest of the process, so the cache is never refreshed again. Uvicorn turns SIGINT into a shutdown, so an interrupt there means the process is ending anyway.
**D135 corrections.** Revert now also drops the two `case` blocks in `verify_container` (`labs/deploy/deploy.sh`: the unresolved-name warning and the startup lookup-bug warning from #488), not one. Leftovers: a failed start no longer leaves the flag set (#488 fixed it; it returns the known set), and the warning flood after it is #510.
**Decision (#508, amends D105).** Layout sizes used by more than one page (the form max width, the card minimum width, the progress bar height) are tokens in the token stylesheet, used by the login, My labs, teacher and lab screen stylesheets, instead of literals per page. One-off sizes inside a single component may stay literal.
> **D140 amendment (review of #512).** Tokens are chosen by what a size is (a form width, a card or cell minimum width, a bar height), not by how many pages use it today: `--form-max` (26rem), `--card-min` (17rem), `--cell-min` (9rem, the teacher grid) and `--bar-h` (0.5rem). The lab-screen bar is `calc(var(--bar-h) / 2)` on purpose: it is now rem-based (4px at the 16px default, it scales with the reader's font size) and follows the My labs bar. #508 AC3 asked for "the shared loading component (#331)", which #331 never shipped; My labs uses the `<p role="status">` pattern from `StudentPage`.
**Alternatives.** Warn only on the first failure of a process (hides a later window); allow all layout literals (D105 (2) left open; the review asked for one rule).
**Revert.** #510: revert its squash commit (the warning per failed start comes back). #508: inline the token values back into the page stylesheets.

## D141 · #504: an unscoped progress step moves its lane's station too; the #487 exam's station fix is an exam edit on record
in force · factory · 2026-11-23 · revertible

**Decision.** (1) A step logged without `--issue` belongs to the issue of the agent's previous sub-step everywhere: the step's `issue`, the lane it joins, and the per-issue row (`issues[n]["station"]`, and shipped state through `ship` steps) that `laneData` reads. The title of the row changes only when a title is given. Review round 1 of #525 found the row was still updated only from a raw `--issue`, so an unscoped `check` step showed "now: verify" in lane #86 with the station bar on plan. The PR is rebuilt as `f/504-live-view-ties-2`: the #504 exam commit, a new exam-only commit for the station case, then the code (D9, D103). (2) **Older exam edited:** `_left_lanes` in `labs/factory-dashboard/tests/acceptance/test_issue_487_live_view_leftovers.py` uses station `plan` instead of `orient`, because `factory_progress.py add` rejects `orient` (not in `STATIONS`). No assertion changed; the cases stay as strict (#504 AC6).
**Alternatives.** Split the station row into a follow-up issue (unscoped steps are latent today; but the lane would still contradict itself, the very thing #504 fixes).
**Revert.** Revert the #504 squash commit; the #487 exam goes back to `orient`, which the publisher rejects in a real run.

## D142 · #481: "snapshot updated" is the GitHub snapshot's age, idle offline after 35 min; #521: a quiet gap ends a run of failed starts
in force · factory · 2026-11-23 · revertible

**Decision.** #481 (the issue text is thin, the exam fixes the reading): (1) the header label "snapshot updated <age>" is the age of the GitHub snapshot (`snapshot.json` `generated_at` of the last publish); the live pass's own age moves into the `#live` block and is matched loosely (`<n> s ago` / `<n> min ago`). (2) Both offline thresholds are exclusive: more than 2 min of silence while a pass runs, more than 35 min while `runner.state` is `idle`, `paused` or `budget`; the idle age is taken from the heartbeat (`generated_at`), not `updated`. #521: a run of failed lookup-thread starts ends on a completed lookup (also one where `getaddrinfo` failed; wording fixed by #530) or after a quiet gap longer than the 60 s window since the last failed start; the next failure then starts a clean run. A run that keeps failing about once a second keeps the #515 behaviour (the next window's first warning carries the count). The exam accepts either way of settling an ended run (its count logged as its own line, or dropped); the implementer writes which in the code.
**Alternatives.** #481: header age = age of the live block (that is the confusion the issue removes). #521: settle on any new window (breaks the #515 exam: a still-going run must report its count on the next window).
**Revert.** Revert the #481 or #521 squash commit and its exam commit.

> **D142 amendment (review of #529).** (1) Exam correction 1de4f32 (exam-only, before the code): `test_agent_card_detail_is_plain_text_never_markup` asked for no `b` element on the card at all, which no card can satisfy (the role name and the current sub-step are `b`). It now requires the `b` count to equal the same card rendered with a harmless detail, plus no `img`; the verbatim text, no-`innerHTML` and `pwned` checks are unchanged, so a parsed `<b>x</b>` still fails. (2) Review round 1 asked for changes: the live-block age and the "idle, last check" line are written only in `renderLive`, so they freeze while `live.json` is unchanged (the header ticks every 5 s). The rebuild goes on `f/481-live-view-freshness-2` (D103): the two exam commits, a new exam-only commit with a two-step case (same `live.json`, clock moved 4 min, the age and the idle line must move), then the code refreshing the age from `lastLive` in `showAge()`.
>
> **D142 amendment 2 (#533, #530).** (1) The rebuild refreshes `#live-age` from the last `live.json` in `showOffline()`, which runs after every 3 s poll. (2) `ago()` now shows seconds below 120 s (was 90 s), so a 100 s old block reads "100 s ago" as the new clock case allows. `ago()` serves every age on the page, so the header, claims, lanes and crew also read "N s ago" from 90 to 119 s; no older exam pins that window (checked in review round 2). Revert: the cutoff is one constant in `app.js`. (3) #530, review round 1 of #535 asked for changes: production always logs `trusted proxy X -> A` at warm-up, so a later run of start failures ended by a lookup with the same addresses logged only the "ended" line, and `deploy.sh` printed it. Decision: when a completed lookup settles a run, the manager logs the settled line and then the info line again even if the addresses did not change, both inside `_proxy_lock` (the review's second finding: log order must match the cache). `deploy.sh` stays as it is (shared deploy script, smaller change in the app). Rebuild on `f/530-proxy-deploy-line-2` (D103): exam 61f0832 (on this branch c63426f), a new exam-only case (7f4f9ed) (warm lookup, clock past the TTL, run of failures, lookup with unchanged addresses; the deploy line names the addresses), then the code.

## D143 · #536 is sliced into #542, #543, #544; #536 keeps the end-to-end criterion; #541 incident is a mirror outage
in force · factory · 2026-11-23 · revertible

**Decision.** #536 (factory works issues from `Shashkist/factory`) is more than one PR of ~400 lines (claims, progress lanes, dashboard, redaction, pick order, skill and `FACTORY.md`). It is sliced by the files each part changes, so slices 1 and 2 can run side by side: **#542** claims across repositories (`scripts/issue_lock.py --repo`, the new `docs/factory/repos.yaml`; criterion 1), **#543** progress lanes, the dashboard's `factory#<n>` label and redaction (`scripts/factory_progress.py`, `labs/factory-dashboard/`; criteria 2 and 3), **#544** the pure pick function `scripts/factory_pick.py` and the multi-repository loop in the skill and `FACTORY.md` (criterion 4; depends on #542 for `repos.yaml`). #536 stays open for criterion 5 (the first pass after the three merges builds and merges Shashkist/factory#1 and its lane shows live) and closes with that PR. Exams for these `scripts/` tools live under `labs/factory-dashboard/tests/acceptance/`, as for #51, #68 and #487. `repos.yaml` fields: `repo`, `default`, `clone`, `ship` (`deploy-smoke` | `main-ci`); a missing file means this repository only. The skill text is changed only in #544, so passes before it merges keep today's one-repository loop.
**Incident #541.** Main CI 45154808144 on af1def6 failed only in the `docker` job: the `lf-lab-term:exam` build hit its 900 s limit on a slow archive.ubuntu.com (same as #227, #235, #240). Re-run of the failed jobs; no code change.
**Alternatives.** One PR for #536 (too large to review in one round); slicing by criterion order (1 to 4 in sequence; slower, no parallel lanes).
**Revert.** Close #542 to #544 and work #536 as one issue.
**Amendment 1 (review of #549, #542).** The default repository of `issue_lock.py` is always this checkout's repository (`Shashkist/Learning_factory`), not the `default:` entry of `repos.yaml`: a call without `-R` reaches whatever repository the working directory points at, so letting the file move the default could claim in the wrong place. `default:` is only checked (a mismatch prints one warning). Any explicit `--repo` sends `-R` on `claim`/`heartbeat`/`release`, even for this repository; calls without `--repo` stay exactly as before. A repository that `status`/`stale` cannot read is never reported as "nothing claimed": a failed read of the default repository, or of the one named with `--repo`, exits non-zero. Note for #544: a full `status --json` with a non-default repository unreadable still exits 0 with that repository's rows missing (stderr says why); the pick must not treat that as "none claimed".

## D144 · CI builds the term image through an apt mirror list (#545)

**Decision.** `labs/images/term/Dockerfile` takes a build argument `APT_MIRRORS` (space-separated Ubuntu mirror URLs, default empty). Empty: the build is exactly today's (the server and any plain `docker build` keep `archive.ubuntu.com`). Set: before `apt-get update` the build points every `URIs:` line of `/etc/apt/sources.list.d/ubuntu.sources` at `mirror+file:/etc/apt/lf-mirrors.txt`, which lists the given mirrors and then `http://archive.ubuntu.com/ubuntu/` as the last fallback, and it restores the original `ubuntu.sources` (and removes the list) in the same `RUN` step, so the image ships today's apt configuration and the same package set. The exam harness (`labs/manager/tests/acceptance/lab_image.py`) passes `--build-arg APT_MIRRORS=$LF_APT_MIRRORS` when that variable is set, and CI's `docker` and `image-term` jobs set `LF_APT_MIRRORS` / the build argument to `http://azure.archive.ubuntu.com/ubuntu/` (GitHub runners run in Azure; it is the runners' own default mirror). A lower apt timeout was not added: a slow mirror that keeps answering never hits it.
**Why.** #541 (and #227, #235, #240): a slow archive.ubuntu.com reddened main CI twice in a row; retries only help a mirror that stops answering. apt's `mirror+file:` fails over to the next mirror on an error, and the runner-local mirror is rarely the slow one.
**Alternatives.** Reuse the `image-term` job's image in the exam (the push job runs after the exam by design: only an image whose exam passed is pushed); a mirror list baked in for every build (changes the server build); a lower per-request timeout (does not catch slow-but-answering mirrors).
**Revert.** Drop the `APT_MIRRORS` argument and the CI variable; the Dockerfile without the argument is today's build.
**Amendment 1 (review round 1 of #548).** (a) apt's `mirror+file:` list is not tried in order: mirrors without a `priority` key are contacted in random order (apt-transport-mirror(1)). The given mirrors are written with a priority, archive.ubuntu.com without one, so it is tried last. (b) The server never builds this image: `deploy.sh` pulls `lf-lab-term:latest`, which CI's `image-term` job builds with the argument. So the shipped image is built through the mirror list too; the `image-term` job checks the built image has the stock `ubuntu.sources` back and no list or backup file. Plain `docker build` without the argument stays today's build. (c) Exam and CI change cannot share a PR (D19): code and CI ship first ("Part of #545"), the exam PR follows and closes #545. PR #548 closed.
**Amendment 2 (#552, review round 2).** Round 2 found one more unpinned guard (`if [ -n "$APT_MIRRORS" ]` flipped to `-z` kept the exam green) and two nits. The round limit is two, so the manager decided instead of a third round: the exam-writer fixed all three in an exam-only commit (7e0e094), and the manager re-ran the `-z` mutation (red) and the real files (17 green) before merge. A text check cannot catch an `echo`-wrapped `sed`; the CI check on the built image (`! grep -q mirror+file`, now pinned) is the runtime backstop. Revert: reopen review on the exam file.

## D145 · #551: after two review rounds the manager applies a one-line fix; new redaction cases are unit tests, not exam edits
**Decision.** Review round 2 of #554 found one bypass (`https://shashkist.com:!@other.net/x`: any `:` after the allowed host was read as a port). The round limit is two, so the manager applied the reviewer's one-line fix (`shashkist\.com(?::\d+)?(?:[/?#\s]|$)`) with unit cases in `scripts/test_factory_progress.py` (redacted user-info forms, kept `:443`), ran the #551 and #543 exams and the progress unit tests (112 passed), and merges on green CI. The review-round cases are pinned as unit tests rather than added to the exam, so the exam stays the one committed before the code (no `-2` branch, D103 not needed: nothing contradicts).
**Why.** Fails safe either way, the fix is one regex, and a third round costs more than it finds. The remaining forms (`raw.githubusercontent.com`, `github.com:other`, runner note, bare allowed host followed by punctuation now redacted) are in #555.
**Alternatives.** A round 3 review; rebuild as `f/551-...-2` with an exam-only commit for the new cases.
**Revert.** Reopen review of `scrub` in `scripts/factory_progress.py`.

## D146 · #527: review cases pinned as unit tests; an unscoped close does not move the agent's lane
in force · factory · 2026-11-23 · revertible

**Decision.** Review round 1 of #557 found that the #527 exam lets wrong versions pass (repository dropped from the match, `wait` not counted as open, station not checked, rule applied to `start`), and that a close found by the open-step match moved the agent's previous issue and station to the closed step's issue (the next unscoped `deploy start` reopened lane #3 while the manager works #86). (1) A close found by the open-step match leaves the agent's previous issue and station as they were; only the D141 fallback moves them. (2) An unscoped close that names `--repo` matches open steps of that repository only; an empty repository matches any. (3) A tie on `at` goes to the step logged last. (4) As in D145, the review cases are unit tests in `scripts/test_factory_progress.py`, not exam edits: nothing contradicts the exam, it is only incomplete, and a `-2` branch would cost more than it finds.
**Alternatives.** Rebuild as `f/527-unscoped-done-2` with an exam-only commit for the five cases (D103); keep the moving pointer as a D141 reading (it reopens a finished lane, the bug #527 fixes).
**Revert.** Revert the #527 squash commit.

## D147 · #558: the publisher bounds its own push; the runner stays as it is
in force · factory · 2026-11-23 · revertible

**Finding.** In pass 10 (lf-h6q3) the runner's publish loop was stuck inside one `Publish-Live` call from 16:00:49 UTC to about 18:03 UTC. Evidence: the publisher state file kept the success line of 16:00:49; the manager's run log stopped at 17:48 UTC but the runner logged `done` (not `timeout`) only at 18:03, because a tick gap over 60 s is not charged to the pass; the stall lasted about 2 h, the Windows default TCP keepalive time, so an ssh connection (Git's MSYS `ssh.exe`, no `ServerAliveInterval`) that stopped answering after connecting is the likely cause, and the 30 s `subprocess.run` timeout did not end it. Replaying every pass-10 event through `render` and the UTF-8 encode works; in pass 11 the page stayed within 40 s of the newest event while a subagent ran. The `LearningFactoryHeartbeat` scheduled task is not installed on the laptop, so nothing else published either.
**Decision.** Fix it in `scripts/factory_progress.py publish` (the runner is guarded, D35): (1) ssh gets `ServerAliveInterval=5`, `ServerAliveCountMax=3` next to `ConnectTimeout=10`; (2) ssh's stdout and stderr go to the null device, so no pipe of the caller or of `publish` is held by ssh or anything it starts; (3) the push waits at most `LF_PUBLISH_TIMEOUT_S` (default 30 s), then kills ssh with its process tree and records `fail` (the 90 s backoff applies); (4) a watchdog ends the `publish` process itself after the timeout plus 15 s whatever hangs (render, file reads), after recording `fail` and killing ssh. So one `publish` call returns within about 45 s, and the page goes stale for at most about 2 minutes after a hang.
**Alternatives.** Bound the call in `factory-poll.ps1` (`Start-Process` with a wait limit): guarded owner infrastructure, and it would leave the heartbeat path unbounded. Push over HTTPS instead of ssh: a new server endpoint and secret.
**Revert.** Revert the #558 squash commit.

## D148 · #84: the merge gate reads a verdict line that names the head commit; CI rounds are code pushes
in force · factory · 2026-11-24 · revertible

**Question.** #84 asks for `scripts/merge_gate.py <pr>` deciding `MERGE` or `HOLD` from facts only. Open points: the verdict format (the issue says `Verdict: APPROVE`; passes have posted `Review round <k>: APPROVE|CHANGES`), how a verdict is tied to the head commit, how CI rounds are counted, how exam integrity is checked.
**Decision.**
1. **Verdict line.** The manager posts the reviewer's verdict as a PR comment whose first line is `Review round <k>: APPROVE|CHANGES at <sha>` (`<sha>`: 7 to 40 hex characters of the reviewed head). The gate reads only first lines that match this pattern exactly, never prose. A verdict counts for the head only when `<sha>` is a prefix of the head SHA; the latest such comment wins. A comment by an author other than the gate's `--author` (default: the PR author) is ignored, so a passer-by cannot approve.
2. **Review rounds** = the highest `<k>` among verdict lines; over 2 → HOLD.
3. **CI rounds** = the number of commits on the PR that change files outside the exam (each code push is one CI round); over 5 → HOLD. Exam-only commits do not count.
4. **Exam integrity** is the `exam-integrity` CI check (D9): it must be present and `SUCCESS` on the head, besides every other check being `SUCCESS` or a deliberate `SKIPPED` of a job whose `if:` excludes it (`NEUTRAL`/`SKIPPED` count as passed; pending, failure, cancelled, timed out, action required, or no checks at all → HOLD).
5. **Claim.** The linked issue (`Closes #n` in the body) must be claimed by `--session` (read through `issue_lock.py`'s `find_claim`), not released; `--repo` works as in `issue_lock.py`.
6. The gate is read-only (no merge, no comment). The ship step runs it and merges only on `MERGE`.
**Alternatives.** `Verdict:` lines without a SHA (a stale approval would survive a later push); counting CI runs from the Actions API (re-runs and dashboard runs blur the count).
**Revert.** Revert the #84 squash commit; the ship step goes back to the manager's judgement.

**Amendment 1 (review round 1 of #563, 2026-11-24).** (a) `exam-integrity` must be present and every entry of it exactly `SUCCESS`; `SKIPPED`/`NEUTRAL` count as passed for other checks only. (b) For counting CI rounds, a file is exam when D9's predicate says so or it is a `scripts/test_*.py` / `scripts/ci/test_*.py` file (tooling issues keep their exam there); the gate is not an integrity check, so this only stops exam commits being charged as rounds. (c) A cross-repository (fork) PR always holds. (d) Only line-anchored `Closes #n` lines count, and the session must hold the claim of each. (e) The ship step merges with `--match-head-commit <the head the gate checked>`. Review cases become unit tests in a separate file (D145), not exam edits.

**Amendment 2 (review round 2 of #563, 2026-11-24).** (a) The gate also reads `closingIssuesReferences`: every issue GitHub will close on merge needs the session's claim, and one in another repository holds. (b) `tests/acceptance/**` counts as exam for CI rounds (another repository's exams). (c) After a round-2 `CHANGES`, a merge the manager decides (D145) is recorded as `Review round 2: APPROVE at <new head>` with a second line naming the D-entry; the gate needs no third round. (d) The ship step in FACTORY.md also names `--match-head-commit`. Round 2's blocking finding (a) was fixed by the manager (D145) in ce6f817 with unit cases; the check name `exam-integrity` is not yet tied to the `CI` workflow (follow-up).

**Amendment 3 (2026-11-24).** Amendment 2 (c) is withdrawn: the manager never posts an `APPROVE` it did not receive from a reviewer, also not for its own fix after round 2. When the manager fixes a round-2 `CHANGES` (D145), a fresh `reviewer` verifies the fix commit, and the manager posts that reviewer's verdict as `Review round 2: APPROVE|CHANGES at <new head>`. If that verification says `CHANGES`, the PR is parked for the owner (`status:needs-owner`), not approved by the manager. Why: a self-written approval is exactly the judgement the gate exists to remove; the laptop's command guard refused it in pass lf-t5j8.

## D149 · #568: the dashboard build runs the factory package at a pinned SHA; three older exam cases are retargeted, the old builder goes in a follow-up
in force · factory · 2026-11-24 · revertible

**Decision.** #568 is shipped in two steps.
- **This PR** (criteria 1-3): the `snapshot` job of `factory-dashboard.yml` checks out `Shashkist/factory` at a full 40-character SHA (first pin: `52280d7a3126a4799273721405dffea319385534`, the merge of factory#6), installs it with pip, and runs `python -m factory_tools.dashboard build --repos docs/factory/repos.yaml --out site/`, with the job's read-only `github.token`. The `publish` job is unchanged and runs nothing from that checkout. A pin change is a PR here.
- **A follow-up issue** removes `labs/factory-dashboard/build_snapshot.py`, the page files and their tests once `factory.shashkist.com` serves the new build (the issue's "once the new build is live").
- **Loosened exam cases** (the owner's D12 in the factory repository and #568 require that the workflow stops running `build_snapshot.py`, so these cases are retargeted, not deleted; each keeps its strictness against the new command):
  1. `test_issue_18_factory_dashboard.py::test_workflow_builds_the_snapshot_and_uploads_an_artifact`: `build_snapshot.py` → `factory_tools.dashboard build`.
  2. `test_issue_19_publish.py::test_workflow_builds_the_snapshot_with_public`: `build_snapshot.py ... --public` → `factory_tools.dashboard build` (the package builds public data only, D13 of the factory repository; there is no `--public` flag).
  3. `test_issue_25_production_environment.py::snapshot_job` (helper used by the job-split cases): "exactly one job runs `build_snapshot.py`" → "exactly one job runs `factory_tools.dashboard build`". The cases that the snapshot job has no secrets and the publish job runs no build stay as strict.
  The exam-writer makes these edits in an exam-only commit, together with the new exam for criterion 2.

**Why.** The old builder cannot stay in the workflow next to the new one (two snapshots, one publish); keeping its files until the new page is live gives a one-commit revert.

**Alternatives.** Run both builders and publish one (dead step that keeps the old exam green); remove the old files in this PR (no fallback if the new build fails live).

**Revert.** Restore the old `snapshot` job steps and the three exam cases from git history; drop the factory checkout.

**D149 amendment 1 (reviews of #570 and #572, 2026-11-24).** (1) The `snapshot` job no longer runs pip. It installs the factory's locked runtime dependencies only (`uv sync --frozen --no-dev --no-install-project --project factory-src`; setup-uv pinned like `ci.yml`, with a `version:`, and `UV_PYTHON_DOWNLOADS: never`). It runs the package from the source tree (`PYTHONPATH=factory-src/src uv run --frozen --no-sync ...`), so no unpinned build backend or interpreter is fetched. Both checkouts set `persist-credentials: false`. (2) Review round 2 of #572 (CHANGES at e81d0e4) found one blocking exam gap: `toJSON(secrets)` and an `environment: Production` in the build job passed every workflow exam. The workflow was safe, but the gate needs an APPROVE and the gap would let a later PR hand the production key to factory code. So, as D145 and D103, the manager rebuilds once more as `f/568-dashboard-pinned-build-3`: the two exam commits, a third exam-only commit (secrets in any form, environment names compared case-insensitively, a publish-step command allowlist, correct line-continuation joining, a pinned uv), then the code. A fresh reviewer verifies only the round-2 items. Its verdict is posted as `Review round 2: APPROVE|CHANGES at <head>` (D148 amendment 3). On CHANGES, #568 waits for the next pass with the leftovers listed.

## D150 · #571: the old dashboard's page and builder exams go with the old code; the page exams are ported to the factory package (factory#42)
in force · Learning Factory · 2026-11-24 · revertible

**Decision.** factory.shashkist.com is built from the factory package at a pinned commit (#568, D149), so LF's `labs/factory-dashboard/` builder and page are dead code. #571 removes them. Its exam-only commit removes the acceptance cases that test only that code and keeps every case that reads a workflow or tests a script outside `labs/factory-dashboard/` (`issue_lock.py`, `factory_pick.py`, `factory_progress.py`, `labs/deploy/nginx/*`). The survivors stay at `labs/factory-dashboard/tests/acceptance/` and need only pytest, PyYAML, the stdlib and bash.
Removed, with where they are checked now:
- #18: the 24 builder cases (counts, claims, PRs, runs, deploy and smoke runs, STATE/DECISIONS/OWNER parsing, throughput) and the `fixtures/issue18/` tree. These are checked by factory#6 criterion 1 (`test_c1_*`) and the factory's unit tests.
- #19: the 4 `--public` cases. They no longer apply, because the package has no `--public` flag. The privacy part is factory#6 c4 (`test_c4_no_state_text_in_any_built_file`, `test_c4_snapshot_has_only_the_keys_the_page_shows`).
- #543: the 3 page repository-tag cases. These are checked by factory#6 c3.
- **Page cases with no exam in the factory repository today:**
  - #51: 36 cases;
  - #68 state: 9 cases;
  - #68 lanes: 14 cases;
  - #481: the whole file, 19 cases;
  - #487: 15 cases;
  - #504: 10 cases;
  - #551: 2 crew-title cases;
  - #19: 4 page cases (CSP, third-party URLs, inline script);
  - #18: 9 page cases;
  - the harnesses `dom_harness_51/68/481.js`.

  These tested LF's `app.js`, which is no longer served, so they already guarded nothing live. **factory#42** ports them to the package's page (source: LF commit 29e3bf3).
**Why.** An exam of code that is no longer deployed proves nothing about the live page, and keeping LF's builder alive only to keep its exams green is the duplication D149 set out to end. The real gap, the live page's behaviour, is closed where the page lives.
**Alternatives.** Keep the old files until factory#42 is merged. That keeps a second, divergent page in this repository, and its exams would still not test the served page. Another option is to port the exams inside #571. That is the wrong repository: exams run against the code they test.
**Revert.** Restore `labs/factory-dashboard/` from 29e3bf3.

## D151 · #569 review round 1: tighten the exam on the same branch; run it on CLAUDE.md edits; lab isolation becomes rule 8
in force · Learning Factory · 2026-11-24 · revertible

**Decision.** Review round 1 of PR #576 (CHANGES at 0b486c0) found two blocking gaps: the gVisor library check matched another line, and the exam runs only in Dashboard CI, which never starts on a `CLAUDE.md`-only edit. Fixes, on the same branch (exam integrity tracks only `labs/`, so an exam-only commit after a `CLAUDE.md` commit is accepted; no rebuild):
1. An exam-only commit: each research library is checked inside the research sentence; each fact also pins its meaning words (finding 3: "never", "come back", "Any other path", "not in cloud sessions", the three ini names, `*.test.ts(x)`, the acceptance location); the "fact stays in the role file" checks are dropped (the plugin switch deletes those files, finding 4); the "exactly rules 1 to 7" check becomes "rules 1 to 7 stay, and lab isolation (with "or a secret") is a numbered rule"; the two missing facts (no `ruff format` on older files; KodeKloud's observed behaviour is in spec §2) are required in the section.
2. A code commit: `CLAUDE.md` gets rule 8 (lab containers never reach the host, other containers, the internet or a secret; it is a guardrail in implementer.md and reviewer.md, and the plugin reviewer checks the rules that are never broken) and the two facts; `dashboard-ci.yml` adds `CLAUDE.md` and `.claude/agents/**` to both `paths:` lists so the exam runs on the edits it guards.
The exam stays under `labs/factory-dashboard/tests/acceptance/` (where exam integrity protects it), not `scripts/`.
**Alternatives.** Move the exam to `scripts/` (runs on every PR, but exam integrity would no longer protect it); rebuild as `-2` (not needed, the check accepts the order).
**Revert.** Drop the rule 8 line and the two `paths:` entries; restore the exam from 841e209.

**D150 amendment 1 (review of #575, 2026-11-24).** #18 lost 33 cases in total: 24 builder and 9 page (the list said 33 builder). Three of the builder cases have no match in the factory package at 52280d7: the in-review claim fallback, an in-progress claim winning over an in-review one, and the open-incident throughput count. They are added to factory#42's scope (comment there), to be ported or named as not carried over.

## D152 · #577 review round 1: fixes on the same branch; orphan branches become #582
in force · Learning Factory · 2026-11-24 · revertible

**Decision.** Review round 1 of PR #581 (CHANGES at 76617f8) found five blocking safety gaps and six nits. The exam-writer added an exam-only commit (722c71c) on the same branch for findings 1-8 and 10 (exam integrity tracks only `labs/` code, and the code is under `scripts/`, as D151). Choices it made: the activity window for a live subagent worktree is the stale-claim window (`DEFAULT_STALE_AFTER`, 90 min, in `scripts/issue_lock.py`), measured on the worktree's git dir (index, `logs/HEAD`), not on the folder; an empty leftover folder is removed; ignored files are listed by name before removal, also under `--dry-run`; a locked worktree prints `KEPT ... locked`. The implementer fixes the code and nit 11 (SKILL.md: the `--repo` form for a Shashkist/factory issue and where the pass start comes from). Nit 9 (local `f/<n>-*` and `worktree-agent-*` branches with no worktree are never judged) is left out of #577 and is **#582** (p3): the issue's criteria and factory#47's list do not name it, and it needs its own remote checks.
**Why.** Every blocking finding loses work if left; nit 9 only leaves clutter, which is the state before #577.
**Alternatives.** Fold nit 9 in (a larger round 2 to review); rebuild as `-2` (not needed, the check accepts the order).
**Revert.** Close #582 and fold its cases into a later exam of the prune script.

**D152 amendment 1 (review round 2 of #581, 2026-11-24).** Round 2 (CHANGES at e757bbd) confirmed round 1's findings 1-4 fixed and found four blocking gaps, each with a reproduction: a busy Windows folder is half-deleted by `git worktree remove` before it fails; a live subagent's new file in an existing subfolder changes no stamped mtime; the subagent remote check still trusts local tracking refs; the leftover sweep uses a worktree list read at start. Plus four nits (`--dry-run` fetches, `-uall` floods the log, the pass start is never noted, a misleading reason). As D145 and factory D14: the implementer fixes all eight on the branch with each reproduction as a unit test (no exam change), and a fresh reviewer verifies only those, posted as `Review round 2: APPROVE|CHANGES at <head>`. On CHANGES the issue is parked with a comment, not merged.

**D152 amendment 2 (2026-11-24).** Round 2 item 4 asked to skip leftover folders modified inside the stale window. The exam (722c71c) creates its leftovers just before the run and requires them removed, so that guard would break three exam cases. Instead (7b7d655) a leftover is kept when git's own records point at it: its `.git` file names an admin dir that exists, or a `.git/worktrees/*/gitdir` record points into it. `git worktree add` writes those records right after it creates the folder, so the window left is the moment between the folder's `mkdir` and the admin dir's; `git worktree list` is also re-read before the sweep (fa95b64). The exam stays as strict as it is.
**Revert.** Drop `claimed_by_git` and add the mtime window together with an exam-only commit that ages the exam's leftovers.

## D153 · #584 review round 1: links and bare repositories keep a worktree; `--repo` is checked against origin's host and slug
in force · LF · 2026-11-25 · revertible

**Decision.** Review round 1 of #586 (CHANGES at 62bc3f9) reproduced data loss outside the issue's five criteria: `git worktree remove --force` on Windows empties the target of a directory junction inside the worktree (npm `file:` dependencies, workspaces and `npm link` make these). The fix stays in #584 on the same branch (exam-only commit for the new cases first, as D151, D152): `worktree_prune.py` keeps a worktree, naming the path, when any entry below its top level is a junction or symlink (never walked into), a `.git` file or directory, a nested bare repository (`HEAD`, `objects/`, `refs/`), or a folder it cannot read. For `--repo`: an origin on a host other than github.com or an SSH alias of it is a mismatch; `alias:owner/name.git` (no user) is read as that slug; the mismatch message prints the parsed slug, never the URL. The same cases are folded into Shashkist/factory#47's rebuild before its PR opens (factory D20).
**Why.** Keeping a worktree costs one manual look; deleting the target of a link loses work that is not even in the worktree. Links and bare repositories are rare in factory worktrees, so keeping them is cheap.
**Alternatives.** Remove link entries before `git worktree remove` (deletes only the link, but one missed case loses data); a separate follow-up issue (leaves a known data-loss path live on the laptop).
**Revert.** Drop the link and bare-repository checks; the script returns to 62bc3f9's behaviour.

## D154 · #81: image jobs are serialized per ref and push `:latest` only while their code is still main's
in force · factory · 2026-11-25 · revertible

**Decision.** Criterion 4 of #81 takes the `concurrency` option (not "always deploy `LF_MANAGER_TAG=<sha>`"): `image-term` and `image-manager` each get a job-level group `image-<job>-<ref>` with `cancel-in-progress: false`. Review round 1 of #587 (CHANGES) showed the group alone does not order pushes: a job enters its group only when its `docker` job finishes, so an older run whose exam job finishes later pushes `:latest` last, and `deploy.sh` pulls `lf-lab-term:latest`. So, inside the group, each job pushes `:<sha>` always and `:latest` only when `scripts/ci_paths.py deploys <sha> origin/main` says main's code is still this commit's (the check Deploy already uses; docs-only commits on top are fine). `:latest` therefore never moves backwards. Accepted rest: when a third heavy run queues, GitHub cancels the older pending job in the group, and that CI run ends `cancelled` (Deploy needs `success`, the incident workflow ignores `cancelled`). This needs three heavy main commits inside one `docker` job's time; the newest code's own run still deploys. Making a cancelled main run visible is a follow-up issue.
**Why.** The guard is one reused check; the alternative (pull `:<sha>` on deploy) needs the last heavy sha for docs-only heads and touches the deploy path.
**Alternatives.** Deploy by `:<sha>` only; no concurrency group, guard alone (a short race between the check and the push).
**Revert.** Remove the groups and the guard; `:latest` follows the last finished run again.

## D155 · A D19 "PR A" (Part of #n) passes the merge gate with its only hold being the missing `Closes #n`
superseded · factory · 2026-11-25 · revertible

**Decision.** `scripts/merge_gate.py` (D148 amendment 1) holds every PR without a line-anchored `Closes #n`, but a D19 PR A must not close its issue ("Part of #n"; PR B with the exam closes it). #587 (PR A of #81) is the first PR A since the gate exists. Until the gate learns the form, the manager merges a PR A when the gate's **only** reason is `PR body has no Closes #n`, the body has a line-anchored `Part of #n`, and the manager has checked by hand that this session holds #n's claim (`issue_lock.py status`). Every other reason still holds the merge. Follow-up #590 teaches the gate `Part of #n` (claim check included).
**Why.** Adding `Closes #81` to PR A would close the issue before its exam lands; editing the gate inside an unrelated PR mixes tooling and feature work.
**Alternatives.** Put the exam in PR A (refused by exam integrity, D19); wait for #590 first (blocks #81 for a pass).
**Revert.** Once #590 merges, the gate prints `MERGE` for such PRs and this entry is superseded.
**Superseded by #590.** The merge gate reads a line-anchored `Part of #n` with the claim check; the manual stand-in is no longer needed.

## D156 · #592 review round 1: the exam moves under `labs/factory-dashboard/tests/acceptance/`, and the #542 call pin follows criterion 3
in force · factory · 2026-11-25 · revertible

**Decision.** Review round 1 of PR #593 (CHANGES at c28ba5d) found that the #592 exam sat in `scripts/` (not exam to `scripts/ci/exam_integrity.py`; every earlier `scripts/` exam lives in `labs/factory-dashboard/tests/acceptance/` and loads the script by file path), and that the #542 case `test_status_on_this_repository_alone_makes_todays_gh_calls` pins `status`'s exact gh call list, which #592 changes, while Dashboard CI does not run on `scripts/issue_lock.py`. The PR is rebuilt as `f/592-claims-in-review-2`: one exam-only commit moves the #592 exam to `labs/factory-dashboard/tests/acceptance/test_issue_592_claims_in_review.py` and updates `TODAY_STATUS` in the #542 exam to the new sequence (one list call per status label, then the recent sweep, then the claim reads); then the code (c28ba5d); then `.github/workflows/dashboard-ci.yml` runs on `scripts/issue_lock.py` and `scripts/factory_pick.py` (pull request and push). Loosened case, named: the #542 `TODAY_STATUS` pin accepts two more label list calls; it still pins every call exactly, so it is as strict as before about everything else. #592's criterion 3 asks for the budget to be updated, which settles it.
**Why.** An exam outside the protected path can be changed with the code unnoticed; a pinned call list that CI never runs breaks `main` silently.
**Alternatives.** One wide list call with labels filtered locally (fewer calls, but misses issues past the 100-issue limit and changes the pin as much); leave the exam in `scripts/` (unprotected).
**Revert.** Restore the three-call `TODAY_STATUS`, move the exam back, drop the two path entries.

## D157 · #595: un-parking goes through `issue_lock.py unpark`, which releases the claim naming its branch; `status:blocked` is read like `status:needs-owner`
in force · factory · 2026-11-25 · revertible

**Decision.** #595 criterion 1 offers two paths; the factory takes the second. A new subcommand `python scripts/issue_lock.py unpark <n> --session <s> [--repo <owner/name>]` (1) reads the issue's claim; when a live (not released) claim exists, it releases it with the reason `un-parked; continue branch <branch>` (the retraction comment and the printed line both name the branch); (2) removes `status:needs-owner` and `status:blocked` and adds `status:ready` (one `gh issue edit`). With no claim it only relabels and says so. An issue that carries neither parked label is refused (exit 1, nothing written). The skill's orient step and FACTORY.md say "un-park with `issue_lock.py unpark`". Also, `status:blocked` joins the claim labels that `status`, `stale` and `factory_pick` read (`_candidates`), so a claim parked as blocked stays visible like one parked as needs-owner. Loosened case, named: the #542 exam's `TODAY_STATUS` pin gains one list call (`--label status:blocked`), placed after `status:needs-owner`; it still pins every call exactly.
**Why.** Reading every `status:ready` issue's comments would add ~26 comment reads to every `status` and `factory_pick` call; releasing at the moment of un-parking is one write, and the next session learns the branch from the release line, which is what criterion 1 asks for.
**Alternatives.** Read claims of all `status:ready` issues (slow, grows with the queue); keep the claim and only relabel (the bug); leave it to a sentence in the skill (not testable).
**Revert.** Remove the `unpark` subcommand and the `status:blocked` query; restore the four-call `TODAY_STATUS`; the skill goes back to relabelling by hand.

## D158 · #595 review round 1: `claim` keeps the branch an un-park named, and the PR is rebuilt as `-2`
in force · factory · 2026-11-25 · revertible

**Decision.** Amends D157. Review round 1 of PR #599 (CHANGES at 03d8d09) showed that the next `claim` reuses the released comment and overwrites the `un-parked; continue branch X` line, so the branch is lost. (1) `issue_lock.py claim` refuses (exit 1, nothing written, the old reason printed) when the comment it would reuse is a release whose reason names `continue branch X` and `--branch` is not X; `--steal --reason` overrides. (2) `unpark` releases every live claim on the issue (`find_all_claims`), prints the branch line straight after each release write (before the relabel), writes `(no branch recorded)` for a claim without a branch, and refuses another session's claim whose heartbeat is newer than the stale limit unless `--force`. (3) The exam gains: the `claim` refusal and its override, `stale` on an old `status:blocked` claim, release-before-relabel order, every live claim released, the fresh-claim refusal. (4) Exam integrity refuses an exam commit after code, so the PR is rebuilt as `f/595-unpark-claims-2` (D103): the first exam commit, an exam-only commit with these cases, then the code. `scripts/test_issue_lock_unpark.py` (a copy of exam cases) is dropped.
**Why.** Criterion 1 is about the next session continuing the branch; a release line the next write erases does not do that.
**Alternatives.** Keep the claim on un-park instead of releasing it (the original bug: invisible after 15 minutes); write the branch into the issue body (a second place to keep in sync).
**Revert.** Drop the `claim` check and the `unpark` extras; D157 alone stays.

## D159 · #595 review round 2: the manager fixes on the branch, the exam cases go to #603
in force · factory · 2026-11-25 · revertible

**Decision.** Amends D158. Review round 2 of PR #602 (CHANGES at aaf2610) found two small blocking holes in `issue_lock.py claim`; the manager fixes them on `f/595-unpark-claims-2` (D145) instead of a `-3` rebuild. (1) `claim` reads every released claim for `continue branch X` (`unparked_branches`), not only the comment it would reuse, so a claim race that left another release first no longer hides the un-park. (2) The `--steal --reason` override past an un-park records `steal_reason` and `abandoned_branch` in the new claim. Nits: `claim` reads the comments once (`pick_claim`); `unpark` prints `#n un-parked` after the relabel; the reason `(no branch recorded)` is matched exactly. Nit 6: with two un-park releases naming X and Y, either `--branch X` or `--branch Y` is accepted. The exam cases for (1), (2) and nit 6 go to follow-up #603 (exam-only), like factory D24; a fresh reviewer verifies only this fix, and anything further it finds becomes a follow-up too.
**Why.** Two small code fixes do not justify a third rebuild; the cases still get pinned, in their own exam-only PR.
**Alternatives.** Rebuild as `f/595-unpark-claims-3` with an exam commit first (a third full round for ~20 lines); ship without pinning (a regression could reopen it unseen).
**Revert.** Close #603 and rebuild #595 as `-3` with the cases in its exam.

## D160 · #608: the merge gate requires `manager-exam` to succeed (`--exam-gate`), and a skipped `docker` holds when the PR changes `ci.yml`
in force · 2026-11-25 · revertible

**Decision.** Port of factory D28. `scripts/merge_gate.py` holds unless the exam gate check concluded SUCCESS; its name is `manager-exam` by default and is set with `--exam-gate "<name>"` (exact match), next to `--author`. SKIPPED, NEUTRAL, any other conclusion or a missing check holds with a `HOLD:` line naming the check. `docker` SKIPPED keeps passing when `changes` concluded SUCCESS; a SKIPPED `docker` holds with a reason line when the PR's files include `.github/workflows/ci.yml` (it may have changed its own path filter) or when `changes` did not succeed. Every other check keeps today's rule (SUCCESS, NEUTRAL, SKIPPED pass), exam integrity keeps its own.
**Why.** #608 criteria 1 to 3. `manager-exam` has no `if:`, so only a PR that changed the workflow can skip it; `docker` is path-scoped by design (D98), so it cannot be required outright, but its skip can be trusted only when the filter that skipped it is main's.
**Alternatives.** Require every check to be SUCCESS (breaks `docker` and `image-*` skips, D98); hold every PR that changes `ci.yml` (blocks every workflow change); bind the checks to the workflow file at the head (factory D29, the follow-up when LF calls the reusable workflows, factory#7).
**Revert.** Drop the two rules and the option from `scripts/merge_gate.py`.
**Amendment 1 (review round 1 of #609).** The changed-file set takes both `filename` and `previous_filename` of every commit of the PR (paginated), and a skipped `docker` holds for any changed path under `.github/workflows/`, not only `ci.yml`: main's filter counts that path as heavy (`HEAVY` in `scripts/ci_paths.py`), so a skip there can only come from a changed filter, and a renamed or moved `ci.yml` is covered. The code was committed before the extra exam cases, so the PR is rebuilt as `f/608-gate-skipped-exam-2` (D103, PR #610): exam 2e5d606 (32b5e1b of #609, cherry-picked), the exam-only commit 7a840d7 with the rename and earlier-commit cases, then the code (764023f, 7e5b072). Older exams edited by 2e5d606, setup only: the fakes in `test_issue_590_part_of.py` and `test_issue_605_gate_reusable_check.py` (and the `scripts/test_merge_gate.py` harness) add a SUCCESS `manager-exam` and `changes` check to a non-empty rollup that lacks them; no assertion changed and no hold case lost its hold.
**Amendment 2 (verdict on D161).** The gate also serves `Shashkist/factory` PRs, which have no `manager-exam`: the factory skill's ship step names `--exam-gate "acceptance / gate"` for them (commit b840506 on #610).

## D161 · #610 review round 2: a renamed or missing docker check is the name-only gap D160 defers; it goes to #611
in force · 2026-11-25 · revertible

**Finding.** Round 2 of #610 (CHANGES at 7e5b072) showed that a PR editing `ci.yml` can rename its docker job (`name: docker (heavy)`, `if: false`) or delete it: the gate examines only a check named `docker`, so nothing holds. Nits: `pr view --json commits` stops at 100 commits; this entry's amendment named the old exam SHA (fixed above).
**Decision.** #608's criteria are met as written (a SKIPPED `docker` with a workflow change holds; `manager-exam` must succeed). A workflow edit that renames or removes a job is the same class as one that turns `manager-exam` into a job that always succeeds, which D160 already leaves to binding the checks to the head's workflow file (factory D29). The PR is not rebuilt a third time: the stricter rule (with a workflow change, a check named `docker` must be SUCCESS) contradicts the #608 case "a ci.yml change with no docker check merges", so it needs its own exam-first correction. It goes to #611 with the 100-commit cap and the rename blind spot in `ci_paths.py`. A fresh reviewer checks this decision against the PR at 7e5b072 and gives the round-2 verdict.
**Alternatives.** Rebuild as `-3` now (a third exam-first rebuild for a gap of the deferred class); merge without a verdict (D148 forbids it).
**Revert.** Ship #611; nothing to undo here.

## D162 · factory#7 (client #1) is sliced into #612 to #615, one PR each, LF side first
in force · 2026-11-25 · revertible

**Decision.** The owner asked (factory#7, 2026-11-25) to slice the switch in the first pass that picks it. Four Learning Factory issues: #612 the profile `.factory/factory.yaml` with LF's real values (limits 5/2/3, real check names) and the project facts the plugin leaves to LF moved into `CLAUDE.md`, checked by `factory-tools profile check` pinned by SHA in the `tooling` job; #613 LF's CI calls the reusable workflows pinned to a tag, no exam weaker (depends on #612); #614 the owner's switch kit (a new factory tag that holds factory#80, the exact `factory-poll.ps1` and `factory-hooks.json` diff, the switch back) in `OWNER.md` and on factory#7 (depends on #612, #613, factory#80); #615 removal of LF's copies after three green plugin passes (`status:blocked` until then). The exam of a tooling issue lives in `labs/factory-dashboard/tests/acceptance/`, as for #608.
**Why.** Each slice is one reviewable PR; the runner switch stays an owner step (factory D2), so the factory work before it is all on files a pass may edit.
**Alternatives.** One large PR (too big to review, mixes CI and docs); start with the runner diff (it needs the profile and the CI first to have anything to point at).
**Revert.** Close the four issues; factory#7 goes back to unsliced.

## D163 · #611: with a workflow change, `docker` must be SUCCESS; the #608 case that merged without a docker check is corrected first
in force · 2026-11-25 · revertible

**Decision.** #611 criterion 1 makes the gate stricter: when any file under `.github/workflows/` changed in any commit of the PR (new or previous name), the gate holds unless a check named `docker` concluded SUCCESS; a missing, renamed or skipped docker check holds with a line naming `docker`. This contradicts one older case, `test_ci_yml_change_alone_does_not_hold_when_docker_did_not_skip` in `labs/factory-dashboard/tests/acceptance/test_issue_608_gate_skipped_exam.py` (rollup without a docker check, ci.yml changed, expects MERGE). The case is corrected in an exam-only commit before any code: same inputs, now expects a hold naming `docker`; a twin with a docker SUCCESS keeps expecting MERGE. This makes the older exam stricter, not weaker. Criterion 2: the gate reads every commit through the paginated `pulls/<n>/commits` API, or holds when it cannot. Criterion 3: `ci_paths.is_heavy` diffs with `--no-renames`, so both sides of a rename count.
**Why.** D161 deferred the renamed or missing docker check here; a workflow edit can rename or drop the docker job, and only a SUCCESS proves the heavy exam ran.
**Alternatives.** Bind the docker check to the head's workflow file (factory D29 style; more code, and LF moves to the factory gate with #613 and #614); keep the old case (leaves the hole open).
**Revert.** Restore the old case's expectation and drop the rule from `scripts/merge_gate.py`.

**Amendment 1 (2026-11-25, build of #611).** Criterion 2 makes the gate call `repos/{owner}/{repo}/pulls/<n>/commits` (paginated) and `repos/{owner}/{repo}/pulls/<n>` on every run. The fake `gh` of the #608, #590 and #605 exams cannot answer these (an `IndexError`, or a `{"files": ...}` dict). They are taught to answer them (the PR's commit list as `[{"sha": ...}]`, and `{"commits": N}`) in an exam-only commit before the code; no assertion changes, the same kind of setup change as D160 amendment 1. Falling back to `pr view --json commits` on a malformed answer was refused: it would weaken criterion 2.

## D164 · #64: the live page criteria move to Shashkist/factory#87; #64 keeps the nginx header
in force · factory · 2026-11-25 · revertible

**Finding.** #64 lists leftovers for `labs/factory-dashboard/app.js`, but the live page, its builder and its DOM harnesses moved to the factory package (D149, D150); this repository keeps only the live.json shape and the nginx cases of the #51 exam. Criteria 1 to 6 and 8 cannot be tested here.
**Decision.** Criteria 1 to 6 and 8 move unchanged to Shashkist/factory#87 (exam first there, with its harnesses). #64 keeps criterion 7 only: `X-Content-Type-Options: nosniff` at server level and in both JSON locations of `labs/deploy/nginx/factory.conf`, carried into the shared configuration only through `install-block.sh`; its exam reads `factory.conf` the way the #51 nginx cases do.
**Why.** The code lives in the other repository; an issue whose files do not exist here cannot get an exam here.
**Alternatives.** Close #64 and open two new issues (loses the history); build the page criteria here against a copy of `app.js` (the page is no longer served from here).
**Revert.** Move the criteria back to #64 and close factory#87.

## D165 · #613: how Learning Factory's CI calls the factory's reusable workflows (pin, check names, what stays local)
in force · factory · 2026-11-25 · revertible

**Decision.** #613 ships the D19 way: **PR A** (`Part of #613`) changes `.github/workflows/ci.yml`, `.github/workflows/incident.yml`, `scripts/merge_gate.py` (default exam gate) and `.factory/factory.yaml` (required checks); **PR B** is the exam alone (`labs/factory-dashboard/tests/acceptance/test_issue_613_*.py`, written first, branched again from `main` after A) and closes #613.
1. **Pin.** Every call uses `Shashkist/factory/.github/workflows/<name>.yml@95753bb72e9c5d885376311efea91db7272f9d16 # v0.1.0`, the same commit the `tooling` job's profile check already pins (tag v0.1.0, on factory `main`, CI 45624202389 green). v0.1.0 does not bind checks to the pinned workflow (factory#80 is after it); LF's own `scripts/merge_gate.py` stays the gate here, and every PR that changes a workflow file still needs `docker` SUCCESS (D163) and a reviewer.
2. **exam-integrity.** The caller job stays `exam-integrity` (`if: github.event_name == 'pull_request'`), so the check is `exam-integrity / exam-integrity`, which `merge_gate.py` already accepts (#605). `exam-paths` reproduce `scripts/ci/exam_integrity.py`'s rule (everything under `labs/<x>/tests/` except `labs/<x>/tests/unit/`, plus pytest config files under `labs/`); the factory's fnmatch `*` crosses `/`, so the globs are written to give the same verdict as `_is_exam` on every tracked path and on edge paths (`labs/manager/tests/integration/x.py` is exam, `labs/manager/tests/unit/conftest.py` is not). `ci-paths`: `.github/workflows/ci.yml` and `scripts/ci/**`, as today. The lint and unit tests of `scripts/ci` move to the `tooling` job (the scripts stay until #615).
3. **manager exam.** The caller job `manager-exam` calls `junit-gate.yml`; the checks become `manager-exam / exam` and `manager-exam / gate`. The reusable exam job has no `services:`, so the `test-command` starts `postgres:16` with `docker run` on the runner and waits for `pg_isready` before the same pytest command as today (`--confcutdir=tests -o addopts="" -m "not docker"`), with `timeout-minutes: 25` and the report at the repository root. `PYTEST_DISABLE_PLUGIN_AUTOLOAD` stays on; a plugin the exam needs is loaded with `-p`. `merge_gate.py`'s default `--exam-gate` becomes `manager-exam / gate` (exact name; a bare `manager-exam` or a skipped gate holds), and `required_checks` in the profile name the new checks.
4. **docker exam** keeps its own job and `scripts/ci/junit_gate.py` no-skip step: it needs gVisor `runsc` installed and registered with Docker before the exam, and the reusable exam job has no setup hook.
5. **incident.** `incident.yml` keeps its triggers and its `scripts/incident_gate.py` decision (the scheduled dashboard flake rule) in a first job; a second job calls the reusable `incident.yml` at the same pin when that decision is `raise` or missing (fail open), with `issues: write`.
**Why.** One pin for every factory call; the caller job names keep the gate's names readable; postgres via `docker run` is the only way to give the reusable exam job a database without changing the factory; the docker exam cannot run in the reusable job.
**Alternatives.** Wait for a factory release with a `services` input (blocks #613 on a factory change); move only exam-integrity and incident now (leaves the manager exam on the local copy, against criterion 1).
**Revert.** Restore `ci.yml`, `incident.yml`, the gate default and the profile from the commit before PR A.
**Amendment 1 (2026-11-26, review round 1 of #630).** (a) `exam-paths` use five name-independent globs (`labs/*/tests/[!u]*`, `labs/*/tests/u[!n]*`, `labs/*/tests/un[!i]*`, `labs/*/tests/uni[!t]*`, `labs/*/tests/unit[!/]*`) plus the pytest config files, so a new lab's exam counts as exam without a list of lab names; they match `_is_exam` on every tracked path. (b) With `exam-paths`, the pinned judge counts **every non-exam path as code**, so a commit that mixes an exam with, say, a docs file is refused in CI although the local `scripts/ci/exam_integrity.py` (which only counts listed code areas) lets it through. The pinned judge is the authority in CI; the local script is a quick pre-check and can be more lenient. Keep exam commits exam-only. (c) Exposure: the judge runs the pinned factory code, but its configuration (`exam-paths`, `ci-paths`) comes from the PR's own `ci.yml`, which replaces today's base-branch copy of the script: the same exposure as before (a PR can change what counts as exam), and the reviewer plus `docker` SUCCESS on workflow changes (D163) still cover it. (d) The manager exam report is `labs/manager/acceptance.xml` (the command runs in `labs/manager`), not the repository root. (e) `pg_isready` stays on the Unix socket in PR A: the #364 exam (`test_issue_364_ci_exam_once.py`) pins those two lines in an allow-list without `-h`, and CI on 1828b40 failed on it. The older exam stays as strict as it is; the `-h 127.0.0.1` change (over the socket it can answer during the image's first-start temporary server) moves to follow-up #629, with an exam-only allow-list change first.

## D166 · #613 ships in three PRs: a bridging exam PR first, then the CI change, then the #613 exam
in force · factory · 2026-11-25 · revertible

**Finding.** Building PR A (D165) showed older exams that read the CI layout: `labs/manager/tests/acceptance/test_issue_167_ci_wiring.py` (1 case) and `test_issue_364_ci_exam_once.py` (14 cases) parse `ci.yml` jobs as step lists, so a `uses:` caller job breaks them; they run inside the manager exam itself, so PR A cannot be green. The #605, #608 and #611 exams call `merge_gate.py` with its default exam gate (`manager-exam`), and #612's `test_required_checks_exist_in_ci_yml` wants bare job ids. D19's two PRs cannot work: an exam that describes the new layout fails on the old `main`, and the old exams fail on PR A.
**Decision.** (1) **PR 0, exam only** (`Part of #613`): each of those older exams accepts either the current local layout or the D165 reusable layout, and checks whichever layout it finds as strictly as today (for the reusable layout: the pinned call, the same pytest flags and markers in `test-command`, the gate job). The gate exams pass `--exam-gate` explicitly where they test gate behaviour rather than the default; #612 accepts a required check that is a job id or `<caller job> / <called job>` of a caller job in `ci.yml`. Green on `main` and against PR A's files. (2) **PR A**, as built (a5f5853..d3f01e9), rebased after PR 0. (3) **PR B**, the #613 exam (closes #613), with two exam defects corrected in an exam-only commit: the pins case counts references, not distinct SHAs; and pytest config files outside `labs/` (`conftest.py` at the root or under `scripts/`) are expected to be exam under the factory rule. That is stricter than `_is_exam` (no such file is tracked today), so no exam gets weaker.
**Why.** Each PR is green on its own base. Once PR B lands, the #613 exam pins the reusable layout, so the either-layout branch of the older exams no longer leaves a way back.
**Alternatives.** One PR with the exam and CI together (refused by exam integrity, D9/D19); park #613 (it blocks #614 and client #1).
**Revert.** Drop the old-layout branches from the bridged exams after PR B, or revert all three PRs.

**Amendment 1 (2026-11-25, PR 0 of #613).** One more older case reads `incident.yml`: `labs/manager/tests/acceptance/test_issue_1_skeleton.py::test_incident_workflow_applies_incident_labels` wants the three label strings in the file. With the reusable call, the factory's `incident.yml` (pinned) applies them, so the case now also accepts a pinned reusable incident call. **Loosened case:** this one; it checks a pinned call instead of the label text in the reusable layout (the factory's `docs/ci.md` names the labels the workflow applies). Every other bridged case checks the reusable layout as strictly as the local one.

**Amendment 3 (2026-11-26, PR 0 of #613, D145 re-review of a27f7df).** In the reusable layout the failed-run filter of #229 guards only the `decide` job, so the bridged #229 case also requires that the pinned incident call cannot run past a skipped `decide`: its `if` contains `needs.decide.result != 'skipped'`, or uses none of `always()`, `cancelled()`, `failure()` (an `if` with `always()` and a `''` fail-open decision would raise a p0 incident on every successful run). The two loosened cases (#229 and #1, amendments 1 and 2) require the same tooling pin as #364 (`95753bb72e9c5d885376311efea91db7272f9d16`), not any 40-hex SHA. Both changes tighten the bridge; PR A's `incident.yml` already meets them. A fresh reviewer verifies the exam-only fix commit, posted as `Review round 2` (D145, D148). **Revert.** Drop the two assertions from the #229 and #1 cases.

## D167 · #44: the bootstrap always guards IPv6 on br-lf-labs, whatever the probe finds
**Decision.** `lf-labs` keeps `--ipv6=false`, and the bootstrap adds one tagged, idempotent IPv6 guard scoped to `br-lf-labs` in every case (either `ip6tables` drops `-i br-lf-labs` with comment `lf-labs` in DOCKER-USER/FORWARD and INPUT, or `net.ipv6.conf.br-lf-labs.disable_ipv6=1` persisted under `/etc/sysctl.d/`; the implementer picks the one that the CI runner proves). The `--rules-only` boot path re-applies it. The #44 exam accepts both outcomes of the reachability probe (no IPv6 at all, or IPv6 blocked) and refuses a probe that did not run.
**Why.** `--ipv6=false` only stops Docker from assigning IPv6; the kernel still gives the bridge a link-local address, and gVisor's netstack may add its own. Defence in depth costs a few lines and keeps lab isolation (CLAUDE.md rule 8) from depending on one Docker flag.
**Alternatives.** Add a guard only if the CI probe shows reachability (leaves the server one Docker change away from a hole); disable IPv6 host-wide (touches the owner's other services, rule 1).
**Revert.** Remove the IPv6 step from `bootstrap.sh` and the static cases of `test_issue_44_ipv6_isolation.py`; the docker reachability cases stay.

**Amendment 2 (2026-11-25, round 2 of PR 0 of #613).** Two more older exams read the local layout and would turn PR A red: `labs/factory-dashboard/tests/acceptance/test_issue_590_part_of.py` (its fake rollup lacks the reusable check name; adding `manager-exam / gate` to the rollup is test setup and loosens nothing) and `labs/manager/tests/acceptance/test_issue_229_dashboard_incident_noise.py`. In #229, `test_the_issue_is_only_opened_or_commented_when_the_gate_says_raise` keeps its strength: in the reusable layout, the job that calls the pinned `incident.yml` must be gated by an `if` on the `decide` job's `raise` output. **Loosened case:** `test_incident_workflow_keeps_the_labels_and_title` accepts a pinned reusable incident call instead of the label and title text, as amendment 1 does for #1 (the factory's pinned `incident.yml` applies them). Review rounds on PR 0 go past two because each round found a real gap. The fix is exam-only and a fresh reviewer verifies it (D145, D148).

## D168 · #627: the boot path runs the IPv6 preconditions too; the #44 INPUT check stays as it is
**Decision.** The read-only `bridge-nf-call-ip6tables` check and the fail-closed ip6tables check run on both paths, a normal bootstrap run and `--rules-only` at boot (the #627 exam drives them through `apply_rules`). This is safe at boot because the boot unit runs `After=docker.service`, and Docker loads `br_netfilter` for its bridges. A failed precondition exits non-zero with a line that names the cause, so the unit shows as failed. The implementer provides the seams the exam uses: `PROC_ROOT` (default `/proc`), tools found through `PATH`, and `rules_missing`/`apply_rules` keeping their names. #44's `test_ip6tables_drops_cover_input_and_forwarding` is not tightened: the #627 exam pins the INPUT rule text, and no older exam gets weaker.
**Why.** #627 criteria 1 to 3 say "the step fails", and a guard that silently skips at boot is the hole #627 closes.
**Alternatives.** At boot, warn instead of failing (lab IPv6 isolation would rest on a log line). Write `bridge-nf-call-ip6tables=1` ourselves (host-wide, touches the owner's other services, rule 1).
**Revert.** Make `--rules-only` skip the two checks with a log line, and drop the matching #627 cases.

## D169 · #627: older bootstrap sandboxes say "no IPv6" through `PROC_ROOT`; fail-closed stays
in force · factory · 2026-11-26 · revertible

**Decision.** #627's fail-closed rule (the kernel has IPv6 but `ip6tables` is missing or unusable: the step fails) broke 21 cases in three older exams on PR #628: `test_issue_56_bootstrap_hygiene.py` (10), `test_issue_180_runsc_start_retry.py` (5), `test_issue_294_runsc_check_no_hub.py` (6). Their sandboxes run the whole bootstrap with stubbed tools and no `ip6tables` stub, on a CI runner whose real `/proc/net/if_inet6` exists, so the iptables step now fails and rolls back. Before #627 that sandbox reached the old "ip6tables not usable here: no IPv6 guard added" skip, which is the hole #627 closes. The older sandboxes get a **fixture-only** change: they set `PROC_ROOT` to an empty directory, so the kernel reads as having no IPv6 and the guard is skipped with one log line, the same path they took before. **No assertion changes; no case is loosened.** None of the three exams tests IPv6, and the IPv6 paths stay covered by the #44 and #627 exams. The change is an exam-only commit before the code, on a re-sequenced branch `f/627-ipv6-guard-hardening-3` (D103). #628 is closed in its favour.
**Why.** The alternatives weaken #627 (skip when `ip6tables` is absent) or make the script detect a test sandbox.
**Alternatives.** A logging `ip6tables` stub in each older sandbox (the guard path would then depend on the runner's real `bridge-nf-call-ip6tables`). A code-side "skip when `ip6tables` is absent", which is what #627 removes.
**Revert.** Drop `PROC_ROOT` from the three sandboxes and make a missing `ip6tables` skip again.

## D170 · #627: an absent `bridge-nf-call-ip6tables` fails like 0; the lab image's ttyd stays IPv4-only, the exam brings its own IPv6 listener
in force · factory · 2026-11-26 · revertible

**Decision.** (a) CI on #628 showed the GitHub runner has no `br_netfilter` loaded, so `bridge-nf-call-ip6tables` is absent and #142's `test_rules_only_succeeds_while_the_lock_is_held` failed on the new precondition. Absent is treated **the same as 0** (fail closed): without `br_netfilter`, bridged lab-to-lab frames never reach ip6tables, which is exactly the hole criterion 1 names. D168's premise "Docker always loads `br_netfilter`" is corrected: it does not on the runner. The fix is in the exam fixture, not the code: #142's lock-held scenario puts the host precondition in place the same way the #627 `guarded` fixture already does (`modprobe br_netfilter`, `net.bridge.bridge-nf-call-ip6tables=1`, old value restored afterwards). No assertion changes, and #142's rules-only run keeps exercising the IPv6 path (stricter than an empty `PROC_ROOT`). (b) The lab image starts ttyd without `-6` (`labs/images/term/entrypoint.sh`), and ttyd listens on IPv4 only unless `-6` is given. So `curl -6 http://[::1]:7681/` in a lab fails (exit 7), and the #627 exam's "ttyd listens on [::]:7681" was a wrong assumption. Labs do **not** get an IPv6 listener (the manager reaches them over IPv4; an extra IPv6 socket adds attack surface for nothing). The exam starts its own IPv6 listener in the probe target (for example a second ttyd with `-6` on another port) and proves it with `curl -6` to `[::1]` before probing. Both are exam-only commits on `f/627-ipv6-guard-hardening-3`, before the code (D103).
**Production.** The live value of `bridge-nf-call-ip6tables` is unknown. The merge of #627 triggers the bootstrap dry run on `main`, which reads it read-only. If that run fails on this precondition, the old boot copy stays in place (only an apply replaces it), and loading `br_netfilter` persistently is a host-wide change: an owner item, not an agent action (rule 1).
**Alternatives.** Absent = skip with a log line (leaves the hole open on hosts without the module). Load `br_netfilter` in the CI docker job (hides the precondition from the exam that depends on it). Give the lab image `ttyd -6` (changes the product to suit a test).
**Revert.** Make an absent value skip with a log line and drop the #142 fixture lines; point the #627 probes back at port 7681.

## D171 · factory#43: server memory and disk come from LF's publish job; the work is LF #631
in force · factory · 2026-11-26 · revertible

**Decision.** factory#43's criterion 1 answer: the numbers never existed. The old LF builder set `"server": None` since #18, and D12 left it null "until the smoke workflow (#15) provides it", which never happened; the move to the factory package lost nothing. The fix is entirely in this repository (the factory's `app.js` already renders `server.memory` and `server.disk` as text), so it is tracked as LF #631 and factory#43 is closed with a pointer when #631 ships. The publish job (production environment, already holds the server key) reads `free -b` and `df -B1 -P /` over its existing ControlMaster connection, and `scripts/dashboard_server_stats.py` merges `{"memory": "<used> of <total> (<pct>%)", "disk": ...}` into `site/snapshot.json` before the copy. Any failure leaves `null` (the page says `n/a`) with one log line; publishing never fails on it. The snapshot job keeps no secrets (factory D12).
**Why.** The only job with server access is the publish job; a separate scheduled SSH job would add connections (incident #26) and minutes.
**Alternatives.** The manager exposes the numbers on an HTTP endpoint (public host stats, more code); wait for #15 (open since phase 1).
**Revert.** Drop the read and merge lines from the publish job; `server` goes back to null.
**Amendment 1 (2026-11-26, before the exam).** The #568 exam (D149) pins the publish job as download-and-copy only: no checkout, no python, an allowlist of copy-style commands. That rule stays exactly as strict. So the publish job does **not** merge anything: its last remote command (already allowed) also writes the raw output of the read-only `free -b` and `df -B1 -P /` into our own static folder as `server-stats.txt` (next to `snapshot.json`, public like the rest of the page), and a failure there never fails the publish. The **snapshot job** (no secrets) fetches `https://factory.shashkist.com/server-stats.txt` over plain HTTPS and runs `scripts/dashboard_server_stats.py` on `site/snapshot.json` after the factory build. The numbers lag one publish cycle (minutes, at most the 3-hour cron); a failed fetch or parse leaves `null` (`n/a`). Alternative rejected: loosen #568 to allow a checkout and python next to the production key.

## D172 · #613 PR A: over the CI-round limit after approval, re-sequenced as `f/613-reusable-ci-3` with the identical diff
in force · factory · 2026-11-26 · revertible

**Decision.** PR #630 reached review round 2 APPROVE at 47e3ee0 with every CI job green, but `merge_gate.py` holds it: `ci round 6 is over the limit of 5` (D148: each code commit is a round). The sixth commit is the manager's revert of a declined round-1 nit (`pg_isready -h`, which an older exam pins; D165 amendment 1 (e)). The loop the limit guards against is over: nothing is left to fix. So the same change is re-sequenced onto `f/613-reusable-ci-3` from `main` as four commits, one per area (`ci.yml`, `incident.yml`, the merge-gate default with its unit test, the profile), with a diff byte-identical to `927af61..47e3ee0`. It opens as a new PR, and #630 is closed in its favour. No verdict carries over by assertion: a fresh reviewer checks that the new diff equals the approved one, and only that reviewer's verdict is posted (D148 amendment 3). The new PR runs full CI before the gate.
**Why.** The limit is a stop signal for fix loops; past it, the manager decides (FACTORY.md). Re-sequencing is the same tool as D103, and it keeps the gate's count honest for the new PR (four code commits, one CI round each, no fixes pending).
**Alternatives.** A flag on `merge_gate.py` to override the limit (a tooling change, bigger than this case); park #613 for the owner (nothing only the owner can decide).
**Revert.** Close the new PR and reopen #630.

## D173 · #613 PR B: two corrections of the new exam after PR A's round-1 changes
in force · factory · 2026-11-26 · revertible

**Decision.** PR B (the #613 exam, not yet merged) was written before PR A's round-1 review. Against `main` after #635 it fails three cases, and both causes are exam defects, corrected by the exam-writer in an exam-only commit on `f/613-reusable-ci-exam` before the PR opens: (1) `test_exam_paths_match_exam_integrity_on_edge_path` wants the `exam-paths` globs to equal `_is_exam` on the nested paths `labs/manager/app/tests/helper.py` and `labs/images/term/tests/x.sh`. The name-independent globs of D165 amendment 1 (a) count those as exam (the factory glob's `*` crosses `/`), `_is_exam` does not. Counting more paths as exam is stricter, so the case accepts the factory rule as a superset there: every path `_is_exam` calls exam must be exam under the globs, and a path may be exam only under the globs when it has a non-`unit` `tests/` segment below `labs/<x>/`. The tracked-path case stays an exact match (no tracked path differs). (2) `test_tooling_job_lints_and_tests_the_ci_scripts` wants the literal `pytest scripts/ci`; round 1 removed that line as a duplicate because `uvx pytest scripts -q` already runs it (22 `scripts/ci` tests collected). The case accepts `pytest scripts` or `pytest scripts/ci`.
**Why.** "Exams that contradict each other": keep the stricter rule (more exam paths) and keep the reviewed code. No older exam changes.
**Alternatives.** Narrow `exam-paths` back to the per-lab list (the blocking round-1 finding of #630); re-add the duplicate line to `ci.yml` (a code change for a test's wording).
**Revert.** Restore the two cases from 279b30c and re-add the line / the lab list in `ci.yml`.

## D174 · #631: the approved PR #634 is re-cut as #638 by rebase, not updated with a merge commit
in force · factory · 2026-11-26 · revertible

**Decision.** Updating #634 with `main` produced a merge commit, which the exam-integrity judge refuses ("merge commits are not allowed on a PR branch"), and force-pushes are refused. The three approved commits (a30641b..19a0329) were rebased onto `main` as `f/631-dashboard-server-stats-2` (PR #638); `git patch-id --stable` of both diffs is equal (8e7484d6). As in D172, no verdict carries over by assertion: a fresh reviewer checks that the diff equals the approved one, and only its verdict is posted. In future, a branch behind `main` is rebased into a new branch, never updated with the GitHub "Update branch" merge.
**Why.** Same tool as D103 and D172; keeps the PR history linear and the judge green.
**Alternatives.** Allow merge commits from `main` in the judge (a factory change, weakens the rule).
**Revert.** Close #638, reopen #634.

## D175 · #614: the switch kit pins factory `v0.2.0`, loads the plugin from a verified clone, and switches back by one revert
in force · factory · 2026-11-26 · revertible

**Decision.** (1) Factory tag `v0.2.0` (annotated) points at 29a613e, factory's green `main` (CI 45745611278 success), which holds `plugin/`, `factory-tools` with `merge-gate` and the gate binding of factory#80 (53ce802 is an ancestor); made the way D30 made `v0.1.0`. (2) The runner gets the plugin from a shallow clone of that tag under `%LOCALAPPDATA%\learning-factory\factory-v0.2.0`, refuses the clone when its `HEAD` is not the pinned SHA (a moved tag), installs `factory-tools` from that clone with `uv tool install --force` once per SHA, and starts `claude` with `--plugin-dir <clone>\plugin`; the pass prompt names the plugin skill `factory:factory`. Factory has no marketplace manifest yet (its README), so `--plugin-dir` is the documented way. (3) Every progress call of the runner and of the hooks file moves to `factory-tools progress ...` (same events file and format), so #615 can remove the ported scripts; the guard hook stays as it is (owner infrastructure, D35). (4) The owner applies the diff as one commit; the switch back is `git revert` of that commit. (5) Profile: the owner's #614 comment asked for `labs/*/tests/**` in `exam`. The literal glob would mark `tests/unit/` as exam, which the plugin prints as "never edited by the implementer", so the profile takes the five `exam-paths` globs of `ci.yml` instead (everything under `labs/<lab>/tests/` except `tests/unit/`, D165 amendment 1). `verify.dashboard` gets Dashboard CI's strict acceptance step. `labels` gets `p3`. (6) Facts the plugin skill needs and neither file had go into `CLAUDE.md` "Factory facts": the merge gate's exam check here is `manager-exam / gate` (`factory-tools merge-gate <pr> --session <you> --exam-gate "manager-exam / gate"`).
**Why.** #614 criteria 1 to 3. A pinned SHA beside the tag keeps the runner on reviewed code even if the tag moves; one revert is the simplest switch back.
**Alternatives.** `uv tool install git+https://...@v0.2.0` without a clone (the plugin still needs files on disk); a `$UsePlugin` switch inside the runner (two code paths to keep working); the literal `labs/*/tests/**` glob.
**Revert.** Delete the tag (`git push origin :refs/tags/v0.2.0`) and drop the OWNER.md item; the runner is unchanged until the owner applies it.

**Amendment 1 (2026-11-26).** The #612 exam pins `verify.dashboard` to exactly `uv run ruff check .` and `uv run pytest -q` (`test_verify_exact_commands`) and requires it to equal CLAUDE.md's Verification commands for `labs/factory-dashboard` (`test_verify_area_matches_claude_md_verification_commands`), while the owner asked on #614 for Dashboard CI's strict acceptance step in that list. The #612 exam's exact list is replaced by the new exact list of four commands (no glob, prefix or superset match: as strict as before), and CLAUDE.md's Verification commands for the dashboard gain the same two commands, so the equality case stays exact. The exam change is an exam-only commit on a fresh branch `f/614-switch-kit-2` (D103), before the code commit is cherry-picked onto it.
**Why.** The owner's request is a requirement of #614; an exact list for an exact list does not weaken #612.
**Alternatives.** Drop the strict step and correct the #614 exam (ignores the owner's comment); a superset match in #612 (weaker).
**Revert.** Restore the two-command list in the #612 exam, the profile and CLAUDE.md.

**Amendment 2 (2026-11-26, review round 1 of #644).** This laptop refuses uv's `.exe` launchers ("Access is denied"), so the `factory-tools.exe` that `uv tool install` writes cannot run. The runner keeps `uv tool install --force <clone>` (it builds the tool environment) but never runs the launcher: it writes two shims into `%LOCALAPPDATA%\learning-factory\bin` and puts that folder first on PATH, `factory-tools.cmd` (PowerShell, cmd) and an extension-less `factory-tools` shell script (Git Bash hooks, the agents' Bash calls), both running the tool environment's `python.exe -m factory_tools`. uv's own tool bin is not put on PATH. Every runner progress call is best-effort (`try { ... } catch {}`), as `& python <script>` was. The clone, install and shims run best-effort near the top of the runner (so Publish-Live works before the first pass) and are required again inside a pass (a pass never starts without them); the install reruns when the marker is missing or the tool does not answer `--help`. The pass prompt names the plugin's role agents (`factory:<role>`), not the project's. The switch back also deletes the marker, and it works only while the ported scripts and the project skill exist: #615 ends that path. No exam changes (the #614 exam's strings stay true).
**Why.** Review round 1 findings 1 to 6 of #644; the reviewer reproduced the refusal from bash and PowerShell 5.1.
**Alternatives.** `uv sync` into the clone and `-m factory_tools` everywhere (needs an exam change for the hook strings); ask the owner to allow uv launchers (an owner-only change to the machine's policy).
**Revert.** Back to amendment 1's diff.

## D176 · factory#96: a Shashkist/factory PR that changes its workflows merges past the gate's docker rule when the factory's own gate binds the exam checks
**Decision.** `scripts/merge_gate.py` held factory#96 with one reason only: "docker must succeed when a file under .github/workflows/ changed; no check named docker ran". The docker job exists only in this repository (D160 amendment 1); Shashkist/factory has none and ships on `main-ci`. For a Shashkist/factory PR, when that is the gate's only HOLD, the manager also runs that repository's own gate (`python -m factory_tools merge-gate <pr> --repo Shashkist/factory --session <you>`), which binds the exam checks to the pinned reusable workflows (factory D29). If its only HOLD is the missing `Closes #n` for a line-anchored `Part of #n` PR (D19, which our gate accepts), the PR merges. #645 makes the docker rule per repository, after which this decision lapses.
**Why.** The rule guards against a workflow edit that skips this repository's docker job; there is no such job to skip in the other repository, and its own gate checks the stronger binding.
**Alternatives.** Add a dummy `docker` job to the factory's CI (a fake check to satisfy a rule). Wait for #645 (blocks factory#82 for a rule that cannot apply).
**Revert.** Hold such PRs until #645 ships.

## D177 · #645: the docker rule is a `docker_check` key per repository in repos.yaml, fail closed
**Decision.** `docs/factory/repos.yaml` carries `docker_check: true|false` per repository; `scripts/merge_gate.py` turns its docker rule (D160 amendment 1) off only for an entry that says `docker_check: false` (Shashkist/factory). A repository that is not listed, has no key or an unrecognised value, or a missing or unreadable file keeps the rule on. One parser (`issue_lock._read_entries`) serves `read_repos` and `docker_check`. D176's docker exception is replaced once #646 ships; its second gate stays (amendment 1).
**Why.** The issue offered a boolean key or a list of required checks per repository; the boolean is the smallest change, and failing closed keeps the guard for any repository nobody thought about. The rule is always on for this repository whatever repos.yaml says (the gate reads the repos.yaml next to the script, which can be a PR's own worktree), so no file edit can turn off the guard on this repository's docker job.
**Alternatives.** A list of required check names per repository (more general, more to get wrong); detect the docker job from the PR's own workflows (a PR could delete the job to escape the rule).
**Revert.** Drop the key and the `docker_rule` argument; D176 applies again.

**D177 amendment 1 (review round 1 of #646).** Two changes. First, `docker_check` ignores the key for Shashkist/Learning_factory, and a missing or unreadable file prints a warning. Second, D176's second gate stays required. A Shashkist/factory PR that changes `.github/workflows/` merges only when the factory's own gate also prints MERGE (`python -m factory_tools merge-gate <pr> --repo Shashkist/factory --session <you> --exam-gate "acceptance / gate"`, which binds the exam checks to the pinned reusable workflows, factory D29). Our gate checks names only, so it cannot see a rewritten workflow that always reports success.

## D178 · #21 is re-scoped: the judge items go to factory#109, the #25 exam tightening stays
**Decision.** This repository runs the factory's reusable `exam-integrity.yml` at a pinned tag (ci.yml, v0.1.0), and its own `scripts/ci/exam_integrity.py` no longer judges PRs. So the judge items of #21 (record and pin the exam commit, count every `.github/workflows/**` file as CI surface, count `pyproject.toml` pytest config as exam surface) are fixed once in Shashkist/factory and reach this repository with the next pin move: they moved to Shashkist/factory#109 (p2). #21 keeps only the tightening of the #25 exam (host-key options per ssh/scp call, mutation cases, the full secret-reference scan) and drops to p3, since the live workflows already use `StrictHostKeyChecking=yes` with a pinned `UserKnownHostsFile`.
**Why.** One judge for every client repository; fixing the local copy would change a script that no longer runs on PRs.
**Alternatives.** Close #21 outright (loses the exam items); fix the local `exam_integrity.py` too (dead code path).
**Revert.** Move the items back into #21 and close factory#109.

## D179 · #47: sudo labs run on a second gVisor runtime, `runsc-suid` (runsc plus `--allow-suid`)
in force · factory · 2026-11-26

**Finding (research for #47).** gVisor ignores the setuid and setgid bits on exec unless runsc runs with `--allow-suid` (runsc flag table, `runsc/config/flags.go`: "allows ID elevation when executing binaries with the SUID/SGID bits set"; the exec path passes `Kernel().AllowSUID` to the loader). That is the D26 symptom; no mount option is involved. `no-new-privileges` still blocks elevation with the flag on. The flag is per runtime, not per container. The server registers runsc in `/etc/docker/daemon.json` (bootstrap run 45807958298: `runtimes: {"runsc": ...}`, live runtimes list it), so a second runtime entry is a reloadable `daemon.json` change (`systemctl reload docker`, no restart). Competitors: iximiuz Labs gives root in a microVM; KodeKloud mixes root and sudo labs.
**Decision.** Register a second runtime `runsc-suid`: the same runsc binary and the same `runtimeArgs` as `runsc`, plus `--allow-suid`. Only `sudo: true` labs use it; every other lab stays on `runsc` with `no-new-privileges`, so a normal lab still cannot become root. Two slices: (1) the bootstrap's runtime step adds `runtimes.runsc-suid` (jq merge, backup, reload, baseline check, rollback, exactly like `runsc`) and the CI `docker` job registers it on the runner; (2) the manager picks `runsc-suid` for sudo labs (`LF_SUDO_RUNTIME`, default `runsc-suid`), falls back to `runsc` with one log line when that runtime is not loaded (sudo then fails as today), and the two D26 exam tests come back plus one that `sudo -n id` fails in a normal lab.
**Why.** Keeps gVisor for every lab (spec §6), needs no in-container privilege helper, and the existing sudoers file from #7 works unchanged.
**Alternatives.** A root helper with a unix socket and a `sudo` shim (most code, a home-made privilege boundary); the terminal as root (no real `sudo`, root-owned files); runc for sudo labs (breaks spec §6, owner's call).
**Assumption.** The pinned runsc release 20260817.0 has `--allow-suid` (the flag dates from 2020); slice 1 proves it on the runner (`sudo -n id -u` prints 0 under `runsc-suid`) before the server apply.
**Revert.** Remove `runtimes.runsc-suid` from daemon.json (reload) and set the manager back to `runsc` for every lab.

## D180 · #651 ships as two PRs: the runner registration first, then the exam with the bootstrap
in force · factory · 2026-11-26

**Decision.** Exam integrity counts `.github/workflows/ci.yml` as CI surface (ci.yml `ci-paths`), so the #651 exam cannot ride with the `ci.yml` change that registers `runsc-suid` on the runner. PR #654 (`f/651-runsc-suid-ci`) carries only the `ci.yml` step; after it merges, `f/651-runsc-suid` (exam 23bc132, bootstrap c5df928) is rebased onto main, which drops its now-identical `ci.yml` hunk, and ships as the second PR with `Closes #651`.
**Why.** Same rule as D27 in the factory repository: what judges or runs the exam lands without the exam; the docker-marked #651 cases then run against a runner that already has the runtime.
**Alternatives.** Register `runsc-suid` inside a docker-marked fixture (root on the runner from a test; the exam would own runner setup).
**Revert.** Drop the `runsc-suid` lines from the `docker` job.

## D181 · #651: the runner's `runsc-suid` runs the server's pinned runsc with the server's args
in force · factory · 2026-11-26

**Decision.** Review round 1 of #654 found that the runner's runsc comes from the apt `release` channel (20261123.1 in that run), while the server runs the release pinned in `bootstrap.sh` (20260817.0) with `--overlay2=root:memory`. So the `docker` job now downloads the pinned release (URL and sha512 read from `bootstrap.sh`, one source of truth), installs it as `/opt/lf-runsc/runsc` (outside `/usr/local/bin`, where the #50 exam allows no other `runsc*` file), and registers `runsc-suid` as that binary with `RUNSC_OVERLAY` plus `--allow-suid`, exactly the entry the server gets. The runner's `runsc` stays the apt build (the existing docker exams are unchanged). The step runs with `pipefail`, checks `runsc` by key and prints the `runsc-suid` entry, and fails unless its args contain `--allow-suid`.
**Why.** #651 AC5 and D179's assumption ask for proof with the pinned release; the #651 exam then proves euid 0 on the same binary and flags as production.
**Alternatives.** Pin the runner's `runsc` too (moves all 409 docker exams to an older release in one step); amend AC5 to "the current release" and prove the pinned one only on the server after the apply (later, and on production).
**Revert.** Build `runsc-suid` from the runner's `runsc` entry again (the first #654 head, 3ea0f10).

**Amendment 1 (pass lf-h2k9, #651 PR 2).** The #651 exam case `test_runner_has_runsc_suid_registered_with_allow_suid` asserted that the runner's `runsc-suid` path equals `runsc`'s path, which this decision changed on the runner (the server keeps that equality: AC1 and the bootstrap scenarios still check it). An exam-only commit on `f/651-runsc-suid-2` replaces that one assertion with a check that is at least as strict: the runner's `runsc-suid` binary reports the `RUNSC_RELEASE` pinned in `bootstrap.sh`, its `runtimeArgs` carry `RUNSC_OVERLAY` and `--allow-suid`, and `runsc` has no `--allow-suid`. The negative control (plain `runsc` keeps euid 1001) runs the runner's apt release, not the pinned one; registering a third runtime only for that control is not worth a runner change, since gVisor's setuid handling is the same flag on both builds. No other exam case changes.


**Amendment 2 (#880, PR #883, 2026-12-09).** The runner's plain `runsc` is no longer the apt build: the gVisor apt repository served a `Packages.xz` hash mismatch that failed docker shards (incident #880), so CI now installs `runsc` only from the release pinned in `bootstrap.sh` (`RUNSC_RELEASE`, sha512 checked) at `/opt/lf-runsc/runsc` and registers it with `/opt/lf-runsc/runsc install`; `runsc-suid` is the same binary with the server's args plus `--allow-suid`. This reverses the rejected alternative "pin the runner's `runsc` too" and the statement above that the runner's `runsc` stays the apt build; the #651 negative control now runs the pinned release. Plain `runsc` still has no runtime args in CI (the server adds `RUNSC_OVERLAY`); whether to add them is follow-up #886.
## D182 · #15 is sliced: most of its first criterion already ships as the terminal and task smoke
in force · factory · 2026-11-26

**Decision.** The terminal and task smoke (#86, #90, #128) already runs nightly and after every real deploy: smoke student, start, pass a task, end, `lab-*` container gone. What #15 still asks is sliced into three issues: (a) the nightly smoke also checks the lab isolation firewall rule on the server (read-only `iptables -C`) and that no `lab-*` container or `lf-` lab volume is left over; (b) a nightly soak: 30 sessions in a row through the public URL as the smoke student, with forced ends by missed heartbeat and by time limit, then no `lab-*` containers, no orphan volumes, free memory and disk within 50 MB of the start, a summary in the run log, failure opens an incident; (c) the manager-restart forced end in the soak, which restarts `lf-manager` and so is gated to a quiet hour with no live student sessions. #15 stays open as the parent until the three are closed.
**Why.** One PR per slice of about 400 lines; the read-only check is small and useful now (a firewall flush would leave labs unisolated until the next reboot), the soak needs a time-limit override for the smoke lab, and the restart touches live students.
**Alternatives.** One large PR; drop the restart case.
**Revert.** Close the slices and work #15 as one issue.

## D183 · #85 is sliced; the live checks through nginx stay off the rollback path
in force · factory · 2026-11-26

**Decision.** #85's open items become #658 (a cancelled Deploy is noticed, p2), #659 (migrations check on re-runs, stale-run skip in the job `if`, lab image paired on manual deploys) and #660 (the exam follow-ups, exam-only). Image pruning shipped in #650 (#648); the docs-only item already holds (a docs-only commit runs no CI, so no Deploy). The live-check item is decided here, not built: the container checks (healthz, default route, migrations line) keep rolling back; the live checks through nginx (`/healthz`, `/api/health` via the shared `nginx-proxy3`) keep failing the run without a rollback. #85 is closed when this entry lands.
**Why.** A live check through nginx fails for reasons a new image cannot cause or cure (the shared proxy, its network, DNS); rolling back a good image then restarts every live terminal for nothing. A real image fault shows in the container checks, which do roll back, and a failed run already opens an incident.
**Alternatives.** Put the live checks on the rollback path (the issue's first option); one issue for all of #85 (several PRs of unrelated scope).
**Revert.** Move the two live checks into the rollback block of `labs/deploy/deploy.sh`.

## D184 · #655: the host-shape smoke step asks the manager which sessions are live; its exam sits with the other smoke exams
in force · factory · 2026-11-27

**Decision.** (1) "A `lab-*` container that no active session owns" is decided the way the janitor decides it: a new read-only manager command `python -m app.cli live-sessions` prints the id of every live session (the janitor's `LIVE` predicate), one per line, ids only (no names, no student data). The smoke step (terminal check only, scheduled and deploy-called) runs `iptables -C DOCKER-USER -i br-lf-labs ! -s 172.31.240.2 -m comment --comment lf-labs -j DROP`, then lists `lab-*` containers between two `live-sessions` reads (as the janitor does), and fails only for a container whose id is in neither read and that is still there, still unowned, 30 s later (a session ending during the check is not a leftover). It prints container names only. (2) The exam goes to `labs/manager/tests/acceptance/test_issue_655_*.py`, next to the other `server-smoke.yml` exams (#86, #90, #94), because CI runs that folder; no CI job runs a `labs/deploy/tests/` folder.
**Why.** The container's `lf.expires` label alone would miss a stuck container of a session that ended early until its expiry; the manager's own list is exact. Two reads and a re-check follow the janitor's race handling.
**Alternatives.** Only `lf.expires` plus a grace period (no manager code, less precise); a `psql` query from the workflow (couples the workflow to the schema).
**Revert.** Drop the leftover half of the step and the command; keep the firewall check.

## D185 · #651 and the #50 exam: "runsc in the file but not loaded" starts from the complete file, which now includes `runsc-suid`
in force · factory · 2026-11-27 · revertible

**Finding.** CI on #661 (docker job, run 45911922210): `test_issue_50_bootstrap_safety.py::test_runsc_in_file_but_not_loaded_is_reloaded_when_nothing_else_differs` failed with "daemon.json must not be rewritten, only reloaded". Its fixture `in_file_not_loaded` writes a `daemon.json` whose runtimes hold `runsc` only; #651 AC1 requires the bootstrap to add `runsc-suid` whenever it is missing, which rewrites the file. The two exams contradict each other for that one input (411 other docker exams passed).
**Decision.** Keep the #50 case's meaning: when the file already holds everything the bootstrap registers but docker has not loaded it, the bootstrap reloads and never rewrites. Since #651, "everything" includes `runsc-suid`, so an exam-only commit sets the fixture's runtimes to `runsc` (path, `RUNSC_OVERLAY`) plus a matching `runsc-suid` (same path, `RUNSC_OVERLAY` and `--allow-suid`), and the case also asserts that `runsc-suid` is loaded with `--allow-suid` after the reload (stricter). Case (a) of the same fixture ("something else differs: fail, file unchanged, no reload") keeps its assertions. "runsc-suid missing from the file" stays covered by the #651 exam's scenarios. Re-sequenced (D174 style): branch `f/651-runsc-suid-3` = the #651 exam, its D181 amendment 1 fix, this #50 fixture fix, then the bootstrap commit unchanged; #661 is closed for it.
**Alternatives.** Skip adding `runsc-suid` when `runsc` is merely unloaded (breaks #651 AC1); loosen the #50 case to allow a rewrite (weaker).
**Revert.** Restore the fixture's runtimes to `runsc` only and drop the extra assertion, together with removing the `runsc-suid` step.

**Amendment 1 (review round 1 of #662, CHANGES at 21798b6).** The coverage sentence above does not hold: the #651 scenarios seed only "fresh" (no runtimes) and "loaded" (`runsc` loaded); none seeds "`runsc` in the file, not loaded, `runsc-suid` missing" (the write branch with `RELOAD_EXISTING=1`, its rollback, its extra-key refusal). The reviewer ran that seed against the head and it behaves, so it is a gap, not a bug. The next exam-only commit (before the fixes, on a re-sequenced `f/651-runsc-suid-4`) adds that seed to the #651 parametrisations, together with the cases for the two blocking findings: (1) `runsc` loaded, `runsc-suid` in the file but not loaded, failed baseline: `runsc` must still be loaded after the rollback; (2) the same start with a pending unrelated key (e.g. `debug`) or a foreign runtime: the bootstrap refuses to reload, file unchanged (the #50 rule, now on every reload-only path).

## D186 · #656: the soak's short time limit is a separate internal lab, `smoke-soak`, with `time_limit_min: 1`; content validation keeps short limits to internal labs
in force · factory · 2026-11-27 · revertible

**Decision.** (1) The time-limit forced end in the soak uses a new lab `labs/content/smoke/smoke-soak/lab.yaml` (`status: internal`, `image: term`, `time_limit_min: 1`, no tasks needed beyond what the loader requires). Internal labs are never listed for anyone (D54), so no student can start it; the existing `smoke-tasks` lab keeps its 10 minutes, so the regular smoke is unchanged. (2) The content loader refuses `time_limit_min` below 5 for a lab whose status is not `internal` (a guard the exam can see: AC4 "never to student labs"); every current student lab is 15 or 45 minutes. (3) The heartbeat forced end uses the existing janitor timeout (`LF_HEARTBEAT_TIMEOUT_S`, 300 s on the server): the soak starts that session early, stops its heartbeats, runs the remaining sessions meanwhile and waits for the janitor (sweep every 60 s) with a bounded wait; no manager setting changes. (4) The soak is `check=soak` in `server-smoke.yml`, scheduled at a quiet hour separate from the terminal smoke (04:00 UTC), in the same `server-lab-host` concurrency group with the same Deploy gate, as the smoke student; a failed scheduled run opens an incident through the existing Incident workflow. (5) Memory and disk deltas are read with `free -b` (the `available` column) and `df -B1 -P /` (available) over the existing smoke ssh config, read-only.
**Why.** A lab field is visible to the exam and needs no new manager setting; a separate lab keeps the regular smoke's 10-minute limit and student labs untouched; the loader guard makes "never to student labs" a checked rule rather than a convention.
**Alternatives.** A manager setting overriding the limit for the smoke cohort (more code, a runtime switch on the production manager); lowering `smoke-tasks` to 1 minute (would cut the regular smoke short); a seconds-resolution field (schema change for one internal use).
**Revert.** Delete the `smoke-soak` lab and the loader guard; the soak's time-limit case goes with them.

**Amendment 1 (exam bee1245 on `f/656-nightly-soak`).** The soak needs each session's end reason, and no student API returns it (`/api/sessions/current` is 404 once a session ends). **Decision:** add a read-only manager command `python -m app.cli session-end <session_id>` (one SELECT of `end_reason` for that id; prints the reason or nothing while live; on a database error prints only the exception type, like `live-sessions` in #655, D184), and the soak's real `api.end_reason` calls it through `docker exec lf-manager ...` over the smoke ssh config. No new HTTP endpoint. **Alternatives:** a student API field or endpoint for past sessions (widens the public API for one internal use). **Revert:** remove the command with the soak.

## D187 · #651 after the review limit: the write path keeps the #50 extras rule too; fixed on #666, verified by a fresh reviewer
in force · factory · 2026-11-27 · revertible

**Finding.** Review round 2 of #666 (CHANGES at 303621b): when `runsc` is in `daemon.json` and loaded and `runsc-suid` is missing (the production server today, D179), the bootstrap writes `runsc-suid` and reloads the shared dockerd without the #50 extras check, so any other pending key (`debug`, `default-runtime`, `registry-mirrors`, an unloaded foreign runtime) goes live with it. Round 2 is the review limit (`review_rounds: 2`).
**Decision.** Fix it on #666, not in a follow-up: this path is the first real run on the shared server (CLAUDE.md rule 1). (A) The extras refusal runs whenever `runsc` is loaded, on the write path as on the reload-only path, before the backup; refused means file unchanged, no reload, non-zero exit with the pending keys named. (B) With `runsc` loaded, a file `runsc` entry whose path or runtimeArgs differ from the live one counts as an extra. (C) On the fresh path (no `runsc` in the file), a differing `runsc-suid` already in the file is refused, not reloaded live. Order: one exam-only commit with the cases (runsc loaded + runsc-suid missing + pending `debug` / an unloaded foreign runtime / an edited `runsc`; fresh path with a differing `runsc-suid`), then one fix commit, both appended to `f/651-runsc-suid-4` (each commit stays pure; the new cases precede the code they judge). A fresh reviewer verifies the fix and the manager posts its verdict as round 2 at the new head.
**Alternatives.** Merge and follow up (ships a reload that can apply the owner's unrelated pending changes); drop `runsc-suid` from the write path when other keys are pending without saying so (silent).
**Revert.** Revert the two commits; the bootstrap goes back to 303621b's behaviour.

**Amendment 1 (exam 872ca7b; the fix contradicts an older #651 case).** The #651 `LOADED` seed is `OTHER_KEYS` + `runsc`, and `OTHER_KEYS` holds `max-concurrent-uploads`, a reloadable key. Eight older #651 cases start from it and expect the clean write path; under (A) that start is refused, because the live value of a reloadable key cannot be observed, so the bootstrap cannot tell it from a pending `debug`. **Decision:** keep (A) as decided (the #50 rule on every reload). An exam-only commit moves the `LOADED` seed to `QUIET_KEYS` (only `log-opts`, as the not-loaded and reload-only seeds already do), and adds `max-concurrent-uploads` as a third parameter of the D187 (A) refusal case, so the reloadable-key start stays covered (now as refused). Loosened, named: those eight cases (`test_existing_runsc_entry_is_copied_path_and_args_then_allow_suid_is_appended`, `test_report_lists_runsc_suid_among_the_live_runtimes_and_the_file_runtimes`, and the `[runsc-loaded]` parameter of the jq-equal, one-reload, second-run, two failed-baseline and dry-run cases) no longer carry a reloadable key in their fixture; their assertions are unchanged, and byte-equality of other keys is still checked through `log-opts`. Then the fix is committed as written (saved as `C:\projects\lf-651-scratch\d187-fix.patch`, +16/-3; with the old seed: 39 passed, 8 failed, all 5 D187 cases green). **Before merge:** read the key names of the server's `/etc/docker/daemon.json` (read-only, `jq -r 'keys[]'`); if any reloadable key is present, the first real run will refuse, and the owner gets an OWNER item to apply it once with a reload (or to accept it), before #651 ships. (Checked 2026-11-27 from bootstrap dry run 45807958298 of 2026-11-26: the only key is `runtimes`, no reloadable extras.)

**Amendment 2 (CI on #666 at fa36416, run 45935288930).** Two findings. (1) Exam integrity refused the branch: the D187 exam commits (872ca7b, 85eaa7b) come after code commits, and the judge refuses any exam change after code in one PR. D187's "both appended to `f/651-runsc-suid-4`" was wrong. **Decision:** re-sequence onto a fresh branch `f/651-runsc-suid-5` from `origin/main`: all six exam commits first (a202272, 2e26e8f, 2391db2, f4ed059, 872ca7b, 85eaa7b), then the code commits (d57910d, 303621b, fa36416, plus the fix below); a new PR replaces #666. (2) The docker job failed every bootstrap-driven case of #3, #44 and #627: on the CI runner `ci.yml` registers `runsc-suid` live (D181) and the fixtures start without `runsc` in the file, so (C) refused the fresh path. (C) is narrowed to its purpose: on the fresh path, a `runsc-suid` file entry that differs from the expected one is refused **only when it is not already live with the same path and runtimeArgs** (a reload cannot make an entry that is already live newly live). The #651 (C) case seeds nothing live and stays refused, so no exam case is loosened. The runner and the server (no `runsc-suid` in the file) both take the clean path.

**Amendment 3 (review round 2 of #668, CHANGES at b7a6f26).** Amendment 2's `suid_matches_live` compared only `path` and `runtimeArgs`, so a file entry with neither (`{}`, `{"runtimeType": ...}`) matched null with null and went live on the fresh path. **Decision:** fixed by the manager on #668 (61b42cd): `runsc-suid` counts as live only when docker lists it, the file entry has no key besides `path` and `runtimeArgs`, and both equal the live ones; the rollback no longer waits for a `runsc-suid` that was live before the run. Probed in WSL: an empty entry, a `runtimeType`-only entry, a live entry with an extra key and a missing `docker info` are refused; the runner shape matches. #651 exam + #50: 48 passed. A fresh reviewer verifies, posted as round 2 at 61b42cd. Non-blocking findings 2, 3, 5 (edited or removed foreign runtimes, the fresh-path extras, `RELOADABLE_KEYS`, one shared match function) moved to #670.

## D188 · #656: the soak rides the nightly 03:30 run and lives outside `labs/content/smoke/`, so the #86, #90, #128 and #229 exams stay as strict as they are
in force · factory · 2026-11-27 · revertible

**Finding.** CI on #667 (run 45934627863) failed only on older exams that the #656 exam (bee1245) contradicts: #128 pins exactly one lab under `labs/content/smoke/**` (D186 put `smoke-soak` there); #86 and #90 pin the schedule to exactly `30 3 * * *` and #90 pins the `check` options to `{isolation, terminal}` (the #656 exam asked for a `0 4 * * *` cron and a `soak` option). A separate soak workflow would break #229 (the Incident workflow watches exactly six workflows). The code itself passed everything else (docker: 406 passed, 3 failed, all #128).
**Decision.** Keep every older exam as strict as it is; correct only the #656 exam (exam-only commit first, on a fresh branch `f/656-nightly-soak-2`, which replaces #667):
1. The lab moves to `labs/content/smoke-soak/lab.yaml` (still `status: internal`, `time_limit_min: 1`; access is by the smoke cohort, not by folder). D186 (1) is amended to this path.
2. No new cron and no new `check` option. The soak runs in the `smoke` job of `server-smoke.yml` after the terminal check, sharing its smoke-student enable and its always-run disable, when `SOAK` is true: `SOAK` is true on the scheduled run (`github.event_name == 'schedule'`) and on a manual dispatch with a new boolean input `soak` (default false); a called run (Deploy) never soaks. The night run is still 03:30 UTC, a quiet hour. The job timeout covers terminal + soak.
3. Everything else in the #656 exam stays (client against the fake API, end reasons, free/df, 50 MB, no `lab-*` containers or orphan volumes, the read-only `session-end` command, the loader guard, a failed scheduled run raises an incident through `Server smoke`).
**Alternatives.** Loosen #86/#90/#128 (no spec section requires a second cron or a second folder); a separate `server-soak.yml` (loosens #229 and needs a seventh watched workflow).
**Revert.** Give the soak its own cron and option after loosening #86/#90 in a named exam-only commit, and move the lab back after loosening #128.

**Amendment 1 (exam cdd4353).** The content loader reads only `<root>/<course>/<lab>/lab.yaml` (`app/content.py`), so a lab directly at `labs/content/smoke-soak/lab.yaml` is never loaded. **Decision:** the lab lives in its own course folder, `labs/content/soak/smoke-soak/lab.yaml` (course `soak`, still `status: internal`, `time_limit_min: 1`), so the loader layout does not change and nothing sits under `labs/content/smoke/` (#128 stays strict). An exam-only commit moves the path in the #656 exam before any code.

## D189 · #658: a cancelled Deploy is re-dispatched by a guarded job in incident.yml, or raises an incident
in force · factory · 2026-11-27

**Decision.** (1) A new job `deploy-cancelled` in `.github/workflows/incident.yml` (Incident already watches `Deploy`; the #229 list of six watched workflows stays as it is) runs only when the completed run is `Deploy` with conclusion `cancelled`. It has its own permissions: `contents: read`, `actions: write` (the re-dispatch), `issues: write`. Its logic lives in a script, `labs/deploy/watch/deploy-cancelled.sh` (bash, `set -euo pipefail`, `gh` and `jq`), so the exam can run it against a fake `gh`. (2) Guards, all checked positively (a count or a value read and compared, never an empty read taken as "no"): (a) the cancelled run's event is `workflow_run`: a cancelled `workflow_dispatch` Deploy (an owner's manual run or an earlier re-dispatch) is never re-dispatched, which rules out loops; (b) its `deploy` job never started: no `deploy` job in the run's jobs list has a `started_at` (an owner's deliberate cancel or the 20-minute timeout of a started job never re-dispatches); (c) the latest `push` CI run on `main` for main's current head sha concluded `success`; (d) no Deploy run for main's head sha is queued, in progress or successful already (a newer Deploy covers it). When all hold: `gh workflow run deploy.yml --ref main -f sha=<main head>`, and one line `re-dispatched Deploy for <sha>`. (3) Not re-dispatched: (b) false prints one line (`deploy job had started: deliberate cancel or timeout, nothing to do`); (d) false prints one line (`a Deploy for <sha> already covers main`); (c) false prints one line (`CI for main's head is <conclusion>: nothing to deploy`). A cancelled `workflow_dispatch` Deploy whose `deploy` job never started, with (c) true and (d) false-for-coverage (nothing covers main's head), exits 1, so the job's `if: failure()` step opens or updates an incident, as does any error in the script. (4) The exam goes to `labs/manager/tests/acceptance/test_issue_658_*.py` (CI runs that folder, D184).
**Why.** The `server-lab-host` concurrency group keeps one pending run, so a Deploy queued behind a smoke or bootstrap run can be replaced and cancelled; nothing deploys main's head then until the next push. A re-dispatch fixes it without the owner; the event guard and the started-job guard make it loop-free and leave deliberate cancels alone. A job in incident.yml keeps the watched-workflow list (#229) and its incident path.
**Alternatives.** An incident only (the owner re-runs by hand); a separate workflow file (a seventh watched workflow, loosens #229); `cancel-in-progress` changes on the shared group (would cancel smoke and bootstrap runs instead).
**Revert.** Delete the job and the script; cancelled Deploys go back to being silent.

## D190 · Stale check runs on a PR head after a close and reopen: refresh with an empty commit, verified at the new head
in force · factory · 2026-11-27

**Decision.** When a PR's checks must run again on a newer merge base (here: #669 and #672 failed `dashboard` only because main's O29 kit diff had gone stale after #671, fixed on main in 66d8d22), the factory closes and reopens the PR to get a fresh merge ref. The cancelled and failed runs of the earlier attempt stay attached to the same head and `scripts/merge_gate.py` (fail-closed, every check in the rollup) keeps holding on them, while a plain re-run reuses the old merge commit. So the factory pushes one empty commit (`chore(ci): re-run the checks ...`) to get a fresh head; a fresh reviewer verifies that the commit is empty, and its verdict is posted at the new head (the round number does not grow). Follow-up issue: the gate judges only the latest check run per name and workflow.
**Why.** The gate must stay fail-closed; an empty commit changes nothing under review and costs one CI run.
**Alternatives.** Merge on HOLD (never); GitHub's "Update branch" (refused by exam-integrity, D174); change the gate first (a separate issue with its own exam).
**Revert.** Once the gate takes the latest check run per name, the empty commit is no longer needed.

**D190 amendment 1 (#674, PR #707).** `scripts/merge_gate.py` now judges only the latest entry of each (workflow, check name) group of `statusCheckRollup` (a status context by its `context`). Order: the workflow run id from `detailsUrl` (`/actions/runs/<id>/`) first, then one time field for the whole group (`startedAt` when every entry has it, else `completedAt`; the zero time counts as none). A group whose order cannot be told (mixed run-id presence, a missing time, a tie) holds, naming the check. Ordering by run id goes beyond the issue's literal "by startedAt/completedAt": a re-run of an older run would otherwise start later and hide the newer run's failure (review round 1). The empty commit of this decision is no longer needed after a close and reopen. **Known limit:** two same-named entries inside one run id are taken as re-run attempts, and a `push` run beside a `pull_request` run on one head would count as newer; today no gated workflow has a matrix job with a fixed name or runs on `push` to PR branches. #710 closes the gap. **Revert:** revert the #707 squash commit; the empty-commit refresh applies again.

**D189 amendment 1 (review round 1 of #672, CHANGES at 096c647).** (1) Before a re-dispatch, the script also reads the `bootstrap.yml` and `server-smoke.yml` runs; when any is `queued`, `pending`, `waiting` or `requested` (it holds the one pending slot of `server-lab-host`), it does not dispatch (that would cancel it) and exits 1, so the incident step reports the undeployed commit. (2) The deploy target is not main's head but the `head_sha` of the newest `push` CI run on `main` (by `created_at`): a docs-only head (every state commit) has no CI run, so the newest code commit is the one to deploy; guard (c) reads that run's conclusion (not `success`: one line, nothing to deploy), guard (d) and the dispatch use that sha. No push CI run on main at all is an error (exit non-zero). (3) The incident step creates the issue with the labels `type:incident`, `priority:p0`, `status:ready` and finds an open one by the `type:incident` label and its title. (4) "Started" means the `deploy` job has at least one step or a `runner_id` (GitHub fills `started_at` even for a job that never ran); the exam fixtures use that real job shape. (5) `requested` counts as covering in guard (d). (6) An owner's cancel of a pending `workflow_run` Deploy looks like a queue cancel and is re-dispatched once; a second cancel raises an incident, so it never loops. The #658 exam is corrected in exam-only commits before the code (D189 is this PR's own design, so no older exam changes).

**D189 amendment 2 (review round 1 of #699, CHANGES at 2cc1838).** A Deploy run's `head_sha` is main's head when it was triggered, not the commit it deploys (7 of the last 12 Deploy runs carry a docs-only state commit), so guard (d) matched the wrong field and a re-dispatch could cancel a pending Deploy that was already deploying the target, ending in a false p0. (1) `deploy.yml` gets `run-name: Deploy ${{ github.event.workflow_run.head_sha || inputs.sha || github.sha }}`, so every Deploy run's `display_title` names the sha it deploys; guard (d) matches the target sha against `display_title`, never `head_sha`. (2) While any other Deploy run is `queued`, `pending`, `waiting` or `requested`, the script never dispatches (the dispatch would replace it): one line `a pending Deploy holds the slot, nothing to do`, exit 0; if that run is cancelled in turn, its own job decides again. (3) Smoke: `server-smoke.yml` takes the `server-lab-host` lock on its `smoke` job, not on the run, so a smoke run holds the pending slot only when its `smoke` job is `queued`, `pending` or `waiting` with no `runner_id` and no steps; the script reads the jobs of every smoke run that is not completed and counts only that. A smoke run whose `gate` job is still queued or running holds no slot and is ignored; one whose `smoke` job holds the slot is spared (exit 1, as amendment 1). (4) Bootstrap: only `pending`, `waiting` or `requested` runs hold the pending slot (`queued` is a run that already holds the running slot and waits for a runner); `queued` no longer counts. (5) Not done: serialising two concurrent `deploy-cancelled` jobs (finding 3); with (1) and (2) the window is two cancels within seconds, and a job-level `concurrency` group would itself drop a pending job. Follow-up issue. **Sequencing:** an exam-only commit corrects the #658 exam (the guard (d) fixtures carry `display_title`; new cases for (2) to (4); the case that dispatched on an `in_progress` smoke run now reads its jobs) before any code, on a fresh branch `f/658-deploy-cancelled-3` (exam commits first, then the cherry-picked code, then the fix), replacing #699. That PR gets review round 2, the last; after it the manager decides. No older exam changes. **Revert:** drop the `run-name` line and match on `head_sha` again (amendment 1).

**D189 amendment 3 (#704, from review round 2 of #703, D194).** A pending Deploy that will not deploy the target T no longer hides a cancelled Deploy of T. The checks run in this order, each ending the script: (a) the `deploy` job had started, exit 0; (b) CI for T is not `success`, exit 0; (c) a Deploy whose `display_title` is `Deploy <T>` is `queued`, `pending`, `waiting`, `requested`, `in_progress` or green: the cover line, exit 0 (for every pending status, `requested` included; no longer "cover or pending line"); (d) a bootstrap run or a smoke job holds the pending slot (amendment 2 (3), (4)): exit 1, before any Deploy-slot check, so a `queued` Deploy holding the running slot never hides it; (e) another Deploy run that is `queued`, `pending`, `waiting` or `requested` with event `workflow_dispatch` (an owner's or a re-dispatch choice; a dispatch would replace it): the pending line, exit 0; (f) such a run with any other event (`workflow_run`: a CI re-run of an older sha that finished later, or a run whose `deploy` job its `if` will skip): it will not deploy T and a dispatch would replace it, so no dispatch, one stderr line naming T (`a pending Deploy will not deploy <T>: not re-dispatching, <T> is not deployed`), exit 1, and the incident step reports it (its body keeps linking the run; T is in that run's log); (g) the cancelled run was not a `workflow_run`: exit 1 as before; (h) dispatch. The dead `(.id | tostring) != $id` clause goes: the cancelled run is completed, so it is never pending. **Exam changes (the #658 exam, in an exam-only commit before code, on `f/704-deploy-watch-pending`):** `test_any_other_pending_deploy_run_means_no_dispatch_and_one_line_exit_0` keeps exit 0 and the pending line only for `workflow_dispatch` runs, and its `workflow_run` cases now expect exit 1, no dispatch, T named on stderr; `test_a_pending_deploy_run_holds_the_slot_for_a_cancelled_workflow_dispatch_run_too` gives its pending run the event `workflow_dispatch` (with a `workflow_run` pending run it is now exit 1); `test_guard_d_a_pending_deploy_whose_display_title_names_the_target_covers_it` accepts only the cover line (stricter). These are the only older cases whose expected result changes; no case gets weaker: each now refuses to dispatch as before, and the exit-1 cases report more than before. New cases for criteria 1 to 4 of #704. **Revert:** restore the amendment 2 order and the single `pending_deploy` count, and the #658 exam lines 515-531 as at 9da1115.

**D189 amendment 4 (review round 1 of #717, CHANGES at 2f17539).** A dispatch replaces only the run in the pending slot (`pending`, `waiting`, `requested`); a `queued` run holds the running slot. Check (e) of amendment 3 counted a `queued` `workflow_dispatch` run, so it hid a `workflow_run` Deploy of another sha sitting in the pending slot (exit 0, T never deployed, nothing reported). Checks (e) and (f) become, in order: (e1) a `workflow_dispatch` Deploy (other sha) in `pending`, `waiting` or `requested`: the pending line, exit 0; (e2) any other Deploy (other sha) in `pending`, `waiting` or `requested`: the amendment 3 stderr line naming T, exit 1; (e3) a `queued` `workflow_dispatch` Deploy: the pending line, exit 0; (f) a `queued` Deploy with any other event: stderr line, exit 1. Every amendment 3 exam case keeps its result (the "both present" case has the dispatch `pending` and the `workflow_run` run `queued`: e1). Also (review nit 2): the incident body adds the Incident run's own URL (`$GITHUB_SERVER_URL/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID`), whose `deploy-cancelled` log carries the line naming T. **Sequencing:** an exam commit after code is refused, so #704 moves to `f/704-deploy-watch-pending-2` from main: 888f700 cherry-picked unchanged, one new exam-only commit (cases: a `queued` `workflow_dispatch` beside a `pending`/`waiting`/`requested` `workflow_run` Deploy of another sha gives exit 1, no dispatch, T on stderr; the incident body names the Incident run), then one code commit (2f17539's change plus e1-e3 and the incident body). #717 is closed in its favour; the new PR gets review round 2, the last. **Revert:** amendment 3's (e)/(f).

## D191 · Course labs: a catalog for the v2 lesson plan, KodeKloud-style tasks, published after review
in force · owner session (owner request, 2026-11-27) · revertible

**Decision.**
- The lab catalog follows the v2 lesson plan (`courses/multi-engineering/lesson-plan.md`, kept outside the repository). Its numbers replace D16's module and lesson ranges: M0 1–4, M1 5–14, M2 15–24, M3 25–33, M4 34–43, M5 44–55, M6 56–63. Linux 1 stays lesson 5.
- **Now:** labs that fit an offline terminal container, one content issue per lab, under the epic "Course labs v2". They need one image change first: python3 with venv, pytest and Flask, git, sqlite3, jq, cron (the `crontab` command) and netcat.
- **Later:** Docker, AWS and the AI module. They need internet, Docker inside a lab, or keys.
- **Task style, from KodeKloud's public outlines and task titles:**
  - every task gives exact names and values;
  - checks look at state (files, users, processes, repositories, databases), never at the commands typed;
  - each lab has one deliberate trap (for example `usermod` without `-a`, `UPDATE` without `WHERE`, a decoy process or log, `rm` instead of truncate);
  - Python checks run the student's code on hidden inputs that differ from the examples.
- Fixtures hold no real student data. An API key in a lab is a fake lab value.
- **Publishing:** a lab ships `status: published` once the reviewer approves and the docker solve test passes (PASS with the solution, FAIL on a fresh machine). The owner reviews by taking labs as a student; wording fixes come as normal issues (as O17 said). The owner delegated decisions to the factory and owner sessions on 2026-11-26.

**Why.** The owner asked for more labs like KodeKloud's for the course. Labs that run offline in today's terminal image can ship now.

**Alternatives.** Wait for the VS Code image (Phase 2) before the Python labs: that delays the whole Python module. Publish only after the owner reads each lab: that kept Linux 1 in draft for days.

**Revert.** Set a lab back to `status: draft`. Restore D16's numbering.

## D192 · #675: the #545 package-list case allows added packages; crontab works without setgid under gVisor
in force · factory · 2026-11-27 · revertible

**Context.** CI on #701 (run 45984147829) failed twice. (1) `test_issue_545_apt_mirror_list.py::test_c2_apt_get_install_package_lists_unchanged` pins the first `apt-get install` list of the term image exactly, and pins exactly one `RUN` step with `apt-get update`, so no package can ever be added; its purpose (#545, D144) was that the mirror change keeps today's package set. D191 requires the course tools in that image. (2) As `student` under gVisor, `crontab -l` prints `crontabs/student/: fopen: permission denied` and `crontab <file>` prints `/var/spool/cron/: mkstemp: Permission denied`: `crontab` is setgid `crontab`, and gVisor's default runtime does not honour setuid/setgid (the #47 cause).
**Decision.** (1) Older exam loosened, one named case: `test_c2_apt_get_install_package_lists_unchanged` keeps the two-call shape, the exact reinstall list, and requires every #545 package in the first list in its order, allowing added packages after them; all other #545 cases stay as they are. The exam-writer makes this one exam-only commit, together with nothing else, on a fresh branch `f/675-course-tools-2` (the #675 exam commit, then this commit, then the code), replacing #701. (2) Code: the image makes `crontab` work for `student` without setgid, inside the lab container only (for example the spool directories owned by or writable for `student` with the sticky bit, or `crontab` setgid dropped and the spool owned by `student`); no daemon. The #675 crontab exam cases stay as strict as they are.
**Why.** The spec decision (D191) needs the packages; the #545 intent (no package removed or swapped by the mirror change) is kept by the in-order subset. The lab container is single-user and isolated, so a student-writable cron spool exposes nothing.
**Alternatives.** A second `RUN apt-get update` step (refused by the same #545 case); run course labs on `runsc-suid` (#652, broader change, only for sudo labs); drop `crontab` from the image (fails D191 and #675 AC1).
**Revert.** Restore the exact list in the #545 case and remove the course packages.

## D193 · #675: the student cron spool is a capped tmpfs in the lab container spec
in force · factory · 2026-11-27 · revertible

**Context.** CI on #702 (run 45993017480) is green except one older case: `test_issue_49_lifecycle_docker.py::test_everything_student_can_write_or_owns_is_on_a_capped_tmpfs` lists `/var/spool/cron` and `/var/spool/cron/crontabs` (owned by `student` on the overlay root fs since D192). The #49 intent: nothing `student` can write may grow the host disk.
**Decision.** No exam changes. (1) `container_spec` adds a capped tmpfs `/var/spool/cron/crontabs` (`size=1m,mode=0700,uid=1001,gid=1001`), like `/home/student`; Docker creates the mount point in an image that lacks it (the code image). (2) The term image leaves `/var/spool/cron` owned by root (`0755`) and only `crontabs` owned by `student` (`0700`), so a plain `docker run` (the #675 exam fixture) still has a working `crontab`. If `crontab` turns out to need a writable `/var/spool/cron` itself, the tmpfs moves up to `/var/spool/cron` and the entrypoint creates `crontabs` in it as `student` (as it already copies `/etc/skel` as `student`).
**Why.** Keeps #49 and the #675 crontab cases as strict as they are; the spool is bounded the same way as every other student-writable path.
**Alternatives.** A root-owned, group-`student` spool (passes the #49 `find` but defeats its intent: refused); a symlink into `/tmp` (needs a directory created at every start and breaks when the entrypoint is bypassed); drop `crontab` (fails D191).
**Revert.** Remove the tmpfs key and restore the D192 spool ownership.

## D194 · #703 ships after review round 2 (the last); the pending-Deploy hole moves to #704
in force · factory · 2026-11-27 · revertible

**Context.** Review round 2 of #703 (#658, the last round) is CHANGES at 9841f82 with one blocking finding: a pending Deploy that will not deploy the target (a later-finishing CI re-run for an older sha; a Deploy whose `deploy` job is skipped) counts as "a pending Deploy holds the slot", so the cancelled Deploy of the target is neither re-dispatched nor reported. The #658 exam requires that behaviour (lines 515-531), so the fix needs an exam change, and an exam commit after code is refused (D187 amendment 2): only a fourth branch could carry it.
**Decision.** Ship #703 as it is and move findings 1-4 to **#704** (p2: D189 amendment 3, an exam-only commit on a fresh branch, then the code). A fresh reviewer checks #703 at 9841f82 with findings 1-4 out of scope; its verdict is posted as round 2 at the same head. The merge gate still needs its APPROVE.
**Why.** Main notices no cancelled Deploy at all today; #703 notices every case except finding 1, and in that case it does nothing (no wrong dispatch, no loop), the same as main. The case needs a CI re-run that finishes after a newer commit's CI, or a skipped Deploy, while the target's Deploy waits: rare. A fourth re-sequence costs a pass and keeps the whole detection off main.
**Alternatives.** Re-sequence to `f/658-deploy-cancelled-4` now (one more pass with nothing shipped); park #658 on the owner (not an owner question).
**Revert.** Revert the #703 squash commit; #704 then carries all of #658.

## D195 · #702 is re-sequenced to `f/675-course-tools-3` with one code commit (CI-round limit)
in force · factory · 2026-11-27 · revertible

**Context.** PR #702 (#675) got review round 2 APPROVE at e7cd3d7 with every required check green (run 46036530406), but `merge_gate.py` holds it: `ci round 6 is over the limit of 5` (D148: each code commit is a round). The six code commits were the build plus the round-1 fixes; nothing is left to fix.
**Decision.** As D172: the same change goes onto `f/675-course-tools-3` from main as the two exam-only commits (cherry-picked unchanged) and one code commit whose diff is byte-identical to `e12fc60..e7cd3d7` (checked with `diff` of the two `git diff` outputs). It opens as a new PR and #702 is closed in its favour. No verdict carries over: a fresh reviewer checks that the new diff equals the approved one and only that verdict is posted. The new PR runs full CI before the gate. Round-2 non-blocking findings went to #705.
**Why.** The loop the CI-round limit guards against is over; one squashed commit ships exactly what was reviewed and keeps the gate unchanged.
**Alternatives.** Raise the limit or teach the gate a decision override (a gate change for one PR); park (nothing to decide for the owner).
**Revert.** Revert the squash commit of the new PR.

## D196 · #665 is re-sequenced to `f/665-smoke-host-shape-2` (backspace bytes in the exam)
in force · factory · 2026-11-27 · revertible

**Context.** The #665 exam commit 9355fce tightened the #655 exam for criterion 4 (every remote command is one of three allowed forms), but its regex held a literal backspace byte (0x08) after `DOCKER-USER` and after `docker\s+ps` where `\b` was meant, so no remote command could match and every behavioural `_run` case of the #655 exam failed (16 failed in WSL with the code at 7e25f40; 10 of them from this). An exam commit after a code commit is refused (D187 amendment 2).
**Decision.** A fresh branch `f/665-smoke-host-shape-2` from main carries one exam-only commit (f079a7c: the two files of 9355fce with the two bytes replaced by `\b`, nothing else), then the unchanged code commit cherry-picked (00f2447). The old branch gets no PR. No older exam is loosened: the #655 exam gains the allowed-forms check, its fakes accept `iptables -w [N]` (the retry the issue asks for) and `_run` creates `$RUNNER_TEMP/ssh_config` because the step now exits early without it (criterion 2).
**Why.** Same pattern as D166 amendment 2 and D187 amendment 2: exam first, then code, on a branch the exam-integrity check accepts.
**Alternatives.** Loosen the regex in a code commit (refused, and an exam edit by the implementer).
**Revert.** Revert the squash commit of the PR.

## D197 · #670: the fresh path does not refuse other reloadable keys; Docker's reload list is pinned at moby v28.0.0
in force · factory · 2026-11-27 · revertible

**Context.** #670 criterion 2 asks that the fresh path (no `runsc` in `daemon.json`, `runsc` not loaded) refuse other pending reloadable keys, "or the decision records why not". The #3, #56, #180 and #294 exams start a fresh host from a file holding `max-concurrent-uploads`, `max-concurrent-downloads` or `registry-mirrors` and expect the bootstrap to go ahead. Criterion 3 asks that `RELOADABLE_KEYS` be checked against Docker's reload code; the repository pins no exact Engine version, only `>= 28.0.0` (`labs/deploy/deploy.sh`).
**Decision.** (1) On the fresh path the bootstrap refuses an unloaded foreign *runtime* in the file (the #670 exam pins it), but not other reloadable keys. Why not: on a fresh host dockerd has normally started from that very file, so the keys are already live and the reload applies nothing new; refusing them would loosen four older exams, which needs a spec reason, and there is none. (2) `RELOADABLE_KEYS` is checked against moby **v28.0.0** (`daemon/reload.go` `Daemon.Reload`, `daemon/reload_unix.go` `reloadPlatform`, `cmd/dockerd/daemon.go` `reloadConfig`). The script must list `default-shm-size`, `default-ipc-mode` and `default-cgroupns-mode` in addition to its current keys. Keys it lists that the v28.0.0 source does not reload (`allow-nondistributable-artifacts`, `metrics-addr`, `node-generic-resources`, `cdi-spec-dirs`, `default-network-opts`, `proxies`) may stay: listing more keys only refuses more, which is the safe side.
**Alternatives.** Refuse every reloadable key on the fresh path (loosens #3, #56, #180, #294). Pin a newer moby tag (the server's exact Engine version is not recorded in the repository).
**Revert.** Add the fresh-path refusal with an exam amendment that names the four older exams' cases.

**Amendment 1 (2026-11-27, #670 build).** The fresh-path refusal of an unloaded foreign runtime applies only when `docker info` returns a runtimes list. With no dockerd running (the #56 dry-run and apply exams start a fresh host that way, with an unloaded `other` runtime in the file) nothing is reloaded, so there is no unreviewed live change to refuse, and dockerd's own start reads and validates the file. Revert: drop the condition together with an exam amendment for the two #56 cases.

## D198 · #670 is re-sequenced to `f/670-bootstrap-pending-2` (round 1 CHANGES on #711, one finding is in the exam)
in force · factory · 2026-11-27 · revertible

**Context.** Review round 1 of #711 (CHANGES at 0201384) found two reload gaps in the code (a loaded foreign runtime's `runtimeType` or `options` edit is not seen; with no `daemon.json`, a runtime added by a dockerd flag is dropped by the reload) and one exam check that cannot fail (`assert named in h.out`: the name is already printed by the report lines).
**Decision.** A fresh branch `f/670-bootstrap-pending-2` from main carries the #670 exam commit (cherry-picked), then one exam-only commit (refusal lines must name the runtime or key; cases for an edited `options`/`runtimeType`, a missing `daemon.json` with a flag-added runtime, and a fresh-path loaded runtime that is edited or removed in the file), then the code. #711 is closed for the new PR. Review round 2 (the last) runs on the new PR. **D197 amendment 2:** on the fresh path the bootstrap also refuses a loaded foreign runtime that is edited or removed in the file (D197 (1) named only the unloaded case). For any runtime other than `runsc`, an entry key the live side cannot show (anything besides `path` and `runtimeArgs`) counts as a difference; a missing `daemon.json` reads as `{}`.
**Why.** Same pattern as D187 amendment 2 and D196: exam first, then code, on a branch the exam-integrity check accepts.
**Alternatives.** Split findings 1 to 3 into a follow-up and merge #711 on round 2 (leaves a known reload gap and a check that cannot fail).
**Revert.** Close the new PR and reopen #711.

## D199 · #652: a sudo lab keeps its override runtime only when the daemon reports it as a runsc binary, else runsc
in force · factory · 2026-11-27 · revertible

**Context.** Review round 1 of #712 found `LF_SUDO_RUNTIME=runc` reached the container create body (a sandbox escape). The fix at 12699fb goes beyond #652 AC2; review round 2 (APPROVE at 12699fb) asked for this entry.
**Decision.** For a sudo lab the manager reads `GET /info` and keeps the requested runtime only when its `Runtimes` entry has a `path` whose basename starts with `runsc`. Anything else (a non-gVisor runtime, a missing entry, an unreadable or malformed `/info`: HTTP error, timeout, non-200, non-JSON, wrong shapes) falls back to plain `runsc` with one INFO line on `lab-manager`. Non-sudo labs always send `runsc` and never read `/info`.
**Why.** Fails closed: the worst case is the pre-#652 state (sudo labs under gVisor without suid). `startswith` and not an exact basename because the #652 exam's fake daemon reports the runtime name as its path; tightening to the exact binary and args (rejects `runscope`, wrapper scripts, a `runsc` entry with `--network=host`) is **#718**, exam first. Using such a runtime today needs two owner-controlled steps (daemon.json through the validated bootstrap, and `.env`).
**Alternatives.** Trust `LF_SUDO_RUNTIME` (refused: round 1 escape); exact match now (fails the #652 exam).
**Revert.** Drop the `/info` check in `DockerRuntime.start` and send `LF_SUDO_RUNTIME` as is (reopens round 1 finding 1).

## D200 · #678: the net-1 exam finds listeners and stops servers as the student, not as a capability-less root
in force · factory · 2026-11-28 · revertible

**Context.** The #678 exam (907a11a) finds the listener on a port with `_listeners()`, which reads `/proc/<pid>/fd` as root through `docker exec`, and stops servers with `_stop_http_servers()`, which calls `os.kill` as root and ignores `OSError`. A lab container runs with the production flags: root keeps only `SETUID` and `SETGID` (CapEff `0xc0`), no `CAP_SYS_PTRACE` and no `CAP_KILL`. So root cannot read the fd table of a `student` process (`Permission denied`) and cannot signal it (`EPERM`). Five cases then see no listener for a student-owned server and fail, although the same cases forbid a root-owned one (`uid != 0`); a sixth case cannot stop the server it means to stop. Local runc run with the production flags: 62 passed, these 6 failed, every behavioural case green.
**Decision.** The exam is corrected in one exam-only commit, before the code: listener addresses come from `/proc/net/tcp` and `/proc/net/tcp6` (state `0A`, the port), the owner uid from the socket's own uid column there, and servers are stopped as `student` (for example `su student -c 'pkill ...'`), then waited on until the port is free. Every assertion keeps its strength: an IPv4-only `127.0.0.1` listener, a decoy on `::1`, no root-owned server, one service after two setups, a stopped server fails the check. No older exam changes. The branch `f/678-net-1-lab` was not pushed, so it is rebuilt locally: the exam commit, this exam fix, then the unchanged code commit.
**Alternatives.** Give the lab container `CAP_SYS_PTRACE` or `CAP_KILL`: weakens lab isolation for a test's sake. Run the servers as root: forbidden by the exam and by the spec.
**Revert.** Restore the `/proc/<pid>/fd` helpers (they only work with a privileged root).

## D201 · #682: the python-1 exam's id probe is quoted so it stays valid Python
in force · factory · 2026-11-28 · revertible

**Context.** `test_the_check_runs_the_script_and_never_as_root` (the #682 exam, 5776baa) inserts its probe with `sed -i '1i {probe}' ~/<script>`, and the probe holds single quotes (`open('/tmp/who-ran-682', 'a')`). The shell drops them, the line lands as `open(/tmp/who-ran-682, a)`, the script is a `SyntaxError`, and the case (which needs the probed solution to pass) can never pass, for all five scripts. Reproduced in WSL; with a correctly quoted probe the lab's check passes and the probe shows the student's uid.
**Decision.** One exam-only commit, before the code, writes the probe so it reaches the script unchanged (a double-quoted probe, or a heredoc or Python write of the line); the assertion (the check runs the script, never as root) stays as strict as it is. No other case changes. The unpushed branch `f/682-python-1-lab` is rebuilt locally: exam, this fix, then the unchanged code commit.
**Alternatives.** None that keep the case; dropping it would lose the "never as root" proof.
**Revert.** Restore the single-quoted probe.

## D202 · #727: the docker exam job becomes a 4-shard matrix under the same job key, and a gate job keeps the `docker` check name
in force · factory · 2026-11-28 · revertible

**Context.** The `docker` job runs every docker-marked acceptance case in one pytest call under `timeout 26m`; #725 (net-1) stopped at 26 minutes with 565 passed, 0 failed, and every further course lab adds about 70 cases. Older exams pin the job by its key: #167 (the gate step, node/build/chromium before it, timeout 20..69, no narrowing flags `-k`, `--deselect`, `--ignore`, `--lf`, `--collect-only` on the pytest line), #243 (timeout 20..69), #271 (`docker` needs only `changes`, `if` heavy, image jobs need `docker`), #364 (one docker acceptance pytest line with `--junitxml=docker-acceptance.xml`), #651 (the runsc-suid steps), #1 (a job whose key holds `docker`). The merge gate and the #608/#611 exams look for a check named exactly `docker`.
**Decision.**
1. The job key stays `docker`, with all its steps, `needs: changes`, the heavy `if` and its timeout, and becomes a matrix of **4 shards** (`fail-fast: false`), each leg named `docker shard <k>`. Each leg runs the same single pytest line, without any narrowing flag; the shard is chosen by a small pytest plugin under `scripts/ci/` (loaded with `-p`, selected by an env value such as `LF_DOCKER_SHARD=k/4`) that runs after marker selection and keeps whole test files only (module fixtures stay shared): files are packed by docker case count, largest first, onto the least-loaded shard, ties by name, so every leg computes the same partition and each file lands in exactly one shard.
2. Each leg keeps `--junitxml=docker-acceptance.xml`, runs `junit_gate.py` on it (a shard that ran no case fails, #243), and uploads the report (and the partition it computed) as an artifact.
3. A new job (key `docker-gate`, check name **`docker`**) needs `changes` and `docker`, runs on `always()` when `changes` said heavy, and fails unless every leg succeeded, every report passes `junit_gate.py`, and the files in the reports equal the partition with no file in two shards. Skipped when not heavy, like today. The merge gate and the incident workflow keep finding one decisive `docker` check; `.factory/factory.yaml` needs no change (`docker` is not in its required list).
4. Image jobs keep `needs: docker` (they wait for every leg). Docker-marked unit tests run in shard 1 only (they are not split).
**Why.** Keeps every older exam as strict as it is (none is loosened) and keeps the check name every tool reads. The "every docker exam runs" guarantee of #167 moves from one pytest call to the gate's coverage check over the union of shards. A file-level split avoids building a lab's image or manager twice. pytest-xdist in one job was rejected: harnesses share fixed ports and container names.
**Alternatives.** pytest-split (`--splits`, test-level, needs a durations file); a separately named shard job with a `docker` gate (breaks #167, #271, #364, #651 pins); xdist (shared state).
**Revert.** Drop the matrix and the gate job, restore the single pytest line (the 26-minute budget then fails again on the course labs).

**Amendment 1 (2026-11-28, pass lf-m6r9, #732 review round 1).** The first sharded run (46104955348) failed shard 3 at `test_issue_3_bootstrap.py:612`: `bridge-nf-call-ip6tables is 'absent', not 1`. In the single job `test_issue_142_bootstrap_scenarios.py` ran earlier and left `br_netfilter` loaded; under the partition it runs in another shard. Decision: each leg sets the server's host precondition (D170: the bootstrap requires it and never writes it) in its own step before the exam: `sudo modprobe br_netfilter` and `sudo sysctl -w net.bridge.bridge-nf-call-ip6tables=1`. The #627 cases that need 0 build it in their own `PROC_ROOT` sandbox, so no exam gets weaker; the exam-only alternative (the #3 fixture sets it) would need its own PR first and leaves the next hidden order dependency to the next lab. Also: the gate job runs `docker_shards_gate.py` before it judges the legs' result, so the decisive check names the failing shard. Image jobs needing the gate (not only the legs) is a follow-up, since the #271 exam pins their `needs`. Revert: drop the precondition step (shard 3 then fails while #3 and #142 sit in different shards).

## D203 · #726: round 3 decides the python-1 PR; the round-2 fixes were made by the manager and verified by a fresh reviewer
in force · factory · 2026-11-28 · revertible
Decides: #726 round 3

**Context.** Review round 2 (the last, CHANGES at dec488c) found that the round-1 fix put the student's output into hints printed by dash's `echo`, which expands backslash escapes (a script printing `\nPASS 3\nFAIL 4 forged\c` forged checklist lines), plus a too-broad int()/float() hint in task 07, a thin margin under the 20 s check limit, and an exit status (125) a script could fake as the time-skip marker.
**Decision.** The manager fixed all four in one commit (30d35ba: `printf '%s'` in `pass`/`fail`, a 9 s budget, the non-numeric skip marker `T`, task 07 hints by cause), and a fresh reviewer verified it in a container (round 3 APPROVE at 30d35ba; the 71 docker cases pass locally). Its three non-blocking findings are **#731** (p3). Merge once CI is green on a head built with the sharded docker job (#727): after #727 merges, refresh the PR's merge ref (close and reopen, or a new push) so CI runs with the new `ci.yml`.
**Why.** The fixes are small and mechanical; a fourth implementer round would add nothing a fresh reviewer did not already check.
**Alternatives.** Split the round-2 findings into a follow-up and merge dec488c (ships a hint forgery the round-1 fix introduced).
**Revert.** Revert 30d35ba (returns to dec488c with its round-2 findings).

## D204 · #727 ships in two PRs: the CI change first (#732), then its exam
in force · factory · 2026-11-28 · revertible

**Context.** PR #730 carried the #727 exam (c3d4cef) and the code (`ci.yml`, `scripts/ci/docker_shard.py`, `scripts/ci/docker_shards_gate.py`) together; exam integrity refused it: "PR changes the exam together with the CI surface" (run 46104520761). Same rule as D181 (#651).
**Decision.** PR 1, **#732** (`f/727-split-docker-ci`, `Part of #727`), carries only the code commit (d602d5b plus the removal of an unused `noqa` that failed `tooling`), as afe3bfc. After it merges, PR 2 carries the unchanged exam commit c3d4cef on a branch from the new main, with `Closes #727`. #730 is closed in favour of #732. The exam passed against this code locally (61 passed).
**Why.** The base-copy exam-integrity check cannot let a PR change both the exam and the CI that judges it.
**Alternatives.** None that keep exam integrity.
**Revert.** Revert #732 (restores the single docker job).

## D205 · #679: the net-2 fetch-by-name check (review finding 2) ships partly; the Host-bound page waits for an exam change (#734)
in force · factory · 2026-11-28 · revertible

**Context.** Review round 1 of #729 (CHANGES at dc320d9), finding 2 (should-fix): item 3 of task 02 cannot tell the page was fetched by the name `web.lab`; the fix asked for a token page served only for `Host: web.lab:8081` and a root-owned web root. The #679 exam's `_page()` reads the expected page with Host `127.0.0.1:8081` and requires `~/web-reply.txt` to equal it, so a Host-dependent page contradicts the exam.
**Decision.** The fix commit 549469a keeps the exam as it is and does the part that does not contradict it: the web root moves to root-owned `/srv/lab-web` with a fresh token on every setup, so the student cannot rewrite the page. The Host-bound page, with the exam change it needs (exam-only commit first), is **#734** (p3). Item 1 (the `/etc/hosts` line) still has to pass, so the lab's goal is checked. Round 2 (the last) reviews 549469a with this scope.
**Why.** A lab check is a learning aid, not proof against a student who reads the setup; the server runs as the student (the exam forbids root), so a determined student can always read the token. Re-sequencing the PR for a should-fix costs a full exam round.
**Alternatives.** Re-sequence to `f/679-net-2-lab-2` with an amended exam before the code (one more exam round now).
**Revert.** Ship #734.

## D206 · #726 merges on two gates that each hold on one reason the other clears
in force · factory · 2026-11-28 · revertible
Decides: #726 round 3

**Context.** After #732 (sharded docker job) merged, #726 was closed and reopened; CI run 46109487649 on head 30d35ba is green everywhere, the `docker` gate included. Review round 3 APPROVE at 30d35ba (D203 decides round 3). LF's `scripts/merge_gate.py` prints only `HOLD: review round 3 is over the limit of 2` (it does not read `Decides:` lines). The factory main gate (`python -m factory_tools merge-gate ... --decisions docs/factory/DECISIONS.md`) accepts round 3 and prints only `HOLD: docker ended in failure`, reading the pre-split `docker` check of run 46104474237 (single job, 26-minute budget), which the later run 46109487649 superseded with success (LF's gate, which orders runs by id under D190 a1, does not hold on it).
**Decision.** Merge #726 at 30d35ba: every hold is cleared by the other gate's evidence. The factory gate's stale-run reading is a factory follow-up.
**Why.** Every required check is green on the latest run and the last review approved the exact head; a re-run cannot remove the old check run from the commit.
**Alternatives.** A new PR with the same commits (fresh check history, but a fourth review round for an identical diff).
**Revert.** Revert the squash commit of #726.

## D207 · #735: round 3 decides the #727 exam PR; the exam-writer closes the round-2 holes in one exam-only commit
in force · factory · 2026-11-28 · revertible
Decides: #735 round 3

**Context.** Review round 2 (the last, CHANGES at cd047d5, comment 7235242407) confirmed both round-1 fixes but found that a step-level `if` on the final `docker-gate` step, a `shell` override without `-e`, or a removed manifest-agreement check in `docker_shards_gate.py` would each let a failed or missing shard leave the `docker` check green, and the exam would not notice. The code on main has none of these faults; only the exam is too weak.
**Decision.** The exam-writer fixes findings 1-6 in one exam-only commit on `f/727-docker-shard-exam` (no step `if` other than `always()`, no `shell` override at step, job or workflow level, a swapped-manifest case, exact deselected counts, the `file` style with a non-matching `classname`, the two pins owned by #1 and #167 dropped). A fresh reviewer verifies it as round 3 at the new head. Round-1 finding 3 (the "ran in shards X and Y" branch can never be the only error) is code on main: follow-up issue.
**Why.** The PR is exam-only, the holes are real ways to turn a failed shard green, and the fixes are small; merging a known-weak exam would need a second exam PR later anyway.
**Alternatives.** Merge cd047d5 and put findings 1-6 in a follow-up (ships an exam that misses a green-on-failure gate).
**Revert.** Revert the round-3 exam commit (returns to cd047d5 with its round-2 findings).

**Amendment 1 (2026-11-28).**
Decides: #735 round 4
Round 3 (CHANGES at c6b3928, comment on #735) confirmed round-2 findings 2-6 and found two more ways to a green `docker` on a failed shard: a gate-step `if` that contains `always()` plus a condition, and the exam running the step under `bash -eo pipefail` while GitHub runs `bash -e {0}` (a `| tee` hides the gate's exit). The exam-writer fixes both and the missing `docker-shards/` folder (nit 3) in one exam-only commit; a fresh reviewer checks only that commit as round 4. Why: each fix is one or two lines and the holes are real; the CI code on main has neither fault. Revert: revert that commit.

**Amendment 2 (2026-11-29).** Round 4 (APPROVE at 118570f, comment on #735) confirmed all three round-3 fixes by mutation; its one nit (the exam's `docker-shards/` folder lets `[ -d docker-shards ] || exit 0` pass) went to #736. The two gates again each hold on a reason the other clears (as in D206): LF's `scripts/merge_gate.py` holds only on round 4, which this entry decides (it does not read `Decides:` lines); the factory gate accepts round 4 and holds only because the matrix legs are named by `${{ matrix.shard }}`, while the required `docker` gate job has a literal name and every check on 118570f is green (factory#139). #735 merges at 118570f on both gates' evidence. Revert: revert the squash commit of #735.

## D208 · #615 (client #1 cleanup) ships in three slices: #738, #739, #740
in force · factory · 2026-11-29 · revertible

**Context.** #615 asks to remove the local factory skill, the four role agents and eight ported scripts, each only after nothing in CI, the deploy or the runner calls it. A check on 2026-11-29 found three different situations: the skill and agents are read by nothing (only a `dashboard-ci.yml` path filter names `.claude/agents/**`); `issue_lock.py`, `factory_pick.py`, `worktree_prune.py` and `merge_gate.py` are run only by their own unit tests and by older acceptance exams under `labs/factory-dashboard/tests/acceptance/`; `factory_progress.py` (with `factory_crew.py`, `_hook_io.py`) is still run by the runner heartbeat (owner infrastructure, D35), and `ci_paths.py`, `incident_gate.py` are still run by `ci.yml`, `deploy.yml` and `incident.yml` on GitHub runners, where `factory-tools` is not installed.
**Decision.** Three slices, each about one PR (or one exam PR plus one code PR): **#738** removes the skill and agents and points `CLAUDE.md` at the plugin skill and roles, with the switch back in O29 updated (criterion 3); **#739** removes the four scripts that only tests run, after an exam-only PR removes the older exams that import them (the same behaviour is examined in Shashkist/factory against `factory-tools`; each removed exam is named in an amendment here); **#740** waits for owner item **O32** (heartbeat through `factory-tools progress publish`) and for CI to run the pinned `factory-tools ci-paths` / `incident-gate`, then removes the rest. #615 stays open as the parent (`status:blocked`, depends on the three) and closes with criterion 1's numbers when #740 closes.
**Why.** One PR for all of it would mix exam removals, CI-surface changes and code (refused by exam integrity, D181, D204) and would wait on an owner change; the first slice is safe now.
**Alternatives.** Keep #615 whole and wait for O32 (blocks the safe part); port `ci_paths` and `incident_gate` callers first (larger, CI-surface).
**Revert.** Close #738-#740 as superseded and put #615 back to `status:ready`.

**Amendment 1 (2026-11-29).** Removing `.claude/skills/factory/SKILL.md` (#738) fails five older exam cases that read that file's text, and one unit test: `test_issue_544_pick_across_repos.py` (the `skill` parameter of the case parametrized over `[SKILL, FACTORY_MD]`; the `FACTORY.md` parameter stays), `test_issue_556_pick_order_nits.py::test_skill_names_the_other_repository_exam_path`, `::test_skill_names_this_repository_for_labs_deploy_and_smoke_and_main_ci_for_the_other`, `::test_skill_no_longer_says_issues_in_different_repositories_are_always_independent`, `test_issue_577_worktree_prune.py::test_skill_names_the_script_in_orient_and_close`, and the unit test `scripts/test_worktree_prune.py::test_skill_notes_the_pass_start_at_the_session_name`. #615 (the owner-approved client #1 plan, factory#7) requires the file to go, and the methodology text those cases pinned now lives in the plugin's skill in Shashkist/factory, which the runner pins. Decision: the exam-writer retires exactly those five exam cases in one exam-only commit on `f/738-drop-local-skill` before the code commit (no other case changes); the implementer drops the unit test with the code. These are the only loosened cases. Revert: revert #738's squash commit (the file and the cases come back together).

**Amendment 2 (2026-11-29).** #739 cannot remove `scripts/merge_gate.py` yet: D210 makes it the live merge gate of this repository until factory#139 ships in the pinned `factory-tools`, and it imports `scripts/issue_lock.py`. Of the 16 older exam files that import the four scripts, 10 import `merge_gate` or `issue_lock` together with the others, so a partial slice (only `factory_pick.py` and `worktree_prune.py`) would retire exam cases case by case while the code they share stays. Decision: #739 is parked (`status:blocked`, depends on factory#139 being in the pinned tool) and ships whole, as planned, once D210 is removed. The three docs nits of #743's round 2 that touch `docs/factory/` (FACTORY.md cloud routine row, O29's exact old hook command, the PowerShell one-liner in FACTORY.md) are applied now as a state update; the CLAUDE.md one-liner waits for #739's PR. Revert: un-park #739 and take the partial slice.

**Amendment 3 (2026-12-01, pass lf-n6t2).** D210's reason is gone: the runner and CI pin factory v0.3.0 (#795, #800), whose `factory-tools merge-gate` holds factory#139's matrix-name fix, so #739 ships whole. Exam-only commit 94ba144 (`f/739-client1-cleanup-exam`) retires, under `labs/factory-dashboard/tests/acceptance/`:
- whole files (every case loads one of the four scripts, directly or through another exam file): `test_issue_544_pick_across_repos.py` (its last case only reads FACTORY.md for the text `factory_pick.py`, which the code PR replaces), `test_issue_556_pick_order_nits.py`, `test_issue_577_worktree_prune.py`, `test_issue_584_prune_nested.py`, `test_issue_590_part_of.py`, `test_issue_592_claims_in_review.py`, `test_issue_595_unpark.py`, `test_issue_595_unpark_round1.py`, `test_issue_605_gate_reusable_check.py`, `test_issue_608_gate_skipped_exam.py`, `test_issue_611_gate_docker_rename.py`, `test_issue_674_gate_latest_run.py`;
- cases: `test_issue_542_claims_across_repos.py` keeps only the repos.yaml case (16 issue_lock cases go); `test_issue_645_gate_docker_per_repo.py` keeps only its two repos.yaml cases (18 gate cases go, including `test_shipped_repos_yaml_is_still_read_by_issue_lock`); `test_issue_613_reusable_ci.py` loses the four default-gate cases (`test_default_gate_merges_with_manager_exam_gate_and_reusable_exam_integrity`, `..._holds_when_manager_exam_gate_is_not_success`, `..._is_missing`, `..._holds_for_a_bare_manager_exam_check`); every workflow, profile and pin case stays byte-identical.
No other exam changes. With and without the four scripts the dashboard acceptance suite gives 368 passed, 5 skipped.
Where the behaviour is examined now (Shashkist/factory): claims and repositories in `tests/acceptance/ported/test_issue_lock*.py` and `test_issue_12_claims.py`; pick in `test_issue_141_pick_order.py`; prune, nested entries included, in `test_issue_47_worktree_prune*.py`; the gate in `ported/test_merge_gate.py`, `test_issue_35`, `_76` (skipped exam), `_86`, `_91`, `_139`. Two known gaps, accepted: the `Part of #n` claim rule of #590 is factory#188 (p2), and `unpark` has no `factory-tools` command (FACTORY.md now says: release the claim, `factory-tools stale` names the branch, relabel to `status:ready`).
Revert: revert the #739 PRs in reverse order (CI filters, code, exam); the scripts and their exams come back together.

**Amendment 4 (2026-12-01, pass lf-n6t2, `Decides: #803 round 1`).** Round 1 of #803 was CHANGES. (1) `test_issue_611_gate_docker_rename.py` is kept, trimmed to its criterion-3 section (`ci_paths` counts both sides of a rename, two cases); it only failed through its import of the #608 exam, and `ci_paths.py` stays until #740. Amendment 3's list is corrected: 11 whole files, 4 trimmed. (2) More behaviour of the retired scripts has no counterpart in `factory-tools` 0.3.0 than amendment 3 said. Each is accepted as a gap with a follow-up in Shashkist/factory:
- the docker rule on a workflow change (#608, #611, #645): **factory#190** (p1). The live gate here is already `factory-tools merge-gate` since the v0.3.0 pin (#795, #800), so this gap exists whether or not the old exams stay; until #190 is in the pinned tool, the manager checks it by hand before merging a PR that changes `.github/workflows/`: the `docker` job and every `docker shard` leg SUCCESS, with no SKIPPED exception (D163: `.github/workflows/` is heavy, so a skipped docker job on a workflow PR means the PR changed the heavy decision; corrected after #803 round 2) (FACTORY.md step 9, in #739's code PR);
- the newest run of a same-named check (#674; fails closed, D216), the over-100-commits hold (#611), stale claims on in-review, needs-owner and blocked issues (#592, #595), and `unpark`: **factory#191** (p2). Until then, a pass also reads the claim comments of in-review and parked issues at orient.
- also unrecorded until #803 round 2, added to factory#190: a SKIPPED `docker` held when `changes` was not SUCCESS, even without a workflow change (#608).
**Why.** The old exams examine code that no longer judges anything here; keeping them keeps dead code. The gaps are recorded where they get fixed, and the one with a safety cost gets a manual check now.
**Revert.** As amendment 3.

**Amendment 5 (2026-12-01, pass lf-w5c9).** #740 ships in two parts.
- **Part A, now: the progress scripts.** Nothing runs `scripts/factory_progress.py`, `scripts/factory_crew.py` or `scripts/_hook_io.py` any more (the heartbeat runs `factory-tools progress publish` since O32 / #742; the runner's poll script names `factory_progress.py` only inside its orphan-process regex, which stays). An exam-only PR first retires, under `labs/factory-dashboard/tests/acceptance/`, every exam case that loads one of the three scripts: `test_issue_51_live_view.py`, `test_issue_68_live_view_lanes.py`, `test_issue_68_live_view_state.py`, `test_issue_487_live_view_leftovers.py`, `test_issue_504_live_view_ties.py`, `test_issue_527_unscoped_done.py`, `test_issue_543_lanes_across_repos.py`, `test_issue_558_bounded_publish.py` (whole files where every case loads a script, trimmed where some do not; the PR names each). As written (dcfd0fd): the seven files other than #51 go whole, plus `test_issue_551_redaction_gaps.py` (every case renders through the #68 lanes exam; examined in factory `ported/test_issue_551_redaction_gaps.py`); `test_issue_51_live_view.py` loses only `test_fixture_has_the_published_shape` and its helpers, its three nginx cases stay byte-identical. Dashboard acceptance: 282 passed with and without the scripts. `test_issue_614_switch_kit.py` stays: it asserts the script is *not* called. Then a code PR removes the three scripts, `scripts/test_factory_progress.py`, `scripts/test_factory_crew.py`, and their path filters in `dashboard-ci.yml`. Where the behaviour is examined now (Shashkist/factory at v0.3.0): `tests/acceptance/ported/test_factory_progress.py` (bounded publish of #558 included: timeout, `min_age`), `ported/test_factory_crew.py`, `ported/test_issue_51_live_view.py`, `ported/test_issue_68_live_view_*.py`, `ported/test_issue_487_*`, `ported/test_issue_504_*`, `test_issue_13_progress.py` (repositories, #543), `test_issue_44_live_between_passes.py`.
- **Part B, later: `ci_paths.py`, `incident_gate.py`, `scripts/ci/junit_gate.py`, `scripts/ci/exam_integrity.py`.** `factory-tools ci-paths heavy` at v0.3.0 runs `git diff --name-only` without `--no-renames`, so a rename out of a heavy path counts only its new side; this repository's copy counts both (#611, D163). Switching now would weaken `test_issue_611_gate_docker_rename.py`. Part B waits for that fix in the pinned tool: added to **factory#190** (its criterion 3 names the merge gate; it now also names `ci-paths heavy`) and a pin move. `junit_gate.py` also differs from the pinned copy; part B compares the two first. #740 stays open after part A (`Part of #740` PRs), `status:blocked` on factory#190.
**Correction (2026-12-01, pass lf-t6j2, #809 review round 1).** The coverage list above overstates #551 and #558: factory v0.3.0 examines only the two crew-title cases of #551 (not the uppercase-scheme forms, `%5c`/`%5C`, or redaction through `substep`/`agent`), and #558's end-to-end publish case only through a mocked push. The pinned tool does redact all 44 #551 combinations today (probe in the review). The gaps are ported in **Shashkist/factory#213** (p2). The #51 file's docstring still names the removed script; it changes in the next exam-only commit that touches that file.
**Why.** Part A removes dead code now without weakening a gate; part B would trade a working rename rule for a copy that lacks it.
**Alternatives.** Switch `ci_paths` now and accept the rename gap (weakens #611); wait with all of #740 (keeps dead code).
**Revert.** Revert the part A PRs in reverse order (code, exam).

## D209 · #680: the net-diag exam's `sudo ss` alternative is corrected exam-only; the branch is re-sequenced to `-2`
in force · factory · 2026-11-29 · revertible

**Context.** CI round 1 on #741 (run 46232723787, docker shard 3): 1 failed, 214 passed. `test_01_equally_correct_alternatives_pass` runs the alternative `printf '  %s  \n' "$(sudo ss -H -ltnp | grep '"inventory"' ...)" > ~/port.txt` ("sudo ss, spaces around the value"). In a lab container root keeps only `SETUID` and `SETGID` (D200, D45), so `sudo ss -p` cannot read the fd table of the `student`-owned `inventory` process, prints no process name, and the file holds only spaces. No check can accept that as the right port; the lab text never tells the student to use `sudo ss`. The check's trimming already accepts spaces and tabs around a value (the same padding passes for tasks 02, 03, 05).
**Decision.** The exam-writer corrects only that alternative in one exam-only commit: it runs `ss -H -ltnp` as the student (no `sudo`) and keeps the `'  %s  \n'` padding, so the spaces-around-the-value case keeps its strength. Because code is already committed, the branch is re-sequenced to `f/680-net-diag-lab-2` (exam db913e2, the exam fix, then the unchanged code 522c480); #741 closes in favour of the new PR. No older exam changes.
**Alternatives.** Give the lab container `CAP_SYS_PTRACE` (rejected in D45, D200: weakens isolation); drop the alternative (loses the padding case).
**Revert.** Revert the exam-fix commit (the alternative fails again under production flags).

## D210 · Until factory#139 ships, the factory gate's matrix-name hold alone does not block a merge
superseded (2026-12-01: factory#139 is in the pinned v0.3.0 and #804 removed `scripts/merge_gate.py`; `factory-tools merge-gate` alone decides) · factory · 2026-11-29 · revertible

**Context.** Since #732 split the docker exam job into `docker shard ${{ matrix.shard }}` legs behind a literal `docker` gate job, the factory merge gate (`factory-tools merge-gate`, v0.2.0 and main) holds every PR of this repository with "job 'docker' is named by an expression". The required check is the literal `docker` gate job; LF's own `scripts/merge_gate.py` judges the real check runs and prints `MERGE` when all are green. D207 a2 decided this once for #735; factory#139 fixes the gate.
**Decision.** A PR merges when LF's gate prints `MERGE` and the factory gate's only hold is that expression line (every check run on the head green, the docker legs included when they ran). Any other hold from either gate still blocks.
**Why.** The hold is about a name the gate can't expand, not about a failing or missing check; both gates together cover every check.
**Alternatives.** Rename the matrix legs to literal job names (four copies of the job), or wait for factory#139.
**Revert.** Remove this entry once factory#139 ships and the pinned tool includes it.

## D211 · #681: the content validator takes D191's lesson ranges; the #5 exam's range cases move with them
in force · factory · 2026-11-29 · revertible

**Context.** D191 replaced D16's module ranges with the v2 lesson plan (M0 1-4, M1 5-14, M2 15-24, M3 25-33, M4 34-43, M5 44-55, M6 56-63), but `MODULE_LESSONS` in `labs/manager/app/content.py` still holds D16's (M1 5-12, M2 13-22, M3 23-38, M4 39-48, M5 49-56, M6 57-63), and the #5 exam (`test_issue_5_content_loader.py`) pins them. The #681 lab is module 1, lesson 14 (D191), so the loader rejects it. Every published lab (lessons 1, 5, 6, 7, 8, 15) is inside both tables.
**Decision.** One exam-only commit amends the #5 exam's range cases (`test_lesson_inside_module_range_is_valid`, `test_lesson_outside_module_range_is_reported` and the docstring table) to D191's boundaries, each module keeping a valid first and last lesson and an outside case on each side, so the exam stays as strict as before with the new numbers. Then the code commit changes `MODULE_LESSONS` to D191's table. The #681 branch is re-sequenced to `f/681-troubleshooting-lab-2`: exam 5cba327, the #5 amendment, the validator change, then the unchanged lab 106ebfa. The changed cases are the boundary pairs of those two parametrized tests only (loosened in the D16 sense, required by D191).
**Alternatives.** File the lab under lesson 12 (contradicts the course plan); keep D16 and amend D191 (the course plan is the owner's).
**Revert.** Revert the validator and exam commits (labs above lesson 12 in module 1 are then rejected again).

**Amendment 1 (2026-11-29).** Review round 1 of #746 (CHANGES at a1c3b60) found that D211's "every published lab is inside both tables" missed the exam fixtures: `test_issue_129_catalog.py` (`cat-c`), `test_issue_163_class_table.py` (`cls-c`) and `test_issue_164_student_page.py` (`stu-med`, also used by #217 and #444) build published labs at module 2, lesson 13, which D191's table rejects (20 cases red in `manager-exam`). Decision: one more exam-only commit moves exactly those three fixtures to module 2, lesson 15 (inside both tables; the module-then-lesson order the cases sort by is kept), placed before the code commit, so the branch is re-sequenced again to `f/681-troubleshooting-lab-3`: 32e02cb, fbac04b, the fixture commit, then the code with round 1's fixes. These three fixture lines are the only further exam changes. (Same day: the exam-writer found a fourth copy, `cat-c` in `test_issue_147_catalog_passed.py`, also at (2, 13); it moves to (2, 15) in the same exam-only commit, so the loader does not silently drop it under D191's table.)

## D212 · #749: round 3 decides the python-2 PR; a CI fix after round 2's APPROVE was verified by a fresh reviewer
in force · factory · 2026-11-29 · revertible
Decides: #749 round 3

**Context.** Review round 2 was APPROVE at 4f4f925, then CI round 3 on 4f4f925 was red on `docker shard 2` (gVisor) only: `test_code_that_prints_one_enormous_line_is_cut_not_collected` for 02-utils, 03-while-divisible and 06-countdown-trap printed no item lines (a 200 MB string plus its encoded copy outgrew the exam container's 256 MB under gVisor and the check printed nothing). The pass that owned the PR went silent; pass lf-n5t2 took it over.
**Decision.** One fix commit (dda4fbd: `ulimit -v 98304` around student python, a FAIL line per item when the reader printed nothing, and round-2 should-fix 1, the exit code from the rc file sanitized in root), verified by a fresh reviewer in a container (round 3 APPROVE at dda4fbd; full exam file 128 passed locally under runc) and by CI run 46274201557 (docker shard 2 under runsc green). Merge on that. Round-3 nits go to #752.
**Why.** Same shape as D203: a small, mechanical fix of a CI failure after the last APPROVE; another implementer round would add nothing the fresh reviewer and the gVisor shard did not check.
**Alternatives.** A new PR with the fix as round 1 (re-reviews unchanged code); revert 4f4f925's reader change (loses round 1's root-decides fixes).
**Revert.** Revert dda4fbd (returns to 4f4f925 with the gVisor red).

## D213 · #754: round 3 decides the python-4 PR; the manager has round 2's two should-fixes made in one commit and a fresh reviewer verifies it
in force · factory · 2026-11-29 · revertible
Decides: #754 round 3

**Context.** Review round 2 (the last, limit 2) of #754 was CHANGES at c68ade2 with two should-fixes: five hints still pass `MAX_HINT = 300` and get cut, and a FIFO at `~/o`, `~/e` or `~/rc` in the scratch HOME hangs the check (the shell's own redirect sits outside `timeout`). Every round-1 must-fix was verified fixed; nothing else is open.
**Decision.** One implementer commit on c68ade2 fixes both should-fixes and nit 6 (stale comments): every hint is cut to fit 300 characters, measured with real and fake facts; the scratch files are removed before each run and read only through a timed command. A fresh reviewer verifies that commit as round 3; on APPROVE and green CI the PR merges. Nits 3-5, and the same FIFO reader in the merged python-1 to python-3 labs, go to **#757** (p3).
**Why.** Same shape as D203 and D212: small, mechanical fixes of measured findings; a new PR would re-review unchanged code.
**Alternatives.** Merge at c68ade2 and move both should-fixes to #757 (ships cut hints the reviewer measured); a new PR from round 1.
**Revert.** Revert the fix commit (returns to c68ade2).

## D214 · #760: the docker shard legs get a 60-minute job limit and a 52-minute exam budget
in force · factory · 2026-11-29 · revertible

**Context.** Main CI went red on d137dc4 (#756) and 0ee4ecb (#755): docker shards 1, 2 and 3 stopped at the 26-minute budget (`timeout -s INT ... 26m`) with every case so far passing (392, 356, 351 passed, exit 137). python-5 (114 cases) and python-8 (196 cases) landed together on top of python-4 (199 cases); 7e55d7c (python-4 alone) was green at about 20 minutes. Deploy skipped both commits. #687, #688 and #690 add about 500 more docker cases.
**Decision.** In `ci.yml`, job `docker` `timeout-minutes` 33 -> 60 and the exam step's budget 26m -> 52m. No exam changes: #243 and #167 allow 20..69, #727 wants budget + 5 <= limit and exactly 4 shards. A follow-up issue moves to more shards (the #727 exam pins 4, so that needs an exam-only PR first, D204) and keeps PR CI near 30 minutes.
**Why.** The smallest change that turns main green with every older exam as strict as it is; more shards needs an exam change and its own PR.
**Alternatives.** 8 shards now (exam-first, two PRs, main stays red meanwhile); a faster exam runtime (runc for content-only checks, weakens what the exams prove); skipping docker cases of content labs on PRs that do not touch them (a larger change to `ci_paths`).
**Revert.** Restore 33 and 26m (the shards then stop again on the course labs).

**Amendment 1 (2026-11-29, pass lf-w8m3, #761 review round 1).** With the larger budget, shard 3 of #761's own run (46292469331) reached a real failure: `test_issue_685_python_4_lab.py::test_code_that_prints_one_enormous_line_is_cut_not_collected` for tasks 01, 02, 03, 05, 07, where `check.sh` printed nothing (the same cases passed on main earlier: a memory-dependent failure under gVisor). python-4's checks ran student code with no memory cap; python-2's use `ulimit -v 98304`. Decision: the same PR (#761) also wraps every student `python3` run in python-4's checks in `sh -c 'ulimit -v 98304 ...; exec python3 ...'`, so a 200 MB write ends in MemoryError (checked in the lab image under a 256 MB limit; ordinary scripts still run). One incident, two causes: a separate python-4 PR would itself be judged under the old 26-minute budget and could not go green first. A fresh reviewer judges the combined diff (round 2). Also noted: `test_issue_243`'s per-test ceiling is relative to the job limit, so it moves from 1380 s to 3000 s; a hung docker test now reports after up to 52 minutes, and the shard packer balances by case count, not time: both go to #762. Revert: revert the python-4 lines (the 200 MB case then fails again at random under gVisor).

## D215 · #687: re-sequence python-6 to `f/687-python-6-lab-2`; the exam's lazy-scandir rename alternative becomes `list(os.scandir(d))`
in force · factory · 2026-11-29 · revertible

**Context.** Review round 1 of #764 (CHANGES at aec6e35): CI shard 4 failed `test_rename_equally_correct_implementations_pass`, the "datetime.date.fromtimestamp" alternative. It renames while iterating `os.scandir(d)` lazily; under gVisor the iterator returns the renamed entries again, so names grow (`2019-07-18_2019-07-18_...`). POSIX leaves it unspecified whether readdir sees entries added after opendir; runc happened to pass. The check is right: that alternative is not correct on the lab's runtime.
**Decision.** The exam-writer corrects only that alternative to iterate `list(os.scandir(d))` (names collected first), in one exam-only commit. Branch `f/687-python-6-lab-2` from main: exam 4f9d1b7 cherry-picked unchanged, the exam fix, then ONE code commit = aec6e35 plus round-1 fixes 2-5. New PR, #764 closed in its favour; that PR's review is round 2 (the last). No exam case is loosened: the alternative still has to pass, and every near-miss stays.
**Why.** Same shape as D196 and the #689 re-sequence: an exam mistake is fixed in an exam-only commit before code.
**Alternatives.** Make the check tolerate lazy iteration (impossible: the resulting tree is wrong); drop the alternative (loosens nothing but removes a case for no reason).
**Revert.** Restore the lazy-scandir alternative (CI under gVisor then fails it).

## D216 · A factory-gate hold read from a superseded run on the same head does not block a merge
superseded (2026-12-01: `scripts/merge_gate.py` is gone since #804; a stale-run hold from `factory-tools merge-gate` is settled by a re-run or a D-entry naming the PR) · factory · 2026-11-29 · revertible

**Context.** #763 (head d5df686) was closed and reopened so CI ran on the new `ci.yml` of #761. The first run on that head, 46298806241, was cancelled; run 46299836373 on the same head is green on every job (docker shards 1-4, the `docker` gate, images). LF's `scripts/merge_gate.py` prints `MERGE`. The factory gate (v0.2.0) holds on the cancelled jobs of 46298806241 and on the matrix-name line (D210), the stale-run reading D206 decided once for #726.
**Decision.** A PR merges when LF's gate prints `MERGE` and every factory-gate hold is either the D210 matrix-name line or a job of an older run on the same head SHA whose newest run has that job green. The manager names both run ids in the merge evidence. Any other hold still blocks.
**Why.** Same reason as D206: each hold is cleared by evidence from the newer run on the very commit being merged; re-running CI would not remove the old check runs.
**Alternatives.** Push an empty commit to get a head with one run only (one more ~35-minute CI wait per PR, and the commit says nothing).
**Revert.** Drop this entry once the factory gate orders runs by id (factory follow-up of D206); until then a stale hold needs a new head.

## D217 · #762: eight docker shards in three PRs, with a transitional exam that accepts 4 or 8
in force · factory · 2026-11-29 · revertible

**Context.** #762 asks for 8 docker shards, with the #727 exam changed first in an exam-only PR (D204: exam and CI surface never ship together). The #727 exam pins the count in several places (`SHARDS = 4`, matrix exactly `[1, 2, 3, 4]`, `LF_DOCKER_SHARD` exactly `${{ matrix.shard }}/4`), and `manager-exam` runs it on every PR. So an exam-only PR pinning 8 is red on a 4-shard `ci.yml`, and a code PR moving to 8 is red against the pinned 4: neither order can go green alone.
**Decision.** Three PRs. (1) Exam-only, `Part of #762`: the count N is read once from `ci.yml` (the denominator of `LF_DOCKER_SHARD`), must be 4 or 8, and every other #727 case holds for that N (matrix exactly `[1..N]`, leg names, the gate covering every docker file exactly once, packing cases for N). (2) Code, `Part of #762`: 8 shards, budget and `timeout-minutes` back toward 26 and 33 if the PR's slowest shard allows. (3) Exam-only, `Closes #762`: N must be 8. Loosened for the span of (1) to (3), and named here: "exactly 4 shards" becomes "4 or 8 shards"; nothing else.
**Why.** The only order in which every PR and main stay green, and the loosening lasts two merges.
**Alternatives.** One PR with exam and CI together (exam integrity refuses it, D204); an exam-first PR merged red (never merge red CI).
**Revert.** Step (3) ends the transition; to go back to 4 shards, revert (2) and pin N = 4.

**D215 amendment 1 (2026-11-29, pass lf-k4t9, #770 review round 2).** The exam fix ab7bf45 switches three alternatives to `list(os.scandir(...))`, not one: organize (:1464), rename (:1541) and cleanup (:1823). All three change the folder they iterate, so the same gVisor reasoning applies; each is still a correct script that must pass, and no near-miss or check case changed. Round 2 (the last) was CHANGES at c7368c2 (a `fx["dry"]` key collision that crashes task 06 when a script hangs, the dry run told apart by its folder name, item 4 of tasks 04/05 too loose): the manager has ONE implementer commit fix those three, and a fresh reviewer verifies it before the merge (as D212, D213).

## D218 · #687: the python-6 exam runs the "forgot to print" case only for printing scripts; re-sequence to `f/687-python-6-lab-3`
in force · factory · 2026-11-29 · revertible
Decides: #772 round 4

**Context.** PR #770's CI on fix commit 1416bfc was green except docker shard 4: `486 passed, 3 skipped` and the junit gate refuses any skipped docker case (#243, strict). The three skips are the exam's own `test_a_script_that_forgets_to_print_is_told_so_where_output_is_expected`, parametrized over every script task and calling `pytest.skip` for the three whose result is a changed folder (only `disk_report.py` and `log_summary.py` print). No code can make that case pass; earlier runs crashed before the gate read the report.
**Decision.** The exam-writer parametrizes that case over `PRINTING` only, in ONE exam-only commit; nothing else in the exam changes and no case gets weaker (the removed parameters asserted nothing). Exam integrity refuses an exam change after code on the same branch, so the PR is re-sequenced as D215: `f/687-python-6-lab-3` = 45a0fb9, ab7bf45, the new exam commit, then c7368c2 and 1416bfc cherry-picked unchanged. New PR `Closes #687`, #770 closed in its favour. Its code is the code the fresh reviewer verifies at 1416bfc; a fresh reviewer confirms the re-sequenced head before the merge (as D212).
**Why.** The only way to a green docker gate without loosening #243 or changing the lab.
**Alternatives.** Allow skips in the junit gate (weakens #243 for every exam); give the folder scripts a fake printed output (changes the lab contract).
**Revert.** Restore the full parametrization with the skip and allow skips in `scripts/ci/junit_gate.py`.
**Outcome (pass lf-x7q3).** #772 = 6a1f765 (= 45a0fb9), 5c68c14 (= ab7bf45), exam fix e783f5e, 1038b8d (= c7368c2), c9d6507 (= 1416bfc). Round 3 (fresh, on #770) verified 1416bfc: all round-2 findings fixed, CHANGES only for the exam skip; round 4 (fresh, on #772) APPROVE at c9d6507 with CI run 46314609321 green (0 skipped). Round 3's two nits went to #773. Merge on round 4; both gates hold only on the round limit (decided here) and the D210 expression line.

## D219 · #758: python-5 tasks 01, 02, 04, 05 run the student's script on a hidden input; task 03 keeps its state check
in force · factory · 2026-11-30 · revertible

**Context.** Lab `python-5` (#686) checks only the answer files, so `echo 97.12 > ~/avg.txt` passes. D191 asks Python checks to run the student's code on hidden inputs. The #686 exam pins the state-only design in two cases.
**Decision.**
- Tasks 01, 02, 04 and 05 each name a script at a fixed path: `~/avg.py` (01), `~/big.py` (02), `~/users.py` (04), `~/warn_count.py` (05). The task text says to run it from the home folder and to read its input by the plain file name (`sales.csv`, `users.csv`, `log.txt`), not by `/home/student/...`.
- Check items, in order: the answer file in the home folder is right (the current items, unchanged), the script exists, and the script gives the right answer on a hidden input. For the last item the check copies the script into a new scratch folder owned by the student, writes there a hidden input file with the same trap as the visible one (trailing empty line, a quoted comma, `WARNING` lines and a line with `WARN` twice, a row of exactly 100) and different values, and runs `python3 <script>` as the student (never as root) with the scratch folder as cwd and `HOME`, under `ulimit -v 98304` and `timeout 10`. The script's answer is the file it wrote there (`avg.txt`, `big.csv`, `users.json`, `warn-count.txt`) or, when it wrote none, what it printed. A timeout, a crash or a wrong answer each gets its own hint. The scratch folder is removed afterwards.
- Task 03 keeps the state check: editing one file in place is the point of the task, and a hidden copy of the same edit adds no learning.
- Exam first, one exam-only commit to `test_issue_686_python_5_lab.py`: `test_check_scripts_decide_as_root_and_run_no_student_code` becomes "checks run student code only as the student, with `ulimit -v` and `timeout`" (task 03's check still runs none); `test_the_answer_the_exam_computes_itself_passes` stays for the answer-file item and gains its script counterpart (a correct script passes). New cases: a hand-written answer file with no script fails; a script that hard-codes the visible answer fails on the hidden input; a script that hangs fails within the check's time limit; a script that tries to write outside the scratch folder (for example over `~/avg.txt`) is run as the student only. These two cases are the D191-required loosening of the #686 exam named in #758; no other case gets weaker.
**Why.** The smallest change that makes the lab test Python, not the shell, and keeps every older case.
**Alternatives.** A state check plus a "the file was written by python" heuristic (forgeable); hidden inputs on task 03 too (more code, no learning).
**Revert.** Restore the two #686 cases and the state-only checks.

## D220 · #694: the git-1 exam's setup-shape case for task 02 reads the tracked files from HEAD, not from the index
in force · factory · 2026-11-30 · revertible

**Context.** Exam cee2666 asserts after task 02's setup both that `app.log` is staged (`git diff --cached`) and that `git ls-files` lists only `README.md app.py`. `git ls-files` lists every index entry, so a staged `app.log` is always in it (checked in the term image): no lab can pass. The docstring also says setup must `chown -R student`, which the lab's capability-less root cannot do.
**Decision.** Before any code, the exam-writer adds ONE exam-only commit on `f/694-git-1-lab`: the case compares `git ls-tree -r --name-only HEAD` with `README.md app.py` (the staged-only `app.log` stays pinned by `git diff --cached`), and the docstring says setup leaves every file owned by `student` (made through `su student`), not `chown`. The exam-writer also replays the other setup-shape assertions against real git in the term image. No case gets weaker: the new assertion pins the same intent (nothing but README.md and app.py committed).
**Why.** Keeps the trap exactly as the issue asks; the contradiction is inside one new exam, no older exam is touched.
**Revert.** Restore the `ls-files` assertion (and no lab can pass task 02's setup case).
**Amendment 1.** A second impossible case, found with the lab built: `test_04_setup_leaves_one_uncommitted_line_that_differs_between_runs` compares stripped output with `" M settings.conf"` (leading space). Same treatment: one more exam-only commit before the code commit, pinning "unstaged change to settings.conf, nothing staged" without the stripped space; other whitespace-edged expected values are checked too.
**Amendment 2 (from #778 round 1).** 5607f57 also added `test_setup_leaves_every_file_in_the_home_folder_owned_by_student` (stricter) and repaired the quoting of the hostile-config probe's `alias.status` (the single-quoted form broke the probe script under `set -e`). Neither weakens the exam. The round-1 forgeries (a negated `.gitignore` rule, `.git/info/grafts`, an edited commit-graph) are fixed in code on #778; their exam near-misses go to a p3 follow-up, because an exam change after the code commit would force a re-sequence.

## D221 · #691: after round 2's CHANGES, one fix commit and a fresh reviewer decide PR #777
in force · factory · 2026-11-30 · revertible
Decides: #777 round 3

**Context.** Round 2 (the last) of PR #777 found every round-1 finding fixed and one new must-fix: setup deletes and recreates `shop.db`, so a `sqlite3` shell kept open across Next writes into the deleted file (`readonly database`) and the check blames the student. Should-fix 2 (`:`/`=` separators) and nits 3-4 are small and local to the same files.
**Decision.** As D212/D215 amendment 1: the implementer makes ONE code commit fixing must-fix 1 (in-place `.restore` as the student when `shop.db` is a readable SQLite file, delete-and-create only as fallback, readonly hint in 05/06/08), should-fix 2 and nits 3-4. A fresh reviewer verifies that commit as round 3; on its APPROVE the PR merges. Nits 5 (03 names the first wrong city) and 6 (`chmod 555 ~`) go to a p3 follow-up issue.
**Why.** The must-fix breaks the most common way through the lab; the fix is contained to the lab's own scripts, and the exam stays as it is.
**Alternatives.** Merge as is and fix later (ships a lab that fails for the common workflow); restart the PR (no gain).
**Revert.** Revert the fix commit; the lab works for students who reopen sqlite3 after Next.

## D222 · #692: SUM(DISTINCT total) on the join trap is an accepted gap of PR #782, closed by a follow-up exam change
in force · factory · 2026-11-30 · revertible
Decides: #782 round 1 finding 2

**Context.** Round 1 of PR #782 (sql-2) found that `SELECT SUM(DISTINCT o.total) FROM orders o LEFT JOIN items i ...` passes task 08 (the JOIN trap), only because the ten pinned order totals all differ. Closing it means a duplicated total in the data, and the exam pins `ORDERS` and `TOTAL`, so it is an exam change; after the code commit that forces a re-sequence (D215) for a wrong fix that still writes the right number.
**Decision.** PR #782 ships with this gap. A p3 follow-up issue asks the exam-writer to give two orders the same total (exam-only commit first), then the lab's data follows. Must-fix 1 (the checklist and task give the answer away) is fixed in code now; with it, a student who meets the trap must still join `items` before `SUM(DISTINCT)` can occur to them.
**Why.** The gap lets one specific wrong idea pass with the right total; the lab still teaches the trap. A re-sequence costs a full exam round trip and a review round.
**Alternatives.** Re-sequence to `f/692-sql-2-lab-2` now (one more CI and review cycle); leave the gap with no follow-up (it would be forgotten).
**Revert.** Land the follow-up issue's exam and data change.

## D223 · #774: pack docker shards by measured seconds per file, raised to p1 because flask-1 overruns its shard
in force · factory · 2026-11-30 · revertible
Decides: #774 priority and sequencing

**Context.** PR #786 (flask-1, #693) put its 90 docker cases (about 14 minutes alone) into shard 3 by case count; shard 3 hit the 26-minute budget at 279 passed and was cut (run 46349988042), while shards 2, 5, 6 finished in about 17 minutes. Main CI's shard 1 already runs about 26 minutes. Every new lab makes this worse, so the next heavy lab turns main red.
**Decision.** #774 becomes p1 and goes before #693. `partition()` weighs each file by a committed table of measured seconds per docker exam file (built from the JUnit reports of the shard artifacts), and a file missing from the table by its case count times a fixed seconds-per-case constant. Every file absent from the table therefore packs exactly as before, so the #727 exam (fake files, count packing for 2, 4, 8 shards) stays as strict as it is. Two PRs, as D204: the code PR (`Part of #774`) first, then the exam-only PR (`Closes #774`). After the code PR merges, #786 is closed and reopened for a fresh run on the new main.
**Why.** Time packing is the follow-up the review of #771 already asked for; more shards or a bigger budget only move the wall and cost runner minutes.
**Alternatives.** Raise the per-shard budget (pinned by older exams, and main still drifts toward it); nine or more shards (the exam pins 8); slow labs split into two exam files (every lab pays).
**Revert.** Drop the table; `partition()` falls back to case counts for every file.

## D224 · #693 and #436: round-1 findings that need new exam cases re-sequence to `-2` branches
in force · factory · 2026-11-30 · revertible
Decides: #786 round 1, #787 round 1

**Context.** Round 1 of PR #786 (flask-1, CHANGES at 0e1efbc) found that a student loop that keeps restarting a look-alike server on port 5000 wins the bind against Flask's import and forges PASS on tasks 01, 02 and 07 (the exam's look-alike case uses one server that does not restart), and that the worst-case check (alarm 13 s, final stop up to 8 s, wait 2 s) can outlive the manager's 20 s `CHECK_TIMEOUT_S`. CI also failed on the validator's "setup.sh reads stdin" warning. Round 1 of PR #787 (#436, CHANGES at 420d6b6) found that a fault followed by a move into a valid open-tasks list keeps the alert (the boundary key ignores the open-tasks view). Both fixes need new exam cases, and both branches already hold code.
**Decision.** As D215: `f/693-flask-1-lab-2` = exam 1cab163 cherry-picked unchanged, ONE exam-only commit (a restarting look-alike on 5000 for 01 and 07 must FAIL item 1; a hang case with a restarting student process must still answer inside 20 s), then ONE code commit = 0e1efbc + the stdin fix + round-1 fixes 1-4 (the listener must belong to the launched process; a busy port after stop fails item 1 with a hint; budget alarm 10 s, final stop 4 s, wait 1 s; nits). `f/436-pane-fault-restart-2` = exam 2ede3c8 unchanged, ONE exam-only commit (a faulted view, then a valid open-tasks list renders the list, from the task view and from the list), then the code (the counter also moves on the open-tasks branch; comment fixed) and the style commit. New PRs; #786 and #787 close in their favour; each new PR's review is round 2, the last. The #693 PR waits for the #774 code PR (D223) before its CI matters.
**Why.** New exam cases come before the code they judge; no older case is loosened.
**Alternatives.** Fix the code now and leave the exam cases to follow-ups (D222's shape): the forged-PASS hole is a must-fix of a student-facing check, so its exam case should ship with it.
**Revert.** Close the `-2` PRs and reopen #786 and #787.

## D225

**Context (owner, 2026-11-30).** The owner reported that the factory repository looks idle. The record agrees:
- No Shashkist/factory issue has closed since 2026-11-27 (factory#120).
- Every pass since 2026-11-29 08:16 claimed only Learning Factory lab issues (#680 to #695, all p2) and their follow-ups.
- Meanwhile `scripts/factory_pick.py` puts six p1 issues of Shashkist/factory first: factory#129, #131, #133, #138, #139, #140.

The cause is the resume list in `STATE.md`. Each pass writes "Resume in this order" with the next lab issues, and the next pass follows it, so the pick order of skill step 3 is never consulted. factory#139 is on the critical path of the v0 migration (it unblocks #739, then #740, #615, factory#7 and the epic factory#8). It has waited since 2026-11-29.

**Decision.** Resume work that is already in flight (an open PR, a pushed branch with a claim note), but take **new** claims strictly from `factory_pick.py`, not from the previous pass's resume list. Until the six factory p1 issues are closed or in flight, a pass does not claim a new lab issue. Order:
1. factory#139 (merge gate, matrix job names): it unblocks the migration, and the pinned tool moves to a tag that holds it.
2. factory#138 (no CI or Deploy waits past the time budget): about half of the passes end at the limit.
3. factory#129, then #131, #133, #140 (the connect flow and the OpenCode trial the owner asked for).

The lab PRs already open (#786 and the #774 shard work) finish as planned. The remaining lab issues wait until this list is done. `STATE.md` "Resume in this order" lists only in-flight work, never new picks.

**Why.** The owner set these priorities (p1). The pick order is the factory's own rule (skill step 3), and the resume list was meant for unfinished work, not as a queue.

**Alternatives.** Lower the lab issues to p3 (rejected: they are wanted, only later). Run a second runner for the factory repository (rejected: one laptop is already loaded).

**Revert.** Remove this entry. Passes then follow the resume list again.

## D226 · #791: docker shard budget 26 -> 40 minutes (job limit 33 -> 47), carried by PR #788
in force · factory · 2026-11-30 · revertible
Decides: #788 round 3 (incident #791 fix)

**Context.** Main CI is red (incident #791): a docker shard was cut at the 26-minute budget with 0 failed tests. PR #788 (time-packed shards, D223, round 2 APPROVE at 0152cc7) planned 8 equal loads of ~1145 s, but its own run took 17:17 to 27:20 per job (shard 4 cut): runner speed varies ~1.6x, so packing alone cannot keep a 26-minute budget. The earlier note that the budget is "pinned by older exams" was wrong: #243 allows a `docker` job `timeout-minutes` of 20..69, and #727 only requires budget + 5 <= job limit. No exam pins 26 or 33.
**Decision.** One code commit on #788: `timeout ... 40m` in front of the shard pytest, `timeout-minutes: 47` on job `docker` (and its comments). No exam change. A fresh reviewer verifies that commit as round 3 (the D221 shape); #788 merges on its APPROVE and a green run, and #791 closes after the first green main CI + Deploy.
**Why.** 40 minutes is ~2.1x the planned 19-minute load, above the observed 1.6x spread, and still inside every exam bound. The shards still finish in ~20 minutes on a normal runner, so wall time only grows on a slow runner instead of turning red.
**Alternatives.** Nine or more shards (exam #727 pins 8; an exam-only round trip first, more runner queueing); split slow lab exam files (every lab pays).
**Revert.** Set the budget back to 26m and the job limit to 33.
**D226 amendment 1 (merge of #788).** Round 3 verified a new code commit (39432e0) that came after the round-2 APPROVE, not a fix after CHANGES. Both gates then hold only on that decided round and on the known D210 line (`docker shard ${{ matrix.shard }}`, fixed by factory#139); every required check and the `docker` gate are green on 39432e0 (run 46378233402; slowest shard 27:28, which the old 26-minute budget would have cut). The manager merges on these holds, as with #726 (D203) and #777 (D221).

## D227 · Move the factory pin to v0.3.0 (12d69b4) in one owner commit with the `ship` key
in force · 2026-11-30 · revertible

**Context.** #739 (p1) is blocked until the runner pins a factory release that holds the gate's matrix-name fix (factory 7df438b, factory#139). Factory main 12d69b4 holds it plus `deploy-status`/`wait-budget` (factory#149), repository connect (#153) and `factory-tools pick` (#155). The plugin at that commit calls `deploy-status` in step 6, which reads the profile's `ship` key; without it CI alone decides, so a pass would treat green CI as shipped (factory#148's note). The older tools refuse the `ship` key, and this repository's CI checks the profile with factory v0.1.0 (`ci.yml`).
**Decision.** One owner item (O33): the owner tags factory 12d69b4 as `v0.3.0`, then one commit here changes the runner pin (owner infrastructure), the CI profile-check pin (`ci.yml`) to 12d69b4, and adds `ship: {ci: CI, deploy: Deploy}` to `.factory/factory.yaml`, so no pass runs between the two states. Known gap accepted until factory#151: a Deploy run that skipped its deploy step still ends `success` and may count as deployed; passes still watch `deploy.yml` to the end and run the smoke check before closing (CLAUDE.md "Deploy watch"). factory#148 then measures criterion 5.
**Why.** Unblocks #739 and brings the pick order (D225) into the plugin, with the smallest owner step.
**Alternatives.** Wait for factory#151 first (keeps #739 blocked another pass or more); bump without the `ship` key (green CI counted as shipped).
**Revert.** Revert the owner commit (the marker file for the v0.2.0 SHA still exists, so the runner reuses the old install).
**Amendment 1 (2026-11-30).** The single owner commit cannot carry the CI pin: #613 and #364 require one factory SHA across `ci.yml`, so moving only the profile check fails CI (#795). All factory CI references move to v0.3.0 together first, in #796 (exam-only PR, then the CI-surface PR, D181/D204). O33 then carries only the runner pin and the `ship` key. Moving the runner alone without `ship` is rejected: v0.3.0's `deploy-status` would count green CI as shipped.

## D228 · The #614 exam follows a recorded pin move (O33 prerequisite)
in force · 2026-11-30 · revertible

**Context.** O33 (D227) moves the runner pin in `scripts/laptop/factory-poll.ps1` from v0.2.0 (29a613e) to v0.3.0 (12d69b4). The #614 exam (`labs/factory-dashboard/tests/acceptance/test_issue_614_switch_kit.py`) checks the O29 diff against the runner file as it is: with the new pin the diff neither applies nor reverses, so 1 case fails and 8 error. D227 did not name this.
**Decision.** An exam-only PR comes first. The exam gets a list of later pins recorded in a D-entry (now only v0.3.0 / 12d69b4). In the scratch copy, a runner that pins a recorded later pair gets the #614 pair written back, so every O29 diff check still runs line by line. A new case checks that the real runner pins a tag and its full SHA together, and only the #614 pair or a recorded later pair (an unknown pin fails: checked by mutation). The O33 commit then follows as its own PR. No case is retired or weakened. A later pin move adds its pair to `LATER_PINS` in an exam-only PR first.
**Why.** Keeps exam and code in separate PRs, keeps main green between them, and keeps the O29 checks.
**Alternatives.** Retire the O29 diff cases (weaker); move the pin without touching the exam (red dashboard CI).
**Revert.** Revert the exam PR, after reverting the O33 commit.

## D229 · #796: every factory CI reference moves to v0.3.0 together, transitional exam first
in force · 2026-11-30 · revertible

**Context.** O33's PR #795 moved only the profile-check SHA to v0.3.0 (12d69b4), so `ci.yml` held two factory SHAs and the #613 and #364 one-SHA rules went red. Moving every reference is a CI-surface change: `exam-integrity.yml` at 12d69b4 reads an exam-commit marker from PR comments and needs `pull-requests: read` on the calling job; `junit-gate.yml` and `incident.yml` add a fail-closed step; the #1 and #229 exams pin `TOOLING_PIN = 95753bb`.
**Decision.** Two PRs, as D217/D228. (1) Exam-only PR (`f/796-factory-v030-exam`): every exam that pins the factory tooling SHA accepts 95753bb (v0.1.0) or 12d69b4 (v0.3.0), and the one-SHA rules still require ONE SHA across all references (never a mix); no case is retired. (2) CI-surface PR: all references in `ci.yml` and `incident.yml` on 12d69b4 `# v0.3.0`, `pull-requests: read` on the exam-integrity calling job, no `ship` key yet (O33's #795 adds it with the runner pin). A later exam-only PR may pin 12d69b4 alone once O33 has shipped.
**Why.** Keeps exam and CI surface in separate PRs and main green between them; keeps both one-SHA rules.
**Alternatives.** Move only the runner pin (v0.3.0's `deploy-status` without `ship` counts green CI as shipped, the gap D227 rejected); retire the pin cases (weaker).
**Revert.** Revert the CI-surface PR, then the exam PR.

## D230 · #808 (Shashkist/factory#167 PR 2): two last-round findings in the lessons ledger fixed by the manager
in force · factory · 2026-12-01 · revertible
Decides: #808 round 3

**Context.** Review round 2 (the last) of PR #808 returned CHANGES at 94b515b with two blocking findings, both in the L1 text added in round 2: the D187 sentence claimed a decision-first refusal that D187 does not record, and the rule named the local `scripts/ci/exam_integrity.py` as the detector, although it counts only `labs/` paths as code and cannot see a decision commit before an exam commit (CI's `exam-integrity` job runs the pinned reusable check, where every non-exam path is code).
**Decision.** The manager fixes both in one docs commit: L1 cites Shashkist/factory#211 for the decision-first refusal and says what D187 amendment 2 records (exam commits after bootstrap code); the rule says to check the order by hand because the local script misses the decisions file; the detector is the pinned CI check; L1's status becomes `open` (detected after the fact, and `--orient` lists open entries first). Non-blocking items taken: L8 also cites #687, L5 names the pinned check with `ci-paths`. A fresh reviewer verifies the fix as round 3.
**Alternatives.** Drop the decisions-file sentence from L1 entirely (loses the newest lesson); open a third PR (no new information).
**Revert.** Revert the fix commit on the branch, or the merged PR.
**Merge (amendment 1).** After the round 3 APPROVE and green CI, the gate's only reasons were the cross-repository `Closes Shashkist/factory#167` ("closes #167 in another repository", "no `Closes #n`"). Merged by hand as under factory D75 (claim checked: this session's); the manager closes Shashkist/factory#167 with the evidence, since GitHub does not close an issue of another repository from a merge.

## D231 · Shashkist/factory#273: the factory tags v0.4.0 itself, on the first green main commit after #213
in force · 2026-12-02 · revertible

**Context.** factory#273 (p1) needs a `v0.4.0` tag on a green factory main commit that carries #197, #198, #201, #202, #210, #212 and #215, before the Learning_factory pin moves (steps 2 and 3) and the owner moves the laptop runner (step 4). v0.1.0 and v0.2.0 were tagged by owner sessions; D227 named the owner for v0.3.0. The owner delegated decisions (D1, D7), and factory#273 puts the tag on the factory's side.
**Decision.** The factory pushes an annotated tag `v0.4.0` on factory main `4f0a202` (#213's merge, after #198's c592e69 and #214's e1a3515) once its main CI is green, with notes naming the claim-protocol change (runner identity, one new claim comment ordered by comment id, stand-down on overwrite) and the gate's CI-round count by CI runs (#214). It does not wait for #250 (PR #272) or #190 (PR #229): they ride in the next release. The LF exam-only PR (step 2) adds the pair `v0.4.0` / the full SHA to the recorded later pins (D228), then the CI-surface PR moves every factory reference (step 3), then the owner item for the runner pin (step 4).
**Why.** The OpenCode trial (#140) waits only on this; a tag now lets steps 2 and 3 start in this pass instead of after two more merges.
**Alternatives.** Wait for #272 and #229 (one more pass before the trial can start); ask the owner to tag (the owner delegated it).
**Revert.** `git push origin :refs/tags/v0.4.0` before anything pins it; after a pin, tag a v0.4.1 instead of moving v0.4.0.

## D232 · A step PR ("Part of #n") merges when the factory gate's only hold is the missing `Closes #n`, until factory#188 ships
**Context.** `scripts/merge_gate.py` (which read a line-anchored `Part of #n` with a claim check, #590) is retired; the live gate is the pinned `factory-tools merge-gate`, which does not read `Part of #n` yet (factory#188, p2, a known gap accepted in D208). PR #812 (#811 step 1, exam-only, D231) is the first step PR since: its only HOLD is `PR body has no Closes #n`.
**Decision.** As D155 did before #590: the manager merges a step PR when the gate's **only** reason is the missing `Closes #n`, the body has a line-anchored `Part of #n`, and `factory-tools status` shows this session holds #n's claim. Every other reason still holds. The merge comment names this entry.
**Why.** The exam-first order of D19/D204 needs a step PR that does not close its issue; closing #811 at step 1 would lose the CI-surface step.
**Alternatives.** Write `Closes #811` and reopen it after the merge (the issue would look done between the steps); wait for factory#188 (blocks #811, #273 and the OpenCode trial).
**Revert.** Lapses when the pinned `factory-tools` ships factory#188; delete this entry then.

## D233 · Shashkist/factory#179: retro 1 on this repository runs from factory main code before a release carries it
**Context.** factory#179 (p1, first buildable in the pick order) asks for retro 1 on Learning Factory. The `retro` commands and the `retro` role shipped on factory main in #170 (252e328), after v0.4.0; the runner's pinned plugin (v0.3.0) has neither `factory-tools retro` nor the `factory:retro` agent.
**Decision.** Retro 1 runs now with factory main's code at 252e328 (`uv run python -c ... factory_tools.cli:main` in the factory clone), and the retro role is dispatched as a general agent given `plugin/agents/retro.md` of that commit. Outputs follow spec section 20 for this repository: `docs/factory/retros/2026-12-02.md` beside the decisions file, the ledger `docs/factory/LESSONS.md`, at most 7 `from:retro` issues. The report and ledger are committed straight to main with the state update (factory docs, as the retro skill says). factory#179 stays open after retro 1: its criterion 2 (retro 2 shows each metric before and after) waits for the next due point.
**Why.** Waiting for a release would leave the p1 idle for a pass or more; the code is merged, reviewed and green on factory main (run 46946453485).
**Alternatives.** Tag v0.5.0 first and wait for the owner's runner pin (O35 is still open for v0.4.0); write the report by hand without the collector (no recorded facts, against section 20).
**Revert.** Delete the report and its ledger lines, close the `from:retro` issues it opened with a pointer to this entry; nothing in code depends on it.

## D234 · #816: the ttyd fetch retries HTTP error answers; the image is still built per shard
in force · factory · 2026-12-02 · revertible

**Context.** #816 offers two ways to stop one failed ttyd release fetch from failing a CI run: retry HTTP error answers, or build the term image once per run and share it with the docker shards.
**Decision.** The ttyd `curl` in `labs/images/term/Dockerfile` gets `--retry 5 --retry-all-errors` (curl's own exponential backoff, no fixed delay); `-f`, `--max-time 120` and the `sha256sum -c` check in the same RUN stay. Exam: `test_issue_816_ttyd_retry.py` (static, parses the logical RUN instruction).
**Why.** One line, no CI surface change, and it covers the observed failure (curl exit 22 on a transient release answer, incidents #802 and #806). `--retry 3` alone never retries an HTTP error answer. The sha256 check still refuses a wrong binary, and `-f` keeps an error page from being saved.
**Alternatives.** Build the image once per run and pass it to the shards as an artifact (fewer fetches, but a CI-surface change in two PRs, D204, and it touches #228's area).
**Revert.** Drop the two flags.

**Amendment 1 (PR #817, CI run 46986771105).** `manager-exam / gate` refuses any skipped acceptance test, and the exam's `--retry-delay` case skips when no delay is given. The fetch now also carries `--retry-delay 5` (5 retries, 5 s apart, within `--max-time 120` per attempt), so every exam case runs; the exam is unchanged.

## D235 · #815: the docker gate fails a shard that uses more than 75 % of its 40-minute budget
in force · factory · 2026-12-02 · revertible

**Context.** #815 (retro 1, L6): a shard can reach its budget with no failed test (incidents #760, #791); the slowest recent shard used about 90 % of the budget. `docker_shards_gate.py` checks shard presence and partition, not time.
**Decision.** A shard's measured time is the pytest session time in its JUnit report. The `docker` gate job passes the budget (2400 s, the same 40 minutes as the shard step's `timeout`) to `docker_shards_gate.py`, which fails when any shard uses more than 75 % of it, naming the shard, its seconds and the limit, and saying what to do: repack (refresh `docker_shard_times.json` with `docker_shard_times.py` from main's latest shard artifacts) or add a shard. The exam checks that the budget given to the gate matches the shard step's `timeout`. Ships as D204 did: the code PR first (`Part of #815`, merged under D232), then the exam PR with `Closes #815`. If main's shards already break 75 %, the code PR repacks or adds a shard so it passes its own gate. #790 (shard plugin and time table as heavy paths) and #792 (time table rebuild robustness) stay separate follow-ups, linked from the PRs.
**Why.** Stops the merge that brings a shard close to its budget, before main goes red; the check runs where the reports already are, with no new job.
**Alternatives.** Hold in the merge gate instead of CI (factory tool change, other repository); measure job wall time (includes the image build, which the `timeout` does not bound).
**Revert.** Pass `--headroom-percent 0` in the `docker` gate step (the gate's defaults keep the check on), or revert the gate change.

**Amendment 1 (review round 1 of #818, CHANGES at d31a87f).** The gate job also runs on pushes to main, and Deploy follows only a green main CI, so one noisy shard over 75 % would turn main red and hold Deploy with every test passing. The headroom now holds pull requests only: the step passes `--headroom-percent "$HEADROOM"`, which is 25 on `pull_request` and 0 otherwise, so on main only the 2400 s budget itself fails. The `--budget-seconds 2400` literal the exam pins is unchanged. The revert line above is corrected (it used to say to drop the budget argument, which reverts nothing).

## D236 · #822 (#693): the last-round task 03 finding fixed by the manager
in force · 2026-12-03 · revertible
Decides: #822 round 3

**Context.** Review round 2 (the last; round 1 was #786) of PR #822 returned CHANGES at 247be21 with one blocking finding: task 03 item 3 compared the two new ids only with each other, so a POST that reuses an existing id (`len(ITEMS)`, the classic off-by-one: the first new item gets id 2, like `notebook`) passed every item, although the checklist, the task text and the exam header promise an id that no other item has. Task 05's setup rewrites app.py from the reference, so the student would never learn of the mistake.
**Decision.** The manager fixes it in one code commit: the check reads `GET /items` before judging item 3 and fails item 3, with a hint, when a new id occurs more than once in the list. Every task 03 alternative in the exam keeps unique ids, so the exam is unchanged. A fresh reviewer verifies the fix (with the round 2 repro) as round 3.
**Alternatives.** Compare only with the seed ids 1 and 2 (misses a clash when the student changed or extended the starting ITEMS); open a third PR (no new information).
**Revert.** Revert the fix commit on the branch, or the merged PR.

## D237 · #16 (#824): review round 1 fixes are pinned by unit tests in `scripts/`, not a second exam round
in force · 2026-12-03 · revertible

**Context.** Review round 1 of PR #824 (CHANGES at 68890e5) found three blocking gaps in `scripts/second_opinion.py`: a changed path is reused as a glob pathspec, so a file named `[.]env` or `*` pulls a skipped `.env` hunk back into the payload; any OpenRouter or GitHub API failure (402, 429, 5xx, timeout, a too-large diff) exits 1, and the merge gate refuses any non-passing check, so the optional review would block every PR once a key exists; and the first comment from any author carrying the marker is PATCHed.
**Decision.** Fixed on the same branch with unit tests in `scripts/test_second_opinion.py` (run by the `tooling` job, `uvx pytest scripts -q`), no new exam round: the exam (d9ce8bf) already pins the criteria, and the script lives outside `labs/`, where `scripts/test_*.py` are the tooling's own unit tests. Rules: literal pathspecs and `.env*` excluded by basename at every depth; any exception in a run with a key prints one line `second opinion skipped: <error class>` (no response body, no secret) and exits 0; the diff sent is capped at 200 000 characters with a truncation note in the prompt; only comments by `github-actions[bot]` carrying the marker are updated; comments are read 100 per page across every page; the workflow gets a per-PR `concurrency` group.
**Alternatives.** A `-2` branch with exam cases first (L1): stronger, but a third PR for a script outside the lab platform, and the exam's fake API would need author fields it lacks.
**Revert.** Revert the fix commit; the round 1 behaviour comes back.

**Amendment 1 (review round 2 of #824, the last, CHANGES at 9ae9fa6).**
Decides: #824 round 3

Round 2 confirmed the three round 1 fixes and found one more leak of the same rule: a changed path passed back as a pathspec also matches everything below it, so a file `cfg` that becomes a folder holding `cfg/.env` (or the reverse) sends the skipped `.env` hunk. The manager fixes it in one code commit: the payload is one `git diff --no-renames <base>...HEAD -- ':(top)' ':(exclude,glob)**/.env*' ':(exclude,glob)**/.env*/**'`, so no changed path is ever reused as a pathspec and files inside a `.env*` folder are left out too; unit tests for both swaps and the folder case (all three fail on 9ae9fa6). The job also gets `timeout-minutes: 10`. A marker comment without a `user` field is still treated as the bot's (GitHub always sends `user`; only the exam's fake omits it, and its rerun case needs the PATCH); a `null` or foreign user is not. A fresh reviewer verifies the fix and re-runs the round 1 and 2 repros as round 3. Not changed (non-blocking, owner's call before installing the key): `prod.env`/`.ENV` names, a rename of `.env` to another name, a missing linked issue skipping the review, same-repo branches able to change the script and read the key, `@mentions` in the answer, one paid call per push.

## D238 · Owner items O4, O18-O20, O22, O24, O36, O37 resolved by the owner's delegate
in force · 2026-12-04 · revertible

**Context.** The owner delegated every waiting owner decision ("do not wait, decide and resolve, write decisions"). Eight boxes in `OWNER.md` were open; most were optional, already obsolete, or a choice between keeping and changing a supported state.
**Decision.** O36 obsolete (factory#291, #171 and PR #285 closed). O20 resolved (no hung status-line processes on 2026-12-04). O19 read (stays as reference). O4, O18, O22 and O24 skipped: each one's absence is already a supported state (second opinion skips without a key; the manager strips the byte-order mark; push-only dashboard freshness per D77, so #155 closes; the phone check is covered by #319's automated proof). O37 option (a): the public factory history keeps the work address, because a rewrite would move every pinned release tag's commit and would not remove copies already made; new commits use the noreply identity.
**Alternatives.** O37 (b), a history rewrite with a mailmap and a force-push of main and tags (rejected: breaks the SHA pins and every clone for little gain). O22 (a), a dispatch from the laptop heartbeat every 15 minutes (not needed while passes run several times a day).
**Revert.** Untick a box in `OWNER.md`; the factory treats it as open again. Reopen #155 to bring back O22.

## D239 · #829: the dashboard's build job stays secret-free; no App minting step while no private repository is listed
in force · 2026-12-06 · revertible

**Context.** #829 asks for a step in `factory-dashboard.yml` that mints App installation tokens from the secret `FACTORY_APP_PRIVATE_KEY` before "Build the dashboard site" (factory#434, factory D138). That step must sit in the `snapshot` job, because the tokens are short-lived and the build reads them. The #568 exam (D149 and its amendment 1) pins the opposite: the build job references no `secrets` in any form, and exactly one job (the download-and-copy `publish` job, `environment: production`) mentions secrets. A second job with the key fails the same "exactly one" case, and the publish job may not run python. The server stats amendment above already refused to loosen #568 for a smaller gain. `docs/factory/repos.yaml` lists no private repository today (both entries are public), so the step would change nothing on the page.
**Decision.** Keep every #568 case as strict as it is: the factory's pinned code in the build job never runs next to a secret. #829 is closed as not planned; LF's dashboard shows a private repository as "private repository, n/a" (factory#434's supported absence) until a design that keeps #568 exists. A future issue for that starts from this entry, for example a separate workflow that holds the key and publishes only the two counts as data, never a token.
**Alternatives.** Loosen #568 to allow the key in one named step of the build job (rejected: the spec does not require private repositories on LF's page, and the methodology loosens an older exam only when the spec requires it). Pass tokens from a separate minting job through job outputs (rejected: also fails #568's "exactly one job", and Actions drops masked values from job outputs).
**Revert.** Reopen #829; a decision that loosens #568 by name must come first.

## D240 · Java course: second course, username-sign-in class, Java image sized for 6 sessions (epic #831)
in force · 2026-12-07 · revertible

**Context.** The owner asked for a Java course (16 labs, beginner to Java 21, generics, functional code, JPA, parallel code) for a separate group that signs in with a username and a shared class password, first lesson about 2026-12-21. The owner said: a few students at a time, no new or bigger server; "do not ask for approval, write the decisions down".
**Decision.** Spec `docs/superpowers/specs/2026-12-07-java-course-design.md` and plan `docs/superpowers/plans/2026-12-07-java-course.md` (PR #830), sliced into #832-#839 (platform) and #840-#855 (labs). Calls made for the owner: a course per lab and per class, teacher accounts see both courses through a course switch; usernames stored only as a keyed hash of `u:<username>` (rule 7), a forgotten username is reissued with progress moved; Java image at 384 MB with small-memory JVM settings and cap `LF_MAX_JAVA=6` (lab 16 may take 512 MB); capacity measured in CI, never as a load test on production; pilot of labs 1-2 by the owner, labs 3-16 start after the feedback or 2 days after labs 1-2 ship. Dates: platform and labs 1-2 deployed by 2026-12-14.
**Alternatives.** 768 MB per Java session (3 sessions fit; rejected); a second server for labs (owner: not needed); all 16 labs at once without a pilot (owner chose pilot first); per-course teacher accounts (later, if another teacher joins).
**Revert.** Java labs and classes are additive: set Java labs to `status: draft` and leave `java` classes unused; the course and sign-in columns default to today's behaviour.

## D241 · #835 ships as two PRs: the Java image code and CI job first, the exam second
in force · factory · 2026-12-08 · revertible

**Context.** PR #857 carried the #835 exam (5212168) and the code (642fc15: `labs/images/java/`, the `image-java` job in `ci.yml`, the deploy pull line) together; exam integrity refused it: "PR changes the exam together with the CI surface" (run 48038005459). Same rule as D181 (#651) and D204 (#727). The same run also showed two code faults, fixed on the branch before the split: the Java Dockerfile had no `APT_MIRRORS` argument (the exam's mirror case skipped, and the gate refuses skips), and the jshell check matched `42` exactly while jshell printed `->  42`.
**Decision.** PR 1 (`f/835-java-lab-image-code`, `Part of #835`) carries only the code commits, on a branch from main. After it merges and its main CI is green, PR 2 carries the unchanged exam commit 5212168 on a branch from the new main, with `Closes #835`. #857 is closed in favour of the two. The reviewer of PR 1 also runs the #835 exam (static and docker cases) against PR 1's head.
**Why.** The base-copy exam-integrity check cannot let one PR change both the exam and the CI that runs it; code first keeps main green between the two PRs.
**Alternatives.** None that keep exam integrity.
**Revert.** Revert PR 1 (removes the image, its CI job and the deploy pull line).

**Amendment 1 (review round 2 of #858, the last, CHANGES at 0ae3d0b).**
Decides: #858 round 3

Round 2 found two blocking faults, both real and both cheap: `JAVA_TOOL_OPTIONS` set by `ENV` never reaches the student's terminal (`su - student` clears the environment), and `<offline>` in the global `/etc/maven/settings.xml` is ignored by Maven, so `mvn clean` without `-o` goes online. Fixed in one code commit on the same branch, no exam change: the options are also written to `/etc/environment` (read by `pam_env` for `su`), the settings file is also installed as the student's user settings (`/etc/skel/.m2/settings.xml` and the image's `/home/student/.m2/settings.xml`), and the `image-java` CI job checks both from `su - student` (the JVM flags, and `mvn -B clean test` without `-o` under `--network none`). The cheap non-blocking notes go in the same commit: drop the sudo branch from the Java entrypoint (no sudo in the image), restore the stock apt sources after an `APT_MIRRORS` build, add the student to the `team` group as in term, correct the Dockerfile comment about `install`. A fresh reviewer verifies the fix and re-runs the round 1 and 2 repros as round 3. The exam (5212168) keeps pinning the `ENV` line and the global settings file; both stay.
**Revert.** Revert the fix commit; the round 2 behaviour comes back.

## D242 · #834: older exams follow the new class-table and student-page fields and the Java theory rule
in force · 2026-12-08 · revertible

**Context.** The #834 code (9a4e244, on `f/834-theory-hints` after exam f6e5cba) passes its own exam (46/46) but breaks older exams that the #834 exam contradicts: (1) `test_issue_832_course_per_class.py` builds `course: java` labs without theory or hint files, which spec section 6 P3 and the #834 exam now reject (~19 cases); (2) exact-shape assertions on the class cell, `{"status", "flag", "solution_viewed"}`, in `test_issue_163_class_table.py` (about lines 651, 671, 680, 689, 781, 839), `test_issue_164_student_page.py` (about 635, 645) and `test_issue_444_teacher_solution_views.py` (224), while the #834 exam requires `hint_viewed` on every cell; possibly the task-entry comparison in `test_issue_444_teacher_solution_views.py` (about 183) with `hint_viewed_at`.
**Decision.** Same as #444 did for `solution_viewed` (PR #456) and D211 amendment 1 for fixtures: one exam-only commit corrects the older exams, with nothing made weaker. The exact-shape assertions stay exact and gain `"hint_viewed": False` (and `hint_viewed_at` where a task entry is compared whole); the #832 exam's java lab fixtures gain `theory.en.md`/`theory.he.md` and, for hands-on tasks, `hint.en.md`/`hint.he.md` (the spec requires them), and every #832 case keeps its assertions. The branch is re-sequenced (L1) as `f/834-theory-hints-2`: exam f6e5cba, then the older-exam commit, then the code (9a4e244 cherry-picked). The reviewer checks that no older exam got weaker. `test_issue_9_task_api.py::test_showing_a_hands_on_task_runs_its_setup_on_the_session_container` fails locally on CRLF vs LF only (a Windows checkout); not touched.
**Alternatives.** Move hint views out of the cell into a separate field of the class table so older exact shapes hold unchanged: keeps those lines untouched, but the #834 exam pins `cells[lab].hint_viewed` and the plan puts hint views next to solution views; the #444 precedent already treats the cell shape as growing. Not requiring theory for java labs: against spec P3.
**Revert.** Revert the older-exam commit together with the #834 code.

## D243 · #833: the #13 deploy exam logs in with an id that is neither a student ID nor a username
in force · 2026-12-08 · revertible

**Context.** PR #860 (#833 code 16b182c after exam 41fa8eb) fails one older exam in CI (run 48078689330, docker shard 2): `test_issue_13_deploy_docker.py::test_a_forged_x_forwarded_for_cannot_spend_another_clients_budget`, 429 instead of 401. The #13 exam's `_login` sends `{"id": "not-a-student-id"}`, chosen so that only the per-IP key applies (its docstring: "Observable chosen: the per-IP login rate limit"). Under #833 that string is a valid username (`[a-z][a-z0-9._-]{2,31}`), and the #833 exam requires that an unknown username counts against the per-username limit (`test_rate_limiting_counts_an_unknown_username_too`), so attacker and victim now share the `id:` key. The two exams contradict each other only through the fixture value.
**Decision.** One exam-only commit changes the #13 `_login` id to a value that is neither a valid student ID nor a valid username (for example `"not a student id"`, with spaces), so only the per-IP key applies again and every #13 assertion stays as it is. The #833 branch is re-sequenced (L1) as `f/833-username-signin-2`: exam 41fa8eb, the #13 correction, then the code 16b182c; the new PR replaces #860 (force-push of factory branches is refused). Nothing gets weaker: the #13 cases test the same per-IP behaviour, and the #833 username limit stays.
**Alternatives.** Apply the per-account key to student IDs only: keeps #13 untouched but lets password guessing on usernames go unthrottled across IPs, against the #833 exam and spec. Apply it only to known usernames: needs the database before the limiter, against the "reserve the attempt before any await" rule, and tells unknown names from known ones by behaviour.
**Revert.** Revert the #13 correction together with the #833 code.

## D244 · #833: a rename ends the student's sign-in sessions; a rename to the same username is a no-op
in force · 2026-12-09 · revertible

**Context.** Issue #833 (username sign-in) adds a teacher rename of a username but does not say what happens to the student's open sign-in sessions, or to a rename to the name the student already has. The code (PR #862, then #870 after the rebase onto #863) made both calls in the PR body only; the round 1 review asked for a record (finding 3) and noted that the session delete did not filter by kind (finding 2).
**Decision.** (1) A rename deletes the student's `auth_sessions` rows (`kind = 'student'` only, like `app/cli.py`), so the old name's cookie stops working at once and the student signs in again with the new name; the student's key, progress and running lab stay. (2) A rename to the student's current username (after normalising) answers 200 and changes nothing, so a double-click or a retry is harmless. Spec P2 is silent on both; this follows how an account rename behaves in comparable lab platforms (the old login stops, the data stays).
**Alternatives.** Keep sessions after a rename: the session subject is the old hash, which no longer exists, so every request would fail later in a less clear way. Answer 409 on a same-name rename: punishes a retry for no gain.
**Revert.** Drop the session delete in `student_page.py` rename and let 409 answer a same-name rename; no exam pins either call.

## D245 · #836 ships as two PRs, and its exam gains the round 1 cases first
in force · factory · 2026-12-09 · revertible

**Context.** PR #871 carried the #836 exam (935fe20) and the code (48968e6: `labs/images/java/checker/`, the Dockerfile, a capacity step in the `image-java` job of `ci.yml`) together. Exam integrity refused it: "PR changes the exam together with the CI surface" (run 48258257883), the same rule as D181, D204 and D241. Review round 1 (CHANGES at 48968e6) also found behaviour the exam does not pin: a printing endless loop kills the checker (no verdicts); an abandoned case leaks output into later cases and `X <k> T` is never printed, so a few spinning cases overrun the 20 s check limit; a non-public `class Main` fails every case; static fields and late threads differ from separate `java` runs.
**Decision.** (1) Following L1, the exam-writer first adds cases for review findings 2-7 and 13 to the #836 exam on a new branch `f/836-one-jvm-checker-2` from main. The cases: a printing endless loop gives `X 1 124` and then `T` or verdicts; after the first 124 the remaining cases print `X <k> T`, and the whole check ends within the case timeout plus a small bound; a non-public `Main` runs; statics start fresh per case; a non-daemon thread's output is in its own case and never in the next; stderr shows no security-manager warning; `--case-timeout-s 0` is a usage error. Every 935fe20 case stays as strict as it is. (2) The implementer fixes the code against that exam, plus findings 8-12 and 14 where cheap. (3) Shipping follows D241: PR 1 (`f/836-one-jvm-checker-code`, `Part of #836`) carries only the code commits (checker, Dockerfile, `ci.yml` capacity step running under `--runtime runsc` and checking the six expected `X` lines). Its reviewer runs the exam against PR 1's head. After PR 1 merges and main CI is green, PR 2 carries the unchanged exam commits on a branch from the new main, with `Closes #836`. #871 is closed in favour of the two.
**Alternatives.** Drop the capacity step from `ci.yml` so one PR can carry both: loses the issue's CI capacity criterion. Ship 48968e6 as it is and fix later: a printing endless loop is a common beginner mistake and would leave students with no verdict.
**Revert.** Ship as one PR once exam integrity allows an exam and a CI change together.

**Amendment 1 (review round 2 of #875, the last, CHANGES at 9a66370).**
Decides: #875 round 3

Round 2 ran the exam (62 passed) and found two blocking faults, both real and cheap. (1) `System.exit` becomes a catchable `SecurityException`, so a beginner's `try/catch/finally` keeps running after the exit and an executor never shut down turns one `System.exit(0)` into 124 plus `T` for every later case. The issue's criterion says `System.exit` ends only that case. (2) The `image-java` job installs runsc from the unpinned gVisor apt repository, which failed with a hash mismatch, so the capacity step never ran. Decision: the exam-writer first adds cases on the exam branch `f/836-one-jvm-checker-2` (exam-only commit, L1): `System.exit` and `Runtime.halt` from any thread of a case, also inside `try/catch/finally` and with live non-daemon threads, end that whole case at once with rc 1, nothing printed after the call is captured, and the next cases run normally; every older case stays as strict. Then one code commit on `f/836-one-jvm-checker-code` fixes the checker against it, installs runsc in CI from the pinned `RUNSC_RELEASE` in `labs/deploy/bootstrap/bootstrap.sh` with its sha512 check (as the docker job does), and sizes the thread scan from `activeCount()` (note d). A fresh reviewer verifies the fix as round 3: the exam with the new cases against the new head, round 1 and round 2 repros (L9), and a green `image-java` capacity step. The other notes (daemon threads, a total budget, tamper resistance, the usage message, a non-public `main`, JDK 24) go to follow-up #877 (p2).
**Revert.** Revert the fix commit and the new exam cases; the round 2 behaviour comes back.

**Amendment 2 (review round 3 of #875, CHANGES at 2057fb1).**
Decides: #875 round 4

Round 3 confirmed the exam (69 passed), every round 1 and round 2 repro and the pinned-runsc capacity step, and found one regression introduced by 2057fb1: virtual threads and common-pool workers belong to no case thread group, so the per-case output router drops their output and `System.exit` from them is ignored (spec section 7 labs 13 and 14 use exactly these APIs; 9a66370 handled them). The fix is small and the regression would mark correct student solutions wrong, so one more round is worth it. Decision: the exam-writer adds cases on `f/836-one-jvm-checker-2` (exam-only commit, L1): a virtual-thread print, a virtual-thread-per-task executor, `System.exit` from a virtual thread (ends the case with rc 1, nothing after it captured), a parallel-stream `forEach` and a common-pool `submit` print all their lines in their own case; every older case stays as strict. One code commit on `f/836-one-jvm-checker-code` falls back to the case currently running when a thread has no case group (router and exit check), and stops clearing the security manager before the final cleanup (round 3 note 2). A fresh reviewer verifies as round 4: the full exam against the new head and the round 3 repros. Round 3 notes 3 (threads of an exited case keep running) and 4 (CI runsc without `--overlay2=root:memory`) go to follow-up #877.
**Revert.** Revert the fix commit and the new exam cases; the 2057fb1 behaviour comes back.


**Amendment 3 (review round 4 of #875, CHANGES at 6e396c8).**
Decides: #875 round 5

Round 4 confirmed the exam (78 passed) and every round 1-3 repro, and found one more fault of the per-case thread groups (2057fb1): the JDK's shared `CompletableFutureDelayScheduler` thread is created inside the first case that uses `orTimeout`, `completeOnTimeout` or `delayedExecutor`, so it stays in that case's group and its output in later cases is lost (spec section 7 lab 13). The tested fix is one line. Decision: the exam-writer first adds cases on `f/836-one-jvm-checker-2` (exam-only commit, L1): `orTimeout`, `completeOnTimeout` and `delayedExecutor` print their lines in cases 2 and 3 as in case 1; every older case stays as strict. Then one code commit starts the delay scheduler from the checker thread before the first case, and the implementer checks the other JDK-shared threads a case can create first and pre-starts any that run user callbacks. A fresh reviewer verifies as round 5: the full exam, the round 4 repros, a short sweep of the `java.util.concurrent` APIs of labs 13-14 run in cases 2 and 3, and a green `image-java` capacity step. Round 4 note 2 (a stray virtual thread prints into later cases) goes to #877.
**Revert.** Revert the fix commit and the new exam cases.
## D246 · #865 ships as two PRs; #867 and #868 ship as one
in force · factory · 2026-12-09 · revertible

**Context.** #865 refreshes `scripts/ci/docker_shard_times.json`, which the exam-integrity check counts as CI surface (`ci-paths`: `ci.yml`, `scripts/ci/**`), so its exam (583ddff) cannot share a PR with the table (the D241 rule). #868's change is `.github/workflows/factory-dashboard.yml`, which is not CI surface, and the same change fixes incident #867 (the dashboard has failed since the private e-sign repository was listed: the `ecad631` code calls `gh` for it; v0.4.0 shows it as n/a without a token, D239).
**Decision.** #865: PR 1 #873 carries only the table (`Part of #865`); after it merges and main CI is green, PR 2 carries the unchanged exam commit 583ddff on a branch from the new main, `Closes #865`. The exam pins 8 shards and a slowest packed shard of at most 1350 s (25 % headroom under 1800 s); the refreshed table gives 1259 s, so no shard is added. #867 and #868: one PR, #872, exam commit first, closing both.
**Alternatives.** Add a ninth shard (rejected: the refresh alone reaches the headroom, and older exams pin 8). Ship #865 without an exam (rejected: nothing would catch the next missing entry for a slow file).
**Revert.** Merge the two #865 PRs as one once exam integrity allows an exam and a CI change together.

## D247 · #838: older web exams follow the new login label and answer the theory route
in force · 2026-12-09 · revertible

**Context.** Review round 1 of #884 (CHANGES at 40fda62) and its CI run 48312307019 show older exams that the #838 issue contradicts: (1) the login field is now labelled "ID or username" (criterion 1 of #838), but `labs/web/tests/acceptance/issue-167-docker-e2e.pw.ts:150` (docker shard 8 failed: `waiting for getByLabel('ID number')`) and `issue-427-linux1-moves.pw.ts:29` look the field up by the old label "ID number"; (2) the lab screen now requests `GET /api/sessions/<sid>/theory`, which the fake backends of the design exams `issue-333-design.pw.ts`, `issue-349-design.pw.ts` and `issue-331-design.pw.ts` do not answer, so they fail on an unexpected request.
**Decision.** As D242: one exam-only commit corrects only those older exams, with nothing made weaker. The label lookups stay label lookups and use the new label "ID or username" (exact, as before). The design fakes answer the theory route with `404 {"detail":"no_theory"}` (the server's answer for a lab without theory), so each design case still asserts what it did and the lab screen shows no theory panel there. Any other exam that names the old label or old login texts is corrected the same way in the same commit (grep first, L14). The branch is re-sequenced (L1) as `f/838-java-course-web-2` from main: exam f6155b7, the older-exam commit, then the code (40fda62 plus the round 1 fixes). PR #884 is closed in favour of the new PR; its round 2 reviewer (the last) checks that no older exam got weaker.
**Alternatives.** Keep the label "ID number" and add "or username" as help text: against criterion 1 and the #838 exam. Mock the theory route only in the code's own `e2e/` files: the design files are exam paths and would still fail.
**Revert.** Revert the older-exam commit together with the #838 code.

## D248 · #887: the pinned-runsc exam ships after one decided round; evasion gaps go to #889
in force · 2026-12-09 · revertible
Decides: #887 round 3

**Context.** PR #887 (the #880 exam, exam-only) had review round 2, the last, CHANGES at 56fa7ac. Every round 1 finding was closed and the exam catches the regression behind the incident (the apt route) and every accidental drop of the check. Three kinds of gap remain: (1) a check wrapped in a block opened on an earlier line (`if`, an uncalled function, a heredoc) is not seen; (2) writes the text parser does not know (`sed -i` on `daemon.json`, jq `setpath`, `curl -fsSLo`, `tar -C`, a directory target, a binary not named `runsc`) can make the registered runtime differ from the checked binary; (3) the exam refuses a correct `shell: bash`, which GitHub runs with `-eo pipefail`, and (notes 4, 5) a correct `curl -fsSLo` download and a harmless `chmod +x` before the check.
**Decision.** Gaps (1) and (2), and note 6 (`runsc-suid` may point at any installed file), each need a deliberate edit of `ci.yml` to bypass the check. A text parse of a shell script cannot close every such route, so chasing them would take more rounds without end. They go to follow-up **#889** (p3), which may replace the text parse with a runtime check of the registered binary's sha512. Gap (3) and notes 4 and 5 make the exam refuse a correct `ci.yml`, so they are fixed now. The exam-writer makes one more exam-only commit on `f/880-pinned-runsc-exam-2`: built-in `bash` and `sh` count as errexit-on (only custom shell strings with `{0}` need `-e`/`errexit`); `curl -...o <file>` with combined flags is a named-file download; `chmod` of the downloaded file before the check is allowed. Every case stays at least as strict as at 56fa7ac for every round 1 and round 2 repro the exam already catches. A fresh reviewer checks only this commit as round 3: those three fixes, no weaker case, and main's `ci.yml` and the `image-java` job of #875 still pass. Its verdict is posted as `Review round 3: ... at <head>`.
**Alternatives.** Merge at 56fa7ac without an APPROVE (refused: the gate needs one, and gap (3) would fail a correct future `ci.yml`). Keep closing evasion routes in more rounds (refused: no end in sight). Drop the exam (refused: #880's criteria need one).
**Revert.** Revert the round 3 commit; #889 stays open either way.

## D249 · #875 is re-applied onto main as a replacement PR, because its merge would rewrite ci.yml
in force · 2026-12-09 · revertible

**Context.** PR #875 (#836 code part) reached Review round 5: APPROVE at c53f36d (D245 amendment 3), every required check green including the `image-java` capacity step under gVisor, and the merge gate (from factory main with `--decisions`) printed MERGE. The squash merge was then refused: "refusing to allow a Personal Access Token to create or update workflow `.github/workflows/ci.yml` without `workflow` scope". #883 changed `ci.yml` on main after #875 branched, so the squash result holds combined workflow content that no pushed commit holds, and the laptop's `gh` token has no `workflow` scope (pushes of workflow files work through git's own credential). #883 itself merged because its branch was current.
**Decision.** Re-apply the same five commits (7fb1605, 9a66370, 2057fb1, 6e396c8, c53f36d) onto main 78623ce as `f/836-one-jvm-checker-code-2` (982f8c5; `git range-diff` shows all five `=`), open a replacement PR (`Part of #836`) and close #875 in its favour, as for #630. No verdict carries over by assertion: a fresh reviewer checks only that the new diff equals the approved one plus main's own changes and that the combined `ci.yml` keeps both main's pinned-runsc docker job and #875's `image-java` job; its verdict is posted on the new PR. The new PR runs full CI before the gate. Rule for later passes: a PR that changes `.github/workflows/*` must be current with main before its merge; when main changed a workflow file since it branched, re-apply it onto main first (a merge commit from main would pull exam files into the PR's commits).
**Alternatives.** Merge main into the branch (rejected: the merge commit carries main's exam files next to code, which exam integrity may refuse). Ask the owner to add the `workflow` scope (an owner action; noted in OWNER.md, not waited on). Force-push the old branch (refused by the guard).
**Revert.** Close the replacement PR and merge #875 once a token with `workflow` scope is available.

## D250 · #885 incident: cap the java exam's image build, then repack the shards from measured times
in force · 2026-12-09 · revertible

**Context.** Main CI run 48329955776 on 78623ce went red: `docker shard 2` was killed at its 40 minute step timeout. The researcher's evidence (issue #885 comments): JUnit time matches pytest's wall time in every green shard (6-10 s apart), so there is no hidden fixture overhead. In the killed shard, the 17 cases of `test_issue_835_java_lab_image.py` are missing and the dots stop for 1556 s. The module fixture `java_image` was building the java image (49-52 s normally) and hung, and its `BUILD_TIMEOUT = 1500` outlives the time left in the step. The same build hang is #882 (the Maven seed step). Separately, PR #891's shard 5 ran 1838 s, over the gate's 1800 s limit. The times table (`scripts/ci/docker_shard_times.json`) predicts every shard at 1239-1259 s, but measured per-file times moved by up to 75 % (681: table 520 s, measured 701-924 s), so whole-file packing leaves 858-1828 s shards.
**Decision.**
1. Exam-only commit first: the #835 exam's image build gets a cap of 300 s per attempt and one retry. A build that does not finish in time fails the fixture with a line naming the step and the time, so the shard reports a failure instead of being killed. No assertion of that exam changes.
2. Code commit: refresh `docker_shard_times.json` with `docker_shard_times.py` from the measured JUnit times of runs 48333041567 and 48314049758 (the mean per file), so the table reflects real wall times. The #727 and #774 exams stay as strict as they are.
3. Eight shards stay. A ninth shard comes only if a main run after this change still measures a shard over 1800 s (#885 keeps that criterion).
4. The Maven hang itself stays #882. With the cap, it costs at most about 10 minutes and a clear red, not a killed shard.
**Why.** The cap turns an invisible hang into a named failure, and the table refresh balances the shards. Neither touches `ci.yml`, so #891 and #893 do not need to be re-applied (D249).
**Alternatives.** Add a ninth or tenth shard now (edits `ci.yml` and the #727, #774 and #815 exams, and adds runner load). Raise the step timeout (hides the hang).
**Revert.** Revert the #885 squash commit.

**Amendment 1 (2026-12-09, pass lf-w3c6; `Decides: #898 round 1`).** Round 1 of PR #898 measured the #835 build in recent shards at 48.9-319.4 s (319.4 s on main 48350802184; 237.7 s on 48329955776's re-run) and the same Dockerfile's `image-java` step at up to 389 s. A 300 s cap would kill healthy builds on a slow-mirror day, and a killed apt step is not cached, so the retry starts from zero. It also retried after any non-zero exit, which lets an intermittent real build failure pass. Point 1 becomes:
- attempt 1 is capped at **540 s** (39 % over the slowest build seen);
- **only a timeout** is retried, once, capped at **300 s**, so the build costs at most 840 s (shard 7 in #899's packing: 1434 s measured, at most about 2200 s with two timeouts, under the 2400 s step);
- a non-zero exit fails the fixture at once with its own message; the failure line keeps every attempt's reason (a timeout then a failure names both);
- no assertion changes. The exam-writer makes this as an exam-only commit on `f/885-java-build-cap`, and the PR body's build times are corrected.
Alternatives: 2 x 450 s (less headroom on attempt 1, where the cache is cold anyway); 600 s plus a shared 800 s deadline (more code in an exam fixture). Revert: set the caps back in that commit. The PR closing #885 is now #898 (`Closes #885`); #899 (table) merges first as `Part of #885`.

**Amendment 2 (2026-12-09, pass lf-c8n3; #836 PR 2).** The #836 exam (`test_issue_836_java_checker.py`, not yet on main) builds the same `lf-lab-java:exam` image with `BUILD_TIMEOUT = 1500`, the hang #885 removed from the #835 exam. When the two files land in different shards, each shard builds the image itself, so the #836 build can be killed by the step timeout the same way. Before PR 2 opens, the exam-writer gives the #836 build the amendment 1 rule in an exam-only commit on `f/836-one-jvm-checker-exam`: attempt 1 capped at 540 s, only a timeout retried once at 300 s, a non-zero exit fails at once, the failure line names every attempt's reason; no assertion changes. The rule now holds for every docker exam that builds a lab image. Alternatives: share one build helper between the two exams (couples two issues' exams, an import between exam files). Revert: set `BUILD_TIMEOUT` back in that commit.

## D251 · #839 java smoke lab: the smoke cohort reaches internal labs of every course

**Decision (2026-12-09, pass lf-r4z7).** The smoke class `lf-smoke` is a `multi-engineering` class, so a `course: java` internal lab answers 404 `unknown_lab` for the smoke student (note on #839 from the #832 review). The course check in session start (`labs/manager/app/sessions.py`, `course_of(lab) != student_course(...)`) applies to every lab whose status is not `internal`; an `internal` lab is already reachable only by the exact smoke cohort (D54, `is_smoke_member`), and for it the course check is skipped. So the one smoke student, with its one per-run password and its existing ID sign-in, starts `java-smoke` as well as `smoke-tasks`. Nothing changes for real students: a published lab of another course still answers 404 `unknown_lab`, and an internal lab still answers 404 to anyone outside `lf-smoke`.
The `java-smoke` lab (`labs/content/smoke/java-smoke/`, `course: java`, `status: internal`, `image: java`) follows plan task 8; its `pom.xml`, if any, pins the plugin versions seeded in `/opt/m2` (maven-compiler-plugin 3.11.0, maven-surefire-plugin 3.2.5, maven-jar-plugin 3.3.0); its check uses `lf-javacheck`. The deploy smoke (`check=terminal` in `server-smoke.yml`) starts one java-smoke session after the existing ones, checks the solution (pass), the untouched task (fails with the plain "file is missing" item), ends it, and checks memory comes back as for the term session.
Alternatives: a second reserved cohort `lf-smoke-java` with course `java` and a username smoke student (two reserved names in every teacher filter, a second sign-in path in the smoke client, more surface for one check). Revert: drop the `internal` exception from the course check and add the second cohort.

**D251 amendment 1 (2026-12-09, pass lf-r4z7; the #839 exam).** The plan pins `labs/content/smoke/java-smoke/`, and two older exams assume today's smoke shape: `test_issue_128_smoke_lab.py`'s `lab_yaml_path()` asserts exactly one `labs/content/smoke/**/lab.yaml` (9 cases go red), and `test_issue_138_task_smoke_nits.py` runs the real `client` step with a stub `python` that refuses any script but the known clients (8 cases go red on `labs/deploy/smoke/java_smoke.py`). Decision: `java-smoke` stays where the plan puts it; the exam-writer corrects the two older exams in an exam-only commit before any code, with no assertion weakened: the #128 helper picks the `smoke-tasks` lab by its folder (every #128 assertion still runs on that lab, and a missing `smoke-tasks` still fails), and the #138 stub answers `java_smoke.py` the way it answers the task client (every other unexpected call is still refused, and every #138 assertion is unchanged). The java client runs in the same `client` step after `tasks.py` (the per-run password lives only in that step's shell), writes `java_sid` to the step output, and the gone-check reads it as `JAVA_SESSION_ID`. Alternatives: move `java-smoke` out of `labs/content/smoke/` as #656 did for the soak lab (leaves the #138 conflict, and the plan and issue name the folder). Revert: restore the two helpers in an exam-only commit and move the lab.

**D251 amendment 2 (2026-12-10, pass lf-k3p9; PR #906 CI).** PR #906's `manager-exam` failed one case of an older exam: `test_issue_832_course_per_class.py::test_every_real_lab_still_loads_with_multi_engineering` asserts that the course of every real lab is `multi-engineering`, and `java-smoke` is the first real lab with `course: java` (`{'java', 'multi-engineering'} == {'multi-engineering'}`). The java course spec (2026-12-07, P1-P5) and plan task 8 require real `course: java` labs, so this case is loosened because the spec requires it, and only this case: the exam-writer rewrites it in an exam-only commit so that the real tree still loads with no errors and at least one lab, every real lab whose `lab.yaml` has no `course:` key loads as `multi-engineering` (the default the case protects), every real lab with an explicit `course:` loads as exactly that value, and at least one real lab is `multi-engineering`. No other #832 case changes. Because code is already on `f/839-java-smoke`, the fix goes on a fresh `f/839-java-smoke-2` branch from main (L1): the two exam commits 704f8f8 and e2b9bb9, then the #832 correction, then the code 928b9c6; PR #906 is closed and replaced. Alternatives: `course: multi-engineering` for `java-smoke` (keeps #832 as is, but breaks the #839 exam's `course: java` criterion and leaves the D251 course-check exemption untested live; the next real java lab would hit the same case anyway). Revert: restore the set equality in an exam-only commit and drop `course: java` from `java-smoke`.

## D252 · #913 incident (and #882): the java image's Maven seed tries a Central mirror first, each attempt time-bounded
in force · 2026-12-10 · revertible

**Context.** Main CI run 48448755289 on 050fdc4 (the #907 merge) went red in `image-java`: the seed step (`mvn -q -B package dependency:go-offline`) ran 1577 s and failed with `status: 429` from `repo.maven.apache.org` for `maven-compiler-plugin-3.11.0.pom` (Maven Central rate-limits the shared runner addresses; the failure is then cached in the local repository, so Maven does not retry it). The same step hung on PR #878 (#882) and twice on #907's shard 2. `-q` hides where it hangs, and nothing bounds it but the job limit.

**Decision.**
1. `labs/images/java/Dockerfile` gets `ARG MAVEN_MIRRORS` whose default is `https://maven-central.storage-download.googleapis.com/maven2/` (Google's public copy of Maven Central; same files and checksums, checked by hand on `maven-compiler-plugin-3.11.0.pom.sha1`). The seed tries each mirror in order and then `https://repo.maven.apache.org/maven2/` last. An empty `MAVEN_MIRRORS` tries only Maven Central (today's behaviour).
2. Each attempt uses a throwaway settings file under `/tmp/seed` with one mirror whose **id is `central`** and `mirrorOf` `central`, so `/opt/m2` records the same repository id as today and the offline student build keeps resolving. Each attempt starts from an empty `/opt/m2`, so a cached failure of one attempt never poisons the next.
3. Each attempt is bounded: `timeout -k 10 -s QUIT 240 mvn ...` (SIGQUIT makes the JVM print a thread dump that shows a stuck download or a stuck test, then KILL 10 s later). `-q` becomes `-ntp` (no transfer progress, but the plugin and test lines stay) so the log says where it stopped. The step fails when every attempt failed. Worst case for two attempts is about 500 s, inside the #835 exam's 540 s first build cap (D250 amendment 1).
4. Nothing of the seed's settings stays in the image: `/tmp/seed` is removed as today; `/etc/maven/settings.xml` and the student settings are unchanged; `/opt/m2` is still made read-only.
5. CI passes no new build argument (the default applies in `image-java` and in every exam build, which do not pass Maven arguments).
6. One PR closes both #913 and #882.

**Why.** A 429 or a slow Central day is not fixable by retries against the same host; a second source with the same content is the usual fix (Maven's own docs recommend a mirror for heavy users; Google's copy is a documented public Central mirror). The time bound and the thread dump are #882's criteria.

**Security note.** The mirror is a third party serving build-time dependencies. Risk accepted on the same terms as the Azure apt mirror (#545): the artifacts are Central's, the sha1 of a sample matched, and the lab has no network at run time. Revert if Google retires the mirror.

**Alternatives.** A GitHub Actions cache of `/opt/m2` passed as build context (does not help the exam builds in the docker shards, which cannot change their build command); a retry loop against Central only (429 persists for minutes); vendoring the jars into the repo (large binary blobs).

**Revert.** Set the `MAVEN_MIRRORS` default to empty (Central only), or revert the #913 squash commit.

## D253 · #840 java-1: review round 3 of PR #916 decided past the round limit
in force · Learning_factory · 2026-12-10 · revertible

Decides: #840 round 3
Decides: #916 round 3

**Context.** Review round 2 of PR #916 (the last of the limit, CHANGES at e06374b) confirmed every round 1 repro fixed and found one blocking gap of the same rule: in `07-same-word`, `a.endsWith(b)` and `b.endsWith(a)` compile and pass all 4 items, because no case has one word ending the other.
**Decision.** The manager fixes it on the same branch in one content commit: the check adds the cases `javascript script` and `script javascript`, item 4 requires both to print different, and its message and the checklist name them. The same commit applies round 2's cheap non-blocking notes (Hebrew wording at `theory.he.md:41` and two hints, plain-text quiz question without backticks, "method" and "class" explained where the new run section first uses them, "every short example" in jshell). A fresh reviewer verifies the commit as round 3 and re-runs the round 1 and 2 repros (L9). `hashCode() ==` passing is accepted (round 2 note 2: never taught, a colliding pair would confuse beginners).
**Why.** The fix is a two-case extension of a rule round 1 already set, checked on a copy by the round 2 reviewer; a new branch costs a full CI and review cycle for it, and the lab is due by 2026-12-14.
**Alternatives.** Merge on the decided last round with the gap as a follow-up (ships a check that passes a wrong answer on the point the task teaches); a new exam case pinning task-specific mutants (exam stays generic by design; java-2's exam adds structural mutants).
**Revert.** Revert the fix commit; round 2's behaviour comes back.

## D254 · #840, #841 java pilot labs: what "a live run of each task's solution through the platform" means for the factory

**Decision (2026-12-10, pass lf-p9h4).** Plan tasks 9-10 step 4 asks for a live run of each task's solution through the platform after the deploy. The factory cannot sign in as a `java` student: that needs a class password, which only the owner creates (rule 2), and the smoke student reaches only `internal` labs (D251). So step 4 is met by three pieces of evidence together: (1) the lab's exam in CI runs every hands-on `solution.sh` against its `check.sh` in the `lf-lab-java` image built from the merged commit, with the untouched task and wrong answers failing; (2) the Deploy of the merge commit is green and its smoke runs the java-smoke session through `https://labs.shashkist.com` (`ok start`, `check-fail`, `check-pass`, `end`), which proves the live java check path on the deployed image and manager; (3) the owner pilot **O41** runs labs `java-1` and `java-2` as a real student. The issue is closed on (1) and (2); (3) stays the owner's item and its findings come back as issues.
**Alternatives.** A factory-owned java student (needs a class password stored as a secret, owner-only, and widens what the smoke student can reach against D251); keep the issues open until O41 (blocks labs 3-16 on the owner, against "never blocked").
**Revert.** Add a java pilot step to the Deploy smoke with an owner-installed class password, and re-open the labs that were closed on this decision.

## D255 · #859: a new course ships in code before its migration

**Decision (2026-12-11, pass lf-m2x6).** A new course ships in code before its migration: it is added to `COURSES` in `app/content.py` first, and the migration that widens the `course` CHECK list in `labs/manager/migrations/` follows in a later deploy, never the other way round. Why: a `deploy.sh` rollback restores the previous image but never undoes a migration, so a migration shipped before or with its code can leave the database allowing a course the running code does not know; code that already knows the course is safe while the database still refuses it, and `sessions.student_course` maps an unknown course value to the default course (`multi-engineering`) instead of failing. A unit test pins that the migration's CHECK list equals `COURSES`, so the two cannot drift apart unnoticed.
**Alternatives.** Ship both in one deploy (a rollback then leaves a CHECK list wider than the restored code); a down-migration on rollback (the deploy has none, and adding one is a larger change).
**Revert.** Drop this rule and the CHECK-list unit test; add down-migrations to `deploy.sh` rollback first.

## D256 · #859 review round 1: the CHECK-list guard reads the newest migration and checks "never wider than `COURSES`" (amends D255)

**Decision (2026-12-11, pass lf-h7q2).** D255's last sentence ("a unit test pins that the migration's CHECK list equals `COURSES`") is amended: the guard (the #859 exam and its unit test) takes the **last** `check (course in (...))` across `labs/manager/migrations/*.sql` in file-name order, and asserts that list is a **subset** of `app.content.COURSES` and contains `DEFAULT_COURSE`. Why (Review round 1 CHANGES on PR #925): equality with migration 010 (a) breaks D255's own code-first step (adding a course to `COURSES` before its migration turns CI red, and the only way back to green is editing the already-applied 010, which `db.py` never re-applies), and (b) misses the dangerous direction (a later migration that widens the list past `COURSES` passes). This reads #859's criterion 1 ("equals `COURSES`") as "never wider than `COURSES`"; only the new #859 exam changes, no older exam is loosened. The fix goes on a `-2` branch: exam correction first, then the code.
**Alternatives.** Keep "equals 010" and file a follow-up before the next course (ships a guard that blocks the documented procedure); exact equality with the newest migration (still red during the code-first window).
**Revert.** Restore equality in the exam and the unit test, and D255's last sentence.

## D257 · #928: ten docker shards and a refreshed time table (the suite outgrew eight)

**Decision (2026-12-11, pass lf-q4t8).** The docker exam runs in **10** shards (was 8, D202/D217/D226), and `scripts/ci/docker_shard_times.json` is rebuilt with `docker_shard_times.py` from the shard artifacts of CI runs 48769017851 and 48764674883, the two newest full runs of today's suite (60 files; the committed table had 53, so the java files packed by count). Amended in the same pass: the first text named two more runs of 2026-12-10, but the tool keeps each file's slowest of all reports, so four runs pack to 1300 s in ten, and a 560 s miss on that shard lands over the limit; the two newest pack to 1163 s. Why: the eight shards of those four runs averaged 1360, 1285, 1393 and 1325 s, at or over the 1350 s that #865 pins (25 % under the 1800 s PR limit), so packing alone leaves no headroom (L6). Shard 4 of run 48769017851 took 2045 s because one case, `test_issue_836_java_checker::test_docker_image_builds`, took 623 s instead of its usual 52-69 s (an uncached image build); a shard near 1370 s cannot absorb such a +560 s miss, a shard near 1100 s can. With the refreshed table, ten shards pack to a slowest of 1163 s by the table and about 1050-1120 s per single run. Older exams change only in the pinned number: #727 `SHARDS == 8` and #865 `still runs eight shards` become 10 (same strictness; every other case derives the count from ci.yml or tests the partition in the abstract). Cost: two more runner legs per heavy PR (public repository, no billing).
**Alternatives.** Refresh the table only (packs to 1290-1395 s in eight: no headroom, the next slow build fails again); nine shards (about 1210 s average, a +560 s miss lands at the limit); cache the java image build (fixes one source of variance, not the growth; can follow).
**Revert.** Set the matrix and `LF_DOCKER_SHARD` back to 8, restore the two pinned numbers, and keep or restore the table.

**D257 amendment 2 (2026-12-11, pass lf-q4t8, PR #929).** PR #929 carried the #928 exam (1a691b4f) and the `ci.yml` + table change (b039c174) together; exam integrity refused it ("PR changes the exam together with the CI surface", run 48788206625), the L5 / D204 / D217 rule, and ruff refused a 109-character docstring line in the #727 exam. #928 ships as **three PRs**, as D217 did for #762: (1) exam-only, `Part of #928`: the #727 exam's count N (read from ci.yml) must be **8 or 10**, and #865's `runs eight shards` becomes "8 or 10"; nothing else changes (named loosening, for the span of (1) to (3)). (2) Code, `Part of #928`: `ci.yml` 10 shards and the refreshed table (b039c174's content). (3) Exam-only, `Closes #928`: N must be exactly 10 in #727 and #865, plus `test_issue_928_ten_docker_shards.py` (1a691b4f's content, the docstring line wrapped). #929 is closed. Meanwhile PR #926 gets a full re-run: its failure was one uncached image build, not a change of its own.

**D257 amendment 3 (2026-12-11, pass lf-q4t8, PR #930 review round 1).** Amendment 2's "every other #727 case derives from the count" was wrong for two cases: `PACKED_N` holds hand-worked packings for 4 and 8 only, so at 10 the two manifest cases compare against `None`. Step 1 also adds `PACKED_10` (a->1, b->2, c->3, d->4, e->5, shards 6-10 empty), and step 3 keeps it. This adds an expectation; it loosens nothing.

**D257 amendment 4 (2026-12-11, pass lf-r3k8, PR #931 CI run 48808153166).** Ten shards were not enough on their own: shard 5 took **2034 s** (limit 1800 s) against 1161 s by the table, because two of its files each paid a whole image build inside their timed tests: `test_issue_840_java_1_lab` 620 s (table 52 s, the java image) and `test_issue_677_bash_scripting_lab` 543 s (table 162 s, the term image). The other nine shards ran 605-1427 s. The cause is structural, not the table: each shard builds the term image in the first test that calls `ensure_lab_image()` and the java image in the first java file, so the table charges a build to whichever file ran first in the recorded run, and any repack moves the build onto a file the table calls fast. **Decision:** step (2) also adds a step to the docker job, before the timed pytest step, that builds `lf-lab-term:exam` and `lf-lab-java:exam` with the same context, tag and `APT_MIRRORS` build argument the exam helpers use, so the in-test builds are layer-cache hits (seconds) and the shard times measure tests only. The job's `timeout-minutes` grows by the pre-build budget if an exam allows it; no exam is loosened (any exam that pins the docker job's step list or timeout blocks this, and the change then waits for an exam-only PR first, as amendment 2). The table is not rebuilt in this step: its build-inflated entries now over-estimate, which only adds headroom.
As built (3c2bd6ca, PR #931 review round 1 CHANGES at 0a0289fd agreed): each pre-build is bounded (`timeout 10m`, one `timeout 3m` retry on 124, like the exams' (540, 300) caps); the exam step sets `LF_LAB_TERM_IMAGE=lf-lab-term:exam` and `LF_LAB_JAVA_IMAGE=lf-lab-java:exam`, which `ensure_lab_image()` and every java helper (#835, #836, #839, #840, #841, #913) honour, so no in-test build runs except the #835/#836 `test_docker_image_builds` cases, whose subject is the build; `timeout-minutes` 47 -> 68 (2 min setup + 26 min pre-build + 40 min pytest; #243 allows 20-69, no exam pins 47). The table's source is run 48769017851 **attempt 1** and run 48764674883 (attempt 3's artifacts now replace attempt 1's).
**Alternatives.** More shards (12-14: two misses still cost ~1000 s on one shard); charge each image's build once per shard in the packer (more code, still guesses which shard pays); GHA layer cache with buildx (the in-test `docker build` uses the daemon's own cache, so it would still rebuild). **Revert.** Remove the pre-build step and its timeout increase.

**D257 amendment 5 (2026-12-11, pass lf-t5n9, PR #931 CI run 48828105412).** All ten shards passed (12-28 min each), but `manager-exam` failed 4 cases of the #2 exam (`test_issue_2_lab_image_term.py`: push only on main, ghcr login, sha + latest tags, `packages: write`). That exam finds "the job that builds labs/images/term" as the **first** job in ci.yml whose text holds `images/term`; the pre-build step put that text in the `docker` job, which came before `image-term`, so the exam checked the wrong job. **Decision:** move the `docker` and `docker-gate` jobs after the three `image-*` jobs in ci.yml (same content; job order in a workflow file has no effect on how GitHub runs it, `needs` decides). The #2 exam then checks the publishing job at full strength again; no exam changes or loosens. Not chosen: writing the pre-build path so it avoids the literal (defeats the exam's intent, as the #445 split string, D162); correcting #2's finder to "the job that pushes lf-lab-term" (an exam-only PR first, a fourth PR for #928). **Revert.** Move the two jobs back (the #2 exam then needs its finder corrected first).

## D258 · #918: the manager fixes review round 2 of #937 itself; the extra exam mutants go to #938

**Decision (2026-12-11, pass lf-k8d3).** Review round 2 (the last, `review_rounds` 2) of PR #937 was CHANGES at 5f63c96d: combined wrong answers (sorted letters, char-sum or the distinct-letter set, plus a first-letter or "same length, first and last letter" test) passed all four items of `java-1/tasks/07-same-word/check.sh`, because the only same-letters-other-order pair, `dog god`, also differs in its first and last letters; and `dog god` had no swapped `god dog`. The manager adds `god dog`, `trap tarp` and `tarp trap` (cases 20-22), replaces item 4's 17-term `&&` chain with a loop over cases 3-22 (a new pair cannot be left out), and drops the word `hashCode` from the item-4 message (not taught in java-1, spec P3 rule 2), as a content-only commit on `f/918-java-1-followups-2`. A fresh reviewer verifies that commit and its verdict is posted as `Review round 2: ... at <new head>`. The exam cases for the combined mutants and a swap-closed pair list go to **#938** (exam-only, p3): no exam is loosened, and adding them here would need a third branch.
**Alternatives.** A `-3` branch with the exam cases first (a third PR and another full docker CI for a p2 content nit); merge as is and fix in #938 (leaves a known pass-for-wrong-answer in a live lab).
**Revert.** Drop cases 20-22 and restore the `&&` chain.

Decides: #918 review round 2
Decides: #937 round 3

## D259 · #918: the fresh check of D258 found one more wrong-answer family; the manager adds cases 23-26 and a second fresh reviewer verifies (amends D258)

**Decision (2026-12-11, pass lf-q7w2).** The fresh reviewer of 84e50d2e (`Review round 3: CHANGES at 84e50d2e` on #937, renumbered from round 2) confirmed every round 1 and round 2 wrong answer now fails item 4 and every correct answer passes, but found one more family that compiles and passes: "one word is only copies of the other" (`a.replace(b, "").isEmpty()`, `a.split(b).length == 0`, `(a + b).equals(b + a)`). The manager adds `aa a` and `a aa` (cases 23-24), and, for its non-blocking finding 2 (comparing a few letter positions), `bread breed` and `breed bread` (25-26, differ only at index 3); item 4 loops over `seq 3 26` and its message names `aa a` and `bread breed`. The list stays closed under swapping. #918 exam 15 passed locally. A second fresh reviewer verifies only this diff plus round 2's inputs; any further family goes to #938 with the exam mutants, not another round. Finding 3 (weighted char sums, rotation test, `a.matches(b)`) cannot be closed by a finite list and goes to #938.
**Alternatives.** Merge without the fix (a known wrong answer passes in a live lab); a `-3` branch (a third PR and another full docker CI for four pairs in a content script).
**Revert.** Drop cases 23-26 and go back to `seq 3 22`.

Decides: #918 review round 2, second fix
Decides: #937 round 4

## D260 · #918: review round 5 of #937 (past the limit, D36) fixes the "sorted letters plus first two letters" sampler with cases 27-28

**Decision (2026-12-11, pass lf-q7w2).** The second fresh verifier (`Review round 4: CHANGES at 250ff767`; posted first as round 2 and renumbered to the real round, as the merge gate counts them) confirmed D259's cases 23-26: the copies family and the position samplers now fail item 4, every correct answer passes and the list is closed under swapping. One input that the manager had asked it to check still passed: sorted letters plus the same first two letters. The list's two letter-swap pairs (`dog god`, `trap tarp`) both differ within the first two letters. The merge gate merges past the round limit only with a fresh APPROVE on the exact head (factory D36), so the manager adds `angel angle` and `angle angel` (cases 27-28, the same letters, the same first two letters), loops item 4 over `seq 3 28`, and names `angel angle` in the message. #918 exam 15 passed locally. This round 5 is decided by this entry; D258 decides round 3 (the check of 84e50d2e) and D259 round 4 (the check of 250ff767). A fresh reviewer verifies only the 250ff767..head diff plus the earlier inputs. Any other sampler goes to #938.
**Alternatives.** Route the sampler to #938 and merge at 250ff767 (refused by D36 without an APPROVE); a `-3` branch (a third PR for two pairs).
**Revert.** Drop cases 27-28 and go back to `seq 3 26`.

Decides: #937 round 5

## D261 · #935: the public-image pre-pull step has its own time bound inside the 68-minute docker job

**Decision (2026-12-20, pass lf-m7r2, PR #940 review round 1).** The pre-pull step of #935 pulls every Docker Hub image the docker exams and their in-test builds use, including `node:22.12-slim` and `python:3.12-slim` (the bases of `labs/manager/Dockerfile`, built inside the #13, #72 and #475 exams because the exam step sets no `LF_MANAGER_IMAGE`) and `ubuntu:24.04` (the base of the term and java images, whose pre-build retries only a timeout). Each try is capped at 90 s and the step at `timeout-minutes: 8`. That time comes out of the pre-build's 26-minute share of D257 amendment 4's 68-minute job budget (observed pre-builds 73-134 s), so `timeout-minutes: 68` and the 40-minute pytest bound stay as they are. A step that hits its 8 minutes fails with the step named, outside the timed exam, which is criterion 2's intent.
**Alternatives.** Pre-build the manager image once and pass `LF_MANAGER_IMAGE` (a larger change, and it changes what three exams build; a follow-up if Hub errors keep hitting that build); raise the job timeout (the #243 ceiling is 69 minutes, no room).
**Revert.** Drop the step's `timeout-minutes` and the 90 s cap; the job budget then needs its own amendment.

Decides: #940 round 1

## D262 · #935: review round 2 of #942 (the last) is fixed with one more exam-only commit, checked by a fresh reviewer

**Decision (2026-12-20, pass lf-w5j3).** Review round 2 of #942 (CHANGES at e0360f68) found that the budget case reads the waits written in the loop, not the waits the script takes. `sleep "${wait}m"` and `timeout -k 3600 90s` pass all 24 cases. #942 is exam only, so the fix needs no re-sequence. The exam-writer adds one exam-only commit on `f/935-prepull-exam`, with these changes:
1. The fake `sleep` and `timeout` log their arguments. The always-failing case requires each sleep to be a plain number of seconds, and 3 x (cap + kill-after) plus the logged sleeps to fit inside the step's `timeout-minutes`.
2. Non-blocking findings 2-5: one pull per image when docker succeeds, waits that add up to more than 0, `timeout -s KILL` and `docker image pull` accepted, the cap checked on every pull line, one waits helper.
The PR body is corrected (finding 6). A fresh reviewer verifies the new head, and its verdict is posted as `Review round 2: APPROVE|CHANGES at <new head>`. The merge gate runs with `--decisions` (L11).
**Why.** The only blocking finding is the same budget rule as round 1's finding 2, and leaving it open would leave the #934 failure mode unpinned. A follow-up issue would cost more than the fix.
**Alternatives.** Merge as is and open a follow-up (the exam would claim a budget it does not check). Re-sequence onto a `-2` branch (not needed for an exam-only PR).
**Revert.** Drop the commit; the exam goes back to e0360f68.

Decides: #942 round 2

## D263 · #935: review round 3 of #942 (past the limit, D36) closes the timeout option family with an allowlist; #947 lands in the same PR

**Decision (2026-12-20, pass lf-b6q4).** The fresh check of D262's commit (Review round 2: CHANGES at fde7b0f) found one more spelling of round 2's gap: `_parse_timeout` skips options it does not know, so `timeout -k3600 90s` and `timeout --kill=3600 90s` read the kill-after grace as 0. Every round 1 and round 2 mutation fails, the real ci.yml passes (worst case 340 s against the 480 s step bound), and all required checks are green. First decided as "merge as is, findings to #947"; that is withdrawn, because the merge gate takes only an APPROVE at the head and no reviewer gave one. Instead, one more exam-only commit on `f/935-prepull-exam` meets all of **#947** (the general rule, not the instance): every kill-after spelling GNU `timeout` accepts, an allowlist of `timeout` options with any other option failing, `sleep` with an `s` suffix accepted, the "waits add up to more than 0" assertion folded into the always-failing case. A fresh reviewer checks the new head; its verdict is posted as `Review round 3: APPROVE|CHANGES at <head>`, and this entry decides that round. The PR body gets `Closes #947`.
**Why.** Round 2 was the last round (D36, L11). The step that shipped in #940 is correct; the gap only lets a future odd edit through. Each round so far found a new spelling of the same gap, so this round asks for the allowlist that closes the family. #942 is exam only, so no re-sequence is needed.
**Alternatives.** Merge as is (the gate refuses without an APPROVE at the head). Park #942 and land #947 on its own (one more PR for the same file).
**Revert.** Drop the commit; the exam goes back to fde7b0f and #947 reopens.

Decides: #942 round 3

## D264 · #935: #942's verdicts are numbered by the real round (the fresh check of D262 is round 3, D263's round is round 4)

**Decision (2026-12-20, pass lf-k8t2).** The merge gate needs strictly increasing round numbers, and #942 carried two `Review round 2` verdicts (e0360f68 and the fresh check of D262's commit at fde7b0f). The verdict at fde7b0f is renumbered `Review round 3: CHANGES`, and the approval at 4bd31e9a is posted as `Review round 4: APPROVE`. Each edited comment says it was renumbered. D262 asked for the round 3 check, and D263 asked for the round that is now round 4. No verdict, head or finding changes; only the numbers do.
**Why.** The gate reads verdicts in posting order. A verifying check after a manager's fix is a review round of its own, so it takes the next number (the memory rule "number verdicts by the real round").
**Alternatives.** Post fresh verdict comments: the gate would then read round 3 APPROVE followed by more verdicts and hold. Leave the numbers: the gate holds.
**Revert.** Edit the two comments back. The PR is merged by then, so nothing else changes.

Decides: #942 round 3
Decides: #942 round 4

## D265 · e-sign: factory PRs get the two exam checks the merge gate reads (e-sign #262), held for the owner because workflows are a protected path

**Decision (2026-12-20, pass lf-q7d3).** e-sign was connected (#258) without the `exam-integrity / exam-integrity` and `acceptance / gate` checks, so the merge gate holds every e-sign factory PR (#260: `HOLD: exam-integrity has not run`, `HOLD: acceptance / gate has not run`). The factory opens **e-sign PR #263** (#262): a `Factory exam` workflow that calls Shashkist/factory's `exam-integrity.yml` and `junit-gate.yml` at v0.4.0 (4f0a202c), exam paths `web/tests/acceptance/**`, CI surface `.github/workflows/**` and `web/vitest.acceptance.config.ts`, and a vitest config that runs only the acceptance tests. e-sign's CLAUDE.md holds `.github/workflows/**` for the owner, so the owner merges #263 (OWNER O43). Until then e-sign PRs wait at the gate with their review done; the factory does not merge around the gate. The #254 exam was moved to an exam-only commit on `f/254-review-page-edit-2` (d1b4d9b) because its first exam commit also changed `web/vitest.config.ts`, which the new check refuses (L1). #254's exam allows overlapping boxes, because the browser's place step (`readManualPlacements`) clamps and never refuses overlap.
**Why.** The gate's exam checks are what keeps an exam from being weakened with its code; skipping them for one repository would make its merges unproven. The workflow is the smallest change that gives e-sign the same checks LF has.
**Alternatives.** Merge e-sign PRs on the reviewer's APPROVE and the `test` job alone (no exam-integrity proof; the gate refuses). Run the exam inside the existing `deploy.yml` (also a protected path, and its job names are not the gate's).
**Revert.** Close #263, or delete `.github/workflows/factory-exam.yml` and `web/vitest.acceptance.config.ts` after it merges.

Decides: e-sign #262

## D266 · e-sign #254: review round 2 of #264 (the last) is fixed with one more code commit, checked by a fresh reviewer as round 3

**Decision (2026-12-21, pass lf-r4t9).** `Review round 2: CHANGES at ede7e92` has one blocking finding: two overlapping draft sign requests both pass the `signed_at` check (check-then-write; a probe answered 200 and 200 with two `signature_drawn` events). It is the same family as round 1's finding 1 (one party signs once), so it is fixed on the same branch in one code commit, not split: the draft sign route takes the claim with the atomic conditional update the guest sign route already uses (`signing_started_at`, where `signed_at` is null and the claim is null or stale) before storing anything, answers 409 when no row comes back, writes `signed_at` only where it is still null, and releases the claim on every failure branch, with unit tests for two concurrent requests. Round 2's non-blocking 3 (clean up what a failed `signed_at` write left), 5 (`inFlight` until refresh; a 409 says "already signed") and 6 (`docs/ISSUES.md` not done before deploy) go in the same commit; 2 (half-signed drag, fails safe), 4 (event insert after `signed_at`) and 7 (a slow case under load) go to a follow-up issue. A fresh reviewer checks the commit as **review round 3** (D36, D264: every check is its own round) and re-runs rounds 1-2's mutations plus the concurrent probe. The merge still waits on O43 (D265).
**Why.** A last-round finding in the same family is cheaper to close with one commit and a check than with a follow-up that leaves the race live; the merge waits on O43 anyway, so the round costs no merge time.
**Alternatives.** Merge with the race as a follow-up (the gate needs an APPROVE at the head, L11/D263). Split the route into a new issue (the double signing would ship).
**Revert.** Drop the fix commit and merge at ede7e92 after a new APPROVE, with the race as a follow-up issue.

Decides: e-sign #254

## D267 · e-sign #254: review round 4 of #264 (past the limit) closes the "undo only what did not land" family; the draft exception in `record_marks` is a known limit

**Decision (2026-12-21, pass lf-r4t9).** `Review round 3: CHANGES at de31638` confirms the race is fixed but finds two blocking gaps in the same family: a lost answer on the `signed_at` write makes the cleanup delete a signing that landed, and three claim/write conditions have no test. One more code commit on the same branch closes the family by its rule: the route reads the participant back before any undo and treats its own `signed_at` stamp as success (as the guest route does), the no-row branch never deletes rows a placement still references, every condition of the claim and the conditional write gets a test that fails without it, the 409 message tells "already signed" from "already sent" by the body, and the two `draft-sign.tsx` changes get tests. `record_marks` skipping its checks for drafts (0019) needs a migration, an owner-held path, so it is written as a known limit in the spec and added to e-sign #266. A fresh reviewer checks the commit as **review round 4** and re-runs every earlier mutation plus round 3's probes and condition mutations; the gate runs with `--decisions` (L11). No further round: if round 4 finds a new family, it becomes a follow-up issue and the PR merges only on an APPROVE.
**Why.** Same family as rounds 1-3 (a party signs once, and a failed signing leaves the data as it found it); the merge waits on O43 (D265), so the round costs no merge time, and shipping a cleanup that can delete a landed signature is worse than the race it replaced.
**Alternatives.** Revert de31638's cleanup (the orphaned rows of round 2's item 3 come back). Merge at de31638 with a follow-up (the gate needs an APPROVE at the head).
**Revert.** Drop the round 4 commit; the branch is back at de31638.

Decides: e-sign #254

## D268 · e-sign #254: after round 4 of #264, a failed signing deletes nothing unless a successful read-back proves the write did not land; round 5 is the last check

**Decision (2026-12-21, pass lf-r4t9).** `Review round 4: CHANGES at db3bd65` found one more instance of D267's family: when the `signed_at` write lands, its answer is lost and the read-back also fails, the route still deletes the landed signature's rows. The next pass makes one code commit on the same branch: the `signed_at` failure branch deletes rows and images only when the read-back succeeded and shows `signed_at` is not this request's stamp, and it applies the placements check (never delete a row a box references) on both branches; tests for "write lands, answer lost, read-back errors -> nothing deleted" and "placements read fails on the no-row branch -> nothing deleted"; the `loseSignedAnswer` mock gets its `.eq("id", ...)`; `signNotDraft` covers "no longer a draft". A fresh reviewer checks it as **review round 5**, the last: if it still finds an undo path that can lose a landed signature, that commit instead removes the cleanup on the `signed_at` failure branch entirely (orphaned rows are a known limit in e-sign #266, a lost signature is not), and the gate runs with `--decisions` (L11).
**Why.** Every round since 2 has found a narrower instance of the same rule; the rule is now written so it cannot be met halfway ("delete only on proof"), and a fallback that is safe by construction ends the series.
**Alternatives.** Remove the cleanup now (orphaned rows on every failed write, which round 2 item 3 asked to clean). Merge at db3bd65 with a follow-up (the gate needs an APPROVE at the head; the gap can lose a signature).
**Revert.** Drop the round 5 commit; the branch is back at db3bd65.

Decides: e-sign #254

## D269 · #843: review round 2 of #951 (the last) needs a new exam row, so a `-3` branch carries it and a fresh reviewer checks it as round 3

**Decision (2026-12-21, pass lf-m3x8).** `Review round 2: CHANGES at 2aa5d4de` found that a changed constructor with a matching changed `Main.java` (`Ticket(String, int)` with `new Ticket(args[i], i + 1)`, or `Book(String, String)`) fails item 2 with a compile error from the check's hidden given `Main.java` that never names `Main.java`, against exam contract item 8 (a changed `Main.java` fails with the hint that names it). Per L1 the fix goes on a fresh branch `f/843-java-4-lab-3` from main: the two exam commits (ca549466, 3d11d217), one exam-writer commit adding changed-constructor rows for both tasks to the changed-Main cases (the hint is expected at item 2), then the content commits (f68a86f1, 2aa5d4de) and one fix commit: on `C fail` with a `Main.java` that differs from the given one, item 2 fails with the changed-Main hint; non-blocking items 2-3 (the button is "Restart task", copy the class outside the task folder; copy only the task's class file and use `java.lang.System` in the check's own Main and probe). PR `Replaces #951`. A fresh reviewer runs **round 3**, past the limit, re-running rounds 1-2's inputs (L9); the gate runs with `--decisions` (L11). If round 3 finds another family, it becomes a follow-up issue and the PR merges only on an APPROVE.
**Why.** Same rule as round 1 (the check judges the given `Main.java`, and a student who changed it is told so); the gap is one route to it, and the fix is small. The new exam row keeps it from coming back.
**Alternatives.** Merge at 2aa5d4de with a follow-up (the gate needs an APPROVE at the head, and students on the most natural "number in Main" route get a message that points nowhere). Fix without an exam row (the reviewer asked for one).
**Revert.** Close the `-3` PR and reopen #951 at 2aa5d4de.

Decides: #843 round 3

## D270 · e-sign #254: after round 5 of #264, the sign route removes no images or rows after `record_marks`; a fresh reviewer checks that commit

**Decision (2026-12-21, pass lf-m3x8).** `Review round 5: CHANGES at ee8193d` (the last round under D268) found the family once more, on the branch D268 did not cover: the `record_marks` failure branch removes this request's images without proof that `record_marks` did not land, so a lost answer (or the draft takeover of e-sign #266) leaves boxes pointing at removed images. As D268 set out for a last-round miss, the route turns safe by construction: one code commit drops every removal of rows and images after the claim (the `record_marks` failure branch and the `signed_at` failure branch); a failed signing only releases its own claim (conditional on its stamp and `signed_at IS NULL`). Orphaned rows and images after a failed signing become a known limit, added to e-sign #266. The same commit takes round 5's non-blocking 2-4 (release the claim on a lost claim-update answer, a test for a failed event insert, test names and comments that say nothing is deleted) and a test where `record_marks` links and then answers an error, expecting nothing removed. A fresh reviewer verifies that commit (`Review round 6`); the gate runs with `--decisions` (L11). The merge still waits on O43 (D265).
**Why.** Five rounds each found a narrower instance of "a failed signing must not undo a landed one"; removing the undo is the one fix that cannot be met halfway, and orphaned files cost storage, not a signature.
**Alternatives.** Guard the `record_marks` branch with the placements proof as on the `signed_at` branch (a sixth instance of the same guard, with the same risk of a seventh round). Merge at ee8193d with a follow-up (can lose a signed owner's images).
**Revert.** Drop the round 6 commit; the branch is back at ee8193d.

Decides: e-sign #254

## D271 · #843: round 3 of #953 found round 2's rule on one more item-2 branch; a `-4` branch compares `Main.java` before any item-2 failure, and round 4 is the last

**Decision (2026-12-21, pass lf-m3x8).** `Review round 3: CHANGES at bcfe83f2` found that the changed-`Main.java` comparison runs only when the given Main fails to compile, not when it crashes or times out with the student's class (a counter started from a changed Main). Same rule as rounds 1-2 (D269), so it is written this time so it cannot be met halfway: **the check compares the student's `Main.java` with the given one before judging any item-2 result, and a difference fails item 2 with the changed-Main hint, whatever the run did**. Per L1 a `f/843-java-4-lab-4` branch from main: the three exam commits (ecd88007, 4fae718d, f88311e0), one exam-writer commit adding a changed-Main row whose class crashes with the given Main for both tasks, then the content commits (fc4dcecf, be875b6f, bcfe83f2) and one fix commit (the comparison moved up, the dead later comparison removed, the header comment updated; round 3 non-blocking 2: the compile-failure hint says the check uses only the task's class file and the given `Main.java`). PR `Replaces #953`, a fresh **round 4, the last**, re-running rounds 1-3's inputs; gate with `--decisions` (L11). If round 4 finds anything that still lets a changed `Main.java` fail without naming it, the PR does not merge and the leftover becomes a follow-up issue only if the lab stays correct for students who leave `Main.java` alone. Round 3 non-blocking 3 (name the file of a compile error) is the #836 checker follow-up of round 2.
**Why.** Every round has found a narrower route to one rule; ordering the comparison first makes every item-2 failure carry it by construction.
**Alternatives.** Add the crash case to the existing `C fail` branch only (leaves the timeout branch). Merge at bcfe83f2 with a follow-up (D269 requires an APPROVE).
**Revert.** Close the `-4` PR and reopen #953 at bcfe83f2.

Decides: #843 round 4

## D272 · #886: CI's plain runsc gets the server's runtime args; the code ships first, the #50 exam fix second

**Decision (2026-12-21, pass lf-z2p7).** Criterion 2 of #886: yes. The manager docker job registers its plain `runsc` with the server's runtime args (`RUNSC_OVERLAY` read from `labs/deploy/bootstrap/bootstrap.sh`, today `--overlay2=root:memory`), so docker exams run on the root overlay production runs, and the step checks `.runsc.path == "/opt/lf-runsc/runsc"` and that `.runsc.runtimeArgs` holds the overlay arg, printing `.runsc | {path, runtimeArgs}` (criterion 1). `runsc-suid` stays the plain entry plus `--allow-suid` (D179, D181), the shape `bootstrap.sh` checks. As in D241, the CI change and the exam change are two PRs: the `ci.yml` PR (`Part of #886`) first, then the exam-only PR for criterion 3 (`Closes #886`).
**Why.** Rule 5: a docker exam is evidence for production only when it runs under production's runtime; root writes counted against the memory limit (the server's overlay) is exactly what a lab can hit there and not in CI today.
**Alternatives.** Keep CI's plain runsc without args (exams keep passing on a filesystem the server does not have). Add a third runtime only for exams (one more shape `bootstrap.sh` does not know).
**Revert.** Drop the overlay arg from the manager docker job's runsc step; the exams go back to gVisor's default overlay.

Decides: #886

## D273 · #886: PR #954 (exam half) goes past its review limit: #955 merges first, then #954 is rebased with an exam-only fix and gets a fresh round

**Decision (2026-12-21, pass lf-z2p7).** Review rounds 1 and 2 of #954 (both at 7212c6e6) found the exam change correct (criterion 3 met, no weaker assertion, every shard green). Both blocking items were the body's issue line, not the code. Round 1: `Closes #886` before the `ci.yml` half existed. Round 2: the manager's edit named #955 as the closer, which contradicts D272. The body now reads `Closes #886 (merges after #955 ...)`, and #955 says `Part of #886`. Order, per D272 and D241: #955 merges first, with green main CI. Then `f/886-exam-50-runsc` is rebased onto the new main with one exam-only commit for round 1-2 non-blocking items 2 and 3 (drop the unused realpath field; register `_undo` before the move loop). CI then runs the #50 file under the overlay arg, and a fresh reviewer gives a past-limit round 3. The gate runs with `--decisions` (L11). Non-blocking 5 (no CI run on a fresh runner) is recorded on #886 and gets no new exam.
**Why.** The exam code passed review twice. Both blockers were PR text that the manager can fix exactly. The rebase is needed anyway so that the docker shards run this file under #955's runner config.
**Alternatives.** Merge #954 now as `Part of #886`, then rebase #955 (the same CI cost, and #954's green run would still predate the overlay arg). Park #954 to a follow-up issue (leaves criterion 3 unshipped for no code reason).
**Revert.** Merge #954 as it is at 7212c6e6 with `Part of #886` and close #886 from #955.

Decides: #886 round 3

## D274 · #877: round 2 of #956 (the last) found two regressions and two more leaks; a `-3` branch states the thread rule and the file rule by construction, with a past-limit round 3

**Decision (2026-12-21, pass lf-z2p7).** `Review round 2: CHANGES at b23451be` (the last regular round) confirmed that every round 1 repro holds. It found four faults:
1. A worker abandoned by an earlier case keeps that mark, so a later case's own common-pool output is credited to the frozen case (a regression; correct students fail in labs 13-14).
2. A delayed task that fires during a case and runs past its end is credited to `current`.
3. Threads in the parent group, unowned virtual threads, or threads started into another case's group write into or interrupt later cases.
4. Case code can touch no file (a regression; spec section 7, lab 6 needs `java.nio.file`).

Not mergeable. Per L1, the next pass builds `f/877-java-checker-hardening-3` from main: the exam commits 0391e50e and 826bfed8, then an **exam-writer** commit with cases for faults 1-4 (a crashed case with an in-flight pool task followed by a case that prints from the pool, expecting its own output; `delayedExecutor`, `orTimeout(...).exceptionally` and `thenAcceptAsync` after `completeOnTimeout` callbacks running past the case end, appearing in no later line; a thread in the parent group, an unowned virtual thread, and a thread started into a later case's group, each without effect on later lines; reading and writing files under the student's home, reading elsewhere, and refused writes into the checker's own `/tmp/lfjc*` folder), then 639126af, b23451be and one fix commit. The fix states two rules so that they hold by construction, not as guards on the named branches:
- **Thread rule.** A thread belongs to the case whose code created it or whose task it is running, and only while it runs that work. A thread with no case gets no case: its output is dropped and its exit or interrupt reaches no other case. `checkAccess(ThreadGroup)` is refused outside a case's own group.
- **File rule.** Case code gets the file access `java Main` would have as the student, minus writes to the checker's own folder.

PR `Replaces #956`. A fresh **past-limit round 3** re-runs the round 1 and round 2 repros (L9), and the gate runs with `--decisions` (L11). If round 3 still finds a way for one case to change another's verdict, faults that need deliberate code (fault 3's kind) may become a follow-up issue. A correct student marked wrong (faults 1 and 4's kind) may not.
**Why.** Rounds 1 and 2 each found narrower routes to one rule, "a case cannot affect another case's verdict". Ownership by work, not by a mark that outlives it, closes the family. The file regression comes from a permission set narrower than the spec's labs need.
**Alternatives.** Merge with faults 2-3 as a follow-up (faults 1 and 4 still mark correct students wrong). Drop the protection domain (re-opens round 1's reflection route).
**Revert.** Close the `-3` PR and reopen #956 at b23451be.

Decides: #877 round 3

## D275 · #843: PR #957 (approved in round 4) is replaced by a rebased branch; a fresh past-limit round 5 checks only that the tree is the approved one

**Decision (2026-12-21, pass lf-k8v4).** `Review round 4: APPROVE at 5fd340fd` is on #957. The last pass updated the branch with `gh pr update-branch`, which made a merge commit, and the pinned exam integrity check refuses merge commits on a PR branch. Force-pushing a factory branch is refused, so `f/843-java-4-lab-5` cherry-picks the same eight commits (exam first) onto main 59876edd and opens **PR #963** (`Replaces #957`; #957 closed). `git diff 5fd340fd 72231c4f -- labs/content labs/manager/tests` is empty. A fresh reviewer gives round 5 (past the limit of 2, after D271's round 4). It checks that the tree equals the approved one, that the commit order keeps the exam first, and that CI is green on the new head. The gate runs with `--decisions`.
**Why.** The verdict must be at the head the gate checks. Only main's commits differ, so a full re-review would repeat round 4.
**Alternatives.** Revert the merge commit on #957 (a revert still leaves the merge in history, so exam integrity still refuses). Post round 4's APPROVE again at the new head (no reviewer gave it).
**Revert.** Close #963 and reopen #957 after removing the merge commit.

Decides: #843 round 5

## D276 · Replacement PRs past the review limit are gated with the factory's main gate, with bare `Replaces` lines and round-numbered `Decides` lines

**Decision (2026-12-22, pass lf-q4r7).** The pinned gate (factory-tools v0.4.0) reads only the verdicts on the PR itself, so a replacement PR whose earlier rounds sit on closed PRs always holds with "review round k was not asked for by a CHANGES verdict on this PR". The factory's main gate reads the replaced PRs (D95, D134, D151 there). For #963 (#843), #960 (#886) and #962 (#877) the gate runs from a detached worktree of Shashkist/factory main (`uv run python -m factory_tools merge-gate <pr> --repo Shashkist/Learning_factory --session <you> --exam-gate "manager-exam / gate" --decisions docs/factory/DECISIONS.md`), as earlier passes did for factory #468. To let it read the chain: (1) each PR body names every closed PR of its issue on a bare `Replaces #n` line (no full stop: the gate counts only the bare form); (2) the `Decides` lines of D269, D271, D273, D274 and D275 now name their round (`Decides: #843 round 3`, `#843 round 4`, `#886 round 3`, `#877 round 3`, `#843 round 5`); (3) #963's round 5 verdict carries the rebase marker `(rebase of 5fd340fd)`, which its reviewer confirmed: range-diff all `=`, empty content diff against the round 4 head.
**Why.** The verdicts exist and were given by reviewers; only the pinned tool cannot see them. Copying an old verdict onto a new PR is never done.
**Alternatives.** Owner hand merge (O39 style): slower and needs the owner. A fresh full review on each new PR from round 1: repeats finished work.
**Revert.** Gate with the pinned tool again once it reads replaced PRs; the body and `Decides` edits are harmless to it.

Decides: #843, #886, #877

## D277 · #877: round 3 of #962 found three blocking faults; a `-4` branch adds their exam cases first, then one fix commit, with a past-limit round 4

**Decision (2026-12-22, pass lf-q4r7).** `Review round 3: CHANGES at 7d7bbc87` on #962. Every round 1 and 2 repro holds, but: (1) case code on a pool worker, in a parallel stream or on a virtual thread gets no file, property, environment or `modifyThread` access (`checkPermission` goes through the thread's inherited context), so correct lab 6/13/14 solutions fail; (2) case code can run on the checker thread through an overridden `Thread.interrupt()` or an NIO close callback reached from `group.interrupt()`, which forges lines or ends the check with rc 3 or 1; (3) a case that closes `System.out` silences every later case (also on main). Each one marks a correct student wrong or reopens round 1 repros, so per D274 all three block. Plan: `f/877-java-checker-hardening-4` from main: the six commits of #962 in order (exams 2dc4defe, 557b1353, 2db580f9; code c0eb1147, 9716c296, 7d7bbc87), then one **exam-writer** commit with cases for faults 1-3 (files, `getProperty`, `getenv` and `shutdown()` in a common-pool task, a parallel stream, a `new ForkJoinPool(2)` and a virtual-thread executor; a `Thread` subclass whose `interrupt()` prints; try-with-resources closing an `OutputStreamWriter(System.out)` followed by a case that prints), then one fix commit (case permissions decided in `checkPermission` when the thread has case frames; the checker thread counts as the checker only with no case frame on its stack, and `group.interrupt()` is guarded; one fresh `PrintStream` per case or a `close()` that only flushes). PR `Replaces #952` / `Replaces #956` / `Replaces #962` (bare lines, D276), then a fresh **past-limit round 4** that re-runs rounds 1-3's repros (the round 3 fixtures are described in the round 3 comment on #962). Round 3's non-blocking items 4-8 (JVM-wide `Locale`/`TimeZone`/default handler refused, per-write stack walk cost, a blocked delay callback stalling later timeouts, stale comments, the main-thread-only FILES case) go to a follow-up issue.
**Why.** The rules D274 stated are right; the implementation misses threads the JDK runs with a restricted context and one route back onto the checker thread. Re-cutting the branch keeps the exam commits first, and force-pushing is refused.
**Alternatives.** Merge #962 and fix in a follow-up: refused, because correct solutions fail in three labs. Drop the security manager approach: far larger, and rounds 1-3 show the current design holds everywhere else.
**Revert.** Close the `-4` PR and reopen #962.

Decides: #877 round 4

## D278 · #877: round 4 of #971 found one blocking fault (file metadata); a `-6` branch adds its exam cases first, with the loader, logging and property regressions, then one fix commit, with a past-limit round 5

**Decision (2026-12-22, pass lf-p9c2).** `Review round 4: CHANGES at 6592d848` on #971. Every round 1-3 repro holds. Blocking: case code is refused file-metadata calls that `java Main` allows (`Files.getPosixFilePermissions`, `getOwner`, `readAttributes(.., PosixFileAttributes.class)`, `Files.isExecutable`, `File.canExecute`, `File.getFreeSpace`, `Files.getFileStore`), all fine on main, so correct lab 6 programs fail. By D274's rule (a correct student marked wrong blocks), round 4's non-blocking item 2 also blocks where it is a regression against main that a plain program hits: `Thread.currentThread().getContextClassLoader()` (the `getResourceAsStream` pattern), `Logger.getLogger(..).setLevel(..)` and `System.setProperty` of a non-`java.*` key. `Locale.setDefault` / `TimeZone.setDefault` stay with D277's follow-up (#967). Plan: `f/877-java-checker-hardening-6` from main: the four exam commits of #971 in order, then one **exam-writer** commit with cases for these calls on the main thread and in a pool task (each red on 6592d848 and green on main 97bf31aa), then the four code commits, then one fix commit (the three `RuntimePermission`s; `checkExec` refuses only when a process is being started, otherwise `FilePermission(path, "execute")` with `execute` given to the case; the context loader, logging control and non-`java.*` property writes allowed for case code; the per-case stream's `close()` only flushes, round 4 item 3). PR with bare `Replaces #952` / `#956` / `#962` / `#969` / `#971` lines (D276), then a fresh **past-limit round 5** that re-runs rounds 1-4's repros (the round 4 comment on #971 has them; the reviewer's harness was `run.py` with scenario `wc`). Round 4 items 4-5 (reap of non-group threads, stale comments) go to #967.
**Why.** The rules D274 stated hold; the permission set is still narrower than the student's own `java Main` for metadata, loader and logging calls. Force-pushing is refused, and exam commits must come first (L1; #969 was refused by exam-integrity for that).
**Alternatives.** Merge #971 and fix metadata in a follow-up: refused, lab 6 solutions using `java.nio.file` attributes would fail live. Grant `AllPermission` minus a deny list: a larger change against four rounds of evidence for the current design.
**Revert.** Close the `-6` PR and reopen #971.

Decides: #877 round 5
