# Unreal Engine hand-off

The film is authored and rendered in Blender. This folder carries the same scene, with the same
animation, camera and edit, into Unreal Engine.

**Status:** the export runs for the full film and the USD stage has been validated: scale, skeletons, 71 facial
blend shapes, camera, lights and textures. `import_film.py` follows the documented UE 5.3+ Python API and has
been walked through against a stand-in for that API, but it has **not been executed in Unreal**. The
machine this was built on had no Unreal install and no GPU. Expect to adjust an option or an exposure
value on first run.

## Steps

1. If you have `dont_wake_the_baby_unreal.zip`, unzip it and skip to step 2. To make it yourself:

   ```bash
   python make.py build && python make.py audio && python make.py unreal
   ```

   Either way the stage is `build/unreal/dont_wake_the_baby.usda`, next to its textures.

2. Create a blank Unreal 5.3+ project. Enable **Python Editor Script Plugin**, **USD Importer** and
   **Movie Render Queue** (plus **Groom** for the hair), then restart the editor.

3. Tools > Execute Python Script > `unreal/import_film.py`. It works in a level of its own,
   `/Game/DontWakeTheBaby/L_Nursery`. It imports the stage, builds a subsurface skin material, adds a
   grade, puts the soundtrack on the sequence and starts a 1920x1080, 30 fps Movie Render Queue job
   that writes PNG frames and a WAV to `out/unreal`.

Set the environment variable `DWB_NO_RENDER=1` before starting the editor to import without rendering.

**Just want to look?** Skip the script: open Window > Virtual Production > USD Stage, then open the `.usda` file.
The set appears in the level, and the stage actor's level sequence plays the animation.

## What carries over

| Carries over | Rebuilt or simplified |
| --- | --- |
| All meshes, UVs and painted textures | Wood, velvet and glass become flat PBR materials |
| Baby skeleton and facial blend shapes | Skin tones travel as a small palette texture, shaded with Unreal's subsurface model |
| Every baked transform, including the destruction | Dust, wind streaks and light beams are omitted (use Niagara) |
| The single `Director` camera: lens, focus, cuts | Hair arrives as curves and needs the Groom plugin |
| Sun and window lights | Lumen replaces Cycles bounce light, so exposure needs a look |
| | A Blender shader keeps the neck and collar out of the wide-open mouth. Unreal needs a masked material for that in the yawn and the cry (frames 1170 to 1440) |
