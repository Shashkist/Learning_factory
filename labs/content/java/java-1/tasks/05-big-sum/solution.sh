#!/bin/sh
# Writes the answer as the student; safe to run again.
mkdir -p ~/bigsum
cat > ~/bigsum/Main.java <<'EOF'
public class Main {
    public static void main(String[] args) {
        int a = Integer.parseInt(args[0]);
        int b = Integer.parseInt(args[1]);
        long sum = (long) a + b;
        System.out.println(sum);
    }
}
EOF
