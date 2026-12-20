#!/bin/sh
# Resets ~/sumargs to the starter file; safe to run again.
# Root has no DAC override here (D45), so the student owns every write.
su student -s /bin/sh -c 'rm -rf /home/student/sumargs && mkdir -p /home/student/sumargs && cat > /home/student/sumargs/Main.java' <<'EOF'
public class Main {
    public static void main(String[] args) {
        int total = 0;
        // TODO: add every number from args to total (Integer.parseInt turns text into a number)
        System.out.println(total);
    }
}
EOF
exit $?
