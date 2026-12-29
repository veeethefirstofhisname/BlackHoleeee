"""lamps.py: the lamps of engine 614 get names by their place, so that the game can switch them one by one: headlamps in front and behind, the lamps under the ceiling of the two cabs,
the small ones on the desk, the red tail lamps (the paint of the handles has the same red and keeps its name). The four mirror shields beside the doors of the cabs get their glass on the inner side, and both their
sides look the right way (packed as two thin sheets they came out turned inside out). To run after every pack.py loco; can be run again at any time"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import glm,numpy as np,os
P='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg/loco.glm'; WHITE=('bulb','bulb_back','bulb_desk','cab_lamp'); RED=('tail','tail_lamp','tail_lamp_back')
def shields(H,v,n,f):
    """the outer side of a mirror shield looks away from the wall and is red, the inner one looks at the wall and is glass"""
    f=np.asarray(f).reshape(-1,3).copy(); n=np.asarray(n,np.float64).copy(); T=np.asarray(v,np.float64)[f]; m=T.mean(1); q=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); a=np.linalg.norm(q,axis=1); q/=np.maximum(a,1e-12)[:,None]; sl=np.empty(len(f),object); x,s_=np.abs(m[:,0]),np.sign(m[:,0])
    for s,i,l in H['parts']: sl[i:i+l]=s
    flat=np.isin(sl,('loco_red','chrome'))&(a>2e-4)&(np.abs(q[:,0])>.97)&(np.abs(m[:,1])>4.95)&(np.abs(m[:,1])<5.62)&(m[:,2]>2.40)&(m[:,2]<3.17); outer,inner=flat&(np.abs(x-1.430)<.006),flat&(np.abs(x-1.402)<.006); assert outer.sum()==inner.sum()>0,('mirror shields',int(outer.sum()),int(inner.sum()))
    for k,out in((outer,1),(inner,-1)): w=k&(q[:,0]*s_*out<0); u=np.unique(f[w]); assert not len(np.intersect1d(u,np.unique(f[~w]))); f[w]=f[w][:,[0,2,1]]; n[u]=-n[u]
    sl[outer]='loco_red'; sl[inner]='chrome'; o=[]; F=[]; k=0
    for s in [p[0] for p in H['parts']]: e=f[sl==s]; o.append([s,k,len(e)]); F.append(e); k+=len(e)
    print('mirror shields: glass',round(float(a[inner].sum()/2),2),'m2'); H['parts']=o; return n,np.concatenate(F)
H,v,n,c,f=glm.read(P); parts=[]; F=[]; k=0; tell={}; n,f=shields(H,v,n,f)
for s,a,l in H['parts']:
    e=f[a:a+l]; m=np.asarray(v)[e].mean(1); x,y,z=np.abs(m[:,0]),m[:,1],m[:,2]
    if s in WHITE: name=np.where(np.abs(y)>5.9,np.where(y>0,'bulb','bulb_back'),np.where((z>3.1)&(np.abs(y)<5.2),'cab_lamp','bulb_desk'))
    elif s in RED: name=np.where((np.abs(y)>6.)&(z>1.4)&(z<1.95)&(x>.75)&(x<1.1),np.where(y>0,'tail_lamp','tail_lamp_back'),'tail')
    else: name=np.full(l,s)
    for t in sorted(set(name.tolist())): tell.setdefault(t,[]).append(e[name==t])
for t in sorted(tell): e=np.concatenate(tell[t]); parts.append([t,k,len(e)]); F.append(e); k+=len(e)
f=np.concatenate(F); info={a:b for a,b in H.items() if a not in('nv','nt','lo','step','m','cl','cs','parts','size','bytes')}; glm.write(P+'.new',np.asarray(v,np.float64),np.asarray(n,np.float64),np.asarray(c),f.astype(np.uint32),parts,H['step'],int(H['m']+1).bit_length(),H['cs'],**info); os.replace(P+'.new',P); print({p[0]:p[2] for p in parts if p[0] in WHITE+RED})
