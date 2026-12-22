# Glacier Line

A Swiss Alpine railway, built and rendered in Blender. Red engine 614 pulls eight panorama
coaches out of a tunnel and over a curved stone viaduct, about 60 metres above a mountain stream.
Behind it lies a turquoise glacier lake with a village, forest on both sides and snow peaks at
the far end.

The bridge takes after the Landwasser Viaduct, the water and the mountains after Lake Brienz.

## Look at it

**https://badboyvee.github.io/BlackHoleeee/glacier-line/**

The page shows the Blender pictures at up to 3840 pixels wide. Move the pointer and you look a
little past the things in front. Water runs, clouds drift and leaves sway.

| Input | Action |
| --- | --- |
| Pointer or finger | Look round |
| Scroll, pinch, or `+` / `-` | Come closer, step back |
| `1`, `2`, `3` and so on, or the stops in the strip | Change the place |
| `M` / `S` / `F` | Motion, sound, full screen |

To see it from your own disk, run `python3 -m http.server` in this folder and open the address it
prints. Opened directly, `index.html` shows the pictures without movement and zoom.

## What's in it

- **The bridge.** Every block is laid one by one: 136 m on a curve of 100 m radius, six arches,
  with mortar, coping stones, railings, ballast, sleepers and the overhead line.
- **The train.** The engine and the coaches are modelled inside and out. Seats, tables, lamps,
  windscreen wipers, brake hoses and the driver's desk are all there.
- **The people.** The driver, the passengers and the walkers have real body shapes, skin that lets
  light in, strands of hair, and clothes with weave and folds. All of them are invented.
- **The land.** The mountains are the real relief around Lake Brienz from satellite height data.
  The snow peaks behind the lake belong to the same Bernese Alps, moved closer for the picture.
  The gorge and the near slopes are built for this scene. About 450,000 trees stand in the main
  picture.
- **The village.** Chalets, town houses, a white church, a landing stage with boats, gardens,
  washing lines, bicycles and people on the lanes.
- **The water.** The stream was simulated as shallow water running round the boulders. The lake
  has gusts and calm patches, and mirrors the peaks where it is still.
- **Light.** Blender's Cycles follows the light the way a camera sees it. Sky and clouds come from
  a real sky capture.

## Unreal Engine

[`unreal/`](unreal/) holds the scene as separate models with a script that puts it together in
Unreal Engine 5. It has **not been tried in Unreal yet**, because the machine this was made on
cannot run it. See the [notes there](unreal/README.md).

## Files

| Path | What it is |
| --- | --- |
| `index.html` | the viewer, one file without a build step |
| `img/` | the finished pictures |
| `blender/` | the scripts that build and render the scene in Blender 5.2 |
| `unreal/` | models, scene description and import script |

The scripts expect the height data and the scans from the credits next to them. `blender/README.md`
gives the order.

## Credits

- Height data: Copernicus DEM, © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH
  2014–2018, provided under Copernicus by the European Union and ESA, all rights reserved.
- Ground colour far away: contains modified Copernicus Sentinel data.
- Sky, rock, plant and surface scans: [Poly Haven](https://polyhaven.com), CC0.
- People: [MakeHuman](http://www.makehumancommunity.org) base mesh with clothes, hair and skins
  shared as CC0 by its community, posed and dressed for this scene. Thanks to MargaretToigo,
  namuhekam, Cortu, jujube, culturalibre, RehmanPolanski, Mindfront, OnlyTheGhosts and CutOff3D.
