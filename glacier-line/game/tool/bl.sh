#!/bin/bash
# Blender without a window, never more than four at a time on this computer and only while there is memory for it:
#   bl.sh -P script.py -- its arguments          bl.sh lib/x.blend -P script.py -- ...
#   HEAVY=1 bl.sh ...   a run that needs more than 5 GB: takes two places      T=2 threads (default 2)      LIMIT=1500 seconds until it is stopped
# Waits for a place, so a call can last long: start it in the background. The working folder is b3d.
B=/tmp/claude-0/s/952884577171/scratchpad/b3d; L=$B/out/slots; mkdir -p $L; cd $B || exit 1; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=${T:-2}
need=$((${HEAVY:-0}+1)); M=/sys/fs/cgroup/memory$(sed -n 's/^[0-9]*:memory://p' /proc/self/cgroup); free(){ local a=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo) b; [ -r $M/memory.limit_in_bytes ] && b=$(awk -v l=$(cat $M/memory.limit_in_bytes) '/^(rss|shmem) /{u+=$2} END{print int((l-u)/1048576)}' $M/memory.stat) && [ -n "$b" ] && [ $b -lt $a ] && a=$b; echo $a; }; s=$(date +%s)
while :; do
  got=(); for i in 1 2 3 4; do exec {fd}>$L/$i; if flock -n $fd; then got+=($fd); [ ${#got[@]} -ge $need ] && break; else exec {fd}>&-; fi; done
  if [ ${#got[@]} -ge $need ] && [ $(free) -gt $((need*3500)) ]; then break; fi
  for fd in "${got[@]}"; do exec {fd}>&-; done; sleep $((2+RANDOM%4))
done
w=$(($(date +%s)-s)); [ $w -gt 5 ] && echo "bl.sh: waited $w s for a place"
nice -n 10 timeout ${LIMIT:-1500} blender-5.2.6-linux-x64/blender -b -t ${T:-2} --disable-autoexec "$@"; e=$?; [ $e -eq 124 ] && echo "bl.sh: stopped after ${LIMIT:-1500} s"; exit $e
