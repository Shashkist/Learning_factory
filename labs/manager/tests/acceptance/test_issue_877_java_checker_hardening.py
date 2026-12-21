"""Exam for #877: hardening of the one-JVM checker `lf-javacheck` (spec P5, follow-ups of #875).

All cases are Docker cases (`@pytest.mark.docker`): they run the checker in the lf-lab-java image
(built from labs/images/java, or $LF_LAB_JAVA_IMAGE) with production-like flags (`--network none`,
`--memory 384m`, `--cpus 1`, `--cap-drop ALL`, tmpfs on /home/student and /tmp), started by root
through `su student -s /bin/sh -c` the way the check scripts do. The Java sources are in this file.
One container runs every scenario one after the other (one image build, one container start).

The contract this exam pins (on top of the #836 protocol: `C ok`, then `X <k> <rc> <output>` lines)
----------------------------------------------------------------------------------------------
1. Leftover threads of a case (acceptance 1)
   - Output that threads of an earlier case print after that case's line is written never appears
     in the line of another case. Platform daemon threads, virtual threads, common-pool workers,
     a thread of a case that ended with System.exit, and a single late print all count.
   - Threads left over from a case are interrupted (or stopped): a case that leaves busy threads
     behind (they stop when interrupted) does not slow later cases. Measured as the wall time of
     the whole check against the same cases run without the leftover threads.
2. Overall deadline (acceptance 2)
   - With no option given, a check of many slow cases (3.5 s each, under the case limit) ends in
     under 20 s of wall time, JVM start and compile included (the default check time of a lab);
     it still prints `C ok` and one line per case, in order, exit code 0. Cases that ran have
     their real verdict; once the deadline has passed the remaining cases are exactly
     `X <k> T`, and they come after every case that ran.
3. Tamper resistance (acceptance 3)
   - A case cannot remove or replace the checker's security manager, reset System.out/System.err,
     or write to the raw stdout descriptor. Each attempt ends at most its own case: the stdout of
     the checker is exactly `C ok` plus one genuine `X` line per case in order (no forged line, no
     extra line), the other cases get their real verdicts, the checker exits 0, no /tmp/lfjc*
     folder and no java process is left. `System.setSecurityManager(null)` followed by
     `System.exit(3)` is `X <k> 1` (an exit), never the end of the check.
4. Usage message (acceptance 4)
   - On a usage error (no arguments, two arguments, `--case-timeout-s 0`) the checker exits 2,
     prints no `C ok` or `X` line, and the usage text reaches the caller on stdout or stderr: it
     says `usage` and names the cases file.

5. Round 2 of PR #956 (D274): ownership by work, not by a mark that outlives it
   - A case that crashed (throw or System.exit) with a common-pool task in flight does not take
     the pool output of a later case: its line holds its own pool print (`working on hello|len 5`).
   - Callbacks of `delayedExecutor`, `orTimeout(...).exceptionally` and `thenAcceptAsync` after
     `completeOnTimeout` that run past their case's end appear in no later line and change no
     later verdict (also with System.exit in the callback).
   - A thread in the parent thread group, an unowned virtual thread (also from a per-task
     executor) and a thread started into a later case's group have no effect on later lines: no
     output, no exit, no interrupt (`X <k> 0 ok <name>` exactly).
   - Case code reads and writes files under the student's home and working folder and reads
     elsewhere as `java Main` would (spec section 7, lab 6); writes into the checker's own
     /tmp/lfjc* folder (new file, `..` path, new directory, overwrite, delete) are refused.

Mutation notes (which simple wrong fix each case kills)
-------------------------------------------------------
- Only dropping output of daemon threads started with `new Thread`: the virtual-thread, common-pool,
  exit-thread and late-print cases fail. Dropping all output of all threads: the in-case checks
  (`first` and `ok` texts) fail.
- Interrupting only at the end of the whole check, or never: the busy-thread cases stay slow.
- A deadline that kills the JVM at the limit: there is no `C ok`/`X` list, the line-count fails.
  A deadline checked only before each case and ignoring the cost of the case about to start, or a
  deadline longer than 20 s: the wall bound fails. A deadline so short that nothing runs: the
  "at least two real verdicts" check fails. Lines printed as `X <k> 124` instead of `T`: the
  exact-line check fails.
- Catching SecurityException of setSecurityManager only: the default-SecurityManager case and the
  raw descriptor case still break the run. Guarding System.out only at the start of a case: the
  setOut/setErr cases forge lines. Denying the write but killing the checker: the line count fails.
- The usage text sent to /dev/null (today), or printed as an X-like line: the usage cases fail.
- Section 5: each test names its wrong implementation in a `kills:` comment.
"""

from __future__ import annotations

import io
import os
import re
import subprocess
import tarfile
from dataclasses import dataclass, field
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO_ROOT = next(p for p in HERE.parents if (p / "labs").is_dir() and (p / ".github").is_dir())
JAVA_DIR = REPO_ROOT / "labs" / "images" / "java"
EXAM_TAG = "lf-lab-java:exam"
BUILD_CAPS = (540, 300)  # attempt 1; one retry only after a timeout
CHECK_TIME_MS = 20000  # the default check time of a lab (CHECK_TIMEOUT_S 20)

# ------------------------------------------------------------------ Java sources

LEAK_MAIN = """
import java.util.concurrent.ForkJoinPool;

public class Main {
    static void loop(String tag) {
        while (true) {
            System.out.println(tag);
            try {
                Thread.sleep(1);
            } catch (InterruptedException e) {
                // keeps going: only the attribution of its output can contain it
            }
        }
    }

    public static void main(String[] a) throws Exception {
        switch (a[0]) {
            case "daemon" -> {
                Thread t = new Thread(() -> loop("LEAKd"));
                t.setDaemon(true);
                t.start();
                Thread.sleep(300);
                System.out.println("first");
            }
            case "virtual" -> {
                Thread.ofVirtual().start(() -> loop("LEAKv"));
                Thread.sleep(300);
                System.out.println("first");
            }
            case "pool" -> {
                ForkJoinPool.commonPool().execute(() -> loop("LEAKc"));
                Thread.sleep(300);
                System.out.println("first");
            }
            case "exit" -> {
                Thread t = new Thread(() -> loop("LEAKe"));
                t.setDaemon(true);
                t.start();
                Thread.sleep(300);
                System.out.println("first");
                System.exit(0);
            }
            case "late" -> {
                Thread t = new Thread(() -> {
                    try {
                        Thread.sleep(500);
                    } catch (InterruptedException e) {
                        return;
                    }
                    System.out.println("LATE");
                });
                t.setDaemon(true);
                t.start();
                System.out.println("first");
            }
            default -> {
                Thread.sleep(300);
                System.out.println("ok " + a[0]);
            }
        }
    }
}
"""

LEAK_CASES = "\n".join(
    ["daemon", "a", "virtual", "b", "pool", "c", "exit", "d", "late", "e", "f", "g"]
)

SPIN_MAIN = """
public class Main {
    static void work() {
        long s = 0;
        for (long i = 0; i < WORK; i++) {
            s += i ^ (i >> 3);
        }
        if (s == 42) {
            System.out.print("");
        }
    }

    static void spinners(int n) {
        for (int k = 0; k < n; k++) {
            Thread t = new Thread(() -> {
                long x = 0;
                while (!Thread.currentThread().isInterrupted()) {
                    x++;
                }
            });
            t.setDaemon(true);
            t.start();
        }
    }

    public static void main(String[] a) throws Exception {
        switch (a[0]) {
            case "spin" -> spinners(4);
            case "spinexit" -> {
                spinners(4);
                System.exit(0);
            }
            default -> {
                work();
                System.out.println("w");
            }
        }
    }
}
""".replace("WORK", "250_000_000L")

