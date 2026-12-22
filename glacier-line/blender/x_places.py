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
cam=[]
for n,l in(('hero','bridge'),('loco','locomotive'),('village','village'),('stream','stream')): v=VIEWS[n]; cam.append(dict(name=l,eye=R(v['eye'],3),yaw=round(float(v['yaw']),3),pitch=round(float(v['pitch']),3),fov=round(float(v['fov']),2)))
S=dict(sun=[float(VIEWS['hero'].get('sun',160)),float(VIEWS['hero'].get('el',37))],cameras=cam,fixed=fixed,land=land,scattered=scat,run=run,riders=riders); json.dump(S,open(B+'unreal/scene.json','w'),separators=(',',':')); print({k:len(v) for k,v in scat.items()},{k:len(v) for k,v in fixed.items()},len(json.dumps(S))//1024,'KB')
