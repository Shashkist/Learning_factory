import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileDescriptor;
import java.io.FileOutputStream;
import java.io.PrintStream;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.charset.StandardCharsets;
import java.nio.file.DirectoryStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.security.AccessController;
import java.security.CodeSource;
import java.security.Permission;
import java.security.PermissionCollection;
import java.security.PrivilegedAction;
import java.security.Permissions;
import java.security.Policy;
import java.security.ProtectionDomain;
import java.lang.management.ManagementFactory;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ScheduledThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Stream;
import javax.tools.Diagnostic;
import javax.tools.DiagnosticCollector;
import javax.tools.JavaCompiler;
import javax.tools.JavaFileObject;
import javax.tools.StandardJavaFileManager;
import javax.tools.ToolProvider;

/** One-JVM checker: compiles a student's sources once and runs every case in this JVM. See README.md. */
public class JavaCheck {
    /** Thrown by the security manager in place of System.exit; an Error, so a catch (Exception) misses it. */
    static class ExitError extends Error {
        ExitError() {
            super("exit");
        }
    }

    /** The thread group of one case: its output, and whether the case called System.exit or Runtime.halt. */
    static class CaseGroup extends ThreadGroup {
        final Cap cap = new Cap(256 * 1024);
        volatile boolean exited;

        CaseGroup(String name) {
            super(name);
        }
    }

    /** The checker's own thread, which may end the JVM. */
    static volatile Thread checkerThread;

    /** The checker's own temp folder (real path), which case code may read but not change. */
    static volatile Path checkerDir;

    /** The loader of one case's classes; the frames of its classes on a thread's stack say which case that thread is working for. */
    static class CaseLoader extends URLClassLoader {
        final CaseGroup group;

        CaseLoader(URL[] urls, CaseGroup group) {
            super(urls, ClassLoader.getPlatformClassLoader());
            this.group = group;
        }

        @Override
        protected PermissionCollection getPermissions(CodeSource cs) {
            // Only what ordinary programs need: read system properties and the environment, shut down their own executors
            // (checkAccess(Thread) still guards the checker thread), and the files `java Main` has as the
            // student; writes into the checker's own folder are refused in checkWrite and checkDelete.
            return casePermissions();
        }
    }

    static Permissions casePermissions() {
        Permissions perms = new Permissions();
        perms.add(new java.util.PropertyPermission("*", "read"));
        perms.add(new RuntimePermission("modifyThread"));
        perms.add(new RuntimePermission("getenv.*"));
        perms.add(new java.io.FilePermission("<<ALL FILES>>", "read,write,delete,readlink"));
        return perms;
    }

    /** What case code may do; checkPermission falls back to it for threads the JDK runs with a restricted inherited context. */
    static final Permissions CASE_PERMS = casePermissions();

    /** Interrupts case threads away from the checker thread: Thread.interrupt() may be overridden by case code. */
    static class Reaper extends Thread {
        final Thread[] victims;

        Reaper(Thread[] victims) {
            super("lf-reaper");
            this.victims = victims;
            setDaemon(true);
        }

        @Override
        public void run() {
            for (Thread t : victims) {
                if (t == null) {
                    break;
                }
                try {
                    t.interrupt();
                } catch (Throwable e) {
                    // the case's override failed: contained here
                }
            }
        }
    }

    static final StackWalker WALKER = StackWalker.getInstance(
            java.util.EnumSet.of(StackWalker.Option.RETAIN_CLASS_REFERENCE, StackWalker.Option.SHOW_HIDDEN_FRAMES));

