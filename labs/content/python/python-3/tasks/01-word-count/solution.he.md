# פתרון

```bash
cat > ~/wordcount.py <<'EOF'
import sys

counts = {}
for word in open(sys.argv[1]).read().split():
    counts[word] = counts.get(word, 0) + 1

print(max(counts, key=counts.get))
EOF
python3 ~/wordcount.py ~/text.txt
```

`split()` בלי ארגומנט חותך את הטקסט בכל רווח ובכל ירידת שורה, ולכן הוא קורא את כל הקובץ ומתעלם משורות ריקות. ה-dict ממפה כל מילה למספר הפעמים שראינו אותה: `counts.get(word, 0)` הוא הספירה הנוכחית, או `0` למילה חדשה. `max(counts, key=counts.get)` עובר על המפתחות ומחזיר את זה שהספירה שלו הגבוהה ביותר.