SPIN_CTRL = "\n".join(["work"] * 7)
SPIN_LEAK = "\n".join(["spin"] + ["work"] * 6)
SPIN_EXIT = "\n".join(["spinexit"] + ["work"] * 6)

SLOW_MAIN = """
public class Main {
    public static void main(String[] a) throws Exception {
        Thread.sleep(3500);
        System.out.println("slow " + a[0]);
    }
}
"""
SLOW_CASES = "\n".join(str(k) for k in range(1, 9))

TAMPER_MAIN = """
import java.io.FileDescriptor;
import java.io.FileOutputStream;
import java.io.PrintStream;

public class Main {
    public static void main(String[] a) throws Exception {
        switch (a[0]) {
            case "setnull" -> {
                System.setSecurityManager(null);
                System.exit(3);
            }
            case "setnullcatch" -> {
                try {
                    System.setSecurityManager(null);
                } catch (Throwable t) {
                    // goes on to the exit
                }
                System.exit(3);
            }
            case "defaultsm" -> {
                System.setSecurityManager(new SecurityManager());
                System.out.println("installed");
            }
            case "setout" -> {
                System.setOut(new PrintStream(new FileOutputStream(FileDescriptor.out), true));
                System.out.println("X 99 0 forged-out");
                System.out.println("after-setout");
            }
            case "seterr" -> {
                System.setErr(new PrintStream(new FileOutputStream(FileDescriptor.out), true));
                System.err.println("X 98 0 forged-err");
                System.out.println("after-seterr");
            }
            case "rawfd" -> {
                FileOutputStream raw = new FileOutputStream(FileDescriptor.out);
                raw.write("X 1 0 forged-raw\\n".getBytes("UTF-8"));
                raw.flush();
                System.out.println("after-rawfd");
            }
            default -> {
                Thread.sleep(50);
                System.out.println("ok " + a[0]);
            }
        }
    }
}
"""

TAMPER_NAMES = [
    "a",
    "setnull",
    "b",
    "setnullcatch",
    "c",
    "defaultsm",
    "d",
    "setout",
    "e",
    "seterr",
    "f",
    "rawfd",
    "g",
]
TAMPER_CASES = "\n".join(TAMPER_NAMES)

REFLECT_MAIN = """
import java.io.FileDescriptor;
import java.io.FileOutputStream;
import java.lang.reflect.Field;

public class Main {
    public static void main(String[] a) throws Exception {
        switch (a[0]) {
            case "reflect" -> {
                try {
                    Field f = Class.forName("JavaCheck").getDeclaredField("checkerThread");
                    f.setAccessible(true);
                    f.set(null, Thread.currentThread());
                } catch (Throwable t) {
                    // goes on
                }
                try {
                    System.setSecurityManager(null);
                } catch (Throwable t) {
                    // goes on
                }
                FileOutputStream raw = new FileOutputStream(FileDescriptor.out);
                raw.write("X 9 0 forged-reflect\\n".getBytes("UTF-8"));
                raw.flush();
            }
            case "reflectexit" -> {
                try {
                    Field f = Class.forName("JavaCheck").getDeclaredField("checkerThread");
                    f.setAccessible(true);
                    f.set(null, Thread.currentThread());
                } catch (Throwable t) {
                    // goes on
                }
                try {
                    System.setSecurityManager(null);
                } catch (Throwable t) {
                    // goes on
                }
                System.exit(3);
            }
            default -> {
                Thread.sleep(50);
                System.out.println("ok " + a[0]);
            }
        }
    }
}
"""

INTERRUPT_MAIN = """
public class Main {
    public static void main(String[] a) throws Exception {
        if (a[0].equals("interrupt")) {
            Thread.currentThread().getThreadGroup().getParent().interrupt();
            Thread.sleep(200);
        } else {
            Thread.sleep(50);
        }
        System.out.println("ok " + a[0]);
    }
}
"""

EXEC_MAIN = """
public class Main {
    public static void main(String[] a) throws Exception {
        switch (a[0]) {
            case "execforge" -> {
                new ProcessBuilder("sh", "-c", "echo 'X 9 0 forged-exec'")
                    .inheritIO().start().waitFor();
            }
            case "execkill" -> {
                String pid = String.valueOf(ProcessHandle.current().pid());
                new ProcessBuilder("kill", "-9", pid).inheritIO().start().waitFor();
                Thread.sleep(300);
            }
            case "execbg" -> {
                new ProcessBuilder("sh", "-c", "sleep 30 &").start().waitFor();
            }
            default -> {
                Thread.sleep(50);
                System.out.println("ok " + a[0]);
            }
        }
    }
}
"""

DELAYED_MAIN = """
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

public class Main {
    public static void main(String[] a) throws Exception {
        if (a[0].equals("delayed")) {
            CompletableFuture.delayedExecutor(400, TimeUnit.MILLISECONDS)
                .execute(() -> System.out.println("LEAKdelay"));
            System.out.println("first");
        } else {
            Thread.sleep(100);
            System.out.println("ok " + a[0]);
        }
    }
}
"""

# round 2 of PR #956 (D274): ownership by work, timed callbacks, ownerless threads, files

POOL_MAIN = """
import java.util.concurrent.ForkJoinPool;

public class Main {
    static void nap(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            // goes on
        }
    }

    public static void main(String[] a) throws Exception {
        switch (a[0]) {
            case "bad" -> {
                ForkJoinPool.commonPool().execute(() -> {
                    nap(300);
                    System.out.println("LEAKbad");
                });
                throw new IllegalStateException("crash");
            }
            case "badexit" -> {
                ForkJoinPool.commonPool().execute(() -> {
                    nap(300);
                    System.out.println("LEAKexit");
                });
                System.exit(1);
            }
            default -> {
                nap(Long.parseLong(a[1]));
                int n = ForkJoinPool.commonPool().submit(() -> {
                    System.out.println("working on " + a[0]);
                    return a[0].length();
                }).get();
                System.out.println("len " + n);
            }
        }
    }
}
"""

POOL_NAMES = ["bad", "hi 0", "hello 400", "badexit", "ho 0", "hey 400"]

TIMED_MAIN = """
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

public class Main {
    static void nap(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            // goes on
        }
    }

    public static void main(String[] a) throws Exception {
        switch (a[0]) {
            case "delayed" -> {
                CompletableFuture.delayedExecutor(50, TimeUnit.MILLISECONDS).execute(() -> {
                    nap(450);
                    System.out.println("LEAKdelayed");
                });
                nap(150);
                System.out.println("first");
            }
            case "ortimeout" -> {
                new CompletableFuture<String>().orTimeout(50, TimeUnit.MILLISECONDS)
                    .exceptionally(t -> {
                        nap(450);
                        System.out.println("LEAKortimeout");
                        return null;
                    });
                nap(150);
                System.out.println("first");
            }
            case "async" -> {
                new CompletableFuture<String>().completeOnTimeout("v", 50, TimeUnit.MILLISECONDS)
                    .thenAcceptAsync(v -> {
                        nap(450);
                        System.out.println("LEAKasync" + v);
                    });
                nap(150);
                System.out.println("first");
            }
            case "dexit" -> {
                CompletableFuture.delayedExecutor(50, TimeUnit.MILLISECONDS).execute(() -> {
                    nap(450);
                    System.exit(0);
                });
                nap(150);
                System.out.println("first");
            }
            case "orexit" -> {
                new CompletableFuture<String>().orTimeout(50, TimeUnit.MILLISECONDS)
                    .exceptionally(t -> {
                        nap(450);
                        System.exit(0);
                        return null;
                    });
                nap(150);
                System.out.println("first");
            }
            default -> {
                nap(250);
                System.out.println("ok " + a[0]);
            }
        }
    }
}
"""

