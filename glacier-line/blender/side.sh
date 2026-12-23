#!/bin/bash
# a small job beside a big render: low priority, and the first to go if memory runs out. The machine shares its time between sessions first, and one with a single thread
# would take most of a core from a render with four, so the session as a whole has to step back too (SIDE= 0 to 19, 10 leaves it about a third of a core and all idle time)
echo 1000 > /proc/self/oom_score_adj; echo ${SIDE:-10} > /proc/self/autogroup 2>/dev/null; exec nice -n 15 "$@"
