HERE=$(cd "$(dirname "$0")" && pwd); cd "${REEL_DIR:-.}"
T=$(tools/venv/bin/python -I -c "import sys; sys.path.insert(0,'$HERE'); from timeline import N; print(N)"); Q=$(( (T+3)/4 ))
for k in 0 1 2 3; do tools/venv/bin/python -I "$HERE"/render.py $((k*Q)) $(((k+1)*Q)) work/chunks/c$k.mkv > work/chunks/log$k 2>&1 & done; wait; echo rendered $T frames
