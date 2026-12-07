# Java course: implementation plan

> **For the factory:** each task below is one GitHub issue and one PR, built the usual way: exam-writer → implementer → CI → reviewer → merge → deploy → smoke → close. The exam-writer turns each task's **Tests** list into acceptance tests; the implementer works test-first. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a second course, Java (16 labs), for a separate class that signs in with a username and a shared class password, ready for the first lesson on about 2026-12-21.

**Architecture:** the existing lab platform gets a course per lab and per class, a second sign-in kind, theory and hint files, and a third lab image `java` with a one-JVM checker. Java labs are ordinary lab folders under `labs/content/java/`, checked by `check.sh` scripts that call the checker.

**Tech stack:** FastAPI manager (`labs/manager`), React + Vite web (`labs/web`), PostgreSQL migrations, Docker images (`labs/images`), OpenJDK 21, Maven (offline), JUnit 5, H2, Hibernate 6.

**Spec:** `docs/superpowers/specs/2026-12-07-java-course-design.md` (approved by the owner 2026-12-07). Read it with this plan.

## Global constraints

- Courses: `multi-engineering` (default when `course:` is missing) and `java`.
- Java lesson plan: modules 1-7, lessons 1-16: `{1: (1, 3), 2: (4, 6), 3: (7, 8), 4: (9, 10), 5: (11, 12), 6: (13, 14), 7: (15, 16)}`.
- Username: `^[a-z][a-z0-9._-]{2,31}$` after stripping spaces and lowercasing. Stored only as a keyed hash of `u:<username>` in `students.id_hash`; never logged, never stored plain (rule 7).
- Java image limits: memory 384 MB by default, a lab may set `memory_mb` up to 512; CPU 1, a lab may set `cpus: 2`; admission cap `LF_MAX_JAVA` default 6; memory reserve `LF_MEM_RESERVE_MB` stays 1500.
- `check_timeout_s`: 20 by default, a lab may set up to 40; task show stays under nginx's 60 s.
- Every lab and text in English and Hebrew; code, identifiers and compiler output stay English.
- Theory, hint and explanation style: the six rules of spec P3, checked by the reviewer.
- No load test on the production server; capacity is measured in CI.
- Rules of `CLAUDE.md` hold (owner's services first, no secrets, no attribution, minimal student data, lab isolation).
- Dates: tasks 1-9 and labs 1-2 deployed by 2026-12-14; labs 3-16 start by 2026-12-16.

## Review focus

1. **Wrong-kind sign-in.** A student of an `id` class types a username, or a student of a `username` class types digits: the same generic "wrong ID/username or password" answer as any other failure, no hint about which part was wrong (task 2).
2. **Username spelling.** `Dana.K ` imported and `dana.k` typed at sign-in are the same student; an invalid username line in an import is reported with its line number and never echoed (task 2).
3. **Student code that never ends, exits or reads input.** An endless loop, `System.exit(0)` or a `Scanner(System.in)` read inside a checked program: that case fails with a plain message, the other cases still get a verdict or a clear "not run", the check ends inside its timeout and no JVM is left running (task 6).
4. **Out of memory or out of places.** A program that fills the 384 MB heap shows "your program ran out of memory" in plain words, not a stack trace; a 7th Java session gets the existing "capacity full" answer (tasks 5, 6).
5. **Hebrew theory with code.** Theory and hints in Hebrew read right to left while code blocks and inline code stay left to right, as in the existing task texts (task 4).

---

### Task 1: Course per lab and per class (manager)

**Files:**
- Create: `labs/manager/migrations/010_course.sql`
- Modify: `labs/manager/app/content.py`, `labs/manager/app/catalog.py`, `labs/manager/app/sessions.py`, `labs/manager/app/student_page.py`, `labs/manager/app/classtable.py`, `labs/manager/app/teacher.py`, `labs/manager/app/live.py`
- Test: `labs/manager/tests/acceptance/test_issue_<n>_course_per_class.py`, unit tests in `labs/manager/tests/unit/`

**Interfaces:**
- Produces: `COURSES = ("multi-engineering", "java")`, `DEFAULT_COURSE = "multi-engineering"`, `COURSE_LESSONS: dict[str, dict[int, tuple[int, int]]]` (replaces `MODULE_LESSONS`; the `multi-engineering` entry keeps today's values) in `content.py`; `Lab.course: str`; column `cohorts.course text not null default 'multi-engineering'` with a check on the two values; cohort create body field `course` (default `multi-engineering`, not editable afterwards); admin list endpoints accept `?course=` (default `multi-engineering`).

- [ ] **Step 1: Write the failing tests.** `test_missing_course_means_multi_engineering` (every existing lab loads unchanged with `course == "multi-engineering"`); `test_java_lesson_out_of_range` (a `course: java` lab with `module: 1, lesson: 4` fails with "lesson: 4 is outside module 1 range 1-3"); `test_unknown_course_rejected`; `test_catalog_shows_only_own_course` (a student of a `java` class sees only `course: java` labs, a student of an existing class sees none of them); `test_other_course_lab_is_not_found` (starting a session of another course's lab answers 404 like an unknown lab); `test_cohort_course_fixed` (PATCH with `course` is refused 422); `test_admin_views_filter_by_course` (class table and live sessions with `?course=java` list only Java labs and Java classes).
- [ ] **Step 2: Run them, expect FAIL.** `cd labs/manager && uv run pytest tests/unit -q -k course`
- [ ] **Step 3: Implement** the migration, the loader field and per-course lesson check, the catalog, session-start, student-page and admin filters.
- [ ] **Step 4: Run** `uv run pytest -q && uv run ruff check . && uv run mypy app`, expect all green.
- [ ] **Step 5: Commit** `feat(manager): course per lab and per class (#<n>)`.

### Task 2: Username sign-in (manager)

Depends on task 1 (same migration sequence).

**Files:**
- Create: `labs/manager/migrations/011_signin_kind.sql`
- Modify: `labs/manager/app/auth.py`, `labs/manager/app/teacher.py`
- Test: `labs/manager/tests/acceptance/test_issue_<n>_username_signin.py`

**Interfaces:**
- Produces: column `cohorts.signin text not null default 'id'` (check `id|username`), set at create (body field `signin`), not editable; `normalize_username(raw: str) -> str` (strip, lowercase); `valid_username(raw: str) -> bool`; `username_hash(raw: str, secret: str) -> str` = HMAC-SHA256 of `"u:" + normalize_username(raw)` with the same secret as `id_hash`; `login_hash(raw: str, secret: str) -> tuple[str, str] | None` returning `(hash, "id" | "username")`; admin endpoint `POST /api/admin/students/{key}/username` body `{"username": str}` that moves the student (and all rows that reference the hash) to the new username's hash in one transaction, 409 if taken.

- [ ] **Step 1: Write the failing tests.** `test_username_class_signin` (import `dana.k, Dana K` into a `username` class, sign in with `Dana.K ` and the class password → 200); `test_wrong_kind_same_error` (a username at an `id` class and digits at a `username` class answer exactly like a wrong password); `test_username_import_rules` (lines with `1abc`, `ab`, 33 characters, `dana k` are errors with line numbers; the response never contains the raw username); `test_username_never_stored_plain` (no column of `students` contains the plain username after import); `test_rename_moves_progress` (task results and sessions follow the student to the new username; the old username no longer signs in); `test_id_class_unchanged` (existing ID sign-in and import tests still pass); rate limiting applies to username sign-in as to ID sign-in.
- [ ] **Step 2: Run them, expect FAIL.**
- [ ] **Step 3: Implement** the column, the helpers, login and import by the class's kind, and the rename endpoint. No log line contains the raw input.
- [ ] **Step 4: Run** the manager verification commands, expect green.
- [ ] **Step 5: Commit** `feat(manager): username sign-in for a class (#<n>)`.

### Task 3: Theory and hints (manager)

Depends on task 1.

**Files:**
- Create: `labs/manager/migrations/012_hint_viewed.sql`
- Modify: `labs/manager/app/content.py`, `labs/manager/app/tasks.py`, `labs/manager/app/student_page.py`, `labs/manager/app/classtable.py`
- Test: `labs/manager/tests/acceptance/test_issue_<n>_theory_hints.py`

**Interfaces:**
- Produces: optional `theory.en.md`/`theory.he.md` next to `lab.yaml` and `hint.en.md`/`hint.he.md` per task (`Lab.has_theory: bool`, `Task.has_hint: bool`); for `course: java` the validator requires theory, and hints on hands-on tasks; `GET /api/sessions/{session}/theory` → `{"theory": {"en": str, "he": str}}`, 404 `no_theory`; `POST /api/sessions/{session}/tasks/{task_id}/hint` → `{"hint": {"en": str, "he": str}}`, 404 `no_hint`, stamps `task_results.hint_viewed_at` on first view (no attempt needed, never moved); the task list carries `has_hint`; the student page and class table report hint views next to solution views.

- [ ] **Step 1: Write the failing tests.** `test_java_lab_without_theory_is_invalid`; `test_java_handson_without_hint_is_invalid`; `test_theory_endpoint`; `test_hint_endpoint_stamps_once` (two views, one unchanged timestamp); `test_hint_before_any_attempt` (allowed, unlike the solution); `test_hint_shown_to_teacher`; existing labs without theory or hints still load and their endpoints answer 404.
- [ ] **Step 2: Run them, expect FAIL.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the manager verification commands, expect green.
- [ ] **Step 5: Commit** `feat(manager): theory per lab and hints per task (#<n>)`.

### Task 4: Course, sign-in kind, theory and hints in the web app

Depends on tasks 1, 2 and 3.

**Files:**
- Modify: `labs/web/src/Login.tsx`, `labs/web/src/Cohorts.tsx`, `labs/web/src/ClassTable.tsx`, `labs/web/src/LiveSessions.tsx`, `labs/web/src/StudentPage.tsx`, `labs/web/src/LabScreen.tsx`, `labs/web/src/i18n/*`
- Test: `labs/web/tests/acceptance/issue-<n>-java-course-ui.spec.ts`, unit tests next to the code

**Interfaces:**
- Consumes: the endpoints and fields of tasks 1-3.
- Produces: the login field labelled "ID or username" / "ת״ז או שם משתמש"; class create form with course and sign-in kind; import help that matches the class's kind (`username, display name`); an "Assign new username" action on the student page; a course switch on the teacher views (remembered per browser); a "Theory" panel before the first task and one click away during the lab; a "Hint" button per task when `has_hint`; hint views on the student page.

- [ ] **Step 1: Write the failing tests** for each item above, including Hebrew theory with a code block (code stays left to right).
- [ ] **Step 2: Run** `cd labs/web && npm test -- --run`, expect FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `npm test -- --run && npx tsc --noEmit && npm run lint && npm run build`, expect green.
- [ ] **Step 5: Commit** `feat(web): course switch, username sign-in, theory and hints (#<n>)`.

### Task 5: The Java lab image and its CI job

Independent of tasks 1-4 (different area).

**Files:**
- Create: `labs/images/java/Dockerfile`, `labs/images/java/settings.xml`, `labs/images/java/m2-seed/pom.xml` (the project used only to fill the offline repository at build time)
- Modify: `.github/workflows/ci.yml` (jobs `image-java` build, check, push like `image-term`), `labs/deploy/deploy.sh` (pull `lf-lab-java:latest` next to `lf-lab-term`)
- Test: the `image-java` job's checks

**Interfaces:**
- Produces: `ghcr.io/shashkist/lf-lab-java:<sha>` and `:latest`, built from the same base and `student` user (uid 1001) as `term`; OpenJDK 21 headless, Maven with `settings.xml` set offline, read-only `/opt/m2` with pinned JUnit 5, H2, Hibernate 6 (Jakarta Persistence) and a simple logger; `JAVA_TOOL_OPTIONS` with serial GC, a heap cap that fits 384 MB, class-data sharing and fast-start JIT settings.

- [ ] **Step 1: Write the job's checks first:** `java -version` says 21; `javac` and `jshell` run as `student`; `mvn -o -q test` passes on a two-class sample project with one JUnit 5 test and one H2 + Hibernate entity, inside a container started with `--memory 512m --cpus 1 --network none`; a hello-world `java` run inside `--memory 384m` takes under 2 s; the image size is printed in the job summary.
- [ ] **Step 2: Run CI on the PR, expect the new job to FAIL** before the Dockerfile exists.
- [ ] **Step 3: Write the Dockerfile and settings.**
- [ ] **Step 4: CI green;** the PR body reports image size and build time.
- [ ] **Step 5: Commit** `feat(images): Java lab image (#<n>)`.

### Task 6: The one-JVM checker

Depends on task 5.

**Files:**
- Create: `labs/images/java/checker/` (Java sources of `lf-javacheck`, built into the image at `/opt/lf/javacheck.jar` with a `/usr/local/bin/lf-javacheck` wrapper), `labs/images/java/checker/README.md` (the interface below, for content authors)
- Modify: `labs/images/java/Dockerfile`, `.github/workflows/ci.yml` (checker tests in `image-java`)

**Interfaces:**
- Produces: `lf-javacheck <src-dir> <MainClass> <cases-file> [--case-timeout-s N]`, run as `student`. It compiles `<src-dir>/*.java` once into a temp directory, then runs every case in one JVM by calling `MainClass.main(args)` with that case's arguments and empty stdin, and prints one line per result in the shell-check format today's `check.sh` scripts read: `C ok` or `C fail <line> <plain message>`; `X <case> <rc> <output with newlines as |>` per case; `X <case> T` for a case not run because time ran out. Plain compile messages (en and he chosen by the check script) cover at least: missing `;`, unknown name, incompatible types, missing return, public class in a wrongly named file, unclosed string, missing `}`. `System.exit`, an endless loop (per-case timeout, default 4 s) and an out-of-memory error end that case with `rc` 1, 124 and 137 respectively, never the checker.

- [ ] **Step 1: Write the failing checker tests** (run in the image in CI): a correct program passes all cases in one JVM start; each compile error above gives its plain message and line; `System.exit(0)` in case 2 still gives verdicts for cases 1 and 3; an endless loop in case 1 marks it 124 and the rest run or show `T`; a heap-filling case shows 137; reading `System.in` gets end of input at once; no `java` process is left after the checker returns.
- [ ] **Step 2: Run in CI, expect FAIL.**
- [ ] **Step 3: Implement the checker** (plain Java 21, no libraries).
- [ ] **Step 4: Capacity test in CI:** 6 containers of the image at 384 MB and 1 CPU run the sample check at the same moment; every check finishes in under 15 s. CI green.
- [ ] **Step 5: Commit** `feat(images): one-JVM checker for Java tasks (#<n>)`.

### Task 7: Java labs in the manager: image kind, limits, cap, check time

Depends on task 1 (lab.yaml fields).

**Files:**
- Modify: `labs/manager/app/content.py`, `labs/manager/app/runtime.py`, `labs/manager/app/admission.py`, `labs/manager/app/tasks.py`, `labs/deploy/` env template if it lists `LF_MAX_*`
- Test: `labs/manager/tests/acceptance/test_issue_<n>_java_image_kind.py`

**Interfaces:**
- Produces: `IMAGES = ("term", "code", "java")`; optional lab fields `memory_mb` (java only, 384-512, default 384), `cpus` (java only, 1 or 2, default 1), `check_timeout_s` (any lab, 20-40, default 20); `memory_limit_mb(lab) -> int` returns `lab.memory_mb` for java; container `NanoCpus = lab.cpus * 1_000_000_000` for java; image from `LF_LAB_JAVA_IMAGE` (default `ghcr.io/shashkist/lf-lab-java:latest`); `cap_ok` uses `LF_MAX_JAVA` (default 6) for java labs; the check budget uses `lab.check_timeout_s` while task show stays under the 60 s nginx budget.

- [ ] **Step 1: Write the failing tests:** field validation (`memory_mb: 600` and `cpus: 2` on a `term` lab are errors); runtime spec of a java lab has 384 MB, swap equal, 1 CPU; `cpus: 2` gives 2 CPUs; the 7th java session is refused by the cap while term sessions are unaffected; `check_timeout_s: 40` lets a 30 s check finish and 41 is rejected.
- [ ] **Step 2: Run, expect FAIL.**
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the manager verification commands, expect green.
- [ ] **Step 5: Commit** `feat(manager): java lab image kind, limits and cap (#<n>)`.

### Task 8: Java smoke lab and the deploy smoke check

Depends on tasks 3, 6 and 7.

**Files:**
- Create: `labs/content/smoke/java-smoke/` (`lab.yaml` with `course: java`, `status: internal`, `image: java`, theory, one hands-on task with hint, solution and a `check.sh` that uses `lf-javacheck`)
- Modify: the smoke check (`labs/manager/app/smoke.py` and/or `.github/workflows/smoke.yml`) to start one java-smoke session, run its check against the solution and end it

- [ ] **Step 1: Write the failing smoke test** (expects: session starts, check of the solution passes, check of the untouched task fails with the plain "file is missing" item, session ends, memory comes back).
- [ ] **Step 2: Run in CI, expect FAIL.**
- [ ] **Step 3: Add the lab and the smoke step.**
- [ ] **Step 4: CI green; after deploy the live smoke passes** against `https://labs.shashkist.com`.
- [ ] **Step 5: Commit** `feat(content): java smoke lab and deploy smoke (#<n>)`.

### Tasks 9-10: Labs 1 and 2 (pilot)

Each depends on tasks 4 and 8. One issue each: `java-1` (Variables, types, operators, String; module 1, lesson 1) and `java-2` (Decisions and loops; module 1, lesson 2), points as in spec section 7.

**Files (per lab):** `labs/content/java/java-<k>/lab.yaml`, `theory.en.md`, `theory.he.md`, and per task `task.*.md`, `hint.*.md` (hands-on), `solution.*.md` ending with "Why it works", `solution.sh`, `setup.sh`, `check.sh` (hands-on, using `lf-javacheck`).

- [ ] **Step 1: Exam:** the lab loads with no errors; every hands-on task's `solution.sh` passes its check and the untouched task fails it; a wrong-but-compiling answer fails with a helpful item; checks finish in under 15 s in the capacity setup of task 6; the reviewer checks the six style rules and the 10-minute theory.
- [ ] **Step 2: Expect FAIL** before the content exists.
- [ ] **Step 3: Write the lab:** 4-7 tasks, at least two quizzes and two hands-on; examples at most 15 lines and run as shown.
- [ ] **Step 4: CI green, deploy, then a live run** of each task's solution through the platform.
- [ ] **Step 5: Commit** `feat(content): java-<k> <topic> (#<n>)`.

After both ship: owner item **O6, pilot** in `docs/factory/OWNER.md` (create a `java` class with `username` sign-in, import one test username, do labs 1-2 as a student, write findings on the epic). Per spec section 8, labs 3-16 start after the pilot feedback or 2 days after labs 1-2 ship, whichever comes first.

### Tasks 11-24: Labs 3-16

One issue each, in order, same files and steps as tasks 9-10, topics and modules as spec section 7 (`java-3` … `java-16`). Each depends on the previous lab, so theory refers back only to earlier labs. Extra per lab:
- `java-12` uses `mvn -o` on a project prepared by `setup.sh`.
- `java-13`, `java-14` set `cpus: 2`; their checks test results and API use, never time.
- `java-15` uses H2 in memory; `java-16` measures its memory and sets `memory_mb` (at most 512) with a D-entry.

Priorities: labs 3-8 p1, labs 9-16 p2, so the factory stays at least two labs ahead of the class.

## Order and parallel work

| Wave | Tasks | Can run side by side because |
|---|---|---|
| 1 | 1 (manager), 5 (image) | different areas |
| 2 | 2 and 3 (manager, different files; migrations 011 and 012 fixed in advance), 6 (image) | different files and areas |
| 3 | 7 after 3 (both change `content.py` and `tasks.py`), 4 (web) | manager vs web |
| 4 | 8 | needs 3, 6, 7 |
| 5 | 9, 10 | content only |
| 6 | pilot, then 11-24 in order | content only |
