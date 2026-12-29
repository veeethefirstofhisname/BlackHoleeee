"""figure: the skeleton of PEOPLE.md section 2 out of the 163 joints of MPFB, the weights that go with it (half and twist bones get their share as core/gl_body.h moves them),
lids that really close, and a small mover to bend a person without an engine."""
import math,numpy as np
MID='root pelvis spine_01 spine_02 spine_03 spine_04 spine_05 neck_01 neck_02 head jaw tongue lip_up lip_low'.split()
SIDE='eye lid_up lid_low brow_in brow_out cheek lip_corner clavicle shoulder_half upperarm upperarm_twist_01 elbow_half lowerarm lowerarm_twist_01 lowerarm_twist_02 hand thumb_01 thumb_02 thumb_03'.split()+[f+e for f in('index','middle','ring','pinky') for e in('_metacarpal','_01','_02','_03')]+'thigh hip_half thigh_twist_01 knee_half calf calf_twist_01 foot ball'.split()
NAMES=MID+[n+'_l' for n in SIDE]+[n+'_r' for n in SIDE]; IX={n:i for i,n in enumerate(NAMES)}
_P=dict(root=None,pelvis='root',spine_01='pelvis',spine_02='spine_01',spine_03='spine_02',spine_04='spine_03',spine_05='spine_04',neck_01='spine_05',neck_02='neck_01',head='neck_02',jaw='head',tongue='jaw',lip_up='head',lip_low='jaw')
_S=dict(eye='head',lid_up='head',lid_low='head',brow_in='head',brow_out='head',cheek='head',lip_corner='head',clavicle='spine_05',shoulder_half='clavicle_',upperarm='clavicle_',upperarm_twist_01='upperarm_',elbow_half='upperarm_',lowerarm='upperarm_',lowerarm_twist_01='lowerarm_',lowerarm_twist_02='lowerarm_',hand='lowerarm_',thumb_01='hand_',thumb_02='thumb_01_',thumb_03='thumb_02_',thigh='pelvis',hip_half='pelvis',thigh_twist_01='thigh_',knee_half='thigh_',calf='thigh_',calf_twist_01='calf_',foot='calf_',ball='foot_')
for f in('index','middle','ring','pinky'): _S.update({f+'_metacarpal':'hand_',f+'_01':f+'_metacarpal_',f+'_02':f+'_01_',f+'_03':f+'_02_'})
PARENT=dict(_P)
for s in 'lr': PARENT.update({k+'_'+s:(v+s if v.endswith('_') else v) for k,v in _S.items()})
assert len(NAMES)==100 and set(PARENT)==set(NAMES)
def ahead(J):
    """+1 when the person looks along +y (person space), -1 when along -y (Blender's way): then x and y change their sign"""
    return 1. if (J['eye.L'][1]+J['eye.R'][1])/2>J['head'][1] else -1.
def skeleton(J):
    """J: joints of MPFB in person space {name: 3 numbers of the head, 3 of the tail}. Gives {bone: place}"""
    h=lambda n:np.array(J[n][:3],float); mid=lambda a,b,u=.5:a+(b-a)*u; P=dict(root=np.zeros(3),pelvis=h('spine05'),spine_01=mid(h('spine05'),h('spine04')),spine_02=h('spine04'),spine_03=h('spine03'),spine_04=h('spine02'),spine_05=h('spine01'),neck_01=h('neck01'),neck_02=mid(h('neck02'),h('neck03')),head=h('head'),jaw=h('jaw'),tongue=h('tongue01'),lip_up=h('oris05'),lip_low=mid(h('oris05'),h('oris01'),.60))
    for s,S in(('_l','.L'),('_r','.R')):
        q=lambda n:h(n+S); u,e,w,t,k,a=q('upperarm01'),q('lowerarm01'),q('wrist'),q('upperleg01'),q('lowerleg01'),q('foot'); toe=(q('toe1-1')*.40+q('toe2-1')*.35+q('toe3-1')*.25)
        P.update({n+s:p for n,p in dict(eye=q('eye'),lid_up=q('eye'),lid_low=q('eye'),brow_in=q('oculi01'),brow_out=q('oculi01'),cheek=q('risorius03'),lip_corner=q('levator05'),clavicle=q('clavicle'),shoulder_half=u,upperarm=u,upperarm_twist_01=mid(u,e),elbow_half=e,lowerarm=e,lowerarm_twist_02=mid(e,w,1/3),lowerarm_twist_01=mid(e,w,2/3),hand=w,thumb_01=q('finger1-1'),thumb_02=q('finger1-2'),thumb_03=q('finger1-3'),thigh=t,hip_half=t,thigh_twist_01=mid(t,k),knee_half=k,calf=k,calf_twist_01=mid(k,a),foot=a,ball=toe).items()})
        for i,f in enumerate(('index','middle','ring','pinky')): P.update({f+'_metacarpal'+s:q(f'metacarpal{i+1}'),f+'_01'+s:q(f'finger{i+2}-1'),f+'_02'+s:q(f'finger{i+2}-2'),f+'_03'+s:q(f'finger{i+2}-3')})
    return P
