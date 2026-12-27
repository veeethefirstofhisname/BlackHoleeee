"""trains, cars and people for the pictures of the game world (used by shot.py inside Blender). Keys of the job:
train    {"x":front buffer in metres of the railway,"coaches":4,"way":1 (engine ahead downhill) or -1 (uphill),"people":true,"near":26,"faces":6 (only so many different people beyond "near", 0 = all)}
cars     [{"n":"coupe_silver","way":"gorge","s":metres,"back":false,"driver":"driver","guests":[["p05",0]],"steer":0.0,"side":1.45}, ...]
walkers  [{"n":name from lib/walk,"at":[x,y],"turn":degrees (0 looks to +y),"d":metres walked so far}, ...]"""
import sys,importlib.util,json,math; import numpy as np,bpy; from mathutils import Matrix,Vector
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; V=B+'game/valley/'; PK=B+'game/pkg/'; T_='/home/user/BlackHoleeee/glacier-line/game/tool/'
if 'roads' not in sys.modules:                                                      # the film's roads.py, not the tool of the same name
    q=importlib.util.spec_from_file_location('roads',B+'py/roads.py'); m=importlib.util.module_from_spec(q); sys.modules['roads']=m; q.loader.exec_module(m)
import glm,train as TR,traffic as TF
class Way:
    """points one metre apart from the files the game uses (game/data/*.line)"""
    def __init__(s,name): d=open(T_+'../data/%s.line'%name,'rb').read(); n=int(np.frombuffer(d,'<u4',1,4)[0]); s.x0,s.st=np.frombuffer(d,'<f8',2,8); s.P=np.frombuffer(d,'<f8',n*3,24).reshape(n,3); s.x=s.x0+np.arange(n)*s.st
    def p(s,x): return np.array([np.interp(x,s.x,s.P[:,i]) for i in range(3)])
def frame(a,b,z=(0,0,1)):
    """model axes: y ahead (from b to a), z up"""
    y=(a-b)/np.linalg.norm(a-b); x=np.cross(y,np.array(z,float)); x/=np.linalg.norm(x); u=np.cross(x,y); c=(a+b)/2; M=np.eye(4); M[:3,0],M[:3,1],M[:3,2],M[:3,3]=x,y,u,c; return Matrix(M.tolist())
def the_train(J,eye):
    faces=J.get('faces',0); P0=getattr(TR,'person0',TR.person); TR.person0=P0; TR.person=(lambda n,near: P0(n if near or n=='driver' or not n.startswith('p') else 'p%02d'%(FAR[int(n[1:])%min(faces,len(FAR))]),near)) if faces else P0        # far away a few different people are enough (memory)
    W=Way('rail'); w=J.get('way',1); TR.pose=lambda d,h: frame(W.p(w*(d+h)),W.p(w*(d-h))); return TR.train(d0=w*J['x']-6.45,coaches=J.get('coaches',4),eye=eye,near=J.get('near',26.),people=J.get('people',True))
class Road:
    """height of the asphalt (or of the ground beside it) under a point"""
    def __init__(s): s.I=json.load(open(PK+'road/index.json')); s.G=json.load(open(PK+'land/index.json')); s.C={}
    def tri(s,name):
        if name not in s.C: H,v,n,c,f=glm.read(PK+name+'.glm'); s.C[name]=(v+np.array(H.get('at',[0,0,0]),float))[f]
        return s.C[name]
    def hit(s,t,x,y):
        a,b,c=t[:,0],t[:,1],t[:,2]; m=(t[:,:,0].min(1)<=x)&(t[:,:,0].max(1)>=x)&(t[:,:,1].min(1)<=y)&(t[:,:,1].max(1)>=y); a,b,c=a[m],b[m],c[m]
        if not len(a): return None
        d=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]); d=np.where(np.abs(d)<1e-9,1e-9,d); u=((x-a[:,0])*(c[:,1]-a[:,1])-(y-a[:,1])*(c[:,0]-a[:,0]))/d; w=((b[:,0]-a[:,0])*(y-a[:,1])-(b[:,1]-a[:,1])*(x-a[:,0]))/d; k=(u>=-1e-4)&(w>=-1e-4)&(u+w<=1+1e-4)&(np.abs(d)>1e-5); z=(a[:,2]+u*(b[:,2]-a[:,2])+w*(c[:,2]-a[:,2]))[k]; return z.max() if len(z) else None
    def z(s,x,y):
        for n,b in s.I.items():
            if b[0]<=x<=b[2] and b[1]<=y<=b[3]:
                h=s.hit(s.tri('road/'+n),x,y)
                if h is not None: return h
        for n,(a,b,q,*_) in s.G.items():
            if a<=x<=a+q and b<=y<=b+q: return s.hit(s.tri('land/'+n),x,y)
        return None
