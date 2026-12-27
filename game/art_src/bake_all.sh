#!/bin/bash
# usage: bake_all.sh <size> <samples>
PY=/tmp/claude-0/s/327318189982/scratchpad/tools/bvenv/bin/python; W=/tmp/claude-0/s/327318189982/scratchpad/work; cd "$(dirname "$0")"
$PY bake.py $W/qala_uv.blend $W/bk 128 160 sky,sunind,sundir,xlamp probe && $PY bake.py $W/qala_uv.blend $W/bk $1 $2 sky,sunind,sundir,xlamp plain,burlap,metal,lmW,lmE && $PY export_map.py $W/qala_uv.blend $W/bk && echo ALLDONE
