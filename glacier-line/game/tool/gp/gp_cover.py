"""does the body come through the clothes? rays from eight sides at the trunk and the legs in several poses; counts the ones that hit skin first"""
import pickle,numpy as np,sys
sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool'); import fg_rig as rg
from numba import njit
@njit(fastmath=True)
def first(O,d,V,F,K):
    b=np.full(len(O),9.); h=np.full(len(O),-1)
    for i in range(len(F)):
        A=V[F[i,0]]; e1=V[F[i,1]]-A; e2=V[F[i,2]]-A; p=np.cross(d,e2); det=(e1*p).sum()
        if abs(det)<1e-13: continue
        lo=np.minimum(np.minimum(A,V[F[i,1]]),V[F[i,2]]); hi=np.maximum(np.maximum(A,V[F[i,1]]),V[F[i,2]])
        for r in range(len(O)):
            s=O[r]-A; u=(s*p).sum()/det
            if u<0 or u>1: continue
            q=np.cross(s,e1); w=(d*q).sum()/det
            if w<0 or u+w>1: continue
            t=(e2*q).sum()/det
            if t>0 and t<b[r]: b[r]=t; h[r]=i
    return b,h
for w in sys.argv[1:]:          # path of the pkl that figure.sh writes with save=...
    S=pickle.load(open(f'{w}','rb')); T,P,PO,names=S['T'],S['P'],S['POSES'],rg.NAMES if hasattr(rg,'NAMES') else None; out=[]
    for ps in ('','sit','drive'):
        if ps not in PO: continue
        ks=[k for k in T if k=='skin' or k.startswith('cloth')]; Y=[rg.bend(T[k]['v'],T[k]['n'],T[k]['I'],T[k]['Q'],P,PO[ps])[0] for k in ks]; V=np.concatenate(Y); o=np.r_[0,np.cumsum([len(y) for y in Y])]; F=np.concatenate([T[k]['f']+o[i] for i,k in enumerate(ks)]); K=np.concatenate([np.full(len(T[k]['f']),i) for i,k in enumerate(ks)])
        st=PO[ps]; J=lambda n:st[n][0]; seg=[(J('pelvis'),J('neck_01'),.10)]+[(J('thigh_'+s),J('calf_'+s),.05) for s in 'lr']+[(J('calf_'+s),J('foot_'+s)*[1,1,1]+(J('calf_'+s)-J('foot_'+s))*.25,.03) for s in 'lr']
        for a in range(8):
            d=-np.array([np.sin(a*np.pi/4),np.cos(a*np.pi/4),.15]); d/=np.linalg.norm(d); O=[]
            for p,q,r in seg:
                ax=np.cross(q-p,d); ax/=np.linalg.norm(ax)+1e-9
                for u in np.linspace(0,.88,14):
                    for v in np.linspace(-r,r,7): O.append(p+(q-p)*u+ax*v-d*3)
            O=np.array(O); b,h=first(O,d,V.astype(float),F,K); sk=np.nonzero((h>=0)&(K[np.maximum(h,0)]==0))[0]; X=O[sk]+d*b[sk][:,None]; keep=[x for x in X if min(np.linalg.norm(x-J(n)) for n in('hand_l','hand_r','lowerarm_l','lowerarm_r','head'))>.17]
            if len(keep): out.append((ps or 'stand',a*45,len(keep),np.mean(keep,0).round(2).tolist()))
    print(w,'skin seen between the clothes:',out or 'nowhere')