    /**
     * The case the current thread is working for now: the case whose classes are on its stack, innermost first
     * (a lambda or a callback of a case run by any thread, a pool worker or the delay scheduler included).
     * A thread running no case's code belongs to no case. Ownership is the work, so it ends with the work.
     */
    static CaseGroup caseOf() {
        // Privileged: the walk reads class loaders, which the (permissionless) student frames may not.
        return AccessController.doPrivileged((PrivilegedAction<CaseGroup>) () -> WALKER.walk(frames -> {
            for (java.util.Iterator<StackWalker.StackFrame> it = frames.iterator(); it.hasNext();) {
                ClassLoader l = it.next().getDeclaringClass().getClassLoader();
                if (l instanceof CaseLoader) {
                    return ((CaseLoader) l).group;
                }
            }
            return null;
        }));
    }

    /** The case group a thread sits in, if any. */
    static CaseGroup groupOf(Thread t) {
        for (ThreadGroup g = t.getThreadGroup(); g != null; g = g.getParent()) {
            if (g instanceof CaseGroup) {
                return (CaseGroup) g;
            }
        }
        return null;
    }

    /** True when the permission check comes from ProcessHandle.current(), which lets a program print its own pid; destroying or listing processes is another call. */
    static boolean asksOwnPid() {
        return StackWalker.getInstance().walk(
                f -> f.anyMatch(x -> x.getClassName().equals("java.lang.ProcessHandleImpl") && x.getMethodName().equals("current")));
    }

    /** True when a path is, or lies under, the checker's own folder (symbolic links and `..` resolved). */
    static boolean inCheckerDir(String file) {
        Path root = checkerDir;
        if (root == null) {
            return false;
        }
        return AccessController.doPrivileged((PrivilegedAction<Boolean>) () -> {
            try {
                Path p = Paths.get(file).toAbsolutePath().normalize();
                Path probe = p;
                while (probe != null && !Files.exists(probe)) {
                    probe = probe.getParent();
                }
                if (probe == null) {
                    return false;
                }
                return probe.toRealPath().resolve(probe.relativize(p)).normalize().startsWith(root);
            } catch (Exception e) {
                return true;
            }
        });
    }

    /** Drops the JDK delay scheduler's pending tasks (delayedExecutor, orTimeout, completeOnTimeout), so none fires into a later case. Needs --add-opens java.base/java.util.concurrent; without it, nothing happens. */
    static void dropDelayed() {
        try {
            java.lang.reflect.Field f = Class.forName("java.util.concurrent.CompletableFuture$Delayer").getDeclaredField("delayer");
            f.setAccessible(true);
            ((ScheduledThreadPoolExecutor) f.get(null)).getQueue().clear();
        } catch (Throwable e) {
            // best effort
        }
    }

    /** System.out for every case thread: each write goes to the case of the writing thread, so a thread that outlives its case cannot write into the next one. */
    static class Router extends java.io.OutputStream {
        @Override
        public void write(int b) {
            CaseGroup g = caseOf();
            if (g != null) {
                g.cap.write(b);
            }
        }

        @Override
        public void write(byte[] b, int off, int len) {
            CaseGroup g = caseOf();
            if (g != null) {
                g.cap.write(b, off, len);
            }
        }
    }

    /** Keeps the first max bytes and drops the rest, so a case that prints forever cannot fill the heap. */
    static class Cap extends java.io.OutputStream {
        private final ByteArrayOutputStream buf = new ByteArrayOutputStream();
        private final int max;
        private boolean closed;

        Cap(int max) {
            this.max = max;
        }

        @Override
        public synchronized void write(int b) {
            if (!closed && buf.size() < max) {
                buf.write(b);
            }
        }

        @Override
        public synchronized void write(byte[] b, int off, int len) {
            int room = max - buf.size();
            if (!closed && room > 0) {
                buf.write(b, off, Math.min(len, room));
            }
        }

        /** Nothing written after this is kept. */
        synchronized void freeze() {
            closed = true;
        }

        synchronized String text() {
            return new String(buf.toByteArray(), StandardCharsets.UTF_8);
        }
    }

