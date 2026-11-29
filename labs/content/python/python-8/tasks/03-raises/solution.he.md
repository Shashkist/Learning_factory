# פתרון

```bash
cat > ~/raises/test_ages.py <<'EOF'
import pytest
from ages import parse_age


def test_ok():
    assert parse_age("42") == 42


def test_not_a_number():
    with pytest.raises(ValueError):
        parse_age("abc")


def test_negative():
    with pytest.raises(ValueError):
        parse_age("-1")


def test_too_big():
    with pytest.raises(ValueError):
        parse_age("151")
EOF
cd ~/raises && pytest
```

`with pytest.raises(ValueError):` עובר רק כשהקוד שבתוך הבלוק זורק `ValueError`: אם לא באה שגיאה, הבדיקה נכשלת. שני סוגי הטעויות הם שתי בדיקות: טקסט שאינו מספר (`"abc"`), ומספר שאסור (`"-1"`, `"151"`). קבוצת בדיקות שמדלגת על סוג אחד נותנת לבאג מהסוג הזה לעבור.
