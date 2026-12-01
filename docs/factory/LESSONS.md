# Lessons

The ledger of what went wrong or nearly did, one entry per root cause. Read it at the start of a pass: `factory-tools lessons list --orient`. A repeat of a known cause adds to its count (`factory-tools lessons add` does it); it does not make a new entry. Rules are written in the factory's own tool format; `factory-tools lessons check` validates this file.

Migrated on 2026-12-01 from the "Lessons" lines of `docs/factory/STATE.md` and from `history.md` (Shashkist/factory#167). Dates are the migration date. At most 25 entries are kept; the rest is in the closing paragraph.

## L1 · An exam commit after a code commit fails exam integrity
date: 2026-12-01
cause: exam-commit-after-code
root cause: The exam-integrity check refuses any exam change that comes after non-test code on a branch, and a review round that needs new exam cases is stacked on the old branch.
what happened: Review rounds on several PRs added exam commits on top of code commits. The check went red each time and the PR was rebuilt as a `-2` branch with the exam first.
links: #499, #505, D195, D198
rule: When a review needs a new exam case, start the `-2` branch at once: exam commits first, then the code commits. Run `scripts/ci/exam_integrity.py origin/main HEAD` before pushing.
enforced by: scripts/ci/exam_integrity.py (CI job exam-integrity)
status: enforced
count: 5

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

## L4 · Heavy runs on the laptop collide or outlive the agent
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
links: D181, D204, D217
rule: Plan two PRs from the start for `ci.yml` and `scripts/ci` changes: the CI change first, then its exam. Use a transitional exam for a pinned number.
enforced by: scripts/ci/exam_integrity.py
status: enforced
count: 3

## L6 · Merged docker cases can turn main red with no failed test
date: 2026-12-01
cause: docker-shard-budget
root cause: The docker shards have a time budget; added cases, runner queueing and uneven packing push a shard past it, and the job stops with zero failures.
what happened: Main CI went red on two commits when docker shards stopped at the budget (incident #760). Three labs merged in one pass and overran it together.
links: #760, #761, D217
rule: Before merging a lab, compare main's slowest shard with the budget. Keep headroom, not only better packing. After the last merge of a pass, check main CI before stopping.
enforced by: scripts/ci/docker_shards_gate.py
status: enforced
count: 3

## L7 · A docker exam that skips can never go green
date: 2026-12-01
cause: docker-exam-skip
root cause: The junit gate refuses any skipped case, so a docker exam that calls `pytest.skip` blocks the PR forever.
what happened: An exam-writer left a skip in a docker case; the gate refused it until the case was rewritten.
links: #243, #768
rule: Grep new exams for `skip` before the code is built.
enforced by: scripts/ci/junit_gate.py
status: enforced
count: 2

## L8 · gVisor differs from runc in ways the laptop never shows
date: 2026-12-01
cause: gvisor-differs-from-runc
root cause: Local docker runs use runc; student python hitting memory limits, directory renames and root capabilities behave differently under gVisor.
what happened: Student python writing 200 MB took a check down under a 256 MB container. A lazy directory scan saw its own renames. A `ss -p` alternative failed because the lab root has no ptrace capability.
links: D181, #654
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
what happened: Past-limit rounds were held even with a decision entry. Step PRs without `Closes #n` were held. The manager decided past the limit and recorded it.
links: Shashkist/factory#188, D203, D212
rule: Run the gate from factory main with `--decisions` for a decided past-limit round, and record the gap as an issue plus a follow-up instead of a third re-sequence.
enforced by: prose only
status: open
count: 4

## L12 · Nobody checked the clock while an agent was stalled
date: 2026-12-01
cause: clock-not-checked
root cause: A stalled reviewer or implementer sends no event, so the pass keeps waiting and the time limit passes unnoticed.
what happened: One pass lost about 3.5 hours and another about 2 hours before the manager looked at the clock. Both ended far past the limit with one merge.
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
links: #776, #782
rule: Ask exam-writers to replay every setup-shape assertion against real tools in the image before committing, and start Docker first so they can.
enforced by: prose only
status: open
count: 3

## L14 · An exam pin is claimed, not checked
date: 2026-12-01
cause: exam-pin-unchecked
root cause: A plan or decision says older exams pin a value (or that a table fits) without a grep, and the exams turn out to allow more or to hold old values.
what happened: "The budget is pinned by older exams" was wrong: two greps showed ranges, so the fix was four lines. A table decision left old exam fixtures with the old values.
links: D191, D217
rule: Grep the exams for the old values before planning an exam round trip or saying every lab fits.
enforced by: prose only
status: open
count: 3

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

## Summary

Lessons not kept as entries, each seen once or twice, mostly in `docs/factory/STATE.md` and `history.md`. Reviewers that probe hostile values of every new env var found a sandbox escape the exam never tried. A throttled publisher must never drop the last state; coalesce events. A shared worktree shares HEAD: check the branch before any commit another session could push. A red CI run can be an upload reset after the tests passed: read the failed step first. A reviewer who asks which run a dispatch really replaces finds holes a decision wrote in. A stale check run from before a close and reopen reads as current. Journal commits to main while a workflow PR waits make the branch stale: hold them. Never type a SHA into a verdict, paste it from `gh pr view --json headRefOid`. A stacked PR is closed, not retargeted, when its base branch is deleted: retarget first. Dispatch the reviewer while CI runs, and keep every wait busy with the next branch. Approvals for secrets are given once, explicitly, and the script prints only names. The private image registry cannot be pulled from the laptop, so live image evidence comes from CI and the Deploy smoke.
