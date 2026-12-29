#!/bin/bash
# A finished person for the game with one command (start it in the background, it waits for a place for Blender):
#   figure.sh <who>              lib/gp/<who>.blend -> game/people/<who>.fbx, its pictures and <who>.json, data/people.json, game/pkg/people/<who>.glm _sit.glm _drive.glm, proof out/people/<who>.jpg
#   figure.sh <who> film         a person of the film as it sits in lib/pp/<who>.blend or stands in lib/walk/<who>.blend (no bones): game/pkg/people/<who>.glm and pictures
# KEEP=1 leaves the raw folder out/fg_<who>, so that  figure.py <who> <folder>  can go again without Blender. Further words (key=value) go to both halves: skin=2048 cloth=1024 detail=.6 hair=900 look=0
who=$1; shift; [ -z "$who" ] && { sed -n 2,5p "$0"; exit 1; }
H=$(cd "$(dirname "$0")/.." && pwd); B=/tmp/claude-0/s/952884577171/scratchpad/b3d; T=$B/out/fg_$who; mkdir -p "$T"; film=; [ "$1" = film ] && { film=1; shift; }
blend=$B/lib/gp/$who.blend; [ -n "$film" ] && { blend=$B/lib/pp/$who.blend; [ -f "$blend" ] || blend=$B/lib/walk/$who.blend; }; [ -f "$blend" ] || { echo "figure.sh: $blend is not there"; exit 1; }
export PYTHONDONTWRITEBYTECODE=1 NUMBA_CACHE_DIR=$B/out/numba NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2; mkdir -p "$NUMBA_CACHE_DIR"
if [ ! -f "$T/raw.json" ] || [ "$blend" -nt "$T/raw.json" ] || [ "$H/tool/figure_dump.py" -nt "$T/raw.json" ]; then          # the person or the program that reads it is newer than what was read
  rm -f "$T"/*; LIMIT=${LIMIT:-3000} T=2 "$H/tool/bl.sh" -P "$H/tool/figure_dump.py" -- "$who" "$blend" "$T" ${film:+film=$who} "$@" > "$T/dump.log" 2>&1
  grep -q "DUMPED $who" "$T/dump.log" || { echo "figure.sh: Blender did not finish $who:"; tail -n 12 "$T/dump.log" | cut -c1-400; exit 2; }
fi
python3 "$H/tool/gate.py" room 1900 1500; nice -n 10 "$B/venv/bin/python" "$H/tool/figure.py" "$who" "$T" "$@"; e=$?
[ $e -eq 0 ] && [ -z "$KEEP" ] && [ ! -e "$B/out/KEEP_RAW" ] && rm -rf "$T"; exit $e
