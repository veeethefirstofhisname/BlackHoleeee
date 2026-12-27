"""in Blender: the same view as the test viewer, direction of every surface (with grain and dents), its colour and place, one exact ray for every pixel
blender -b -t 2 --disable-autoexec -P v_cycles.py -- out.exr lib "collection,collection" eye(3) yaw pitch fov W H"""
import bpy,sys,math,mathutils as mu
a=sys.argv[sys.argv.index('--')+1:]; out,lib,cols=a[:3]; ex,ey,ez,yaw,pit,fov=map(float,a[3:9]); W,H=int(a[9]),int(a[10]); B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene
with bpy.data.libraries.load(B+'lib/'+lib+'.blend',link=False) as (f,t): t.collections=[c for c in f.collections if c in cols.split(',')] if cols!='*' else list(f.collections)
for c in t.collections: 
    if c.name not in s.collection.children: s.collection.children.link(c)
for o in s.objects: o.hide_render=False
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera=cam; cam.data.angle=math.radians(fov); cam.data.sensor_fit='HORIZONTAL'; cam.data.clip_start=.05; cam.data.clip_end=6000; cam.location=(ex,ey,ez); cam.rotation_euler=(math.radians(90+pit),0,math.radians(-yaw))
s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=1; c.use_adaptive_sampling=False; c.use_denoising=False; c.max_bounces=0; c.filter_width=.01; c.pixel_filter_type='BOX'; s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=W,H,100; s.world=bpy.data.worlds.new('w')
v=s.view_layers[0]; v.use_pass_normal=v.use_pass_position=v.use_pass_diffuse_color=v.use_pass_glossy_color=True; s.render.image_settings.media_type='MULTI_LAYER_IMAGE'; s.render.image_settings.file_format='OPEN_EXR_MULTILAYER'; s.render.image_settings.color_depth='32'; s.render.filepath=out; bpy.ops.render.render(write_still=True); print('CYCLES',out)
