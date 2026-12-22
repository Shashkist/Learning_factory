#!/bin/sh
# Resets ~/shapes to the given Shape.java and Main.java and the starter Rectangle.java; safe to run again.
# Root has no DAC override here (D45), so the student owns every write.
su student -s /bin/sh -c 'rm -rf /home/student/shapes && mkdir -p /home/student/shapes && cat > /home/student/shapes/Shape.java' <<'EOF'
public abstract class Shape {
    private final String name;

    protected Shape(String name) {
        this.name = name;
    }

    public String getName() {
        return name;
    }

    public abstract int area();

    public String describe() {
        return name + " with area " + area();
    }
}
EOF
su student -s /bin/sh -c 'cat > /home/student/shapes/Main.java' <<'EOF'
public class Main {
    public static void main(String[] args) {
        Shape[] shapes = new Shape[args.length / 2];
        int total = 0;
        for (int i = 0; i < shapes.length; i++) {
            int w = Integer.parseInt(args[2 * i]);
            int h = Integer.parseInt(args[2 * i + 1]);
            shapes[i] = new Rectangle(w, h);
            total += shapes[i].area();
        }
        for (int i = 0; i < shapes.length; i++) {
            System.out.println(shapes[i].describe());
        }
        System.out.println("Total area " + total);
    }
}
EOF
su student -s /bin/sh -c 'cat > /home/student/shapes/Rectangle.java' <<'EOF'
public class Rectangle extends Shape {
    // TODO: add two private fields, one for the width and one for the height

    public Rectangle(int width, int height) {
        super("Shape"); // TODO: this shape must call itself Rectangle
        // TODO: keep the width and the height in the fields (use this.)
    }

    @Override
    public int area() {
        return 0; // TODO: the width times the height
    }

    // TODO: override describe() so that it returns the text of Shape, then ", ", the width, " by " and the height
}
EOF
exit $?
