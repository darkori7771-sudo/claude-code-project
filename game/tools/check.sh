#!/bin/bash
# refresh the class list, then report script errors
cd "$(dirname "$0")/.."; timeout 120 godot --headless --import 2>&1 | grep -E 'SCRIPT ERROR|Parse Error|SHADER ERROR|at: GDScript|res://scripts.*:[0-9]+' | grep -vE '^\s*$' | awk '!s[$0]++' | head -${1:-40}
timeout 30 godot --headless --check-only --script tools/shots.gd 2>&1 | grep -A1 "Parse Error" | head -6
python3 tools/lint_else.py | grep -v "suspicious: 0"
