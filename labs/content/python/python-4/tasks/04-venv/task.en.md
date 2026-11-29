# A virtual environment

The folder `~/proj` holds a small project with a script, `~/proj/report.py`. When it runs, it writes `~/proj/report.txt` with facts about the Python that ran it.

1. In `~/proj`, create a virtual environment in a folder named `.venv`: `python3 -m venv .venv`. It ends up at `~/proj/.venv`.
2. Run `report.py` with the Python of that environment, not with the system `python3`: `.venv/bin/python report.py` from `~/proj`.

Do not edit `report.py`, it is part of the lab. When you are done, `~/proj/report.txt` exists and was written by the Python of your environment.

Try it from `~/proj`: `.venv/bin/python -c 'import sys; print(sys.prefix)'` prints the path of the environment.

Hint: each Python, the system one and the one in `.venv/bin`, knows where it lives, and `report.py` writes that down. The check reads `report.txt` and also looks inside `~/proj/.venv`. If you run the script before the environment exists, or with plain `python3`, the report says so, and you can remove `report.txt` and run it again.
