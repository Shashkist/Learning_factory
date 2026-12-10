#!/bin/sh
# 1 file exists, 2 compiles and every run finishes, 3 first multiple found, 4 stops at the first, 5 none.
# The program runs once for all cases (lf-javacheck, as the student).
fail() {
  echo "FAIL $1 $2"
  exit 1
}
if ! su student -s /bin/sh -c 'test -f /home/student/search/Main.java' </dev/null; then
  fail 1 "The file search/Main.java is missing in your home folder"
fi
echo "PASS 1"
out=$(su student -s /bin/sh -c 'f=$(mktemp) && printf "%s\n" "3 8 14 20 22" "7" "21 14" "1 2 3" "5 14 3 28" > "$f" && lf-javacheck /home/student/search Main "$f"; rm -f "$f"' </dev/null)
case "$out" in
  "C fail "*)
    rest=${out#C fail }
    fail 2 "Main.java does not compile (line ${rest%% *}): ${rest#* }"
    ;;
esac
if printf '%s\n' "$out" | grep -Eq '^X [0-9]+ (1|124|137|T)( |$)'; then
  fail 2 "Your program stopped with an error, or never finished. Run it with some numbers, for example java Main 3 8 14"
fi
echo "PASS 2"
has() { printf '%s\n' "$out" | grep -qxF "X $1 0 $2"; }
has 1 14 && has 2 7 || fail 3 "Main 3 8 14 20 22 should print 14 and Main 7 should print 7. Test every number, and print the first one that is a multiple of 7"
echo "PASS 3"
has 3 21 && has 5 14 || fail 4 "Main 21 14 should print only 21, and Main 5 14 3 28 only 14. Leave the loop as soon as you have found the first multiple"
echo "PASS 4"
has 4 none || fail 5 "Main 1 2 3 should print none. When no number is a multiple of 7, say so after the loop"
echo "PASS 5"
exit 0
