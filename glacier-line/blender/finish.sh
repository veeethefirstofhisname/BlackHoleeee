#!/bin/bash
# clip in two sizes, page pictures and a quality check of one finished scene, beside the queue. args: quay|loco|bridge|village|street|stream|coach|window|fly
cd "$(dirname "$0")/.."; export SIDE=${SIDE:-3}; echo $SIDE > /proc/self/autogroup; echo 1000 > /proc/self/oom_score_adj; P=venv/bin/python; S=preset=slow
mkdir -p out/keep_clips out/keep_img; for q in $1.mp4 $1-small.mp4 $1.json; do [ -e page/clip/$q ] && cp -p page/clip/$q out/keep_clips/$q; done; for q in $1.jpg $1-4k.jpg $1-near.jpg $1-flow.png; do [ -e page/img/$q ] && cp -p page/img/$q out/keep_img/$q; done
t() { "$@" 2>&1 | grep -av CUEW | tail -n 3 | cut -c1-220; }
case $1 in
 quay)   t $P py/clip.py quay2 quay 375 25 230 pre=25 start=65 crf=${CRF:-17.5} small=23 $S; t $P py/clipstill.py quay quay 65 z0=12 flat=.55 folder=quay2; q="quay2 230 110";;
 loco)   t $P py/clip.py loco5 loco 375 25 348 pre=25 start=65 crf=${CRF:-18.5} small=23 $S; t $P py/clipstill.py loco_s loco 65 z0=6 folder=loco5 old=out/L4L.jpg moved=2 whole=0,0,.714,1; q="loco5 -27 120 30";;
 bridge) t $P py/clip.py bridge6 bridge 620 24 24 start=288 crf=${CRF:-19.8} small=23.5 $S; q="bridge6 24 110";;
 village) t $P py/clip.py village4 village 350 25 245 pre=100 start=100 crf=${CRF:-17.5} small=22.5 $S; q="village4 820 170 105";;
 street) t $P py/clip.py street6 street 375 25 330 pre=50 start=100 crf=${CRF:-17.5} small=23 $S; t $P py/clipstill.py street_s street 100 z0=12 flat=.5 folder=street6; q="street6 -70 160 72";;
 stream) t $P py/clip.py stream2 stream 540 25 505 start=257 crf=${CRF:-20.5} small=24 $S; t $P py/clipstill.py stream stream 257 z0=5 folder=stream2 old=out/S5K.jpg; q="stream2 -10 120 40";;
 coach)  t $P py/clip.py coach5 coach 200 25 0 start=60 crf=${CRF:-15.5} small=22 $S; t $P py/ridestill.py coach C4n coach 1.2 dir=coach5 four=coach4kn5 swap=694,786; q="coach5 0 140 25";;
 window) t $P py/clip.py window7 window 200 25 0 start=60 crf=${CRF:-15.5} small=22 $S; t $P py/ridestill.py window W4 window 3 dir=window7 four=window4k7; q="window7 0 140 25";;
 fly)    t $P py/clip.py fly fly 170 25 0 start=${AT:-84} crf=${CRF:-15.5} small=22 $S; t $P py/ridestill.py fly FL fly ${Z0:-8} dir=fly at=${AT:-84}; q="fly 0 130 25";;
esac
t bash py/small.sh 26 $1; cp -p out/small/$1-small.mp4 page/clip/$1-small.mp4; t $P py/clipq.py page/clip/$1.mp4 $q
ls -la page/clip/$1* page/img/$1* | awk '{print $5,$8,$9}'; date +%T; echo FIN $1 DONE
