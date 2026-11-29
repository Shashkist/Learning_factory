# A script that says "Permission denied"

The script `~/tools/report.sh` prints the status report of the team. When you run it, you get `Permission denied`. It belongs to you, so you can fix it without `sudo`.

Look at its permissions with `ls -l ~/tools/report.sh`, and give the file the permissions it needs to run as `student`, and nothing more than that: other people on the machine must not be able to change it. Do not change what is written inside the script.

When it works, running `~/tools/report.sh` prints exactly `report: 3 services ok`.
