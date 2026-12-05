#!/bin/sh
set -e
cd "$(dirname "$0")"
CC65=/home/claude/cc65/bin
python3 tools/extract_physics.py
python3 tools/build_assets.py 2>&1 | grep -v Deprec
$CC65/ca65 --cpu 6502 -g -l build/main.lst -I src src/main.s -o build/main.o
$CC65/ld65 -C fds.cfg -m build/main.map --dbgfile build/main.dbg build/main.o
python3 tools/mkfds.py
