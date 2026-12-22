#!/bin/bash
# portraits of many people at low priority: faces_bg.sh <processes> <prefix> names...
cd "$(dirname "$0")/.." ; export BLENDER_USER_RESOURCES=$PWD/bcfg; N=$1; P=$2; shift 2
one(){ n=$1; case $n in s0*) A="1.05,-3.1,1.55 0,-.02,1.02"; F=36; S="";; *) A="0.35,-1.55,1.22 0,-.02,1.08"; F=22; S=seat;; esac
 timeout 900 py/side.sh blender-5.2.6-linux-x64/blender -b -t 1 --disable-autoexec -P py/t_man.py -- $n ${P}_$n 460 552 $F $A 12 $S az=60 t=1 2>&1 | grep -aE "Error|line " | grep -v CUEW | cut -c1-200; echo "FACE $n $(date +%T)"; }
export -f one; export P; printf '%s\n' "$@" | xargs -P "$N" -I{} bash -c 'one {}'; echo "ALL FACES DONE"
