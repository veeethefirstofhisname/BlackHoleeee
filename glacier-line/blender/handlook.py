"""the hands of a person as bare shape, seen from several sides: grey = outside of the skin, red = its inside (there something is turned inside out)
args: names... [folder=lib/pp out=out/hands n=150 cloth=0]"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def hands(o):
    """the two pieces of skin that are hands: [(+1 left | -1 right, vertex mask)], cut off behind the wrist when the arm is bare"""
    me=o.data; V=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',V); V=V.reshape(-1,3); U=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',U); U=U.reshape(-1,2); L=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',L); E=np.empty(len(me.edges)*2,np.int32); me.edges.foreach_get('vertices',E); E=E.reshape(-1,2); return V,U,L,E
def faces(o):
    me=o.data; ls=np.empty(len(me.polygons),np.int32); lt=np.empty(len(me.polygons),np.int32); me.polygons.foreach_get('loop_start',ls); me.polygons.foreach_get('loop_total',lt); return ls,lt
if __name__=='__main__':
    kv=dict(x.split('=') for x in args() if '=' in x); N=int(kv.get('n',150))
    for w in [x for x in args() if '=' not in x]:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        with bpy.data.libraries.load(ROOT+kv.get('folder','lib/pp')+f'/{w}.blend',link=False) as (s,d): d.objects=[o for o in s.objects if o.endswith('_skin_f')]
        o=d.objects[0]; V,U,L,E=hands(o); ls,lt=faces(o); n=len(V); k,l=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),(n,n)),False); rows=[]
        # the tips of the fingers lie farthest from the body in the skin picture's hand pieces: a hand is every piece that holds the nail of the thumb
        P=[L[a:a+b].tolist() for a,b in zip(ls,lt)]; f0=L[ls]
        for i in range(k):
            m=l==i
            if m.sum()<5000 or m.sum()>16000: continue
            c=V[m].mean(0); q=[p for p,a in zip(P,f0) if m[a]]
            if len({x for p in q for x in p})<3000: continue
            mi=np.empty(len(o.data.polygons),np.int32); o.data.polygons.foreach_get('material_index',mi)
            if (mi[m[f0]]==1).mean()>.2: continue
            t=BVHTree.FromPolygons(V.tolist(),q); out=[]
            # only the last 21 cm of a bare arm
            y=V[m]; tip=y[np.argmin(y[:,1]*.8+y[:,2]*.2)]; c=y[np.linalg.norm(y-tip,axis=1)<.2].mean(0); h=.105; bad=0; tot=0
            for az,el in((20,35),(-20,35),(90,15),(-90,15),(0,85),(0,-60)):
                az_,el_=math.radians(az),math.radians(el); f=np.array([math.sin(az_)*math.cos(el_),-math.cos(az_)*math.cos(el_),math.sin(el_)]); X=np.cross([0,0,1.],f); X/=np.linalg.norm(X); Y=np.cross(f,X); im=np.full((N,N,3),255,np.uint8)
                for j in range(N):
                    for g in range(N):
                        p=c+X*((g/(N-1)-.5)*2*h)+Y*((.5-j/(N-1))*2*h); r=t.ray_cast(Vector(p+f*.5),Vector(-f),1.)
                        if r[0] is None: continue
                        s=float(np.dot(np.array(r[1]),f)); tot+=1; bad+=s<0; v=int(70+170*abs(s)); im[j,g]=(v,v,v) if s>0 else (v//3,v//3,230)
                out.append(im)
            rows.append(np.hstack(out)); print('HAND',w,'left' if c[0]>0 else 'right','points',int(m.sum()),'inside seen',bad,'of',tot,flush=True)
        if rows: np.save(ROOT+f'out/hand_{w}.npy',np.vstack(rows))