def settle(P,V,W):
    """bones of the face that only push: where the skin that follows them most lies"""
    def at(b,k=None,q=.80):
        w=W[:,IX[b]] if isinstance(b,str) else sum(W[:,IX[x]] for x in b); w=w*(1 if k is None else k)
        if w.max()<.05: return None
        s=w>w.max()*q; return np.average(V[s],0,w[s])
    x=V[:,0]; mid=np.exp(-(x/.006)**2)
    for b,k in(('lip_up',mid),('lip_low',mid)): p=at(b,k); P[b]=np.array([0.,p[1],p[2]]) if p is not None else P[b]
    for s,g in(('_l',-1),('_r',1)):
        c=P['eye'+s]
        for b in('cheek','lip_corner'): p=at(b+s); P[b+s]=p if p is not None else P[b+s]
        br=['brow_in'+s,'brow_out'+s]; w=W[:,IX[br[0]]]+W[:,IX[br[1]]]; k=w>.5
        if k.any():
            for b,d in zip(br,(-.015,.014)): near=k&(np.abs(x-(c[0]+g*d))<.006); P[b]=V[near].mean(0) if near.any() else P[b]
    return P
# ------------------------------------------------------------------ weights
_M={'root':'pelvis','spine04':'spine_02','spine03':'spine_03','spine02':'spine_04','spine01':'spine_05','neck01':'neck_01','neck03':'neck_02','jaw':'jaw','special04':'jaw','tongue00':'jaw','oris01':'lip_low','oris02':'lip_low','oris05':'lip_up','oris06':'lip_up'}
_G={'pelvis':'pelvis','breast':'spine_04','clavicle':'clavicle_','shoulder01':'clavicle_','upperarm01':'upperarm_','upperarm02':'upperarm_','lowerarm01':'lowerarm_','lowerarm02':'lowerarm_','wrist':'hand_','upperleg01':'thigh_','upperleg02':'thigh_','lowerleg01':'calf_','lowerleg02':'calf_','foot':'foot_','eye':'eye_','orbicularis03':'lid_up_','orbicularis04':'lid_low_','risorius02':'cheek_','risorius03':'cheek_','levator04':'lip_corner_','levator05':'lip_corner_','oris03':'lip_up','oris04':'lip_up','oris06':'lip_low','oris07':'lip_low'}
for i,f in enumerate(('index','middle','ring','pinky')): _G.update({f'metacarpal{i+1}':f+'_metacarpal_',**{f'finger{i+2}-{k}':f'{f}_0{k}_' for k in(1,2,3)}})
_G.update({f'finger1-{k}':f'thumb_0{k}_' for k in(1,2,3)})
smooth=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
ARM=np.array([n.startswith(('upperarm','lowerarm','elbow','hand','thumb','index','middle','ring','pinky')) for n in NAMES])
def kin(a,b):
    """weights a and b of the same points: 1 if both belong to the arm or both do not, 0 if one is of the arm and the other of the trunk or a leg. An arm that hangs beside the hip does not lie on the trousers: cuff, wrist and hand never move with them"""
    return 1-smooth(.25,.60,np.abs(a[:,ARM].sum(1)-b[:,ARM].sum(1)))
