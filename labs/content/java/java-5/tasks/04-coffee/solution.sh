#!/bin/sh
# Writes the answer as the student; safe to run again.
mkdir -p ~/coffee
cat > ~/coffee/Coffee.java <<'EOF'
public class Coffee implements Priced {
    private final int shots;

    public Coffee(int shots) {
        this.shots = shots;
    }

    @Override
    public int priceInCents() {
        return 300 + 50 * shots;
    }

    @Override
    public String label() {
        return "Coffee with " + shots + " shots, " + Priced.super.label();
    }
}
EOF
