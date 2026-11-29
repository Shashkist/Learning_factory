#!/bin/sh
pkill batch-sync
sleep 1
~/orders/start.sh
curl -s http://127.0.0.1:5050/ > ~/orders-reply.txt
