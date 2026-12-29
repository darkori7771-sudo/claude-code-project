#!/bin/bash
# final delivery: MP4, H.264 High, 1080x1920, 30 fps, 20 Mbps, AAC 48 kHz, BT.709, faststart
S=/work/avia; F=$S/work/out/frames; OUT=$1; A=$S/work/audio/mix.wav
X="-c:v libx264 -preset slower -profile:v high -level 4.2 -pix_fmt yuv420p -b:v 20M -minrate 20M -maxrate 20M -bufsize 20M -x264-params nal-hrd=cbr:keyint=60:min-keyint=30:bframes=2:aq-mode=3:colorprim=bt709:transfer=bt709:colormatrix=bt709 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv"
cd $S/work/out && ffmpeg -hide_banner -loglevel error -y -framerate 30 -i $F/%05d.png -i $A -map 0:v -map 1:a -vf "scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p" $X -c:a aac -b:a 320k -ar 48000 -ac 2 -movflags +faststart "$OUT"
