#!/bin/sh
# Writes the answer as the student; safe to run again.
mkdir -p ~/average
cat > ~/average/Main.java <<'EOF'
public class Main {
    public static void main(String[] args) {
        int a = Integer.parseInt(args[0]);
        int b = Integer.parseInt(args[1]);
        System.out.println((double) a / b);
    }
}
EOF
