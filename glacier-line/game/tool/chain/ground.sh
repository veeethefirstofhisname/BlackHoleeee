#!/bin/bash
# new plan of tiles, then rock, mouths, roads, bridges
cd /home/user/BlackHoleeee/glacier-line/game/tool; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1; P=/tmp/claude-0/s/952884577171/scratchpad/b3d/venv/bin/python
set -e
$P -W ignore tiles.py make; $P -W ignore crag.py make water
$P -W ignore track.py holes & A=$!; $P -W ignore roads.py all; $P -W ignore bridges.py; wait $A; $P -W ignore top_end.py; echo ALLDONE
