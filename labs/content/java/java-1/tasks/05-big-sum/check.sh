#!/bin/sh
# 1 file exists, 2 compiles and every run finishes, 3 small sums, 4 "2147483647 1", 5 two billion twice.
# The program runs once for all cases (lf-javacheck, as the student).
fail() {
  echo "FAIL $1 $2"
  exit 1
}
if ! su student -s /bin/sh -c 'test -f /home/student/bigsum/Main.java' </dev/null; then
  fail 1 "The file bigsum/Main.java is missing in your home folder"
fi
echo "PASS 1"
out=$(su student -s /bin/sh -c 'f=$(mktemp) && printf "%s\n" "1 2" "-5 3" "2147483647 1" "2000000000 2000000000" > "$f" && lf-javacheck /home/student/bigsum Main "$f"; rm -f "$f"' </dev/null)
case "$out" in
  "C fail "*)
    rest=${out#C fail }
    fail 2 "Main.java does not compile (line ${rest%% *}): ${rest#* }"
    ;;
esac
if printf '%s\n' "$out" | grep -Eq '^X [0-9]+ (1|124|137|T)( |$)'; then
  fail 2 "Your program stopped with an error, or never finished. Run it with two numbers, for example java Main 1 2"
fi
echo "PASS 2"
has() { printf '%s\n' "$out" | grep -qxF "X $1 0 $2"; }
has 1 3 && has 2 -2 || fail 3 "Main 1 2 should print 3 and Main -5 3 should print -2. Small sums must stay right"
echo "PASS 3"
has 3 2147483648 || fail 4 "Main 2147483647 1 should print 2147483648. An int has no room for that number, so it wrapped around. Make sure the numbers are added in a bigger box, not only stored in one"
echo "PASS 4"
has 4 4000000000 || fail 5 "Main 2000000000 2000000000 should print 4000000000. Make sure the numbers are added in a bigger box, not only stored in one"
echo "PASS 5"
exit 0
