#!/bin/sh
# Writes the answer as the student; safe to run again.
mkdir -p ~/hello
cat > ~/hello/Main.java <<'EOF'
public class Main {
    public static void main(String[] args) {
        System.out.println(4);
    }
}
EOF
