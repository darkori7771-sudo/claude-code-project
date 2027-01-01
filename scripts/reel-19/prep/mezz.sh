#!/bin/bash
# $1 start frame  $2 count  $3 index
SS=$(python3 -c "
p=[float(x) for x in open('work/pts.txt')]; i=int('$1'); print(max(0,p[i]-0.005))")
ffmpeg -hide_banner -loglevel error -y -threads 1 -ss $SS -i src/IMG_3543.MOV -map 0:0 -an -frames:v $2 -r 60 \
 -vf "zscale=w=1512:h=2688:filter=spline36:min=2020_ncl:rin=limited:m=gbr:r=full,format=gbrp16le,lut3d=file=work/look.cube:interp=tetrahedral,zscale=min=gbr:rin=full:m=709:r=limited:t=709:p=709:tin=709:pin=709:dither=ordered,format=yuv444p10le,setpts=N/(60*TB)" \
 -c:v libx264 -preset ultrafast -qp 12 -g 1 -threads 1 -pix_fmt yuv444p10le -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv work/mezz_$3.mkv
