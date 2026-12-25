# How the scene was built

These are the scripts behind the pictures in the folder above. They are the real working files,
copied as they were used. Blender 5.2 LTS draws the pictures with Cycles on the processor, no
graphics card needed. A 4K picture takes 20 to 40 minutes on four cores and up to 13 GB of memory.

The downloads and the built libraries are several gigabytes, so they are not in the repository.
A complete rebuild from an empty folder has not been tried. Read this as the order of work, not
as an installer.

## What you need

- Blender 5.2 LTS, unpacked next to this folder
- Python with numpy, scipy, opencv, numba, rasterio, OpenEXR, Pillow, scikit-image and
  opencolorio in `venv`
- the MPFB add-on for Blender (MakeHuman), its settings in `bcfg`
- textures, skies and plants from Poly Haven (`phget.py`, `get4k.py`), clothes, hair and skins
  from the MakeHuman community (`mhget.py`)
- the demo car by Mike Pan from download.blender.org, as the start for the coupe. The bus and the
  4x4 are built in `b_cars.py`
- elevation tiles N46 E007 and N46 E008 of the Copernicus DEM and a Sentinel-2 picture of Lake
  Brienz (`farmap.py`)

## Order of work

1. Land: `scatter.py`, `nearmesh.py`, `farmesh.py`, then `farfine.py` and `mk_alps.py` for the
   views that look down the lake.
2. Gorge: `mk_cliff.py`, `mk_portal.py`, `mk_water.py` (the stream is a real flow simulation, see
   `swe.py`), `mk_fall.py`. For the view from the bank `brook.py` refines the water and `gravel.py`
   turns the sides of the simulated channel into a gravel bank with cobbles and grass.
3. Bridge: `mk_via.py` lays the stones one by one, `mk_track.py` adds rails, sleepers, gravel and
   the overhead line.
4. Plants: `mk_trees.py`, `mk_broad.py`, `mk_plants.py`.
5. Village ground: `mk_village.py`, `mk_apron.py`. `corner.py` rounds off the asphalt where lanes
   meet, `offroad.py` and `clearway.py` keep plants off the road, `props_way.py` and `bumps.py`
   check that nothing drives or walks through anything.
   `footway.py` wears the footpath beside the lake road into the grass.
6. Prints: `tableart.py` and `mk_map.py` draw the maps, menus and labels, `tee.py` the clothes
   patterns. Libraries inside Blender: every `b_*.py`. The train is `b_loco.py`, `b_coach.py` and
   `b_table.py`, the houses `b_house.py`, the small things of the village `b_village.py` and
   `b_props.py`, then `b_wash.py` (the washing on the lines, draped by the cloth simulation).
7. People: `cast_all.sh 4 p00 p01 ...` dresses them with a cloth simulation (`drape.py`) and
   combs real strands of hair (`hair.py`). Passengers are p00 to p17, walkers s00 to s07, and
   there is a driver. Afterwards `even.py`, `jacket.py` and `neat.py` smooth cloth that came out
   crumpled, `thumbs.py` lays the hands on the lap, and `cuffs.py` keeps shirt cuffs inside the
   sleeves. `crosscheck.py` and `handlook.py` check the result.
   The clothes of the people close to the camera get real folds from a cloth solver of their own.
   For the two walkers at the lakeside it is `folds.py` (a whole double step in a loop), with
   `foldio.py` to take the cloth out of the file and put it back. For the passengers,
   `sitbones.py` finds the way from standing to sitting, `sitio.py` takes the cloth out and in,
   `sitfolds.py` lets it settle, and `threads.py` keeps printed stripes evenly spaced. `eyes.py`
   and `lidpaint.py` do the eyes, `hairline.py` the start of the hair on the forehead,
   `locks.py` pulls the single hairs together into locks, and `brows.py` lays the eyebrows hair by
   hair.
8. Per viewpoint: `mk_view.py <view>` spreads grass, bushes and trees where the camera sees them.
   The viewpoints are in `layout.py`. `mk_ride_view.py <view>` does it for a camera that rides
   along. For the flight and the ride inside the coach, `bare.py` finds the bald spots the camera
   comes past and `plant.py` puts forest, bushes and grass there.
9. Pictures: `hr.sh <name> <width> <samples> <exposure> view=<view>` renders a picture and
   develops it with `dark.py`. `big.sh` does the same with a fresh process for every strip, which
   the two crowded views (window and coach) need at 4K. The colour settings per view are in
   `looks`. `patch.sh` and `paste.py` replace a part of a finished picture.
10. Moving scenes: `motion.py` renders everything that stands still once, and everything that
    moves as layers of its own: the train, the cars (`b_cars.py`, `traffic.py`) and the people on
    foot (`walkers.py`, `puppet.py`). `mv_village.py` says who drives and walks where, on the
    ways in `roads.py`. `worker.sh` works through the list in `jobs.txt`. `cut.py` puts the parts
    together picture by picture, adds the moving water, clouds and leaves, and computes the
    pictures between the rendered ones (`between.py`, `moves.py`). For that it knows the true shape
    of the engine and the coaches, which `x_shape.py` and `x_tail.py` write out, and `mapfit.py`
    checks its map of the twigs in front of the train against pictures that were rendered. `patchmo.py` puts
    parts that were rendered again into finished layers. `ride.py` and `ridecut.py` do the views
    that ride along with the train, in layers for the land, the train, its glass (`mkmask.py`), and
    the masts and railings that rush past. `fence.py` keeps the near railing of the flight apart
    from the masts and the far railing behind it. `alive.py` lets the passengers sway, turn their heads
    and blink; `heads.py` and `outclean.py` give it the exact outlines. `pastelayer.py` puts a part
    that was rendered again into a finished layer, `carplate.py` does it for the parked car in the
    street.
    The waterfall by the bridge: `fallpaths.py` finds the ways of the water over the rock,
    `fallrun.py` lets strands and spray run down along them in a loop, `mv_fall.py` renders them
    over the dry rock (`nofall.py`, `nofar.py`), `spray.py` adds the fine spray where they land, and
    `fallstill.py` puts one moment into the 4K picture.
    `skyat.py` moves the clouds of a 4K picture to where they stand in the scene, and `lakein.py`
    puts a lake that was rendered again into it. The look of the lake is `lake_material()` in
    `scene.py`; its ripples and wind lanes start to move in `cut.py`.
11. Film and clips: `clip.py` closes a scene to a loop for the page. `showfilm.py` cuts the film
    and `sound.py` makes its sound. Both take the fine grain out of the pictures first
    (`degrain.py`), because it only costs data; the page draws it fresh.
    `steps.py` and `stepsclip.py` search the finished pictures and clips for jumps, `spots.py`
    searches for specks at the edges of the passengers when they move.
12. Page: `pagepics.py` prepares a picture with its depth and flow maps. `clipstill.py` and
    `ridestill.py` do it for the places with a moving scene: branches and grass of the 4K still
    are shifted to where the wind has them in the scene, so the zoom fits on the moving picture.
    `mkpage.py` writes the page.
13. Unreal: `x_all.sh` exports the models, `x_people.py` the people and `x_bust.py` the half figures
    behind the car doors. `x_places.py` and `x_pack.py` write the rest of what is in the `unreal`
    folder.
