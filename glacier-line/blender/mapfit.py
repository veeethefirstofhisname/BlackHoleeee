"""The map of "how much of the train shines through the twigs" has single wrong pixels. For every such spot the pictures that Blender rendered
decide whether the mended value or the learned one is right: each is left out, made from its neighbours with both maps, and compared.
venv/bin/python py/mapfit.py <clip> 121,161,...   ->  open3_ok.npz in the layer folder, which between.py takes from then on"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import cut,between; from cut import *; import glob
name=sys.argv[1]; F=[int(q) for q in sys.argv[2].split(',')]; S=Scene(name); cut._S=S
S.have=sorted(int(os.path.basename(q)[:4]) for q in glob.glob(S.dir+'[0-9][0-9][0-9][0-9].npy')); S.btw=b=between.Between(S,S.c['train'][1],S.c['train'][0])
w=between.whole; between.whole=lambda V:V; raw=b.exact(np.load(S.dir+'open3.npz')['V'].astype(np.float32)).copy(); between.whole=w; new=w(raw)
ch=np.abs(new-raw)>.02; n,l,st,_=cv2.connectedComponentsWithStats(ch.astype(np.uint8),connectivity=8); print('changed',int(ch.sum()),'pixels in',n-1,'groups',flush=True); full=np.s_[0:S.H,0:S.W]
def comp(L):
    o=S.PC[...,:3].astype(np.float32).copy()
    for q,T,c,z in L: o[q]=o[q]*T[...,None]+c
    return np.sqrt(np.clip(o@np.array([.2126,.7152,.0722],np.float32),0,4))
A=[{k:np.zeros(n) for k in('old','new','n')} for _ in range(2)]                              # two halves of the test pictures
for i,f in enumerate(F):
    h=[q for q in S.have if q!=f]; g0=max(q for q in h if q<f); g1=min(q for q in h if q>f); R=comp(S.real(f)); on=np.zeros((S.H,S.W),bool)
    for q,T,c,z in S.real(f): on[q]|=T<.999
    m=ch&on; L=l[m]
    for k,V in(('old',raw),('new',new)): b.V3=V; D=(comp(b.make(f,g0,g1,S.real))-R)**2; A[i%2][k]+=np.bincount(L,D[m],n)
    A[i%2]['n']+=np.bincount(L,None,n); print(f,'from',g0,g1,'pixels',int(m.sum()),flush=True)
def pick_(P):  # the mended value must be better, or not have been seen at all while the hole is deep
    seen=P['n']>0; return np.where(seen,P['new']<=P['old'],True)
for i in(0,1):
    k=pick_(A[i]); T=A[1-i]; s=(A[i]['n']>0)&(T['n']>0); N=T['n'][s].sum(); e=lambda q:round(float(np.sqrt(q[s].sum()/N)),4); print('decided with one half, tested with the other: learned',e(T['old']),'all mended',e(T['new']),'chosen',e(np.where(k,T['new'],T['old'])))
P={k:A[0][k]+A[1][k] for k in A[0]}; k=pick_(P); k[0]=False; V=np.where(k[l],new,raw).astype(np.float32); print('mended groups',int(k[1:].sum()),'of',n-1,'not seen',int((P['n'][1:]==0).sum()))
np.savez_compressed(S.dir+'open3_ok.npz',V=V); print('SAVED'); sys.stdout.flush(); os._exit(0)
