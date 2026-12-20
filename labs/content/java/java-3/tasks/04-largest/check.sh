#!/bin/sh
# 1 file exists, 2 compiles and every run finishes, 3 prints something, 4 largest (3 9 4), 5 numbers not text (9 10 4),
# 6 negative numbers, 7 first number looked at (9 3 4), 8 one number (5), 9 last number looked at (4 3 9, 7 25 100).
# Item 8 also runs a list of five numbers that the checklist does not show. Item 3 needs one line with only a whole number.
# The program runs once for all cases (lf-javacheck, as the student).
fail() {
  echo "FAIL $1 $2"
  exit 1
}
if ! su student -s /bin/sh -c 'test -f /home/student/largest/Main.java' </dev/null; then
  fail 1 "The file largest/Main.java is missing in your home folder"
fi
echo "PASS 1"
out=$(su student -s /bin/sh -c 'f=$(mktemp) && printf "%s\n" "3 9 4" "9 10 4" "-5 -2 -9" "9 3 4" "5" "4 3 9" "7 25 100" "1 8 2 3 4" "1 2 3 9 4" > "$f" && lf-javacheck /home/student/largest Main "$f"; rm -f "$f"' </dev/null)
case "$out" in
  "C fail "*)
    rest=${out#C fail }
    fail 2 "Main.java does not compile (line ${rest%% *}): ${rest#* }"
    ;;
esac
if printf '%s\n' "$out" | grep -Eq '^X [0-9]+ (124|137|T)( |$)'; then
  fail 2 "Your program never finished. Look for a loop that does not end, and run it with some numbers, for example java Main 3 9 4"
fi
if printf '%s\n' "$out" | grep -Eq '^X 1 1( |$)'; then
  fail 2 "Your program stopped with an error on java Main 3 9 4. Check that you never read past the last place of an array"
fi
echo "PASS 2"
res() { printf '%s\n' "$out" | sed -n "s/^X $1 0 *//p" | head -1; }
has() { [ "$(res "$1")" = "$2" ]; }
shown() {
  line=$(printf '%s\n' "$out" | grep -E "^X $1( |\$)" | head -1)
  case "$line" in
    "X $1 0") echo "it printed nothing" ;;
    "X $1 0 "*) echo "it printed $(printf '%s' "${line#X $1 0 }" | cut -c1-30 | sed 's/|/, /g')" ;;
    *) echo "it stopped with an error" ;;
  esac
}
[ -n "$(res 1)" ] || fail 3 "Main 3 9 4 printed nothing. main has to print the value that the method returns, with System.out.println"
# The first case has to print one line holding only a whole number (any answer to these tasks is one such line).
clean() {
  case "$(res 1)" in
    *"|"*) return 1 ;;
  esac
  printf '%s\n' "$(res 1)" | grep -Eq '^-?[0-9]+$'
}
clean || fail 3 "Main 3 9 4 printed $(shown 1). Print only the number, on one line: no words around it, and nothing printed in the loop"
echo "PASS 3"
has 1 9 || fail 4 "Main 3 9 4 should print 9, the largest, but $(shown 1). Keep the biggest number seen so far, compare every other number with it, and return it. Giving back only the first number, the last one or the smallest is not enough"
echo "PASS 4"
has 2 10 || fail 5 "Main 9 10 4 should print 10, but $(shown 2). Text is compared letter by letter, so 9 comes out bigger than 10. Turn every argument into a whole number with Integer.parseInt first, then compare the numbers"
echo "PASS 5"
has 3 -2 || fail 6 "Main -5 -2 -9 should print -2, but $(shown 3). All the numbers are negative, so a best that starts at 0 is never beaten. Start from a number of the array itself"
echo "PASS 6"
has 4 9 || fail 7 "Main 9 3 4 should print 9, but $(shown 4). The first number can be the largest, so make sure it is looked at too"
echo "PASS 7"
has 5 5 && has 8 8 && has 9 9 || fail 8 "Main 5 should print 5 and a list of five numbers should work too (for Main 5, $(shown 5)). It has to work for any amount of numbers: use the length of the array and never a fixed count"
echo "PASS 8"
has 6 9 && has 7 100 || fail 9 "Main 4 3 9 should print 9 and Main 7 25 100 should print 100. The last number can be the largest: the loop has to reach the last place of the array"
echo "PASS 9"
exit 0
