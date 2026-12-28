#!/bin/bash
# only the places that changed: village shore, forest track, ends of the side roads, rock beside the new footpaths
cd /home/user/BlackHoleeee/glacier-line/game/tool; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 NUMBA_CACHE_DIR=/tmp/claude-0/s/952884577171/scratchpad/nbcache; P=/tmp/claude-0/s/952884577171/scratchpad/b3d/venv/bin/python; D=/tmp/claude-0/s/952884577171/scratchpad/dem
t(){ echo "=== $1 $(date -u +%H:%M:%S)"; }
set -e
t village; $P -W ignore ground.py village
t tiles; for b in "-85 2765 20 2840" "-400 630 -245 960" "-1100 2880 -850 3050" "60 2540 200 2680" "-235 2380 -175 2500"; do $P -W ignore tiles.py make $b | tail -1; done
t crags; for b in "-140 250 0 640" "40 1020 160 2390" "-100 4225 115 4275" "-1140 850 -1020 900" "-780 4630 -740 4690" "-120 2540 125 2640" "-400 640 -245 960"; do $P -W ignore crag.py make $b | tail -1; done
t holes; $P -W ignore track.py holes | tail -2; $P -W ignore top_end.py | tail -1
t roads; $P -W ignore roads.py all | tail -3
t bridges; $P -W ignore bridges.py | tail -2
t town; $P -W ignore town.py | tail -2; t forest; OMP_NUM_THREADS=2 NUMBA_NUM_THREADS=2 $P -W ignore forest.py | tail -3; $P -W ignore top_end.py plants
t quick; NUMBA_NUM_THREADS=2 $P -W ignore quick.py make | tail -1; t lines; $P -W ignore lines.py | tail -1
t hull; $P -W ignore hull.py all | tail -2; t DONE
