"""Builds the Glacier Line scene in Unreal Engine 5.

Run it inside the Unreal Editor (Tools > Execute Python Script) with the plugin
"Python Editor Script Plugin" switched on. It imports the models that lie next to
this file, makes a few materials, builds a level with light, sky and fog, sets four
cameras and writes a sequence in which the train crosses the bridge.

Written for Unreal Engine 5.3 and later. See README.md beside this file.
"""
import json
import os
import zipfile

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = "/Game/GlacierLine"
DATA = json.load(open(os.path.join(HERE, "scene.json"), encoding="utf-8"))
for packed, first in (("models.zip", "viaduct"), ("people.zip", "driver")):    # the models travel packed
    if not os.path.isfile(os.path.join(HERE, "models", first + ".glb")) and os.path.isfile(os.path.join(HERE, packed)):
        with zipfile.ZipFile(os.path.join(HERE, packed)) as pack:
            pack.extractall(HERE)

tools = unreal.AssetToolsHelpers.get_asset_tools()
assets = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
meshes = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)


# Blender: metres, right-handed, Z up. Unreal: centimetres, left-handed, Z up.
def location(p):
    return unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0)


def rotation(turn):
    """turn: degrees about the upright axis, as in Blender"""
    return unreal.Rotator(roll=0.0, pitch=0.0, yaw=-turn)


def transform(p):
    """p = x, y, z, turn, size"""
    return unreal.Transform(location(p), rotation(p[3]), unreal.Vector(p[4], p[4], p[4]))


# ----------------------------------------------------------------- materials
def material(name, rough, metal=0.0, blend=None, shading=None, two_sided=False, opacity=None, glow=0.0, colour=None):
    path = f"{ROOT}/Materials"
    if assets.does_asset_exist(f"{path}/{name}"):
        return assets.load_asset(f"{path}/{name}")
    m = tools.create_asset(name, path, unreal.Material, unreal.MaterialFactoryNew())
    if blend is not None:
        m.set_editor_property("blend_mode", blend)
    if shading is not None:
        m.set_editor_property("shading_model", shading)
    m.set_editor_property("two_sided", two_sided)
    if colour is None:
        base = mel.create_material_expression(m, unreal.MaterialExpressionVertexColor, -900, 0)
        gamma = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -900, 200)
        gamma.set_editor_property("parameter_name", "ColourGamma")
        gamma.set_editor_property("default_value", 1.0)
        power = mel.create_material_expression(m, unreal.MaterialExpressionPower, -600, 0)
        mel.connect_material_expressions(base, "", power, "Base")
        mel.connect_material_expressions(gamma, "", power, "Exp")
        out = power
    else:
        out = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -600, 0)
        out.set_editor_property("parameter_name", "Colour")
        out.set_editor_property("default_value", unreal.LinearColor(*colour, 1.0))
    mel.connect_material_property(out, "", unreal.MaterialProperty.MP_BASE_COLOR)
    if shading == unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE:
        mel.connect_material_property(out, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    if glow:
        k = mel.create_material_expression(m, unreal.MaterialExpressionMultiply, -300, 300)
        k.set_editor_property("const_b", glow)
        mel.connect_material_expressions(out, "", k, "A")
        mel.connect_material_property(k, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)

    def value(name_, v, prop, y):
        e = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -600, y)
        e.set_editor_property("parameter_name", name_)
        e.set_editor_property("default_value", v)
        mel.connect_material_property(e, "", prop)

    value("Roughness", rough, unreal.MaterialProperty.MP_ROUGHNESS, 400)
    value("Metallic", metal, unreal.MaterialProperty.MP_METALLIC, 500)
    if opacity is not None:
        value("Opacity", opacity, unreal.MaterialProperty.MP_OPACITY, 600)
    mel.recompile_material(m)
    assets.save_loaded_asset(m)
    return m


def material_for(slot):
    """slot names come from the export: GL_<kind>_<roughness in tenths>"""
    parts = str(slot).split("_")
    kind = parts[1] if len(parts) > 2 else "solid"
    try:
        rough = max(0.05, int("".join(c for c in parts[2] if c.isdigit())) / 10.0)
    except (IndexError, ValueError):
        rough = 0.6
    name = f"M_{kind}_{int(rough * 10):02d}"
    if kind == "glass":
        return material("M_glass", 0.03, blend=unreal.BlendMode.BLEND_TRANSLUCENT, opacity=0.18)
    if kind == "metal":
        return material(name, rough, metal=0.85)
    if kind == "leaf":
        return material("M_leaf", 0.6, shading=unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE, two_sided=True)
    if kind == "glow":
        return material("M_glow", 0.5, glow=12.0)
    if kind == "water":
        return material("M_water", 0.08)
    if kind == "hair":                                    # narrow bands, seen from both sides
        return material(name, rough, two_sided=True)
    return material(name, rough)


