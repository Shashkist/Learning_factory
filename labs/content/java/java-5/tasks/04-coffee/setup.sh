#!/bin/sh
# Resets ~/coffee to the given Priced.java and Main.java and the starter Coffee.java; safe to run again.
# Root has no DAC override here (D45), so the student owns every write.
su student -s /bin/sh -c 'rm -rf /home/student/coffee && mkdir -p /home/student/coffee && cat > /home/student/coffee/Priced.java' <<'EOF'
public interface Priced {
    int priceInCents();

    default String label() {
        return "Price: " + priceInCents() + " cents";
    }

    static Priced free() {
        return () -> 0;
    }
}
EOF
su student -s /bin/sh -c 'cat > /home/student/coffee/Main.java' <<'EOF'
public class Main {
    public static void main(String[] args) {
        Priced[] items = new Priced[args.length];
        int total = 0;
        for (int i = 0; i < args.length; i++) {
            items[i] = new Coffee(Integer.parseInt(args[i]));
            total += items[i].priceInCents();
        }
        for (int i = 0; i < args.length; i++) {
            System.out.println(items[i].label());
        }
        System.out.println("Total " + total + " cents");
        System.out.println(Priced.free().label());
    }
}
EOF
su student -s /bin/sh -c 'cat > /home/student/coffee/Coffee.java' <<'EOF'
public class Coffee implements Priced {
    // TODO: add a private field for the shots

    public Coffee(int shots) {
        // TODO: keep the shots in the field (use this.)
    }

    @Override
    public int priceInCents() {
        return 0; // TODO: 300 plus 50 for each shot
    }

    // TODO: override label() so that it returns "Coffee with ", the shots, " shots, " and then the text of the interface's own label()
}
EOF
exit $?
