#!/bin/sh
# Resets ~/ticket to the given Main.java and the starter Ticket.java; safe to run again.
# Root has no DAC override here (D45), so the student owns every write.
su student -s /bin/sh -c 'rm -rf /home/student/ticket && mkdir -p /home/student/ticket && cat > /home/student/ticket/Main.java' <<'EOF'
public class Main {
    public static void main(String[] args) {
        Ticket[] tickets = new Ticket[args.length];
        for (int i = 0; i < args.length; i++) {
            tickets[i] = new Ticket(args[i]);
        }
        for (int i = 0; i < args.length; i++) {
            System.out.println(tickets[i]);
        }
    }
}
EOF
su student -s /bin/sh -c 'cat > /home/student/ticket/Ticket.java' <<'EOF'
public class Ticket {
    // TODO: a private static counter for all tickets (it starts at 1),
    // and a private field for the number and one for the owner of each ticket

    public Ticket(String owner) {
        // TODO: keep the owner (use this.), give the ticket the next number, and move the counter on
    }

    // TODO: add toString, so that println(ticket) shows Ticket #<number> for <owner>
}
EOF
exit $?
