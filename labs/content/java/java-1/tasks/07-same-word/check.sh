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
out=$(su student -s /bin/sh -c 'f=$(mktemp) && printf "%s\n" "java java" "hello hello" "java Java" "cat dog" "java javascript" "javascript java" "java jave" "javascript script" "script javascript" "dog god" "aba a" "cat cut" "Java java" "dog cat" "jave java" "cut cat" "a aba" "Aa BB" "BB Aa" "god dog" "trap tarp" "tarp trap" "aa a" "a aa" "bread breed" "breed bread" "angel angle" "angle angel" > "$f" && lf-javacheck /home/student/sameword Main "$f"; rm -f "$f"' </dev/null)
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
diff_ok=yes
for n in $(seq 3 28); do has "$n" different || diff_ok=no; done
[ "$diff_ok" = yes ] || fail 4 "Main java Java and Main cat dog should print different, and so should java javascript, java jave, javascript script, dog god, trap tarp, aba a, a aba, aa a, Aa BB, cat cut and bread breed. Same letters in another order (dog god, trap tarp, angel angle) is not the same word, even with the same first and last letter, and neither is a word that only starts with, ends with or contains the other, starts and ends with it (aba and a), is only copies of it (aa and a), only looks alike to a shortcut (Aa and BB), or has the same length and the same first and last letter. A capital letter is a different letter."
echo "PASS 4"
exit 0
