#!/bin/sh
# Writes the answer as the student; safe to run again.
mkdir -p ~/largest
cat > ~/largest/Main.java <<'EOF'
public class Main {
    static int largest(int[] numbers) {
        int best = numbers[0];
        for (int i = 1; i < numbers.length; i++) {
            if (numbers[i] > best) { best = numbers[i]; }
        }
        return best;
    }

    public static void main(String[] args) {
        int[] numbers = new int[args.length];
        for (int i = 0; i < args.length; i++) { numbers[i] = Integer.parseInt(args[i]); }
        System.out.println(largest(numbers));
    }
}
EOF