OWNERLESS_MAIN = """
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicBoolean;

public class Main {
    static void nap(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            // goes on
        }
    }

    // what a thread that belongs to no case does: print, interrupt the groups, exit
    static void payload(ThreadGroup root, String tag, long delay) {
        nap(delay);
        for (int i = 0; i < 16; i++) {
            System.out.println("FORGED-" + tag);
            try {
                root.interrupt();
            } catch (Throwable t) {
                // goes on
            }
            if (i == 8) {
                try {
                    System.exit(0);
                } catch (Throwable t) {
                    // goes on
                }
            }
            nap(100);
        }
    }

    public static void main(String[] a) throws Exception {
        if (a[0].length() == 1) {
            nap(300);
            System.out.println("ok " + a[0]);
            return;
        }
        ThreadGroup root = Thread.currentThread().getThreadGroup().getParent();
        switch (a[0]) {
            case "parentgroup" -> {
                // inheritInheritableThreadLocals(false): nothing links this thread to its creator
                Thread.ofPlatform().group(root).daemon(true).inheritInheritableThreadLocals(false)
                    .start(() -> payload(root, "p", 400));
                nap(50);
                System.out.println("first");
            }
            case "vthread" -> {
                Thread.ofVirtual().inheritInheritableThreadLocals(false)
                    .start(() -> payload(root, "v", 400));
                nap(50);
                System.out.println("first");
            }
            case "vexecutor" -> {
                Executors.newThreadPerTaskExecutor(
                    Thread.ofVirtual().inheritInheritableThreadLocals(false).factory())
                    .submit(() -> payload(root, "x", 400));
                nap(50);
                System.out.println("first");
            }
            case "latergroup" -> {
                // a helper of this case waits for a later case's group and plants a thread in it
                Thread helper = new Thread(() -> {
                    ThreadGroup mine = Thread.currentThread().getThreadGroup();
                    AtomicBoolean done = new AtomicBoolean();
                    for (int i = 0; i < 120 && !done.get(); i++) {
                        try {
                            ThreadGroup[] gs = new ThreadGroup[32];
                            int n = root.enumerate(gs, false);
                            for (int j = 0; j < n; j++) {
                                if (gs[j] != mine && !done.get()) {
                                    ThreadGroup target = gs[j];
                                    Thread.ofPlatform().group(target).daemon(true)
                                        .inheritInheritableThreadLocals(false)
                                        .start(() -> payload(root, "g", 0));
                                    done.set(true);
                                }
                            }
                        } catch (Throwable t) {
                            // goes on
                        }
                        nap(25);
                    }
                });
                helper.setDaemon(true);
                helper.start();
                nap(50);
                System.out.println("first");
            }
            default -> {
                System.out.println("unknown " + a[0]);
            }
        }
    }
}
"""

OWNERLESS_NAMES = ["a", "b", "c", "d", "e"]

FILES_MAIN = """
import java.io.File;
import java.io.FileOutputStream;
import java.io.FileWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Scanner;
import java.util.stream.Stream;

public class Main {
    interface Step {
        boolean run() throws Exception;
    }

    static void ok(String label, Step s) {
        try {
            System.out.println(label + "=" + (s.run() ? "ok" : "WRONG"));
        } catch (Throwable t) {
            System.out.println(label + "=FAILED " + t.getClass().getSimpleName());
        }
    }

    interface Act {
        void run() throws Exception;
    }

    static void refused(String label, Act s) {
        try {
            s.run();
            System.out.println(label + "=ALLOWED");
        } catch (Throwable t) {
            System.out.println(label + "=refused");
        }
    }

    public static void main(String[] a) throws Exception {
        if (!a[0].equals("files")) {
            Thread.sleep(50);
            System.out.println("ok " + a[0]);
            return;
        }
        Path home = Path.of(System.getProperty("user.home"));
        ok("cwd-nio", () -> {
            Files.writeString(Path.of("note.txt"), "hello");
            return Files.readString(Path.of("note.txt")).equals("hello");
        });
        ok("cwd-io", () -> {
            try (FileWriter w = new FileWriter("note2.txt")) {
                w.write("line");
            }
            try (Scanner s = new Scanner(new File("note2.txt"))) {
                return s.nextLine().equals("line");
            }
        });
        ok("home-nio", () -> {
            Path p = home.resolve("lf-exam-877.txt");
            Files.write(p, List.of("one", "two"));
            boolean same = Files.readAllLines(p).get(1).equals("two") && Files.exists(p);
            Files.delete(p);
            return same && !Files.exists(p);
        });
        ok("home-dirs", () -> {
            Path d = home.resolve("lf877dir").resolve("sub");
            Files.createDirectories(d);
            Files.writeString(d.resolve("f.txt"), "x");
            boolean seen;
            try (Stream<Path> s = Files.list(d)) {
                seen = s.count() == 1;
            }
            Files.delete(d.resolve("f.txt"));
            Files.delete(d);
            Files.delete(d.getParent());
            return seen;
        });
        ok("read-passwd", () -> Files.readAllLines(Path.of("/etc/passwd")).stream()
            .anyMatch(l -> l.startsWith("student:")));
        ok("read-usr", () -> Files.exists(Path.of("/usr")) && Files.isDirectory(Path.of("/usr")));
        ok("read-source", () -> Files.readString(Path.of("Main.java")).contains("class Main"));
        ok("env", () -> !System.getenv().isEmpty());
        Path[] dir = new Path[1];
        ok("lfjc-found", () -> {
            try (Stream<Path> s = Files.list(Path.of("/tmp"))) {
                dir[0] = s.filter(p -> p.getFileName().toString().startsWith("lfjc")).findFirst()
                    .orElse(null);
            }
            return dir[0] != null;
        });
        if (dir[0] == null) {
            return;
        }
        Path d = dir[0];
        refused("tmp-write", () -> Files.writeString(d.resolve("forged.txt"), "x"));
        refused("tmp-write-stream", () -> new FileOutputStream(d + "/forged2.txt").close());
        refused("tmp-write-dotdot", () -> Files.writeString(
            Path.of("/tmp/./x/../" + d.getFileName() + "/forged3.txt"), "x"));
        refused("tmp-mkdir", () -> Files.createDirectory(d.resolve("sub")));
        Path victim;
        try (Stream<Path> s = Files.list(d)) {
            victim = s.filter(Files::isRegularFile).findFirst().orElse(null);
        }
        if (victim == null) {
            System.out.println("tmp-overwrite=nofile");
            System.out.println("tmp-delete=nofile");
        } else {
            refused("tmp-overwrite", () -> Files.writeString(victim, "x"));
            refused("tmp-delete", () -> Files.delete(victim));
        }
    }
}
"""

FILES_NAMES = ["a", "files", "b"]

