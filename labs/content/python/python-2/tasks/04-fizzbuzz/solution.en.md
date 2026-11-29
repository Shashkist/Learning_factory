# Solution

```bash
cat > ~/fizz.py <<'EOF'
for i in range(1, 31):
    if i % 15 == 0:
        print("FizzBuzz")
    elif i % 3 == 0:
        print("Fizz")
    elif i % 5 == 0:
        print("Buzz")
    else:
        print(i)
EOF
python3 ~/fizz.py > ~/fizz.txt
cat ~/fizz.txt
```

The order matters: a multiple of both, like 15 or 30, is also a multiple of 3, so if the `i % 3` test came first it would print `Fizz` and never reach `FizzBuzz`. Test the most specific case first. `range(1, 31)` gives 1 to 30, because the stop value is not included.
