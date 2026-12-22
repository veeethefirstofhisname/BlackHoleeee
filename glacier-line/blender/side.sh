#!/bin/bash
# a small job beside a big render: low priority, and the first to go if memory runs out
echo 1000 > /proc/self/oom_score_adj; exec nice -n 15 "$@"
