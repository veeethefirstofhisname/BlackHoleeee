"""photographs of the cars with their new insides, path traced, several in one picture:   bl.sh -P st_cars_look.py -- out.jpg VIEW [VIEW ...] [size=800x450] [spp=40] [cols=2] [pkg=DIR]
VIEW: car:x,y,z,yaw,pitch,fov[,night][,steer=turns][,kmh=..][,rpm=..][,bare][,old=1][,with=WHO,WHO]     car: coupe jeep bus. old=1: the packed car as it was, from b3d/keep/cars. Without `bare` the outside of the car stands around it (from game/pkg or DIR)
Poses come from the program of core/test/test_cabin.cpp (`test_cabin poses CAR kmh rpm steer lamps`), so what is seen here is what the game shows"""
import sys,os; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool'); from st_lib import *; import glm,subprocess; from mathutils import Matrix,Euler
a=args(); out=a[0]; K=dict(q.split('=',1) for q in a[1:] if '=' in q and ':' not in q); V=[q for q in a[1:] if ':' in q]; W_,H_=map(int,K.get('size','800x450').split('x')); reset(); PG=K.get('pkg',PK).rstrip('/')+'/'
with bpy.data.libraries.load(ROOT+'lib/st_cars.blend',link=False) as (s,d): d.collections=list(s.collections)
with bpy.data.libraries.load(ROOT+'lib/cars.blend',link=False) as (s,d): d.materials=[m for m in s.materials if m not in bpy.data.materials]
C={c.name:c for c in bpy.data.collections}; NAME=dict(coupe='coupe_blue',jeep='jeep_body',bus='bus_body'); S=bpy.context.scene; T_=Matrix
def packed(p,name,coll,only=None):
    H,v,n,c,f=glm.read(p); me=bpy.data.meshes.new(name); me.from_pydata([],[],[]); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(len(f),dtype=np.int32)*3); mi=np.zeros(len(f),np.int32)
    for i,(m,s,k) in enumerate(H['parts']): mi[s:s+k]=i; me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
    me.polygons.foreach_set('material_index',mi); me.update(calc_edges=True); me.shade_smooth(); me.normals_split_custom_set_from_vertices(n); o=bpy.data.objects.new(name,me); coll.objects.link(o); return o
def poses(car,kmh,rpm,steer,lamps):
    r=subprocess.run([os.environ.get('GL_BUILD','/tmp/claude-0/s/952884577171/scratchpad/work/cars/build')+'/test_cabin','poses',NAME[car],str(kmh),str(rpm),str(steer),str(int(lamps))],capture_output=True,text=True); L=[l.split() for l in r.stdout.splitlines()]; assert L,(r.stderr[-300:],'compile test_cabin first'); return [(l[0].split('/')[-1],np.array(l[1:],float).reshape(3,4)) for l in L]
sky=None; tiles=[]; tmp=out+'.part.png'; s=cycles(W_,H_,int(K.get('spp','40')),threads=int(os.environ.get('T','2')),bounces=(5,3,4,4,8)); cars={}
for i,v in enumerate(V):
    car,_,r=v.partition(':'); r=r.split(','); eye=[float(x) for x in r[:3]]; yaw,pitch,fov=map(float,r[3:6]); o=dict(x.split('=',1) if '=' in x else (x,'1') for x in r[6:]); night='night' in o
    for x in list(S.collection.objects): bpy.data.objects.remove(x,do_unlink=True) if x.name.startswith(('i_','car_o_','cam','lamp_','who_')) else None
    if o.get('old'): PGo='/tmp/claude-0/s/952884577171/scratchpad/b3d/keep/cars/'
    if 'bare' not in o:
        for x in('','_glass'):
            if (car,x,'old' in o) not in cars: k=bpy.data.collections.new('pk_%s%s%d'%(car,x,'old' in o)); q=(PGo if 'old' in o else PG)+NAME[car]+x+'.glm'; packed(q if os.path.exists(q) else PK+NAME[car]+x+'.glm',car+x,k); cars[car,x,'old' in o]=k
            q=bpy.data.objects.new('car_o_'+x,None); q.instance_type='COLLECTION'; q.instance_collection=cars[car,x,'old' in o]; S.collection.objects.link(q)
    for n,M in [] if 'old' in o else poses(car,o.get('kmh',0),o.get('rpm',0),o.get('steer',0),night):
        if n not in C: print('not in the library',n); continue
        q=bpy.data.objects.new('i_'+n,None); q.instance_type='COLLECTION'; q.instance_collection=C[n]; q.matrix_world=Matrix([*M.tolist(),[0,0,0,1]]); S.collection.objects.link(q)
    for w in [x for x in o.get('who','').split('+') if x]:                                      # frozen people: name@x@y@z
        n,x,y,z=w.split('@'); k=bpy.data.collections.get('p_'+n) or bpy.data.collections.new('p_'+n); not k.objects and packed(PK+'people/'+n+'.glm',n,k); q=bpy.data.objects.new('who_'+n,None); q.instance_type='COLLECTION'; q.instance_collection=k; q.location=(float(x),float(y),float(z)); S.collection.objects.link(q)
    if night: w=bpy.data.worlds.new('dark'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.25,.35,.6,1); w.node_tree.nodes['Background'].inputs[1].default_value=.0010
    else: world(az=float(o.get('sun','235')),strength=1.,res='1k'); s.world.cycles.sample_map_resolution=1024
    e=float(o.get('ev','6.2' if night else '1.0')); s.view_settings.exposure=e; y,p=math.radians(yaw),math.radians(pitch); f=np.array([math.sin(y)*math.cos(p),math.cos(y)*math.cos(p),math.sin(p)]); camera(eye,(np.array(eye)+f).tolist(),fov=fov,clip=(.02,3000),name='cam%d'%i); render(tmp,fmt='PNG'); im=bpy.data.images.load(tmp,check_existing=False); px=np.zeros(W_*H_*4,np.float32); im.pixels.foreach_get(px); tiles.append(px.reshape(H_,W_,4)[::-1]); bpy.data.images.remove(im)
import cv2; n=int(K.get('cols','2')); rows=[np.concatenate(tiles[i:i+n]+[np.zeros_like(tiles[0])]*(n-len(tiles[i:i+n])),1) for i in range(0,len(tiles),n)]; I=np.concatenate(rows,0); I=(np.clip(I[:,:,:3],0,1)*255).astype(np.uint8)[:,:,::-1]
if I.shape[1]>1600: I=cv2.resize(I,(1600,int(I.shape[0]*1600/I.shape[1])),interpolation=cv2.INTER_AREA)
cv2.imwrite(out,I,[cv2.IMWRITE_JPEG_QUALITY,90]); os.remove(tmp); print('LOOK',out,len(tiles))
