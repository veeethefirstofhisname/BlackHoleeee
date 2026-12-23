#!/bin/bash
# finished pictures of the bridge, one block after the other; a block "a b need" waits until picture need has been rendered
cd "$(dirname "$0")/.."
for r in "$@"; do set -- $r; while [ -n "$3" ] && [ ! -e out/mo/B/$3.npy ]; do sleep 5; done; nice -n 5 venv/bin/python py/cut.py bridge $1 $2 workers=2 out=bridge2 new=1 2>&1 | grep -v CUEW | tail -n 2; done