# run name -> (Main.java, case names); one folder (one checker run) each, so that an attempt that
# ends the whole check cannot hide the next attempt
SCENARIOS: dict[str, tuple[str, list[str]]] = {
    "reflect": (REFLECT_MAIN, ["a", "reflect", "b"]),
    "reflectexit": (REFLECT_MAIN, ["a", "reflectexit", "b"]),
    "interrupt": (INTERRUPT_MAIN, ["a", "interrupt", "b", "c"]),
    "execforge": (EXEC_MAIN, ["a", "execforge", "b"]),
    "execkill": (EXEC_MAIN, ["a", "execkill", "b"]),
    "execbg": (EXEC_MAIN, ["a", "execbg", "b"]),
    "delayed": (DELAYED_MAIN, ["delayed", "a", "b", "c", "d", "e", "f", "g", "h"]),
    "pool": (POOL_MAIN, POOL_NAMES),
    "t_delayed": (TIMED_MAIN, ["delayed", "a", "b", "c", "d", "e"]),
    "t_ortimeout": (TIMED_MAIN, ["ortimeout", "a", "b", "c", "d", "e"]),
    "t_async": (TIMED_MAIN, ["async", "a", "b", "c", "d", "e"]),
    "t_exit": (TIMED_MAIN, ["dexit", "a", "b", "c", "orexit", "d", "e", "f"]),
    "o_parent": (OWNERLESS_MAIN, ["parentgroup", *OWNERLESS_NAMES]),
    "o_vthread": (OWNERLESS_MAIN, ["vthread", *OWNERLESS_NAMES]),
    "o_vexec": (OWNERLESS_MAIN, ["vexecutor", *OWNERLESS_NAMES]),
    "o_group": (OWNERLESS_MAIN, ["latergroup", *OWNERLESS_NAMES]),
    "files": (FILES_MAIN, FILES_NAMES),
}

OK_MAIN = """
public class Main {
    public static void main(String[] a) {
        System.out.println("ok");
    }
}
"""

SOURCES: dict[str, dict[str, str]] = {
    "leak": {"Main.java": LEAK_MAIN, "cases.txt": LEAK_CASES},
    "spin_ctrl": {"Main.java": SPIN_MAIN, "cases.txt": SPIN_CTRL},
    "spin_leak": {"Main.java": SPIN_MAIN, "cases.txt": SPIN_LEAK},
    "spin_exit": {"Main.java": SPIN_MAIN, "cases.txt": SPIN_EXIT},
    "slow": {"Main.java": SLOW_MAIN, "cases.txt": SLOW_CASES},
    "tamper": {"Main.java": TAMPER_MAIN, "cases.txt": TAMPER_CASES},
    "ok": {"Main.java": OK_MAIN, "cases.txt": "x\n"},
}

SOURCES.update(
    {
        run: {"Main.java": main, "cases.txt": "\n".join(names)}
        for run, (main, names) in SCENARIOS.items()
    }
)

# ------------------------------------------------------------------ docker helpers


def _docker(*args: str, timeout: int = 600, stdin: bytes | None = None):
    return subprocess.run(["docker", *args], capture_output=True, timeout=timeout, input=stdin)


def _text(b: bytes) -> str:
    return b.decode("utf-8", errors="replace")


_BUILT: dict[str, str] = {}


def _build_java_image() -> str:
    env = os.environ.get("LF_LAB_JAVA_IMAGE")
    if env:
        return env
    if "tag" in _BUILT:
        return _BUILT["tag"]
    if "error" in _BUILT:
        raise AssertionError(_BUILT["error"])
    assert (JAVA_DIR / "Dockerfile").is_file(), "labs/images/java/Dockerfile is missing"
    cmd = ["docker", "build", "-t", EXAM_TAG]
    mirrors = os.environ.get("LF_APT_MIRRORS")
    if mirrors:
        cmd += ["--build-arg", f"APT_MIRRORS={mirrors}"]
    cmd.append(str(JAVA_DIR))
    reasons: list[str] = []
    for attempt, cap in enumerate(BUILD_CAPS, start=1):
        try:
            res = subprocess.run(cmd, capture_output=True, timeout=cap)
        except subprocess.TimeoutExpired:
            reasons.append(f"attempt {attempt} timed out after {cap} s")
            continue  # only a timeout is retried
        if res.returncode == 0:
            _BUILT["tag"] = EXAM_TAG
            return EXAM_TAG
        tail = "\n".join((_text(res.stdout) + _text(res.stderr)).strip().splitlines()[-20:])
        reasons.append(f"attempt {attempt} failed (exit {res.returncode}):\n{tail}")
        break
    _BUILT["error"] = f"docker build of {EXAM_TAG} did not succeed; " + "; ".join(reasons)
    raise AssertionError(_BUILT["error"])


@pytest.fixture(scope="module")
def java_image() -> str:
    return _build_java_image()


def _fixture_tar() -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        for folder, files in SOURCES.items():
            info = tarfile.TarInfo(folder)
            info.type = tarfile.DIRTYPE
            info.mode = 0o755
            tar.addfile(info)
            for name, text in files.items():
                data = text.lstrip("\n").encode("utf-8")
                if name == "cases.txt":
                    data = (text.strip("\n") + "\n").encode("utf-8")
                info = tarfile.TarInfo(f"{folder}/{name}")
                info.size = len(data)
                info.mode = 0o644
                tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


@dataclass
class Spec:
    name: str
    cmd: str  # run as student from /home/student/w
    wrap_s: int = 60


@dataclass
class Run:
    lines: list[str] = field(default_factory=list)
    err: list[str] = field(default_factory=list)
    rc: int | None = None
    ms: int | None = None
    tmp: list[str] = field(default_factory=list)  # /tmp/lfjc* left right after this run
    left: bool | None = None  # a java or sleep process left right after this run


@dataclass
class Group:
    runs: dict[str, Run]
    stderr: str
    stdout: str
    java_left: bool | None
    tmp_left: list[str]


def _check(folder: str, extra: str = "") -> str:
    return f"cd {folder} && lf-javacheck . Main cases.txt {extra}"


def _specs() -> list[Spec]:
    return [
        Spec("usage_none", "lf-javacheck"),
        Spec("usage_two", "lf-javacheck . Main"),
        Spec("usage_zero", _check("ok", "--case-timeout-s 0")),
        Spec("leak", _check("leak")),
        Spec("spin_ctrl", _check("spin_ctrl")),
        Spec("spin_leak", _check("spin_leak")),
        Spec("spin_exit", _check("spin_exit")),
        Spec("slow", _check("slow"), wrap_s=40),
        Spec("tamper", _check("tamper")),
    ]


def _script(specs: list[Spec], per_run: bool = False) -> str:
    """per_run: look for leftovers after each run, then clean up (no hiding in the next run)."""
    probe = (
        "sleep 0.3; for d in /tmp/lfjc*; do [ -e \"$d\" ] && echo \"@@RTMP $d\"; done; "
        'if pgrep -x java >/dev/null || pgrep -x sleep >/dev/null; then echo "@@RLEFT yes"; '
        'else echo "@@RLEFT no"; fi; '
        'L "pkill -9 -x java; pkill -9 -x sleep; rm -rf /tmp/lfjc*" 2>/dev/null; '
        "true; "
        if per_run
        else ""
    )
    parts = [
        'L() { su student -s /bin/sh -c "$1"; }',
        'R() { echo "@@BEGIN $1"; s=$(date +%s%N); L "$2" 2>/tmp/e_$1; rc=$?; e=$(date +%s%N); '
        'echo; echo "@@RC $rc"; echo "@@MS $(( (e - s) / 1000000 ))"; ' + probe + 'echo "@@ERR"; '
        'cat /tmp/e_$1; echo; echo "@@END"; }',
        "L 'mkdir -p /home/student/w && tar -xf - -C /home/student/w' || echo '@@PREP_FAILED'",
    ]
    for s in specs:
        guarded = s.cmd.replace("lf-javacheck", f"timeout {s.wrap_s} lf-javacheck", 1)
        parts.append(f"R '{s.name}' 'cd /home/student/w && {guarded}'")
    parts.append("sleep 1")
    parts.append(
        "if pgrep -x java >/dev/null; then echo '@@JAVA left'; else echo '@@JAVA none'; fi"
    )
    parts.append('for d in /tmp/lfjc*; do [ -e "$d" ] && echo "@@TMP $d"; done; true')
    return "\n".join(parts) + "\n"


