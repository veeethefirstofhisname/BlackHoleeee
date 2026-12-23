"""Unreal Editor script: import the film's USD stage, wire up a sequence and queue a 1080p render.

Run inside the editor (Tools > Execute Python Script, or from the command line):

  UnrealEditor-Cmd YourProject.uproject -run=pythonscript -script="/path/to/unreal/import_film.py"

Needs Unreal Engine 5.3 or newer with these plugins enabled: Python Editor Script Plugin, USD
Importer, Movie Render Queue. Set DWB_USD if the stage is not in ../build/unreal.
"""
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
STAGE = os.environ.get('DWB_USD', os.path.join(HERE, '..', 'build', 'unreal', 'dont_wake_the_baby.usda'))
WAV = os.path.join(HERE, '..', 'build', 'soundtrack.wav')
DEST = '/Game/DontWakeTheBaby'
FPS, LAST = 30, 1770

tools = unreal.AssetToolsHelpers.get_asset_tools()
assets = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary


def import_stage():
    """Bring geometry, skeletal animation, lights, camera and the level sequence into the project."""
    o = unreal.UsdStageImportOptions()
    for k, v in dict(import_actors=True, import_geometry=True, import_skeletal_animations=True, import_level_sequences=True, import_materials=True, import_groom_assets=False,
                     existing_actor_policy=unreal.ReplaceActorPolicy.REPLACE, existing_asset_policy=unreal.ReplaceAssetPolicy.REPLACE, prim_path_folder_structure=False).items():
        try:
            o.set_editor_property(k, v)
        except Exception as e:                       # option names move between engine versions
            unreal.log_warning(f'USD option {k}: {e}')
    t = unreal.AssetImportTask()
    t.filename, t.destination_path, t.options = os.path.abspath(STAGE), DEST, o
    t.automated = t.save = t.replace_existing = True
    tools.import_asset_tasks([t])


def find(cls):
    out = []
    for p in assets.list_assets(DEST, recursive=True):
        a = assets.load_asset(p)
        if isinstance(a, cls):
            out.append(a)
    return out


def skin_material():
    """Vertex-coloured subsurface skin: the blush, lips and lids are painted into the mesh."""
    path = f'{DEST}/M_BabySkin'
    if assets.does_asset_exist(path):
        return assets.load_asset(path)
    m = tools.create_asset('M_BabySkin', DEST, unreal.Material, unreal.MaterialFactoryNew())
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_SUBSURFACE)
    vc = mel.create_material_expression(m, unreal.MaterialExpressionVertexColor, -500, 0)
    mel.connect_material_property(vc, '', unreal.MaterialProperty.MP_BASE_COLOR)
    ro = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 200)
    ro.set_editor_property('r', .46)
    mel.connect_material_property(ro, '', unreal.MaterialProperty.MP_ROUGHNESS)
    ss = mel.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -500, 320)
    ss.set_editor_property('constant', unreal.LinearColor(.95, .32, .20, 1))
    mel.connect_material_property(ss, '', unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    op = mel.create_material_expression(m, unreal.MaterialExpressionConstant, -500, 460)
    op.set_editor_property('r', .35)
    mel.connect_material_property(op, '', unreal.MaterialProperty.MP_OPACITY)
    m.set_editor_property('used_with_skeletal_mesh', True)
    m.set_editor_property('used_with_morph_targets', True)
    mel.recompile_material(m)
    assets.save_loaded_asset(m)
    return m


def dress():
    """Swap in the skin material and add the look: Lumen bounce, warm grade, gentle vignette."""
    skin = skin_material()
    for a in unreal.EditorLevelLibrary.get_all_level_actors():
        if not any(k in a.get_actor_label() for k in ('baby_skin', 'baby_ear', 'baby_hand', 'baby_neck')):
            continue
        for c in a.get_components_by_class(unreal.MeshComponent):
            for i in range(c.get_num_materials()):
                c.set_material(i, skin)
    v = unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    v.set_actor_label('Grade')
    v.set_editor_property('unbound', True)
    s = v.get_editor_property('settings')
    for k, x in dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=10.5, vignette_intensity=.45, bloom_intensity=.35, film_grain_intensity=.12,
                     color_saturation=unreal.Vector4(1.08, 1.08, 1.08, 1), color_gain=unreal.Vector4(1.05, 1.0, .93, 1), motion_blur_amount=.5).items():
        s.set_editor_property('override_' + k, True)
        s.set_editor_property(k, x)
    v.set_editor_property('settings', s)


def sequence():
    """Trim the imported sequence to the film, cut to its camera and add the soundtrack."""
    seqs = find(unreal.LevelSequence)
    seq = max(seqs, key=lambda q: q.get_playback_end() - q.get_playback_start())
    seq.set_display_rate(unreal.FrameRate(FPS, 1))
    seq.set_playback_start(0)
    seq.set_playback_end(LAST)
    cam = next((a for a in unreal.EditorLevelLibrary.get_all_level_actors() if isinstance(a, unreal.CineCameraActor)), None)
    if cam is not None and not any(isinstance(t, unreal.MovieSceneCameraCutTrack) for t in seq.get_tracks()):
        b = seq.add_possessable(cam)
        s = seq.add_track(unreal.MovieSceneCameraCutTrack).add_section()
        s.set_range(0, LAST)
        s.set_camera_binding_id(seq.get_binding_id(b))
    if os.path.exists(WAV):
        t = unreal.AssetImportTask()
        t.filename, t.destination_path = os.path.abspath(WAV), DEST
        t.automated = t.save = t.replace_existing = True
        tools.import_asset_tasks([t])
        w = find(unreal.SoundWave)
        if w:
            s = seq.add_track(unreal.MovieSceneAudioTrack).add_section()
            s.set_sound(w[0])
            s.set_range(0, LAST)
    assets.save_loaded_asset(seq)
    return seq


def queue(seq):
    """Movie Render Queue job: 1920x1080 PNG frames plus audio."""
    level = f'{DEST}/L_Nursery'
    unreal.EditorLoadingAndSavingUtils.save_map(unreal.EditorLevelLibrary.get_editor_world(), level)
    q = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
    job = q.get_queue().allocate_new_job(unreal.MoviePipelineExecutorJob)
    job.job_name = 'dont_wake_the_baby'
    job.map = unreal.SoftObjectPath(level)
    job.sequence = unreal.SoftObjectPath(seq.get_path_name())
    cfg = job.get_configuration()
    out = cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    out.output_resolution = unreal.IntPoint(1920, 1080)
    out.output_directory = unreal.DirectoryPath(os.path.abspath(os.path.join(HERE, '..', 'out', 'unreal')))
    out.file_name_format = 'frame.{frame_number}'
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
    aa = cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
    aa.spatial_sample_count, aa.temporal_sample_count = 4, 8
    q.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)


import_stage()
dress()
queue(sequence())
unreal.log("Don't Wake the Baby: stage imported and render queued")
