import bpy,sys,json,os
out=sys.argv[sys.argv.index('--')+1]; R={}
for lib in sys.argv[sys.argv.index('--')+2:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load('/tmp/claude-0/s/952884577171/scratchpad/b3d/lib/'+lib+'.blend',link=False) as (s,d): d.objects=list(s.objects)
    R[lib]={o.name:[round(c,5) for c in o.color] for o in bpy.data.objects if tuple(o.color)!=(1.,1.,1.,1.)}; print('COLOURS',lib,len(R[lib]),list(R[lib].items())[:3])
json.dump(R,open(out,'w'))
