# פתרון

```bash
cat > ~/scores.py <<'EOF'
import sys

pairs = []
for arg in sys.argv[1:]:
    name, score = arg.split(":")
    pairs.append((name, int(score)))

pairs.sort(key=lambda pair: pair[1], reverse=True)
for name, score in pairs:
    print(name, score)
EOF
python3 ~/scores.py dana:70 omer:95 noa:80
```

כל זוג הוא tuple `(name, score)`. `key=lambda pair: pair[1]` אומר ל-`sort` להשוות לפי האיבר השני בכל tuple, הציון, ו-`reverse=True` שם את הגבוה ראשון. ה-`int(...)` חשוב: כטקסט `"9"` גדול מ-`"100"`, כי טקסט מושווה אות אחרי אות. `print(name, score)` שם רווח בודד בין הארגומנטים שלו.
