#!/bin/sh
# Resets ~/fizz to the starter file; safe to run again.
# Root has no DAC override here (D45), so the student owns every write.
su student -s /bin/sh -c 'rm -rf /home/student/fizz && mkdir -p /home/student/fizz && cat > /home/student/fizz/Main.java' <<'EOF'
public class Main {
    public static void main(String[] args) {
        int n = Integer.parseInt(args[0]);
        for (int i = 1; i <= n; i++) {
            // TODO: print Fizz, Buzz or FizzBuzz instead of the number when the rules say so
            System.out.println(i);
        }
    }
}
EOF
exit $?
