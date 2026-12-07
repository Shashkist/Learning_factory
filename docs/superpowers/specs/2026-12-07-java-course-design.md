# Java course: design

Owner request, 2026-12-07. Status: draft for the owner's approval (owner answers of 2026-12-07 applied).

## 1. Intent

A second course on the lab platform, for a different group of students: **Java**, from the first variable to the hard parts of modern Java (generics, interfaces, functional programming, Java 21 features, ORM, parallel code). Every task comes with a hint and a simple explanation, and each lab has the theory it needs, written so a beginner can follow it.

The Java group is separate from the current course. Its students sign in with a **username and one shared group password**, not with an ID number.

## 2. Audience and outcome (my calls, correct any)

- **Students:** new to Java. Some may have written a little code before; nothing is assumed, so lab 1 starts from zero.
- **Outcome:** a student can write a small modern Java 21 application alone: classes and interfaces, collections, streams, generics, tests, a database through JPA/Hibernate, and parallel code that is correct. Roughly the level of a junior Java developer.
- **Languages:** English and Hebrew, like every lab (the platform requires both). Code, identifiers and compiler output stay in English.

## 3. Goals, non-goals, anti-goals

**Goals**
- 16 labs of about 45 minutes each, in the order of section 7.
- Theory per lab and a hint per task, in simple words, with the exact term after the plain explanation.
- The Java group sees only Java labs; today's students see only today's labs.
- Students of the Java group sign in with a username and the group password.

**Non-goals (for now)**
- A full IDE in the browser. Students work in the terminal (`nano`, `javac`, `java`, `jshell`, `mvn`), like the Python labs.
- Spring, web frameworks, build tools other than Maven.
- Personal passwords or PINs for the Java group (possible later, see section 9).
- Grades or certificates based on the platform's progress.

**Anti-goals (a failure even if it works)**
- Checks that fail a correct solution because the server was slow (Java starts slowly; a flaky check teaches students to distrust the platform).
- Checks of parallel code that measure speed-up. They are flaky by nature; checks test correctness and use of the API.
- Theory that reads like a reference manual. If a beginner needs a second source to understand it, it failed.
- Java labs that take memory or CPU the owner's other services on the server need.

**Owner answers (2026-12-07)**
- **A few students work at the same time; no new or bigger server.** Java labs fit the current server's free memory. **My reading:** up to about 6 Java sessions at once.
- **The first Java lesson is in two weeks** (about 2026-12-21). Section 8 has the dates.

## 4. Constraints found in the project

- Lab content lives in `labs/content/<course>/<lab>/` with `lab.yaml` (en and he), tasks of kind `quiz` or `hands-on`, and per task `task.*.md`, `solution.*.md`, `setup.sh`, `check.sh`. The hint is one line inside the task text today.
- `module` and `lesson` are required and checked against one lesson plan (`MODULE_LESSONS` in `labs/manager/app/content.py`).
- Images: only `term` is built in this repository (Ubuntu 24.04, Python, no Java); the manager also knows a `code` kind (768 MB) whose image is not built here. A `term` container gets 256 MB and 0.5 CPU.
- The server: 4 vCPU, 7.8 GB RAM, about 3.6 GB free, not resized (platform spec §2). Admission counts each new session's memory limit against free memory minus a 1.5 GB reserve; CPU is not counted.
- Labs have no internet, so every library a lab uses must be inside the image.
- A check has 20 s (`CHECK_TIMEOUT_S`); task show must stay under nginx's 60 s. Today's checks give each student run 4 s and stop starting runs after 9 s.
- Sign-in: ID plus the class (cohort) password. Students are imported by the teacher as lines of ID and name; only a keyed hash of the ID is stored (rule 7).
- Classes are not tied to a course: every student sees every published lab.
- Admission refuses a start when the server's free memory would drop under the reserve (the owner's other services come first).

## 5. Approaches

| | Approach | Trade-off | |
|---|---|---|---|
| **A** | **Through the factory, pilot first:** platform changes and labs 1-2 end to end, the owner tries them as a student, then labs 3-16. | Slowest to finish; mistakes in theory format or Java checks show up on 2 labs, not 16. Every lab has an exam and a review. | **Chosen by the owner.** |
| B | Through the factory, all 16 labs at once. | Faster if nothing changes; a change after the pilot means redoing 16 labs. | |
| C | Labs written by hand in one session, platform changes through the factory. | Fastest content; skips exams and reviews, so checking mistakes reach students. | |

## 6. Platform changes