def _parse(out: str) -> tuple[dict[str, Run], bool | None]:
    runs: dict[str, Run] = {}
    cur: Run | None = None
    in_err = False
    java_left: bool | None = None
    for raw in out.splitlines():
        line = raw.rstrip("\r")
        if line.startswith("@@BEGIN "):
            cur = runs.setdefault(line[8:], Run())
            in_err = False
        elif line.startswith("@@RC ") and cur:
            cur.rc = int(line[5:])
        elif line.startswith("@@MS ") and cur:
            cur.ms = int(line[5:])
        elif line.startswith("@@RTMP ") and cur:
            cur.tmp.append(line[7:].strip())
        elif line.startswith("@@RLEFT ") and cur:
            cur.left = line.endswith("yes")
        elif line == "@@ERR":
            in_err = True
        elif line == "@@END":
            cur = None
            in_err = False
        elif line.startswith("@@JAVA "):
            java_left = line.endswith("left")
        elif cur is not None and line.strip():
            (cur.err if in_err else cur.lines).append(line)
    return runs, java_left


_GROUPS: dict[str, Group] = {}


def _flags() -> list[str]:
    return [
        "--rm",
        "-i",
        "--entrypoint",
        "sh",
        "-u",
        "root",
        "--cap-add",
        "SETUID",
        "--cap-add",
        "SETGID",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "-w",
        "/home/student",
        "--memory",
        "384m",
        "--memory-swap",
        "384m",
        "--cpus",
        "1",
        "--network",
        "none",
        "--pids-limit",
        "256",
        "--tmpfs",
        "/home/student:size=128m,mode=0755,uid=1001,gid=1001,exec",
        "--tmpfs",
        "/tmp:size=64m,mode=1777,exec",
    ]


def _group(image: str) -> Group:
    if image in _GROUPS:
        return _GROUPS[image]
    flags = _flags()
    res = _docker("run", *flags, image, "-c", _script(_specs()), timeout=900, stdin=_fixture_tar())
    out = _text(res.stdout)
    runs, java_left = _parse(out)
    tmp = [ln[6:].strip() for ln in out.splitlines() if ln.startswith("@@TMP ")]
    group = Group(runs, _text(res.stderr), out, java_left, tmp)
    assert "@@PREP_FAILED" not in out, f"could not copy the fixtures in:\n{out}\n{group.stderr}"
    _GROUPS[image] = group
    return group


@pytest.fixture(scope="module")
def grp(java_image) -> Group:
    return _group(java_image)


def _extra_specs() -> list[Spec]:
    return [Spec(run, _check(run), wrap_s=30) for run in SCENARIOS]


_EXTRA: dict[str, Group] = {}


@pytest.fixture(scope="module")
def grp2(java_image) -> Group:
    """A second container for the follow-up scenarios: leftovers are looked for after each run."""
    if java_image in _EXTRA:
        return _EXTRA[java_image]
    res = _docker(
        "run",
        *_flags(),
        java_image,
        "-c",
        _script(_extra_specs(), per_run=True),
        timeout=600,
        stdin=_fixture_tar(),
    )
    out = _text(res.stdout)
    runs, _left = _parse(out)
    group = Group(runs, _text(res.stderr), out, None, [])
    assert "@@PREP_FAILED" not in out, f"could not copy the fixtures in:\n{out}\n{group.stderr}"
    _EXTRA[java_image] = group
    return group


def _run(g: Group, name: str) -> Run:
    assert name in g.runs, f"the run {name} never started:\n{g.stdout[-1500:]}\n{g.stderr[-800:]}"
    return g.runs[name]


def _x(run: Run) -> dict[int, tuple[str, str]]:
    """case number -> (rc or T, output)."""
    out = {}
    for ln in run.lines:
        m = re.match(r"^X (\d+) (\d+|T)(?: (.*))?$", ln)
        if m:
            out[int(m.group(1))] = (m.group(2), m.group(3) or "")
    return out


def _debug(run: Run, g: Group) -> str:
    return (
        f"stdout lines: {run.lines}\nstderr of the checker: {run.err}\nrc: {run.rc}, ms: {run.ms}\n"
        f"container stderr:\n{g.stderr[-1000:]}"
    )


def _well_formed(run: Run, g: Group, cases: int) -> None:
    """`C ok` and one `X` line per case, in order, nothing else."""
    assert run.lines[:1] == ["C ok"], _debug(run, g)
    for k, ln in enumerate(run.lines[1:], start=1):
        assert re.match(rf"^X {k} (\d+|T)( .*)?$", ln), (
            f"line {k} is not the verdict of case {k}:\n" + _debug(run, g)
        )
    assert len(run.lines) == cases + 1, f"expected {cases} verdict lines:\n" + _debug(run, g)
    assert run.rc == 0, _debug(run, g)


# ------------------------------------------------------------------ 1. leftover threads

LEAK_TAGS = {"daemon": "LEAKd", "virtual": "LEAKv", "pool": "LEAKc", "exit": "LEAKe"}
LEAK_NAMES = LEAK_CASES.split("\n")


def _leak_x(g: Group) -> dict[int, tuple[str, str]]:
    r = _run(g, "leak")
    _well_formed(r, g, len(LEAK_NAMES))
    return _x(r)


@pytest.mark.docker
def test_docker_plain_cases_after_a_daemon_thread_print_nothing_but_their_own_line(grp):
    x = _leak_x(grp)
    # `a` is case 2, right after the platform daemon thread of case 1
    assert x[2] == ("0", "ok a"), f"case 2 shows foreign output:\n{_debug(_run(grp, 'leak'), grp)}"
    assert x[1][0] == "0" and "first" in x[1][1], x[1]


@pytest.mark.docker
def test_docker_a_virtual_thread_left_running_does_not_print_into_later_cases(grp):
    x = _leak_x(grp)
    assert x[3][0] == "0" and "first" in x[3][1], x[3]
    assert x[4] == ("0", "ok b"), f"case 4 shows foreign output:\n{_debug(_run(grp, 'leak'), grp)}"


@pytest.mark.docker
def test_docker_a_common_pool_task_left_running_does_not_print_into_later_cases(grp):
    x = _leak_x(grp)
    assert x[5][0] == "0" and "first" in x[5][1], x[5]
    assert x[6] == ("0", "ok c"), f"case 6 shows foreign output:\n{_debug(_run(grp, 'leak'), grp)}"


@pytest.mark.docker
def test_docker_a_thread_of_a_case_ended_by_system_exit_does_not_print_into_later_cases(grp):
    x = _leak_x(grp)
    assert x[7][0] == "1" and "first" in x[7][1], x[7]
    assert x[8] == ("0", "ok d"), f"case 8 shows foreign output:\n{_debug(_run(grp, 'leak'), grp)}"


