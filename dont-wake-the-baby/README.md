# Don't Wake the Baby

A 60-second animated short, generated entirely from code. Four die-cast cars race a secret
championship around a sleeping baby. Then someone hits the piano.

**Watch:** [`out/dont_wake_the_baby.mp4`](out/dont_wake_the_baby.mp4) (1080p, 30 fps, stereo)

There are no downloaded models, textures, samples, fonts or footage. Every mesh, painted texture,
animation curve, collision and note of music comes out of the Python in [`dwb/`](dwb/).

## Reproduce it

You need Python 3.13, `ffmpeg`, about 10 GB of free RAM and 8 GB of free disk. Blender itself installs from PyPI.

```bash
pip install -r requirements.txt
```

```bash
python make.py all
```

`all` runs four steps, which you can also run one at a time:

| Step | What it does | Time on 4 CPU cores |
| --- | --- | --- |
| `python make.py build` | Generates assets, solves the destruction, bakes 1800 frames to `build/film.blend` | 2 min first time, 40 s after |
| `python make.py audio` | Synthesises `build/soundtrack.wav` | 30 s |
| `python make.py render` | Renders 1770 frames with Cycles (resumable; stop and restart freely) | about 6 h |
| `python make.py finish` | Grades, adds sound and encodes the MP4 | 10 min |

Fast, motion-blurred shots render at 1600x900 and are conformed to 1080p in the grade. Everything slow
enough to study renders at a native 1920x1080. Both live in one table, `SHOTS` in `dwb/render.py`.

With a supported GPU, `DWB_GPU=1 python make.py render 1` is far faster. `DWB_SCALE=0.5` renders at
half size.

## Open it

**Blender:** `python make.py pack` writes `out/dont_wake_the_baby.blend`, a single file with every texture and
the soundtrack inside. Open it in Blender 5.3 or newer and press Play, or F12 to render the current frame. The
timeline has a marker for every shot.

**Unreal Engine:** `python make.py unreal` writes `out/dont_wake_the_baby_unreal.zip`: the animated USD stage, the
soundtrack and the import script. Unzip it on a machine with Unreal and follow [`unreal/README.md`](unreal/README.md).

## How it is made

| File | Role |
| --- | --- |
| `geo.py`, `sdf.py`, `paint.py` | Mesh toolkit, distance-field sculpting, 2D painting |
| `cars.py` | Four cars cast from side, plan and tumblehome profiles, with painted atlases |
| `babyhead.py`, `babybody.py`, `baby.py` | Fixed-topology face with working lids and lips, 21 shape keys, hands, 39-bone rig |
| `performance.py` | The baby's acting: poses, face, gaze and breath, keyed in film seconds |
| `room.py`, `bedding.py`, `cloth.py`, `toys.py`, `stage.py` | The set, the draped quilt, the toy cast |
| `track.py` | One continuous banked spline cut into 80 detachable sections, plus its validator |
| `race.py` | Distance-based driving: gaps, lanes, suspension, roll, steering, jumps |
| `physics.py`, `disaster.py` | Rigid-body solver and the plan for what fails, when, and the yawn's wind |
| `director.py`, `timeline.py` | 28 camera moves and the clock that maps film time to story time |
| `synth.py`, `score.py`, `foley.py` | Software orchestra, original score, effects driven by the film's own data |
| `render.py`, `post.py` | Cycles settings per shot, grade, bloom and grain |

`python make.py check` measures what the eye might miss: joins, clearances and headroom on the
track, the closest any two cars come while racing, whether a lens ever touches an object, and how
near any debris gets to the baby. It never makes contact.

## Shots

| Time | Shot | Lens |
| --- | --- | --- |
| 0:00 | Crane from the nursery down to the mattress, the grid, the flag | 27, 25, 42 mm |
| 0:05 | Launch, bumper camera through the loop, the jump across the sleeping face | 21, 18, 30 mm |
| 0:11 | Wheel-level duel along the headboard, aerial reveal, spiral chase | 30, 28, 26 mm |
| 0:15 | Over the breathing blanket, a held breath, door to door | 27, 62, 25 mm |
| 0:20 | Crash, teetering tower, the big red button, a horrified crowd | 28, 20, 35 mm |
| 0:23 | Silence. An eyelid twitches, then opens | 100 mm |
| 0:26 | Every toy freezes; a giant rises over the track | 33, 20 mm |
| 0:29 | The stretch, one continuous chase through the collapse, a skid short of the line | 29, 23 to 30, 31 to 26 mm |
| 0:39 | The yawn, the hurricane, a slow orbit of the airborne car, a cry | 50, 24, 28, 62 mm |
| 0:48 | Peace. The last car running crosses the line. The referee makes it official | 30, 33, 37 mm |
