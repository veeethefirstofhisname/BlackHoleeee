"""Unreal Editor script: import the film's USD stage, build a sequence and start a 1080p render.

Run it inside the editor (Tools > Execute Python Script), or let the editor open and run it:

  UnrealEditor YourProject.uproject -ExecutePythonScript="/path/to/unreal/import_film.py"

Do not use the pythonscript commandlet: it exits before Movie Render Queue has rendered anything.

Needs Unreal Engine 5.3 or newer with these plugins enabled: Python Editor Script Plugin, USD
Importer, Movie Render Queue. Add Groom to bring in the hair. Set DWB_USD if the stage is not in
../build/unreal, and DWB_NO_RENDER=1 to stop after the import.
"""
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
STAGE = os.path.abspath(os.environ.get('DWB_USD', os.path.join(HERE, '..', 'build', 'unreal', 'dont_wake_the_baby.usda')))
WAV = os.path.abspath(os.path.join(HERE, '..', 'build', 'soundtrack.wav'))
FRAMES = os.path.abspath(os.path.join(HERE, '..', 'out', 'unreal'))
DEST = '/Game/DontWakeTheBaby'
LEVEL = f'{DEST}/L_Nursery'
FPS, LAST = 30, 1770

tools = unreal.AssetToolsHelpers.get_asset_tools()
assets = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
mel = unreal.MaterialEditingLibrary


def put(obj, **values):
    """Set editor properties; a name that this engine version lacks is reported, not fatal."""
    for k, v in values.items():
        try:
            obj.set_editor_property(k, v)
        except Exception as e:
            unreal.log_warning(f'{type(obj).__name__}.{k}: {e}')


def import_file(path, options=None):
    t = unreal.AssetImportTask()
    put(t, filename=path, destination_path=DEST, automated=True, save=True, replace_existing=True)
    if options is not None:
        put(t, options=options)
    tools.import_asset_tasks([t])


def find(cls, word=''):
    """Imported assets of a class, optionally with a word in the name."""
    hits = (assets.load_asset(p) for p in assets.list_assets(DEST, recursive=True) if word in p)
    return [a for a in hits if isinstance(a, cls)]


def new_level():
    """Work in a level of our own. The editor asks about unsaved changes first; Cancel stops the script."""
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages_with_dialog(True, True):
        raise SystemExit('Cancelled: nothing was imported.')
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not (levels.load_level(LEVEL) if assets.does_asset_exist(LEVEL) else levels.new_level(LEVEL)):
        raise RuntimeError(f'Could not open {LEVEL}')


def import_stage():
    """Bring geometry, skeletal animation, lights, camera and the level sequence into the project."""
    if not os.path.exists(STAGE):
        raise FileNotFoundError(f'{STAGE} is missing. Run: python unreal/export_usd.py')
    # these options belong to the classic USD importer; keep newer engines from routing around it
    for flag in ('Interchange.FeatureFlags.Import.USD', 'Interchange.FeatureFlags.Import.USD.ToLevel'):
        unreal.SystemLibrary.execute_console_command(None, f'{flag} 0')
    o = unreal.UsdStageImportOptions()
    put(o, import_actors=True, import_geometry=True, import_skeletal_animations=True, import_level_sequences=True, import_materials=True, import_groom_assets=hasattr(unreal, 'GroomAsset'),
        existing_actor_policy=unreal.ReplaceActorPolicy.REPLACE, existing_asset_policy=unreal.ReplaceAssetPolicy.REPLACE, prim_path_folder_structure=False)
    import_file(STAGE, o)
    if not find(unreal.LevelSequence):
        raise RuntimeError(f'The import made no level sequence. Try File > Import Into Level on {STAGE}, then run this again with DWB_SKIP_IMPORT=1.')


def skin_material():
    """Subsurface skin over the imported palette texture that carries the painted blush, lips and lids."""
    path = f'{DEST}/M_BabySkin'
    if assets.does_asset_exist(path):
        return assets.load_asset(path)
    tex = find(unreal.Texture2D, 'ue_skin')
    if not tex:
        unreal.log_warning('Skin palette texture not found; keeping the imported skin material.')
        return None
    m = tools.create_asset('M_BabySkin', DEST, unreal.Material, unreal.MaterialFactoryNew())
    put(m, shading_model=unreal.MaterialShadingModel.MSM_SUBSURFACE)

    def wire(kind, y, prop, output='', **values):
        e = mel.create_material_expression(m, kind, -500, y)
        put(e, **values)
        mel.connect_material_property(e, output, prop)
    wire(unreal.MaterialExpressionTextureSample, 0, unreal.MaterialProperty.MP_BASE_COLOR, 'RGB', texture=tex[0])
    wire(unreal.MaterialExpressionConstant, 260, unreal.MaterialProperty.MP_ROUGHNESS, r=.46)
    wire(unreal.MaterialExpressionConstant3Vector, 360, unreal.MaterialProperty.MP_SUBSURFACE_COLOR, constant=unreal.LinearColor(.95, .32, .20, 1))
    wire(unreal.MaterialExpressionConstant, 500, unreal.MaterialProperty.MP_OPACITY, r=.35)
    put(m, used_with_skeletal_mesh=True, used_with_morph_targets=True)
    mel.recompile_material(m)
    assets.save_loaded_asset(m)
    return m


