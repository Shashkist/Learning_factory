# Lessons

The ledger of what went wrong or nearly did, one entry per root cause. Read it at the start of a pass: `factory-tools lessons list --orient`. A repeat of a known cause adds to its count (`factory-tools lessons add` does it); it does not make a new entry. Rules are written in the factory's own tool format; `factory-tools lessons check` validates this file.

Migrated on 2026-12-01 from the "Lessons" lines of `docs/factory/STATE.md` and from `history.md` (Shashkist/factory#167). Dates are the migration date. At most 25 entries are kept; the rest is in the closing paragraph. Retro 1 (`docs/factory/retros/2026-12-02.md`) reviewed every entry: an entry still `prose only` at retro 2 has stayed prose for two retros and becomes an action item.

## L1 · An exam commit after a code commit fails exam integrity
date: 2026-12-01
cause: exam-commit-after-code
root cause: The exam-integrity check refuses any exam change that comes after non-test code on a branch, and a review round that needs new exam cases is stacked on the old branch. The check counts `docs/factory/DECISIONS.md` as code, so an exam commit that comes after a decision commit trips it too.
what happened: Review rounds on several PRs added exam commits on top of code commits. The check went red each time and the PR was rebuilt as a `-2` branch with the exam first. D187 amendment 2 records the same refusal for exam commits that landed after bootstrap code. In Shashkist/factory#211 a decision commit written before an exam commit was refused the same way; the branch was rebuilt exam commits first, then decisions, then code.
links: #499, #505, D187, D198, Shashkist/factory#211
rule: When a review needs a new exam case, start the `-2` branch at once: exam commits first (and exam corrections), then decision and code commits. Before pushing, check the order by hand: the local `scripts/ci/exam_integrity.py` counts only `labs/` paths as code, so it does not see a decision commit before an exam commit.
enforced by: detected by the pinned reusable exam-integrity check in CI (job exam-integrity, every non-exam path counts as code), after the fact; the local script misses the decisions file
status: open
count: 6

## L2 · A fake that differs from the real thing makes a green exam worthless
date: 2026-12-01
cause: fake-differs-from-real
root cause: Exam fakes (a backend, a lab, a `gh` call) invent a shape or drop a refusal the real code has, so the exam passes against the fake and says nothing about production.
what happened: A fake lab used lesson numbers outside its module range and the loader dropped every lab. A fake backend accepted an ID the real rule refuses. A corrected fake lost its wrong-repository refusal.
links: #129, #430, Shashkist/factory#40
rule: Before trusting an exam, load its fixtures with the real loader or run the new command read-only against real data. When a fake is corrected, ask what it used to refuse.
enforced by: prose only
status: open
count: 5

## L3 · An exam that asserts too little lets wrong code pass
date: 2026-12-01
cause: exam-asserts-too-little
root cause: Exams pin the happy case, text that appears anywhere, or a state that production never has, so a reversed or mutated behaviour still passes.
what happened: A snapshot-age label was still on screen 36 minutes later because no case moved the clock. A trusted-proxy log line was wrong in production because every case started from a clean cache. Loose regexes let five reversed docs statements pass.
links: #481, #530
rule: Ask the exam-writer for a mutation check. Anything that shows an age needs a case where time passes. Start from the state production is in. Assert on the refusal's own lines, not on a name that every report line prints.
enforced by: prose only
status: open
count: 5

## L4 · Heavy runs on the laptop collide or outlive the step that started them
date: 2026-12-01
cause: laptop-heavy-runs
root cause: A full manager suite or docker exam takes 20 minutes to 2 hours, needs Docker Desktop running, and fails under contention when two run at once.
what happened: Three suites in parallel were killed at 10 minutes. An implementer started the whole manager suite and could not stop it. Two full docker runs at once failed with `GET /items answered 0`. Docker Desktop was down at pass start more than once.
links: #754, #761, #777
rule: Start Docker Desktop before dispatching. Tell every implementer to run only the issue's exam file, with `-o addopts=""` for docker cases, and stagger full docker runs.
enforced by: prose only
status: open
count: 5

## L5 · A CI-surface change and its exam cannot share a PR
date: 2026-12-01
cause: ci-surface-and-exam-two-prs
root cause: Exam integrity keeps the exam and the CI scripts apart so one PR cannot weaken the judge and the test together, and an exam that pins a number the code changes is red in one order or the other.
what happened: The shard-count change needed a transitional exam that accepts 4 or 8. The incident-gate script had to move out of `scripts/ci/`.
links: D181, D204, D217, D257
rule: Plan two PRs from the start for `ci.yml` and `scripts/ci` changes: the CI change first, then its exam. Use a transitional exam for a pinned number.
enforced by: detected by the pinned reusable exam-integrity check in CI with `ci-paths`, which refuses the mixed PR; the two-PR plan itself is prose
status: enforced
count: 4

## L6 · Merged docker cases can turn main red with no failed test
date: 2026-12-01
cause: docker-shard-budget
root cause: The docker shards have a time budget; added cases, runner queueing and uneven packing push a shard past it, and the job stops with zero failures.
what happened: Main CI went red on two commits when docker shards stopped at the budget (incident #760). Three labs merged in one pass and overran it together.
links: #760, #761, D217
rule: Before merging a lab, compare main's slowest shard with the budget. Keep headroom, not only better packing. After the last merge of a pass, check main CI before stopping.
enforced by: prose only (scripts/ci/docker_shards_gate.py checks shard presence and manifests, not the budget or headroom)
status: open
count: 3

## L7 · A docker exam that skips can never go green
date: 2026-12-01
cause: docker-exam-skip
root cause: The junit gate refuses any skipped case, so a docker exam that calls `pytest.skip` blocks the PR forever.
what happened: An exam-writer left a skip in a docker case; the gate refused it until the case was rewritten.
links: #243, #687, D218
rule: Grep new exams for `skip` before the code is built.
enforced by: detected by scripts/ci/junit_gate.py, which refuses the skipped case after the fact
status: enforced
count: 2

## L8 · gVisor differs from runc in ways the laptop never shows
date: 2026-12-01
cause: gvisor-differs-from-runc
root cause: Local docker runs use runc; student python hitting memory limits, directory renames and root capabilities behave differently under gVisor.
what happened: Student python writing 200 MB took a check down under a 256 MB container. A lazy directory scan saw its own renames. A `ss -p` alternative failed because the lab root has no ptrace capability.
links: #687, #688, #765, D209
rule: Local runc green is not evidence for these. Cap student python with `ulimit -v 98304`, collect directory listings before changing them, and only offer exam alternatives the lab's real root can do.
enforced by: prose only
status: open
count: 3

## L9 · A review fix can bring its own regression
date: 2026-12-01
cause: review-fix-regression
root cause: A fix for a finding is checked against the new repro only, so it can hide something the old code did right, or drop a guard.
what happened: Round 2 of the lessons-ledger tool found the trailer fix hid entries. A corrected fake lost its refusal. A parser fix accepted `>&-` and `>&$fd` as quiet.
links: Shashkist/factory#195, Shashkist/factory#40
rule: Have the last-round reviewer re-run the previous version's failing inputs as well as the new repros, and ask for the general rule, not only the instance.
enforced by: prose only
status: open
count: 3

## L10 · Rebase a PR onto a moved main before its last review
date: 2026-12-01
cause: rebase-before-last-review
root cause: The merge gate refuses any round after a past-limit approval, so a rebase after the last review has no path.
what happened: A PR approved at its last round needed a rebase and had to be re-opened as a new PR. The fix was to rebase first, then review the rebased head. The CI-round limit counts code commits, so many small fix commits can hold an approved PR.
links: Shashkist/factory#154, D195
rule: When two PRs touch the same file, rebase the second before its last-round reviewer runs. Squash fixes into few code commits.
enforced by: prose only
status: open
count: 3

## L11 · The installed gate lags the decisions
date: 2026-12-01
cause: pinned-gate-lags-decisions
root cause: The pinned release of the merge gate does not read newer decision forms (`Decides:` lines, `Part of #n`), so it holds a PR that a decision already allows.
what happened: Past-limit rounds were held even with a decision entry. Step PRs without `Closes #n` were held, again on 2026-12-02 until a decision allowed them. The manager decided past the limit and recorded it.
links: Shashkist/factory#188, D203, D212, D232
rule: Run the gate from factory main with `--decisions` for a decided past-limit round, and record the gap as an issue plus a follow-up instead of a third re-sequence.
enforced by: prose only
status: open
count: 5

## L12 · Nobody checked the clock while a step was stalled
date: 2026-12-01
cause: clock-not-checked
root cause: A stalled reviewer or implementer sends no event, so the pass keeps waiting and the time limit passes unnoticed.
what happened: One pass lost about 3.5 hours and another about 2 hours before the manager looked at the clock. Both ended far past the limit with one merge. Retro 1 found the laptop in standby inside both gaps (L25).
links: Shashkist/factory#159, #784
rule: Check the clock after every notification and before every new step, not only at dispatch.
enforced by: prose only
status: open
count: 3

## L13 · An exam-writer that cannot replay its cases ships impossible ones
date: 2026-12-01
cause: exam-writer-no-real-replay
root cause: Docker exam cases written without running them against the real term image assert things the tools do not do.
what happened: An exam-writer shipped cases no lab could pass (`git ls-files` lists staged files; a helper stripped a leading space), costing two exam-only round trips. A pass where exam-writers replayed against a prototype lab went green on the first full run.
links: #778, D220
rule: Ask exam-writers to replay every setup-shape assertion against real tools in the image before committing, and start Docker first so they can.
enforced by: prose only
status: open
count: 3

## L14 · An exam pin is claimed, not checked
date: 2026-12-01
cause: exam-pin-unchecked
root cause: A plan or decision says older exams pin a value (or that a table fits) without a grep, and the exams turn out to allow more or to hold old values.
what happened: "The budget is pinned by older exams" was wrong: two greps showed ranges, so the fix was four lines. A table decision left old exam fixtures with the old values. The v0.3.0 pin-move plan named one commit and missed the one-SHA exams and the switch-kit exam, so its PR went red and two extra PRs came first.
links: D191, D217, D227, D228
rule: Grep the exams for the old values before planning an exam round trip or saying every lab fits.
enforced by: prose only
status: open
count: 4

## L15 · Invisible bytes in text files break exams
date: 2026-12-01
cause: control-bytes-in-text
root cause: A Windows path with `\f` or `\b` written through a shell heredoc or a Python string becomes a form feed or backspace byte, and `splitlines()` or a regex then misbehaves.
what happened: A form-feed byte in OWNER.md dropped a line and failed the #614 exam on the first PR that ran it. Backspace bytes in an exam regex re-sequenced one PR. A form feed landed in a worktree path in the state file.
links: #614, D196
rule: Write files with the file tool, not a heredoc or a Python string. Check new exam files with `grep -c` for control bytes. A docs-only commit can still break an exam that reads the doc.
enforced by: prose only
status: open
count: 4

## L16 · A commit with a path list drops a staged exec bit on Windows
date: 2026-12-01
cause: exec-bit-lost-on-windows
root cause: With `core.fileMode=false`, `git commit -- <paths>` re-reads the working tree and drops a staged `--chmod=+x`.
what happened: Two implementers shipped 100644 scripts while reporting 100755; CI went red on "is not executable".
links: #683
rule: Commit the index without a pathspec and check `git ls-tree` for mode 100755.
enforced by: prose only
status: open
count: 2

## L17 · Local checks pass where CI's checkout differs
date: 2026-12-01
cause: local-env-differs-from-ci
root cause: The laptop has things CI does not (a shallow clone has no old commits, a stray `node_modules` above the worktree, a profile read from the working directory), so a local green hides a CI red.
what happened: An exam that needed a commit in the clone failed in CI's shallow checkout. A stray `@types/node` let a spec type-check locally. Adding a profile changed every tool that reads it from the working directory.
links: Shashkist/factory#186, Shashkist/factory#193
rule: No exam may need git history that a shallow checkout lacks. After adding a profile, run the tool exams, not only the profile exam.
enforced by: prose only
status: open
count: 3

## L18 · A guard unit test that never failed guards nothing
date: 2026-12-01
cause: guard-test-never-red
root cause: A unit test added with a fix is checked only against the fixed code, so it can pass on the old code as well and pin nothing.
what happened: The pass that merged factory#163 recorded the rule: a unit test added as a guard must fail on the old code, so the reviewer reverts the fix and runs it.
links: Shashkist/factory#163
rule: For every guard unit test, revert the fix and run it: it must fail on the old code. Ask the reviewer to do it.
enforced by: prose only
status: open
count: 1

## L19 · An exam that pins a commit shape blocks the right fix
date: 2026-12-01
cause: exam-pins-commit-shape
root cause: An exam that demands "one commit, exactly these files" tests how the work was packaged, so it rejects a correct change that is packaged differently.
what happened: Such a pin blocked the right fix, an exam-only starter commit in the user's repository, in the setup work.
links: Shashkist/factory#131
rule: Write exam contracts for outcomes (what the user sees, what the file holds), not for commit shapes.
enforced by: prose only
status: open
count: 1

## L20 · A piped command hides its exit code, and older exams read touched files
date: 2026-12-01
cause: pipe-hides-exit-code
root cause: In `cmd | tail -1 && next` the exit code is the pipe's last command, so a failing linter or test is not seen; and an exam written earlier can read a file the new change touches.
what happened: A ruff error slipped into a commit behind `| tail -1`. Two PRs went red in CI on older exams that read `docs/tools.md` headings and the station order.
links: Shashkist/factory#14, Shashkist/factory#18
rule: Do not chain on a piped command; check the exit code of the command itself. Run every older exam that reads a file you touch before pushing.
enforced by: prose only
status: open
count: 2

## L21 · A removed exam file takes along the cases that import from it
date: 2026-12-01
cause: removed-exam-takes-importers
root cause: When an exam file is deleted, every case in other files that imports from it goes too, and a clean collection does not show what those cases covered.
what happened: The pass that removed the ported gate scripts (#739) recorded the rule: check what each removed case depended on, not only whether it fails at collection.
links: #739
rule: Before removing an exam file, list what imports from it and what each removed case covered.
enforced by: prose only
status: open
count: 1

## L22 · One green local run does not clear a timeout or hang case
date: 2026-12-01
cause: hang-case-run-once
root cause: A check whose result depends on timing or a hanging script can pass a full local run once and still crash on a fraction of runs.
what happened: A full local exam run passed (166 cases) while a check crash fired 6 times in 9 in the python-6 lab.
links: #687
rule: Repeat the timeout and hang cases a few times before calling a check done.
enforced by: prose only
status: open
count: 1

## L23 · A cap placed after the bytes are collected caps nothing
date: 2026-12-01
cause: cap-after-collect
root cause: Output limited after `$(...)` has already gathered it still costs the memory; only a limit inside the process that produces the bytes protects the check.
what happened: The pass that merged the net-diag lab (#680) recorded the rule that every capped reader must cap inside the process that produces the bytes.
links: #680
rule: Cap inside the process that produces the bytes (`head -c`, a read limit, `ulimit`), not after collection.
enforced by: prose only
status: open
count: 1

## L24 · A resume list in the state file overrides the pick order
date: 2026-12-02
cause: resume-list-overrides-pick
root cause: Each pass wrote its next picks into the state file's resume list, and the next pass followed that list instead of the pick order of skill step 3.
what happened: For a day and a half every pass followed the previous pass's resume list and claimed only p2 lab issues, while six p1 issues of the factory repository waited and none of them closed.
links: D225, Shashkist/factory#141
rule: The resume list holds in-flight work only (an open PR, a pushed branch with a claim note). Every new claim is the first line of factory-tools pick, and the pick lines go into the orient progress event.
enforced by: prose only
status: open
count: 1

## L25 · A laptop that sleeps during a pass looks like a timeout or a stalled worker
date: 2026-12-02
cause: laptop-sleeps-mid-pass
root cause: The laptop runner blocks idle sleep only, so a lid or power standby still pauses a pass. The runner counts awake time only, so the paused pass is neither stopped nor marked, and after wake every worker's stream hits its watchdog and reads as a stuck worker.
what happened: On 2026-11-15 a sleeping laptop made the runner call a timeout on wall-clock time, stop its job but not the manager, and start a second manager in the same worktree (fixed the same day: awake time only, kill the process tree, one manager). On 2026-11-30 two passes lost about 2 h and 3.5 h to what the state file called stalled reviewers and an implementer, and on 2026-12-01 a pass went silent with no state note; the laptop's power log shows standby inside each gap (retro 1, docs/factory/retros/2026-12-02.md).
links: https://github.com/Shashkist/Learning_factory/commit/05004e4, https://github.com/Shashkist/Learning_factory/commit/b6cff30, #784, Shashkist/factory#159, https://github.com/Shashkist/Learning_factory/blob/main/docs/factory/STATE.md
rule: When a worker's stream breaks, check the clock and whether the laptop slept before calling it a stall; re-dispatch at once after a standby instead of waiting. Leave the laptop plugged in and awake during a pass.
enforced by: prose only (the runner blocks idle sleep and counts awake time only, but nothing marks a standby or re-dispatches after it)
status: open
count: 5

## L26 · Updating a PR branch with a merge commit breaks exam integrity
date: 2026-12-05
cause: update-branch-merge-commit
root cause: Skill step 3 says to rebase the second PR onto the new default branch, but the only rebase the factory may push is a new branch; GitHub's merge-style update looks like a safe substitute and is not. The PR was CLEAN and needed no update at all.
what happened: Pass lf-v9t4 brought the approved factory PR #413 up to date with main through GitHub's Update branch (merge commit 8f17439) to merge it one at a time after #414. The pinned exam-integrity check refuses merge commits on a PR branch, the head went red, and restoring the approved head needs a history rewrite the factory may not do, so the PR was parked on the owner (O40).
links: Shashkist/factory#413
rule: Never update a factory PR branch with a merge. When the second PR shows CLEAN after the first merges, run the gate and merge it as it is; when it conflicts, rebuild it on a -2 branch.
enforced by: prose only (exam-integrity catches it after the fact)
status: enforced
count: 1

## Summary

Lessons not kept as entries, each seen once or twice, mostly in `docs/factory/STATE.md` and `history.md`. Reviewers that probe hostile values of every new env var found a sandbox escape the exam never tried. A throttled publisher must never drop the last state; coalesce events. A shared worktree shares HEAD: check the branch before any commit another session could push. A red CI run can be an upload reset after the tests passed: read the failed step first. A reviewer who asks which run a dispatch really replaces finds holes a decision wrote in. A stale check run from before a close and reopen reads as current. Journal commits to main while a workflow PR waits make the branch stale: hold them. Never type a SHA into a verdict, paste it from `gh pr view --json headRefOid`. A stacked PR is closed, not retargeted, when its base branch is deleted: retarget first. Dispatch the reviewer while CI runs, and keep every wait busy with the next branch. Approvals for secrets are given once, explicitly, and the script prints only names. The private image registry cannot be pulled from the laptop, so live image evidence comes from CI and the Deploy smoke.
