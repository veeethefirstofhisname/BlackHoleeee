#!/bin/bash
# people for Unreal with the new skin, eyes and folds, one after the other beside the queue -> unreal/new. args: names
cd "$(dirname "$0")/.."; export BLENDER_USER_RESOURCES=$PWD/bcfg SIDE=${SIDE:-4}; mkdir -p unreal/new
for n in "$@"; do [ -e unreal/new/$n.glb ] && continue; bash py/side.sh python3 py/lim.py blender-5.2.6-linux-x64/blender -b -t 1 --disable-autoexec -P py/x_people.py -- $n $PWD/unreal/new/$n.glb 1 2>&1 | grep -E "^GLB|^eyes|Error|Traceback|File \"|peak" | cut -c1-260; done; ls -la unreal/new | awk '{print $5,$9}'; echo XPEOPLE DONE