def dress():
    """Swap in the skin material and add the look: warm grade, gentle vignette, no auto exposure."""
    skin = skin_material()
    if skin is not None:
        for a in actors.get_all_level_actors():
            for c in a.get_components_by_class(unreal.MeshComponent):
                for i in range(c.get_num_materials()):
                    now = c.get_material(i)
                    if now is not None and 'baby_skin' in now.get_name():
                        c.set_material(i, skin)
    v = next((a for a in actors.get_all_level_actors() if a.get_actor_label() == 'Grade'), None)
    if v is None:
        v = actors.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
        v.set_actor_label('Grade')
    s = v.get_editor_property('settings')
    look = dict(auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, auto_exposure_bias=10.5, vignette_intensity=.45, bloom_intensity=.35, film_grain_intensity=.12,
                color_saturation=unreal.Vector4(1.08, 1.08, 1.08, 1), color_gain=unreal.Vector4(1.05, 1.0, .93, 1), motion_blur_amount=.5)
    put(s, **{'override_' + k: True for k in look})
    put(s, **look)
    put(v, unbound=True, settings=s)


def sequence():
    """Trim the imported sequence to the film, cut to its camera and add the soundtrack."""
    seq = max(find(unreal.LevelSequence), key=lambda q: q.get_playback_end() - q.get_playback_start())
    seq.set_display_rate(unreal.FrameRate(FPS, 1))
    seq.set_playback_start(0)
    seq.set_playback_end(LAST)
    tracks = seq.get_tracks()
    cam = next((a for a in actors.get_all_level_actors() if isinstance(a, unreal.CineCameraActor)), None)
    if cam is None:
        unreal.log_warning('No cine camera in the level: add a Camera Cuts track by hand.')
    elif not any(isinstance(t, unreal.MovieSceneCameraCutTrack) for t in tracks):
        # the importer has normally bound the camera already; a second binding would leave it unanimated
        bound = next((b for b in seq.get_bindings() if cam.get_actor_label() in (str(b.get_display_name()), b.get_name())), None) or seq.add_possessable(cam)
        s = seq.add_track(unreal.MovieSceneCameraCutTrack).add_section()
        s.set_range(0, LAST)
        s.set_camera_binding_id(seq.get_binding_id(bound))
    if os.path.exists(WAV) and not any(isinstance(t, unreal.MovieSceneAudioTrack) for t in tracks):
        import_file(WAV)
        wav = find(unreal.SoundWave)
        if wav:
            s = seq.add_track(unreal.MovieSceneAudioTrack).add_section()
            s.set_sound(wav[0])
            s.set_range(0, LAST)
    assets.save_loaded_asset(seq)
    return seq


def render(seq):
    """Movie Render Queue job: 1920x1080 PNG frames plus the soundtrack as a WAV."""
    sub = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
    job = sub.get_queue().allocate_new_job(unreal.MoviePipelineExecutorJob)
    put(job, job_name='dont_wake_the_baby', map=unreal.SoftObjectPath(LEVEL), sequence=unreal.SoftObjectPath(seq.get_path_name()))
    cfg = job.get_configuration()
    put(cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting), output_resolution=unreal.IntPoint(1920, 1080), output_directory=unreal.DirectoryPath(FRAMES), file_name_format='frame.{frame_number}')
    put(cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting), spatial_sample_count=4, temporal_sample_count=8)
    for kind in ('MoviePipelineDeferredPassBase', 'MoviePipelineImageSequenceOutput_PNG', 'MoviePipelineWaveOutput'):
        cfg.find_or_add_setting_by_class(getattr(unreal, kind))
    sub.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)


def main():
    new_level()
    if not os.environ.get('DWB_SKIP_IMPORT'):
        import_stage()
    dress()
    seq = sequence()
    unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()      # the render refuses unsaved maps
    if os.environ.get('DWB_NO_RENDER'):
        unreal.log("Don't Wake the Baby: imported. Open the level sequence to play it.")
        return
    render(seq)
    unreal.log(f"Don't Wake the Baby: rendering to {FRAMES}")


main()