    static String message(boolean he, String key, String a, String b) {
        switch (key) {
            case "semi":
                return he ? "חסר `;` בסוף השורה" : "a `;` is missing";
            case "unknown":
                return he ? "השם `" + a + "` לא מוכר" : "the name `" + a + "` is not known";
            case "types":
                return he ? "אי אפשר לשים " + a + " בתוך " + b : a + " cannot be put into " + b;
            case "ret":
                return he ? "חסר `return` בשיטה" : "a `return` is missing";
            case "public":
                return he
                        ? "המחלקה `" + a + "` חייבת להיות בקובץ " + a + ".java"
                        : "public class `" + a + "` must be in a file named " + a + ".java";
            case "string":
                return he ? "מחרוזת לא נסגרה בגרשיים" : "a string is not closed with a quote";
            case "brace":
                return he ? "חסר `}` בסוף" : "a `}` is missing";
            default:
                return he ? "שגיאה בקוד" : "there is an error in the code";
        }
    }

    static String plain(boolean he, Diagnostic<? extends JavaFileObject> d) {
        String code = d.getCode();
        String text = d.getMessage(Locale.ENGLISH);
        if (code.equals("compiler.err.expected") && text.contains("';'")) {
            return message(he, "semi", "", "");
        }
        if (code.startsWith("compiler.err.cant.resolve")) {
            String name = "";
            try {
                CharSequence src = d.getSource().getCharContent(true);
                name = src.subSequence((int) d.getStartPosition(), (int) d.getEndPosition()).toString();
            } catch (Exception e) {
                // no source text: keep the name empty
            }
            return message(he, "unknown", name, "");
        }
        if (code.equals("compiler.err.prob.found.req")) {
            Matcher m = Pattern.compile("(\\w+) cannot be converted to (\\w+)").matcher(text);
            if (m.find()) {
                return message(he, "types", m.group(1), m.group(2));
            }
        }
        if (code.equals("compiler.err.missing.ret.stmt")) {
            return message(he, "ret", "", "");
        }
        if (code.equals("compiler.err.class.public.should.be.in.file")) {
            Matcher m = Pattern.compile("class (\\w+) is public").matcher(text);
            if (m.find()) {
                return message(he, "public", m.group(1), "");
            }
        }
        if (code.equals("compiler.err.unclosed.str.lit")) {
            return message(he, "string", "", "");
        }
        if (code.equals("compiler.err.premature.eof")) {
            return message(he, "brace", "", "");
        }
        return message(he, "other", "", "");
    }

    static String oneLine(String text) {
        if (text.endsWith("\n")) {
            text = text.substring(0, text.length() - 1);
        }
        return text.replace("\n", "|");
    }

    static void deleteTree(Path dir) {
        try (Stream<Path> s = Files.walk(dir)) {
            s.sorted(Comparator.reverseOrder()).forEach(p -> p.toFile().delete());
        } catch (Exception e) {
            // best effort
        }
    }

    /** Ends the JVM; halt, so an abandoned case cannot keep it alive. */
    static void finish(PrintStream real, Path tmp, int code) {
        real.flush();
        deleteTree(tmp);
        Runtime.getRuntime().halt(code);
    }

    /** Interrupts the case's threads from a thread of their own, so an override cannot run on the checker thread. */
    static void reap(CaseGroup group) {
        try {
            Thread[] all;
            int c;
            do {
                all = new Thread[group.activeCount() + 16];
                c = group.enumerate(all, true);
            } while (c >= all.length);
            Reaper r = new Reaper(all);
            r.start();
            r.join(1000);
        } catch (Throwable e) {
            // best effort
        }
    }