def cut_out(m):
    """the imported picture of a twig, a brow or an eye: see-through where the picture is empty"""
    base = m.get_base_material() if m else None
    if base is None or not base.get_path_name().startswith(ROOT):
        return                                            # a parent that belongs to the engine stays as it is
    base.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    base.set_editor_property("two_sided", True)
    mel.recompile_material(base)
    assets.save_loaded_asset(base)


# -------------------------------------------------------------------- models
def model(name, nanite=True):
    folder = f"{ROOT}/Models/{name}"
    if not assets.does_directory_exist(folder):
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", os.path.join(HERE, "models", name + ".glb"))
        task.set_editor_property("destination_path", folder)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", True)
        tools.import_asset_tasks([task])
    found = None
    for path in assets.list_assets(folder, recursive=True):
        asset = assets.load_asset(path)
        if isinstance(asset, unreal.StaticMesh):
            found = asset
            break
    if found is None:
        unreal.log_warning(f"Glacier Line: no mesh came out of {name}.glb")
        return None
    glass = False
    for i, slot in enumerate(found.get_editor_property("static_materials")):
        slot_name = slot.get_editor_property("imported_material_slot_name") or slot.get_editor_property("material_slot_name")
        glass = glass or "glass" in str(slot_name)
        if str(slot_name).startswith("TX_"):              # twigs, bark, skin and clothes bring their own pictures
            if any(k in str(slot_name) for k in ("twig", "brow", "lash", "eye")):
                cut_out(slot.get_editor_property("material_interface"))
            continue
        found.set_material(i, material_for(slot_name))
    if nanite and not glass:                              # Nanite cannot draw see-through materials
        settings = unreal.MeshNaniteSettings()
        settings.set_editor_property("enabled", True)
        meshes.set_nanite_settings(found, settings, apply_changes=True)
    assets.save_loaded_asset(found)
    return found


def place(mesh, p, label, folder):
    if mesh is None:
        return None
    a = actors.spawn_actor_from_object(mesh, location(p), rotation(p[3] if len(p) > 3 else 0.0))
    a.set_actor_label(label)
    a.set_folder_path(folder)
    if len(p) > 4:
        a.set_actor_scale3d(unreal.Vector(p[4], p[4], p[4]))
    a.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE if folder == "Train" else unreal.ComponentMobility.STATIC)
    return a


def scatter(mesh, points, name):
    """many copies as foliage"""
    if mesh is None or not points:
        return
    path = f"{ROOT}/Foliage"
    kind = assets.load_asset(f"{path}/{name}") if assets.does_asset_exist(f"{path}/{name}") else tools.create_asset(
        name, path, unreal.FoliageType_InstancedStaticMesh, unreal.FoliageType_InstancedStaticMeshFactory())
    kind.set_editor_property("mesh", mesh)
    assets.save_loaded_asset(kind)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    for i in range(0, len(points), 5000):
        unreal.InstancedFoliageActor.add_instances(world, kind, [transform(p) for p in points[i:i + 5000]])


# --------------------------------------------------------------------- level
def light():
    sun = actors.spawn_actor_from_class(unreal.DirectionalLight, unreal.Vector(0, 0, 40000))
    az, el = DATA["sun"]                                  # bearing from +Y towards +X, height above the horizon
    sun.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=-el, yaw=90.0 + az), False)
    c = sun.get_component_by_class(unreal.DirectionalLightComponent)
    c.set_editor_property("intensity", 90000.0)
    c.set_editor_property("atmosphere_sun_light", True)
    c.set_editor_property("light_source_angle", 0.53)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    actors.spawn_actor_from_class(unreal.SkyAtmosphere, unreal.Vector(0, 0, 0))
    sky = actors.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0, 0, 40000))
    s = sky.get_component_by_class(unreal.SkyLightComponent)
    s.set_mobility(unreal.ComponentMobility.MOVABLE)
    s.set_editor_property("real_time_capture", True)
    actors.spawn_actor_from_class(unreal.VolumetricCloud, unreal.Vector(0, 0, 0))
    fog = actors.spawn_actor_from_class(unreal.ExponentialHeightFog, unreal.Vector(0, 0, 0))
    f = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    f.set_editor_property("fog_density", 0.004)
    f.set_editor_property("fog_height_falloff", 0.02)
    post = actors.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    post.set_editor_property("unbound", True)
    p = post.get_editor_property("settings")
    p.set_editor_property("override_auto_exposure_min_brightness", True)
    p.set_editor_property("auto_exposure_min_brightness", 11.0)
    p.set_editor_property("override_auto_exposure_max_brightness", True)
    p.set_editor_property("auto_exposure_max_brightness", 14.0)
    post.set_editor_property("settings", p)


