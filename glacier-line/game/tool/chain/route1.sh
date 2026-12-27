cd /home/user/BlackHoleeee/glacier-line/game/tool; export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 NUMBA_CACHE_DIR=/tmp/claude-0/s/952884577171/scratchpad/nbcache
P=/tmp/claude-0/s/952884577171/scratchpad/b3d/venv/bin/python
for n in "$@"; do $P -W ignore -c "
import sys; sys.path.insert(0,'.'); import route; route.job('$n'); import numpy as np; q=np.load(route.V+'way_$n.npz')['P']; print('   ',' '.join('(%.0f,%.0f,%.1f)'%tuple(a) for a in q[::max(len(q)//10,1)]),'end (%.1f,%.1f,%.1f)'%tuple(q[-1]))"; done
