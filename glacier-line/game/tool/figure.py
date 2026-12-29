"""figure.py: a person of the game out of what figure_dump.py took from Blender -> <who>.fbx (one mesh with the 100 bones of PEOPLE.md), its pictures, <who>.json, a line in data/people.json, and the person frozen in three poses as .glm.
    figure.py WHO FOLDER [out= pkg= data= proof= detail=1 hair=1500 poses=1 look=1]      plain Python, no Blender; figure.sh does both halves
Everything here is in person space: metres, x to the person's right, y ahead, z up, zero on the ground between the feet."""
import sys,os,json,math,time,re,fcntl,subprocess,ctypes
sys.dont_write_bytecode=True; HERE=os.path.dirname(os.path.abspath(__file__)); H=os.path.dirname(HERE); B=os.environ.get('GL_B','/tmp/claude-0/s/952884577171/scratchpad/b3d'); sys.path.insert(0,HERE); os.environ.setdefault('NUMBA_CACHE_DIR',B+'/out/numba'); os.makedirs(os.environ['NUMBA_CACHE_DIR'],exist_ok=True)
import numpy as np,cv2,meshoptimizer
from scipy.spatial import cKDTree
from fg_lib import *
import fg_rig as rg,fg_hair as fh,fg_fbx as fx,fg_order,fg_worn,fg_folds,fg_skin,glm
from fg_rig import IX,NAMES,smooth
t0=time.time(); say=lambda *x:print('%5.0f s'%(time.time()-t0),*x,flush=True); who,folder=sys.argv[1:3]; opt=dict(x.split('=',1) for x in sys.argv[3:]); OUT=opt.get('out',B+'/game/people'); PKG=opt.get('pkg',B+'/game/pkg/people'); DATA=opt.get('data',H+'/data/people.json'); PROOF=opt.get('proof',B+'/out/people'); DETAIL=float(opt.get('detail',1)); [os.makedirs(p,exist_ok=True) for p in(OUT,PKG,PROOF)]
ORDER='skin eyes lashes mouth hair brows cloth_1 cloth_2 cloth_3 cloth_4 glasses things'.split(); D=np.load(folder+'/raw.npz'); I=json.load(open(folder+'/raw.json')); J=I['joints']; keys=[k[:-2] for k in D.files if k.endswith('|v')]; RIG=len(J)>100; turn=rg.ahead(J) if RIG else -1.; flip=np.array([turn,turn,1.]); rnd=np.random.default_rng(sum(map(ord,who)))
raw={k:D[k+'|v'].astype(float)*flip for k in keys}; used=lambda k:np.unique(D[k+'|lv'][D[k+'|tl'].ravel()]); hairs={h:dict(q,n=D[h+'|n'],p=D[h+'|p'].astype(float)*flip,r=D[h+'|r'].astype(float),shade=next((D[k].astype(float) for k in D.files if k.startswith(h+'|c_')),None)) for h,q in I['hairs'].items()}
picture=lambda n:(lambda im:None if im is None else im[...,::-1] if im.ndim==3 else im)(cv2.imread(f'{folder}/{n}.png',-1)); PR=I.get('props',{}); told=re.search(r'^\| *'+re.escape(who)+r' *\|([^|]*)\|',open(HERE+'/PEOPLE.md').read(),re.M); told=told[1] if told else ''; yes=lambda x:str(x).lower() in('1','1.0','true','yes')
woman=yes(PR.get('woman',opt.get('woman','woman' in told or 'reporter' in told))); age=float(PR.get('years') or opt.get('age') or (re.search(r'\b(\d{1,2})\b',told) or [0,35])[1])
# ------------------------------------------------------------------ places: feet beside the zero point, soles on the ground
if RIG:
    P=rg.skeleton({n:np.array(q)*[turn,turn,1,turn,turn,1] for n,q in J.items()}); k_=P['pelvis'][2]/.9165; low=min(raw[k][used(k),2].min() for k in keys if k[:5] in('skin','cloth','thing')); mv=np.array([-(P['foot_l'][0]+P['foot_r'][0])/2,-.045*k_-(P['foot_l'][1]+P['foot_r'][1])/2,-low]); say(who,'moved by mm',(mv*1000).round(1),'so that the feet stand at the zero point'); [raw.__setitem__(k,v+mv) for k,v in raw.items()]; [q.__setitem__('p',q['p']+mv) for q in hairs.values()]; P={b:(p+mv if b!='root' else p*0) for b,p in P.items()}
def corners(key): return D[key+'|tl'],D[key+'|lv'].astype(np.int64)
def points(key): tl,lv=corners(key); n=np.zeros((len(raw[key]),3)); np.add.at(n,lv[tl.ravel()],D[key+'|n'].astype(float)[tl.ravel()]*flip); return lv[tl],unit(n)
def source(key,uvn='fg',sharp=False):
    """the mesh of one slot, points split only where the picture has a seam (sharp: also at hard edges)"""
    tl,lv=corners(key); c=tl.ravel(); uv=D[f'{key}|uv_{uvn}'].astype(float); cn=D[key+'|n'].astype(float)*flip; _,pn=points(key); q=np.round(uv*32768).astype(np.int64)+65536; k=(lv<<36)+(q[:,0]<<18)+q[:,1]
    if sharp: s=np.round(cn*20).astype(np.int64)+20; _,k=np.unique(np.c_[k,s@[1,64,4096]],axis=0,return_inverse=True); k=k.reshape(-1)
    _,first,inv=np.unique(k[c],return_index=True,return_inverse=True); co=c[first]; f=inv.reshape(-1,3); v=raw[key][lv[co]]; ok=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)>1e-11; return only(dict(v=v,uv=uv[co],n=cn[co] if sharp else pn[lv[co]],at=lv[co]),f[ok])
def only(M,f): u,i=np.unique(f,return_inverse=True); return dict({k:x[u] for k,x in M.items() if k!='f'},f=i.reshape(-1,3))
from meshoptimizer._loader import lib as ML
U_,F_,B_,Z_=ctypes.POINTER(ctypes.c_uint),ctypes.POINTER(ctypes.c_float),ctypes.POINTER(ctypes.c_ubyte),ctypes.c_size_t; SIMPLE=ML.meshopt_simplifyWithAttributes; SIMPLE.argtypes=[U_,U_,Z_,F_,Z_,Z_,F_,Z_,F_,Z_,B_,Z_,ctypes.c_float,ctypes.c_uint,F_]; SIMPLE.restype=Z_
def thin(M,target,lock=None,wn=.012,wu=.5):
    """M['up']: the same points in other poses (n x 3 x poses): what is squeezed together at rest and opens when an arm goes up counts as well"""
    f=M['f']; target=int(target)
    if len(f)<=target: return M
    u,i=np.unique(f,return_inverse=True); dst=np.zeros(f.size,np.uint32); fl=lambda x:np.ascontiguousarray(x,np.float32); up=M['up'][u] if 'up' in M else np.zeros((len(u),0)); ix,v,a,w=np.ascontiguousarray(i.reshape(-1),np.uint32),fl(M['v'][u]),fl(np.c_[M['n'][u],M['uv'][u],up]),fl([wn]*3+[wu]*2+[.8/max(np.ptp(M['v'][u],0).max(),1e-3)]*up.shape[1]); lk=None if lock is None else np.ascontiguousarray(lock[u],np.uint8); q=lambda x,t:x.ctypes.data_as(t); n=SIMPLE(q(dst,U_),q(ix,U_),len(ix),q(v,F_),len(v),12,q(a,F_),4*a.shape[1],q(w,F_),a.shape[1],q(lk,B_) if lk is not None else None,target*3,.08,0,None); return only(M,u[dst[:n].reshape(-1,3)])
def bone_of(b): g=b[:-2] if b[-2:] in('.L','.R') else b; s='' if g==b else 'l' if b[-1]=='L' else 'r'; t=(rg._G.get(g) if s else rg._M.get(g)) or dict(spine05='spine_01').get(g,'head'); return t+s if t.endswith('_') else t
def carried(key,at):
    """weights for the points `at` of a slot, before half and twist bones; sum 0 where nobody carries a point"""
    u,inv=np.unique(at,return_inverse=True); v=raw[key][u]; pos=np.full(len(raw[key]),-1); pos[u]=np.arange(len(u)); gv=pos[D[key+'|gv']]; k=gv>=0; names=I['slots'][key]['groups']; W=rg.gather(v,names,D[key+'|gi'][k].astype(int),gv[k],D[key+'|gw'][k].astype(float),P) if len(names) and k.any() else np.zeros((len(u),len(NAMES))); part=D[key+'|part'][u]
    for p,b in I.get('carry',{}).items(): q=part==int(p); W[q]=0; W[q,IX[bone_of(b)]]=1
    return v,W,inv.reshape(-1)
T,PIC,SAVED,INFO={},{},{},{}
def keep(slot,kind,im,ext='png'):
    name=f'{who}_{slot}_{kind}.{ext}'; q=im[...,::-1] if im.shape[2]==3 else im[...,[2,1,0,3]]; cv2.imwrite(f'{OUT}/{name}',q,[cv2.IMWRITE_JPEG_QUALITY,95,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444] if ext=='jpg' else [cv2.IMWRITE_PNG_COMPRESSION,7]); PIC.setdefault(slot,{})[kind]=im; SAVED.setdefault(slot,{})[kind]=dict(file=name,size=[im.shape[1],im.shape[0]],bytes=os.path.getsize(f'{OUT}/{name}'))
# ------------------------------------------------------------------ the bodies of the eyes: middle and size
Fs,Ns=points('skin'); BALL={}
for s,sg in(('_l',-1),('_r',1)) if RIG else ():
    v=raw['eyes'][used('eyes')]; q=v[v[:,0]*sg>0]; c=P['eye'+s].copy(); R=.012
    for _ in range(4): d=q-c; r=np.linalg.norm(d,axis=1); g=(r>np.quantile(r,.6)*.92)&(d[:,1]<.70*r); A=np.c_[2*q[g],np.ones(g.sum())]; x=np.linalg.lstsq(A,(q[g]**2).sum(1),rcond=None)[0]; c=x[:3]; R=math.sqrt(max(x[3]+c@c,1e-9))
    off=np.linalg.norm(c-P['eye'+s]); front=np.linalg.norm(q-c,axis=1)[(q-c)[:,1]>.985*np.linalg.norm(q-c,axis=1)]; front=float(front.max()) if len(front) else 0.; front=R*1.048 if front<R*1.005 else front; bulge=float(np.clip(front-R,.035*R,.095*R))      # eyes without a cornea of their own get one, flat enough to stay under the lids; say('eye'+s,'radius mm %.2f'%(R*1000),'beside the joint by mm %.2f'%(off*1000),'cornea stands out mm %.2f'%(bulge*1000))
    if off<.004 and .009<R<.0205: P['eye'+s]=c; P['lid_up'+s]=c.copy(); P['lid_low'+s]=c.copy()
    if I['slots']['eyes'].get('own'): R*=.986                                           # a hair smaller than the hole of the lids, so that they close over it
    BALL[s]=(P['eye'+s],R,bulge)
Ls=[rg.Lid(raw['skin'],Fs,P['eye'+s]) for s in('_l','_r')] if RIG else []
# ------------------------------------------------------------------ meshes: as many triangles as a closed look needs
M=source('skin'); z_neck=P['neck_01'][2]-.03 if RIG else raw['skin'][:,2].max()-.30; reg=np.zeros(len(M['v']),int); reg[M['v'][:,2]>z_neck]=1; hx=np.abs(M['v'][:,0]) 
if RIG:
    for i,s in((2,'_l'),(3,'_r')): h=P['hand'+s]; reg[(np.linalg.norm(M['v']-P['middle_01'+s],axis=1)<.125*k_)&(M['v'][:,2]<h[2]+.03)]=i
fr=reg[M['f']].max(1); many=np.zeros((4,len(M['v'])),bool); [many[i].__setitem__(np.unique(M['f'][fr==i]),True) for i in range(4)]; lock=many.sum(0)>1
if RIG:
    for s in('_l','_r'): lock|=np.linalg.norm(M['v']-P['eye'+s],axis=1)<.0205
tr=[]
for i,n in enumerate((6000,26000,5200,5200)):
    f=M['f'][fr==i]
    if len(f): q=thin(dict(M,f=f,no=np.arange(len(M['v']))),n*DETAIL,lock); tr.append(q['no'][q['f']])
