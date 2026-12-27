"""a photograph of the models of a library, path traced, straight from the .blend (before they are packed):
bl.sh -P st_look.py -- NAME out.jpg MODELS eye=x,y,z at=x,y,z [fov=50] [sky=1] [sun=200] [ev=0] [size=960x540] [spp=48] [lamp=x,y,z,red,green,blue,lumen,size ...] [lamps] [about=x,y,z]
MODELS: model[:x,y,z[,yaw]] joined by +  or  placed = everything where st_NAME.npz puts it, seen from the point `about` of the valley (eye and at are then measured from there too); lamps = also the lamps of st_NAME.json
sky=0: dark, only lamps. A room with one lamp of 800 lumen needs about ev=6.5, a bright hall 5, the hand lamp in a tunnel 5, daylight ev=0 (the camera of the game adapts by itself). Other libraries: lib=NAME2 lib=game loads their models as well"""
import sys; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool'); from st_lib import *; from mathutils import Matrix,Euler
a=args(); name,out,what=a[:3]; K=dict(q.split('=',1) for q in a[3:] if '=' in q and not q.startswith(('lamp=','lib='))); F=lambda k,d:[float(x) for x in K.get(k,d).split(',')]; reset(); W,H_=map(int,K.get('size','960x540').split('x')); about=np.array(F('about','0,0,0')); lamps=[[float(x) for x in q[5:].split(',')] for q in a[3:] if q.startswith('lamp=')]
for l in ['st_'+name]+[q[4:] if q[4:] in('game','houses','props','table','village','coach','loco','cars') else 'st_'+q[4:] for q in a[3:] if q.startswith('lib=')]:
    with bpy.data.libraries.load(ROOT+'lib/%s.blend'%l,link=False) as (s,d): d.collections=[c for c in s.collections if c not in bpy.data.collections]
C={c.name:c for c in bpy.data.collections}
def show(n,M):
    o=bpy.data.objects.new(n,None); o.instance_type='COLLECTION'; o.instance_collection=C[n]; o.matrix_world=Matrix([*np.asarray(M,float).tolist(),[0,0,0,1]]); bpy.context.scene.collection.objects.link(o)
if what=='placed':
    q=np.load(PL+'st_%s.npz'%name)
    for k in q.files:
        n=k.split('__')[-1]
        if n.endswith('_glass') or n not in C: continue
        for M in q[k].reshape(-1,3,4).astype(float): M[:,3]-=about; show(n,M)
    if 'lamps' in a: lamps+=[[*(np.array(r[:3])-about),*r[6:9],r[9],r[13],*r[3:6],r[11],r[12]] for r in json.load(open(PL+'st_%s.json'%name))['lamps'] if math.dist(r[:3],about)<60]
else:
    for w in what.split('+'): n,_,p=w.partition(':'); p=[float(x) for x in p.split(',')] if p else [0,0,0]; show(n,at(*p[:3],p[3] if len(p)>3 else 0.))
from mathutils import Vector
for l in lamps:                                                                       # one unit of light is worth 1000 cd/m2, as in the game. x y z, colour, lumen, size [, direction, cone (inner, outer) in radians]
    spot=len(l)>8 and l[12]>0; L=bpy.data.lights.new('l','SPOT' if spot else 'POINT'); L.energy=l[6]/1000.*(2./(1.-math.cos(min(l[12],1.55))) if spot else 1.); L.color=l[3:6]; L.shadow_soft_size=max(l[7],.01); o=bpy.data.objects.new('l',L); o.location=l[:3]; bpy.context.scene.collection.objects.link(o)
    if spot: o.rotation_euler=Vector(l[8:11]).to_track_quat('-Z','Y').to_euler(); L.spot_size=min(2*l[12],3.1); L.spot_blend=min(max(1-l[11]/l[12],.05),1.)
s=cycles(W,H_,int(K.get('spp','48')),threads=int(os.environ.get('T','2')),bounces=(6,4,4,8,16)); sky=float(K.get('sky','1'))
if sky>0: world(az=float(K.get('sun','200')),strength=sky,res='1k'); s.world.cycles.sample_map_resolution=1024
else: w=bpy.data.worlds.new('dark'); s.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=0.
s.view_settings.exposure=float(K.get('ev','0')); camera(F('eye','4,-6,2'),F('at','0,0,1'),fov=float(K.get('fov','50')),clip=(.02,3000)); render(out)
