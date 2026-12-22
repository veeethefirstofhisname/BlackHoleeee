#!/bin/bash
# re-render parts of a finished picture with the same settings: view width samples noise name:crop ...
cd "$(dirname "$0")/.."; v=$1; w=$2; s=$3; ad=$4; shift 4
for q in "$@"; do n=${q%%:*}; c=${q#*:}; SKYRES=2k timeout 3600 blender-5.2.6-linux-x64/blender -b --disable-autoexec -P py/hero.py -- 4 $n $w $s exr=1 nosky=1 view=$v ad=$ad crop=$c > out/$n.log 2>&1; grep -E "RENDERED|Error|line " out/$n.log | grep -v CUEW; done
