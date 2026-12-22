#!/bin/bash
# one heavy job after the other: runs the lines of out/queue.txt in order, waits for new ones, never two at a time
cd "$(dirname "$0")/.."; touch out/queue.txt out/queue.log; idle=0; k=$(cat out/queue.pos 2>/dev/null || echo 0)
while [ $idle -lt 720 ]; do
  l=$(sed -n "$((k+1))p" out/queue.txt)
  if [ -z "$l" ]; then sleep 5; idle=$((idle+1)); continue; fi
  while pgrep -f "py/hero.py|py/film.py" >/dev/null; do sleep 3; done
  idle=0; k=$((k+1)); echo $k > out/queue.pos; t=$(date +%s); echo "START $(date +%T) $l" >> out/queue.log
  bash -c "$l" > out/queue_$k.run 2>&1; r=$?; echo "DONE $(date +%T) exit $r after $(( $(date +%s)-t )) s: ${l:0:110} | $(grep -aE 'Killed|Error|developed|RENDERED' out/queue_$k.run | tail -1 | cut -c1-160)" >> out/queue.log
done
echo "QUEUE ENDS $(date +%T)" >> out/queue.log