T['skin']=only(M,np.concatenate(tr)); UNDER=[int(p) for p,x in I['parts'].items() if x.endswith('|under')]; HIP=(P['thigh_l'][2]+P['thigh_r'][2])/2+.14*k_ if RIG else -9.; cloth=sorted(k for k in keys if k.startswith('cloth_')); src={k:source(k) for k in cloth}; say('skin',len(M['f']),'->',len(T['skin']['f']))
LIT={}
def hidden_buttons(k,M,lit):
    """faces of buttons that lie under another garment (a shirt under an apron, a knit, a jacket): the cloth around them gets no light. Nobody ever sees them, and as they stick out they would only come through"""
    mats=I['slots'][k].get('mats',[]); bt=[i for i,m in enumerate(mats) if m.startswith('button')]; no=np.zeros(len(M['f']),bool)
    if not bt or k+'|tm' not in D.files: return no
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc; from scipy.spatial import cKDTree
    b=np.zeros(int(M['at'].max())+1,bool); q=D[k+'|lv'][D[k+'|tl'][np.isin(D[k+'|tm'],bt)]].ravel(); b[q[q<len(b)]]=True; b=b[M['at']]; f=M['f'][b[M['f']].all(1)]
    if not len(f): return no
    n=len(M['v']); _,u=np.unique(M['at'],return_inverse=True); e=u[np.r_[f[:,:2],f[:,1:]]]; g=cc(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(u.max()+1,)*2),directed=False)[1][u]; part=D[k+'|part'][M['at']]; rest=np.nonzero(~b)[0]; tr=cKDTree(M['v'][rest]); c_={}
    for i in np.unique(g[f[:,0]]): p=np.nonzero(b&(g==i))[0]; c_.setdefault(tuple(np.round(M['v'][p].mean(0)/.006).astype(int)),[]).append(i)          # rim, face and holes of one button are pieces of their own
    away=[]
    for q in c_.values(): p=np.nonzero(b&np.isin(g,q))[0]; m=M['v'][p].mean(0); r=float(np.linalg.norm(M['v'][p]-m,axis=1).max()); j=rest[np.array(tr.query_ball_point(m,r+.009),int)]; j=j[(np.linalg.norm(M['v'][j]-m,axis=1)>r+.0015)&(part[j]==part[p[0]])] if len(j) else j; (len(j)>2 and np.quantile(lit[j],.93)<.004) and away.extend(q)          # most layers of a shirt front are dark inside: only when nothing at all around it is lit
    no=b[M['f']].all(1)&np.isin(g[M['f'][:,0]],away); no.any() and say('   ',k,'buttons under other cloth go:',len(away),'pieces,',int(no.sum()),'faces'); return no
def under_patches(k,M,lit):
    """faces of cloth that lie right below a patch sewn onto it (knees, pockets on the thigh): nobody ever sees them, and they would come through the patch when the knee bends"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    f=M['f']; no=np.zeros(len(f),bool); u=np.unique(M['at'],return_inverse=True)[1].reshape(-1); w=u[f]; e=np.r_[w[:,:2],w[:,1:]]; g=cc(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(u.max()+1,)*2),directed=False)[1][w[:,0]]; size=np.bincount(g); part=D[k+'|part'][M['at']][f[:,0]]; out=~(D[k+'|a_inside'][M['at']][f].min(1)>.5) if k+'|a_inside' in D.files else np.ones(len(f),bool); dark=out&(lit[f]<=.004).all(1); fn=unit(np.cross(M['v'][f[:,1]]-M['v'][f[:,0]],M['v'][f[:,2]]-M['v'][f[:,0]])); c=M['v'][f].mean(1)
    for p in np.unique(part):
        own=(part==p)&out; gs=np.unique(g[own])
        if p in UNDER or len(gs)<2: continue
        main=gs[np.argmax(size[gs])]; j=np.nonzero(own&(g==main)&dark)[0]
        for q in gs:
            h=np.nonzero(own&(g==q))[0]
            if q==main or len(h)<40 or not len(j): continue
            X=w[h]; e=np.sort(np.r_[X[:,[0,1]],X[:,[1,2]],X[:,[2,0]]],1); e,n_=np.unique(e,axis=0,return_counts=True); rim=np.isin(u,e[n_==1]); S_=fg_order.Skin(M['v'],f[h],.004); y,n,ok,_=S_.above(c[j],.009); ok&=(y<.0006)&((n*fn[j]).sum(1)>.5)
            if rim.any(): ok&=cKDTree(M['v'][rim]).query(c[j])[0]>.007
            no[j[ok]]=True
    no.any() and say('   ',k,'cloth under its own patches goes:',int(no.sum()),'faces'); return no
def lifts():
    """two ways of lifting both arms: to the sides, and to the front with bent elbows, as with a camera"""
    a_,b_={},{}; up=lambda b,c:unit(P[c]-P[b])
    for s,sg in(('_l',1.),('_r',-1.)): a_['clavicle'+s]=rg.about([0,1,0],sg*.18); a_['upperarm'+s]=rg.about([0,1,0],sg*1.25); b_['upperarm'+s]=rg.about([1,0,0],1.45); b_['lowerarm'+s]=rg.about(np.cross(up('upperarm'+s,'lowerarm'+s),up('lowerarm'+s,'hand'+s)),1.6)
    return [rg.move(P,a_),rg.move(P,b_)]
def lifted(k,M,X):
    """the points of a slot, before its weights are final, in the poses X: [(points, directions)]"""
    v,W,inv=carried(k,M['at']); no=W.sum(1)<.3
    if no.all(): return [(M['v'],M['n']) for _ in X]
    if no.any(): d,j=cKDTree(v[~no]).query(v[no],k=4); w=1/(d+.002); W[no]=(W[~no][j]*w[...,None]).sum(1)/w.sum(1)[:,None]
    a_,b_=rg.four(rg.limbs(v,W,P)); return [rg.bend(M['v'],M['n'],a_[inv],b_[inv],P,x) for x in X]
def under_arms(k,M,lit):
    """outer faces round the armpits that are dark only because the arm hangs beside the trunk: as soon as it is lifted they are seen. Not those that another garment covers"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    f=M['f']; c=M['v'][f].mean(1); a_=np.minimum(*[np.linalg.norm(c-P['upperarm'+s]-np.array([sg*.02,0,-.08])*k_,axis=1) for s,sg in(('_l',1),('_r',-1))]); out=~(D[k+'|a_inside'][M['at']][f].min(1)>.5) if k+'|a_inside' in D.files else np.ones(len(f),bool); no=np.zeros(len(f),bool); j=np.nonzero((a_<.20*k_)&out&(lit[f]<=.004).all(1))[0]
    if not len(j): return no
    fn=unit(np.cross(M['v'][f[:,1]]-M['v'][f[:,0]],M['v'][f[:,2]]-M['v'][f[:,0]]))[j]; mine=D[k+'|part'][M['at']][f[j,0]]; covered=np.zeros(len(j),bool); far=np.zeros(len(j),bool)
    for y in cloth:
        G,h=UPF[y]; p_=D[y+'|part'][G['at']][h[:,0]]; o_=~(D[y+'|a_inside'][G['at']][h].min(1)>.5) if y+'|a_inside' in D.files else np.ones(len(h),bool); near=np.minimum(*[np.linalg.norm(G['v'][h[:,0]]-P['upperarm'+s],axis=1) for s in('_l','_r')])<.36*k_
        for p in np.unique(p_[near]):
            q=near&o_&(p_==p); i=(mine!=p) if y==k else np.ones(len(j),bool)
            if q.sum()<30 or p in UNDER or not i.any(): continue
            e=np.unique(np.round(G['v']*1e4).astype(np.int64),axis=0,return_inverse=True)[1].reshape(-1); w=h[o_&(p_==p)]; x=np.sort(np.r_[e[w][:,[0,1]],e[w][:,[1,2]],e[w][:,[2,0]]],1); lb=cc(coo_matrix((np.ones(len(x)),(x[:,0],x[:,1])),shape=(e.max()+1,)*2),directed=False)[1]; x=x[lb[x[:,0]]==np.bincount(lb[x[:,0]]).argmax()]; x,m_=np.unique(x,axis=0,return_counts=True); rim=np.isin(e,x[m_==1]); m_=[(P['upperarm'+s]+P['lowerarm'+s])/2 for s in('_l','_r')]; g_=G['v'][w[:,0]]; sleeves=min(((np.linalg.norm(g_-u,axis=1)<.13*k_)&(np.sign(u[0])*g_[:,0]>abs(u[0])+.02*k_)).sum() for u in m_)>20; deep=cKDTree(G['v'][rim]).query(c[j])[0]>.085 if rim.any() and not sleeves else np.ones(len(j),bool)          # through the armhole of a vest one sees what lies below it, through a sleeve nobody does
            z,n,ok,_=fg_order.Skin(G['v'],h[q],.006).above(c[j],.06); q=i&ok&(z<.0005)&((n*fn).sum(1)>.2)&deep; covered|=q
            for y_ in np.unique(mine[i]): far|=(mine==y_)&deep&(q[(mine==y_)&deep].mean()>.35 if ((mine==y_)&deep).any() else False)
    no[j[~(covered|far)]]=True;          # a shirt below a jacket: all of it stays away, also where the jacket lies in folds
    no.any() and say('   ',k,'seen only with a lifted arm:',int(no.sum()),'faces'); return no
UPF={k:(src[k],src[k]['f']) for k in cloth}
if RIG and cloth: X=lifts(); [src[k].__setitem__('up',np.concatenate([q[0] for q in lifted(k,src[k],X)],1)) for k in cloth]          # what is squeezed between arm and trunk opens as soon as somebody lifts the arm: the simple mesh has to be right there too
for k in cloth:                                                                          # faces with holes in the picture, and faces that nobody can ever see (inside of cloth)
    M=src[k]; al=picture(k+'_a') if I['slots'][k].get('alpha') else None; f=M['f']; n0=len(f)
    if al is not None: u=M['uv'][f].mean(1); f=f[al[np.clip(((1-u[:,1])*al.shape[0]).astype(int),0,al.shape[0]-1),np.clip((u[:,0]*al.shape[1]).astype(int),0,al.shape[1]-1)]>70]
    lit=shade(M['v'],M['n'],[(q['v'],q['f'],1.) for q in src.values()]+[(T['skin']['v'],T['skin']['f'],1.)],rounds=42,reach=30.,px=1000); LIT[k]=np.zeros(int(M['at'].max())+1); LIT[k][M['at']]=lit; seen=(lit[f]>.004).any(1); part=D[k+'|part'][M['at']]; out_=~(D[k+'|a_inside'][M['at']][f].min(1)>.5) if k+'|a_inside' in D.files else np.ones(len(f),bool); seen|=np.isin(part[f[:,0]],UNDER)|(out_&(M['v'][f][...,2].min(1)<HIP)); gone=hidden_buttons(k,dict(M,f=f),lit)|under_patches(k,dict(M,f=f),lit); seen&=~gone
    if RIG: seen|=under_arms(k,dict(M,f=f),lit)
    c_=M['v'][f].mean(1); p_=part[f[:,0]]
    for p in np.unique(p_):          # the edge of what stays lies a thumb's width deeper in the dark than what light reaches: in the opening of a shirt one saw its ragged line
        i,j=np.nonzero(~seen&~gone&(p_==p))[0],np.nonzero(seen&(p_==p))[0]
        if len(i) and len(j): seen[i[np.isfinite(cKDTree(c_[j]).query(c_[i],distance_upper_bound=.014)[0])]]=True
    f=f[seen];          # what is worn underneath stays whole, and around the hips everything stays: whoever sits down shows what the shirt covered
    src[k]=only(M,f); say(k,I['slots'][k].get('names',''),n0,'faces, open or never seen',n0-len(f))
FOLD=None
if RIG and cloth and opt.get('folds','1')!='0':                                          # folds in the clothes: the outermost cloth moves, the rest is painted further below
    try: FOLD=fg_folds.Folds(who,fg_folds.garments(D,I,dict(raw,flip=flip),P,fg_folds.wardrobe(who),who),P,sum(map(ord,who))); fg_folds.lay(FOLD,src,LIT,D,say,[int(p) for p,x in I['parts'].items() if 'shoe' in x or 'sock' in x])
    except Exception as e: import traceback; traceback.print_exc(); say('NO FOLDS:',repr(e)[:300]); FOLD=None
share=np.array([math.sqrt(len(src[k]['f']))*max(I['slots'][k].get('area',.3),.06)**.35 for k in cloth]) if cloth else np.zeros(0); share=share/max(share.sum(),1e-9)*float(opt.get('sewn',110000))*DETAIL          # layers lie a millimetre apart: flat triangles longer than a centimetre would cut through each other
def fewer(M,n,under):
    """one slot made simpler; what is worn underneath needs next to nothing"""
    u=np.isin(D[k+'|part'][M['at']],under)[M['f']].all(1); M2=dict(M,no=np.arange(len(M['v']))); q=[thin(dict(M2,f=M['f'][c]),m) for c,m in((~u,n),(u,2400*DETAIL)) if c.any()]; return only(M,np.concatenate([x['no'][x['f']] for x in q]))