def gather(V,groups,gi,gv,gw,P):
    """weights of the 163 groups of MPFB -> 100 bones, before the limbs get their half and twist bones"""
    n=len(V); W=np.zeros((n,len(NAMES)),np.float64); o=np.argsort(gi,kind='stable'); gi,gv,gw=gi[o],gv[o],gw[o]; st=np.searchsorted(gi,np.arange(len(groups)+1))
    for i,g in enumerate(groups):
        k=slice(st[i],st[i+1]); w=gw[k]; at=gv[k]
        if not len(w): continue
        b,s=(g[:-2],'l' if g[-1]=='L' else 'r') if g[-2:] in('.L','.R') else (g,''); put=lambda name,x:np.add.at(W[:,IX[name]],at,x)
        if g=='spine05': f=smooth(P['pelvis'][2]-.01,P['spine_02'][2]+.01,V[at,2]); put('spine_01',w*f); put('pelvis',w*(1-f)); continue
        if g=='neck02': f=smooth(P['neck_01'][2],P['neck_02'][2]+.02,V[at,2]); put('neck_02',w*f); put('neck_01',w*(1-f)); continue
        if b in('oculi01','oculi02'): c=P['eye_'+s]; f=smooth(-.016,.016,(V[at,0]-c[0])*(-1 if s=='l' else 1)); put('brow_out_'+s,w*f); put('brow_in_'+s,w*(1-f)); continue
        t=(_G.get(b) if s else _M.get(b)) or ('ball_' if b.startswith('toe') else 'tongue' if b.startswith('tongue') else 'head'); put(t+s if t.endswith('_') else t,w)
    return W/np.maximum(W.sum(1,keepdims=True),1e-6)
def along(V,a,b): d=b-a; return ((V-a)@d)/(d@d)
def limbs(V,W,P,k=dict(shoulder=.78,elbow=.75,hip=.62,knee=.75)):
    """where two bones meet the half bone takes over in the middle: the joint keeps its thickness; twist bones spread the turning of hand and shoulder"""
    W=W.astype(np.float64); c=lambda n:W[:,IX[n]]
    for s in('_l','_r'):
        trunk=[IX[n] for n in('pelvis','spine_01','spine_02','spine_03','spine_04','spine_05','neck_01','clavicle'+s)]; hips=[IX[n] for n in('pelvis','spine_01','spine_02','spine_03')]
        for over,low,half,q in((trunk,'upperarm'+s,'shoulder_half'+s,k['shoulder']),([IX['upperarm'+s]],'lowerarm'+s,'elbow_half'+s,k['elbow']),(hips,'thigh'+s,'hip_half'+s,k['hip']),([IX['thigh'+s]],'calf'+s,'knee_half'+s,k['knee'])):
            A=W[:,over].sum(1); b=c(low).copy(); t=A+b; j=(A>1e-4)&(b>1e-4); m=np.where(j,b/np.maximum(t,1e-9),0.); h=t*q*(1-np.abs(2*m-1))*j; W[:,over]*=np.where(j,(A-h/2)/np.maximum(A,1e-9),1.)[:,None]; W[:,IX[low]]=np.where(j,b-h/2,b); W[:,IX[half]]+=h
        u=np.clip(along(V,P['upperarm'+s],P['lowerarm'+s]),0,1); w=c('upperarm'+s).copy(); f=np.clip((u-.5)/.5,0,1); W[:,IX['upperarm'+s]]=w*f; W[:,IX['upperarm_twist_01'+s]]=w*(1-f)
        u=np.clip(along(V,P['thigh'+s],P['calf'+s]),0,1); w=c('thigh'+s).copy(); f=np.clip((u-.5)/.5,0,1); W[:,IX['thigh'+s]]=w*f; W[:,IX['thigh_twist_01'+s]]=w*(1-f)
        u=np.clip(along(V,P['lowerarm'+s],P['hand'+s])*3,0,2); w=c('lowerarm'+s).copy(); W[:,IX['lowerarm'+s]]=w*np.clip(1-u,0,1); W[:,IX['lowerarm_twist_02'+s]]=w*(1-np.abs(u-1)); W[:,IX['lowerarm_twist_01'+s]]=w*np.clip(u-1,0,1)
        u=np.clip(along(V,P['calf'+s],P['foot'+s])*2,0,1); w=c('calf'+s).copy(); W[:,IX['calf'+s]]=w*(1-u); W[:,IX['calf_twist_01'+s]]=w*u
    return W