RD=None; FAR=[1,3,6,11,15,16,7,14]                                                 # the lightest models, women and men
def car(C):
    """a car on its lane, its wheels on the real surface"""
    global RD; RD=RD or Road(); n=C['n']; I=TF.info(n); H=TF.home(); W=Way('road_'+C['way']) if 'way' in C else None; side=C.get('side',1.45)
    if W: s,k=C['s'],-1 if C.get('back') else 1; a,b=W.p(s+k*1.4),W.p(s-k*1.4); f=(a-b)[:2]; f/=np.linalg.norm(f); f=f if not C.get('yaw') else np.array([f[0]*math.cos(C['yaw'])-f[1]*math.sin(C['yaw']),f[0]*math.sin(C['yaw'])+f[1]*math.cos(C['yaw'])]); r=np.array([f[1],-f[0]]); p=W.p(s)[:2]+r*side
    else: p=np.array(C['at'],float); t=math.radians(C.get('turn',0.)); f=np.array([-math.sin(t),math.cos(t)]); r=np.array([f[1],-f[0]])
    w=[]
    for x,y,rr,st,sg in TF.axles(I): q=p+r*x+f*y; z=RD.z(*q); w.append([*q,z if z is not None else float(W.p(C['s'])[2])])
    w=np.array(w); c=w.mean(0); u=np.linalg.svd(w-c)[2][2]; u*=np.sign(u[2]); fy=np.array([*f,0.]); fy-=u*(fy@u); fy/=np.linalg.norm(fy); X=np.cross(fy,u); my=sum(q[1] for q in TF.axles(I))/4; M=np.eye(4); M[:3,0],M[:3,1],M[:3,2]=X,fy,u; M[:3,3]=c-fy*my; R=bpy.data.objects.new('car_'+n,None); H.objects.link(R); R.matrix_world=Matrix(M.tolist()); TR.inst(TF.cars(n),'body',H,R)
    if C.get('driver','driver'): TF.crew(n,R,I,C.get('near',False),C.get('driver','driver'),[tuple(g) for g in C.get('guests',())])
    for x,y,rr,st,sg in TF.axles(I): e=TR.inst(TF.wheels(n),'wheel',H,R); e.matrix_local=TF.turned_wheel(x,y,rr,sg,C.get('steer',0.)*st,C.get('roll',1.3)*sg+y)
    print('car',n,'at',M[:3,3].round(2).tolist(),'slope %.1f %%'%(100*M[2,1]),flush=True); return R
def walker(C):
    from puppet import Walker
    global RD; RD=RD or Road(); W=Walker(C['n'],TF.home(),C.get('tag','')); x,y=C['at']; z=RD.z(x,y) if 'z' not in C else C['z']; W.root.matrix_world=Matrix.Translation((x,y,z+.008))@Matrix.Rotation(math.radians(C.get('turn',0.))+math.pi,4,'Z'); W.pose(C.get('d',0.)); print('walker',C['n'],x,y,round(float(z),2),flush=True); return W
def all_(J):
    if J.get('train'): the_train(J['train'],np.array(J['eye'],float))
    for c in J.get('cars',()): car(c)
    for w in J.get('walkers',()): walker(w)
