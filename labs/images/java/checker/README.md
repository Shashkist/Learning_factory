# lf-javacheck: the one-JVM checker for Java tasks

For content authors. A check script compiles the student's code once and runs every case in a single JVM
(one JVM start costs about 1 s at 384 MB and one CPU; one JVM per case would be too slow).

    lf-javacheck <src-dir> <MainClass> <cases-file> [--case-timeout-s N] [--lang en|he]

Run it as the student (`su student -s /bin/sh -c '...'` from a check script). It compiles `<src-dir>/*.java`.

## Cases file

One case per line: the arguments of `main`, split on blanks. Empty lines and lines starting with `#`
are not cases. Cases are numbered 1, 2, ... in file order. Every case gets an empty stdin (end of input at once).

## Output (stdout, UTF-8)

- Compile failed: one line `C fail <line> <message>` (the first error) and nothing else. The message is
  plain, in `--lang en` (default) or `--lang he`, never javac's wording.
- Compile worked: `C ok`, then one line per case: `X <case> <rc> <output>`. Line breaks of the output are
  written as `|` and the final one is dropped, so `Hello\nWorld\n` is `Hello|World`. No output: `X <case> <rc>`.
- `X <case> T`: the case was not run because time ran out (only after a case that was abandoned with 124).

Return codes of a case: `0` main returned; `1` System.exit (any status) or an uncaught exception;
`124` ran longer than the limit (4 s, or `--case-timeout-s N`); `137` out of memory.

The exit code of the checker is 0 whenever it printed verdicts (compile failure included), 2 on a usage error.
It never shows the JVM's `Picked up JAVA_TOOL_OPTIONS` line.

## Build

The Dockerfile compiles `JavaCheck.java` into `/opt/lf/javacheck.jar` and installs `lf-javacheck` into
`/usr/local/bin`. Plain JDK only, no libraries.
