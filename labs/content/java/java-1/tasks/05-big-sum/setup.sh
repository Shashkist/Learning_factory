#!/bin/sh
# Resets ~/bigsum to the starter file; safe to run again.
# Root has no DAC override here (D45), so the student owns every write.
su student -s /bin/sh -c 'rm -rf /home/student/bigsum && mkdir -p /home/student/bigsum && cat > /home/student/bigsum/Main.java' <<'EOF'
public class Main {
    public static void main(String[] args) {
        int a = Integer.parseInt(args[0]);
        int b = Integer.parseInt(args[1]);
        // TODO: this sum breaks for big numbers
        int sum = a + b;
        System.out.println(sum);
    }
}
EOF
exit $?
