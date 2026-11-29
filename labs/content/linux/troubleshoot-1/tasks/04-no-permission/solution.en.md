# Solution

```bash
ls -l ~/tools/report.sh
chmod u+rx ~/tools/report.sh
~/tools/report.sh
```

`ls -l` shows `----------`: the mode is `000`, so nobody has any permission, not even the owner. The owner can still change the mode, which is why `chmod` works without `sudo`.

The trap: adding only the execute permission (`chmod u+x`) gives mode `100`, and the script still fails. A script is not a program that the kernel runs directly: the kernel starts the interpreter (`/bin/sh`) and the interpreter has to read the file. So the owner needs the read permission as well as the execute permission. `chmod u+rx` gives `500`, and `chmod 755` or `chmod 700` work too.

Do not use `chmod 777`: it makes the script writable by everybody, and anyone could change what a script runs as `student`.
