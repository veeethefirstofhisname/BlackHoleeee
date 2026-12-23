#!/bin/bash
cd "$(dirname "$0")/.."; export BLENDER_USER_RESOURCES=$PWD/bcfg
for n in "$@"; do timeout 900 py/side.sh blender-5.2.6-linux-x64/blender -b -t 2 --disable-autoexec -P py/walkers.py -- $n > out/walk_$n.log 2>&1; grep -E "Error|WALKER|step cycle" out/walk_$n.log | grep -v mhmaterial; done
