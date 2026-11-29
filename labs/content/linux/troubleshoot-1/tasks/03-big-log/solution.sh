#!/bin/bash
du -a /var/log/lab | sort -n | tail -n 3
sudo truncate -s 0 /var/log/lab/debug-trace.log
du -a /var/log/lab
