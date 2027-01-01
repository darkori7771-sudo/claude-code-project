#!/bin/bash
# Монтажи ролики №19 (1080x1920, 60 fps). Тартиби кор аз папкаи корӣ:
#   export REEL_ROOT=/papka SFX_ROOT=/papkai/skilli/sfx-kitobkhona
#   src/IMG_3543.MOV, src/grafik.jpg, fonts/Montserrat_*.ttf, models/ (face_landmarker.task, selfie_multiclass.tflite, dfn/, RealESRGAN_x4plus.safetensors)
# 1. prep/mklut.py, prep/mezz.sh (4 қисм)          -> work/mezz_0..3.mkv  (HDR -> SDR, ранг)
# 2. prep/face.py, motion.py, hair.py, expo.py, sr.py -> чеҳра, ларзиш, сарҳади сар, экспозитсия, ҷадвал x4
# 3. prep/align.py (вақти калимаҳо), prep/voice.py (овоз), music.py, mix.py -> work/final_mix.wav
# 4. render.py range K0 K1 out.mkv (13 қисми 160-кадрӣ), баъд пайваст ва рамзгузорӣ дар ин ҷо:
set -e; cd "${REEL_ROOT:?}"; HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; mkdir -p work/parts out
N=$(python3 -c "import sys;sys.path.insert(0,'$HERE');import timeline as t;print(t.NF)")
for a in $(seq 0 160 $((N-1))); do b=$((a+160)); [ $b -gt $N ] && b=$N; printf '%d %d work/parts/p_%05d.mkv\n' $a $b $a; done | xargs -P4 -L1 python3 "$HERE/render.py" range
for f in work/parts/p_*.mkv; do echo "file 'parts/$(basename "$f")'"; done > work/plist.txt
ffmpeg -y -f concat -safe 0 -i work/plist.txt -i work/final_mix.wav -map 0:v -map 1:a -c:v libx264 -profile:v high -level 4.2 -preset medium -crf 18 -maxrate 24M -bufsize 36M -pix_fmt yuv420p -r 60 -g 120 -bf 2 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 320k -movflags +faststart -map_metadata -1 out/reel.mp4
