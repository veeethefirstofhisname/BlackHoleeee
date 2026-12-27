"""many close views in one go: blender -b -P v_cycles2.py -- cams.json   {lib,cols,W,H,cams:[[out,ex,ey,ez,yaw,pitch,fov],...]}"""
import bpy,sys,math,json
J=json.load(open(sys.argv[sys.argv.index('--')+1])); B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; cols=J['cols']
with bpy.data.libraries.load(B+'lib/'+J['lib']+'.blend',link=False) as (f,t): t.collections=[c for c in f.collections if c in cols.split(',')] if cols!='*' else list(f.collections)
for c in t.collections:
    if c.name not in s.collection.children: s.collection.children.link(c)
for o in s.objects: o.hide_render=False
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera=cam; cam.data.sensor_fit='HORIZONTAL'; cam.data.clip_start=.01; cam.data.clip_end=6000
s.render.engine='CYCLES'; c=s.cycles; c.device='CPU'; c.samples=1; c.use_adaptive_sampling=False; c.use_denoising=False; c.max_bounces=0; c.filter_width=.01; c.pixel_filter_type='BOX'; s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=J['W'],J['H'],100; s.world=bpy.data.worlds.new('w'); s.render.use_persistent_data=True
v=s.view_layers[0]; v.use_pass_normal=v.use_pass_position=v.use_pass_diffuse_color=v.use_pass_glossy_color=True; s.render.image_settings.media_type='MULTI_LAYER_IMAGE'; s.render.image_settings.file_format='OPEN_EXR_MULTILAYER'; s.render.image_settings.color_depth='32'
for out,ex,ey,ez,yaw,pit,fov in J['cams']: cam.data.angle=math.radians(fov); cam.location=(ex,ey,ez); cam.rotation_euler=(math.radians(90+pit),0,math.radians(-yaw)); s.render.filepath=out; bpy.ops.render.render(write_still=True)
print('CYCLES',len(J['cams']))
