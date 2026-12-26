#!/bin/bash
# H.264 High, Rec.709, 30 fps, ~22 Mbps two-pass + AAC 320k
set -e
FR=${FR:-../reel/out/fr}; OUT=${1:-../out/patent_2027.mp4}; BV=${BV:-22M}; mkdir -p "$(dirname "$OUT")"
VF="scale=in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
X="-c:v libx264 -profile:v high -level:v 4.2 -preset ${PRESET:-medium} -b:v $BV -maxrate 30M -bufsize 45M -g 60 -bf 2 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv"
ffmpeg -v error -y -framerate 30 -i "$FR/f-%04d.jpeg" -vf "$VF" $X -pass 1 -passlogfile ../work/x264 -an -f null /dev/null
ffmpeg -v error -y -framerate 30 -i "$FR/f-%04d.jpeg" -i ${WAV:-../work/master_v2.wav} -map 0:v:0 -map 1:a:0 -vf "$VF" $X -pass 2 -passlogfile ../work/x264 -c:a aac -b:a 320k -ar 48000 -ac 2 -movflags +faststart -shortest "$OUT"
ls -la "$OUT"
