#!/bin/sh
ss -H -ltnp | grep '"inventory"' | awk '{print $4}' | sed 's/.*://' > ~/port.txt
