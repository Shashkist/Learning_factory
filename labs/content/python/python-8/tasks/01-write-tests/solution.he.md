# פתרון

```bash
cat > ~/slug/test_slugify.py <<'EOF'
from slugify import slugify


def test_basic():
    assert slugify("Hello, World!") == "hello-world"


def test_spaces():
    assert slugify("  many   spaces  ") == "many-spaces"


def test_dashes():
    assert slugify("--x--") == "x"


def test_digits():
    assert slugify("Python 3 Rocks") == "python-3-rocks"
EOF
cd ~/slug && pytest
```

`pytest` אוסף כל פונקציה ששמה מתחיל ב-`test_` בקובץ ששמו מתחיל ב-`test_`. כל בדיקה קוראת לפונקציה עם קלט, ומשתמשת ב-`assert` כדי להגיד מה התשובה צריכה להיות. `assert` שנכשל מכשיל את הבדיקה, ו-`pytest` מראה את שני הצדדים. כתבו בדיקה אחת לכל התנהגות, כדי שבדיקה אדומה תגיד לכם איזו התנהגות נשברה.