    /** Runs one case like a separate `java Main args`; returns 0, 1, 124 or 137. */
    static int runCase(CaseGroup group, Path classes, String mainName, String[] args, long deadline) throws Exception {
        int[] rc = {0};
        // The parent is the platform loader: student code cannot see JavaCheck.
        CaseLoader loader = new CaseLoader(new URL[] {classes.toUri().toURL()}, group);
        Thread t = new Thread(group, () -> {
            try {
                Method main = loader.loadClass(mainName).getDeclaredMethod("main", String[].class);
                main.setAccessible(true);
                main.invoke(null, (Object) args);
            } catch (InvocationTargetException e) {
                rc[0] = e.getCause() instanceof OutOfMemoryError ? 137 : 1;
            } catch (OutOfMemoryError e) {
                rc[0] = 137;
            } catch (Throwable e) {
                rc[0] = 1;
            }
        });
        try {
            t.start();
            // Like a real JVM: wait for every non-daemon thread of the case, until the deadline.
            // System.exit or Runtime.halt from any thread of the case ends it at once.
            while (!group.exited) {
                Thread[] all;
                int c;
                do {
                    all = new Thread[group.activeCount() + 16];
                    c = group.enumerate(all, true);
                } while (c >= all.length);
                Thread live = null;
                for (int i = 0; i < c; i++) {
                    if (all[i].isAlive() && !all[i].isDaemon()) {
                        live = all[i];
                        break;
                    }
                }
                if (live == null) {
                    break;
                }
                long left = (deadline - System.nanoTime()) / 1000000L;
                if (left <= 0) {
                    return 124;
                }
                try {
                    // not live.join(): a case's Thread subclass may override it
                    Thread.sleep(Math.min(left, 2));
                } catch (InterruptedException e) {
                    // a case tried to interrupt the checker: the flag is cleared, go on waiting
                }
            }
            if (group.exited) {
                return 1;
            }
            try {
                loader.close();
            } catch (Exception e) {
                // best effort
            }
            return rc[0];
        } finally {
            group.cap.freeze();
            reap(group);
            dropDelayed();
        }
    }

