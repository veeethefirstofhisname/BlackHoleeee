# light versions of the clips again, smaller: from the 1080p clip, key pictures at the same places. args: CRF NAME...
cd "$(dirname "$0")/.."; echo ${SIDE:-3} > /proc/self/autogroup 2>/dev/null; echo 1000 > /proc/self/oom_score_adj; q=$1; shift
for n in "$@"; do
  k=$(ffprobe -v error -select_streams v -show_entries packet=pts_time,flags -of csv=p=0 page/clip/$n-small.mp4 | awk -F, '$2 ~ /K/{printf "%s%s",(c++?",":""),$1}')
  ffmpeg -y -loglevel error -i page/clip/$n.mp4 -an -vf scale=1280:716:flags=lanczos -c:v libx264 -preset veryslow -crf $q -profile:v high -level 3.1 -g 250 -sc_threshold 0 -force_key_frames $k -movflags +faststart -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 -color_range tv out/small/$n-small.mp4
  p() { ffmpeg -hide_banner -nostats -threads 2 -i $1 -i page/clip/$n.mp4 -filter_complex "[1:v]scale=1280:716:flags=lanczos[b];[0:v][b]psnr" -an -f null - 2>&1 | grep -o "average:[0-9.]*"; }
  echo "$n crf $q: $(stat -c %s page/clip/$n-small.mp4) -> $(stat -c %s out/small/$n-small.mp4)  $(p page/clip/$n-small.mp4) -> $(p out/small/$n-small.mp4)  keys $k"
done
