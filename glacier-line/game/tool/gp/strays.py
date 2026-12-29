"""strays.py WHO …: pieces of a finished figure (frozen poses in pkg/people) that hang in the air beside the body: groups of occupied cells of 2.5 cm that touch no other"""
import sys,numpy as np
from scipy import ndimage as nd
sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool'); import glm
P='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg/people/'
for w in sys.argv[1:]:
    for z in('','_sit','_drive'):
        try: H,v,n,c,f=glm.read(P+w+z+'.glm')
        except FileNotFoundError: continue
        h=.025; q=np.floor((v-v.min(0))/h).astype(int)+1; G=np.zeros(q.max(0)+2,bool); G[tuple(q.T)]=True; e=v[f]; long=np.linalg.norm(e-np.roll(e,1,1),axis=2).max(1)
        L,k=nd.label(G,np.ones((3,3,3))); l=L[tuple(q.T)]; m=np.bincount(l,minlength=k+1); slot=np.zeros(len(v),int); names=[p[0] for p in H['parts']]
        for i,(s,a,b) in enumerate(H['parts']): slot[f[a:a+b].ravel()]=i
        out=[]
        for g in np.argsort(-m)[1:]:
            if m[g]<4: continue
            j=l==g; out.append((int(m[g]),names[np.bincount(slot[j]).argmax()],np.round(v[j].min(0),2).tolist(),np.round(v[j].max(0),2).tolist()))
        i=np.argsort(-long)[:3]; print(w+z,'pieces apart',out[:5],'longest edges',[(round(float(long[x]),3),names[slot[f[x,0]]],np.round(v[f[x,0]],2).tolist()) for x in i])
