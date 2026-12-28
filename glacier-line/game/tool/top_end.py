"""top_end.py     the first 50 metres of the railway lie in a tunnel, but there the hillside is lower than its roof. This raises the ground over it to a rocky hump, and the scanned rock (crag) with it. To be run after tiles.py make (behind track.py holes); a second run changes nothing"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np,json,os,glm,lines
PK='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg/'; ROOF=6.3; OVER=1.3; HALF=4.2; STEEP=1.7
def run(last=-1356.):
    m,p=lines.read('rail'); first=p[0]+(p[0]-p[1])*np.arange(24,0,-1)[:,None]; a=np.concatenate([first,p[m<=last]]); u=np.concatenate([-np.arange(24,0,-1),m[m<=last]-m[0]]); end=m[m<=last][-1]-m[0]; I=json.load(open(PK+'land/index.json')); all_=0; X=[]; U=[]; box=lambda x,y,s:x>a[:,0].max()+40 or x+s<a[:,0].min()-40 or y>a[:,1].max()+40 or y+s<a[:,1].min()-40
    for name,q in I.items():
        x,y,s=q[:3]
        if box(x,y,s): continue
        f0=PK+'land/'+name+'.glm'; H,v,n,c,f=glm.read(f0)
        if H.get('hump'): continue
        w=v.astype(float)+np.array(H['at']); d2=((w[:,None,:2]-a[None,:,:2])**2).sum(2); k=d2.argmin(1); d=np.sqrt(d2[np.arange(len(w)),k]); soft=np.interp(u[k],[-24,-10,end-18,end],[0,1,1,0]); 
        # the height that the hump wants, a little uneven, and a round way into it
        rough=.45*np.sin(w[:,0]*.9+1.7*np.sin(w[:,1]*.35))*np.sin(w[:,1]*.75+1.1)+.25*np.sin(w[:,0]*2.3+w[:,1]*1.9); want=a[k,2]+ROOF+OVER+rough*np.clip((d-2)/4,0,1)-STEEP*np.maximum(d-HALF,0); want=np.where(d<32,want,-1e3); z=w[:,2]; r=.8; up=np.where(want>z+r,want-z,np.where(want>z-r,(want-z+r)**2/(4*r),0))*soft
        X.append(w[:,:2].copy()); U.append(up)
        if up.max()<.05: continue
        w[:,2]+=up; g=np.zeros_like(w); t=w[f]; nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); [np.add.at(g,f[:,i],nn) for i in range(3)]; g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-12); b=up>.02; same=(d<34)&b; n2=n.astype(float); n2[same]=g[same]; c2=c.astype(float); e=np.clip(up/1.2,0,1)[:,None]; c2[:,2:3]=np.maximum(c2[:,2:3],e); c2[:,3:6]*=1-e
        info={i:j for i,j in H.items() if i in('name','lib','kind','at','mouth')}; info['hump']=1; glm.write(f0,(w-np.array(H['at'])).astype(np.float32),n2.astype(np.float32),c2.astype(np.float32),f,H['parts'],step=H['step'],cstep=H['cs'],**info); all_+=int(b.sum()); print(name,'points raised',int(b.sum()),'most %.2f m'%up.max())
    if not all_: return print('nothing to do')
    from scipy.spatial import cKDTree; T=cKDTree(np.concatenate(X)); U=np.concatenate(U)
    for name,q in json.load(open(PK+'crag/index.json')).items():
        if box(*q[:3]): continue
        f0=PK+'crag/'+name+'.glm'; H,v,n,c,f=glm.read(f0)
        if H.get('hump'): continue
        w=v.astype(float)+np.array(H['at']); d,k=T.query(w[:,:2],k=4); g=1/(d+.05)**2; up=(U[k]*g).sum(1)/g.sum(1)
        if up.max()<.05: continue
        w[:,2]+=up; t=w[f]; nn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); g=np.zeros_like(w); [np.add.at(g,f[:,i],nn) for i in range(3)]; g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-12); b=up>.02; n2=n.astype(float); n2[b]=g[b]
        glm.write(f0,(w-np.array(H['at'])).astype(np.float32),n2.astype(np.float32),c,f,H['parts'],step=H['step'],cstep=H['cs'],**{i:j for i,j in H.items() if i in('name','lib','kind','at')},hump=1); print('rock',name,'points raised',int(b.sum()),'most %.2f m'%up.max())
    print('ready' if all_ else 'nothing to do',all_)
def plants():
    """trees and plants that stand in the raised ground come up with it (after forest.py, woods.py and run()); steep places lose their trees. Can be run again at any time"""
    from scipy.interpolate import LinearNDInterpolator; PL=PK+'../place/'; w=[]
    for name,q in json.load(open(PK+'land/index.json')).items():
        x,y,s=q[:3]
        if x>900 or x+s<780 or y>-790 or y+s<-910: continue
        H,v,n,c,f=glm.read(PK+'land/'+name+'.glm')
        if H.get('hump'): w.append(v.astype(float)+np.array(H['at']))
    w=np.concatenate(w); w=w[(w[:,0]>795)&(w[:,0]<890)&(w[:,1]>-895)&(w[:,1]<-805)]; Z=LinearNDInterpolator(w[:,:2],w[:,2])
    for name in('forest','woods','woods_far'):
        d=dict(np.load(PL+name+'.npz',allow_pickle=True)); x,y,z=(d[k].astype(float) for k in 'xyz'); k=np.flatnonzero((x>800)&(x<885)&(y>-890)&(y<-810)); g=Z(x[k],y[k]); ok=np.isfinite(g); k,g=k[ok],g[ok]; low=g-z[k]>.25
        if not low.any(): print(name,len(k),'here, nothing buried'); continue
        e=.6; slope=np.hypot(Z(x[k]+e,y[k])-Z(x[k]-e,y[k]),Z(x[k],y[k]+e)-Z(x[k],y[k]-e))/(2*e); big=np.array([any(t in str(d['names'][q]).lower() for t in('tree','spruce','fir','pine','larch','broad','beech','maple','birch')) for q in d['kind'][k]]); off=low&(~np.isfinite(slope)|(slope>np.where(big,1.1,1.9)))
        z[k[low]]=g[low]-.03; d['z']=z.astype(d['z'].dtype); n=len(x); keep=np.ones(n,bool); keep[k[off]]=False; d={q:(v[keep] if v.ndim and len(v)==n else v) for q,v in d.items()}; np.savez(PL+name+'.new.npz',**d); os.replace(PL+name+'.new.npz',PL+name+'.npz'); print(name,len(k),'here,',int(low.sum()),'were buried,',int(off.sum()),'of them taken away (too steep)')
if __name__=='__main__': run() if sys.argv[1:]!=['plants'] else plants()
