#!/bin/bash
# rebuild people beside other work: number of processes, names...
cd "$(dirname "$0")/.."; export BLENDER_USER_RESOURCES=$PWD/bcfg; n=$1; shift
printf '%s\n' "$@" | xargs -P $n -I{} sh -c 'py/side.sh timeout 900 blender-5.2.6-linux-x64/blender -b -t 1 --disable-autoexec -P py/cast.py -- {} > out/cast/{}.log 2>&1; grep -aE "MADE|Error" out/cast/{}.log | cut -c1-160'
echo ALL PEOPLE DONE
