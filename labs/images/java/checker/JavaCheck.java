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
import java.security.Permission;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import javax.tools.Diagnostic;
import javax.tools.DiagnosticCollector;
import javax.tools.JavaCompiler;
import javax.tools.JavaFileObject;
import javax.tools.StandardJavaFileManager;
import javax.tools.ToolProvider;

/** One-JVM checker: compiles a student's sources once and runs every case in this JVM. See README.md. */
public class JavaCheck {
    /** Thrown by the security manager in place of System.exit. */
    static class ExitException extends SecurityException {
        ExitException() {
            super("exit");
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

    /** Runs one case on its own thread; returns 0, 1, 124 or 137. */
    static int runCase(Method main, String[] args, int timeoutS) throws InterruptedException {
        int[] rc = {0};
        Thread t = new Thread(() -> {
            try {
                main.invoke(null, (Object) args);
            } catch (InvocationTargetException e) {
                rc[0] = e.getCause() instanceof OutOfMemoryError ? 137 : 1;
            } catch (OutOfMemoryError e) {
                rc[0] = 137;
            } catch (Throwable e) {
                rc[0] = 1;
            }
        });
        t.setDaemon(true);
        t.start();
        t.join(timeoutS * 1000L);
        return t.isAlive() ? 124 : rc[0];
    }

    public static void main(String[] args) throws Exception {
        PrintStream real = new PrintStream(new FileOutputStream(FileDescriptor.out), true, "UTF-8");
        boolean he = false;
        int timeoutS = 4;
        List<String> pos = new ArrayList<>();
        try {
            for (int i = 0; i < args.length; i++) {
                if (args[i].equals("--lang")) {
                    he = args[++i].equals("he");
                } else if (args[i].equals("--case-timeout-s")) {
                    timeoutS = Integer.parseInt(args[++i]);
                } else {
                    pos.add(args[i]);
                }
            }
        } catch (RuntimeException e) {
            pos.clear();
        }
        if (pos.size() != 3) {
            System.err.println("usage: lf-javacheck <src-dir> <MainClass> <cases-file> [--case-timeout-s N] [--lang en|he]");
            System.exit(2);
        }

        Path out = Files.createTempDirectory("lfjc");
        List<File> files = new ArrayList<>();
        try (DirectoryStream<Path> ds = Files.newDirectoryStream(Paths.get(pos.get(0)), "*.java")) {
            for (Path p : ds) {
                files.add(p.toFile());
            }
        }
        JavaCompiler javac = ToolProvider.getSystemJavaCompiler();
        DiagnosticCollector<JavaFileObject> diags = new DiagnosticCollector<>();
        StandardJavaFileManager fm = javac.getStandardFileManager(diags, Locale.ENGLISH, StandardCharsets.UTF_8);
        boolean ok = javac.getTask(null, fm, diags, List.of("-d", out.toString(), "-Xlint:none"), null,
                fm.getJavaFileObjectsFromFiles(files)).call();
        if (!ok) {
            for (Diagnostic<? extends JavaFileObject> d : diags.getDiagnostics()) {
                if (d.getKind() == Diagnostic.Kind.ERROR) {
                    real.println("C fail " + d.getLineNumber() + " " + plain(he, d));
                    break;
                }
            }
            real.flush();
            Runtime.getRuntime().halt(0);
        }
        real.println("C ok");

        List<String[]> cases = new ArrayList<>();
        for (String line : Files.readAllLines(Paths.get(pos.get(2)), StandardCharsets.UTF_8)) {
            String t = line.trim();
            if (!t.isEmpty() && !t.startsWith("#")) {
                cases.add(t.split("\\s+"));
            }
        }
        URLClassLoader loader = new URLClassLoader(new URL[] {out.toUri().toURL()});
        Method main = loader.loadClass(pos.get(1)).getMethod("main", String[].class);
        // System.exit and Runtime.halt both go through checkExit; needs -Djava.security.manager=allow.
        System.setSecurityManager(new SecurityManager() {
            @Override
            public void checkExit(int status) {
                throw new ExitException();
            }

            @Override
            public void checkPermission(Permission p) {
            }
        });
        int n = 0;
        for (String[] a : cases) {
            n++;
            ByteArrayOutputStream buf = new ByteArrayOutputStream();
            PrintStream ps = new PrintStream(buf, true, "UTF-8");
            System.setOut(ps);
            System.setErr(new PrintStream(new ByteArrayOutputStream()));
            System.setIn(new ByteArrayInputStream(new byte[0]));
            int rc = runCase(main, a, timeoutS);
            ps.flush();
            String text = buf.toString("UTF-8");
            if (text.endsWith("\n")) {
                text = text.substring(0, text.length() - 1);
            }
            text = text.replace("\n", "|");
            real.println("X " + n + " " + rc + (text.isEmpty() ? "" : " " + text));
        }
        real.flush();
        // Reset first: halt would otherwise hit checkExit. Halt, so abandoned loops cannot keep the JVM alive.
        System.setSecurityManager(null);
        Runtime.getRuntime().halt(0);
    }
}
