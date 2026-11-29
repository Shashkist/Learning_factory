# פתרון

```bash
cat > ~/param/test_fizzbuzz.py <<'EOF'
import pytest
from fizzbuzz import fizzbuzz


@pytest.mark.parametrize(
    "n, want",
    [(1, "1"), (3, "Fizz"), (5, "Buzz"), (15, "FizzBuzz"), (7, "7")],
)
def test_fizzbuzz(n, want):
    assert fizzbuzz(n) == want
EOF
cd ~/param && pytest
```

`@pytest.mark.parametrize` מריץ את אותה פונקציה פעם אחת לכל שורה, וכל שורה היא בדיקה נפרדת בדוח. המקרים נבחרו בכוונה: כפולה של 3, כפולה של 5, כפולה של 15, ומספרים רגילים. חמש שורות שכולן בודקות את אותו דבר היו ירוקות ועדיין מפספסות באג.
