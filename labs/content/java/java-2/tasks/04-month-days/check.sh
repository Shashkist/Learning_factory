#!/bin/sh
# 1 file exists, 2 compiles and every run finishes, 3 31-day months, 4 month 2, 5 30-day months, 6 not a month.
# The program runs once for all cases (lf-javacheck, as the student).
fail() {
  echo "FAIL $1 $2"
  exit 1
}
if ! su student -s /bin/sh -c 'test -f /home/student/months/Main.java' </dev/null; then
  fail 1 "The file months/Main.java is missing in your home folder"
fi
echo "PASS 1"
out=$(su student -s /bin/sh -c 'f=$(mktemp) && printf "%s\n" 1 2 3 4 5 6 7 8 9 10 11 12 13 0 > "$f" && lf-javacheck /home/student/months Main "$f"; rm -f "$f"' </dev/null)
case "$out" in
  "C fail "*)
    rest=${out#C fail }
    fail 2 "Main.java does not compile (line ${rest%% *}): ${rest#* }"
    ;;
esac
if printf '%s\n' "$out" | grep -Eq '^X [0-9]+ (1|124|137|T)( |$)'; then
  fail 2 "Your program stopped with an error, or never finished. Run it with a month number, for example java Main 5"
fi
echo "PASS 2"
has() { printf '%s\n' "$out" | grep -qxF "X $1 0 $2"; }
has 1 31 && has 3 31 && has 5 31 && has 7 31 && has 8 31 && has 10 31 && has 12 31 || fail 3 "Main 1, 3, 5, 7, 8, 10 and 12 should each print 31 and nothing else. If you see more lines, a case runs on into the next one: end each group of cases with a break"
echo "PASS 3"
has 2 28 || fail 4 "Main 2 should print 28 and nothing else. If you see more lines, the case for 2 runs on into the next one"
echo "PASS 4"
has 4 30 && has 6 30 && has 9 30 && has 11 30 || fail 5 "Main 4, 6, 9 and 11 should each print 30 and nothing else. If you see more lines, the case runs on into the default. If you see invalid or 31, check that all four months are in the group of 30-day months"
echo "PASS 5"
has 13 invalid && has 14 invalid || fail 6 "Main 13 and Main 0 should print invalid. Use default for every number that is not a month"
echo "PASS 6"
exit 0
