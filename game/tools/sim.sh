#!/bin/bash
# runs several bot matches at once without graphics; each prints its result. usage: sim.sh "args1" "args2" ...
cd "$(dirname "$0")/.."; i=0
for a in "$@"; do i=$((i+1)); ( timeout ${T:-55} godot --headless --fixed-fps 60 --audio-driver Dummy -- --autoplay --quit --nosave --fresh $a > /tmp/claude-0/s/327318189982/scratchpad/work/sim_$i.log 2>&1; echo "exit $?" >> /tmp/claude-0/s/327318189982/scratchpad/work/sim_$i.log ) & done; wait
i=0; for a in "$@"; do i=$((i+1)); L=/tmp/claude-0/s/327318189982/scratchpad/work/sim_$i.log; echo "== $a"; grep -E '^ROUND|RESULT|^exit' $L | cut -c1-900; grep -E 'SCRIPT ERROR|^ERROR|Invalid|at: .*gd:' $L | grep -vE 'splash|leaked|in use|PagedAllocator|RID alloc' | awk '!s[$0]++' | head -${E:-6}; done
