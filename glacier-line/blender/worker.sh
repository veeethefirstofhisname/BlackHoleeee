#!/bin/bash
# takes one job after the other from out/jobs.txt (name|command), skips what is done (out/jobs_done.txt), waits for new ones; ends by itself after about two hours.
# a job with "# long N" at its end cannot be interrupted: it only starts when N seconds are left before the two hours are over
# touch out/yield: the running job stops after its picture and goes on later; urgent jobs stand at the top of the list. A job that breaks off three times in a row is laid
# aside (out/jobs_failed.txt), the others go on; take its name out of that file to try it again
cd "$(dirname "$0")/.."; unset BLENDER_USER_RESOURCES; export SKYRES=2k; touch out/jobs.txt out/jobs_done.txt out/jobs_failed.txt; T0=$(date +%s); last=; bad=0
while [ $(( $(date +%s) - T0 )) -lt 7000 ]; do
  J=$(while IFS='|' read -r n c; do [ -n "$n" ] && ! grep -qxF "$n" out/jobs_done.txt && ! grep -qxF "$n" out/jobs_failed.txt && { echo "$n|$c"; break; }; done < out/jobs.txt)
  if [ -z "$J" ]; then sleep 4; continue; fi
  n="${J%%|*}"; c="${J#*|}"; need=$(echo "$c" | grep -oE '# long [0-9]+' | grep -oE '[0-9]+' | tail -1)
  if [ -n "$need" ] && [ $(( $(date +%s) - T0 + need )) -gt 7100 ]; then echo "$(date +%T) $n needs more time than is left, the next worker takes over" | tee -a out/jobs_log.txt; exit 0; fi
  rm -f out/yield; echo "$(date +%T) start $n" >> out/jobs_log.txt
  python3 py/lim.py bash -c "$c" > "out/job_$n.txt" 2>&1
  k=$(grep -oE 'exit -?[0-9]+' "out/job_$n.txt" | tail -1); echo "$(date +%T) end $n $(grep -oE 'peak [0-9]+ MB, exit -?[0-9]+' out/job_$n.txt | tail -1)" >> out/jobs_log.txt
  if [ "$k" = "exit 0" ]; then echo "$n" >> out/jobs_done.txt; bad=0; elif [ "$k" != "exit 75" ]; then
    [ "$last" = "$n" ] && bad=$((bad+1)) || bad=1; last="$n"
    if [ $bad -ge 3 ]; then echo "$n" >> out/jobs_failed.txt; echo "$(date +%T) $n broke off three times, laid aside, exit -1" >> out/jobs_log.txt; bad=0; else echo "$(date +%T) $n broke off, tried again in 20 s" >> out/jobs_log.txt; sleep 20; fi
  fi
done
