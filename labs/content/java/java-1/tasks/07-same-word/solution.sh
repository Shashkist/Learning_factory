#!/bin/sh
# Writes the answer as the student; safe to run again.
mkdir -p ~/sameword
cat > ~/sameword/Main.java <<'EOF'
public class Main {
    public static void main(String[] args) {
        String a = args[0];
        String b = args[1];
        if (a.equals(b)) {
            System.out.println("same");
        } else {
            System.out.println("different");
        }
    }
}
EOF
