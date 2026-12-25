#!/bin/bash
# parts of a large still rendered again from the scene as the films show it: view cover width samples noise name:x0,y0,x1,y1 ...   (from the top left; MORE= further options of hero.py)
cd "$(dirname "$0")/.."; v=$1; cv=$2; w=$3; s=$4; ad=$5; shift 5
for q in "$@"; do n=${q%%:*}; c=${q#*:}; [ -f out/$n.exr ] && continue
  SKYRES=2k timeout 6000 blender-5.2.6-linux-x64/blender -b --disable-autoexec -P py/hero.py -- 4 $n $w $s exr=1 nosky=1 view=$v cover=$cv ad=$ad crop=$c $MORE > out/$n.log 2>&1; echo "$n $(date +%T) $(grep -aE 'RENDERED|Error|line ' out/$n.log | grep -v CUEW | tail -1 | cut -c1-160)"
  [ -f out/$n.exr ] || exit 1; [ -f out/yield ] && exit 75; true
done
echo "exit 0"
