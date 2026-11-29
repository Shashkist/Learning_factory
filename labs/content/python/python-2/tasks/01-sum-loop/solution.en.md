# Solution

```bash
cat > ~/sum.py <<'EOF'
total = 0
for i in range(1, 101):
    total += i
print(total)
EOF
python3 ~/sum.py > ~/sum.txt
cat ~/sum.txt
```

`range(1, 101)` gives 1, 2, ..., 100: the stop value (101) is never included, so to reach 100 you stop at 101. `range(1, 100)` would stop at 99 and give a sum that is too small by exactly 100. The loop adds each value to `total`, and `>` sends what `print` writes into the file.
