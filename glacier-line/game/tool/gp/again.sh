#!/bin/bash
# again.sh WHO ...: only the second half of a figure (thinning, order of the layers, weights, FBX) from the raw data that were kept, then the sheet
B=/tmp/claude-0/s/952884577171/scratchpad/b3d; W=/tmp/claude-0/s/952884577171/scratchpad/work/tailor; T=/home/user/BlackHoleeee/glacier-line/game/tool; P=$B/venv/bin/python
export PYTHONDONTWRITEBYTECODE=1 NUMBA_CACHE_DIR=$B/out/numba NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=2
for w in "$@"; do
  t=$(date +%s); /tmp/claude-0/s/952884577171/scratchpad/work/room.sh 1900 1500; R=$B/out/raw21/$w; [ -e $R/raw.npz ] || { echo "$(date -u +%H:%M) $w: NO RAW DATA"; continue; }
  nice -n 4 timeout 1500 $P -W ignore $T/figure.py $w $R skin=2048 cloth=1024 look=0 save=$W/new21/$w.pkl > $W/new21/$w.again.log 2>&1 || { echo "$(date -u +%H:%M) $w: WRONG $(tail -1 $W/new21/$w.again.log | cut -c1-200)"; continue; }
  nice -n 4 timeout 900 $P -W ignore $T/figure_look.py $W/new21/$w.pkl $W/new21/$w.jpg front back sit drive hipdrive chest collar hem shoeside face34 size=400x440 cols=5 > $W/new21/$w.look.log 2>&1; [ -n "$KEEPPKL" -o -e $W/keep_$w ] || rm -f $W/new21/$w.pkl
  echo "$(date -u +%H:%M) $w: finished again in $(( $(date +%s)-t )) s"
done