for k,n in zip(cloth,share): T[k]=fewer(src[k],max(n,3500*DETAIL),UNDER); say('  ',k,len(src[k]['f']),'->',len(T[k]['f']))
for M in list(T.values())+list(src.values()): M.pop('up',None)
if cloth:                                                                                # the simple meshes lie in the same order as the fine ones: nothing worn below comes through
    pk=lambda M,k: dict(v=M['v'],n=M['n'],f=M['f'],at=M['at'],part=D[k+'|part'][M['at']].astype(int),inside=D[k+'|a_inside'][M['at']] if k+'|a_inside' in D.files else np.zeros(len(M['v'])))
    q=[{k:pk(M[k],k) for k in cloth} for M in(T,src)]; PAIRS=fg_order.order(*q,say)[2]; [T[k].__setitem__('v',q[0][k]['v']) for k in cloth]
    for a,b,c,d in PAIRS:                                                                # the tail of a shirt that is tucked into the trousers: nobody ever sees it, and it would come through the seat of somebody who sits
        if not(I['parts'][str(d)].endswith('_pants') and re.search('_(shirt|tee|knit)$',I['parts'][str(b)])): continue
        o=T[c]['v'][D[c+'|part'][T[c]['at']]==d]; turn_=lambda v:np.arctan2(v[:,0],v[:,1]-mid_)
        mid_=float(np.median(o[o[:,2]>np.quantile(o[:,2],.93)][:,1])); e_=np.linspace(-np.pi,np.pi,49); i=np.clip(np.digitize(turn_(o),e_)-1,0,47); top_=np.array([o[i==j,2].max() if (i==j).any() else -9. for j in range(48)]); v=T[a]['v']; low=(v[:,2]<top_[np.clip(np.digitize(turn_(v),e_)-1,0,47)]-.05)&(LIT[a][np.minimum(T[a]['at'],len(LIT[a])-1)]<.004)&(D[a+'|part'][T[a]['at']]==b); f=T[a]['f']; g=low[f].all(1)
        if g.any(): T[a]=only(T[a],f[~g]); say('   ',I['parts'][str(b)],'is tucked in: its tail goes,',int(g.sum()),'faces')
def skin_under(deep=.0035):
    """skin that goes on under a collar, a strip of buttons or a sleeve lies at least 3.5 mm below the cloth: with a tenth of a millimetre between them it came through as soon as a fold or a bone moved. Beside the edge of an opening, where it is seen, it stays as it is"""
    M=T['skin']; u,first,inv=np.unique(M['at'],return_index=True,return_inverse=True); inv=inv.reshape(-1); v=M['v'][first]; n=unit(Ns[u].astype(float)); push=np.zeros(len(v)); cov=np.zeros(len(v),bool)
    for k in cloth:
        G=T[k]; f=G['f']; p_=D[k+'|part'][G['at']][f[:,0]]; ok=~np.isin(p_,UNDER)
        if k+'|a_inside' in D.files: ok&=~(D[k+'|a_inside'][G['at']][f].min(1)>.5)
        for p in np.unique(p_[ok]):
            q=ok&(p_==p)
            if q.sum()<60: continue
            h,m,on,_=fg_order.Skin(G['v'],f[q],.004).above(v,.032); on&=((m*n).sum(1)>.3)&(h<.003); cov|=on; push=np.maximum(push,np.where(on,h+deep,0))
    low=v[:,2]<(P['head'][2]+.01 if RIG else 9.); op=np.nonzero(~cov&low)[0]; w=low*cov.astype(float)
    if len(op): w*=smooth(.003,.011,np.minimum(cKDTree(v[op]).query(v)[0],.02))
    push=np.clip(push*w,0,.007); e=inv[M['f']]; e=np.unique(np.sort(np.r_[e[:,[0,1]],e[:,[1,2]],e[:,[2,0]]],1),axis=0)
    for _ in range(2): q=push.copy(); np.maximum.at(q,e[:,0],.7*push[e[:,1]]); np.maximum.at(q,e[:,1],.7*push[e[:,0]]); push=np.maximum(push,q*w)
    M['v']=M['v']-(n*push[:,None])[inv]; say('    skin lies deeper under the cloth:',int((push>.0002).sum()),'of',int(cov.sum()),'points, most',round(1000*float(push.max()),1),'mm')
def inner_under(deep=.0009,most=.0027):
    """the back of a cloth stays below its own front: the inner side of a garment, and the back of a turned down collar, which no light reaches. Where something worn on top (the strap of an apron over a collar) presses the front down by a millimetre or two, the dark back came through as a ragged fleck. Beside the rims, where both sides meet and are seen, nothing moves"""
    from collections import Counter; told=Counter()
    for k in cloth:
        if k+'|a_inside' not in D.files: continue
        G=T[k]; f=G['f']; v=np.asarray(G['v'],float).copy(); lit=LIT[k][np.minimum(G['at'],len(LIT[k])-1)] if k in LIT else np.ones(len(v)); ins=(D[k+'|a_inside'][G['at']]>.5)|(lit<.22); part=D[k+'|part'][G['at']]; inner=ins[f].all(1); c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); same=np.unique(np.round(v*1e5).astype(np.int64),axis=0,return_inverse=True)[1].reshape(-1); n_=np.zeros((same.max()+1,3)); [np.add.at(n_,same[f[inner][:,i]],c[inner]) for i in range(3)]; n_=unit(n_)[same]
        for p in np.unique(part[f[:,0]]):
            a=f[(part[f[:,0]]==p)&~inner&(lit[f].mean(1)>.30)]; b=f[(part[f[:,0]]==p)&inner]
            if len(a)<60 or len(b)<60: continue
            S=fg_order.Skin(v,a,.003); i=np.unique(b); d,j=S.t.query(v[i],k=12,distance_upper_bound=.008,workers=2); ok=np.isfinite(d); t=S.J[np.where(ok,j,0)]; q=v[i][:,None]-v[S.f[t,0]]; h=(q*S.n[t]).sum(-1); r=v[i][:,None]-S.P[np.where(ok,j,0)]; side=np.linalg.norm(r-S.n[t]*(r*S.n[t]).sum(-1)[...,None],axis=-1); ok&=((S.n[t]*n_[i][:,None]).sum(-1)<-.3)&(side<.004)&(h<most)
            need=np.where(ok,h+deep,-1.); w=need.argmax(1); push=np.clip(need[np.arange(len(i)),w],0,.0036); rim=np.intersect1d(same[a],same[b]); r_=cKDTree(v[np.isin(same,rim)]).query(v[i])[0] if len(rim) else np.full(len(i),1.); push*=smooth(.0015,.006,np.minimum(r_,.02)); mv=-S.n[t[np.arange(len(i)),w]]*push[:,None]; to=np.zeros((same.max()+1,3)); cnt=np.zeros(same.max()+1); np.add.at(to,same[i],mv); np.add.at(cnt,same[i],1.); v[i]+=(to/np.maximum(cnt,1.)[:,None])[same[i]]; told[I['parts'][str(int(p))]]+=int((push>.0003).sum())
        G['v']=v
    say('    inner sides below their outer sides:',dict(told))
if cloth and opt.get('deeper','1')!='0': skin_under(); inner_under()
for k,n in(('things',12000),('glasses',5000),('mouth',5200)):
    if k in keys: T[k]=thin(source(k,sharp=k!='mouth'),n*DETAIL,wn=.03)
# ------------------------------------------------------------------ weights
if RIG:
    v,W,inv=carried('skin',T['skin']['at']); P=rg.settle(P,v,W); ref=[(v,W)]; WT={}; W=rg.limbs(v,W,P); n=Ns[np.unique(T['skin']['at'])]; Ls=rg.lids(v,n,Ls,W,P); skinW=(v,n,W,inv)
    for k in cloth+[k for k in('things','glasses','mouth') if k in T]:
        v,W,inv=carried(k,T[k]['at']); no=W.sum(1)<.3; has=~no
        if k=='mouth' and no.all(): up=v[:,2]>P['lip_corner_l'][2]; W[up,IX['head']]=1; W[~up,IX['jaw']]=1; no[:]=False
        if k=='mouth':                                                                   # the tongue lies on the floor of the mouth and goes down with the jaw
            tg=np.isin(D['mouth|part'][np.unique(T[k]['at'])],[int(q) for q,m_ in I['parts'].items() if 'tongue' in m_])
            if tg.any(): y=v[tg,1]; u=smooth(y.min(),y.min()+.6*np.ptp(y),y); W[tg]=0; W[tg,IX['jaw']]=.6+.4*u; W[tg,IX['head']]=.4-.4*u; no[tg]=False
        if k in('glasses',): W[:]=0; W[:,IX['head']]=1; no[:]=False
        if k.startswith('cloth') and has.any(): ref.append((v[has],W[has]))
        if no.any(): a,b=np.concatenate([r[0] for r in ref]),np.concatenate([r[1] for r in ref]); d,j=cKDTree(a).query(v[no],k=4); w=1/(d+.002); W[no]=(b[j]*w[...,None]).sum(1)/w.sum(1)[:,None]; say('   ',k,'takes the weights of',int(no.sum()),'points from what lies next to them')
        W=rg.limbs(v,W,P); g=inv[T[k]['f']]; W=rg.stiff(v,W,rg.pieces(len(v),g),.05 if k[0]=='c' else .016 if k=='mouth' else .11); WT[k]=(v,W); a,b=rg.four(W); T[k]['I'],T[k]['Q']=a[inv],b[inv]
    if cloth:                                                                            # every garment moves with the one it lies on: nothing below comes through when somebody sits down or lifts an arm
        have={(k,g):None for k in cloth for g in np.unique(D[k+'|part'][T[k]['at']])}; rank={x:0 for x in have}
        for _ in range(8): [rank.__setitem__((c,d),max(rank[(c,d)],rank[(a,b)]+1)) for a,b,c,d in PAIRS if b not in UNDER and rank[(a,b)]<7]
        for x in sorted(have,key=rank.get):
            k,g=x; low=[(a,b) for a,b,c,d in PAIRS if (c,d)==x and b not in UNDER]
            if not low: continue
            v,W=WT[k]; u,inv=np.unique(T[k]['at'],return_inverse=True); inv=inv.reshape(-1); mine=D[k+'|part'][u]==g; nn=np.zeros((len(u),3)); np.add.at(nn,inv,T[k]['n']); L_=[]
            for a,b in low: f=T[a]['f']; ia=np.unique(T[a]['at'],return_inverse=True)[1].reshape(-1)[f]; p_=D[a+'|part'][T[a]['at']]; ok=p_[f[:,0]]==b; ok&=~(D[a+'|a_inside'][T[a]['at']][f].min(1)>.5) if a+'|a_inside' in D.files else True; L_.append((WT[a][0],ia[ok],WT[a][1]))
            Y,t=fg_order.follow(L_,v[mine],unit(nn[mine])); t=t*rg.kin(W[mine],Y); W=W.copy(); W[mine]=W[mine]*(1-t[:,None])+Y*t[:,None]; g_=inv[T[k]['f']]; W=rg.stiff(v,W,rg.pieces(len(v),g_),.05); WT[k]=(v,W); a_,b_=rg.four(W); T[k]['I'],T[k]['Q']=a_[inv],b_[inv]; say('   ',I['parts'][str(g)],'moves with',[I['parts'][str(b)] for a,b in low],'%.0f %% of it'%(100*t.mean()))
    def skin_moves():
        """skin that goes on under a collar or a sleeve moves exactly with it"""
        v,n,W,inv=skinW
        if not cloth: return W
        a,b=np.concatenate([WT[k][0] for k in cloth]),np.concatenate([WT[k][1] for k in cloth]); d,j=cKDTree(a).query(v,k=3); w=1/(d+.001); near=(((a[j[:,0]]-v)*n).sum(1)>-.001)&(v[:,2]<P['head'][2]+.01); Y=(b[j]*w[...,None]).sum(1)/w.sum(1)[:,None]; u=(1-smooth(.004,.013,d[:,0]))*near*rg.kin(W,Y); return W*(1-u[:,None])+u[:,None]*Y
    v,n,_,inv=skinW; W=skin_moves(); a,b=rg.four(W); T['skin']['I'],T['skin']['Q']=a[inv],b[inv]; skI,skQ,skV=a,b,v; skT=cKDTree(v); lidT={s:np.nonzero(W[:,IX['lid_up'+s]]+W[:,IX['lid_low'+s]]>.02)[0] for s in('_l','_r')}
else: M=T['skin']; skV=M['v']
# ------------------------------------------------------------------ eyes: both show the same picture; its middle is the pupil, 1/2 is 100 degrees away from it, u points to the temple
def clear(u):
    """places of the eye picture that are cut out: the front of the glass body of the old eyes"""
    im=next((q for q in(cv2.imread(f,-1) for f in I['slots']['eyes'].get('images',[]) if os.path.exists(f)) if q is not None and q.ndim==3 and q.shape[2]==4),None)
    if im is None: return np.zeros(len(u),bool)
    h,w=im.shape[:2]; return im[np.clip(((1-u[:,1]%1)*h).astype(int),0,h-1),np.clip((u[:,0]%1*w).astype(int),0,w-1),3]<128
