# Glacier Line for Unreal Engine 5

The scene from Blender as separate models, with a script that puts it together in Unreal:
the viaduct, the cliff, the land, the houses, the trees, the train with its people, sun, sky, fog
and four cameras. A sequence lets the train cross the bridge.

**Not tried in Unreal yet.** The machine this was made on cannot run Unreal, so the script has only
been checked against the published description of Unreal's Python interface (version 5.6). If a step
fails, the Output Log names the line.

## How to use it

1. Install Unreal Engine 5.3 or later from the Epic Games Launcher and make a new project
   (Games, Blank, no starter content).
2. In Edit > Plugins switch on **Python Editor Script Plugin** and **Sequencer Scripting**,
   then restart the editor.
3. Tools > Execute Python Script, and choose `import_glacier_line.py` in this folder.
4. Wait. The first run imports every model and builds the foliage.
5. Open `/Game/GlacierLine/Crossing` and press Play to see the train cross.

Running the script again makes a second level and does not touch the first one.

## What is different from the Blender pictures

- The people keep their skin, eyes and clothes as pictures, and their hair as thin strands.
- On everything else the colours are stored in the corners of the models instead of the fine
  procedural materials. Stone, wood and metal therefore look simpler close up. The materials are
  plain and easy to replace.
- Models have fewer triangles than in Blender. Nanite is switched on for all of them except glass.
- The distant forest is thinner.
- The lake is a flat glossy surface. Unreal's own Water plugin gives a better one.
- If colours look too pale, set `ColourGamma` to 2.2 in the materials under `/Game/GlacierLine/Materials`.

## Files

| File | What it is |
| --- | --- |
| `import_glacier_line.py` | builds the level |
| `scene.json` | where everything stands, the path of the train, sun and cameras |
| `models.zip` | bridge, land, trees, houses and train, metres, one GLB file each |
| `people.zip` | the driver and eight passengers |

The script unpacks both archives into a folder `models` on its first run.
