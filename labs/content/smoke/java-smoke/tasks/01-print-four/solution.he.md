# פתרון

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

## למה זה עובד

המחשב מתחיל כל תוכנית ג'אווה ב-`main`, ולכן המחלקה צריכה שיטה כזאת. הקובץ נקרא `Main.java` כי המחלקה נקראת `Main`. `System.out.println(4)` כותבת את המספר 4 ומעבר שורה.