NATURE=.0061                                                                             # radius of an iris in metres: 5.6 to 6.4 mm in all grown-ups and children, whatever the size of the head
def eyes():
    own=I['slots']['eyes'].get('own')
    if own: (_,R,_),g=BALL['_r'],np.random.default_rng(5); ri=math.asin(min(own['iris']*.001/R,.9))/math.radians(100)/2; rp=math.asin(own['pupil']*.001/R)/math.radians(100)/2; big=ri; im=None
    else: im,ri,rp,big,R,g=old_eyes()
    S=2048; yy,xx=np.mgrid[0:S,0:S].astype(np.float32); a,b=(xx+.5)/S-.5,.5-(yy+.5)/S; rho=np.hypot(a,b)
    if own:                                                                              # out of the picture of the front of the eye, 24.8 mm wide (nose on the right), into the picture by angles
        O=cv2.GaussianBlur(picture('eyes_own'),(0,0),.6); n_=O.shape[0]; mm=R*1000*np.sin(np.minimum(rho*2,1.05)*math.radians(100)); hw=own['wide']/2-.25; mm=np.where(mm>hw,2*hw-mm,mm)/own['wide']; q=np.maximum(rho,1e-6); im=cv2.remap(O,((.5-a/q*mm)*n_-.5).astype(np.float32),((.5-b/q*mm)*n_-.5).astype(np.float32),cv2.INTER_LINEAR).astype(np.float32)
    else:
        im=cv2.resize(im,(S,S),interpolation=cv2.INTER_CUBIC); an=(np.arctan2(b,a)/(2*np.pi)+.5); po=g.normal(0,1,(192,1400)).astype(np.float32); po=np.concatenate([po]*3,1); fib=cv2.GaussianBlur(po,(0,0),sigmaX=1.1,sigmaY=17)*17+cv2.GaussianBlur(po[::-1],(0,0),sigmaX=3.2,sigmaY=26)*26; fib=fib[:,1400:2800]; fib/=fib.std(); t=np.clip((rho-rp)/(ri-rp),0,1); n=cv2.remap(fib,(an*1399).astype(np.float32),(t*191).astype(np.float32),cv2.INTER_LINEAR); ins=smooth(rp*.98,rp*1.10,rho)*(1-smooth(ri*.93,ri*1.02,rho)); gain=1+ins*(.17*np.clip(n,-2.2,2.6)+.10*np.exp(-((t-.30)/.10)**2)); ring=1-.42*np.exp(-((rho-ri*.985)/(ri*.055))**2); im=np.clip(im*(gain*ring)[...,None],0,255); im=np.where((rho<rp)[...,None],im*.35,im)
    return the_eyes(im,rho,ri,rp,big,R,g,S,xx,yy)
def old_eyes():
    """the picture of the eyes that brought none of their own: found on the eyeball itself"""
    v=raw['eyes']; tl,lv=corners('eyes'); f=lv[tl]; uv=D['eyes|uv_UV'].astype(float)[tl]; uv=uv-np.floor(uv.min((0,1))); c=picture('eyes_c'); (m,R,bul),sg=BALL['_r'],1; k=np.nonzero(v[f].mean(1)[:,0]*sg>0)[0]; A=np.linalg.norm(np.cross(v[f[k,1]]-v[f[k,0]],v[f[k,2]]-v[f[k,0]]),axis=1); g=np.random.default_rng(5); i=k[g.choice(len(k),420000,p=A/A.sum())]; b=g.dirichlet((1,1,1),len(i)); p=(v[f[i]]*b[...,None]).sum(1)-m; q=(uv[i]*b[...,None]).sum(1); h,w=c.shape[:2]; y=np.clip(((1-q[:,1])*h).astype(int),0,h-1); x=np.clip((q[:,0]*w).astype(int),0,w-1); ok=(p[:,1]>-.4*R)&~clear(q)
    r=np.linalg.norm(p,axis=1); ok&=r>.80*R; d=p[ok]/r[ok][:,None]; col=c[y[ok],x[ok]].astype(np.float32); tree=cKDTree(d); N=1024; yy,xx=np.mgrid[0:N,0:N]; a,b=(xx+.5)/N-.5,.5-(yy+.5)/N; rho=np.hypot(a,b)*2; th=np.minimum(rho,1.05)*math.radians(100); ph=np.arctan2(b,a); dr=np.stack([np.sin(th)*np.cos(ph),np.cos(th),np.sin(th)*np.sin(ph)],-1); im=np.zeros((N,N,3),np.float32); far=th<math.radians(98); dd,j=tree.query(dr[far],k=4,workers=2); ww=1/(dd+2e-4); im[far]=(col[j]*ww[...,None]).sum(1)/ww.sum(1)[:,None]; im[~far]=im[(th>math.radians(85))&far].mean(0)
    lum=im.mean(2); bins=np.arange(0,.40,.004); pr=np.array([lum[(rho/2>=e)&(rho/2<e+.004)].mean() for e in bins]); white=np.median(pr[(bins>.21)&(bins<.30)]); iris=np.median(pr[(bins>.075)&(bins<.115)]); k=np.nonzero((pr>(white+iris)/2)&(bins>.10))[0]; ri=float(bins[k[0]]+.002) if len(k) and white>iris*1.12 else .148; ri=ri if .115<ri<.185 else .148; dark=np.nonzero(pr>iris*.55)[0]; rp=float(np.clip(bins[dark[0]] if len(dark) else .05,.03,.075)) if iris>18 else .055
    rn=math.asin(min(NATURE/R,.9))/math.radians(100)/2; big=ri*1.0
    if ri>rn*1.06:                                                                       # the iris of the old eyes is too large (it looks like a doll): the picture is drawn together to the size of nature
        q=np.where(rho/2<rn,rho/2*ri/rn,ri+(rho/2-rn)*(.36-ri)/(.36-rn)); q=np.where(rho/2>.36,rho/2,q); z=q/np.maximum(rho/2,1e-6); im=cv2.remap(im,((.5+a*z)*N-.5).astype(np.float32),((.5-b*z)*N-.5).astype(np.float32),cv2.INTER_LINEAR); rp=float(np.clip(rp*rn/ri,.022,.05)); ri=rn
    return im,ri,rp,big,R,g
