# Unreal Engine hand-off

The film is authored and rendered in Blender. This folder carries the same scene, with the same
animation, camera and edit, into Unreal Engine.

**Status:** the USD export runs and the stage validates (skeleton, 71 blend shapes, camera, lights,
textures, real-world scale). `import_film.py` was written against the UE 5.3+ Python API but has
**not been executed in Unreal**: the machine this was built on had no Unreal install and no GPU.
Expect to adjust an option name or an exposure value on first run.

## Steps

1. Build the Blender scene and soundtrack, then export the stage:

   ```bash
   python make.py build && python make.py audio && python unreal/export_usd.py
   ```

   This writes `build/unreal/dont_wake_the_baby.usda` and its textures.

2. Create a blank Unreal 5.3+ project. Enable **Python Editor Script Plugin**, **USD Importer** and
   **Movie Render Queue**, then restart the editor.

3. Tools > Execute Python Script > `unreal/import_film.py`. It imports the stage to
   `/Game/DontWakeTheBaby`, builds a subsurface skin material from the painted vertex colours, adds a
   grade, puts the soundtrack on the sequence and starts a 1920x1080, 30 fps Movie Render Queue job
   that writes to `out/unreal`.

## What carries over

| Carries over | Rebuilt or simplified |
| --- | --- |
| All meshes, UVs and painted textures | Wood, velvet and glass become flat PBR materials |
| Baby skeleton and facial blend shapes | Skin uses vertex colour with Unreal's subsurface model |
| Every baked transform, including the destruction | Dust, wind streaks and light beams are omitted (use Niagara) |
| The single `Director` camera: lens, focus, cuts | Hair arrives as curves; enable the Groom plugin to render it |
| Sun and window lights | Lumen replaces Cycles bounce light, so exposure needs a look |
| | A Blender shader keeps the neck and collar out of the wide-open mouth. Unreal needs a masked material for that in the yawn and the cry (frames 1170 to 1440) |
