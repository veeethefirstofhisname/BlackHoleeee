#!/bin/bash
# rebuild.sh WHO ...: builds these people completely new, one after the other (several of these lines may run side by side): person -> figure -> sheet of pictures. Logs and sheets in work/tailor/new21/
W=/tmp/claude-0/s/952884577171/scratchpad/work/tailor; B=/tmp/claude-0/s/952884577171/scratchpad/b3d; H=/home/user/BlackHoleeee/glacier-line/game; L=$W/new21; mkdir -p $L; export GP_WEAR=all PYTHONDONTWRITEBYTECODE=1 BLENDER_USER_RESOURCES=$B/bcfg
for w in "$@"; do
  t=$(date +%s); LIMIT=3300 T=${T:-2} $H/tool/bl.sh -P $B/py/gp.py -- $w > $L/$w.gp.log 2>&1
  if [ ! -f $B/lib/gp/$w.blend ] || [ $(stat -c %Y $B/lib/gp/$w.blend) -lt $t ]; then echo "$(date -u +%H:%M) $w: the person was NOT built"; grep -E "Error|error" $L/$w.gp.log | tail -3 | cut -c1-300; continue; fi
  a=$(date +%s); $H/tool/figure.sh $w skin=2048 cloth=1024 look=0 save=$L/$w.pkl > $L/$w.fig.log 2>&1; e=$?
  if [ $e -ne 0 ]; then echo "$(date -u +%H:%M) $w: the figure FAILED ($e)"; tail -4 $L/$w.fig.log | cut -c1-300; continue; fi
  NUMBA_CACHE_DIR=$B/out/numba NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=2 nice -n 8 $B/venv/bin/python -W ignore $H/tool/figure_look.py $L/$w.pkl $L/$w.jpg front back sit drive hipdrive chest collar hem shoeside face34 size=400x440 cols=5 > $L/$w.look.log 2>&1; rm -f $L/$w.pkl
  echo "$(date -u +%H:%M) $w: ready, person $((a-t)) s, figure $(($(date +%s)-a)) s"
done
