#!/bin/bash
# render through the darkroom: name width samples ev [hero.py options]
cd "$(dirname "$0")/.."; n=$1; w=$2; s=$3; ev=$4; shift 4
SKYRES=${ULTRA:+2k}; export SKYRES=${SKYRES:-8k}; timeout ${TMO:-580} blender-5.2.6-linux-x64/blender -b --disable-autoexec -P py/hero.py -- 4 $n $w $s exr=1 strips=${STRIPS:-1} ${ULTRA:+nosky=1} "$@" > out/$n.log 2>&1; [ -n "$ULTRA" ] && SKYRES=16k timeout 900 blender-5.2.6-linux-x64/blender -b --disable-autoexec -P py/hero.py -- 4 $n $w 8 only=sky "$@" > out/${n}_sky.log 2>&1; [ ${STRIPS:-1} -gt 1 ] && venv/bin/python py/join.py out/$n.exr $STRIPS; grep -E "RENDERED|Error|line " out/$n.log | grep -v CUEW
v=hero; for q in "$@"; do case $q in view=*) v=${q#view=};; esac; done; [ -f looks/$v ] || v=default; DARK=${DARK:-$(cat looks/$v)}
venv/bin/python py/dark.py out/$n.exr out/${n}_sky.exr out/$n.jpg $ev ${HAZE:-1.} $DARK
