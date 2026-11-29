#!/bin/sh
cat /var/log/lab-diag/orders.log > /dev/null
ss -H -ltnp 'sport = :5050' | grep -o '(("[^"]*"' | tr -d '("' > ~/blocker.txt
