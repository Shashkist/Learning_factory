# Solution

```bash
cd ~/proj
python3 -m venv .venv
.venv/bin/python report.py
cat report.txt
```

`python3 -m venv .venv` makes a folder with its own copy (really a link) of the Python interpreter, a `pyvenv.cfg` file that records where the base Python lives, `bin/activate` for your shell, and an empty `site-packages` folder where `pip install` puts packages for this project only. Packages installed inside it do not touch the system Python.

You use the environment by running its interpreter: `.venv/bin/python`. That Python sees that it sits next to a `pyvenv.cfg`, so its `sys.prefix` is the environment, and `report.py` writes that in `report.txt`. Running the same script with the system `python3` gives a report with the system prefix, and the check does not accept it.

Instead of typing the path every time you can run `source .venv/bin/activate`: it puts `.venv/bin` first in `PATH`, so plain `python` is the environment's Python until you run `deactivate`.
