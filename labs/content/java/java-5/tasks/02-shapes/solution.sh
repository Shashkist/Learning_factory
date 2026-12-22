#!/bin/sh
# Writes the answer as the student; safe to run again.
mkdir -p ~/shapes
cat > ~/shapes/Rectangle.java <<'EOF'
public class Rectangle extends Shape {
    private final int width;
    private final int height;

    public Rectangle(int width, int height) {
        super("Rectangle");
        this.width = width;
        this.height = height;
    }

    @Override
    public int area() {
        return width * height;
    }

    @Override
    public String describe() {
        return super.describe() + ", " + width + " by " + height;
    }
}
EOF
