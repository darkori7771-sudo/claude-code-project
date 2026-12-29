#!/bin/bash
# Updates, starts and opens TajJarvis. On a Mac it first makes TajJarvis.app and lets that start everything, so that
# no Terminal window is needed and macOS asks for permissions in the name of TajJarvis.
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
# Built on this Mac, so it needs no certificate. Rebuilt only when its own source changes: macOS forgets permissions then.
app="$HOME/Applications/TajJarvis.app"
make_app() {
  local src=deploy/mac/TajJarvis.applescript icon=web/public/icon-512.png dir new stamp
  stamp="$(cat "$src" "$icon" | cksum) $here"
  [ "$(cat "$app/Contents/Resources/stamp" 2>/dev/null)" = "$stamp" ] && return 0
  dir="$(mktemp -d)" && new="$dir/TajJarvis.app" || return 1
  sed -e "s|@LAUNCHER@|$here/TajJarvis.command|" -e "s|@LOG@|$here/data/start.log|" "$src" > "$dir/source.applescript"
  osacompile -s -o "$new" "$dir/source.applescript" || return 1
  plutil -replace CFBundleIdentifier -string tj.tajjarvis.app "$new/Contents/Info.plist" || return 1
  plutil -replace CFBundleName -string TajJarvis "$new/Contents/Info.plist"
  plutil -remove CFBundleIconName "$new/Contents/Info.plist" >/dev/null 2>&1
  rm -f "$new/Contents/Resources/Assets.car"
  sips -s format icns "$icon" --out "$new/Contents/Resources/applet.icns" >/dev/null 2>&1
  echo "$stamp" > "$new/Contents/Resources/stamp"
  xattr -cr "$new" 2>/dev/null # leftover file attributes make signing fail
  codesign --force --deep --sign - "$new" >/dev/null 2>&1 || return 1
  mkdir -p "$HOME/Applications" && rm -rf "$app" && mv "$new" "$app" || return 1
  [ -L "$HOME/Desktop/TajJarvis.command" ] && rm -f "$HOME/Desktop/TajJarvis.command"
  ln -sfn "$app" "$HOME/Desktop/TajJarvis.app" 2>/dev/null
  return 0
}

if [ "$1" = "stop" ]; then rm -f data/running; stop_old; echo "TajJarvis хомӯш шуд."; exit 0; fi

if [ -z "$TAJJARVIS_UPDATED" ]; then
  echo "Навсозиро месанҷам…"
  git pull --ff-only --quiet || echo "Навсозӣ нашуд, нусхаи мавҷударо сар мекунам."
  TAJJARVIS_UPDATED=1 exec "$here/TajJarvis.command" # the launcher itself may have changed
fi
[ "$(uname)" != "Darwin" ] || xcode-select -p >/dev/null 2>&1 || xcode-select --install >/dev/null 2>&1 # macOS shows its own window
if [ "$(uname)" = "Darwin" ] && [ -z "$TAJJARVIS_APP" ] && make_app && open "$app"; then
  echo; echo "✅ TajJarvis акнун барномаи алоҳида аст. Нишонаи он дар мизи корӣ ва дар Программы."
  echo "Терминал дигар лозим нест, ин тирезаро пӯшед."; exit 0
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

healthy() { curl -fs --noproxy '*' "http://localhost:$port/api/health" >/dev/null 2>&1; }
show() { [ -n "$TAJJARVIS_NO_OPEN" ] || open "http://localhost:$port"; }
# Opening the application again only shows the page.
if [ -n "$TAJJARVIS_APP" ] && [ "$(cat data/running 2>/dev/null)" = "app $version" ] && healthy; then show; exit 0; fi

rm -f data/running
stop_old
node server/keep.mjs --detach "$log"
for _ in $(seq 1 60); do
  if healthy; then
    [ -n "$TAJJARVIS_APP" ] && echo "app $version" > data/running
    show
    grep "setup code" "$log" | tail -1
    echo; echo "✅ TajJarvis кор мекунад: http://localhost:$port"; echo "Ин тирезаро пӯшидан мумкин аст."; exit 0
  fi
  sleep 0.5
done
echo "❌ TajJarvis сар нашуд. Расми ин тирезаро ба Claude фиристед."; df -h . | tail -1; tail -20 "$log"; exit 1
