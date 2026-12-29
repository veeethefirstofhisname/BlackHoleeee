#!/bin/bash
# now.sh NAME who [words of try.py]: like try.sh, but without waiting for one of the four places (needs about 1.3 GB)
export GP_WEAR=all BLENDER_USER_RESOURCES=/tmp/claude-0/s/952884577171/scratchpad/b3d/bcfg PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=2; W=/tmp/claude-0/s/952884577171/scratchpad/work/tailor; n=$1; shift; cd /tmp/claude-0/s/952884577171/scratchpad/b3d
nice -n 5 timeout 1500 blender-5.2.6-linux-x64/blender -b -t 2 --disable-autoexec -P $W/try.py -- "$@" out=$W/$n.jpg > $W/$n.log 2>&1
grep -E "TRIED|Error|error|line [0-9]+|ready after" $W/$n.log | tail -12 | cut -c1-300
