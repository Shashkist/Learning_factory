#!/bin/sh
# 1 file exists, 2 compiles and every run finishes, 3 equal words print same, 4 different words print different.
# The program runs once for all cases (lf-javacheck, as the student).
fail() {
  echo "FAIL $1 $2"
  exit 1
}
if ! su student -s /bin/sh -c 'test -f /home/student/sameword/Main.java' </dev/null; then
  fail 1 "The file sameword/Main.java is missing in your home folder"
fi
echo "PASS 1"
out=$(su student -s /bin/sh -c 'f=$(mktemp) && printf "%s\n" "java java" "hello hello" "java Java" "cat dog" "java javascript" "javascript java" "java jave" "javascript script" "script javascript" "dog god" "aba a" "cat cut" "Java java" "dog cat" "jave java" "cut cat" "a aba" "Aa BB" "BB Aa" > "$f" && lf-javacheck /home/student/sameword Main "$f"; rm -f "$f"' </dev/null)
case "$out" in
  "C fail "*)
    rest=${out#C fail }
    fail 2 "Main.java does not compile (line ${rest%% *}): ${rest#* }"
    ;;
esac
if printf '%s\n' "$out" | grep -Eq '^X [0-9]+ (1|124|137|T)( |$)'; then
  fail 2 "Your program stopped with an error, or never finished. Run it with two words, for example java Main cat dog"
fi
echo "PASS 2"
has() { printf '%s\n' "$out" | grep -qxF "X $1 0 $2"; }
has 1 same && has 2 same || fail 3 "Main java java should print same. Two words with the same letters in the same order are the same, even when they are two separate objects"
echo "PASS 3"
has 3 different && has 4 different && has 5 different && has 6 different && has 7 different && has 8 different && has 9 different && has 10 different && has 11 different && has 12 different && has 13 different && has 14 different && has 15 different && has 16 different && has 17 different && has 18 different && has 19 different || fail 4 "Main java Java and Main cat dog should print different, and so should java javascript, java jave, javascript script, dog god, aba a, a aba, Aa BB and cat cut. Same letters in another order (dog god) is not the same word, and neither is a word that only starts with, ends with or contains the other, starts and ends with it (aba and a), has the same hashCode (Aa and BB), or has the same length and the same first and last letter. A capital letter is a different letter."
echo "PASS 4"
exit 0
