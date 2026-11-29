#!/bin/sh
cat > ~/team.py <<'EOS'
class Team:
    def __init__(self):
        self.members = []

    def add(self, member):
        self.members.append(member)
EOS
