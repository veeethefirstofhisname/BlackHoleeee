# the parts with the new clothes and living eyes go into the layers of a ride (light, sun, panes); old ones stay in out/mo/old_eyes. args: coach|window region
cd "$(dirname "$0")/.."; P="venv/bin/python py/pastelayer.py"; K=keep=out/mo/old_eyes; set -e
if [ "$1" = coach ]; then A=C4 S=RC E=CE T=CEs; else A=W4 S=RW E=WE T=WEs; fi
[ "$(ls out/mo/$T/u*.exr | wc -l)" = 41 ] || { echo "sun layers missing"; exit 1; }
for f in r u t; do [ -e out/mo/$E/${f}0060.exr ] || { echo "layer $f missing"; exit 1; }; done; [ -e out/mo/$T/t0060.exr ] || { echo "small pane layer missing"; exit 1; }
for f in r u t; do $P out/mo/$A/${f}0060.exr out/mo/$E/${f}0060.exr $2 soft=40 $K; done
ln -f out/mo/$A/r0060.exr out/mo/$S/fine_r.exr; if [ "$1" = coach ]; then for f in r u t; do ln -f out/mo/C4/${f}0060.exr out/mo/C4n/${f}0060.exr; done; fi
for f in out/mo/$T/u*.exr out/mo/$T/t0060.exr; do $P out/mo/$S/$(basename $f) $f $2 soft=20 $K; done; echo "peak 0 MB, exit 0"