def four(W,least=.012):
    """at most four bones for a point: numbers and weights"""
    I=np.argsort(-W,1)[:,:4]; Q=np.take_along_axis(W,I,1); Q=np.where(Q<least,0,Q); Q/=np.maximum(Q.sum(1,keepdims=True),1e-9); I=np.where(Q>0,I,0); return I.astype(np.int32),Q.astype(np.float64)
def pieces(n,f):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    e=np.r_[f[:,[0,1]],f[:,[1,2]]]; return connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)),directed=False)[1]
def stiff(V,W,lb,most=.045,always=None):
    """small loose pieces (buttons, eyelets) and hard things move as one: they never bend"""
    n=lb.max()+1; lo=np.full((n,3),1e9); hi=-lo; [(np.minimum.at(lo[:,c],lb,V[:,c]),np.maximum.at(hi[:,c],lb,V[:,c])) for c in range(3)]; s=(hi-lo).max(1)<most
    if always is not None: s|=np.bincount(lb,always,minlength=n)>0
    M=np.zeros((n,W.shape[1])); np.add.at(M,lb,W); M/=np.maximum(M.sum(1,keepdims=True),1e-9); W=W.copy(); k=s[lb]; W[k]=M[lb[k]]; return W
# ------------------------------------------------------------------ lids
class Lid:
    """the opening of one eye as it is in the mesh. Columns: x beside the middle of the eye (a lid turns about the x axis, so x stays), rows: angle above straight ahead about that axis"""
    def __init__(s,V,F,c,X=.021,E=1.25,nx=169,ne=251):
        import cv2; from fg_lib import _depth
        d=V-c; near=(np.linalg.norm(d,axis=1)<.034)&(d[:,1]>-.001); f=F[near[F].all(1)]; y=np.maximum(d[:,1],1e-4); e=np.arctan2(d[:,2],y); r=np.hypot(d[:,1],d[:,2]); P=np.stack([(d[:,0]+X)/(2*X)*(nx-1),(e+E)/(2*E)*(ne-1),r],1); z=np.full((ne,nx),-1.); _depth(P,f.astype(np.int64),nx,ne,z)
        n,lb=cv2.connectedComponents((z<0).astype(np.uint8),connectivity=4); mid=lb[ne//2-14:ne//2+15,nx//2-14:nx//2+15].ravel(); mid=mid[mid>0]; k=np.bincount(mid).argmax() if len(mid) else 0; o=lb==k; s.c=c; cols=np.nonzero(o.any(0))[0]; s.x=(cols/(nx-1)*2-1)*X; at=lambda q:(q/(ne-1)*2-1)*E; lo=np.array([np.nonzero(o[:,c_])[0][0] for c_ in cols]); hi=np.array([np.nonzero(o[:,c_])[0][-1] for c_ in cols]); g=lambda q:np.convolve(np.pad(q,3,'edge'),np.array([1,2,3,4,3,2,1])/16,'valid'); s.lo=g(at(lo-.5)); s.hi=g(at(hi+.5)); s.rl=g(np.array([z[max(a-2,0),c_] for a,c_ in zip(lo,cols)])); s.rh=g(np.array([z[min(a+2,ne-1),c_] for a,c_ in zip(hi,cols)])); s.x0,s.x1=s.x[0],s.x[-1]; s.gap=np.maximum(s.hi-s.lo,0); s.angle=float(np.clip(s.gap.max()-.07+.012,.2,1.1))
    def up(s,x): return np.interp(x,s.x,s.hi)
    def low(s,x): return np.interp(x,s.x,s.lo)
    def line(s,n,upper=True,out=0.):
        """n places along the edge of a lid and the directions away from the middle of the eye"""
        x=np.linspace(s.x0+.0004,s.x1-.0004,n); e=np.interp(x,s.x,s.hi if upper else s.lo); r=np.interp(x,s.x,s.rh if upper else s.rl)+out; d=np.stack([x*0,np.cos(e),np.sin(e)],1); return s.c+np.stack([x,r*np.cos(e),r*np.sin(e)],1),d,e
def lids(V,N,Ls,W,P,high=.66):
    """own weights for the lids (Ls: both Lid): the edge of the upper one meets the lower one at every place when the bone has turned by the angle of the Lid"""
    from scipy.spatial import cKDTree
    for s,L in zip(('_l','_r'),Ls):
        c=P['eye'+s]; d=V-c; k=np.nonzero((np.linalg.norm(d,axis=1)<.036)&(d[:,1]>-.004))[0]; q=d[k]; x=np.clip(q[:,0],L.x0,L.x1); e=np.arctan2(q[:,2],np.maximum(q[:,1],1e-4)); eu,el=L.up(x),L.low(x); gap=np.maximum(eu-el,0); wl=np.clip(gap/L.gap.max()*1.5,0,1); need=np.clip((gap-.07*wl+.012*np.clip(gap/.05,0,1))/L.angle,0,1)
        side=1-smooth(0,.0045,np.maximum(L.x0-q[:,0],q[:,0]-L.x1)); inside=(N[k]*q).sum(1)<0; mid=(eu+el)/2; up=need*side*np.where(e>=eu,1-smooth(.02,high,e-eu),np.where(e>mid,1.,0.)); low=wl*side*np.where(e<=el,1-smooth(.02,.50,el-e),np.where(e<=mid,1.,0.))
        out=np.nonzero(~inside)[0]                                                       # the skin between lid and brow follows softly: no dents
        if len(out)>30: dd,j=cKDTree(q[out]).query(q[out],k=min(48,len(out)),distance_upper_bound=.0075); w=np.where(np.isfinite(dd),np.exp(-(dd/.0032)**2),0); j=np.minimum(j,len(out)-1); m=(up[out][j]*w).sum(1)/w.sum(1); b=smooth(.03,.22,e[out]-eu[out]); up[out]=up[out]*(1-b)+m*b; m=(low[out][j]*w).sum(1)/w.sum(1); b=smooth(.03,.22,el[out]-e[out]); low[out]=low[out]*(1-b)+m*b
        up=np.where(inside&(e>mid),need*side*(1-smooth(.35,1.,e-eu)),up); low=np.where(inside&(e<=mid),wl*side*(1-smooth(.35,1.,el-e)),low); iu,il,ih=IX['lid_up'+s],IX['lid_low'+s],IX['head']; W[k,ih]+=W[k,iu]+W[k,il]; W[k,iu]=0; W[k,il]=0; t=np.maximum(up+low,1.); up/=t; low/=t; W[k]*=(1-up-low)[:,None]; W[k,iu]+=up; W[k,il]+=low
    return Ls
# ------------------------------------------------------------------ moving a person (the same rules as core/gl_body.h)
def rx(a): c,s=math.cos(a),math.sin(a); return np.array([[1,0,0],[0,c,-s],[0,s,c]],float)
def ry(a): c,s=math.cos(a),math.sin(a); return np.array([[c,0,s],[0,1,0],[-s,0,c]],float)
def rz(a): c,s=math.cos(a),math.sin(a); return np.array([[c,-s,0],[s,c,0],[0,0,1]],float)
def about(ax,a): x=np.array(ax,float); x/=np.linalg.norm(x); K=np.array([[0,-x[2],x[1]],[x[2],0,-x[0]],[-x[1],x[0],0]]); return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
def quat(R):
    from scipy.spatial.transform import Rotation as Q; q=Q.from_matrix(R).as_quat(); return q if q[3]>=0 else -q
def matrix(q):
    from scipy.spatial.transform import Rotation as Q; return Q.from_quat(q).as_matrix()
def part(R,k):
    from scipy.spatial.transform import Rotation as Q; return Q.from_rotvec(Q.from_matrix(R).as_rotvec()*k).as_matrix()
def twist(R,ax): q=quat(R); ax=ax/np.linalg.norm(ax); t=np.r_[ax*(q[:3]@ax),q[3]]; n=np.linalg.norm(t); return matrix(t/n if n>1e-9 else [0,0,0,1])
def move(P,local,off={},pelvis=(0,0,0)):
    """local: {bone: turn against the bone that carries it}; off: {bone: metres in the space of its carrier}. Gives {bone: (place, turn)}"""
    T={}; loc=lambda n:np.array(local.get(n,np.eye(3)),float)
    def go(n):
        if n in T: return T[n]
        p=PARENT[n]
        if p is None: T[n]=(P[n].copy(),np.eye(3)); return T[n]
        a,R=go(p); b=n[:-2]; s=n[-2:]; at=a+R@(P[n]-P[p]+np.array(off.get(n,(0,0,0)),float))+(np.array(pelvis,float) if n=='pelvis' else 0)
        if b in('shoulder_half','elbow_half','hip_half','knee_half'): T[n]=(at,R@part(loc(dict(shoulder_half='upperarm',elbow_half='lowerarm',hip_half='thigh',knee_half='calf')[b]+s),.5))
        elif b in('upperarm_twist_01','thigh_twist_01'): limb,low=b.split('_')[0]+s,('lowerarm' if b[0]=='u' else 'calf')+s; T[n]=(at,R@part(twist(loc(limb),P[low]-P[limb]),-.5))
        elif b in('lowerarm_twist_01','lowerarm_twist_02','calf_twist_01'): limb,low,u=dict(lowerarm_twist_01=('lowerarm','hand',2/3),lowerarm_twist_02=('lowerarm','hand',1/3),calf_twist_01=('calf','foot',.5))[b]; T[n]=(at,R@part(twist(loc(low+s),P[low+s]-P[limb+s]),u))
        else: T[n]=(at,R@loc(n))
        return T[n]
    [go(n) for n in NAMES]; return T
def bend(V,N,I,Q,P,T):
    """points and directions of a mesh that follows its bones"""
    R=np.stack([T[n][1] for n in NAMES]); t=np.stack([T[n][0]-T[n][1]@P[n] for n in NAMES]); v=np.zeros_like(V,float); n_=np.zeros_like(V,float)
    for k in range(I.shape[1]): r=R[I[:,k]]; w=Q[:,k,None]; v+=w*(np.einsum('nij,nj->ni',r,V)+t[I[:,k]]); n_+=w*np.einsum('nij,nj->ni',r,N)
    return v,n_/np.maximum(np.linalg.norm(n_,axis=1,keepdims=True),1e-9)
def face(P,blink=0.,lid=(.5,.5),jaw=0.,smile=0.,brow=0.,frown=0.,round_=0.,look=(0.,0.),shut=0.):
    """the face as Person::face() of gl_body.h moves it: (local, off)"""
    k=np.clip(np.linalg.norm(P['eye_r']-P['eye_l'])/.062,.5,1.5); L,O={},{}; o=lambda b,x,y,z:O.__setitem__(b,(x*k,y*k,z*k)); up=max(0.,smile); wide=max(0.,smile)*.55
    o('jaw',0,.002*jaw,-.0015*jaw); L['jaw']=rx(-.27*jaw); o('lip_up',0,.0045*round_-.0012*shut,.0012*jaw+.0012*wide-.0016*shut+.0014*up); L['lip_up']=rx(.10*round_); o('lip_low',0,.0045*round_-.0012*shut,.0022*shut-.0012*wide*jaw); L['lip_low']=rx(-.10*round_)
    for s,q,l in(('_l',-1,lid[0]),('_r',1,lid[1])):
        o('cheek'+s,q*.0008*smile,.0014*up-.001*round_,.0068*up); o('brow_in'+s,-q*.0042*frown,.001*frown,.0066*brow-.0036*frown); o('brow_out'+s,0,0,.005*brow-.0008*frown); y,p=look; L['eye'+s]=rz(-y)@rx(p); f=p*(.72 if p<0 else .80); L['lid_up'+s]=rx((1-blink)*min(max(f,-l*.85),.30)-blink*l)@rz(-y*.1); L['lid_low'+s]=rx(min(max(p*.25,-.12),.06)+.05*up+.07*blink)@rz(-y*.1); L['lip_corner'+s]=rx(-.27*jaw*.5); r=P['lip_corner'+s]; j=P['jaw']; a=(rx(-.27*jaw)@(r-j)+j-r)*.5; O['lip_corner'+s]=tuple(a+k*np.array([q*(.005*wide-.0075*round_+.0048*up),-.003*wide+.003*round_-.0022*abs(smile),.0085*smile-.0008*shut]))
    return L,O
