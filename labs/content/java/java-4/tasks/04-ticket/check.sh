#!/bin/sh
# 1 file exists, 2 compiles and every run finishes, 3 three lines (Dana Omer Noa), 4 every line ends with its owner,
# 5 the numbers go 1, 2, 3, 6 the text is exact, 7 other owners and longer lists (cases 2 to 4, not in the checklist),
# 8 private fields. Item 8 runs a small Probe program that reads the fields with reflection, so the names of the
# fields do not matter.
# The program runs once for all cases (lf-javacheck, as the student). Root cannot read the student's files (D45).
# The given Main.java (the same text as setup.sh writes). Every behaviour item is judged with it, never with the
# student's own copy; a student Main.java that differs (ignoring spaces and blank lines) is compared before any
# item-2 result is judged and fails item 2 with the changed-Main hint, whatever the run did.
GIVEN='public class Main {
    public static void main(String[] args) {
        Ticket[] tickets = new Ticket[args.length];
        for (int i = 0; i < args.length; i++) {
            tickets[i] = new Ticket(args[i]);
        }
        for (int i = 0; i < args.length; i++) {
            java.lang.System.out.println(tickets[i]);
        }
    }
}'
fail() {
  echo "FAIL $1 $2"
  exit 1
}
if ! su student -s /bin/sh -c 'test -f /home/student/ticket/Ticket.java' </dev/null; then
  fail 1 "The file ticket/Ticket.java is missing in your home folder"
fi
echo "PASS 1"
MAINMSG="Main.java was changed: it differs from the given one, and the checks always run the given Main.java with your Ticket.java. Put Main.java back as it was and edit only Ticket.java. To get the original back, first copy your class outside the task folder (for example cp Ticket.java ~/), then press Restart task (it restores the given Main.java and a starter Ticket.java), then paste your class back"
mine=$(su student -s /bin/sh -c 'tr -d " \t\r\n" < /home/student/ticket/Main.java' </dev/null 2>/dev/null)
given=$(printf '%s' "$GIVEN" | sed 's/java\.lang\.System/System/g' | tr -d ' \t\r\n')
out=$(printf '%s\n' "$GIVEN" | su student -s /bin/sh -c 'd=$(mktemp -d) && f=$(mktemp) && cp /home/student/ticket/Ticket.java "$d" && cat > "$d/Main.java" && printf "%s\n" "Dana Omer Noa" "Eli Ron" "Ron Gal Tal Eli Mia" "Mia Eli Tal Gal Ron" > "$f" && lf-javacheck "$d" Main "$f"; rm -rf "$d" "$f"')
[ "$mine" = "$given" ] || fail 2 "$MAINMSG"
case "$out" in
  "C fail "*)
    rest=${out#C fail }
    fail 2 "Your code does not compile (line ${rest%% *}): ${rest#* }. The check compiles only your class file and the given Main.java"
    ;;
esac
if printf '%s\n' "$out" | grep -Eq '^X [0-9]+ (124|137|T)( |$)'; then
  fail 2 "Your program never finished. Look for a loop that does not end, and run it with some names, for example java Main Dana Omer Noa"
fi
if printf '%s\n' "$out" | grep -Eq '^X 1 1( |$)'; then
  fail 2 "Your program stopped with an error on java Main Dana Omer Noa. Run it yourself and read the first line of the error message"
fi
echo "PASS 2"
res() { printf '%s\n' "$out" | sed -n "s/^X $1 0 *//p" | head -1; }
line() { res "$1" | cut -d'|' -f"$2"; }
shown() {
  l=$(printf '%s\n' "$out" | grep -E "^X $1( |\$)" | head -1)
  case "$l" in
    "X $1 0") echo "it printed nothing" ;;
    "X $1 0 "*) echo "it printed $(printf '%s' "${l#X $1 0 }" | cut -c1-60 | sed 's/|/, /g')" ;;
    *) echo "it stopped with an error" ;;
  esac
}
# The text a right answer prints for a list of owners, lines joined with |.
expect() {
  i=1
  e=""
  for w in $1; do
    e="${e:+$e|}Ticket #$i for $w"
    i=$((i + 1))
  done
  printf '%s' "$e"
}
num() { printf '%s' "$1" | sed -n 's/^[^#]*#\([0-9][0-9]*\).*$/\1/p'; }
r=$(res 1)
if [ -z "$r" ]; then
  fail 3 "Main Dana Omer Noa printed nothing. The given Main.java prints one line for each ticket."