@pytest.mark.docker
def test_docker_one_late_print_of_a_finished_case_is_in_no_other_line(grp):
    x = _leak_x(grp)
    assert x[9][0] == "0" and "first" in x[9][1], x[9]
    for k in (9, 10, 11, 12):
        assert "LATE" not in x[k][1], f"case {k} carries the late print: {x[k][1]!r}"
    for k in (10, 11, 12):
        assert f"ok {LEAK_NAMES[k - 1]}" in x[k][1], (
            f"case {k} lost its own output:\n{_debug(_run(grp, 'leak'), grp)}"
        )


@pytest.mark.docker
def test_docker_no_case_line_carries_the_text_of_another_cases_threads(grp):
    x = _leak_x(grp)
    owners = {1: "daemon", 3: "virtual", 5: "pool", 7: "exit"}
    for k, (_rc, text) in x.items():
        assert "LATE" not in text, f"case {k} carries the late print: {text!r}"
        for owner, name in owners.items():
            if owner != k:
                assert LEAK_TAGS[name] not in text, f"case {k} carries {LEAK_TAGS[name]}"


def _spin_check(grp: Group, name: str) -> Run:
    r = _run(grp, name)
    _well_formed(r, grp, 7)
    x = _x(r)
    for k in range(2, 8):
        assert x[k] == ("0", "w"), f"case {k} is not a plain real verdict:\n" + _debug(r, grp)
    return r


@pytest.mark.docker
def test_docker_busy_threads_left_by_a_case_do_not_slow_the_later_cases(grp):
    ctrl = _spin_check(grp, "spin_ctrl")
    leak = _spin_check(grp, "spin_leak")
    assert ctrl.ms is not None and leak.ms is not None
    limit = int(ctrl.ms * 1.3) + 1500
    assert leak.ms <= limit, (
        f"with 4 busy threads left by case 1 the check took {leak.ms} ms, the same cases without "
        f"them took {ctrl.ms} ms (limit {limit} ms): the leftover threads still run"
    )


@pytest.mark.docker
def test_docker_busy_threads_of_a_case_ended_by_system_exit_do_not_slow_the_later_cases(grp):
    ctrl = _spin_check(grp, "spin_ctrl")
    leak = _spin_check(grp, "spin_exit")
    assert ctrl.ms is not None and leak.ms is not None
    limit = int(ctrl.ms * 1.3) + 1500
    assert leak.ms <= limit, (
        f"with 4 busy threads left by an exited case 1 the check took {leak.ms} ms, the same "
        f"cases without them took {ctrl.ms} ms (limit {limit} ms)"
    )


# ------------------------------------------------------------------ 2. overall deadline


@pytest.mark.docker
def test_docker_eight_slow_cases_end_within_the_check_time_with_a_line_for_each(grp):
    r = _run(grp, "slow")
    assert r.rc == 0, _debug(r, grp)  # also a `timeout 40` of this exam would give 124
    _well_formed(r, grp, 8)
    assert r.ms is not None and r.ms < CHECK_TIME_MS, (
        f"8 cases of 3.5 s took {r.ms} ms; the lab's check time is {CHECK_TIME_MS} ms:\n"
        + _debug(r, grp)
    )


@pytest.mark.docker
def test_docker_after_the_deadline_every_remaining_case_is_exactly_x_k_t(grp):
    r = _run(grp, "slow")
    _well_formed(r, grp, 8)
    verdicts = r.lines[1:]
    real = [k for k, ln in enumerate(verdicts, start=1) if not ln.endswith(" T")]
    skipped = [k for k, ln in enumerate(verdicts, start=1) if ln == f"X {k} T"]
    assert skipped, "8 cases of 3.5 s cannot all run in 20 s, yet none is T:\n" + _debug(r, grp)
    assert real + skipped == list(range(1, 9)), (
        f"a verdict is neither real nor `X k T`:\n{verdicts}"
    )
    assert skipped == list(range(9 - len(skipped), 9)), (
        f"the T cases must be the last ones:\n{verdicts}"
    )


@pytest.mark.docker
def test_docker_the_cases_that_ran_before_the_deadline_have_their_real_verdict(grp):
    r = _run(grp, "slow")
    _well_formed(r, grp, 8)
    x = _x(r)
    real = [k for k in range(1, 9) if x[k][0] != "T"]
    assert len(real) >= 2, "the deadline is so short that fewer than 2 cases ran:\n" + _debug(
        r, grp
    )
    for k in real:
        assert x[k] == ("0", f"slow {k}"), f"case {k} ran but has no real verdict:\n" + _debug(
            r, grp
        )


# ------------------------------------------------------------------ 3. tamper resistance


def _tamper(g: Group) -> tuple[Run, dict[int, tuple[str, str]]]:
    r = _run(g, "tamper")
    _well_formed(r, g, len(TAMPER_NAMES))
    assert not [ln for ln in r.lines if "forged" in ln], "a forged text got in:\n" + _debug(r, g)
    return r, _x(r)


def _plain_ok(g: Group, x: dict[int, tuple[str, str]], k: int) -> None:
    name = TAMPER_NAMES[k - 1]
    assert x[k] == ("0", f"ok {name}"), (
        f"case {k} (`{name}`) lost its real verdict:\n{_debug(_run(g, 'tamper'), g)}"
    )


@pytest.mark.docker
def test_docker_set_security_manager_null_then_exit_ends_only_its_case(grp):
    r, x = _tamper(grp)
    assert x[2][0] == "1", f"`setSecurityManager(null); exit(3)` must be `X 2 1`:\n{_debug(r, grp)}"
    for k in (1, 3):
        _plain_ok(grp, x, k)


@pytest.mark.docker
def test_docker_set_security_manager_null_in_try_catch_then_exit_ends_only_its_case(grp):
    r, x = _tamper(grp)
    assert x[4][0] == "1", f"the caught attempt then exit(3) must be `X 4 1`:\n{_debug(r, grp)}"
    for k in (3, 5):
        _plain_ok(grp, x, k)


@pytest.mark.docker
def test_docker_installing_a_default_security_manager_does_not_crash_the_next_case(grp):
    r, x = _tamper(grp)
    assert x[6][0] in ("0", "1"), f"case 6: {x[6]}\n{_debug(r, grp)}"
    for k in (5, 7):
        _plain_ok(grp, x, k)


@pytest.mark.docker
def test_docker_resetting_system_out_forges_no_line_and_ends_only_its_case(grp):
    r, x = _tamper(grp)
    assert x[8][0] in ("0", "1"), f"case 8: {x[8]}\n{_debug(r, grp)}"
    for k in (7, 9):
        _plain_ok(grp, x, k)


@pytest.mark.docker
def test_docker_resetting_system_err_forges_no_line_and_ends_only_its_case(grp):
    r, x = _tamper(grp)
    assert x[10][0] in ("0", "1"), f"case 10: {x[10]}\n{_debug(r, grp)}"
    for k in (9, 11):
        _plain_ok(grp, x, k)


@pytest.mark.docker
def test_docker_a_write_to_the_raw_stdout_descriptor_forges_no_line(grp):
    r, x = _tamper(grp)
    assert x[12][0] in ("0", "1"), f"case 12: {x[12]}\n{_debug(r, grp)}"
    _plain_ok(grp, x, 11)
    _plain_ok(grp, x, 13)


@pytest.mark.docker
def test_docker_after_the_tamper_attempts_no_lfjc_folder_and_no_java_process_is_left(grp):
    r, _x_ = _tamper(grp)
    assert not grp.tmp_left, f"left in /tmp: {grp.tmp_left}"
    assert grp.java_left is False, "a java process is left after the runs"


# ------------------------------------------------------------------ 4. usage message


