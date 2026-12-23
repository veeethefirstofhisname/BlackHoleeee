#!/bin/bash
# takes one job after the other from out/jobs.txt (name|command), skips what is done (out/jobs_done.txt), waits for new ones; ends by itself after about two hours.
# touch out/yield: the running job stops after its picture and goes on later; urgent jobs stand at the top of the list
cd "$(dirname "$0")/.."; unset BLENDER_USER_RESOURCES; export SKYRES=2k; touch out/jobs.txt out/jobs_done.txt; T0=$(date +%s)
while [ $(( $(date +%s) - T0 )) -lt 7000 ]; do
  J=$(while IFS='|' read -r n c; do [ -n "$n" ] && ! grep -qxF "$n" out/jobs_done.txt && { echo "$n|$c"; break; }; done < out/jobs.txt)
  if [ -z "$J" ]; then sleep 4; continue; fi
  n="${J%%|*}"; c="${J#*|}"; rm -f out/yield; echo "$(date +%T) start $n" >> out/jobs_log.txt
  python3 py/lim.py bash -c "$c" > "out/job_$n.txt" 2>&1
  k=$(grep -oE 'exit -?[0-9]+' "out/job_$n.txt" | tail -1); echo "$(date +%T) end $n $(grep -oE 'peak [0-9]+ MB, exit -?[0-9]+' out/job_$n.txt | tail -1)" >> out/jobs_log.txt
  if [ "$k" = "exit 0" ]; then echo "$n" >> out/jobs_done.txt; elif [ "$k" != "exit 75" ]; then echo "$(date +%T) $n broke off, tried again in 20 s" >> out/jobs_log.txt; sleep 20; fi
done