fi
count=$(( $(printf '%s' "$r" | tr -cd '|' | wc -c) + 1 ))
[ "$count" = 3 ] || fail 3 "Main Dana Omer Noa should print three lines, but it printed $count: $(shown 1). Main.java prints one line for each ticket, so Ticket.java itself must never print, it only builds its text."
echo "PASS 3"
i=1
for name in Dana Omer Noa; do
  l=$(line 1 $i)
  case "$l" in
    *"$name") ;;
    *)
      case "$(res 1)" in
        *"Ticket@"*) fail 4 "Main Dana Omer Noa should print a line that ends with $name as line $i, but $(shown 1). When a class has no toString, Java prints the name of the class and a code. Write a toString in Ticket that returns Ticket #<number> for <owner>" ;;
      esac
      if [ "$(line 1 1 | awk '{print $NF}')" = "$(line 1 2 | awk '{print $NF}')" ] && [ "$(line 1 2 | awk '{print $NF}')" = "$(line 1 3 | awk '{print $NF}')" ]; then
        fail 4 "Main Dana Omer Noa should print a line that ends with $name as line $i, but $(shown 1): every line shows the same owner. The owner belongs to one ticket, so its field must not be static: a static field is one box shared by all the tickets, and the last owner fills it"
      fi
      fail 4 "Main Dana Omer Noa should print a line that ends with $name as line $i, but $(shown 1). The ticket has to keep its owner and show it. In the constructor a bare owner is the parameter, so copy it into the field with this. in front of the field, and use the field in toString"
      ;;
  esac
  i=$((i + 1))
done
echo "PASS 4"
a=$(num "$(line 1 1)")
b=$(num "$(line 1 2)")
c=$(num "$(line 1 3)")
if [ "$a" != 1 ] || [ "$b" != 2 ] || [ "$c" != 3 ]; then
  if [ -n "$a" ] && [ "$a" = "$b" ] && [ "$b" = "$c" ]; then
    if [ "$a" = 1 ]; then
      fail 5 "Main Dana Omer Noa should print the numbers 1, 2 and 3, but $(shown 1): every ticket is number 1. Either the counter is not static, so each ticket has its own, or the constructor sets the counter back to 1 (a reset) every time a ticket is made: set it to 1 only once, where it is declared. Each ticket starts its own counter. The counter has to belong to the whole class and be shared by all the tickets: that is the word static"
    fi
    fail 5 "Main Dana Omer Noa should print the numbers 1, 2 and 3, but $(shown 1): every ticket shows the same number. toString shows the shared counter as it is now. Each ticket must keep its own number in its own field, copied from the counter when the ticket is made"
  fi
  if [ "$a" != 1 ]; then
    fail 5 "Main Dana Omer Noa should start with ticket number 1, but $(shown 1). Check where the counter starts, and whether it moves on before or after the ticket takes its number"
  fi
  fail 5 "Main Dana Omer Noa should print the numbers 1, 2 and 3, but $(shown 1). Each new ticket takes the next number: after a ticket takes the counter's value, the counter moves on by one"
fi
echo "PASS 5"
want=$(expect "Dana Omer Noa")
[ "$r" = "$want" ] || fail 6 "Main Dana Omer Noa should print $(printf '%s' "$want" | sed 's/|/, /g'), but $(shown 1). Compare letter by letter: the capital letter, the sign #, and the spaces"
echo "PASS 6"
n=2
set -- "Eli Ron" "Ron Gal Tal Eli Mia" "Mia Eli Tal Gal Ron"
for c in "$@"; do
  want=$(expect "$c")
  if [ "$(res $n)" != "$want" ]; then
    fail 7 "Main $c should print $(printf '%s' "$want" | sed 's/|/, /g'), but $(shown $n). It has to work for any owners and any amount of tickets: every new ticket takes the next number, with no fixed names, no limit and no number written into the code, however many tickets there are"
  fi
  n=$((n + 1))
done
echo "PASS 7"
probe='import java.lang.reflect.Field;
import java.lang.reflect.Modifier;

public class Probe {
    public static void main(String[] args) {
        StringBuilder open = new StringBuilder();
        for (Field f : Ticket.class.getDeclaredFields()) {
            int m = f.getModifiers();
            if (!Modifier.isPrivate(m) && !(Modifier.isStatic(m) && Modifier.isFinal(m))) {
                open.append(f.getName()).append(" ");
            }
        }
        java.lang.System.out.println("open:" + open);
    }
}'
pout=$(printf '%s\n' "$probe" | su student -s /bin/sh -c 'd=$(mktemp -d) && f=$(mktemp) && cp /home/student/ticket/Ticket.java "$d" && cat > "$d/Probe.java" && echo x > "$f" && lf-javacheck "$d" Probe "$f"; rm -rf "$d" "$f"')
opened=$(printf '%s\n' "$pout" | sed -n 's/^X 1 0 *//p' | head -1)
if [ "$opened" != "open:" ]; then
  names=$(printf '%s' "$opened" | sed 's/^open: *//; s/ *$//; s/ /, /g')
  [ -n "$names" ] || names="a field"
  fail 8 "These fields are not private: $names. Write private in front of each field, so that only the class itself can change it. The counter is private static: private to the class, and shared by all tickets"
fi
echo "PASS 8"
exit 0
