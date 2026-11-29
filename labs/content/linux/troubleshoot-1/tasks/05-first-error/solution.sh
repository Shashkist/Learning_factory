#!/bin/bash
awk '$3 == "ERROR" {print $4; exit}' ~/logs/orders.log > ~/cause.txt
cat ~/cause.txt
