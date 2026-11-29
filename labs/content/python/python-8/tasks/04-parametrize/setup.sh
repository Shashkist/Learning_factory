#!/bin/sh
# Task 04-parametrize: rebuild ~/param from scratch with the given files, owned by student.
fizzbuzz=$(cat <<'SRC_EOF'
def fizzbuzz(n):
    if n % 15 == 0:
        return "FizzBuzz"
    if n % 3 == 0:
        return "Fizz"
    if n % 5 == 0:
        return "Buzz"
    return str(n)
SRC_EOF
)
su student -s /bin/sh -c '
set -e
cd /home/student
chmod -R u+rwX param 2>/dev/null || true
rm -rf param
mkdir param
printf "%s\n" "$1" >param/fizzbuzz.py
' sh "$fizzbuzz" </dev/null
exit $?
