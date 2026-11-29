# פתרון

```bash
cat > ~/review/median.py <<'EOF'
def median(values):
    """Return the median of a non-empty list of numbers."""
    if not values:
        raise ValueError("median of an empty list")
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2 == 1:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2
EOF
python3 -c 'from median import median; a = [4, 1, 3, 2]; print(median(a), a)'
```

בקוד שניתן היו שני באגים, והקוד נראה מסודר. הוא מיין את הרשימה שקיבל עם `values.sort()`, וזה משנה את הרשימה של מי שקרא לו: התשובה נכונה, והרשימה השתנתה מאחורי הגב של הקורא. `sorted(values)` יוצר במקום זה רשימה חדשה. ולרשימה עם שני ערכים באמצע הוא החזיר אחד מהם, `values[mid]`, במקום את הממוצע של שניהם: `median([4, 1, 3, 2])` חייבת להיות 2.5 ולא 3.

כשעוזר כותב קוד, האחריות עליו עדיין שלכם: הריצו אותו על מקרים עם כמות אי-זוגית וזוגית, בדקו שהקלט לא נגע, ובדקו את המקרה הקיצוני של רשימה ריקה.
