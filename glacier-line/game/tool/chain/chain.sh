#!/bin/bash
# the whole valley once: ground, rock, roads, bridges, track, houses, forest, water planes, solid world
cd /home/user/BlackHoleeee/glacier-line/game/tool; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 NUMBA_CACHE_DIR=/tmp/claude-0/s/952884577171/scratchpad/nbcache; P=/tmp/claude-0/s/952884577171/scratchpad/b3d/venv/bin/python; D=/tmp/claude-0/s/952884577171/scratchpad/dem
t(){ echo "=== $1 $(date -u +%H:%M:%S)"; }
set -e
t base; OMP_NUM_THREADS=4 $P -W ignore land.py base; t cover; OMP_NUM_THREADS=4 $P -W ignore ground.py cover; t crags; OMP_NUM_THREADS=4 $P -W ignore ground.py crags
t ground; bash $D/ground.sh; t track; $P -W ignore track.py place
t town; $P -W ignore town.py & A=$!; OMP_NUM_THREADS=3 $P -W ignore forest.py; wait $A; $P -W ignore top_end.py plants
t far; $P -W ignore far.py make; $P -W ignore far.py trees
t lake; $P -W ignore lake.py; t quick; $P -W ignore quick.py make; t lines; $P -W ignore lines.py
t hull; $P -W ignore hull.py all; t DONE
