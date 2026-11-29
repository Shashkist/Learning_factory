#!/bin/sh
ss -H -ltnp 'sport = :9090' | grep -o 'pid=[0-9]*' | cut -d= -f2 > ~/pid.txt