def the_eyes(im,rho,ri,rp,big,R,g,S,xx,yy):
    wet=(xx<.075*S)&(yy>.925*S); im[wet]=(205,150,138); im=(im+.5).astype(np.uint8); ro=.055+.10*smooth(ri*1.0,ri*1.35,rho)+.05*(cv2.GaussianBlur(g.normal(0,1,(S//4,S//4)).astype(np.float32),(0,0),5)*8).repeat(4,0).repeat(4,1)*(rho>ri)*.4; ro[wet]=.06
    w=cv2.GaussianBlur(g.normal(0,1,(512,512)).astype(np.float32),(0,0),4)*10; gx,gy=np.gradient(w,axis=1),np.gradient(w,axis=0); e=smooth(ri*1.05,ri*1.4,cv2.resize(rho,(512,512))); nm=unit(np.stack([-gx*.05*e,-gy*.05*e,np.ones_like(w)],-1)); INFO['eyes']=dict(middle=[.5,.5],iris=round(ri,4),pupil=round(rp,4),radius_mm=round(R*1000,2),degrees_at_half=100,temple='u grows towards the temple on both eyes',wet_edge='the corner u<.075 v<.075 holds the moist edge of the lower lid'); say('eyes: iris',round(ri,4),'was',round(big,4),'pupil',round(rp,4))
    TH=np.radians([0,2.5,5,8,11,14,17,20,23,26,28.5,31,34,38,43,49,56,64,73,82,91,100]); n_=40; Vs,Us,Ns_,Fs_,Is,Qs=[],[],[],[],[],[]; nv=0; rc,rl=.65,.49
    for s,sg in(('_l',-1),('_r',1)):
        c0,R,bul=BALL[s]; rr=np.sin(TH); cap=np.where(rr<rl,np.sqrt(np.maximum(rc**2-rr**2,0))-math.sqrt(rc**2-rl**2)-np.sqrt(1-np.minimum(rr,rl)**2)+math.sqrt(1-rl**2),0)*(TH<1); r=R+bul*np.maximum(cap,0)/cap[0]; ph=np.arange(n_+1)/n_*2*np.pi; th_=TH[:,None]; dirs=np.stack([np.sin(th_)*np.cos(ph)*sg,np.cos(th_)*np.ones_like(ph),np.sin(th_)*np.sin(ph)],-1); v=(c0+dirs*r[:,None,None]).reshape(-1,3); uv=np.stack([.5+.5*th_/math.radians(100)*np.cos(ph),.5+.5*th_/math.radians(100)*np.sin(ph)],-1).reshape(-1,2); i=np.arange(len(TH)-1)[:,None]*(n_+1)+np.arange(n_); q=np.stack([i,i+n_+1,i+n_+2,i+1],-1).reshape(-1,4); fc=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; ok=np.linalg.norm(np.cross(v[fc[:,1]]-v[fc[:,0]],v[fc[:,2]]-v[fc[:,0]]),axis=1)>1e-12; fc=fc[ok]; o=(np.cross(v[fc[:,1]]-v[fc[:,0]],v[fc[:,2]]-v[fc[:,0]])*(v[fc[:,0]]-c0)).sum(1)<0; fc[o]=fc[o][:,[0,2,1]]
        dr_=np.gradient(r,TH); tn=np.stack([np.cos(th_)*np.cos(ph)*sg,-np.sin(th_)*np.ones_like(ph),np.cos(th_)*np.sin(ph)],-1); nn=unit(dirs*r[:,None,None]-tn*dr_[:,None,None]).reshape(-1,3); Vs.append(v); Us.append(uv); Ns_.append(nn); Fs_.append(fc+nv); nv+=len(v); Is.append(np.tile([IX['eye'+s],0,0,0],(len(v),1))); Qs.append(np.tile([1.,0,0,0],(len(v),1)))
        L=Ls[0 if s=='_l' else 1]; x=np.linspace(L.x0+.0007,L.x1-.0005,26); e=L.low(x)                              # the moist edge between eye and lower lid
        def on(x,e,h): y=np.cos(e); z=np.sin(e); ri_=np.sqrt(np.maximum(R*R-x*x,1e-8)); d=np.stack([x,ri_*y,ri_*z],1); th=np.arccos(np.clip(d[:,1]/R,-1,1)); return c0+d*((np.interp(th,TH,r)+h)/R)[:,None]
        p=[on(x,e+.022,.00003),on(x,e+.005,.00014),on(x,e-.014,.00022)]; n0=unit(p[0]-c0); nq=[n0,unit(n0+[0,.1,.55]),unit(n0*.5+[0,.15,.9])]; v=np.concatenate(p); m_=len(x); a=np.arange(m_-1); fc=np.concatenate([np.stack([i*m_+a,i*m_+a+1,(i+1)*m_+a+1],1) for i in(0,1)]+[np.stack([i*m_+a,(i+1)*m_+a+1,(i+1)*m_+a],1) for i in(0,1)]); nn=np.concatenate(nq); o=(np.cross(v[fc[:,1]]-v[fc[:,0]],v[fc[:,2]]-v[fc[:,0]])*nn[fc[:,0]]).sum(1)<0; fc[o]=fc[o][:,[0,2,1]]; j=lidT[s][cKDTree(skV[lidT[s]]).query(on(x,e-.05,.0008))[1]]; Vs.append(v); Ns_.append(nn); Us.append(np.stack([np.tile(np.linspace(.015,.06,m_),3),np.repeat([.05,.035,.02],m_)],1)); Fs_.append(fc+nv); nv+=len(v); Is.append(np.tile(skI[j],(3,1))); Qs.append(np.tile(skQ[j],(3,1)))
    return dict(v=np.concatenate(Vs),uv=np.concatenate(Us),n=np.concatenate(Ns_),f=np.concatenate(Fs_),I=np.concatenate(Is),Q=np.concatenate(Qs)),im,(nm*[127.5,-127.5,127.5]+128).clip(0,255).astype(np.uint8),ro
if RIG: T['eyes'],eye_c,eye_n,eye_r=eyes()
else: M=source('eyes','UV'); T['eyes']=only(M,M['f'][~clear(M['uv'][M['f']].mean(1))]); eye_c=picture('eyes_c'); eye_n=np.full((64,64,3),(128,128,255),np.uint8); eye_r=np.full((1024,1024),.10)
def mend(G):
    """strips that have next to no room in the picture (the edge with the buttons) take the cloth that lies next to them"""
    v,f,uv=G['v'].astype(float),G['f'],G['uv'].astype(float); e1,e2=v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]; a=np.linalg.norm(e1,axis=1); t1=e1/np.maximum(a,1e-9)[:,None]; b=(e2*t1).sum(1); n=np.cross(e1,e2); w=np.linalg.norm(n,axis=1); c=w/np.maximum(a,1e-9); n/=np.maximum(w,1e-12)[:,None]; t2=np.cross(n,t1); ok=(a>1e-6)&(c>1e-6)
    ja=(uv[f[:,1]]-uv[f[:,0]])/np.maximum(a,1e-6)[:,None]; jb=(uv[f[:,2]]-uv[f[:,0]]-ja*b[:,None])/np.maximum(c,1e-6)[:,None]; x,y,z=(ja*ja).sum(1),(ja*jb).sum(1),(jb*jb).sum(1); lo=np.sqrt(np.maximum((x+z)/2-np.sqrt(((x-z)/2)**2+y*y),0)); o=np.argsort(lo); q=np.cumsum(w[o]); m=lo[o][np.searchsorted(q,q[-1]/2)]; bad=ok&(lo<.13*m); good=np.nonzero(ok&(lo>.4*m))[0]
    if not bad.any() or w[bad].sum()>.2*w.sum(): return 0
    C=v[f].mean(1); T_=np.nonzero(bad)[0]; g=good[cKDTree(C[good]).query(C[T_],k=8)[1]]; j=g[np.arange(len(T_)),np.argmax((n[g]*n[T_][:,None]).sum(2)>.4,1)]; X=v[f[T_]]-v[f[j,0]][:,None]; dU=(X*t1[j][:,None]).sum(2)[...,None]*ja[j][:,None]+(X*t2[j][:,None]).sum(2)[...,None]*jb[j][:,None]; dU*=np.minimum(1.,.006/np.maximum(np.linalg.norm(dU,axis=2),1e-9))[...,None]; U=uv[f[j,0]][:,None]+dU; i=f[T_].reshape(-1); nv=len(v)
    for k,x in list(G.items()):
        if k!='f' and isinstance(x,np.ndarray) and len(x)==nv: G[k]=np.concatenate([x,x[i]])
    G['uv'][nv:]=np.clip(U.reshape(-1,2),.001,.999); f=f.copy(); f[T_]=np.arange(len(i)).reshape(-1,3)+nv; G['f']=f; G['own']=~bad; return len(T_)          # own: only these faces may paint the picture (light, relief); the others only borrow from it
for k in cloth:
    n=mend(T[k]); n and say('   ',k,'strips without room in the picture take the cloth beside them:',n,'faces')
# ------------------------------------------------------------------ hair
SK=fh.Skin(raw['skin'],Fs,Ns); lin=lambda c:linear(np.asarray(c,float)/255.)
def strands(h,m):
    q=hairs[h]; X,R,ok=fh.even(q['n'],q['p'],q['r'],m); L=np.linalg.norm(np.diff(X,axis=1),axis=2).sum(1); g=rnd; n=len(X); mel=float(q.get('mel',.6)); mel=mel*(1+g.normal(0,.10,n)+(.10*np.clip(q['shade'][ok],-2,2) if q['shade'] is not None else 0)); C=fh.melanin(np.clip(mel,.02,.985),float(q.get('red',.3))); w=g.random(n)<float(q.get('grey',0)); C[w]=np.array([.56,.54,.50])*g.uniform(.75,1.1,(int(w.sum()),1)); C=np.stack([C*.88,C*1.14],1); k=L>.0015; hi=.00009 if 'far' not in q['name'] or n>9000 else .00045; return X[k],np.clip(R[k]*(1 if hi<1e-4 else 1.6),.00002,hi),C[k],L[k]          # far: few thick hairs stand for many
kind=lambda q:'brows' if re.search('brow',q['name'].lower()) else 'lashes' if 'lash' in q['name'].lower() else 'fuzz' if re.search('fuzz|vellus|peach|arm|down',q['name'].lower()) else 'beard' if re.search('beard|mous|stubb|goat',q['name'].lower()) else 'hair'
groups={}; [groups.setdefault(kind(q),[]).append(h) for h,q in hairs.items()]; say('hairs',{k:[(hairs[h]['name'],len(hairs[h]['n']),round(float(hairs[h].get('mel',0)),2)) for h in v] for k,v in groups.items()}); HAIR=[]
S=[(h,k,)+strands(h,24 if k=='hair' else 12) for k in('hair','beard') for h in groups.get(k,[])]; S=[q for q in S if len(q[2])>8]; baby=lambda q:'babyhair' in hairs[q[0]]['name']
shorn={q[0] for q in S if q[1]=='hair' and not baby(q) and np.median(q[5])<.0048}          # a head shaved to 3 or 4 mm is skin with a shade and a fine grain: locks would lie on it like single dashes, and the long fine hairs of the hairline like a line drawn with a felt pen
if shorn: HAIR+=[('shorn',)+q[2:] for q in S if q[0] in shorn]; S=[q for q in S if q[0] not in shorn and not baby(q)]; say('shaved: hairs drawn on the skin, no locks',[len(q[4]) for q in HAIR])
if S:
    vol=None; ln=np.array([np.median(q[5]) for q in S]); mass=np.array([len(q[2])**.55*max(float(l),.004)**.45*(1 if q[1]=='hair' else .55) for q,l in zip(S,ln)]); longest=max(ln); cw,ch,cols=(128,512,32) if longest>.10 else (128,256,32); rows=2048//ch; rows*=2 if DETAIL>1 else 1; at=fh.Atlas(cols,rows,cw,ch); cells=np.maximum((mass/mass.sum()*cols*rows).astype(int),6); cells[np.argmax(cells)]-=max(cells.sum()-cols*rows,0); total=float(opt.get('hair',1500))*DETAIL; big=[q for q in S if q[1]=='hair']
    for (h,k,X,R,C,L),n in zip(S,cells):
        X=X.reshape(len(L),-1,3); shaved=k=='hair' and np.median(L)<.0075; X,R=(X[:,:15],R.reshape(len(L),-1)[:,:15]*.8) if shaved else (X,R)          # a shaved head is mostly painted on the skin; a thin, very short layer gives the outline
        v_=fh.Volume(X,R) if k=='hair' else None; w=(.0010,.0085) if np.median(L)>.10 else (.0009,.0062); w=w if k=='hair' else (.0006,.0032); T.setdefault('hair_',[]).append((h,k,fh.cards(X,R,C,max(int(total*(.45 if shaved else 1.)*mass[[q[0] for q in S].index(h)]/mass.sum()),12),at,int(n),SK,v_,seed=len(HAIR)+2,wide=w,cover=2.3,loose=.025,step=.012 if np.median(L)>.10 else .009,most=16 if np.median(L)>.10 else 5,most_tri=14000 if shaved else None,name=hairs[h]['name']))); HAIR.append((k,X,R,C,L))
    q=T.pop('hair_'); n=np.cumsum([0]+[len(x[2]['v']) for x in q]); G={k:np.concatenate([x[2][k] for x in q]) for k in('v','n','uv','col','root')}; G['f']=np.concatenate([x[2]['f']+a for x,a in zip(q,n)]); T['hair']=G; hair_pic=at.finish(rough=.40)
    if RIG:
        I_,Q_=np.zeros((len(G['v']),4),np.int32),np.zeros((len(G['v']),4)); I_[:,0]=IX['head']; Q_[:,0]=1
        for (h,k,x),a,b in zip(q,n,n[1:]):
            if k=='beard': j=skT.query(G['root'][a:b])[1]; I_[a:b],Q_[a:b]=skI[j],skQ[j]
            else: z=G['v'][a:b,2]; u=.72*(1-smooth(P['spine_05'][2]+.02,P['neck_02'][2]+.015,z)); I_[a:b,1]=IX['spine_05']; I_[a:b,2]=IX['neck_02']; Q_[a:b,0]=1-u; Q_[a:b,1]=u*.65; Q_[a:b,2]=u*.35
        G['I'],G['Q']=I_,Q_
for k,(cells,grid,count,wide,m) in dict(brows=(128,(16,8,64,128),150,(.0006,.0022),8)).items():
    if k in groups:
        q=[strands(h,m) for h in groups[k]]; X,R,C,L=[np.concatenate([x[i] for x in q]) for i in range(4)]; at=fh.Atlas(*grid); G=fh.cards(X,R,C,int(count*max(DETAIL,.5)),at,cells,SK,None,wide=wide,step=.0024,most=4,lift=.00022,cover=1.25,boost=1.15,loose=0,arch=.10,name=k); T[k]=G; brow_pic=at.finish(rough=.48,dark=.25); HAIR.append((k,X,R,C,L))
        if RIG: j=skT.query(G['root'])[1]; G['I'],G['Q']=skI[j],skQ[j]
if RIG:
    dark=float(np.clip(max([float(q.get('mel',.6)) for q in hairs.values()] or [.6])+.22,.55,.97)); dark=max(dark,.80) if age<50 else dark; at=fh.Atlas(16,8,64,128); X,R=[np.concatenate(z) for z in zip(*[fh.lashes(L,sg,woman,rnd) for L,sg in zip(Ls,(-1,1))])]; C=fh.melanin(np.clip(dark+rnd.normal(0,.03,len(X)),.3,.985),.3); C=np.stack([C,C*1.1],1); G=fh.cards(X,R,C,124,at,128,None,None,up=lambda c:np.array([0,-.55,.83]),wide=(.0006,.0019),step=.0022,most=5,lift=0,cover=.0,boost=1.25,loose=0,arch=.05,tilt=.2,feel=(1.6,1.,.6,.5,0),name='lashes'); T['lashes']=G; lash_pic=at.finish(rough=.35,dark=.0,bend=.4)
    I_,Q_=np.zeros((len(G['v']),4),np.int32),np.zeros((len(G['v']),4))
    for s,sg in(('_l',-1),('_r',1)): k=G['root'][:,0]*sg>0; j=lidT[s][cKDTree(skV[lidT[s]]).query(G['root'][k])[1]]; I_[k],Q_[k]=skI[j],skQ[j]
    _,a,b=np.unique(G['num'],return_index=True,return_inverse=True); G['I'],G['Q']=I_[a][b.reshape(-1)],Q_[a][b.reshape(-1)]
elif 'lashes' in keys: T['lashes']=source('lashes','UV'); c=picture('lashes_c'); a=picture('lashes_a'); a=a if a.ndim==2 else a[...,0]; lash_pic=(np.dstack([c,a]),np.full((64,64,3),(128,128,255),np.uint8),np.full((64,64,3),(255,120,0),np.uint8))
# ------------------------------------------------------------------ light that reaches every place, tangents, pictures
say('triangles',{k:len(T[k]['f']) for k in ORDER if k in T},'together',sum(len(T[k]['f']) for k in ORDER if k in T)); solid=[(T[k]['v'],T[k]['f'],1.) for k in ORDER if k in T and k not in('hair','brows','lashes','glasses')]; soft_=[(T['hair']['v'],T['hair']['f'],.55)] if 'hair' in T else []; occ={}
for k in ORDER:
    if k not in T: continue
    G=T[k]
    if k in('hair','brows','lashes'): G['t']=tangents(G['v'],G['n'],G['uv'],G['f']); continue
    o=shade(G['v'],G['n'],solid+soft_,rounds=80 if k!='eyes' else 48,reach=.085 if k!='eyes' else .02,px=1100 if k!='eyes' else 700); occ[k]=np.clip(o,0,1)**(1. if k!='skin' else .9); G['t']=tangents(G['v'],G['n'],G['uv'],G['f'])
if RIG and 'mouth' in T:                                                                  # what the closed mouth hides is dark only until somebody speaks
    X=rg.move(P,*rg.face(P,lid=[l.angle for l in Ls],jaw=.85)); Y={k:rg.bend(T[k]['v'],T[k]['n'],T[k]['I'],T[k]['Q'],P,X) for k in('skin','mouth')}; near=np.linalg.norm(T['skin']['v']-(P['lip_up']-[0,.02,.01]),axis=1)<.055; w=[(Y[k][0],T[k]['f'],1.) for k in Y]; o=shade(Y['mouth'][0],Y['mouth'][1],w,rounds=60,reach=.07,px=900); occ['mouth']=np.clip(np.maximum(occ['mouth'],.10+.90*o),0,1); o=shade(Y['skin'][0][near],Y['skin'][1][near],w,rounds=60,reach=.07,px=900); occ['skin'][near]+=.6*np.maximum(o-occ['skin'][near],0)
if RIG and cloth:                                                                        # the shade of the armpit is that of a hanging arm: with a lifted one it would be a black patch
    Y=[{k:rg.bend(T[k]['v'],T[k]['n'],T[k]['I'],T[k]['Q'],P,X) for k in cloth+['skin']} for X in lifts()]; r_=lambda v:np.minimum(np.linalg.norm(v-P['upperarm_l'],axis=1),np.linalg.norm(v-P['upperarm_r'],axis=1))/k_
    for k in cloth+['skin']:
        r=r_(T[k]['v']); u=np.nonzero(r<.30)[0]
        if len(u)<3: continue
        o=np.max([shade(y[k][0][u],y[k][1][u],[(y[q][0],T[q]['f'],1.) for q in y],rounds=60,reach=.085,px=900) for y in Y],0); occ[k][u]+=.7*(1-smooth(.20,.30,r[u]))*np.maximum(np.clip(o,0,1)-occ[k][u],0)
say('light and tangents done')
def baked(x):
    """where Blender has painted anything: normals are one long there"""
    o=np.zeros(x.shape[:2],np.uint8)
    for a in range(0,len(x),256): q=x[a:a+256].astype(np.float32)/32767.5-1; q=(q*q).sum(2); o[a:a+256]=(q>.6)&(q<1.5)
    return o
def real(x): h=len(x); return ((ok_ if h==len(ok_) else cv2.resize(ok_*255,(h,h),interpolation=cv2.INTER_AREA)>=254)&(x.max(2)>0)).astype(np.uint8)
def complexion(im,M,on):
    """the picture of the skin is dark and red under the hair, as if somebody had painted hair on it. Real skin there never sees the sun: as light as the forehead, a little paler. And ears that are redder than the cheeks look like a cold"""
    v,uv=M['v'],M['uv']; e=(P['eye_l']+P['eye_r'])/2; q=v-e; ax=np.abs(q[:,0]); at_=lambda m:np.median(im[np.clip(((1-uv[m,1])*S).astype(int),0,S-1),np.clip((uv[m,0]*S).astype(int),0,S-1)],0); fore=(ax<.030)&(q[:,2]>.034)&(q[:,2]<.056)&(q[:,1]>-.02); cheek=(ax>.030)&(ax<.050)&(q[:,2]<-.030)&(q[:,2]>-.058)&(q[:,1]>-.032)
    if fore.sum()<9 or cheek.sum()<9: say('no forehead or cheek found: scalp and ears stay as they are'); return False
    F_,K_=at_(fore),at_(cheek); roots=[X[:,0] for kd,X,R,C,L in HAIR if kd in('hair','shorn')]
    if roots:
        X=np.concatenate(roots); d=on.shade(X); d*=max(1.,9000/len(X))**1.2; dm=np.quantile(d[d>.05],.6) if (d>.05).any() else 1.; a=cv2.resize(1-np.exp(-d/max(dm,.25)*2.2),(S,S),interpolation=cv2.INTER_LINEAR); a=smooth(.06,.50,a).astype(np.float32); hd=M['f'][(q[M['f']][...,2]>.045).all(1)]; A_=lambda x:np.linalg.norm(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]),axis=1).sum(); U3=np.c_[uv,np.zeros(len(uv))]; mm=math.sqrt(A_(U3[hd])/max(A_(v[hd]),1e-9))*S/1000 if len(hd) else 1.
        # everything from here on is counted at the points of the skin, in space: the picture is cut into pieces, and pieces that lie side by side there are not neighbours on the head
        _,wk=np.unique(np.round(v*1e5),axis=0,return_inverse=True); wk=wk.reshape(-1); nw=int(wk.max())+1; cn=np.bincount(wk,minlength=nw); mean=lambda x:np.bincount(wk,x,minlength=nw)/cn; pv=lambda x:mean(x[np.clip(((1-uv[:,1])*S).astype(int),0,S-1),np.clip((uv[:,0]*S).astype(int),0,S-1)].astype(np.float64)); Q=np.stack([mean(v[:,i]) for i in range(3)],1); fw=wk[M['f']]; fn=np.cross(Q[fw[:,1]]-Q[fw[:,0]],Q[fw[:,2]]-Q[fw[:,0]]); N=np.stack([np.bincount(fw.ravel(),np.repeat(fn[:,i],3),minlength=nw) for i in range(3)],1); N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-15); hz=np.nonzero(Q[:,2]>e[2]-.17)[0]; t_=cKDTree(np.c_[Q,N*.012][hz])
        def grow(x,r,top):                                                               # the largest (or smallest) number within r metres
            o=x.copy(); o[hz]=[(x[hz[j]].max() if top else x[hz[j]].min()) if j else x[hz[i]] for i,j in enumerate(t_.query_ball_point(t_.data,r))]; return o
        av=pv(a); av=np.maximum(av,grow(grow(av,.020,True),.014,False))                    # thin hair: between the few roots as well, and a little beyond the hairline
        dome=smooth(.055,.075,q[:,2]+.9*np.maximum(-q[:,1]-.035,0))                       # the crown and the sides of the head. Whoever has lost his hair there still has it on the photograph of the skin: brown from above
        for sd in(-1,1):
            z=(v[:,0]*sd>.04)&(q[:,2]>-.060)&(q[:,2]<.035)&(q[:,1]<-.040)&(q[:,1]>-.130)
            if z.sum()>=20: xm=np.quantile(ax[z],.995); c0=np.median(q[z&(ax>xm-.006)][:,1:],0); r=np.hypot(q[:,1]-c0[0],q[:,2]-c0[1]); n_=(v[:,0]*sd>.04)&(r>.044)&(r<.060); sd_=np.median(ax[n_]) if n_.any() else xm-.02; dome*=1-smooth(sd_-.001,sd_+.003,ax)*(1-smooth(.040,.050,r))*(v[:,0]*sd>.04)          # not the ears
        lw=np.array([.30,.59,.11],np.float32); o_=okc.astype(np.float32); lum=np.min([cv2.GaussianBlur((im[...,:3]@lw)*o_,(0,0),g_)/np.maximum(cv2.GaussianBlur(o_,(0,0),g_),1e-3) for g_ in(max(1.5,3.*mm),max(.8,1.1*mm))],0); bv=mean(dome)*smooth(.97,.86,pv(lum)/max(float(F_@lw),1e-3)); say('scalp without hair, painted dark on the photograph: %.1f %% of the points of the head'%(100*float((bv>np.maximum(av,.5))[hz].mean()))); av=np.maximum(av,bv); a,m2=spread(uv,M['f'],av[wk],S); a=np.clip(margin(a,m2,8),0,1); a=(a if a.ndim==3 else a[...,None])[...,:1].astype(np.float32)
        g=cv2.GaussianBlur(rnd.normal(0,1,(S,S)).astype(np.float32),(0,0),1.3); g=1+.030*g[...,None]/max(float(g.std()),1e-6); im[...,:3]=im[...,:3]*(1-a)+a*g*(F_*np.array([.985,1.0,1.015])).astype(np.float32)
    w=np.zeros(len(v))
    for sd in(-1,1):
        z=(v[:,0]*sd>.04)&(q[:,2]>-.060)&(q[:,2]<.035)&(q[:,1]<-.040)&(q[:,1]>-.130)
        if z.sum()<20: continue
        xm=np.quantile(ax[z],.995); c0=np.median(q[z&(ax>xm-.006)][:,1:],0); r=np.hypot(q[:,1]-c0[0],q[:,2]-c0[1]); near=(v[:,0]*sd>.04)&(r>.044)&(r<.060); side=np.median(ax[near]) if near.any() else xm-.02; w=np.maximum(w,smooth(side+.0010,side+.0060,ax)*(1-smooth(.036,.046,r))*(v[:,0]*sd>.04))
    if (w>.8).sum()>20:
        E_=at_(w>.8); k=np.clip(K_*np.array([.985,.945,.92])/np.maximum(E_,1e-3),.85,1.35); b,mm=spread(uv,M['f'],w,S); b=np.clip(margin(b,mm,8)[...,:1],0,1); im[...,:3]*=1+(k-1).astype(np.float32)*b.astype(np.float32); say('ears',(E_*255).astype(int).tolist(),'cheek',(K_*255).astype(int).tolist(),'taken by',k.round(2).tolist())
    np.clip(im,0,1,out=im); return float(F_@np.array([.30,.59,.11]))<.46
