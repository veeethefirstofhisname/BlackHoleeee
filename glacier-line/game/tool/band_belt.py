"""where the belt of a drum lies on somebody: python band_belt.py FIGURE.fbx [half width]   prints the points of its middle line (x, y, z from the bone spine_05, metres) and the normals there, for BELT in st_band.py.
Looks from outside at the clothes of the finished figure: up the chest, over the shoulder beside the collar, round behind the neck."""
import sys,json,os; sys.dont_write_bytecode=True; H=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,H)
import numpy as np,fg_fbx
f=sys.argv[1]; half=float(sys.argv[2]) if len(sys.argv)>2 else .020; who=os.path.basename(f)[:-4]; P=json.load(open(H+'../data/people.json'))[who]; b=P.get('bones') or P['rest']; c=np.array(b['spine_05']); n1=np.array(b['neck_01'])
R=fg_fbx.load(f); g=[n for n in R['Objects'].kids if n.name=='Geometry'][0]; V=g['Vertices'].p[0].reshape(-1,3)/fg_fbx.AXES; F=g['PolygonVertexIndex'].p[0].reshape(-1,3).copy(); F[:,2]=~F[:,2]; T=V[F]; m=T.mean(1); T=T[(abs(m[:,0])<.26)&(m[:,2]>c[2]-.75)&(m[:,2]<b['head'][2]+.02)]
def hit(o,d):
    e1=T[:,1]-T[:,0]; e2=T[:,2]-T[:,0]; p=np.cross(d,e2); q=(e1*p).sum(1); ok=abs(q)>1e-12; q=np.where(ok,q,1); s=o-T[:,0]; u=(s*p).sum(1)/q; w=np.cross(s,e1); v=(w@d)/q; t=(e2*w).sum(1)/q; ok&=(u>=0)&(v>=0)&(u+v<=1)&(t>0); return t[ok].min() if ok.any() else None
def fit(o,d):
    """outermost cloth on the whole width of the belt"""
    o,d=np.asarray(o,float),np.asarray(d,float)/np.linalg.norm(d); s=np.cross(d,[0,1,0] if abs(d[1])<.7 else [1,0,0]); s/=np.linalg.norm(s); q=[hit(o+s*k*half,d) for k in(-1,-.5,0,.5,1)]; q=[x for x in q if x is not None]; return (o+d*(min(q)-.0045)) if q else None
out=[]; ctr=np.array([0,n1[1],c[2]+.10])
for a,x in((-52,.088),(-34,.092),(-14,.096),(8,.098),(30,.098),(52,.096),(72,.090),(90,.080)):             # round the shoulder seen from the side: angle above the horizontal, from the chest to the back
    r=np.radians(a); d=np.array([0,np.cos(r),np.sin(r)]); p=fit(ctr+[x,0,0]+d*(.40 if a<45 else .175),-d)
    if p is not None: out.append((p-c,d))
z=c[2]+.13
for a,h in((62,.150),(38,.150),(0,.150)):                                           # behind the neck, on the collar
    r=np.radians(a); d=np.array([np.sin(r),-np.cos(r),.55]); d/=np.linalg.norm(d); p=fit(np.array([0,n1[1],n1[2]+.012])+d*.35,-d)
    if p is not None: out.append((p-c,d))
k=[i for i in range(len(out)) if not(0<i<len(out)-1 and out[i][0][2]>max(out[i-1][0][2],out[i+1][0][2])+.03)]; out=[out[i] for i in k]
front=[max([T[(abs(m[:,2]-c[2]-z)<.03)&(abs(m[:,0])<w)][...,1].max() for m in [T.mean(1)]])-c[1] for z,w in((-.20,.16),(-.30,.17),(-.40,.18),(-.50,.18),(-.60,.18))]
print(who,'spine_05',np.round(c,3).tolist()); print('['+','.join('(%.4f,%.4f,%.4f)'%tuple(p) for p,_ in out)+']'); print('['+','.join('(%.2f,%.2f,%.2f)'%tuple(d) for _,d in out)+']')

print('cloth ahead of the bone at .20 .30 .40 .50 .60 below it',np.round(front,3).tolist())
