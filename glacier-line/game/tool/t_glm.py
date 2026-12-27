import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/game/tool'); import glm,numpy as np,time
g=np.random.default_rng(1)
for nt,k in((5000,6),(300,0),(1,2)):
    nv=max(3,nt//2); v=g.normal(size=(nv,3))*30; n=g.normal(size=(nv,3)); n/=np.linalg.norm(n,axis=1,keepdims=True); c=g.uniform(-3,9,(nv,k)).astype(np.float32); f=np.array([g.choice(nv,3,replace=False) for _ in range(nt)]); glm.write('/tmp/claude-0/s/952884577171/scratchpad/t.glm',v,n,c,f,[['x',0,nt]]); H,V,N,C,F=glm.read('/tmp/claude-0/s/952884577171/scratchpad/t.glm'); print('largest error: place',np.abs(V[F]-v[f]).max(),'direction (degrees)',np.degrees(np.arccos(np.clip((N[F]*n[f]).sum(-1),-1,1))).max(),'layers',np.abs(C[F]-c[f]).max() if k else 0)
import glob; t0=time.time(); T=0
for p in glob.glob('/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg/*.glm')[:60]: H,V,N,C,F=glm.read(p); T+=len(F); assert F.max()<len(V) and np.isfinite(V).all() and sum(x[2] for x in H['parts'])==len(F),p
print('read',T,'triangles in',round(time.time()-t0,1),'s')
