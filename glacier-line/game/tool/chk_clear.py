"""does rock or ground stick into the space that cars and trains need? For every road and the railway: the highest point of ground and rock inside the lane, and beside it up to the height of the vehicle"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import json,numpy as np,glm; from scipy.spatial import cKDTree as KT; from multiprocessing import get_context
T='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/'; V=T+'valley/'; L={}
from ground import TUNNEL
for n in('gorge','east','west','forest','ridge','trail','view','rail'):
    if n=='rail': q=np.load(V+'rail.npz'); A=np.c_[q['P'],q['z']]; S=q['x']; W=1.75; Hh=(-.9,6.2)
    else: q=np.load(V+'way_%s.npz'%n); A=q['P']; k=str(q['kind']); S=np.r_[0,np.cumsum(np.hypot(*np.diff(A[:,:2],axis=0).T))]; W={'road':2.85,'track':1.6,'path':.5}[k]; Hh=(.12,3.6 if k!='path' else 2.3)
    s=np.arange(S.min(),S.max(),.5); B=np.stack([np.interp(s,S,A[:,i]) for i in(0,1,2)],1); t=np.gradient(B[:,:2],axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); L[n]=(s,B,t,KT(B[:,:2]),W,Hh)
def one(nm):
    H,v,n,c,f=glm.read(T+'pkg/'+nm+'.glm'); v=v.astype(float)+np.array(H['at']); g=v[f]; g=np.concatenate([v,g.mean(1),(g[:,0]+g[:,1])/2,(g[:,1]+g[:,2])/2,(g[:,2]+g[:,0])/2]); out=[]
    for k,(s,B,t,kt,W,Hh) in L.items():
        d,i=kt.query(g[:,:2],distance_upper_bound=W+1); m=np.isfinite(d)
        if not m.any(): continue
        i=i[m]; q=g[m]; r=q[:,:2]-B[i,:2]; side=np.abs(r[:,0]*t[i,1]-r[:,1]*t[i,0]); h=q[:,2]-B[i,2]; x=(side<W)&(h>Hh[0])&(h<Hh[1])
        if k=='rail': x&=~np.any([(s[i]>=a-4)&(s[i]<=b+4) for a,b in TUNNEL],axis=0)
        for j in np.flatnonzero(x): out.append((k,round(float(s[i[j]])),round(float(h[j]),2),round(float(side[j]),2),nm))
    return out
if __name__=='__main__':
    N=[]
    for d in sys.argv[1:] or ['crag','land']: N+=[d+'/'+k for k in json.load(open(T+'pkg/'+d+'/index.json'))]
    with get_context('fork').Pool(4) as p: R=[a for r in p.imap_unordered(one,N,chunksize=8) for a in r]
    print(len(N),'pieces,',len(R),'points in the way'); D={}
    for k,s,h,w,nm in R: D.setdefault((k,s//20*20,nm.split('/')[0]),[]).append((h,w))
    for (k,s,d),v in sorted(D.items()): print(k,s,d,len(v),'highest',max(a for a,_ in v),'closest to the middle',min(b for _,b in v))