def even(im,M,ok):
    """the photograph of a dark skin was taken with lamps: arms and chest far lighter than face and hands, with stains of shade. There the wide colour comes from face and hands, stains of a finger's width nearly go, everything finer stays"""
    v,uv=M['v'],M['uv']; e=(P['eye_l']+P['eye_r'])/2; q=v-e; at_=lambda m:np.median(im[np.clip(((1-uv[m,1])*S).astype(int),0,S-1),np.clip((uv[m,0]*S).astype(int),0,S-1)],0); ax=np.abs(q[:,0]); face=((ax>.028)&(ax<.052)&(q[:,2]<-.026)&(q[:,2]>-.050)&(q[:,1]>-.036))|((ax<.030)&(q[:,2]>.030)&(q[:,2]<.052)&(q[:,1]>-.02))
    if face.sum()<9: return
    F_=at_(face); w=smooth(-.128,-.150,q[:,2]); goal=np.tile(F_,(len(v),1)); hands=np.zeros(len(v),bool)
    for s in('_l','_r'):
        a,b,c_=P['upperarm'+s],P['lowerarm'+s],P['hand'+s]; d=(c_-b)/np.linalg.norm(c_-b); t=(v-b)@d; r=np.linalg.norm(v-b-np.outer(t,d),axis=1); L=np.linalg.norm(c_-b); m=(t>-.02)&(r<.085)&(np.sign(v[:,0])==np.sign(c_[0])); back=(t>L+.02)&(t<L+.085)&(r<.075)&(np.sign(v[:,0])==np.sign(c_[0])); hands|=back
        if back.sum()<9: continue
        H_=at_(back); k=np.clip(t/L,0,1)[:,None]; inner=np.clip(-(v-b-np.outer(t,d))[:,0]*np.sign(c_[0])/.04,-1,1)[:,None]; goal[m]=((F_*(1-k)+H_*k)*(1+.05*inner))[m]; w[(t>L-.035)&(r<.10)&(np.sign(v[:,0])==np.sign(c_[0]))]*=(1-smooth(L-.035,L+.004,t))[(t>L-.035)&(r<.10)&(np.sign(v[:,0])==np.sign(c_[0]))]
    w*=smooth(P['pelvis'][2]-.25,P['pelvis'][2]-.10,v[:,2])+hands*0.; f=M['f']; A_=lambda x:np.linalg.norm(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]),axis=1).sum(); U3=np.c_[uv,np.zeros(len(uv))]; g=f[(w[f]>.5).all(1)]
    if len(g)<50: return
    mm=math.sqrt(A_(U3[g])/max(A_(v[g]),1e-9))*S/1000; o_=ok.astype(np.float32); B=lambda s:cv2.GaussianBlur(im*o_[...,None],(0,0),max(.8,s*mm))/np.maximum(cv2.GaussianBlur(o_,(0,0),max(.8,s*mm)),1e-3)[...,None]; a,b=B(2.6),B(30.); wm,m2=spread(uv,f,w,S); wm=np.clip(margin(wm,m2,8)[...,:1],0,1).astype(np.float32); lw=np.array([.30,.59,.11],np.float32); z=(wm[...,0]>.8)&(o_>0); st=float(np.std(np.log(np.maximum(a[z]@lw,.01)/np.maximum(b[z]@lw,.01)))); off=float(np.log(np.median(im[z]@lw)/float(F_@lw)))
    say('arms and chest: stains %.3f, lighter than the face by %.2f (%.2f px per mm)'%(st,off,mm))
    if float(F_@lw)>.46: return                                                          # a light skin reddens and pales by itself: that belongs to it
    gm=np.zeros((S,S,3),np.float32)
    for k in range(3): x,m2=spread(uv,f,goal[:,k],S); gm[...,k]=margin(x,m2,8)[...,0]
    r_=(im@lw)[...,None]/np.maximum(a@lw,.02)[...,None]; new=gm*r_**.70*(im/np.maximum(a,.02)/np.maximum(r_,.05))**.30*(a/np.maximum(b,.02))**.22; im[...]=im*(1-wm)+np.clip(new,0,1)*wm; say('arms and chest have the colour of face and hands now')
def wardrobe():
    """garment -> the cloth it is made of, from the wardrobe (gp_wear.py)"""
    d=dict(tee='jersey',shirt='linen',jacket='twill',pants='twill',knit='knit',fleece='fleece',blazer='suiting'); o={}
    try:
        import importlib.util; os.environ.setdefault('GP_WEAR','all'); q=importlib.util.spec_from_file_location('gp_wear',next(p for p in(B+'/py/gp_wear.py',os.path.dirname(os.path.abspath(__file__))+'/gp/gp_wear.py') if os.path.exists(p))); m=importlib.util.module_from_spec(q); q.loader.exec_module(m); o={who+'_'+q:g.get('stuff',d[g['kind']]) for g in m.WEAR[who]['wear'] if g['kind'] in d for q in((g['kind'],'jacket') if g['kind'] in('blazer','fleece') else (g['kind'],))}
    except Exception as e: say('nothing known about the cloth:',repr(e)[:160])
    return o
STUFF=wardrobe()
SHORN=.30
def tint(im,a,c,m=.65):
    a=m*a.astype(np.float32)
    for q in range(3): im[...,q]*=1-a; im[...,q]+=float(c[q])*a
