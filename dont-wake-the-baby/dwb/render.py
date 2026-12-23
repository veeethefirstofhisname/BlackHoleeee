"""Render settings shared by previews and the final film."""
import os
import time

import bpy


def setup(res=(1920, 1080), spp=8, denoise='FAST', exr=False, motion_blur=False, seed=0, threads=0):
    sc = bpy.context.scene
    r = sc.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = 100
    r.fps = 30
    r.use_persistent_data = True
    if threads:
        r.threads_mode = 'FIXED'
        r.threads = threads
    c = sc.cycles
    c.device = 'CPU'
    c.samples = spp
    c.use_adaptive_sampling = False
    c.max_bounces = 6
    c.diffuse_bounces = 1
    c.glossy_bounces = 2
    c.transmission_bounces = 3
    c.transparent_max_bounces = 10
    c.volume_bounces = 0
    c.caustics_reflective = c.caustics_refractive = False
    c.sample_clamp_indirect = 3.
    c.sample_clamp_direct = 30.
    c.blur_glossy = 1.
    c.use_fast_gi = True
    c.fast_gi_method = 'REPLACE'
    c.ao_bounces_render = c.ao_bounces = 1
    c.use_light_tree = False       # one sun and three soft boxes: uniform picks are faster
    for m in bpy.data.materials:   # small glowing props are seen, not sampled
        m.cycles.emission_sampling = 'NONE'
    c.light_sampling_threshold = .01
    c.use_denoising = bool(denoise)
    if denoise:
        c.denoiser = 'OPENIMAGEDENOISE'
        c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        c.denoising_prefilter = 'FAST' if denoise != 'HIGH' else 'ACCURATE'
        c.denoising_quality = denoise
    c.seed = seed
    r.use_motion_blur = motion_blur
    r.motion_blur_shutter = .5
    r.film_transparent = False
    s = r.image_settings
    if exr:
        s.file_format = 'OPEN_EXR'
        s.color_mode = 'RGB'
        s.color_depth = '16'
        s.exr_codec = 'DWAA'
    else:
        s.file_format = 'PNG'
        s.color_mode = 'RGB'
        s.color_depth = '8'
        s.compression = 15
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Punchy'
    sc.view_settings.exposure = 0


# exposure in stops per shot: faces in direct sun are printed down, shaded action is printed up
EXPOSURE = {'06': .30, '09': .10, '11': -.35, '14': .15, '15': .10, '16': -1.05, '18': -.15, '19': -.25, '22': -.35, '23': -.05, '25': -.40}


def still(path, frame=None):
    from . import timeline
    sc = bpy.context.scene
    if frame is not None:
        sc.view_settings.exposure = EXPOSURE.get(timeline.shot_at(frame).name[:2], 0.)
    if frame is not None:
        i = int(frame // 1)
        sc.frame_set(i, subframe=frame - i)
    sc.render.filepath = os.path.abspath(path)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'RENDER {os.path.basename(path)} {time.time() - t:.1f}s', flush=True)


def camera(loc, target, lens=35, fstop=None, focus=None, name='Cam', roll=0):
    from math import radians
    from mathutils import Matrix, Vector
    sc = bpy.context.scene
    cd = bpy.data.cameras.new(name)
    o = bpy.data.objects.new(name, cd)
    sc.collection.objects.link(o)
    d = Vector(target) - Vector(loc)
    o.matrix_world = Matrix.Translation(loc) @ d.to_track_quat('-Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(radians(roll), 4, 'Z')
    cd.lens = lens
    cd.clip_start = .02
    cd.clip_end = 500
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = focus or d.length
    sc.camera = o
    return o
