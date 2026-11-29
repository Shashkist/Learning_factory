#!/bin/sh
cd ~/proj || exit 1
python3 -m venv .venv || exit 1
.venv/bin/python report.py
