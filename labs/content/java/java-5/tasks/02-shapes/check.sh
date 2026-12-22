#!/bin/sh
# 1 file exists, 2 compiles with the given files and every run finishes, 3 two lines (Main 3 4), 4 the area (the total),
# 5 the text of line 1 (describe, super name, override), 6 other rectangles, 7 each rectangle keeps its own sizes,
# 8 longer lists, 9 private fields. Item 9 runs a small Probe program that reads the fields with reflection, so the
# names of the fields do not matter. Cases 2 to 4 are not in the checklist.
# The program runs once for all cases (lf-javacheck, as the student). Root cannot read the student's files (D45).
# The given Shape.java and Main.java (the same text as setup.sh writes). Every behaviour item is judged with them,
# never with the student's own copies; a student file that differs (ignoring spaces and blank lines) is compared
# before any item-2 result is judged and fails item 2 with the changed-file hint, whatever the run did.
SHAPE='public abstract class Shape {
    private final String name;

    protected Shape(String name) {
        this.name = name;
    }

    public String getName() {
        return name;
    }

    public abstract int area();

    public String describe() {
        return name + " with area " + area();
    }
}'
MAIN='public class Main {
    public static void main(String[] args) {
        Shape[] shapes = new Shape[args.length / 2];
        int total = 0;
        for (int i = 0; i < shapes.length; i++) {
            int w = Integer.parseInt(args[2 * i]);
            int h = Integer.parseInt(args[2 * i + 1]);
            shapes[i] = new Rectangle(w, h);
            total += shapes[i].area();
        }
        for (int i = 0; i < shapes.length; i++) {
            java.lang.System.out.println(shapes[i].describe());
        }
        java.lang.System.out.println("Total area " + total);
    }
}'
fail() {
  echo "FAIL $1 $2"
  exit 1
}
if ! su student -s /bin/sh -c 'test -f /home/student/shapes/Rectangle.java' </dev/null; then
  fail 1 "The file shapes/Rectangle.java is missing in your home folder"
fi
echo "PASS 1"
# $1 the file, $2 its given text: true when the student's copy is the same ignoring spaces and blank lines
same() {
  mine=$(su student -s /bin/sh -c "tr -d ' \t\r\n' < /home/student/shapes/$1" </dev/null 2>/dev/null)
  given=$(printf '%s' "$2" | sed 's/java\.lang\.System/System/g' | tr -d ' \t\r\n')
  [ "$mine" = "$given" ]
}
changed() {
  fail 2 "$1 was changed: it differs from the given one, and the checks always run the given $1 with your Rectangle.java. Put $1 back as it was and edit only Rectangle.java. To get the original back, first copy your class outside the task folder (for example cp Rectangle.java ~/), then press Restart task (it restores the given files and a starter Rectangle.java), then paste your class back"
}
same Shape.java "$SHAPE" || changed Shape.java
same Main.java "$MAIN" || changed Main.java
FILES=$(printf '@@@ Shape.java\n%s\n@@@ Main.java\n%s\n' "$SHAPE" "$MAIN")
out=$(printf '%s\n' "$FILES" | su student -s /bin/sh -c 'd=$(mktemp -d) && f=$(mktemp) && cp /home/student/shapes/Rectangle.java "$d" && while IFS= read -r l; do case "$l" in "@@@ "*) o="$d/${l#@@@ }"; : > "$o" ;; *) printf "%s\012" "$l" >> "$o" ;; esac; done && printf "%s\n" "3 4" "5 2" "2 8 6 1" "6 1 2 8 5 7 9 2 1 5" > "$f" && lf-javacheck "$d" Main "$f"; rm -rf "$d" "$f"')
case "$out" in
  "C fail "*)
    rest=${out#C fail }
    fail 2 "Your code does not compile (line ${rest%% *}): ${rest#* }. The check compiles only your class file and the given Shape.java and Main.java"
    ;;
esac
if printf '%s\n' "$out" | grep -Eq '^X [0-9]+ (124|137|T)( |$)'; then
  fail 2 "Your program never finished. Look for a loop that does not end, and run it with a rectangle, for example java Main 3 4"
fi
crashed=$(printf '%s\n' "$out" | sed -nE 's/^X ([0-9]+) 1( .*)?$/\1/p' | head -1)
if [ -n "$crashed" ]; then
  case "$crashed" in 1) c="3 4" ;; 2) c="5 2" ;; 3) c="2 8 6 1" ;; *) c="6 1 2 8 5 7 9 2 1 5" ;; esac
  fail 2 "Your program stopped with an error on java Main $c. Run it yourself and read the first line of the error message"
