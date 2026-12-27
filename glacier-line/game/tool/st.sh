#!/bin/bash
# one library of the story from its script to the models of the game:   st.sh NAME [STEP ...]        (NAME without st_: mail, coach, boathouse ...)
#   build  st_NAME.py in Blender, which has to save b3d/lib/st_NAME.blend          list  materials of the library -> game/inv/st_NAME.json
#   dump   its meshes in full detail -> game/raw/st_NAME                            check  layers of the meshes against what the materials ask for, and every material as a text of the game
#   pack   -> game/pkg/story/<collection>.glm                                       place  st_NAME.py without Blender: game/place/st_NAME.* and game/solid/*
#   see    pictures of all its models with the shaders of the game -> b3d/out/see_NAME/
# Without a step: build list dump pack place check. Stops at the first mistake. Can take minutes: start it in the background.
B=/tmp/claude-0/s/952884577171/scratchpad/b3d; H=$(cd "$(dirname "$0")" && pwd); N=${1#st_}; X=st_$N; shift; S=${@:-build list dump pack place check}; cd $B || exit 1
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 NUMBA_CACHE_DIR=/tmp/claude-0/s/952884577171/scratchpad/nbcache; L=$B/out/$X.log; : > $L
bad(){ echo "st.sh: $X stopped at the step $1. End of $L:"; tail -25 $L | cut -c1-400; exit 1; }
for s in $S; do t=$(date +%s); case $s in
 build) $H/bl.sh -P $H/$X.py -- >> $L 2>&1; grep -qE "^(Traceback|Error: Python|SyntaxError)|^\w*Error: " $L && bad build; [ lib/$X.blend -nt $H/$X.py ] || bad build;;
 list)  rm -f game/inv/$X.json; $H/bl.sh -P py/q_inv.py -- lib/$X.blend game/inv/$X.json >> $L 2>&1; [ -s game/inv/$X.json ] || bad list;;
 dump)  rm -rf game/raw/$X; $H/bl.sh -P $H/q_dump.py -- lib/$X.blend game/raw/$X >> $L 2>&1; [ -s game/raw/$X/index.json ] || bad dump;;
 place) venv/bin/python -W ignore $H/$X.py place 2>> $L || bad place;;
 check) venv/bin/python -W ignore $H/layers.py $X || bad check; venv/bin/python -W ignore $H/st_check.py $N || bad check;;
 pack)  venv/bin/python -W ignore $H/pack.py $X || bad pack;;
 see)   mkdir -p out/see_$N; game/sl/venv/bin/python -W ignore $H/st_check.py see $N out/see_$N || bad see;;
 *) echo "no step $s"; exit 1;; esac; echo "$X $s $(($(date +%s)-t)) s"; done; grep -E "^DUMP|^INV" $L | tail -2 | cut -c1-300
