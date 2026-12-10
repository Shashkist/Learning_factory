#!/bin/sh
# 1 file exists, 2 compiles and every run finishes, 3 "7 2" gives 3.5, 4 decimals stay, 5 whole result has .0.
# The program runs once for all cases (lf-javacheck, as the student).
fail() {
  echo "FAIL $1 $2"
  exit 1
}
if ! su student -s /bin/sh -c 'test -f /home/student/average/Main.java' </dev/null; then
  fail 1 "The file average/Main.java is missing in your home folder"
fi
echo "PASS 1"
out=$(su student -s /bin/sh -c 'f=$(mktemp) && printf "%s\n" "7 2" "9 4" "1 4" "10 5" "1 3" > "$f" && lf-javacheck /home/student/average Main "$f"; rm -f "$f"' </dev/null)
case "$out" in
  "C fail "*)
    rest=${out#C fail }
    fail 2 "Main.java does not compile (line ${rest%% *}): ${rest#* }"
    ;;
esac
if printf '%s\n' "$out" | grep -Eq '^X [0-9]+ (1|124|137|T)( |$)'; then
  fail 2 "Your program stopped with an error, or never finished. Run it with two numbers, for example java Main 7 2"
fi
echo "PASS 2"
has() { printf '%s\n' "$out" | grep -qxF "X $1 0 $2"; }
has 1 3.5 || fail 3 "Main 7 2 should print 3.5 and nothing else. Think about what 7 / 2 gives when both numbers are int"
echo "PASS 3"
has 2 2.25 && has 3 0.25 && has 5 0.3333333333333333 || fail 4 "Main 9 4 should print 2.25 and Main 1 4 should print 0.25 and Main 1 3 should print 0.3333333333333333. Keep the decimals for every pair"
echo "PASS 4"
has 4 2.0 || fail 5 "Main 10 5 should print 2.0, a decimal number even when the result is whole"
echo "PASS 5"
exit 0
