# lf-javacheck: the one-JVM checker for Java tasks

For content authors. A check script compiles the student's code once and runs every case in a single JVM
(one JVM start costs about 1 s at 384 MB and one CPU; one JVM per case would be too slow).

    lf-javacheck <src-dir> <MainClass> <cases-file> [--case-timeout-s N] [--total-timeout-s N] [--lang en|he]

Run it as the student (`su student -s /bin/sh -c '...'` from a check script). It compiles `<src-dir>/*.java`.

## Cases file

One case per line: the arguments of `main`, split on blanks. Empty lines and lines starting with `#`
are not cases. Cases are numbered 1, 2, ... in file order. Every case gets an empty stdin (end of input at once).

## Output (stdout, UTF-8)

- Compile failed: one line `C fail <line> <message>` (the first error) and nothing else. The message is
  plain, in `--lang en` (default) or `--lang he`, never javac's wording.
- Compile worked: `C ok`, then one line per case: `X <case> <rc> <output>`. Line breaks of the output are
  written as `|` and the final one is dropped, so `Hello\nWorld\n` is `Hello|World`. No output: `X <case> <rc>`.
- `X <case> T`: the case was not run (or was cut off) because time ran out: after a case abandoned with 124, or
  once the whole check passed its deadline (`--total-timeout-s N`, default 20, the lab's check time; the deadline
  is N minus 2 s, counted from JVM start).

Return codes of a case: `0` main returned; `1` System.exit (any status) or an uncaught exception;
`124` ran longer than the limit (4 s, or `--case-timeout-s N`); `137` out of memory.

The exit code of the checker is 0 whenever it printed verdicts (compile failure included), 2 on a usage error.
On a usage error the usage line is on stdout. It never shows the JVM's `Picked up JAVA_TOOL_OPTIONS` line.

## Build

The Dockerfile compiles `JavaCheck.java` into `/opt/lf/javacheck.jar` and installs `lf-javacheck` into
`/usr/local/bin`. Plain JDK only, no libraries.

## Leftover threads and tampering

A thread belongs to the case whose classes it is running (the frames on its stack: a lambda, a callback, a pool task),
only while it runs that work, and a thread created by case code joins that case's thread group. What a thread prints or
does is credited to that case; after the case's line is written its output is dropped, and its `System.exit` or interrupt
reaches no other case. A thread running no case's code (JDK threads, another thread group) has no case: its output is
dropped. Platform threads of a case are interrupted when it ends. The JDK's delayed tasks (`delayedExecutor`, `orTimeout`,
`completeOnTimeout`) still waiting when the case ends are dropped (the wrapper passes
`--add-opens java.base/java.util.concurrent=ALL-UNNAMED` for that). A case cannot touch a thread group that is not its own,
nor a thread of another case, nor the checker thread.

A case's classes load in a loader that cannot see `JavaCheck`. Case code has the file access `java Main` would have as the
student (read, write, delete anywhere the user may), minus writes and deletes in the checker's own `/tmp/lfjc*` folder,
paths resolved through `..` and links. Everything else it asks of the JDK for itself (`setAccessible`, class loaders,
threads of the checker, other processes, the network) is refused with a `SecurityException` (system properties, the environment, its own
pid and shutting down its executors are allowed); what the JDK does inside `doPrivileged` (`Enum.valueOf`, streams) works.
It cannot call `System.setSecurityManager`, `System.setOut/setErr/setIn`, start a process, interrupt the checker thread, or
open `FileDescriptor.out/err`, `/proc/*`, `/dev/std*` or `/dev/fd/*` for writing. A student-owned pipe behind
a symlink is the one thing not covered; the check scripts' stdout pipe is made by root. The design needs the
security manager, which JDK 24 removes: keep the image on JDK 21.
