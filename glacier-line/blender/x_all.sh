#!/bin/bash
# the models for Unreal, one after the other at low priority; names on the command line, or all of them
cd "$(dirname "$0")/.."; O=$PWD/unreal/models; T=${T:-1}
x(){ timeout 1500 py/side.sh blender-5.2.6-linux-x64/blender -b -t $T --disable-autoexec -P py/x_unreal.py -- "$@" threads=$T 2>&1 | grep -E "^parts|^GLB|^leaves|^thinned|Error|Traceback" | cut -c1-260; }
one(){ case $1 in
 viaduct) x lib/via.blend viaduct $O/viaduct.glb 420000 skip=track,ballast,bal_ flat=1 grid=512;;
 track) x lib/via.blend viaduct $O/track.glb 160000 keep=track flat=1 grid=1024;;
 ballast_bridge) x lib/via.blend _ballast $O/ballast_bridge.glb 14000 keep=bal_0 flat=1 grid=512;;
 ballast_line) x lib/via.blend _ballast $O/ballast_line.glb 14000 keep=bal_3 flat=1 grid=512;;
 cliff) x lib/cliff.blend cliff $O/cliff.glb 420000 grid=256;;
 stream) x lib/water.blend water $O/stream.glb 160000 keep=stream grid=256;;
 land) timeout 1200 py/side.sh blender-5.2.6-linux-x64/blender -b -t $T --disable-autoexec -P py/x_land.py 2>&1 | grep -E "Error|x_near" | cut -c1-300;;
 ground_near) x lib/x_land.blend x_near $O/ground_near.glb 220000 grid=128;;
 ground_far) x lib/x_land.blend x_far $O/ground_far.glb 260000 grid=32;;
 snow_peaks) x lib/x_land.blend x_alps $O/snow_peaks.glb 220000 grid=8;;
 broadleaf_*) i=${1#broadleaf_}; x lib/broad.blend broadleaf $O/$1.glb 90000 leaves=.30:1.75:leaf thin=.22:bark keep=$(echo bl0,bl1,bl2,bl3,bl4 | cut -d, -f$i) flat=1 grid=512;;
 locomotive) LIGHT=1 timeout 500 py/side.sh blender-5.2.6-linux-x64/blender -b -t $T --disable-autoexec -P py/b_loco.py > /dev/null 2>&1; x lib/loco_light.blend loco $O/locomotive.glb 300000 thin=.4:spring,rubber,under,cab_wall;;
 coach) LIGHT=1 timeout 500 py/side.sh blender-5.2.6-linux-x64/blender -b -t $T --disable-autoexec -P py/b_coach.py > /dev/null 2>&1; x lib/coach_light.blend coach $O/coach.glb 400000 thin=.22:seat_,spring,rubber,bellows;;
 village) x lib/village.blend village $O/village.glb 230000;;
 sail_*) x lib/village.blend $1 $O/$1.glb 9000;;
 boat_*) x lib/houses.blend $1 $O/$1.glb 9000;;
 bus|jeep) x lib/cars.blend $1_body $O/$1.glb 150000;;
 coupe_wheel|bus_wheel|jeep_wheel) x lib/cars.blend $1 $O/$1.glb 16000;;
 coupe_*) x lib/cars.blend $1 $O/$1.glb 140000;;
 half_*) venv/bin/python py/x_bust.py $O/${1#half_}.glb $O/$1.glb;;
 p*|driver) T=$T bash py/x_p.sh $1;;
esac; }
for n in ${@:-track viaduct ballast_bridge ballast_line cliff stream land ground_near ground_far snow_peaks driver p00 p01 p02 p03 p04 p12 p15 p17 village sail_0 sail_1 boat_a boat_b bus bus_wheel jeep jeep_wheel coupe_blue coupe_silver coupe_red coupe_white coupe_wheel half_p02 half_p12 half_p15}; do s=$(date +%s); echo "== $n"; one $n; echo "$n $(( $(date +%s)-s )) s"; done; echo ALL DONE
