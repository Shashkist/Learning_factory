#!/bin/sh
# PASS/FAIL 1: hello/Main.java exists. PASS/FAIL 2: running Main prints 4 (lf-javacheck, as the student).
if ! su student -s /bin/sh -c 'test -f /home/student/hello/Main.java' </dev/null; then
  echo "FAIL 1 The file hello/Main.java is missing in your home folder"
  exit 1
fi
echo "PASS 1"
out=$(su student -s /bin/sh -c 'f=$(mktemp) && echo go > "$f" && lf-javacheck /home/student/hello Main "$f"; rm -f "$f"' </dev/null)
case "$out" in
  "C fail "*)
    echo "FAIL 2 Main.java does not compile: ${out#C fail }"
    exit 1
    ;;
  "C ok
X 1 0 4")
    echo "PASS 2"
    exit 0
    ;;
esac
echo "FAIL 2 Running Main should print 4 and nothing else"
exit 1
