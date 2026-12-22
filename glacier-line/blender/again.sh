#!/bin/bash
# finish a big picture that was stopped halfway: name width samples ev view strips [hero.py options]; strips that exist are kept, the sky is there already
cd "$(dirname "$0")/.."; n=$1; w=$2; s=$3; ev=$4; v=$5; k=$6; shift 6
SKYRES=2k RESUME=1 timeout 7000 blender-5.2.6-linux-x64/blender -b --disable-autoexec -P py/hero.py -- 4 $n $w $s exr=1 strips=$k nosky=1 view=$v "$@" > out/$n.log 2>&1
grep -E "RENDERED|Error|line " out/$n.log | grep -v CUEW; venv/bin/python py/join.py out/$n.exr $k; l=looks/$v; [ -f $l ] || l=looks/default; venv/bin/python py/dark.py out/$n.exr out/${n}_sky.exr out/$n.jpg $ev ${HAZE:-.62} $(cat $l)
