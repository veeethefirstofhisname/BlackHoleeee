#!/bin/bash
# worker.sh N: takes one person after the other from queue.txt (first line first) and builds it; ends when the file STOPN or STOPALL is there. "name" = person and figure, "name fig" = figure from the person that is there, "name again" = second half only (raw data in out/raw21)
W=/tmp/claude-0/s/952884577171/scratchpad/work/tailor; cd $W; (echo -5 > /proc/self/autogroup) 2>/dev/null
B=/tmp/claude-0/s/952884577171/scratchpad/b3d; H=/home/user/BlackHoleeee/glacier-line/game; L=$W/new21; export GP_WEAR=all PYTHONDONTWRITEBYTECODE=1 BLENDER_USER_RESOURCES=$B/bcfg
while [ ! -f STOP$1 ] && [ ! -f STOPALL ]; do
  q=$(flock queue.lock bash -c 'l=$(head -1 queue.txt); [ -n "$l" ] && sed -i 1d queue.txt; echo "$l"'); [ -z "$q" ] && { sleep 10; continue; }
  set -- "$1" $q; w=$2; how=${3:-all}; echo "$(date -u +%H:%M) line $1 takes $w ($how)" >> queue.log
  if [ $how = again ]; then ./again.sh $w >> line$1.log 2>&1; continue; fi
  t=$(date +%s)
  if [ $how = all ]; then LIMIT=3300 T=${T:-2} $H/tool/bl.sh -P $B/py/gp.py -- $w > $L/$w.gp.log 2>&1
    if [ ! -f $B/lib/gp/$w.blend ] || [ $(stat -c %Y $B/lib/gp/$w.blend) -lt $t ]; then { echo "$(date -u +%H:%M) $w: the person was NOT built"; grep -E "Error|error" $L/$w.gp.log | tail -3 | cut -c1-300; } >> line$1.log; continue; fi; fi
  a=$(date +%s); $H/tool/figure.sh $w skin=2048 cloth=1024 look=0 save=$L/$w.pkl > $L/$w.fig.log 2>&1; e=$?
  if [ $e -ne 0 ]; then { echo "$(date -u +%H:%M) $w: the figure FAILED ($e)"; tail -4 $L/$w.fig.log | cut -c1-300; } >> line$1.log; continue; fi
  NUMBA_CACHE_DIR=$B/out/numba NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=2 $B/venv/bin/python -W ignore $H/tool/figure_look.py $L/$w.pkl $L/$w.jpg front back sit drive hipdrive chest collar hem shoeside face34 size=400x440 cols=5 > $L/$w.look.log 2>&1; rm -f $L/$w.pkl
  echo "$(date -u +%H:%M) $w: ready, person $((a-t)) s, figure $(($(date +%s)-a)) s" >> line$1.log
done
echo "$(date -u +%H:%M) line $1 ends" >> queue.log