fi
echo "PASS 2"
res() { printf '%s\n' "$out" | sed -n "s/^X $1 0 *//p" | head -1; }
line() { res "$1" | cut -d'|' -f"$2"; }
shown() {
  l=$(printf '%s\n' "$out" | grep -E "^X $1( |\$)" | head -1)
  case "$l" in
    "X $1 0") echo "it printed nothing" ;;
    "X $1 0 "*) echo "it printed $(printf '%s' "${l#X $1 0 }" | cut -c1-80 | sed 's/|/, /g')" ;;
    *) echo "it stopped with an error" ;;
  esac
}
# The text a right answer prints for a list of numbers (pairs of width and height), lines joined with |.
expect() {
  e=""
  t=0
  set -- $1
  while [ $# -ge 2 ]; do
    e="${e:+$e|}Rectangle with area $(($1 * $2)), $1 by $2"
    t=$(($t + $1 * $2))
    shift 2
  done
  printf '%s' "$e|Total area $t"
}
say() { printf '%s' "$1" | sed 's/|/, /g' | cut -c1-90; }
r=$(res 1)
if [ -z "$r" ]; then
  fail 3 "Main 3 4 printed nothing. The given Main.java prints a line for each rectangle and then the total."
fi
count=$(( $(printf '%s' "$r" | tr -cd '|' | wc -c) + 1 ))
[ "$count" = 2 ] || fail 3 "Main 3 4 should print two lines, the rectangle and the total, but it printed $count: $(shown 1). Main.java does the printing, so Rectangle.java itself must never print, it only returns values."
echo "PASS 3"
if [ "$(line 1 2)" != "Total area 12" ]; then
  case "$(line 1 1)" in
    *" 0 by 0")
      fail 4 "Main 3 4 should print Rectangle with area 12, 3 by 4 on line 1, but $(shown 1). The rectangle did not keep its sizes. In the constructor a bare width or height is the parameter, so copy each parameter into its field with this. in front of the field" ;;
  esac
fi
[ "$(line 1 2)" = "Total area 12" ] || fail 4 "Main 3 4 should print Total area 12 on line 2, but $(shown 1). area() has to return the width times the height: multiply the two sides, each one from its own rectangle. A rectangle 3 wide and 4 high has the area 12"
echo "PASS 4"
probe='import java.lang.reflect.Field;
import java.lang.reflect.Modifier;

public class Probe {
    public static void main(String[] args) {
        StringBuilder open = new StringBuilder();
        for (Field f : Rectangle.class.getDeclaredFields()) {
            int m = f.getModifiers();
            if (!Modifier.isPrivate(m) && !(Modifier.isStatic(m) && Modifier.isFinal(m))) {
                open.append(f.getName()).append(" ");
            }
        }
        java.lang.System.out.println("open:" + open);
        java.lang.System.out.println(new Rectangle(2, 3).getName());
    }
}'
pfiles=$(printf '@@@ Shape.java\n%s\n@@@ Probe.java\n%s\n' "$SHAPE" "$probe")
pout=$(printf '%s\n' "$pfiles" | su student -s /bin/sh -c 'd=$(mktemp -d) && f=$(mktemp) && cp /home/student/shapes/Rectangle.java "$d" && while IFS= read -r l; do case "$l" in "@@@ "*) o="$d/${l#@@@ }"; : > "$o" ;; *) printf "%s\012" "$l" >> "$o" ;; esac; done && echo x > "$f" && lf-javacheck "$d" Probe "$f"; rm -rf "$d" "$f"')
pres=$(printf '%s\n' "$pout" | sed -n 's/^X 1 0 *//p' | head -1)
l1=$(line 1 1)
if [ "$l1" != "Rectangle with area 12, 3 by 4" ]; then
  case "$l1" in
    "Rectangle with area 12")
      fail 5 "Main 3 4 should print Rectangle with area 12, 3 by 4 on line 1, but $(shown 1): the end of the line is missing, so the describe() of Shape still runs for a Rectangle. To replace a method of the parent you must override it: the same name and exactly the same parameters, with @Override above it, so the compiler checks it for you" ;;
    "Shape with"*)
      fail 5 "Main 3 4 should print Rectangle with area 12, 3 by 4 on line 1, but $(shown 1): the shape calls itself Shape. The name comes from the constructor: its first line hands the name to the parent with super(...), and that name has to be Rectangle" ;;
  esac
  fail 5 "Main 3 4 should print Rectangle with area 12, 3 by 4 on line 1, but $(shown 1). Compare letter by letter: the comma and the space after it, the word by in small letters, and the width before the height"
fi
name=$(printf '%s' "$pres" | cut -d'|' -f2)
[ "$name" = Rectangle ] || fail 5 "new Rectangle(2, 3).getName() should give Rectangle, but it gives $(say "$name"): the shape does not call itself Rectangle. The name comes from the constructor: its first line hands the name to the parent with super(...), and that name has to be Rectangle"
echo "PASS 5"
want=$(expect "5 2")
[ "$(res 2)" = "$want" ] || fail 6 "Main 5 2 should print $(say "$want"), but $(shown 2). It has to work for any rectangle, not only the example: use the width and the height of the object in area() and in describe(), with no fixed numbers in the code"
echo "PASS 6"
want=$(expect "2 8 6 1")
[ "$(res 3)" = "$want" ] || fail 7 "Main 2 8 6 1 should print $(say "$want"), but $(shown 3). Rectangles made one after the other must each keep their own width and height. A static field is one box shared by every rectangle, so the second one overwrites the first: the fields must not be static"
echo "PASS 7"
want=$(expect "6 1 2 8 5 7 9 2 1 5")
[ "$(res 4)" = "$want" ] || fail 8 "Main 6 1 2 8 5 7 9 2 1 5 should print $(say "$want"), but $(shown 4). It has to work for any amount of rectangles, four, five or more, so the class must not stop or limit anything after the first few"
echo "PASS 8"
opened=$(printf '%s' "$pres" | cut -d'|' -f1)
if [ "$opened" != "open:" ]; then
  names=$(printf '%s' "$opened" | sed 's/^open: *//; s/ *$//; s/ /, /g')
  [ -n "$names" ] || names="a field"
  fail 9 "These fields are not private: $names. Write private in front of each field, so that only the class itself can change it"
fi
echo "PASS 9"
exit 0
