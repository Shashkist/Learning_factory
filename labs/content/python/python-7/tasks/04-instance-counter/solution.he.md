# פתרון

```bash
cat > ~/counter.py <<'EOS'
class Visitor:
    count = 0

    def __init__(self, name):
        self.name = name
        Visitor.count += 1
EOS
cd ~ && python3 -c "from counter import Visitor; print(Visitor.count); a = Visitor('Dana'); b = Visitor('Omer'); print(Visitor.count, a.count, b.count)"
```

`count = 0` נמצא בגוף ה-class, ולכן יש `count` אחד, שנשמר ב-class, וכל instance קורא אותו משם. `Visitor.count += 1` משנה את המספר המשותף הזה. השוו ל-`self.count += 1`: השורה הזאת קוראת את המספר של ה-class, מוסיפה אחד ושומרת את התוצאה ב-instance, כך שלכל מבקר יש `count` פרטי משלו ו-`Visitor.count` נשאר `0`. ערך שמתאר את כל האובייקטים של ה-class שייך ל-class, וערך שמתאר אובייקט אחד שייך ל-`self`.
