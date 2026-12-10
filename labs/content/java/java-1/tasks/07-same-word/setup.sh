#!/bin/sh
# Resets ~/sameword to the starter file; safe to run again.
# Root has no DAC override here (D45), so the student owns every write.
su student -s /bin/sh -c 'rm -rf /home/student/sameword && mkdir -p /home/student/sameword && cat > /home/student/sameword/Main.java' <<'EOF'
public class Main {
    public static void main(String[] args) {
        String a = args[0];
        String b = args[1];
        // TODO: this test is not the one you want for text
        if (a == b) {
            System.out.println("same");
        } else {
            System.out.println("different");
        }
    }
}
EOF
exit $?
