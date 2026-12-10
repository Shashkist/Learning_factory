#!/bin/sh
# 1 file exists, 2 compiles and every run finishes, 3 "1" and "4", 4 "5" (Buzz), 5 "15" (FizzBuzz), 6 "0" (nothing).
# The program runs once for all cases (lf-javacheck, as the student).
fail() {
  echo "FAIL $1 $2"
  exit 1
}
if ! su student -s /bin/sh -c 'test -f /home/student/fizz/Main.java' </dev/null; then
  fail 1 "The file fizz/Main.java is missing in your home folder"
fi
echo "PASS 1"
out=$(su student -s /bin/sh -c 'f=$(mktemp) && printf "%s\n" 1 4 5 15 0 30 > "$f" && lf-javacheck /home/student/fizz Main "$f"; rm -f "$f"' </dev/null)
case "$out" in
  "C fail "*)
    rest=${out#C fail }
    fail 2 "Main.java does not compile (line ${rest%% *}): ${rest#* }"
    ;;
esac
if printf '%s\n' "$out" | grep -Eq '^X [0-9]+ (1|124|137|T)( |$)'; then
  fail 2 "Your program stopped with an error, or never finished. Run it with a number, for example java Main 5"
fi
echo "PASS 2"
has() { printf '%s\n' "$out" | grep -qxF "X $1 0${2:+ $2}"; }
has 1 1 && has 2 '1|2|Fizz|4' || fail 3 "Main 1 should print 1 and Main 4 should print 1, 2, Fizz, 4, one per line. Count from 1 up to the number itself, and print Fizz instead of a multiple of 3"
echo "PASS 3"
has 3 '1|2|Fizz|4|Buzz' || fail 4 "Main 5 should end with Buzz. Print Buzz instead of a multiple of 5"
echo "PASS 4"
has 4 '1|2|Fizz|4|Buzz|Fizz|7|8|Fizz|Buzz|11|Fizz|13|14|FizzBuzz' && has 6 '1|2|Fizz|4|Buzz|Fizz|7|8|Fizz|Buzz|11|Fizz|13|14|FizzBuzz|16|17|Fizz|19|Buzz|Fizz|22|23|Fizz|Buzz|26|Fizz|28|29|FizzBuzz' || fail 5 "Main 15 and Main 30 should end with FizzBuzz. A number that is a multiple of 3 and of 5 together needs its own answer, and it must be tested before the others"
echo "PASS 5"
has 5 '' || fail 6 "Main 0 should print nothing at all. There is no number to count"
echo "PASS 6"
exit 0
