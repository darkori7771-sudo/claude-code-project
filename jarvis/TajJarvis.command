#!/bin/bash
# Double-click to update, start and open TajJarvis. Closing this window stops it.
self="$0"; while [ -L "$self" ]; do self="$(readlink "$self")"; done
cd "$(dirname "$self")" && here="$(pwd -P)" || exit 1
export PATH="$PATH:/usr/local/bin:/opt/homebrew/bin"
command -v node >/dev/null || { echo "Node.js ёфт нашуд. Онро аз https://nodejs.org насб кунед."; exit 1; }

port="$(sed -n 's/^ *JARVIS_PORT *= *"\{0,1\}\([0-9][0-9]*\).*/\1/p' .env 2>/dev/null | tail -1)"; port="${port:-8787}"
built=web/dist/.built

echo "Навсозиро месанҷам…"
git pull --ff-only --quiet || echo "Навсозӣ нашуд, нусхаи мавҷударо сар мекунам."
version="$(git rev-parse HEAD)"
if [ "$(cat "$built" 2>/dev/null)" != "$version" ]; then
  echo "Нусхаи навро тайёр мекунам, каме интизор шавед…"
  if npm ci --no-audit --no-fund --loglevel=error && npm run build >build.log 2>&1; then echo "$version" > "$built"
  else echo "Тайёр кардан нашуд. Расми ин тирезаро ба Claude фиристед."; tail -15 build.log 2>/dev/null; exit 1; fi
fi

# Stop only an earlier copy started from this same folder.
for pid in $(lsof -ti "tcp:$port" -sTCP:LISTEN 2>/dev/null); do
  if [ "$(lsof -a -p "$pid" -d cwd -Fn 2>/dev/null | sed -n 's/^n//p')" = "$here/server" ]; then
    echo "Нусхаи кӯҳнаро мепӯшам…"; kill "$pid"
    for _ in 1 2 3 4 5 6 7 8 9 10; do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
    kill -0 "$pid" 2>/dev/null && kill -9 "$pid"
  else echo "Порти $port-ро барномаи дигар банд кардааст."; exit 1; fi
done

( for _ in $(seq 1 60); do curl -fs "http://localhost:$port/api/health" >/dev/null 2>&1 && { open "http://localhost:$port"; break; }; sleep 0.5; done ) &
echo "TajJarvis кор мекунад. Ин тирезаро напӯшед, танҳо хурд кунед."
exec npm start --silent
