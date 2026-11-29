#!/bin/sh
# Task 01: a fresh random ~/text.txt (the most common word is always unique) and no ~/wordcount.py.
# The words are chosen as root, the files are written and removed as student.
pool="apple river stone cloud green tiger piano lemon orbit maple delta ember frost harbor island jungle"
text=$(
  set -- $(printf '%s\n' $pool | shuf -n 8)
  top=$1; shift
  {
    i=0
    while [ $i -lt 12 ]; do echo "$top"; i=$((i + 1)); done
    for w in "$@"; do
      i=0; n=$(shuf -i 3-9 -n 1)
      while [ $i -lt "$n" ]; do echo "$w"; i=$((i + 1)); done
    done
  } | shuf | xargs -n 7
)
su student -s /bin/sh -c '
set -e
cd /home/student
rm -f wordcount.py
printf "%s\n" "$1" >text.txt
' sh "$text"
exit $?
