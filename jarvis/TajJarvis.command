#!/bin/bash
# Double-click to update, start and open TajJarvis. It keeps running after this window is closed.
# "TajJarvis.command stop" switches it off.
self="$0"; while [ -L "$self" ]; do self="$(readlink "$self")"; done
cd "$(dirname "$self")" && here="$(pwd -P)" || exit 1
export PATH="$PATH:/usr/local/bin:/opt/homebrew/bin"
command -v node >/dev/null || { echo "Node.js ёфт нашуд. Онро аз https://nodejs.org насб кунед."; exit 1; }
mkdir -p data
log="$here/data/server.log"
port="$(sed -n 's/^ *JARVIS_PORT *= *"\{0,1\}\([0-9][0-9]*\).*/\1/p' .env 2>/dev/null | tail -1)"; port="${port:-8787}"

# Stops only a copy started from this same folder.
stop_old() {
  for pid in $(lsof -ti "tcp:$port" -sTCP:LISTEN 2>/dev/null); do
    if [ "$(lsof -a -p "$pid" -d cwd -Fn 2>/dev/null | sed -n 's/^n//p')" = "$here/server" ]; then
      kill "$pid"
      for _ in 1 2 3 4 5 6 7 8 9 10 11 12; do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
      kill -0 "$pid" 2>/dev/null && kill -9 "$pid"
    else echo "Порти $port-ро барномаи дигар банд кардааст. Расми ин тирезаро ба Claude фиристед."; exit 1; fi
  done
}
if [ "$1" = "stop" ]; then stop_old; echo "TajJarvis хомӯш шуд."; exit 0; fi

if [ -z "$TAJJARVIS_UPDATED" ]; then
  echo "Навсозиро месанҷам…"
  git pull --ff-only --quiet || echo "Навсозӣ нашуд, нусхаи мавҷударо сар мекунам."
  TAJJARVIS_UPDATED=1 exec "$here/TajJarvis.command" # the launcher itself may have changed
fi
failed() { echo; echo "Нусхаи нав тайёр нашуд. Расми ин тирезаро ба Claude фиристед."; df -h . | tail -1; [ -f build.log ] && tail -15 build.log; }

unset TAJJARVIS_UPDATED
# Packages are reinstalled only when their list has changed; a failed build leaves the previous version usable.
lock="$(cksum < package-lock.json)"
if [ "$(cat node_modules/.installed 2>/dev/null)" != "$lock" ]; then
  echo "Қисмҳоро насб мекунам, каме интизор шавед…"
  if npm ci --no-audit --no-fund --loglevel=error > build.log 2>&1; then echo "$lock" > node_modules/.installed; else failed; exit 1; fi
fi
version="$(git rev-parse HEAD)"
if [ "$(cat web/dist/.built 2>/dev/null)" != "$version" ]; then
  echo "Нусхаи навро тайёр мекунам…"
  if npm run build > build.log 2>&1; then echo "$version" > web/dist/.built
  else failed; [ -f server/dist/index.js ] && [ -f web/dist/index.html ] || exit 1; echo "Нусхаи пештараро сар мекунам."; fi
fi

stop_old
node server/keep.mjs --detach "$log"
for _ in $(seq 1 60); do
  if curl -fs --noproxy '*' "http://localhost:$port/api/health" >/dev/null 2>&1; then
    [ -n "$TAJJARVIS_NO_OPEN" ] || open "http://localhost:$port"
    grep "setup code" "$log" | tail -1
    echo; echo "✅ TajJarvis кор мекунад: http://localhost:$port"; echo "Ин тирезаро пӯшидан мумкин аст."; exit 0
  fi
  sleep 0.5
done
echo "❌ TajJarvis сар нашуд. Расми ин тирезаро ба Claude фиристед."; df -h . | tail -1; tail -20 "$log"; exit 1
