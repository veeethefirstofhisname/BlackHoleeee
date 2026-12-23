"""everything the Unreal script has to know: where things stand, how the train runs, sun and cameras -> unreal/scene.json"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import json,math,types,numpy as np
# train.py is written for Blender; only its seating plan is needed here
for m in('bpy','mathutils','bmesh'): sys.modules.setdefault(m,types.ModuleType(m))
from layout import *
import village,random,re
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; G=B+'geo/'; src=open(B+'py/train.py').read(); ns=dict(random=random,math=math,np=np)
exec(src[src.index("LEFT="):src.index("FL=1.02")],ns); exec(src[src.index("FL=1.02"):src.index("; PP={}")],ns); exec(src[src.index("def seat_plan"):src.index("def pose(")],ns)
def pose(d,h):
    a,b=rail([d+h])[0][0][:2],rail([d-h])[0][0][:2]; y=(a-b)/np.linalg.norm(a-b); c=(a+b)/2; return [round(float(c[0]),4),round(float(c[1]),4),float(RZ),round(math.degrees(math.atan2(y[1],y[0]))-90,4)]
R=lambda q,n=2:[round(float(v),n) for v in q]
V=np.load(G+'view_hero.npz'); trees,near,broad=V['trees'],V['near_trees'],V['broad']; r=np.hypot(trees[:,0],trees[:,1]); g=np.random.default_rng(1); k=(r<2600)|((r<5200)&(g.random(len(r))<.45)); trees=trees[k]; scat={}
al=np.concatenate([trees[:,:6],near[:,:6]]); cl=np.hypot(al[:,0]-40,al[:,1]-60)<330
for i in range(6):
    k=np.minimum(al[:,3].astype(int),5)==i
    for nm,m in((f'spruce_near_{i+1}',k&cl),(f'spruce_{i+1}',k&~cl)): scat[nm]=[R((*q[:3],math.degrees(q[5]),q[4])) for q in al[m]]
for i in range(5): t=broad[broad[:,3].astype(int)==i]; scat[f'broadleaf_{i+1}']=[R((*q[:3],math.degrees(q[5]),q[4])) for q in t]
b=np.load(G+'ballast.npz')['inst']; 
for i,nm in((0,'ballast_bridge'),(3,'ballast_line')): scat[nm]=[R((*q[:3],math.degrees(q[5]),1.),3) for q in b[(b[:,3]//3)==i//3]]
fixed={n:[[0,0,0,0,1]] for n in('viaduct','track','cliff','stream','waterfall','ground_near','ground_far','snow_peaks')}; land=list(fixed)
H=[(t,x,y,z,a) for t,x,y,z,a in village.stand(village.ALPH,village.height)]; q=np.load(G+'vil.npz',allow_pickle=True); H+=[(str(t),*map(float,p[1:5])) for t,p in zip(q['types'],q['pads'])]
for t,x,y,z,a in H: fixed.setdefault(t,[]).append(R((x,y,z,math.degrees(a),1.)))
D0,VEL,N=-7.,.60,263; run=[]
for i in range(9): run.append([pose(D0+VEL*f-(0 if i==0 else 15.9+18.9*(i-1)),3.10 if i==0 else 6.5) for f in range(N)])
who=['p00','p01','p02','p04','p17','p15','p03','p12']; riders=[['driver',[0,-.42,4.62,1.398,180.]]]; j=0
for c in range(4):
    for n,p,rz in ns['seat_plan'](c)[:16]: riders.append([who[j%len(who)],[c+1,*R(p,3),round(math.degrees(rz),1)]]); j+=1
# the lake shore: jetty, café, lamps and fences in one piece, boats as in scene.py
fixed['village']=[[0,0,0,0,1]]; q=np.load(G+'moor.npz'); u=(q['tip']-q['root'])[:2]; u/=np.linalg.norm(u); v=np.array([-u[1],u[0]]); a=math.atan2(u[1],u[0])-math.pi/2; O=q['root'][:2]
def boat(n,x,y,z,t): fixed.setdefault(n,[]).append(R((x,y,z,math.degrees(t),1.),3))
for n,l,s_,t in(('boat_a',8.,2.35,.10),('boat_b',15.5,2.4,-.05),('boat_a',21.5,2.3,.04),('boat_b',9.5,-2.4,3.05),('boat_a',18.5,-2.45,3.2)): p=O+u*l+v*s_; boat(n,p[0],p[1],-.13,a+t)
p=O+u*22+v*7.6; boat('sail_1',p[0],p[1],0,a+.35)
for n,x,y,t in(('sail_0',-60,2520,2.0),('sail_1',-335,2760,2.5),('sail_0',150,3060,1.7),('sail_1',-120,3500,2.2),('sail_0',-560,3900,2.4)): boat(n,x,y,0,t)
for n,x,y,t in(('boat_a',-160,2292,2.2),('boat_b',-262,2310,.9)): boat(n,x,y,-.13,t)
# cars and the bus: the pose of the body for every picture of the sequence, how far the wheels have turned and how they are steered
import moves,roads
def angles(M,last=None):
    """a pose from Blender as roll, pitch, yaw of Unreal, whose Y axis points the other way"""
    S_=np.diag([1.,-1,1]); X,Y,Z=(S_@M[:3,:3]@S_).T; pi_=math.atan2(X[2],math.hypot(X[0],X[1])); y=math.atan2(X[1],X[0]); w=np.array([-math.sin(y),math.cos(y),0]); r=math.atan2(Z@w,Y@w); r,pi_,y=map(math.degrees,(r,pi_,y))
    if last is not None: y=last+(y-last+180)%360-180
    return [round(r,3),round(pi_,3),round(y,3)]
def vehicle(name,body,wheel,I,M,turn,steer,people):
    K=[]; y=None
    for m in M: k=angles(m,y); y=k[2]; K.append([*R(m[:3,3],4),*k])
    return dict(name=name,body=body,wheel=wheel,wheels=[[round(sg*x_,4),round(y_,4),round(r_,4),sg,st] for y_,x_,r_,st in I['axles'] for sg in(-1,1)],keys=K,spin=[round(math.degrees(q),1) for q in turn],steer=[round(math.degrees(q),2) for q in steer],people=people)
sit=lambda who,I,k:[who,[*R((*I['seats'][k],I['floor']),3),180.]]; T=[]
for m,(name,body,wheel,peo) in zip([q for q in moves.load('ov') if isinstance(q,moves.Drive)],(('Post bus','bus','bus_wheel',None),('Blue car','coupe_blue','coupe_wheel','half_p02'),('Silver car','coupe_silver','coupe_wheel','half_p12'),('Off-roader','jeep','jeep_wheel','half_p15'))):
    I=m.I; x,y,z=I['driver']; P=[['driver',[x,y,z,180.]],*[sit(w,I,k) for w,k in(('p12',2),('p04',5),('p01',7),('p00',12),('p03',13),('p17',15))]] if peo is None else [[peo,[x,y,round(z-(.07 if body=='jeep' else 0.),3),180.]]]; f0=m.I['axles'][0][0]; r0=m.I['axles'][1][0]
    assert m.n.startswith(body.split('_')[0]),(m.n,body); T.append(vehicle(name,body,wheel,I,[m.at(f) for f in range(N)],[float(m.d(f)-m.d(0))/I['axles'][0][2] for f in range(N)],[m.way.stand(float(m.d(f)),f0,r0)[1] for f in range(N)],P))
def parked(n,x,y,t):
    """standing on the slope, as traffic.park does it"""
    I=moves.info(n); a=math.radians(t); f=np.array([-math.sin(a),math.cos(a)]); s_=np.array([math.cos(a),math.sin(a)]); W=np.array([[*(np.array([x,y])+s_*sg*wx+f*wy),float(roads.gz(*(np.array([x,y])+s_*sg*wx+f*wy)))] for wy,wx,r_,st in I['axles'] for sg in(-1,1)]); c=W.mean(0); u=np.linalg.svd(W-c)[2][2]; u*=np.sign(u[2]); fy=np.array([*f,0.]); fy-=u*(fy@u); fy/=np.linalg.norm(fy); M=np.eye(4); M[:3,0],M[:3,1],M[:3,2]=np.cross(fy,u),fy,u; M[:3,3]=c-fy*sum(q[0] for q in I['axles'])/2; return I,M
PK=[(p[1],p[2],p[3]) for p in re.findall(r"put\('covered_car',(-?[\d.]+),(-?[\d.]+),(-?[\d.]+)",open(B+'py/scene.py').read()) for p in [(None,*map(float,p))]]; assert len(PK)==4,PK
for (x,y,t),(n,b_,w_),f_ in zip(PK,(('coupe_red','coupe_red','coupe_wheel'),('coupe_white','coupe_white','coupe_wheel'),('jeep_body','jeep','jeep_wheel'),('coupe_silver','coupe_silver','coupe_wheel')),(180,0,0,0)): I,M=parked(n,x,y,t+f_); T.append(vehicle('Parked '+b_.replace('coupe_','')+(' car' if b_!='jeep' else ''),b_,w_,I,[M],[0.],[.12],[]))
cam=[]
for n,l in(('hero','bridge'),('loco','locomotive'),('village','village'),('vil_s1','street'),('vil_s2','lakeside'),('stream','stream')): v=VIEWS[n]; cam.append(dict(name=l,eye=R(v['eye'],3),yaw=round(float(v['yaw']),3),pitch=round(float(v['pitch']),3),fov=round(float(v['fov']),2)))
S=dict(sun=[float(VIEWS['hero'].get('sun',160)),float(VIEWS['hero'].get('el',37))],cameras=cam,fixed=fixed,land=land,scattered=scat,run=run,riders=riders,traffic=T); json.dump(S,open(B+'unreal/scene.json','w'),separators=(',',':')); print({k:len(v) for k,v in scat.items()},{k:len(v) for k,v in fixed.items()},len(json.dumps(S))//1024,'KB')
