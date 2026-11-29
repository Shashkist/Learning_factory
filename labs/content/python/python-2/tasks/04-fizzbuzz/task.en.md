# FizzBuzz

Write the classic FizzBuzz for the numbers 1 to `30` into the file `~/fizz.txt`, one entry per line:

1. For a multiple of 3, the line is `Fizz`.
2. For a multiple of 5, the line is `Buzz`.
3. For a multiple of both 3 and 5, the line is `FizzBuzz`.
4. For every other number, the line is the number itself.

The file has exactly `30` lines. So line 1 is `1`, line 3 is `Fizz`, line 5 is `Buzz`.

Hint: use a `for` loop with `print`, and send its output to the file with `>`. Check the multiples of both first: `i % 15 == 0`.
