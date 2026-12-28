#!/bin/bash
# farm track (old heights in its tiles), the bend at the lake, mouths of the side roads
cd /home/user/BlackHoleeee/glacier-line/game/tool; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 NUMBA_CACHE_DIR=/tmp/claude-0/s/952884577171/scratchpad/nbcache; P=/tmp/claude-0/s/952884577171/scratchpad/b3d/venv/bin/python; D=/tmp/claude-0/s/952884577171/scratchpad/dem
t(){ echo "=== $1 $(date -u +%H:%M:%S)"; }
set -e
t tiles; $P -W ignore tiles.py make way forest corner | tail -1; for b in "70 2590 150 2650" "-230 2440 -170 2510" "-990 2920 -930 2990"; do $P -W ignore tiles.py make $b | tail -1; done
t crags; $P -W ignore crag.py make way forest corner | tail -1; $P -W ignore crag.py make 70 2590 150 2650 | tail -1; $P -W ignore crag.py make -230 2440 -170 2510 | tail -1
t holes; $P -W ignore track.py holes | tail -2; $P -W ignore top_end.py | tail -1
t roads; $P -W ignore roads.py all | tail -3
t bridges; $P -W ignore bridges.py | tail -2
t town; $P -W ignore town.py | tail -2; t forest; OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 $P -W ignore forest.py | tail -3; $P -W ignore top_end.py plants
t quick; NUMBA_NUM_THREADS=2 $P -W ignore quick.py make | tail -1; t lines; $P -W ignore lines.py | tail -1
t hull; $P -W ignore hull.py all | tail -2; t DONE
