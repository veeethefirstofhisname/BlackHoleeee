#!/bin/bash
# everything that depends on the ground, in the right order
cd /home/user/BlackHoleeee/glacier-line/game/tool; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1; P=/tmp/claude-0/s/952884577171/scratchpad/b3d/venv/bin/python
bash /tmp/claude-0/s/952884577171/scratchpad/dem/ground.sh || exit 1
$P -W ignore town.py & A=$!; OMP_NUM_THREADS=3 $P -W ignore forest.py; wait $A; $P -W ignore top_end.py plants
$P -W ignore far.py make; $P -W ignore far.py trees; echo EVERYTHING
