#!/bin/sh
# Resets ~/search to the starter file; safe to run again.
# Root has no DAC override here (D45), so the student owns every write.
su student -s /bin/sh -c 'rm -rf /home/student/search && mkdir -p /home/student/search && cat > /home/student/search/Main.java' <<'EOF'
public class Main {
    public static void main(String[] args) {
        for (String word : args) {
            int n = Integer.parseInt(word);
            // TODO: stop at the first multiple of 7, and print none when there is no multiple
            if (n % 7 == 0) {
                System.out.println(n);
            }
        }
    }
}
EOF
exit $?
