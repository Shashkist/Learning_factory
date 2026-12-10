#!/bin/sh
# Writes the answer as the student; safe to run again.
mkdir -p ~/search
cat > ~/search/Main.java <<'EOF'
public class Main {
    public static void main(String[] args) {
        boolean found = false;
        for (String word : args) {
            int n = Integer.parseInt(word);
            if (n % 7 == 0) {
                System.out.println(n);
                found = true;
                break;
            }
        }
        if (!found) { System.out.println("none"); }
    }
}
EOF
