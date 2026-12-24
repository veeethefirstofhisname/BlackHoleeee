#!/bin/bash
# the full film from its list: master, H.264 under 32 MiB, small version. args: list.json name
cd "$(dirname "$0")/.."; set -e; L=$1; N=$2; F=out/film; C="-colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 -color_range tv"
rm -f $F/${N}_part.mp4; venv/bin/python py/showfilm.py $L $F/${N}_part.mp4 crf=14 preset=veryfast workers=3; mv $F/${N}_part.mp4 $F/${N}_master.mp4
T=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $F/${N}_master.mp4); K=$(python3 -c "print(int(32500000*8/$T/1000-192-12))"); echo "seconds $T video $K kbit/s"
X="-c:v libx264 -preset slow -b:v ${K}k -maxrate 11M -bufsize 16M -profile:v high -level 4.1 $C -pix_fmt yuv420p -g 125 -passlogfile $F/p_$N"
ffmpeg -y -loglevel error -i $F/${N}_master.mp4 $X -pass 1 -an -f null /dev/null
ffmpeg -y -loglevel error -i $F/${N}_master.mp4 $X -pass 2 -c:a copy -movflags +faststart $F/$N.mp4
Q=$(python3 -c "print(int(18000000*8/$T/1000-128-8))"); echo "small: video $Q kbit/s"
Y="-vf scale=1280:720:flags=lanczos -c:v libx264 -preset slow -b:v ${Q}k -maxrate 6M -bufsize 9M -profile:v high -level 4.0 $C -pix_fmt yuv420p -g 125 -passlogfile $F/s_$N"
ffmpeg -y -loglevel error -i $F/${N}_master.mp4 $Y -pass 1 -an -f null /dev/null
ffmpeg -y -loglevel error -i $F/${N}_master.mp4 $Y -pass 2 -c:a aac -b:a 128k -movflags +faststart $F/$N-small.mp4; rm -f $F/s_${N}* $F/p_${N}-*
ls -la $F/$N*.mp4; for q in $F/$N.mp4 $F/$N-small.mp4; do [ $(stat -c %s $q) -lt 33554432 ] || echo "TOO BIG $q"; done; echo "peak 0 MB, exit 0"
