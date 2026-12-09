# Solution

```bash
mkdir -p ~/hello
cat > ~/hello/Main.java <<'EOF'
public class Main {
    public static void main(String[] args) {
        System.out.println(4);
    }
}
EOF
```

## Why it works

The computer starts every Java program at `main`, so the class needs one. The file is called `Main.java` because the class is called `Main`. `System.out.println(4)` writes the number 4 and a line break.
