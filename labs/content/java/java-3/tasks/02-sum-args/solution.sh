#!/bin/sh
# Writes the answer as the student; safe to run again.
mkdir -p ~/sumargs
cat > ~/sumargs/Main.java <<'EOF'
public class Main {
    public static void main(String[] args) {
        int total = 0;
        for (int i = 0; i < args.length; i++) {
            total += Integer.parseInt(args[i]);
        }
        System.out.println(total);
    }
}
EOF