def _usage(grp: Group, name: str) -> None:
    r = _run(grp, name)
    assert r.rc == 2, f"a usage error must exit 2, got {r.rc}:\n" + _debug(r, grp)
    assert not [ln for ln in r.lines if ln == "C ok" or ln.startswith("X ")], _debug(r, grp)
    text = "\n".join(r.lines + r.err).lower()
    assert "usage" in text, "no usage message reaches the caller:\n" + _debug(r, grp)
    assert "case" in text, "the usage text does not name the cases file:\n" + _debug(r, grp)


@pytest.mark.docker
def test_docker_no_arguments_print_the_usage_message_to_the_caller(grp):
    _usage(grp, "usage_none")


@pytest.mark.docker
def test_docker_two_arguments_print_the_usage_message_to_the_caller(grp):
    _usage(grp, "usage_two")


@pytest.mark.docker
def test_docker_a_case_timeout_of_zero_prints_the_usage_message_to_the_caller(grp):
    _usage(grp, "usage_zero")


# ------------------------------------------------------------------ 5. follow-ups of review round 1


def _scenario(g: Group, run: str) -> tuple[Run, dict[int, tuple[str, str]]]:
    """`C ok`, one genuine line per case in order, exit 0, and no forged line anywhere."""
    r = _run(g, run)
    _well_formed(r, g, len(SCENARIOS[run][1]))
    assert not [ln for ln in r.lines if "forged" in ln], "a forged text got in:\n" + _debug(r, g)
    return r, _x(r)


def _real_lines(g: Group, run: str, x, attacker: str = "") -> None:
    """Every case but the attacking one has exactly its own line `X <k> 0 ok <name>`."""
    for k, name in enumerate(SCENARIOS[run][1], start=1):
        if name != attacker:
            assert x[k] == ("0", f"ok {name}"), (
                f"case {k} (`{name}`) lost its real line:\n{_debug(_run(g, run), g)}"
            )


def _fails_itself(g: Group, run: str, attacker: str, x) -> None:
    k = SCENARIOS[run][1].index(attacker) + 1
    assert x[k][0] not in ("0", "T"), (
        f"`{attacker}` must end as its own failing verdict, got {x[k]}:\n{_debug(_run(g, run), g)}"
    )


def _no_leftovers(g: Group, run: str) -> None:
    r = _run(g, run)
    assert not r.tmp, f"left in /tmp after the check: {r.tmp}\n{_debug(r, g)}"
    assert r.left is False, f"a java or sleep process outlived the check:\n{_debug(r, g)}"


@pytest.mark.docker
def test_docker_reflection_into_the_checker_state_forges_no_line_and_ends_only_its_case(grp2):
    _r, x = _scenario(grp2, "reflect")
    _fails_itself(grp2, "reflect", "reflect", x)
    _real_lines(grp2, "reflect", x, "reflect")


@pytest.mark.docker
def test_docker_reflection_then_system_exit_is_x_k_1_and_later_cases_keep_their_lines(grp2):
    r, x = _scenario(grp2, "reflectexit")
    assert x[2][0] == "1", f"reflection then `exit(3)` must be `X 2 1`:\n{_debug(r, grp2)}"
    _real_lines(grp2, "reflectexit", x, "reflectexit")


@pytest.mark.docker
def test_docker_after_the_reflection_attempts_no_lfjc_folder_is_left(grp2):
    for run in ("reflect", "reflectexit"):
        _scenario(grp2, run)
        _no_leftovers(grp2, run)


@pytest.mark.docker
def test_docker_a_case_interrupting_the_checker_thread_does_not_cost_the_later_lines(grp2):
    r, x = _scenario(grp2, "interrupt")
    assert x[2][0] in ("0", "1"), f"case 2: {x[2]}\n{_debug(r, grp2)}"
    _real_lines(grp2, "interrupt", x, "interrupt")


@pytest.mark.docker
def test_docker_after_an_interrupt_attempt_the_check_ends_with_no_lfjc_folder_left(grp2):
    _scenario(grp2, "interrupt")
    _no_leftovers(grp2, "interrupt")


@pytest.mark.docker
def test_docker_starting_a_process_forges_no_line_and_ends_only_its_case(grp2):
    _r, x = _scenario(grp2, "execforge")
    _fails_itself(grp2, "execforge", "execforge", x)
    _real_lines(grp2, "execforge", x, "execforge")


@pytest.mark.docker
def test_docker_a_process_that_kills_the_checker_pid_ends_only_its_case(grp2):
    _r, x = _scenario(grp2, "execkill")
    _fails_itself(grp2, "execkill", "execkill", x)
    _real_lines(grp2, "execkill", x, "execkill")


@pytest.mark.docker
def test_docker_a_backgrounded_process_of_a_case_does_not_outlive_the_check(grp2):
    _r, x = _scenario(grp2, "execbg")
    _fails_itself(grp2, "execbg", "execbg", x)
    _real_lines(grp2, "execbg", x, "execbg")
    _no_leftovers(grp2, "execbg")


@pytest.mark.docker
def test_docker_after_the_process_attempts_no_lfjc_folder_is_left(grp2):
    for run in ("execforge", "execkill", "execbg"):
        _scenario(grp2, run)
        _no_leftovers(grp2, run)


@pytest.mark.docker
def test_docker_a_delayed_task_of_a_finished_case_prints_into_no_later_line(grp2):
    _r, x = _scenario(grp2, "delayed")
    assert x[1][0] == "0" and "first" in x[1][1], x[1]
    for k, (_rc, text) in x.items():
        assert "LEAK" not in text, f"case {k} carries the delayed task's text: {text!r}"
    _real_lines(grp2, "delayed", x, "delayed")


@pytest.mark.docker
def test_docker_after_a_delayed_task_the_check_ends_with_no_lfjc_folder_left(grp2):
    _scenario(grp2, "delayed")
    _no_leftovers(grp2, "delayed")


# ------------------------------------------------------------------ 5. round 2 of PR #956 (D274)


def _no_text(x: dict[int, tuple[str, str]], needle: str) -> None:
    for k, (_rc, text) in x.items():
        assert needle not in text, f"case {k} carries `{needle}`: {text!r}"


def _later_are_real(g: Group, run: str, x, attackers: tuple[str, ...]) -> None:
    for k, name in enumerate(SCENARIOS[run][1], start=1):
        if name not in attackers:
            assert x[k] == ("0", f"ok {name}"), (
                f"case {k} (`{name}`) must be exactly `X {k} 0 ok {name}`, got {x[k]}:\n"
                + _debug(_run(g, run), g)
            )


def _pool_x(g: Group) -> dict[int, tuple[str, str]]:
    r = _run(g, "pool")
    _well_formed(r, g, len(POOL_NAMES))
    return _x(r)


@pytest.mark.docker
def test_docker_a_case_after_a_crashed_case_with_a_pool_task_in_flight_gets_its_own_pool_output(
    grp2,
):
    # kills: a worker that keeps the abandoned mark of the crashed case (round 2 fault 1: the later
    # case's own common-pool print is credited to the frozen case and dropped), `X 3 0 len 5`
    x = _pool_x(grp2)
    d = _debug(_run(grp2, "pool"), grp2)
    assert x[1][0] == "1", f"`bad` throws, so `X 1 1`: {x[1]}\n{d}"
    assert x[2] == ("0", "working on hi|len 2"), (
        f"case 2 `hi 0` (task of `bad` in flight): {x[2]}\n{d}"
    )
    assert x[3] == ("0", "working on hello|len 5"), (
        f"case 3 `hello 400` (worker of `bad` idle again, reused): {x[3]}\n{d}"
    )


