#!/bin/sh
# Resets ~/months to the starter file; safe to run again.
# Root has no DAC override here (D45), so the student owns every write.
su student -s /bin/sh -c 'rm -rf /home/student/months && mkdir -p /home/student/months && cat > /home/student/months/Main.java' <<'EOF'
public class Main {
    public static void main(String[] args) {
        int month = Integer.parseInt(args[0]);
        switch (month) {
            case 1: case 3: case 5: case 7: case 8: case 10: case 12:
                System.out.println(31);
            case 2:
                System.out.println(28);
            case 4: case 6: case 9: case 11:
                System.out.println(30);
            default:
                System.out.println("invalid");
        }
    }
}
EOF
exit $?
