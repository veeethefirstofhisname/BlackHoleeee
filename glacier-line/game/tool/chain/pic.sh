#!/bin/bash
# pic.sh name EV haze look       job in dem/name.json, look = file in looks/
D=/tmp/claude-0/s/952884577171/scratchpad; cd $D/b3d; export PYTHONDONTWRITEBYTECODE=1; n=$1; shift
blender-5.2.6-linux-x64/blender -b -t ${T:-4} --disable-autoexec -P game/tool/shot.py -- $D/dem/$n.json > $D/dem/$n.log 2>&1
grep -n "Error\|NO MAT\|Traceback\|far trees\|plants\|RENDERED" $D/dem/$n.log | cut -c1-240 | head
venv/bin/python -W ignore py/dark.py $D/dem/$n.exr $D/dem/${n}_sky.exr $D/dem/$n.jpg ${1:-.7} ${2:-.62} $(cat looks/${3:-village}) 2>&1 | tail -n 3
grep "Peak\|Mem:" $D/dem/$n.log | tail -n 1 | cut -c1-200; ls -la $D/dem/$n.jpg