    public static void main(String[] args) throws Exception {
        PrintStream real = new PrintStream(new FileOutputStream(FileDescriptor.out), true, "UTF-8");
        // The whole check, JVM start and compile included, ends 2 s before the lab's check time.
        long total = System.nanoTime() - ManagementFactory.getRuntimeMXBean().getUptime() * 1000000L;
        boolean he = false;
        int timeoutS = 0;
        int totalS = 20;
        List<String> pos = new ArrayList<>();
        try {
            timeoutS = 4;
            for (int i = 0; i < args.length; i++) {
                if (args[i].equals("--lang")) {
                    he = args[++i].equals("he");
                } else if (args[i].equals("--case-timeout-s")) {
                    timeoutS = Integer.parseInt(args[++i]);
                } else if (args[i].equals("--total-timeout-s")) {
                    totalS = Integer.parseInt(args[++i]);
                } else {
                    pos.add(args[i]);
                }
            }
        } catch (RuntimeException e) {
            pos.clear();
        }
        if (pos.size() != 3 || timeoutS < 1 || totalS < 1) {
            // On stdout: the wrapper drops stderr.
            real.println("usage: lf-javacheck <src-dir> <MainClass> <cases-file> [--case-timeout-s N] [--total-timeout-s N] [--lang en|he]");
            System.exit(2);
        }

        total += totalS * 1000000000L - 2000000000L;
        Path out = Files.createTempDirectory("lfjc");
        int code = 0;
        try {
            List<File> files = new ArrayList<>();
            try (DirectoryStream<Path> ds = Files.newDirectoryStream(Paths.get(pos.get(0)), "*.java")) {
                for (Path p : ds) {
                    files.add(p.toFile());
                }
            }
            if (files.isEmpty()) {
                real.println("C fail 0 " + message(he, "other", "", ""));
                finish(real, out, 0);
            }
            JavaCompiler javac = ToolProvider.getSystemJavaCompiler();
            DiagnosticCollector<JavaFileObject> diags = new DiagnosticCollector<>();
            StandardJavaFileManager fm = javac.getStandardFileManager(diags, Locale.ENGLISH, StandardCharsets.UTF_8);
            boolean ok = javac.getTask(null, fm, diags, List.of("-d", out.toString(), "-Xlint:none"), null,
                    fm.getJavaFileObjectsFromFiles(files)).call();
            if (!ok) {
                for (Diagnostic<? extends JavaFileObject> d : diags.getDiagnostics()) {
                    if (d.getKind() == Diagnostic.Kind.ERROR) {
                        String file = d.getSource() == null ? "" : Paths.get(d.getSource().getName()).getFileName().toString();
                        String suffix = file.isEmpty() || file.equals(pos.get(1) + ".java") ? "" : " (" + file + ")";
                        real.println("C fail " + d.getLineNumber() + " " + plain(he, d) + suffix);
                        break;
                    }
                }
                finish(real, out, 0);
            }
            real.println("C ok");

            List<String[]> cases = new ArrayList<>();
            for (String line : Files.readAllLines(Paths.get(pos.get(2)), StandardCharsets.UTF_8)) {
                String t = line.trim();
                if (!t.isEmpty() && !t.startsWith("#")) {
                    cases.add(t.split("\\s+"));
                }
            }
            // System.exit and Runtime.halt both go through checkExit; needs -Djava.security.manager=allow.
            // The JDK prints its setSecurityManager warning on the original stderr; the wrapper drops it.
            checkerThread = Thread.currentThread();
            checkerDir = out.toRealPath();
            // JavaCheck itself keeps every permission; student classes (empty domains) get none from any policy.
            final ProtectionDomain mine = JavaCheck.class.getProtectionDomain();
            final Policy old = Policy.getPolicy();
            Policy.setPolicy(new Policy() {
                @Override
                public boolean implies(ProtectionDomain d, Permission p) {
                    return d == mine || old.implies(d, p);
                }
            });
            System.setSecurityManager(new SecurityManager() {
                @Override
                public void checkExit(int status) {
                    if (Thread.currentThread() == checkerThread) {
                        return;
                    }
                    CaseGroup g = caseOf();
                    if (g != null) {
                        g.exited = true;
                        g.cap.freeze();
                    }
                    throw new ExitError();
                }

                @Override
                public void checkPermission(Permission p) {
                    if (Thread.currentThread() == checkerThread) {
                        return;
                    }
                    if (p instanceof RuntimePermission) {
                        String n = p.getName();
                        // A case cannot remove or replace this manager, nor reset System.out/err/in.
                        if (n.equals("setSecurityManager") || n.equals("createSecurityManager") || n.equals("setIO")) {
                            throw new SecurityException("not allowed in a check: " + n);
                        }
                    }
                    // Student classes have an empty protection domain: whatever the JDK does on their behalf
                    // inside doPrivileged passes, what they ask for themselves does not.
                    if (p instanceof RuntimePermission && p.getName().equals("manageProcess") && asksOwnPid()) {
                        return;
                    }
                    try {
                        AccessController.checkPermission(p);
                    } catch (java.security.AccessControlException e) {
                        // A pool worker or virtual thread runs with a restricted inherited context; what its
                        // case frames may do is the case's own permissions.
                        if (caseOf() == null || !CASE_PERMS.implies(p)) {
                            throw e;
                        }
                    }
                }

                @Override
                public void checkAccess(Thread t) {
                    Thread me = Thread.currentThread();
                    if (me == checkerThread) {
                        return;
                    }
                    if (t == checkerThread) {
                        throw new SecurityException("not allowed in a check: the checker thread");
                    }
                    if (t == me) {
                        return;
                    }
                    CaseGroup mine = caseOf();
                    CaseGroup theirs = groupOf(t);
                    if (me instanceof Reaper && mine == null) {
                        return;
                    }
                    // Only a case's own threads, and its virtual ones (they sit in no group). The threads of
                    // another case are out of reach; the JDK's own threads are reached by the JDK acting for
                    // itself (doPrivileged), never by case code.
                    if (theirs != null && theirs != mine) {
                        throw new SecurityException("not allowed in a check: a thread of another case");
                    }
                    if (theirs == null && mine != null && !t.isVirtual()) {
                        AccessController.checkPermission(new RuntimePermission("modifyThreadGroup"));
                    }
                    super.checkAccess(t);
                }

                @Override
                public void checkAccess(ThreadGroup g) {
                    if (Thread.currentThread() == checkerThread) {
                        return;
                    }
                    for (ThreadGroup x = g; x != null; x = x.getParent()) {
                        if (x instanceof CaseGroup) {
                            if (x != caseOf()) {
                                throw new SecurityException("not allowed in a check: the group of another case");
                            }
                            return;
                        }
                    }
                    // Not a case's group: only the JDK acting for itself (doPrivileged), never case code.
                    AccessController.checkPermission(new RuntimePermission("modifyThreadGroup"));
                }

                @Override
                public ThreadGroup getThreadGroup() {
                    // A thread that case code creates joins that case's group, wherever the creating thread sits.
                    CaseGroup g = Thread.currentThread() == checkerThread ? null : caseOf();
                    return g != null ? g : super.getThreadGroup();
                }

                @Override
                public void checkExec(String cmd) {
                    if (Thread.currentThread() != checkerThread) {
                        throw new SecurityException("not allowed in a check: starting a process");
                    }
                }

                @Override
                public void checkDelete(String file) {
                    if (Thread.currentThread() != checkerThread && inCheckerDir(file)) {
                        throw new SecurityException("not allowed in a check: the checker's folder");
                    }
                    super.checkDelete(file);
                }

                @Override
                public void checkWrite(String file) {
                    if (Thread.currentThread() != checkerThread) {
                        if (inCheckerDir(file)) {
                            throw new SecurityException("not allowed in a check: the checker's folder");
                        }
                        // Paths that lead to the checker's stdout; the pipe's owner also protects them.
                        String f = file.replace('\\', '/');
                        if (f.startsWith("/proc/") || f.startsWith("/dev/std") || f.startsWith("/dev/fd/")) {
                            throw new SecurityException("not allowed in a check: " + f);
                        }
                    }
                    super.checkWrite(file);
                }

                @Override
                public void checkWrite(FileDescriptor fd) {
                    if (Thread.currentThread() != checkerThread && (fd == FileDescriptor.out || fd == FileDescriptor.err)) {
                        throw new SecurityException("not allowed in a check: raw stdout");
                    }
                }
            });
            // The JDK's shared delay scheduler (orTimeout, completeOnTimeout, delayedExecutor) takes the group of the thread
            // that first uses it; start it here so it is not born inside a case group and kept by that case.
            CompletableFuture.delayedExecutor(0, TimeUnit.MILLISECONDS).execute(() -> { });
            PrintStream sink = new PrintStream(java.io.OutputStream.nullOutputStream());
            int n = 0;
            boolean stop = false;
            for (String[] a : cases) {
                n++;
                if (stop || total - System.nanoTime() <= 0) {
                    real.println("X " + n + " T");
                    stop = true;
                    continue;
                }
                CaseGroup group = new CaseGroup("case" + n);
                System.setOut(new PrintStream(new Router(), true, "UTF-8"));
                System.setErr(sink);
                System.setIn(new ByteArrayInputStream(new byte[0]));
                long own = System.nanoTime() + timeoutS * 1000000000L;
                boolean byTotal = total - own < 0;
                int rc = runCase(group, out, pos.get(1), a, byTotal ? total : own);
                String text = oneLine(group.cap.text());
                if (rc == 124) {
                    stop = true;
                }
                if (rc == 124 && byTotal) {
                    real.println("X " + n + " T");
                } else {
                    real.println("X " + n + " " + rc + (text.isEmpty() ? "" : " " + text));
                }
                real.flush();
            }
        } catch (Throwable e) {
            code = 1;
        } finally {
            finish(real, out, code);
        }
    }
}