### P1. One course per class
- `lab.yaml` gets `course:` (`multi-engineering` or `java`); a missing field means `multi-engineering`, so existing labs do not change.
- The lesson-plan table becomes per course. Java: modules 1-7 are the groups of section 7, lessons are the lab numbers 1-16.
- A class (cohort) gets a course when it is created (existing classes: `multi-engineering`). The catalog, the student page and the teacher views show only that course's labs. A student opening another course's lab by address gets "not found".
- **My call:** teacher accounts are not limited per course (the owner teaches both). Teacher views get a course switch and show one course at a time. Per-course teacher accounts are a later change if another teacher joins.

### P2. Username sign-in
- A class gets a sign-in kind: `id` (today) or `username`.
- For a `username` class the teacher imports lines of `username, display name`. A username is 3-32 characters of lowercase Latin letters, digits, `.`, `-` and `_`, and starts with a letter, so it can never look like an ID.
- The login form keeps one field, labelled "ID or username". The server decides by the shape: a valid ID is hashed as today; anything else is a username of a `username` class, looked up by a keyed hash of `u:<username>` in the same column, so IDs and usernames cannot collide.
- **My call (rule 7 kept):** only the keyed hash of the username is stored, never the plain username. The teacher keeps the list they imported; a student who forgot their username gets a new one (the teacher re-imports one line, and an "assign new username" action moves the student's progress to it).
- Rate limiting and the class password work as today.
- **Accepted risk:** usernames are not secret and the password is shared, so a student can sign in as a classmate. Fine for practice; it is why grades are a non-goal.

### P3. Theory, hints and explanations
- **Theory per lab:** `theory.en.md` and `theory.he.md` next to `lab.yaml`. Required for Java labs, optional elsewhere. The student page shows a "Theory" panel before the first task and keeps it one click away during the lab.
- **Hint per task:** `hint.en.md` and `hint.he.md`, optional (required for Java hands-on tasks). Hidden behind a "Hint" button; opening it is recorded (`hint_viewed_at`, like `solution_viewed_at`) and shown to the teacher. It never counts against the student.
- **Explanation in the solution:** every Java `solution.*.md` ends with "Why it works", in simple words.
- **Style rules for Java theory, hints and explanations** (the reviewer checks them):
  1. Plain words and an everyday picture first, then the exact Java term ("a box with a label" before "variable"; "a promise of a result later" before `CompletableFuture`).
  2. Every new term is explained the first time it appears.
  3. Code examples are at most 15 lines and run as shown.
  4. Theory has three parts: what it is, why it exists (the problem it solves), and the common mistake.
  5. A hint points to the next step; it never contains the answer.
  6. A lab's theory takes at most about 10 minutes to read.

### P4. A Java lab image
- A new image `java` (`labs/images/java`, published as `lf-lab-java`), built on the `term` image's base: `openjdk-21-jdk-headless`, Maven, and an offline Maven repository baked in read-only, with JUnit 5, H2, Hibernate 6 (Jakarta Persistence) and a simple logger. Maven runs offline (`settings.xml` with `offline: true`). `jshell` works.
- `IMAGES` gains `java`. Limits: **memory 384 MB by default**, with small-memory JVM settings set in the image (`JAVA_TOOL_OPTIONS`: serial GC, a small heap cap, class-data sharing, fast-start JIT), so 6 Java sessions fit in today's free memory (6 x 384 MB = about 2.3 GB; about 2.1 GB stays free for the owner's services above the 1.5 GB reserve). CPU 1; a lab may ask `cpus: 2` (labs 13 and 14 only; a cap, not a reservation). Admission counts the memory as today and gets its own cap **`LF_MAX_JAVA`, default 6**.
- A lab may ask for more memory with `memory_mb:` in `lab.yaml` (expected only for lab 16, Hibernate, at most 512 MB). The builder measures it and records the value in a D-entry.
- The image size and the build time are reported in the PR; the image is pulled on the server ahead of the first lesson, never during it.

