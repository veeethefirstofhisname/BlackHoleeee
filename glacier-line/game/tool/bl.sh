#!/bin/bash
# Blender without a window, never more than four at a time on this computer and only while there is memory for it:
#   bl.sh -P script.py -- its arguments          bl.sh lib/x.blend -P script.py -- ...
#   HEAVY=1 bl.sh ...   a run that needs more than 5 GB: takes two places      T=2 threads (default 2)      LIMIT=1500 seconds until it is stopped
# Waits for a place, so a call can last long: start it in the background. The working folder is b3d.
# Four more places are kept for what is urgent: calls whose words match a line (grep -E) of out/slots/first.txt
G=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/gate.py; B=/tmp/claude-0/s/952884577171/scratchpad/b3d; L=$B/out/slots; mkdir -p $L; cd $B || exit 1; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=${T:-2}
need=$((${HEAVY:-0}+1)); s=$(date +%s); mb=1700; echo "$*" | grep -qE '/tool/st_[a-z_]+\.py|/q_(inv|dump)\.py|py/q_' && ! echo "$*" | grep -q st_look && mb=950      # the steps of a small library need less
echo "$*" | grep -q '/shot\.py' && [ -z "$HEAVY" ] && mb=3000                                                     # a picture of the valley takes 3 to 5.5 GB: three at once were too many
while :; do
  n="1 2 3 4"; [ -s $L/first.txt ] && echo "$*" | grep -qE -f $L/first.txt && n="5 6 7 8 1 2 3 4"
  got=(); for i in $n; do exec {fd}>$L/$i; if flock -n $fd; then got+=($fd); [ ${#got[@]} -ge $need ] && break; else exec {fd}>&-; fi; done
  if [ ${#got[@]} -ge $need ] && [ $(python3 $G free) -gt $((need*need*mb)) ]; then break; fi
  for fd in "${got[@]}"; do exec {fd}>&-; done; sleep $((2+RANDOM%4))
done
w=$(($(date +%s)-s)); [ $w -gt 5 ] && echo "bl.sh: waited $w s for a place"
nice -n 10 timeout ${LIMIT:-1500} blender-5.2.6-linux-x64/blender -b -t ${T:-2} --disable-autoexec "$@"; e=$?; [ $e -eq 124 ] && echo "bl.sh: stopped after ${LIMIT:-1500} s"; exit $e
