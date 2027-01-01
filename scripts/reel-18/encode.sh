#!/bin/bash
# exact-frame final encode: the four chunks in order -> H.264 High, 1080x1920, 30 fps, AAC
HERE=$(cd "$(dirname "$0")" && pwd); cd "${REEL_DIR:-.}"; OUT=$1
( for k in 0 1 2 3; do ffmpeg -v error -i work/chunks/c$k.mkv -vsync 0 -f rawvideo -pix_fmt yuv420p -; done ) | ffmpeg -v error -y -f rawvideo -pix_fmt yuv420p -s 1080x1920 -r 30 -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 -i - -i work/out_mix.wav -map 0:v -map 1:a -c:v libx264 -preset medium -crf 18 -maxrate 10M -bufsize 20M -profile:v high -level 4.1 -pix_fmt yuv420p -g 60 -bf 2 -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 320k -ar 48000 -movflags +faststart -shortest "$OUT"
