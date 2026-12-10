#!/bin/sh
# Writes the answer as the student; safe to run again.
mkdir -p ~/fizz
cat > ~/fizz/Main.java <<'EOF'
public class Main {
    public static void main(String[] args) {
        int n = Integer.parseInt(args[0]);
        for (int i = 1; i <= n; i++) {
            if (i % 15 == 0) { System.out.println("FizzBuzz"); }
            else if (i % 3 == 0) { System.out.println("Fizz"); }
            else if (i % 5 == 0) { System.out.println("Buzz"); }
            else { System.out.println(i); }
        }
    }
}
EOF
