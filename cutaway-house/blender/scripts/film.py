# render frames as EXR with motion vectors: -- outdir samples f f f  (or a-b)
import bpy,sys,time,os
a=sys.argv[sys.argv.index('--')+1:]; S=bpy.context.scene; R=S.render; R.resolution_x,R.resolution_y=1280,720; c=S.cycles; c.samples=int(a[1]); c.diffuse_bounces=2; c.adaptive_threshold=.1
L=bpy.context.view_layer; L.use_pass_vector=True; L.use_pass_z=True; R.image_settings.file_format='OPEN_EXR_MULTILAYER'; R.image_settings.color_depth='16'; R.image_settings.exr_codec='ZIP'
fr=[]
for x in a[2:]: p=[int(q) for q in x.split('-')]; fr+=range(p[0],p[-1]+1)
for f in fr:
    out=f'{a[0]}/{f:04d}.exr'
    if os.path.exists(out): continue
    t=time.time(); S.frame_set(f); R.filepath=out[:-4]+'.tmp.exr'; bpy.ops.render.render(write_still=True); os.rename(R.filepath,out); print('FRAME',f,round(time.time()-t,1),flush=True)
