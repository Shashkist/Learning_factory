#!/bin/sh
# Writes the answer as the student; safe to run again.
mkdir -p ~/months
cat > ~/months/Main.java <<'EOF'
public class Main {
    public static void main(String[] args) {
        int month = Integer.parseInt(args[0]);
        switch (month) {
            case 1: case 3: case 5: case 7: case 8: case 10: case 12:
                System.out.println(31); break;
            case 2:
                System.out.println(28); break;
            case 4: case 6: case 9: case 11:
                System.out.println(30); break;
            default:
                System.out.println("invalid");
        }
    }
}
EOF
