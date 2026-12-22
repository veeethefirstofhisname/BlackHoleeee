#!/bin/bash
# large picture with a fresh process for every strip, which keeps the memory low: name width samples ev view strips [hero.py options]
cd "$(dirname "$0")/.."; n=$1; w=$2; s=$3; ev=$4; v=$5; k=$6; shift 6; unset DARK BLENDER_USER_RESOURCES
[ -n "$FRESH" ] && rm -f out/${n}_s[0-9].exr out/$n.exr out/${n}_sky.exr
for i in $(seq 1 $((k+2))); do
  [ -f out/$n.exr ] && break; m=$(ls out/${n}_s[0-9].exr 2>/dev/null | wc -l); [ $m -ge $k ] && break
  SKYRES=2k RESUME=1 ONE=1 timeout 3500 blender-5.2.6-linux-x64/blender -b --disable-autoexec -P py/hero.py -- 4 $n $w $s exr=1 strips=$k nosky=1 view=$v "$@" > out/${n}_part$i.log 2>&1; echo "part $i $(date +%T) $(grep -aE 'RENDERED|Error|line ' out/${n}_part$i.log | grep -v CUEW | tail -1 | cut -c60-200)"
done
[ -f out/${n}_sky.exr ] || SKYRES=16k timeout 900 blender-5.2.6-linux-x64/blender -b --disable-autoexec -P py/hero.py -- 4 $n $w 8 only=sky view=$v "$@" > out/${n}_sky.log 2>&1
[ -f out/$n.exr ] || venv/bin/python py/join.py out/$n.exr $k; l=looks/$v; [ -f $l ] || l=looks/default; venv/bin/python py/dark.py out/$n.exr out/${n}_sky.exr out/$n.jpg $ev ${HAZE:-.62} $(cat $l)
