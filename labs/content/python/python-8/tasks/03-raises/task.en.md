# Tests for errors

The folder `~/raises` holds `ages.py` with `parse_age(text)`. It returns the whole number in text made of digits, from 0 to 150: `parse_age("42")` is 42. For anything else it raises `ValueError`: for `""`, `"abc"`, `"-1"`, `"151"` and `"4.5"`.

Write `~/raises/test_ages.py` that checks both the good answer and the errors. To check that code raises an error, use `pytest.raises`:

```python
with pytest.raises(ValueError):
    parse_age("abc")
```

Run `pytest` in `~/raises`: all tests must pass. The check also runs your tests against changed versions of `parse_age` that stop raising in some cases, and your tests have to notice every one of them. Do not change `ages.py`.

Hint: text that is not a number and a number that is out of range are different mistakes. Cover each kind.
