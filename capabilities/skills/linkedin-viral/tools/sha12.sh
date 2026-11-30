#!/bin/bash
# Print the sha12 of a text file after fixed normalisation:
# CRLF to LF, trailing spaces stripped, trailing blank lines removed.
f="${1:-/dev/stdin}"
python3 -c '
import sys,hashlib
t=open(sys.argv[1],encoding="utf-8").read().replace("\r\n","\n")
t="\n".join(l.rstrip() for l in t.split("\n")).rstrip("\n")
sys.stdout.write(t)' "$f" | shasum -a 256 | cut -c1-12
