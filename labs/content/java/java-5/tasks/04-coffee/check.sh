#!/bin/sh
# 1 file exists, 2 compiles with the given files and every run finishes, 3 three lines (Main 2), 4 the price (the total),
# 5 the text of line 1 (label, the default method, override), 6 other shot counts, 7 more than three shots,
# 8 each coffee keeps its own shots, 9 longer lists, 10 private field. Item 10 runs a small Probe program that reads the
# fields with reflection, so the name of the field does not matter. Cases 2 to 5 are not in the checklist.
# The program runs once for all cases (lf-javacheck, as the student). Root cannot read the student's files (D45).
# The given Priced.java and Main.java (the same text as setup.sh writes). Every behaviour item is judged with them,
# never with the student's own copies; a student file that differs (ignoring spaces and blank lines) is compared
# before any item-2 result is judged and fails item 2 with the changed-file hint, whatever the run did.
PRICED='public interface Priced {
    int priceInCents();

    default String label() {
        return "Price: " + priceInCents() + " cents";
    }

    static Priced free() {
        return () -> 0;
    }
}'
MAIN='public class Main {
    public static void main(String[] args) {
        Priced[] items = new Priced[args.length];
        int total = 0;
        for (int i = 0; i < args.length; i++) {
            items[i] = new Coffee(Integer.parseInt(args[i]));
            total += items[i].priceInCents();
        }
        for (int i = 0; i < args.length; i++) {
            java.lang.System.out.println(items[i].label());
        }
        java.lang.System.out.println("Total " + total + " cents");
        java.lang.System.out.println(Priced.free().label());
    }
}'
fail() {
  echo "FAIL $1 $2"
  exit 1
}
if ! su student -s /bin/sh -c 'test -f /home/student/coffee/Coffee.java' </dev/null; then
  fail 1 "The file coffee/Coffee.java is missing in your home folder"
fi
echo "PASS 1"
# $1 the file, $2 its given text: true when the student's copy is the same ignoring spaces and blank lines
same() {
  mine=$(su student -s /bin/sh -c "tr -d ' \t\r\n' < /home/student/coffee/$1" </dev/null 2>/dev/null)
  given=$(printf '%s' "$2" | sed 's/java\.lang\.System/System/g' | tr -d ' \t\r\n')
  [ "$mine" = "$given" ]
}
changed() {
  fail 2 "$1 was changed: it differs from the given one, and the checks always run the given $1 with your Coffee.java. Put $1 back as it was and edit only Coffee.java. To get the original back, first copy your class outside the task folder (for example cp Coffee.java ~/), then press Restart task (it restores the given files and a starter Coffee.java), then paste your class back"
}
same Priced.java "$PRICED" || changed Priced.java
same Main.java "$MAIN" || changed Main.java
FILES=$(printf '@@@ Priced.java\n%s\n@@@ Main.java\n%s\n' "$PRICED" "$MAIN")
out=$(printf '%s\n' "$FILES" | su student -s /bin/sh -c 'd=$(mktemp -d) && f=$(mktemp) && cp /home/student/coffee/Coffee.java "$d" && while IFS= read -r l; do case "$l" in "@@@ "*) o="$d/${l#@@@ }"; : > "$o" ;; *) printf "%s\012" "$l" >> "$o" ;; esac; done && printf "%s\n" "2" "1" "4" "6 3" "5 0 2 7 1" > "$f" && lf-javacheck "$d" Main "$f"; rm -rf "$d" "$f"')
case "$out" in
  "C fail "*)
    rest=${out#C fail }
    fail 2 "Your code does not compile (line ${rest%% *}): ${rest#* }. The check compiles only your class file and the given Priced.java and Main.java"
    ;;
esac
if printf '%s\n' "$out" | grep -Eq '^X [0-9]+ (124|137|T)( |$)'; then
  fail 2 "Your program never finished. Look for a loop that does not end, and run it with a coffee, for example java Main 2"
fi
crashed=$(printf '%s\n' "$out" | sed -nE 's/^X ([0-9]+) 1( .*)?$/\1/p' | head -1)
if [ -n "$crashed" ]; then
  case "$crashed" in 1) c="2" ;; 2) c="1" ;; 3) c="4" ;; 4) c="6 3" ;; *) c="5 0 2 7 1" ;; esac
  fail 2 "Your program stopped with an error on java Main $c. Run it yourself and read the first line of the error message"
fi
echo "PASS 2"
res() { printf '%s\n' "$out" | sed -n "s/^X $1 0 *//p" | head -1; }
line() { res "$1" | cut -d'|' -f"$2"; }
shown() {
  l=$(printf '%s\n' "$out" | grep -E "^X $1( |\$)" | head -1)
  case "$l" in
    "X $1 0") echo "it printed nothing" ;;
    "X $1 0 "*) echo "it printed $(printf '%s' "${l#X $1 0 }" | cut -c1-90 | sed 's/|/, /g')" ;;
    *) echo "it stopped with an error" ;;
  esac
}
# The text a right answer prints for a list of shot counts, lines joined with |.
expect() {
  e=""
  t=0
  for n in $1; do
    p=$((300 + 50 * n))
    e="${e:+$e|}Coffee with $n shots, Price: $p cents"
    t=$((t + p))
  done
  printf '%s' "$e|Total $t cents|Price: 0 cents"
}
say() { printf '%s' "$1" | sed 's/|/, /g' | cut -c1-90; }
r=$(res 1)
if [ -z "$r" ]; then
  fail 3 "Main 2 printed nothing. The given Main.java prints a line for each coffee, then the total, then the label of a free item."
