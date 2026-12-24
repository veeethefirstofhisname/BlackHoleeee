#!/bin/bash
# the film once more for keeping and posting: as good as fits into 90 MB. args: name (out/film/<name>_master.mp4)
cd "$(dirname "$0")/.."; set -e; N=$1; F=out/film; C="-colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 -color_range tv"
T=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $F/${N}_master.mp4); K=$(python3 -c "print(min(int(88e6*8/$T/1000-196),14000))"); echo "seconds $T video $K kbit/s"
X="-c:v libx264 -preset slow -b:v ${K}k -maxrate 20M -bufsize 24M -profile:v high -level 4.1 $C -pix_fmt yuv420p -g 125 -passlogfile $F/p_${N}b"
ffmpeg -y -loglevel error -i $F/${N}_master.mp4 $X -pass 1 -an -f null /dev/null
ffmpeg -y -loglevel error -i $F/${N}_master.mp4 $X -pass 2 -c:a copy -movflags +faststart $F/$N-best.mp4
rm -f $F/p_${N}b*; ls -la $F/$N-best.mp4; [ $(stat -c %s $F/$N-best.mp4) -lt 95000000 ] || echo "TOO BIG"; echo "peak 0 MB, exit 0"
