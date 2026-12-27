#!/bin/bash
# lets a person walk through the solid world of the game, story models included (first: st.sh NAME place, or the whole chain)
#   st_walk.sh x,y,z x,y,z ...         from point to point; "run", "crouch" in front, or "free" to look only at the room around every point
H=/home/user/BlackHoleeee/glacier-line/game; B=${GL_BUILD:-/tmp/claude-0/s/952884577171/scratchpad/gl_build}; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 GL_HOME=$H
/tmp/claude-0/s/952884577171/scratchpad/b3d/venv/bin/python -W ignore $H/tool/hull.py story || exit 1
if [ ! -x $B/stroll ] || [ -n "$(find $H/core -maxdepth 2 \( -name 'gl_hull.h' -o -name 'gl_walk.h' -o -name 'gl_valley.h' -o -name 'stroll.cpp' \) -newer $B/stroll)" ]; then g++ -std=c++17 -O2 -pthread -I$H/core $H/core/test/stroll.cpp -o $B/stroll.$$ && mv $B/stroll.$$ $B/stroll || exit 1; fi
timeout 100 $B/stroll "$@"
