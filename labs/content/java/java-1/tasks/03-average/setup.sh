#!/bin/sh
# Resets ~/average to the starter file; safe to run again.
# Root has no DAC override here (D45), so the student owns every write.
su student -s /bin/sh -c 'rm -rf /home/student/average && mkdir -p /home/student/average && cat > /home/student/average/Main.java' <<'EOF'
public class Main {
    public static void main(String[] args) {
        int a = Integer.parseInt(args[0]);
        int b = Integer.parseInt(args[1]);
        // TODO: print a divided by b, with its decimals
        System.out.println(a / b);
    }
}
EOF
exit $?
