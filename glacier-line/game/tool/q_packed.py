import bpy,sys,os
lib,out=sys.argv[sys.argv.index('--')+1:]; os.makedirs(out,exist_ok=True)
with bpy.data.libraries.load(lib,link=False) as (s,d): d.images=list(s.images)
for i in bpy.data.images:
    if i.packed_file: p=out+'/'+i.name.replace('/','_'); open(p,'wb').write(i.packed_file.data); print('PACKED',i.name,tuple(i.size),p)
