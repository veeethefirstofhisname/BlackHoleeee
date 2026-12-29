"""lakeside.py: the lake front of the film without what the new quay (st_quay) replaces: old wall and coping, old wooden benches with their legs. Lamp posts and flowers stay. The parasols, tables, chairs and cups of the cafe go too: st_terrace has new ones at the same places.
Always starts from b3d/keep/lakeside_before_quay.glm; to run after every pack.py village"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import glm,numpy as np,os,shutil
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; P=B+'game/pkg/lakeside.glm'; K=B+'keep/lakeside_before_quay.glm'
if not os.path.exists(K): shutil.copy2(P,K)
H,v,n,c,f=glm.read(K); v=np.asarray(v,np.float64); f=np.asarray(f).reshape(-1,3).astype(np.int64); z0=(H.get('at') or [0,0,0])[2]
g=np.unique(np.round(v*300).astype(np.int64),axis=0,return_inverse=True)[1].ravel(); q=g[f]; lab=connected_components(coo_matrix((np.ones(2*len(q)),(np.r_[q[:,0],q[:,1]],np.r_[q[:,1],q[:,2]])),(g.max()+1,)*2),directed=False)[1][q[:,0]]; N=lab.max()+1
top=np.full(N,-1e9); np.maximum.at(top,lab,v[f][:,:,2].max(1)+z0); m=np.bincount(lab,minlength=N); mid=np.stack([np.bincount(lab,v[f].mean(1)[:,k],N)/np.maximum(m,1) for k in range(2)],-1); slot=np.empty(len(f),object)
for s,a,l in H['parts']: slot[a:a+l]=s
old=np.flatnonzero(slot=='board'); seats=cKDTree(mid[np.unique(lab[old])]); near=seats.query(mid)[0][lab]<1.3; low=top[lab]
CAFE=[(-179.01,2741.20),(-181.68,2741.34),(-184.31,2741.38),(-184.28,2743.82),(-178.82,2743.99),(-181.56,2744.04)]          # its tables; the model still stands where the film had the village
cafe=cKDTree(np.array(CAFE)-[40,500]-np.array((H.get('at') or [0,0,0])[:2])).query(mid)[0][lab]<1.45
box=lambda p:(p[:,0]>-187.2)&(p[:,0]<-176.8)&(p[:,1]>2739.6)&(p[:,1]<2745.45)          # what st_terrace replaces
low_=np.full(N,1e9); np.minimum.at(low_,lab,v[f][:,:,2].min(1)+z0); W_=mid+np.array([40,500])+np.array((H.get('at') or [0,0,0])[:2]); leg=(np.abs(low_-1.346)<.05)&(np.abs(top-1.766)<.05)      # legs of the old benches: their boards are gone
old_cafe=np.isin(slot,['parasol2','board','wrought_iron','trim'])&(box(W_)&(top<4.3))[lab]|((slot=='trim')&leg[lab])
gone=old_cafe|(slot=='hstone')|((slot=='step_stone')&(low<2.))|((slot=='board')|((slot=='wrought_iron')&(low<2.45)&near))&~cafe; print({s:int((gone&(slot==s)).sum()) for s in sorted(set(slot[gone]))},'of',len(f),'triangles taken away; low iron that stays',int(((slot=='wrought_iron')&(low<2.45)&~near).sum()))
F=[]; parts=[]; k=0
for s,a,l in H['parts']:
    e=f[a:a+l][~gone[a:a+l]]
    if len(e): parts.append([s,k,len(e)]); F.append(e); k+=len(e)
f=np.concatenate(F); use=np.unique(f); back=np.full(len(v),-1); back[use]=np.arange(len(use)); info={a:b for a,b in H.items() if a not in('nv','nt','lo','step','m','cl','cs','parts','size','bytes')}
glm.write(P+'.new',v[use],np.asarray(n,np.float64)[use],np.asarray(c)[use],back[f].astype(np.uint32),parts,H['step'],int(H['m']+1).bit_length(),H['cs'],**info); os.replace(P+'.new',P); print('lakeside now',k,'triangles',[p[0] for p in parts])
# the glass half of the same model: only the old drinking glasses on the tables of the café go, the rest stays
G=B+'game/pkg/lakeside_glass.glm'; KG=B+'keep/lakeside_glass_before_terrace.glm'
if not os.path.exists(KG): shutil.copy2(G,KG)
H,v,n,c,f=glm.read(KG); v=np.asarray(v,np.float64); f=np.asarray(f).reshape(-1,3).astype(np.int64); m=v[f].mean(1)+np.array([40,500,0])+np.array(H.get('at') or [0,0,0]); gone=box(m)&(m[:,2]<2.6); F=[]; parts=[]; k=0
for s,a,l in H['parts']:
    e=f[a:a+l][~gone[a:a+l]]
    if len(e): parts.append([s,k,len(e)]); F.append(e); k+=len(e)
f=np.concatenate(F); use=np.unique(f); back=np.full(len(v),-1); back[use]=np.arange(len(use)); info={a:b for a,b in H.items() if a not in('nv','nt','lo','step','m','cl','cs','parts','size','bytes')}
glm.write(G+'.new',v[use],np.asarray(n,np.float64)[use],np.asarray(c)[use],back[f].astype(np.uint32),parts,H['step'],int(H['m']+1).bit_length(),H['cs'],**info); os.replace(G+'.new',G); print('lakeside_glass: old drinking glasses away',int(gone.sum()),'triangles, stays',k)
