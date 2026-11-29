# פתרון

```bash
cat > ~/bug/test_clamp.py <<'EOF'
from clamp import clamp


def test_above_high():
    assert clamp(15, 0, 10) == 10


def test_below_low():
    assert clamp(-3, 0, 10) == 0


def test_inside():
    assert clamp(5, 0, 10) == 5
EOF
cd ~/bug && pytest
```

`pytest` נכשל ב-`test_above_high`: זה הבאג, מוצג בעזרת בדיקה. עכשיו מתקנים את `~/bug/clamp.py`:

```bash
cat > ~/bug/clamp.py <<'EOF'
def clamp(value, low, high):
    return max(low, min(value, high))
EOF
cd ~/bug && pytest
```

כתיבת הבדיקה הנכשלת קודם מוכיחה שהבדיקה באמת יכולה להיכשל, ולכן הרצה ירוקה אחר כך אומרת משהו. היא גם מונעת מהבאג לחזור: הבדיקה נשארת בפרויקט.
