#!/bin/sh
# Writes the answer as the student; safe to run again.
mkdir -p ~/ticket
cat > ~/ticket/Ticket.java <<'EOF'
public class Ticket {
    private static int next = 1;
    private final int number;
    private final String owner;

    public Ticket(String owner) {
        this.owner = owner;
        this.number = next;
        next++;
    }

    @Override
    public String toString() {
        return "Ticket #" + number + " for " + owner;
    }
}
EOF
