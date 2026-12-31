# FRAMEBREAK: Animation Fight Club

A 3D fighting game set in an animation workshop after hours. Four fighters, each made of a different medium, step off their benches and onto a turntable stage.

![The cast](docs/sheets/cast.jpg)

It runs in the browser from plain files. There is nothing to install and nothing to build.

**[Play it now](https://veeethefirstofhisname.github.io/BlackHoleeee/framebreak/)**, on a phone or a computer. The first visit downloads about 60 MB.

**Run your own copy:** serve this folder over HTTP and open `index.html`. `node tools/serve.mjs` does it on port 8080; `python3 -m http.server` works too. Opening the file directly will not, because browsers block modules from `file://`.

| Film | What it shows |
| --- | --- |
| [full_fight_ronin_tempest.mp4](docs/media/full_fight_ronin_tempest.mp4) | The opening, then a whole match: walk-on, Take 1, Take 2, the winner |
| [full_fight_outlaw_hunter.mp4](docs/media/full_fight_outlaw_hunter.mp4) | A whole match, Outlaw v Hunter |
| [gameplay.mp4](docs/media/gameplay.mp4) | One uncut round, Ronin v Tempest |
| [gameplay_2.mp4](docs/media/gameplay_2.mp4) | One uncut round, Outlaw v Hunter |
| [opening.mp4](docs/media/opening.mp4) | The opening film and its cut into the menu |
| [replay.mp4](docs/media/replay.mp4) | The first round again, through the replay cameras |
| [rig_reel.mp4](docs/media/rig_reel.mp4) | Rigs, faces, planted feet and weapon paths |

The films were stepped frame by frame from the running game, not recorded live. Both fighters are played by the game's own CPU at Hard.

## The fighters

| | Made of | Fights by |
| --- | --- | --- |
| **The Outlaw** | clay, cracked leather, two pneumatic gauntlets | walking in, storing blows in his springs, and giving them back |
| **The Ronin** | ink and linen | reach and patience. His cuts stay in the air as brush strokes |
| **The Hunter** | enamel and steel | speed. Her arm detaches, and her plates break off as she takes damage |
| **The Tempest** | silk and water | circles. The water she throws has to come back to her |

Every fighter has 13 to 16 moves, at least three combos and a super that only plays on a clean hit. The [move list](docs/MOVES.md) is generated from the game's own data.

## Playing

Every button goes by a plain word: Punch, Smash, Special, Block, Jump, Duck, Dodge, Grab, Super. On a phone the words are on the buttons. On a keyboard, `WASD` moves, `J` `K` `L` are Punch, Smash and Special, `I` blocks, `Space` jumps, `Left Shift` dodges, `U` grabs and `O` is the Super. Controllers work too. Everything else is in the [control guide](docs/CONTROLS.md).

Modes: versus on one machine, against the CPU at three levels, training with frame data and hit volumes, and replays of your last six fights with cameras cut to the action.

## In this folder

| | |
| --- | --- |
| `index.html`, `src/` | The game: a deterministic 60 Hz simulation in `src/sim`, everything you see and hear around it |
| `assets/` | Models, clips, baked light, textures, sound, fonts |
| `blender/scenes/` | One `.blend` per fighter with rig, IK controls, face shapes and every clip as an Action. The arena. The ink dragon |
| `blender/pipeline/` | The Python that builds all of it in Blender |
| `docs/sheets/` | Turnarounds, combat poses, expressions, costume and weapon close-ups, clip contact sheets |
| `tools/`, `test/`, `dev/` | Capture, measuring and baking tools; the tests; review pages |

## Changing things

**An animation.** Open `blender/scenes/ronin.blend`, edit an Action, save, then:

```
python3 blender/pipeline/from_blend.py ronin
```

The next page load plays your version. Markers on an Action are its events; in the Ronin's `dash_slash` and `super`, the ones named `drawing` set the frames the game holds like hand-drawn poses. Object properties `ik_arms` and `ik_legs` switch the limbs to IK, and the `READ ME` text inside each file explains the rest.

**A sound.** `tools/sound/takes.json` says which take plays which part, how loud it is and where the music goes round. `python3 tools/sound/build.py` packs them again.

**A move.** Startup, damage, reach, cancels and combos are plain data in `src/sim/moves/`.

**The models.** `blender/pipeline/fetch_sources.sh` downloads the CC0 inputs, `build.py <fighter>` builds and bakes a fighter, `anim/bake.py` writes the clips, and `anim/audit.py` checks every arm in them against human limits. After reshaping a body or a handle, run `anim/bodies.py` and `anim/hands.py` first: they measure what the arms and fingers have to work around. This needs Blender 5 as a Python module (`pip install bpy`) and takes a while.

## Reports

[Tests and critique log](docs/TESTS.md) · [Performance](docs/PERFORMANCE.md) · [Research](docs/RESEARCH.md) · [Known limitations](docs/LIMITATIONS.md) · [Credits](CREDITS.md)
