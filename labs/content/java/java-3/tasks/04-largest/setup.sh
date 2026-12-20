#!/bin/sh
# Resets ~/largest to the starter file; safe to run again.
# Root has no DAC override here (D45), so the student owns every write.
su student -s /bin/sh -c 'rm -rf /home/student/largest && mkdir -p /home/student/largest && cat > /home/student/largest/Main.java' <<'EOF'
public class Main {
    // TODO: make this method return the largest number of the array
    static int largest(int[] numbers) {
        return 0;
    }

    public static void main(String[] args) {
        int[] numbers = new int[args.length];
        // TODO: fill numbers with the whole numbers from args
        System.out.println(largest(numbers));
    }
}
EOF
exit $?
