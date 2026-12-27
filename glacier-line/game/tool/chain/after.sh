#!/bin/bash
# everything that has to follow a new flow: surfaces, level, ground, rock, mouths, roads, bridges
cd /home/user/BlackHoleeee/glacier-line/game/tool; export PYTHONDONTWRITEBYTECODE=1; P=/tmp/claude-0/s/952884577171/scratchpad/b3d/venv/bin/python; D=/tmp/claude-0/s/952884577171/scratchpad/dem
set -e
OMP_NUM_THREADS=3 $P -W ignore torrent.py mesh; OMP_NUM_THREADS=3 $P -W ignore torrent.py level; OMP_NUM_THREADS=1 $P -W ignore tiles.py make water; OMP_NUM_THREADS=1 $P -W ignore crag.py make water
OMP_NUM_THREADS=1 $P -W ignore track.py holes & A=$!; OMP_NUM_THREADS=1 $P -W ignore roads.py all; OMP_NUM_THREADS=1 $P -W ignore bridges.py; wait $A; $P -W ignore top_end.py; echo ALLDONE
