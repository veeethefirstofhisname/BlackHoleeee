"""cars, the bus and people on foot in the village: parked ones, and moving ones for motion.py"""
from scene import *; from train import inst,person; from mathutils import Matrix,Vector
import json,roads
_C={}; _H={}
def info(n): _H.setdefault('i',json.load(open(ROOT+'geo/cars.json'))); return _H['i']['coupe' if n.startswith('coupe') else n.split('_')[0]]
def cars(n):
    if n not in _C: _C[n]=load_coll('cars',(n,))[n]
    return _C[n]
def home():
    if 'h' not in _H: _H['h']=bpy.data.collections.new('traffic'); bpy.context.scene.collection.children.link(_H['h'])
    return _H['h']
def bust(n):
    """somebody behind a car door: only what can be seen above it"""
    k='bust_'+n
    if k not in _C:
        P=person(n,False); B=bpy.data.collections.new(k)
        for o in P.objects:
            if o.type!='MESH': B.objects.link(o.copy()); continue
            me=o.data.copy(); v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); import bmesh; bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm,geom=[q for q in bm.verts if q.co.z<.52],context='VERTS'); bm.to_mesh(me); bm.free(); q=o.copy(); q.data=me; B.objects.link(q)
        _C[k]=B
    return _C[k]
def seated(c,name,H,root,x,y,z,lean):
    """on the seat, leaning back by some degrees; the hips (half a metre above the floor) stay where they are"""
    a=math.radians(lean); o=inst(c,name,H,root,(x,y+.5*math.sin(a),z+.5*(1-math.cos(a))),math.pi); o.rotation_euler=(-a,0,math.pi); return o
SEATS_=dict(bus=[('p09',0),('p12',2),('p04',5),('p01',7),('p16',12),('p08',13),('p14',15)])
def crew(n,root,I,near=False,driver='driver',guests=()):
    H=home(); x,y,z=I['driver']
    if n=='bus_body':
        inst(person(driver,near),'driver',H,root,(x,y,z),math.pi)
        for p,k in SEATS_['bus']: x,y=I['seats'][k]; inst(person(p,False),'guest',H,root,(x,y,I['floor']),math.pi)
    else:
        seated(bust(driver),'driver',H,root,x,y,z,I.get('lean',0.))
        for p,k in guests: x,y=I['seats'][k]; seated(bust(p),'guest',H,root,x,y,z,I.get('lean',0.))
def wheels(n): return cars({'bus_body':'bus_wheel','jeep_body':'jeep_wheel'}.get(n,'coupe_wheel'))
def axles(I): return [(sg*x,y,r,st,sg) for y,x,r,st in I['axles'] for sg in(-1,1)]
def turned_wheel(x,y,r,sg,steer,roll): return Matrix.Translation((x,y,r))@Matrix.Rotation(steer,4,'Z')@Matrix.Rotation(-roll,4,'X')@(Matrix.Rotation(math.pi,4,'Z') if sg<0 else Matrix.Identity(4))
def park(n,x,y,t):
    """standing car on the slope of the ground: x, y, turn in degrees (0 looks to +Y)"""
    I=info(n); H=home(); a=math.radians(t); f=np.array([-math.sin(a),math.cos(a)]); s_=np.array([math.cos(a),math.sin(a)]); W=[]
    for wx,wy,r,st,sg in axles(I): p=np.array([x,y])+s_*wx+f*wy; W.append([*p,float(roads.gz(p[0],p[1]))])
    W=np.array(W); c=W.mean(0); u=np.linalg.svd(W-c)[2][2]; u*=np.sign(u[2]); fy=np.array([*f,0.]); fy-=u*(fy@u); fy/=np.linalg.norm(fy); X=np.cross(fy,u); my=sum(q[1] for q in axles(I))/4; M=np.eye(4); M[:3,0],M[:3,1],M[:3,2]=X,fy,u; M[:3,3]=c-fy*my; R=bpy.data.objects.new('parked_'+n,None); H.objects.link(R); R.matrix_world=Matrix(M.tolist()); inst(cars(n),'parked',H,R)
    for wx,wy,r,st,sg in axles(I): w=inst(wheels(n),'wheel',H,R); w.matrix_local=turned_wheel(wx,wy,r,sg,.12*st,.7*sg+wy)
class Drive:
    """a vehicle under way: way, start distance, speed in metres per second (number or list of (second, distance))"""
    def __init__(s,n,way,d0,v,fps=25.,near=False,driver='driver',guests=(),seed=1):
        s.n,s.way,s.I,s.fps=n,way,info(n),fps; s.d=v if callable(v) else (lambda f:d0+v*f/fps) if np.isscalar(v) else (lambda f,T=np.array(v,float):d0+_smooth(T,f/fps)); H=home(); s.root=bpy.data.objects.new('drive_'+n,None); H.objects.link(s.root); inst(cars(n),'body',H,s.root); crew(n,s.root,s.I,near,driver,guests); g=np.random.default_rng(seed); s.w=[(g.uniform(.5,2.6),g.uniform(0,6.28)) for _ in range(4)]; s.W=[(inst(wheels(n),'wheel',H),q) for q in axles(s.I)]
    def frame(s,f):
        fa,ra=s.I['axles'][0][0],s.I['axles'][1][0]; t=f/s.fps; k=.0022 if s.n=='bus_body' else .0016; roll=k*sum(math.sin(w*4*t+p) for w,p in s.w[:2])*1.6; M,st=s.way.stand(float(s.d(f)),fa,ra); pit=k*.6*sum(math.sin(w*4.6*t+p) for w,p in s.w[2:]); return Matrix(M.tolist()),st,roll,pit
    def add(s,MOV):
        def body(f): M,_,ro,pi_=s.frame(f); z=.35; return M@Matrix.Translation((0,0,z))@Matrix.Rotation(ro,4,'Y')@Matrix.Rotation(pi_,4,'X')@Matrix.Translation((0,0,-z))
        h=s.I['size']; MOV.append((s.root,body,(h[0],h[1],0.,h[2])))
        for o,(x,y,r,st,sg) in s.W: MOV.append((o,lambda f,q=(x,y,r,st,sg):(lambda F:F[0]@turned_wheel(q[0],q[1],q[2],q[4],F[1]*q[3],float(s.d(f))/q[2]))(s.frame(f)),None))
def _smooth(T,t):
    from scipy.interpolate import PchipInterpolator; return float(PchipInterpolator(T[:,0],T[:,1],extrapolate=True)(t))
class Stroll:
    """somebody walking: their own step length decides how fast the feet go"""
    def __init__(s,n,way,d0,pace=1.,fps=25.,tag='',back=False):
        from puppet import Walker; s.W=Walker(n,home(),tag); s.way=way; s.v=s.W.S/1.06*pace; s.d0=d0; s.fps=fps
    def dist(s,f): return s.d0+s.v*f/s.fps
    def place(s,f):
        d=s.dist(f); p=s.way.at(d); h=(s.way.at(d+.35)-s.way.at(d-.35))[:2]; a=math.atan2(h[0],-h[1]); return Matrix.Translation(tuple(p+[0,0,.008]))@Matrix.Rotation(a,4,'Z')
    def add(s,MOV,UPD): MOV.append((s.W.root,s.place,(.50,.50,0.,1.95))); UPD.append(lambda f:s.W.pose(s.dist(f)))