def lake():
    plane = assets.load_asset("/Engine/BasicShapes/Plane")
    m = material("M_lake", 0.07, colour=(0.011, 0.145, 0.175))
    a = actors.spawn_actor_from_object(plane, unreal.Vector(0, -900000, 0), unreal.Rotator(0, 0, 0))
    a.set_actor_scale3d(unreal.Vector(16000, 14000, 1))
    a.static_mesh_component.set_material(0, m)
    a.set_actor_label("Lake")
    a.set_folder_path("Land")


def cameras():
    for c in DATA["cameras"]:
        a = actors.spawn_actor_from_class(unreal.CineCameraActor, location(c["eye"]))
        a.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=c["pitch"], yaw=c["yaw"] - 90.0), False)
        a.set_actor_label("Camera " + c["name"])
        a.set_folder_path("Cameras")
        a.get_cine_camera_component().set_field_of_view(c["fov"])


def crossing(cars):
    """a sequence: the train leaves the tunnel and crosses the bridge"""
    path, n = f"{ROOT}/Crossing", len(DATA["run"][0])
    if assets.does_asset_exist(path):
        assets.delete_asset(path)
    seq = tools.create_asset("Crossing", ROOT, unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
    seq.set_display_rate(unreal.FrameRate(25, 1))
    seq.set_playback_start(0)
    seq.set_playback_end(n)
    for car, keys in zip(cars, DATA["run"]):
        if car is None:
            continue
        section = seq.add_possessable(car).add_track(unreal.MovieScene3DTransformTrack).add_section()
        section.set_start_frame_bounded(0)
        section.set_end_frame_bounded(0)
        section.set_range(0, n)
        channel = section.get_all_channels()              # location x y z, rotation roll pitch yaw, scale x y z
        yaw = None
        for f, (x, y, z, turn) in enumerate(keys):
            v = location((x, y, z))
            t = -turn if yaw is None else yaw + ((-turn - yaw + 180.0) % 360.0 - 180.0)
            yaw = t
            for i, value in ((0, v.x), (1, v.y), (2, v.z), (5, t)):
                channel[i].add_key(unreal.FrameNumber(f), value)
        for i in (6, 7, 8):
            channel[i].add_key(unreal.FrameNumber(0), 1.0)
    assets.save_loaded_asset(seq)


def build():
    steps = len(DATA["fixed"]) + len(DATA["scattered"]) + 4
    with unreal.ScopedSlowTask(steps, "Building Glacier Line") as task:
        task.make_dialog(True)
        name, n = f"{ROOT}/GlacierLine", 2                # a second run makes a second level and touches nothing else
        while assets.does_asset_exist(name):
            name, n = f"{ROOT}/GlacierLine_{n}", n + 1
        if not levels.new_level(name):
            raise RuntimeError(f"Unreal could not create the level {name}")
        task.enter_progress_frame(1, "Light")
        light()
        lake()
        cameras()
        for name, spots in DATA["fixed"].items():
            task.enter_progress_frame(1, name)
            mesh = model(name)
            for i, p in enumerate(spots):
                place(mesh, p, f"{name} {i + 1}" if len(spots) > 1 else name, "Land" if name in DATA["land"] else "Buildings")
        for name, spots in DATA["scattered"].items():
            task.enter_progress_frame(1, name)
            scatter(model(name), spots, "FT_" + name)
        task.enter_progress_frame(1, "Train")
        engine, coach = model("locomotive"), model("coach")
        start = [keys[-1] for keys in DATA["run"]]
        cars = [place(engine if i == 0 else coach, [*k, 1.0], "Locomotive" if i == 0 else f"Coach {i}", "Train") for i, k in enumerate(start)]
        for who, seat in DATA["riders"]:                  # driver and passengers ride along
            mesh, car = model(who), cars[seat[0]]
            if mesh and car:
                a = place(mesh, [0, 0, 0, 0], who, "Train")
                a.attach_to_actor(car, "", unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.SNAP_TO_TARGET, unreal.AttachmentRule.KEEP_WORLD, False)
                a.set_actor_relative_location(location(seat[1:4]), False, False)
                a.set_actor_relative_rotation(rotation(seat[4]), False, False)
        task.enter_progress_frame(1, "Sequence")
        crossing(cars)
        levels.save_current_level()
    unreal.log("Glacier Line: done. Open the sequence /Game/GlacierLine/Crossing and press Play.")


build()