for k in ORDER:
    if k not in T or k in('eyes','hair','brows','lashes'): continue
    G=T[k]; x=np.ascontiguousarray(picture(k+'_n')); ok_=baked(x); x=cv2.GaussianBlur(margin(x,ok_,6,(32768,32768,32768)),(0,0),.6); hollow=fg_folds.paint(FOLD,k,x,source(k),D,flip,spread) if FOLD is not None and k.startswith('cloth_') else None; own=G['f'][G['own']] if 'own' in G else G['f']; nm,m=tangent_map(G['uv'],own,G['n'],G['t'],x,flip=turn<0); del x; S=nm.shape[0]; px=max(8,S//170); nm=margin(nm,m,px,(128,128,255)); nm=cv2.addWeighted(nm,.52,cv2.GaussianBlur(nm,(0,0),S/512),.48,0) if k=='skin' else nm; c=picture(k+'_c').copy(); okc=real(c); assert okc.mean()>.01,'the picture of '+k+' is empty'
    if k=='skin':
        im=c.astype(np.float32)/255.; M=source('skin'); on=fh.Onskin(M['v'],M['f'],M['uv'],S)
        dark_=bool(RIG) and complexion(im,M,on); RIG and even(im,M,okc)
        if RIG: im[...]=fg_skin.temples(im,M['v'],M['f'],M['uv'],(P['eye_l']+P['eye_r'])/2,say)          # the photographs are pale around the ears
        for kd,X,R,C,L in HAIR:                                                          # shade of the roots, then the roots themselves
            if kd=='shorn':                                                              # the roots under the skin give a grey shade, the stubble itself a grain
                d=on.shade(X[:,0]); dm=np.quantile(d[d>.05],.6) if (d>.05).any() else 1.; a=cv2.resize(1-np.exp(-d/max(dm,.25)*1.5),(S,S),interpolation=cv2.INTER_LINEAR); cc=srgb(np.clip(C.mean(1),0,1)).mean(0); tint(im,a,cc*.45+cc.mean()*.55*np.array([.96,1.,1.05]),.34)
                for q in np.array_split(rnd.permutation(len(X)),max(1,len(X)//11000)): t=np.linspace(0,1,5)[None]*(X.shape[1]-1); i=np.minimum(t.astype(int),X.shape[1]-2); w=(t-i)[...,None]; r_=np.arange(len(q))[:,None]; Y=X[q][r_,i]*(1-w)+X[q][r_,i+1]*w; on.draw(im,Y,np.tile(np.array([1,1,.95,.8,.5])*.00004,(len(q),1)),np.clip(srgb(C[q].mean(1)),0,1),SHORN)
                continue
            cc=srgb(C[:,0]).mean(0) if kd!='hair' else srgb(np.clip(C.mean(1)*1.12,0,1)).mean(0); cc=cc*.65+cc.mean()*.35 if kd=='hair' and np.median(L)<.0075 else cc          # the skin between the locks has nearly their colour: no dark gaps
            if kd=='hair':
                d=on.shade(X[:,0]); d*=max(1.,9000/len(X))**1.2; dm=np.quantile(d[d>.05],.6) if (d>.05).any() else 1.; a=cv2.resize(1-np.exp(-d/max(dm,.25)*1.5),(S,S),interpolation=cv2.INTER_LINEAR)*.93
                if dark_ and np.median(L)<.02: g_=cv2.GaussianBlur(rnd.normal(0,1,(S,S)).astype(np.float32),(0,0),.9); a=1-(1-np.clip(a,0,.999))**(3.2+.9*g_/max(float(g_.std()),1e-6)); tint(im,np.clip(a,0,1),cc*.9,.94)          # short dark hair on dark skin: no light skin between the hairs, a fine grain instead
                else: tint(im,a,cc)
            elif kd=='beard': d=on.shade(X[:,0],.0030); dm=np.quantile(d[d>.05],.5) if (d>.05).any() else 1.; a=cv2.resize(1-np.exp(-(d/max(dm,.15))*1.1),(S,S),interpolation=cv2.INTER_LINEAR)*.80; tint(im,a,cc)
            elif kd=='brows': d=on.shade(X[:,1],.0009); a=cv2.resize(1-np.exp(-d*.42),(S,S),interpolation=cv2.INTER_LINEAR)*.38; tint(im,a,cc)
            far_=.0035 if kd=='hair' else .012 if kd=='brows' else .0016; g=rnd.permutation(len(X))[:26000 if kd!='brows' else 4000]; u=np.minimum(1,far_/np.maximum(L[g],1e-4)); t=np.linspace(0,1,5)[None]*u[:,None]*(X.shape[1]-1); i=np.minimum(t.astype(int),X.shape[1]-2); w=(t-i)[...,None]; r_=np.arange(len(g))[:,None]; Y=X[g][r_,i]*(1-w)+X[g][r_,i+1]*w; on.draw(im,Y,np.tile(np.array([1,1,.95,.8,.5])*.00004,(len(g),1)),np.clip(srgb(C[g].mean(1)),0,1),.55*(.4 if np.median(L)<.0075 else 1.) if kd=='hair' else .50 if kd=='brows' else .7)
        c=(np.clip(im,0,1)*255+.5).astype(np.uint8); del im
    if k.startswith('cloth_') and STUFF:                                                 # colour that has gone where the cloth rubs
        try: M=source(k); c=fg_worn.worn(who,k,c,M,D[k+'|part'][M['at']],I['parts'],STUFF,P,say)
        except Exception as e: say('NOT WORN',k,repr(e)[:200])
    if hollow is not None: q=cv2.resize(cv2.GaussianBlur(hollow,(0,0),1.),(c.shape[1],c.shape[0]),interpolation=cv2.INTER_LINEAR)[...,None]; c=np.clip(c*(1-.13*q)+.5,0,255).astype(np.uint8)          # what lies deep in a fold is darker
    c=margin(c,okc,px); rg_=np.ascontiguousarray(picture(k+'_r')); h=rg_.shape[0]; rg_=margin(rg_,real(rg_),px); o,mm=spread(G['uv'],own,occ[k],h); o=margin(o,mm,px)[...,0]; o=o*(1-.34*cv2.resize(cv2.GaussianBlur(hollow,(0,0),1.),(h,h),interpolation=cv2.INTER_AREA)) if hollow is not None else o; orm=np.dstack([(np.clip(o,0,1)*255+.5).astype(np.uint8),rg_[...,1],rg_[...,2]])
    if k=='skin': th=D['skin|thick'].astype(float)[M['at']]; b,mm=spread(M['uv'],M['f'],np.exp(-th/.0065),h); orm[...,2]=(np.clip(margin(b,mm,px)[...,0],0,1)*255+.5).astype(np.uint8)
    al=picture(k+'_a') if I['slots'][k].get('alpha') and k=='glasses' else None
    if al is not None: c=np.dstack([c,cv2.resize(al,(S,S),interpolation=cv2.INTER_LINEAR)])
    if k.startswith('cloth_') and any(q in I['slots'][k].get('names','') for q in('shoes','belt')): nm=fg_worn.leather(nm,orm[...,1])
    keep(k,'colour',c,'jpg' if c.shape[2]==3 else 'png'); keep(k,'normal',nm); keep(k,'orm',orm); say('pictures of',k,S,'covered %.2f'%m.mean())
o=occ['eyes']; n=len(o)//2; o=(o[:n]+o[n:])/2 if RIG else o; G=T['eyes']; h=eye_r.shape[0]//4; q,mm=spread(G['uv'][:n] if RIG else G['uv'],G['f'][(G['f']<n).all(1)] if RIG else G['f'],o,h); q=margin(q,mm,h//8)[...,0]; ro=cv2.resize(eye_r.astype(np.float32),(h,h),interpolation=cv2.INTER_AREA); keep('eyes','colour',eye_c); keep('eyes','normal',eye_n); keep('eyes','orm',np.dstack([(np.clip(.25+.75*q,0,1)*255).astype(np.uint8),(np.clip(ro,.03,1)*255).astype(np.uint8),np.zeros((h,h),np.uint8)]))
for k,q in(('hair','hair_pic'),('brows','brow_pic'),('lashes','lash_pic')):
    if k in T: c_,n_,o_=globals()[q]; z=lambda x:cv2.resize(x,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA) if max(x.shape)>512 else x; c_=c_.copy(); c_[...,:3]=np.minimum(c_[...,:3].astype(int)//3*3+1,255); keep(k,'colour',c_); keep(k,'normal',z(n_)); keep(k,'orm',z(o_))
SLOTS={k:dict(triangles=len(T[k]['f']),points=len(T[k]['v']),pictures=SAVED[k],**(dict(metres=I['slots'][k]['metres'],params=dict(Fuzz=round(float(I['slots'][k].get('fuzz',.45)),2))) if I['slots'].get(k,{}).get('metres') else {})) for k in ORDER if k in T}; MB=sum(p['bytes'] for s in SAVED.values() for p in s.values())/1e6; say('pictures together MB %.1f'%MB)
AXES=dict(fbx='centimetres, z up; a point (x right, y ahead, z up, metres) of person space stands at (-100 x, -100 y, 100 z)',unreal='component space (-100 x, 100 y, 100 z): the person looks along +Y, its right hand is on -X',rest='every bone stands unturned (identity) at its place',scale=100)
# ------------------------------------------------------------------ the file for Unreal, and the numbers that core/gl_body.h reads
def pose(scene,secs=7,seed=3):
    exe=B+'/out/fg_pose'; srcs=[HERE+'/fg_pose.cpp',H+'/core/gl_body.h']
    if not os.path.exists(exe) or os.path.getmtime(exe)<max(map(os.path.getmtime,srcs)): subprocess.run(['g++','-std=c++17','-O2','-I',H+'/core','-pthread',srcs[0],'-o',exe+str(os.getpid())],check=True); os.replace(exe+str(os.getpid()),exe)
    r=subprocess.run([exe,TMP,who,scene,str(secs),str(seed)],check=True,capture_output=True,text=True,env=dict(os.environ,GL_DATA=H+'/data/')).stdout.split('\n'); X={}
    for l in r:
        q=l.split()
        if len(q)==8: a=list(map(float,q[1:])); X[q[0]]=(np.array(a[:3]),rg.matrix([a[4],a[5],a[6],a[3]]))
    assert len(X)==100,len(X); return X
def posed(X): return {k:dict(G,**dict(zip(('v','n'),rg.bend(G['v'],G['n'],G['I'],G['Q'],P,X)))) for k,G in T.items()}
def frozen(name,Y):
    V,N,C,F_,pt,nv,first=[],[],[],[],[],0,0
    for k in ORDER:
        if k in Y: G=Y[k]; V.append(G['v']); N.append(G['n']); C.append(np.c_[G['uv'][:,0],1-G['uv'][:,1],G['col'] if 'col' in G else np.ones((len(G['v']),3))]); F_.append(G['f']+nv); nv+=len(G['v']); pt.append([f'{who}_{k}',first,len(G['f'])]); first+=len(G['f'])
    n=glm.write(f'{PKG}/{name}.glm',np.concatenate(V).astype(np.float32),np.concatenate(N).astype(np.float32),np.concatenate(C).astype(np.float32),np.concatenate(F_),pt,step=.0001,nbit=12,cstep=[1/16384.]*2+[1/1023.]*3,name=f'people/{name}',lib='people',kind='solid',at=[0,0,0]); say('frozen',name,'%.2f MB'%(n/1e6)); return n
TMP=f'{folder}/people.json'; POSES={}
if RIG:
    top=raw['skin'][used('skin'),2].max(); height=float(PR.get('tall') or top); E=dict(height=round(height,3),age=age,woman=woman,seat=.10,lid=round(float(np.mean([l.angle for l in Ls]))+.02,4),arms_out=0.,step=round(.418*height,3),bones={b:[round(float(x),5) for x in P[b]] for b in NAMES}); arm=[IX[b+s] for b in rg.SIDE if b.startswith(('lowerarm','hand','thumb','index','middle','ring','pinky','elbow')) for s in('_l','_r')]; mid=[IX[b] for b in('pelvis','spine_01','spine_02','spine_03','spine_04')]+[IX[b+s] for b in('hip_half','thigh','thigh_twist_01') for s in('_l','_r')]; put=lambda:json.dump({who:E},open(TMP,'w'))
    share_=lambda G,B_:(np.isin(G['I'],B_)*G['Q']).sum(1); solid_=[k for k in cloth+['skin','things'] if k in T]
    if cloth and PAIRS:                                                                  # and it stays in order in motion: sitting, driving, walking, crouching, reaching
        put(); LAY={}; IDX={}
        for k in cloth:
            u,inv=np.unique(T[k]['at'],return_inverse=True); inv=inv.reshape(-1); nn=np.zeros((len(u),3)); np.add.at(nn,inv,T[k]['n']); nn=unit(nn); p_=D[k+'|part'][u]; f=inv[T[k]['f']]; f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,2]!=f[:,0])]; f=f[~(D[k+'|a_inside'][u][f].min(1)>.5)] if k+'|a_inside' in D.files else f; IDX[k]=(u,inv)
            for g in np.unique(p_):
                fo=f[p_[f[:,0]]==g]
                if len(fo)>60 and int(g) not in UNDER: i=np.nonzero(p_==g)[0]; o_=np.full(len(u),-1); o_[i]=np.arange(len(i)); LAY[(k,int(g))]=dict(v=WT[k][0][i],n=nn[i],W=WT[k][1][i],f=o_[fo],i=i,all=o_[inv[T[k]['f']][p_[inv[T[k]['f']][:,0]]==g]])
        hold_=[((a,b),(c,d)) for a,b,c,d in PAIRS if (a,b) in LAY and (c,d) in LAY]; hold_.sort(key=lambda q:(rank[q[1]],rank[q[0]]))
        if hold_:
            X0={b:(P[b],np.eye(3)) for b in NAMES}; at_=dict(rest=X0,stand=pose('stand'),sit=pose('sit'),drive=pose('drive'),**{f'walk{i}':pose('walk',6+.27*i) for i in range(4)},run=pose('run',5.2),crouch=pose('crouch'),kneel=pose('kneel_work',3),pick=pose('pick_up',1.),wave=pose('wave',1.2),photo=pose('photo',2.5),phone=pose('phone',3))
            fg_order.hold({x:LAY[x] for x in dict.fromkeys(y for q in hold_ for y in q)},hold_,at_,lambda v,n,I_,Q_,X:rg.bend(v,n,I_,Q_,P,X),rg.four,lambda x,W:rg.stiff(LAY[x]['v'],W,rg.pieces(len(W),LAY[x]['all']),.05),say)
            for k in cloth:
                u,inv=IDX[k]; W=WT[k][1].copy()
                for (k2,g),q in LAY.items():
                    if k2==k: W[q['i']]=q['W']
                WT[k]=(WT[k][0],W); a_,b_=rg.four(W); T[k]['I'],T[k]['Q']=a_[inv],b_[inv]
            a_,b_=rg.four(skin_moves()); T['skin']['I'],T['skin']['Q']=a_[skinW[3]],b_[skinW[3]]
    if UNDER and cloth:                                                                  # what is worn underneath moves exactly with the cloth over it and lies a little deeper: nobody sees it, unless a gap opens
        for k in cloth:
            u,inv=np.unique(T[k]['at'],return_inverse=True); inv=inv.reshape(-1); p_=D[k+'|part'][u]; m_=np.isin(p_,UNDER)
            if not m_.any(): continue
            a_=np.concatenate([WT[q][0][~np.isin(D[q+'|part'][np.unique(T[q]['at'])],UNDER)] for q in cloth]); b_=np.concatenate([WT[q][1][~np.isin(D[q+'|part'][np.unique(T[q]['at'])],UNDER)] for q in cloth]); v,W=WT[k]; W=W.copy(); d,j=cKDTree(a_).query(v[m_],k=3); w=1/(d+.002); s_=(1-smooth(.030,.055,d[:,0]))[:,None]; W[m_]=W[m_]*(1-s_)+s_*(b_[j]*w[...,None]).sum(1)/w.sum(1)[:,None]; WT[k]=(v,W); x_,y_=rg.four(W); T[k]['I'],T[k]['Q']=x_[inv],y_[inv]; q=np.isin(D[k+'|part'][T[k]['at']],UNDER); T[k]['v']=np.where(q[:,None],T[k]['v']-T[k]['n']*.003,T[k]['v'])
    for i in range(9):                                                                   # arms hang so far out that sleeves and hands do not go through the clothes
        put(); Y=posed(pose('stand')); a=np.concatenate([Y[k]['v'][share_(Y[k],arm)>.6] for k in solid_]); b=np.concatenate([Y[k]['v'][share_(Y[k],mid)>.7] for k in solid_]); bn=np.concatenate([Y[k]['n'][share_(Y[k],mid)>.7] for k in solid_]); d,j=cKDTree(b).query(a); inn=-((a-b[j])*bn[j]).sum(1)*(d<.05); deep=float(np.quantile(inn,.985)); 
        if deep<.003 or i==8: break
        E['arms_out']=round(E['arms_out']+.035,3)
    X=pose('sit'); Y=posed(X); hip=X['pelvis'][0]; b=np.concatenate([Y[k]['v'][share_(Y[k],mid)>.7] for k in cloth or ['skin']]); q=b[(np.abs(b[:,1]-hip[1])<.13)&(np.abs(b[:,0]-hip[0])<.16)]; E['seat']=round(float(np.clip(hip[2]-np.quantile(q[:,2],.02)-.012,.06,.16)),4); put(); POSES={'':pose('stand'),'_sit':pose('sit'),'_drive':pose('drive')}; say('height',E['height'],'age',age,'woman',woman,'lid',E['lid'],'arms out',E['arms_out'],'still inside mm %.1f'%(deep*1000),'seat',E['seat'])
    n=fx.write(f'{OUT}/{who}.fbx','SK_'+who,[(k,T[k]) for k in ORDER if k in T],NAMES,rg.PARENT,P); r=fx.prove(f'{OUT}/{who}.fbx'); V=np.concatenate([T[k]['v'] for k in ORDER if k in T]); off=max(np.abs(r['v'].min(0)-V.min(0)).max(),np.abs(r['v'].max(0)-V.max(0)).max(),max(np.abs(r['bones'][b]-P[b]).max() for b in NAMES)); assert r['mesh']==['SK_'+who] and set(r['bones'])==set(NAMES) and all(r['parent'][b]==rg.PARENT[b] for b in NAMES) and r['most']<=4 and abs(r['weight'][0]-1)<2e-3 and abs(r['weight'][1]-1)<2e-3 and off<1e-4 and r['bind']<1e-5 and list(r['slots'])==[k for k in ORDER if k in T],(r['mesh'],r['most'],r['weight'],off,r['bind'],r['slots']); say('FBX %.1f MB'%(n/1e6),'points',r['points'],'triangles',r['triangles'],'read back: bones, slots, places, weights fit; faces that look outwards %.4f'%r['outward'])
    INFO.update(who=who,even=1,leather=1,fbx=who+'.fbx',mesh='SK_'+who,triangles=r['triangles'],slots=SLOTS,axes=AXES,height=E['height'],hair='the picture runs from the root (v=1 side of a cell) to the tip; colours of the points: red way along the hair, green a number for every lock, blue light that comes in from outside'); json.dump(INFO,open(f'{OUT}/{who}.json','w'),indent=1)
    with open(B+'/out/people_json.lock','w') as lk:
        fcntl.flock(lk,fcntl.LOCK_EX); al=json.load(open(DATA)) if os.path.exists(DATA) else {}; al[who]=dict(E,slots=[k for k in ORDER if k in T],pictures={k:{n:p['file'] for n,p in s.items()} for k,s in SAVED.items()},eyes=INFO.get('eyes'),axes=dict(scale=100,fbx=[-1,-1,1],unreal=[-1,1,1])); s='{\n'+',\n'.join(f'{json.dumps(k)}: {json.dumps(v,separators=(",",":"))}' for k,v in sorted(al.items()))+'\n}\n'; open(DATA+'.new','w').write(s); os.replace(DATA+'.new',DATA)
    if opt.get('poses','1')!='0': [frozen(who+n,posed(X)) for n,X in POSES.items()]
else: frozen(opt.get('name',who),T); INFO.update(who=who,slots=SLOTS); json.dump(INFO,open(f'{OUT}/{who}.json','w'),indent=1)
# ------------------------------------------------------------------ proof
KIND=dict(skin=1,eyes=2,hair=3,brows=3,lashes=3); LIN={}
def lin_(k,n,fine):
    q=(k,n,fine)
    if q not in LIN: im=PIC[k][n]; LIN[q]=im if fine or im.shape[0]<=1024 else cv2.resize(im,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    return LIN[q]
def look(Y,eye,at,fov,w,h,light='day',spp=8,fine=False,leave=()): return render([dict(v=G['v'],n=G['n'],uv=G['uv'],f=G['f'],colour=lin_(k,'colour',fine),normal=lin_(k,'normal',fine),orm=lin_(k,'orm',fine),kind=KIND.get(k,0),cut=k in('hair','brows','lashes','glasses')) for k,G in Y.items() if k not in leave],eye,at,fov,w,h,spp,light)
def proofs():
    if not RIG: c=T['skin']['v']; top=c[:,2].max(); hd=c[c[:,2]>top-.2].mean(0); mid=np.array([hd[0],hd[1]-.1,top*.52]); Y=T; tl=[look(Y,mid+[0,3.6,.25],mid,24,400,560),look(Y,mid+[2.4,2.6,.4],mid,24,400,560),look(Y,hd+[.10,.62,.02],hd+[0,0,-.01],24,400,560,fine=True),look(Y,hd+[.5,.35,.05],hd,24,400,560,'sun',fine=True)]; return sheet(tl,f'{PROOF}/{who}.jpg',4,1600)
    st,si,dr=[posed(POSES[k]) for k in('','_sit','_drive')]; h=height; e=(P['eye_l']+P['eye_r'])/2; rest=dict(T); mid=np.array([0,0,h*.51]); d=h*1.30; hp=POSES[''] ; hd=hp['head'][0]+[0,.075,.045]; tl=[]; nm=[]
    def go(n,*a,**k): tl.append(look(*a,**k)); nm.append(n)
    go('as built',rest,mid+[0,d,.1],mid,30,300,560); go('stand',st,mid+[0,d,.1],mid,27,300,560); go('from the side',st,mid+[d*.96,.2*d,.1],mid,27,300,560); go('back',st,mid+[-.5*d,-.86*d,.2],mid,27,300,560); s=np.array([0,.18,.62]); go('sit',si,s+[1.25,1.9,.4],s,30,350,560); go('drive',dr,s+[1.35,1.85,.3],s-[0,-.12,.18],30,350,560); c=hd+[0,0,.0]
    go('face',st,c+[.05,.80,.0],c,20,400,460,fine=True,spp=10); go('low sun',st,c+[-.42,.66,.04],c,20,400,460,'sun',fine=True,spp=10); go('side',st,c+[.80,.10,.05],c-[0,.05,0],20,400,460,fine=True,spp=10); go('behind',st,c+[-.45,-.75,.12],c-[0,.06,.02],20,400,460,fine=True,spp=10)
    lid=[l.angle+.02 for l in Ls]; F_=lambda **k:posed(rg.move(P,*rg.face(P,lid=lid,**k))); q=P['eye_r']; near=q+[.02,.30,.0]
    for n,k in(('eye',{}),('eye shut',dict(blink=1.)),('looks up',dict(look=(.25,.30))),('looks down',dict(look=(-.2,-.45)))): go(n,F_(**k),near,q,11,400,250,fine=True,spp=10)
    m=P['lip_up']; 
    for n,k in(('talks',dict(jaw=.55,smile=.1)),('mouth open',dict(jaw=1.)),('smiles',dict(smile=.9,brow=.3))): go(n,F_(**k),m+[-.10,.42,.02],m+[0,-.02,-.006],10 if 'jaw' in k else 18,300,300,fine=True)
    a=hp['hand_r'][0]*.55+hp['middle_01_r'][0]*.45; go('hand',st,a+[.30,.22,.06],a-[0,0,.03],26,300,300,fine=True); X={}; bx=lambda b,ax,g:X.__setitem__(b,rg.about(ax,g)); up=lambda b,c:unit(P[c]-P[b]); el=np.cross(up('upperarm_r','lowerarm_r'),up('lowerarm_r','hand_r')); bx('lowerarm_r',el,1.9); bx('upperarm_r',[1,0,0],.7); bx('upperarm_l',[0,1,0],1.15); bx('thigh_r',[1,0,0],1.35); bx('calf_r',[1,0,0],-1.7); bx('head',[0,0,1],-.6); w=posed(rg.move(P,X)); go('bent',w,np.array([.8,2.5,h*.62]),np.array([-.08,.08,h*.53]),44,300,300)
    a,b,c,d_=[f'{PROOF}/.{who}{i}.png' for i in range(4)]; sheet(tl[:6],a,6,1600,nm[:6]); sheet(tl[6:10],b,4,1600,nm[6:10]); sheet(tl[10:14],c,4,1600,nm[10:14]); sheet(tl[14:],d_,5,1600,nm[14:]); q=[cv2.imread(x) for x in(a,b,c,d_)]; [os.remove(x) for x in(a,b,c,d_)]; cv2.imwrite(f'{PROOF}/{who}.jpg',np.vstack([cv2.resize(x,(1600,round(x.shape[0]*1600/x.shape[1])),interpolation=cv2.INTER_AREA) for x in q]),[1,91])
if opt.get('save'): import pickle; pickle.dump(dict(who=who,T=T,PIC=PIC,P=P if RIG else None,POSES=POSES if RIG else {},height=height if RIG else 1.7,KIND=KIND),open(opt['save'],'wb'),4)                                # save=file: everything the renderer needs, for looking at one place again and again (tool/figure_look.py)
if opt.get('look','1')!='0': proofs(); say('proof in',PROOF)
say('READY',who)
