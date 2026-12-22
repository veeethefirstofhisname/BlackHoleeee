#!/bin/bash
# builds the given people one after the other; usage: cast_all.sh threads name...
cd "$(dirname "$0")/.."; export BLENDER_USER_RESOURCES=$PWD/bcfg; t=$1; shift
for n in "$@"; do timeout 900 py/side.sh blender-5.2.6-linux-x64/blender -b -t $t --disable-autoexec -P py/cast.py -- $n > out/cast_$n.log 2>&1; grep -E "draped|MADE|Error" out/cast_$n.log | grep -v mhmaterial; done