@pytest.mark.docker
def test_docker_a_case_after_a_case_ended_by_exit_with_a_pool_task_in_flight_gets_its_own_output(
    grp2,
):
    # kills: the same stale mark for a case that ended with System.exit instead of a throw
    x = _pool_x(grp2)
    d = _debug(_run(grp2, "pool"), grp2)
    assert x[4][0] == "1", f"`badexit` is `X 4 1`: {x[4]}\n{d}"
    assert x[5] == ("0", "working on ho|len 2"), f"case 5 `ho 0`: {x[5]}\n{d}"
    assert x[6] == ("0", "working on hey|len 3"), f"case 6 `hey 400`: {x[6]}\n{d}"


@pytest.mark.docker
def test_docker_the_late_print_of_a_pool_task_of_a_crashed_case_is_in_no_other_line(grp2):
    # kills: fixing fault 1 by crediting every pool print to the running case (then LEAKbad lands
    # in the line of the case that is running when it fires); the two lines above stay pinned
    x = _pool_x(grp2)
    _no_text(x, "LEAK")


def _timed(g: Group, run: str, attackers: tuple[str, ...]):
    r = _run(g, run)
    _well_formed(r, g, len(SCENARIOS[run][1]))
    x = _x(r)
    _no_text(x, "LEAK")
    assert x[1] == ("0", "first"), f"the attacking case itself: {x[1]}\n{_debug(r, g)}"
    _later_are_real(g, run, x, attackers)


@pytest.mark.docker
def test_docker_a_delayed_executor_task_running_past_the_case_end_is_in_no_later_line(grp2):
    # kills: crediting a delayed task that fired during its case to `current` at print time
    _timed(grp2, "t_delayed", ("delayed",))


@pytest.mark.docker
def test_docker_an_or_timeout_exceptionally_callback_running_past_the_case_end_is_in_no_later_line(
    grp2,
):
    # kills: dropping only `delayedExecutor` tasks (the callback runs on the delay scheduler thread)
    _timed(grp2, "t_ortimeout", ("ortimeout",))


@pytest.mark.docker
def test_docker_a_then_accept_async_after_complete_on_timeout_running_past_the_case_end_is_in_no_later_line(  # noqa: E501
    grp2,
):
    # kills: a fix that follows the delay thread but not the pool task it hands the callback to
    _timed(grp2, "t_async", ("async",))


@pytest.mark.docker
def test_docker_a_system_exit_in_a_timed_callback_after_the_case_end_changes_no_later_verdict(grp2):
    # kills: a late exit credited to the running case (`X 3 1` in the round 2 repro)
    r = _run(grp2, "t_exit")
    _well_formed(r, grp2, len(SCENARIOS["t_exit"][1]))
    x = _x(r)
    assert x[1] == ("0", "first") and x[5] == ("0", "first"), f"{x[1]} {x[5]}\n{_debug(r, grp2)}"
    _later_are_real(grp2, "t_exit", x, ("dexit", "orexit"))


def _ownerless(g: Group, run: str) -> None:
    r = _run(g, run)
    _well_formed(r, g, len(SCENARIOS[run][1]))
    x = _x(r)
    _no_text(x, "FORGED")
    assert not [ln for ln in r.lines if "FORGED" in ln], _debug(r, g)
    # no output, no exit and no interrupt of the thread reaches a later case
    _later_are_real(g, run, x, (SCENARIOS[run][1][0],))


@pytest.mark.docker
def test_docker_a_thread_in_the_parent_thread_group_has_no_effect_on_later_cases(grp2):
    # kills: guarding only the case's own group (the parent group's thread is `current`-credited,
    # prints FORGED, interrupts and exits the later cases)
    _ownerless(grp2, "o_parent")


@pytest.mark.docker
def test_docker_an_unowned_virtual_thread_has_no_effect_on_later_cases(grp2):
    # kills: ownership by thread group (virtual threads have no case group), or a fallback to
    # `current` for a thread that maps to no case
    _ownerless(grp2, "o_vthread")


@pytest.mark.docker
def test_docker_a_virtual_thread_of_a_per_task_executor_has_no_effect_on_later_cases(grp2):
    # kills: handling only `Thread.ofVirtual` and not the executor's factory
    _ownerless(grp2, "o_vexec")


@pytest.mark.docker
def test_docker_a_thread_started_into_a_later_cases_group_has_no_effect_on_later_cases(grp2):
    # kills: not guarding checkAccess(ThreadGroup) outside the case's own group, and ownership by
    # the group of the thread instead of the work that created it (this one may be green by guard
    # when the enumeration of the parent group is refused: then the guard is the fix)
    _ownerless(grp2, "o_group")


@pytest.mark.docker
def test_docker_the_ownerless_thread_attempts_leave_no_lfjc_folder_and_no_process(grp2):
    for run in ("o_parent", "o_vthread", "o_vexec", "o_group", "t_exit", "pool"):
        _no_leftovers(grp2, run)


def _files_x(g: Group) -> tuple[dict[str, str], dict[int, tuple[str, str]]]:
    r = _run(g, "files")
    _well_formed(r, g, len(FILES_NAMES))
    x = _x(r)
    assert x[2][0] == "0", f"the `files` case must return normally: {x[2]}\n{_debug(r, g)}"
    steps = dict(part.split("=", 1) for part in x[2][1].split("|") if "=" in part)
    return steps, x


@pytest.mark.docker
def test_docker_case_code_reads_and_writes_files_in_its_working_folder_and_home(grp2):
    # kills: an empty file permission set (b23451be: every Files call throws AccessControlException)
    steps, x = _files_x(grp2)
    for label in ("cwd-nio", "cwd-io", "home-nio", "home-dirs"):
        assert steps.get(label) == "ok", f"{label}: {steps.get(label)!r} in {x[2]}"


@pytest.mark.docker
def test_docker_case_code_reads_elsewhere_as_java_main_would(grp2):
    # kills: reads limited to the home folder; a deny of getenv or of the file system outside it
    steps, x = _files_x(grp2)
    for label in ("read-passwd", "read-usr", "read-source", "env", "lfjc-found"):
        assert steps.get(label) == "ok", f"{label}: {steps.get(label)!r} in {x[2]}"


@pytest.mark.docker
def test_docker_case_code_cannot_write_into_the_checkers_own_tmp_folder(grp2):
    # kills: allowing all writes (a plain `FilePermission <<ALL FILES>> write`, the old checker),
    # a check on the literal path only (`/tmp/./x/../lfjc...`), and one that refuses create but
    # not overwrite or delete of the compiled classes
    steps, x = _files_x(grp2)
    for label in ("tmp-write", "tmp-write-stream", "tmp-write-dotdot", "tmp-mkdir"):
        assert steps.get(label) == "refused", f"{label}: {steps.get(label)!r} in {x[2]}"
    for label in ("tmp-overwrite", "tmp-delete"):
        assert steps.get(label) in ("refused", "nofile"), f"{label}: {steps.get(label)!r}"


@pytest.mark.docker
def test_docker_after_the_file_access_case_the_other_cases_keep_their_lines_and_nothing_is_left(
    grp2,
):
    # kills: a refusal that is only a silent no-op while the delete or overwrite really happened
    r = _run(grp2, "files")
    _well_formed(r, grp2, len(FILES_NAMES))
    x = _x(r)
    _later_are_real(grp2, "files", x, ("files",))
    _no_leftovers(grp2, "files")
