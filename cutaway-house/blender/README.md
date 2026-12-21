# Cutaway House in Blender

`cutaway-house.blend` is the full animated house. Made with Blender 4.5 LTS; open it in 4.5 or newer.

If Blender shows a yellow bar about scripts, you can ignore it. Everything moves without them.

The finished film is `cutaway-house.mp4` (13 seconds, 1280 x 720, no sound).

## Watch it
Press **Space** to play. The camera changes by itself at the five markers on the timeline:

| Frames | Shot |
| --- | --- |
| 1 to 88 | Whole house |
| 89 to 138 | Blossom tree, petals falling |
| 139 to 192 | Lounge, swinging pod, sleeping cat |
| 193 to 242 | Campfire |
| 243 to 314 | Day turns to night |

For the real look, switch the viewport to **Rendered** (hold Z, then choose Rendered).

## Render it
**Render > Render Animation**. It uses Cycles, 1920 x 1080, 24 fps. With a graphics card, turn it on in Preferences > System, then set Render Properties > Device to GPU Compute.

## Change it
- **Wind:** click any plant, open the Modifiers tab, and change Strength, Flutter or Speed.
- **Night:** World > node called Night. 0 is day, 1 is night.
- **Pull the floors apart:** move the empties named `Move floor ...` up or down.
- **Front walls:** turn on the collection `Front walls (hidden)`.

## Files
- `scripts/build.py` and `scripts/life.py` build the scene from geometry exported out of the web version (`scripts/export.js`).
- `scripts/film.py` renders frames with motion data, `scripts/post.py` blends neighbouring frames to remove flicker.