### P5. Checking Java tasks
- A check compiles once (`javac`), then runs all cases of the task in **one JVM** through a small checker program shipped in the image (it calls the student's `main` with each set of arguments and captures the output), instead of one JVM start per case.
- A lab may set `check_timeout_s` up to 40 (default 20); task show still stays under the 60 s budget.
- A compile error is shown as a failed first item with the first `javac` error in plain words ("line 7: a `;` is missing"), not the raw stack.
- Checks of parallel code check the result and that the required API was used (for example more than one thread observed, an `ExecutorService` shut down), never the time it took.
- Check time is measured in CI, never as a load test on the production server: with 6 Java containers at the production limits running a check at the same time, every check of labs 1 and 2 finishes in under 15 s. On the server, the smoke check runs one Java session only.

## 7. The labs

Each lab: theory, 4-7 tasks (quizzes and hands-on), hints, solutions with "Why it works". Modules for P1 in brackets.

| # | Lab | Main points |
|---|---|---|
| 1 | Variables, types, operators, String [1] | `int`, `double`, `boolean`, `char`, `String`, `var`; integer division and overflow; `==` vs `equals` on strings |
| 2 | Decisions and loops [1] | `if`, classic `switch` and switch expressions, `for`, `while`, enhanced `for`, `break`/`continue` |
| 3 | Methods, arrays, program arguments [1] | parameters and return values, overloading, arrays, `args`, `Integer.parseInt` |
| 4 | Classes and objects [2] | fields, constructors, `this`, encapsulation, `static`, `toString` |
| 5 | Inheritance, interfaces, polymorphism [2] | `extends`, `implements`, abstract classes, default and static interface methods, overriding |
| 6 | Exceptions and files [2] | checked and unchecked, `try`/`catch`/`finally`, try-with-resources, `java.nio.file` |
| 7 | Collections [3] | `List`, `Set`, `Map`, `equals`/`hashCode`, `Comparable`, `Comparator`, sequenced collections (21) |
| 8 | Generics [3] | generic classes and methods, bounds, wildcards (`? extends`, `? super`), type erasure |
| 9 | Lambdas and functional interfaces [4] | `Function`, `Predicate`, `Supplier`, `Consumer`, method references, closures |
| 10 | Streams [4] | `map`/`filter`/`reduce`, collectors, `groupingBy`, `Optional`, laziness |
| 11 | Modern Java 21 [5] | records, sealed interfaces, pattern matching in `instanceof` and `switch`, record patterns, text blocks |
| 12 | A Maven project with tests [5] | project layout, `pom.xml`, JUnit 5, running one test, reading a failure |
| 13 | Threads and executors [6] | threads, race conditions, `synchronized`, atomics, `ExecutorService`, `CompletableFuture`, virtual threads (21) |
| 14 | Parallel streams and fork/join [6] | when parallel helps and when it does not, shared state, `ForkJoinPool` |
| 15 | JDBC and SQL [7] | connection, `PreparedStatement`, SQL injection, transactions (H2 in the image) |
| 16 | JPA and Hibernate [7] | entities, ids, relations, `EntityManager`, JPQL, the N+1 problem |

## 8. Order of work (pilot first)

1. P1, P2, P3 (manager and web), P4 (image), P5 (checker and timeouts). Each its own issue and PR, priority p1. P1, P2 and P4 can run side by side (different areas); P5 needs P4; P3's web part needs P1.
2. Labs 1 and 2, one issue each.
3. **Pilot:** the owner creates a `java` class with a `username` sign-in, signs in as a student and does labs 1 and 2. Anything to change in theory, hints or checks is fixed before more labs are written.
4. Labs 3-16, one issue each, in order (each lab's theory may refer back to earlier labs only).

**Dates (first lesson about 2026-12-21):**
- Steps 1 and 2 shipped and deployed by **2026-12-14**; the image is pulled on the server the same day.
- Pilot 2026-12-14 to 2026-12-16.
- Labs 3-16 start by 2026-12-16 at the latest and stay at least two labs ahead of the class. Only labs 1-2 (and 3 if ready) are needed on the first day.

**My call (never blocked):** while the pilot waits for the owner, the factory works on what the pilot cannot change: image size and speed, the checker, and draft theory for labs 3-6. If the owner has not tried the pilot 2 days after labs 1 and 2 ship, labs 3-16 start anyway, and pilot feedback is applied to the labs already written when it comes.

## 9. Left to the builder

- Database columns and names for course, sign-in kind, username and `hint_viewed_at`.
- The checker program's interface, as long as P5 holds.
- Exact image contents and versions inside P4, pinned.
- Task-by-task content inside section 7's points, within the style rules.
- Later, if wanted: a personal PIN per student on first sign-in (closes the shared-password risk of P2).

## 10. Risks

- **Server capacity:** sized for about 6 Java sessions at once (owner: a few students, no new server). A 7th student gets "capacity full" until someone closes a lab. If the group grows, the options are a second small server for labs or fewer students per session; the owner decides then.
- **Small memory:** a JVM in 384 MB can run out of memory on a heavy task. Tasks are written to stay small; an out-of-memory error is shown to the student in plain words, and lab 16 may use 512 MB (P4).
- **Slow checks:** if one-JVM checks still miss 15 s under load, the fallback is pre-compiling in `setup.sh` and a longer `check_timeout_s`, recorded as a decision.
- **Two weeks:** if steps 1-2 slip past 2026-12-14, the pilot shortens; the first lesson needs only labs 1-2.
- **Shared password:** see P2.