fi
count=$(( $(printf '%s' "$r" | tr -cd '|' | wc -c) + 1 ))
[ "$count" = 3 ] || fail 3 "Main 2 should print three lines, the coffee, the total and the free one, but it printed $count: $(shown 1). Main.java does the printing, so Coffee.java itself must never print, it only returns values."
echo "PASS 3"
if [ "$(line 1 2)" != "Total 400 cents" ]; then
  case "$(line 1 1)" in
    "Coffee with 0 shots"*)
      fail 4 "Main 2 should print Coffee with 2 shots, Price: 400 cents on line 1, but $(shown 1). The coffee did not keep its shots. In the constructor a bare shots is the parameter, so copy the parameter into its field with this. in front of the field" ;;
  esac
fi
[ "$(line 1 2)" = "Total 400 cents" ] || fail 4 "Main 2 should print Total 400 cents on line 2, but $(shown 1). priceInCents() has to return 300 plus 50 for each shot of this coffee: a coffee with 2 shots costs 400"
echo "PASS 4"
l1=$(line 1 1)
if [ "$l1" != "Coffee with 2 shots, Price: 400 cents" ]; then
  case "$l1" in
    "Price: 400 cents")
      fail 5 "Main 2 should print Coffee with 2 shots, Price: 400 cents on line 1, but $(shown 1): the start of the line is missing, so the label() of Priced still runs for a Coffee. To replace a method of the interface you must override it: exactly the same name, with the same small and capital letters, and exactly the same parameters, with @Override above it, so the compiler checks it for you" ;;
    "Coffee with 2 shots, Price: 0 cents")
      fail 5 "Main 2 should print Coffee with 2 shots, Price: 400 cents on line 1, but $(shown 1): the price shown is 0, so the text of the interface was built for another item and not for this coffee. Inside the class the interface's own version of the method is reached with the name of the interface, a dot and the word super, and it works on this very coffee" ;;
  esac
  fail 5 "Main 2 should print Coffee with 2 shots, Price: 400 cents on line 1, but $(shown 1). Compare letter by letter: the word Coffee, the number of shots, the word shots in the plural, the comma with one space after it, and then the text of the interface"
fi
echo "PASS 5"
want=$(expect "1")
[ "$(res 2)" = "$want" ] || fail 6 "Main 1 should print $(say "$want"), but $(shown 2). It has to work for any number of shots, not only the example: use the shots of the coffee in priceInCents() and in label(), with no fixed numbers in the code"
echo "PASS 6"
want=$(expect "4")
[ "$(res 3)" = "$want" ] || fail 7 "Main 4 should print $(say "$want"), but $(shown 3). Every shot costs 50, however many there are: three, four or more, with no limit on the shots that are paid"
echo "PASS 7"
want=$(expect "6 3")
[ "$(res 4)" = "$want" ] || fail 8 "Main 6 3 should print $(say "$want"), but $(shown 4). Coffees made one after the other must each keep their own shots. A static field is one box shared by every coffee, so the last one made overwrites the others: the field must not be static"
echo "PASS 8"
want=$(expect "5 0 2 7 1")
[ "$(res 5)" = "$want" ] || fail 9 "Main 5 0 2 7 1 should print $(say "$want"), but $(shown 5). It has to work for any amount of coffees, five or more, so nothing in the class may limit how many coffees there are"
echo "PASS 9"
probe='import java.lang.reflect.Field;
import java.lang.reflect.Modifier;

public class Probe {
    public static void main(String[] args) {
        StringBuilder open = new StringBuilder();
        for (Field f : Coffee.class.getDeclaredFields()) {
            int m = f.getModifiers();
            if (!Modifier.isPrivate(m) && !(Modifier.isStatic(m) && Modifier.isFinal(m))) {
                open.append(f.getName()).append(" ");
            }
        }
        java.lang.System.out.println("open:" + open);
    }
}'
pfiles=$(printf '@@@ Priced.java\n%s\n@@@ Probe.java\n%s\n' "$PRICED" "$probe")
pout=$(printf '%s\n' "$pfiles" | su student -s /bin/sh -c 'd=$(mktemp -d) && f=$(mktemp) && cp /home/student/coffee/Coffee.java "$d" && while IFS= read -r l; do case "$l" in "@@@ "*) o="$d/${l#@@@ }"; : > "$o" ;; *) printf "%s\012" "$l" >> "$o" ;; esac; done && echo x > "$f" && lf-javacheck "$d" Probe "$f"; rm -rf "$d" "$f"')
opened=$(printf '%s\n' "$pout" | sed -n 's/^X 1 0 *//p' | head -1)
if [ "$opened" != "open:" ]; then
  names=$(printf '%s' "$opened" | sed 's/^open: *//; s/ *$//; s/ /, /g')
  [ -n "$names" ] || names="a field"
  fail 10 "These fields are not private: $names. Write private in front of each field, so that only the class itself can change it"
fi
echo "PASS 10"
exit 0
