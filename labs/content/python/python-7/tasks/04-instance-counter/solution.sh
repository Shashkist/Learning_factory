#!/bin/sh
cat > ~/counter.py <<'EOS'
class Visitor:
    count = 0

    def __init__(self, name):
        self.name = name
        Visitor.count += 1
EOS
