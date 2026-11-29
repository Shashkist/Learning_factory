#!/bin/sh
cd ~ || exit 1
python3 -B -c '
import json

with open("config.json") as f:
    data = json.load(f)
data["debug"] = False
with open("config.json", "w") as f:
    json.dump(data, f, indent=2)
'
