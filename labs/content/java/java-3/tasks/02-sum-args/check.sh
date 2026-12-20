#!/bin/sh
# 1 file exists, 2 compiles and every run finishes, 3 prints something, 4 one line, 5 added not joined,
# 6 first number counts, 7 last number counts, 8 any amount of numbers (also five, the last case is not in the checklist),
# 9 long and negative numbers. Item 3 also needs one line with only a whole number, and not the untouched 0.
# The program runs once for all cases (lf-javacheck, as the student).
fail() {
  echo "FAIL $1 $2"
  exit 1
}
if ! su student -s /bin/sh -c 'test -f /home/student/sumargs/Main.java' </dev/null; then
  fail 1 "The file sumargs/Main.java is missing in your home folder"
fi
echo "PASS 1"
out=$(su student -s /bin/sh -c 'f=$(mktemp) && printf "%s\n" "1 2 3" "5 0" "0 5" "7" "10 20 12" "-5 8" "4 1 2 3 5" > "$f" && lf-javacheck /home/student/sumargs Main "$f"; rm -f "$f"' </dev/null)
case "$out" in
  "C fail "*)
    rest=${out#C fail }
    fail 2 "Main.java does not compile (line ${rest%% *}): ${rest#* }"
    ;;
esac
if printf '%s\n' "$out" | grep -Eq '^X [0-9]+ (124|137|T)( |$)'; then
  fail 2 "Your program never finished. Look for a loop that does not end, and run it with some numbers, for example java Main 1 2 3"
fi
if printf '%s\n' "$out" | grep -Eq '^X 1 1( |$)'; then
  fail 2 "Your program stopped with an error on java Main 1 2 3. Check that you never read past the last number of args"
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
# The first case has to print one line holding only a whole number (any answer to these tasks is one such line).
clean() {
  case "$(res 1)" in
    *"|"*) return 1 ;;
  esac
  printf '%s\n' "$(res 1)" | grep -Eq '^-?[0-9]+$'
}
[ -n "$(res 1)" ] || fail 3 "Main 1 2 3 printed nothing. Print the total with System.out.println, once the numbers are added up"
clean || fail 3 "Main 1 2 3 printed $(shown 1). Print only the number, on one line: no words around it, and nothing printed in the loop"
[ "$(res 1)" != 0 ] || fail 3 "Main 1 2 3 printed 0, so no number was added yet. Add each number of args to total, then print it"
echo "PASS 3"
echo "PASS 4"
[ "$(res 1)" != 123 ] || fail 5 "Main 1 2 3 printed 123: the numbers were glued side by side as text. Arguments arrive as text, so turn each one into a whole number with Integer.parseInt before you add"
echo "PASS 5"
has 2 5 || fail 6 "Main 5 0 should print 5, but $(shown 2). Start at the first number, args[0], and add every number, the first one included"
echo "PASS 6"
has 3 5 || fail 7 "Main 0 5 should print 5, but $(shown 3). The last number counts too: the loop has to reach the last place of args, not stop one before it"
echo "PASS 7"
has 4 7 && has 1 6 && has 7 15 || fail 8 "Main 7 should print 7, Main 1 2 3 should print 6 and a list of five numbers should add up too. Do not count on a fixed amount of numbers: it has to work for any amount, so loop over all of args with args.length"
echo "PASS 8"
has 5 42 && has 6 3 || fail 9 "Main 10 20 12 should print 42 and Main -5 8 should print 3. A number can have more than one digit and can be negative: let Integer.parseInt read the whole argument, not only its first digit"
echo "PASS 9"
exit 0
