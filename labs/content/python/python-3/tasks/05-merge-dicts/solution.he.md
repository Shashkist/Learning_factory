# פתרון

```bash
cat > ~/merge.py <<'EOF'
import sys


def parse(text):
    return dict(pair.split("=", 1) for pair in text.split(",") if pair)


merged = {**parse(sys.argv[1]), **parse(sys.argv[2])}
print(",".join(f"{key}={value}" for key, value in merged.items()))
EOF
python3 ~/merge.py a=1,b=2 b=3,c=4
```

`parse()` הופך את `a=1,b=2` ל-`{"a": "1", "b": "2"}`: הוא מפצל בפסיקים, ואז כל זוג ב-`=` הראשון. `{**a, **b}` מעתיק את הפריטים של `a` ואחר כך את הפריטים של `b`, ולכן במפתח משותף הערך המאוחר מחליף את המוקדם, והמפתח נשאר במקום הראשון שלו. כך מתקבל הסדר: המפתחות של `a` קודם, ואחריהם המפתחות החדשים של `b`. גם `a | b` וגם `a.update(b)` עושים את אותה עבודה.
