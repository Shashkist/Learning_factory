#!/bin/sh
if nc -z -w 2 127.0.0.1 8081; then echo open; else echo closed; fi > ~/nc-8081.txt
