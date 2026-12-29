"""face_measure.py: are the heads of our people built like heads? Finds the usual landmarks on the points of the base body, measures what anthropometry measures and prints it beside what is published for people.
    B/venv/bin/python -W ignore face_measure.py [who ...] [z=2] [py=folder] [sheet=x.jpg] [short=1]       everybody without names; z: from how many spreads on a value is marked; py: folder with a gp_face.py that is being tried
        sheet: the heads in grey, from ahead and from the side, side by side (never lower than the neck)
    H/tool/bl.sh -P face_measure.py -- [who ...]                                          once for everybody new or of another size: writes the heads without any setting of the face into B/lib/gp/_heads.npz
The settings of the face (gp_face.py) are straight moves of the points, so the head can be put together here without Blender, in an instant: heads(who) gives the points in millimetres, x to the left of the person, y ahead, z up from the middle between the eyes.

PUBLISHED VALUES (mean, spread; mm), young grown-ups, soft tissue:
  face and head: L. G. Farkas (ed.), Anthropometry of the Head and Face, 2nd ed., 1994, and Farkas, Katic, Forrest et al., J Craniofac Surg 16(4), 2005, 615-646 (North American White young adults). n-gn, sn-gn, n-sn and ex-ex were seen again
  in quotations of that table (men 121.3 71.9 53.0 89.4, women 111.8 65.5 48.9 86.8); the other rows are written down as they are commonly quoted, the original table could not be opened from here (quotations differ by 1 to 4 mm).
  opening of the eye: MRD1 (middle of the pupil to the upper lid) women 4.62 +- .70, men 3.77 +- .93 (quoted from PLOS One 0316714), MRD2 (to the lower lid) about 5 to 5.4; an MRD1 of 2 or less counts as a hanging lid.
  neck and head girth: about the values of the US Army survey ANSUR II (2012) and of Farkas, rounded.
The jaw angle is taken on the skin, not felt through it: 5 to 10 mm wider than Farkas' go-go with a tape; its mean is therefore set 6 mm higher here. Boys of 9: means scaled (face height x .86, widths x .90), rough."""
import sys,os,json,random,glob,gzip
sys.dont_write_bytecode=True; T_='/tmp/claude-0/s/952884577171/scratchpad/'; B=T_+'b3d/'; NPZ=B+'lib/gp/_heads.npz'; TG=B+'bcfg/extensions/user_default/mpfb/data/targets/'; NB=13380
def face_rolls(face,age,smile,extra):
    """the same numbers of chance as people.body: what the seed alone does to a face"""
    r=random.Random(face); T={}
    def pair(d,n,a,b,m): v=r.gauss(0,m); T[f'{d}/{n}-{b if v>0 else a}']=min(abs(v),.8)
    for n in('scale-horiz','scale-vert','hump','point-width','volume','width2','nostrils-width'): pair('nose','nose-'+n,'decr','incr',.28)
    pair('nose','nose-curve','concave','convex',.2); pair('nose','nose-point','down','up',.2)
    for n in('scale-horiz','lowerlip-volume','upperlip-volume','lowerlip-height'): pair('mouth','mouth-'+n,'decr','incr',.25)
    for n in('width','height','prominent','jaw-drop','cleft'): pair('chin','chin-'+n,'decr','incr',.28)
    for n in('scale-horiz','scale-vert','fat'): pair('head','head-'+n,'decr','incr',.16)
    T['head/head-'+r.choice(['oval','round','rectangular','square','triangular','diamond'])]=r.uniform(.05,.35)
    for n in('volume','bones','inner'): v=r.gauss(0,.25); [T.__setitem__(f'cheek/{s}-cheek-{n}-{"incr" if v>0 else "decr"}',min(abs(v),.7)) for s in 'lr']
    v=r.gauss(0,.2); [T.__setitem__(f'eyes/{s}-eye-scale-{"incr" if v>0 else "decr"}',abs(v)) for s in 'lr']
    if age>.62: [T.__setitem__(f'eyes/{s}-eye-bag-incr',min((age-.6)*1.6,.6)) for s in 'lr']; T['mouth/mouth-laugh-lines-in']=min((age-.55)*1.2,.5)
    if smile>0: T['expression/units/caucasian/mouth-corner-puller']=smile; T['mouth/mouth-dimples-in']=smile*.3; [T.__setitem__(f'expression/units/caucasian/eye-{s}-slit',smile*.35) for s in('left','right')]
    T.update(extra); return T
if 'bpy' in sys.modules or os.path.basename(sys.executable).startswith('blender') or '--' in sys.argv:          # ---- in Blender: the heads without any setting
    sys.path.insert(0,B+'py'); import gp,contextlib,io; from gp import *; import gp_cast,people
    names=[a for a in sys.argv[sys.argv.index('--')+1:]] or sorted(gp_cast.GP); R=dict(np.load(NPZ)) if os.path.exists(NPZ) else {}
    with contextlib.redirect_stdout(io.StringIO()): start()
    class Nothing:
        def load_target(s,*a,**k): pass
    people.TS=Nothing()
    for w in names:
        D=gp_cast.GP[w]
        with contextlib.redirect_stdout(io.StringIO()): o=people.body(w,D['sex'],gp_cast.age_of(D['years']),D['race'],D['weight'],D['height'],D['muscle'],face=1,smile=0.,extra={})
        q=shape_of(o)
        if 'joint' not in R: g={x.index:(0 if x.name=='joint-l-eye' else 1) for x in o.vertex_groups if x.name in('joint-l-eye','joint-r-eye')}; J=[[],[]]; [J[g[e.group]].append(v.index) for v in o.data.vertices for e in v.groups if e.group in g]; R['joint']=np.array(J); R['faces']=np.array([tuple(p.vertices)[:4] if len(p.vertices)>3 else (*p.vertices,p.vertices[0]) for p in o.data.polygons if max(p.vertices)<NB],np.int32)
        R[w]=np.r_[q[:NB],q[R['joint'].ravel()]].astype(np.float32); R['low_'+w]=np.array(float(q[:NB,2].min())); bpy.data.objects.remove(o,do_unlink=True); print('HEAD',w,flush=True)
    np.savez_compressed(NPZ+'.new.npz',**R); os.replace(NPZ+'.new.npz',NPZ); print('WRITTEN',NPZ,len(R)); sys.exit()
import numpy as np
_t={}; _d=None
def target(n):
    if n not in _t:
        f=[p for e in('.target.gz','.ptarget.gz','.target') for p in glob.glob(TG+n+e)]; q=[]
        if f:
            for l in (gzip.open(f[0],'rt',errors='ignore') if f[0].endswith('gz') else open(f[0])):
                a=l.split()
                if len(a)==4 and l[0]!='#': q.append([float(x) for x in a])
        q=np.array(q) if q else np.zeros((0,4)); _t[n]=(q[:,0].astype(int),np.stack([q[:,1],-q[:,3],q[:,2]],1)*.1)          # decimetres of MakeHuman (y up) -> metres of Blender (z up, looking along -y)
        if not f: print('no target',n)
    return _t[n]
def cast(py=None):
    """GP of gp_cast.py, with the gp_face.py of another folder if told; and design() of gp.py"""
    os.environ.setdefault('GP_WEAR','all'); [sys.path.remove(p) for p in list(sys.path) if p==B+'py']; sys.path.insert(0,B+'py'); py and sys.path.insert(0,py); [sys.modules.pop(m,None) for m in('gp_cast','gp_face','gp_wear')]; import gp_cast
    src=open(B+'py/gp.py').read(); a=src.index('def features('); b=src.index('class Person:'); g=dict(random=random,glob=glob,cast=type('c',(),dict(TG=TG))); exec(src[a:b],g); py and sys.path.remove(py); return gp_cast.GP,g['design'],gp_cast.age_of
def heads(who,D,design,age_of):
    """points of the bare body (mm, x to the left of the person, y ahead, z up, from the middle between the eyes), size of the body"""
    global _d
    if _d is None: _d=dict(np.load(NPZ))
    V=_d[who].astype(float).copy(); low=float(_d['low_'+who]); J=_d['joint'].ravel(); at=np.full(20000,-1); at[:NB]=np.arange(NB); at[J]=NB+np.arange(len(J))
    for k,w in face_rolls(D['face'],age_of(D['years']),D['smile'],design(D)).items(): i,m=target(k); q=at[i]; ok=q>=0; V[q[ok]]+=m[ok]*w
    s=D['tall']/(V[:NB,2].max()-min(low,V[:NB,2].min())); n=len(J)//2; e=(V[NB:NB+n].mean(0)+V[NB+n:].mean(0))/2; P=(V[:NB]-e)*s*1000; return np.c_[P[:,0],-P[:,1],P[:,2]],s
# landmarks by number of the point on the base mesh (left side; the right one is found as its mirror)
MID=dict(n=[136,132,133,134,135,131],prn=[294,5054,297,302,307],sn=[317,343,5072,5342,362],ls=[455],sto=[474,523,493],li=[492,5337],sl=[5337,724,733,5162],pog=[5162,5211,5171,5225,5296],gn=[5296,732],g=[244,3750,5320,237,234])
SIDE=dict(en=[6854,6851],ex=[6806,6808],al=[11753,11669,7099,7053],ch=[7167,7184],go=[7596],zy=[11798,11801,11806,11812,11813,11814,7037,11846],t=[7575])
MIRROR=None
def mirror(P):
    global MIRROR
    if MIRROR is None: from scipy.spatial import cKDTree; f=glob.glob(B+'bcfg/**/base.obj',recursive=True)[0]; Q=np.array([[float(q) for q in l.split()[1:4]] for l in open(f) if l.startswith('v ')])[:NB]; MIRROR=cKDTree(Q).query(Q*[-1,1,1])[1]
    return MIRROR
EAR=None
def slice_(P,F,z,keep):
    """points where a level plane cuts the skin"""
    f=F[keep]; a=P[f][:,[0,1,2,3]]; b=P[f][:,[1,2,3,0]]; za,zb=a[...,2]-z,b[...,2]-z; m=(za*zb<0); t=(za/(za-zb+1e-12))[m][:,None]; return a[m]*(1-t)+b[m]*t
def girth(Q):
    import cv2; h=cv2.convexHull(Q[:,:2].astype(np.float32))[:,0]; return float(np.linalg.norm(h-np.roll(h,1,0),axis=1).sum())
def landmarks(P,hair=65.5):
    global EAR
    m=mirror(P); L={}; mid=lambda ids:P[np.array(ids)]
    q=mid(MID['n']); L['n']=q[np.argmin(q[:,1]+.0*q[:,2])]; q=mid(MID['prn']); L['prn']=q[np.argmax(q[:,1])]; q=mid(MID['sn']); a,b=P[307],P[455]; u=(b-a)/np.linalg.norm(b-a); d=(q-a)@np.array([0,-u[2],u[1]]); d=np.abs(d); L['sn']=q[np.argmax(d)]; L['ls']=P[455]; L['sto']=mid(MID['sto']).mean(0); L['li']=mid(MID['li']).mean(0); q=mid(MID['pog']); L['pog']=q[np.argmax(q[:,1])]; q=mid(MID['gn']); L['gn']=q[np.argmin(q[:,2])]; q=mid(MID['g']); L['g']=q[np.argmax(q[:,1])]; L['v']=P[np.argmax(P[:,2])]
    for k,ids in SIDE.items():
        ids=np.array(ids); l,r=P[ids],P[m[ids]]
        if k in('al','zy'): l,r=l[np.argmax(l[:,0])],r[np.argmin(r[:,0])]
        else: l,r=l.mean(0),r.mean(0)
        L[k]=(l,r)
    L['tr']=np.array([0,0,hair]); return L
def measure(who,D,P,s):
    F=_d['faces']; female=D['sex']<.5; k=float(P[(np.abs(P[:,0])<30)][:,2].max()/115.); fr=D['hair'].get('front',0.)*1000 if isinstance(D.get('hair'),dict) else 0; L=landmarks(P,(65.5 if female else 69.)*k+fr); z=lambda a,b:abs(L[a][2]-L[b][2]); w=lambda a:float(np.linalg.norm(L[a][0]-L[a][1])); e=lambda a,b:float(np.linalg.norm(L[a]-L[b])); M={}
    global EAR
    if EAR is None: EAR=np.zeros(NB,bool); [EAR.__setitem__(target(n)[0][(np.linalg.norm(target(n)[1],axis=1)>1e-5)&(target(n)[0]<NB)],True) for n in('ears/l-ear-wing-incr','ears/r-ear-wing-incr','ears/l-ear-flap-incr','ears/r-ear-flap-incr')]
    ok=~EAR[F].any(1); zc=P[F][...,2]; M['zy-zy']=w('zy'); M['go-go']=w('go'); M['n-gn']=e('n','gn'); M['sn-gn']=e('sn','gn'); M['n-sn']=e('n','sn'); M['al-al']=w('al'); M['sn-prn']=e('sn','prn'); M['en-en']=w('en'); M['ex-ex']=w('ex'); M['en-ex']=float(np.mean([np.linalg.norm(L['en'][i]-L['ex'][i]) for i in(0,1)])); M['ch-ch']=w('ch'); M['sn-sto']=z('sn','sto'); M['ls-sto']=z('ls','sto'); M['sto-li']=z('sto','li'); M['sto-gn']=z('sto','gn'); M['tr-n']=z('tr','n'); u,l=D.get('lids',(4.35,-5.75)); M['mrd1']=u; M['mrd2']=-l
    N=[slice_(P,F,L['gn'][2]-h,ok&(np.abs(P[F][...,0]).max(1)<95)&(zc.min(1)<L['gn'][2]+20)) for h in range(-4,42,4)]; N=[q[(q[:,1]<L['gn'][1]+5)] for q in N if len(q)>8]; W=[np.ptp(q[:,0]) for q in N]; i=int(np.argmin(W)); M['neck w']=float(W[i]); M['neck girth']=min(girth(q) for q in N)
    M['head girth']=max(girth(slice_(P,F,h,ok)) for h in range(int(L['g'][2]),int(L['g'][2])+34,6)); M['v-gn']=float(L['v'][2]-L['gn'][2]); M['body/head']=D['tall']*1000/M['v-gn']; M['zy/n-gn %']=100*M['zy-zy']/M['n-gn']; M['go/zy %']=100*M['go-go']/M['zy-zy']; M['neck/go %']=100*M['neck w']/M['go-go']; return M,L
#            men              women
NORM={'zy-zy':(137.1,4.3,129.9,5.3),'go-go':(103.1,5.8,97.1,5.9),'n-gn':(121.3,6.8,111.8,5.2),'sn-gn':(71.9,6.0,65.5,4.5),'n-sn':(53.0,3.5,48.9,2.6),'al-al':(34.7,2.6,31.4,2.0),'sn-prn':(19.5,1.9,18.9,1.8),'en-en':(32.9,2.7,31.6,2.4),'ex-ex':(89.4,3.6,86.8,4.0),'en-ex':(31.3,1.6,30.7,1.5),'ch-ch':(53.3,3.3,49.8,3.2),'sn-sto':(22.3,2.1,20.1,2.0),'ls-sto':(8.0,1.4,8.7,1.3),'sto-li':(9.3,1.6,9.4,1.5),'sto-gn':(50.7,4.4,43.4,3.1),'tr-n':(67.1,7.5,63.0,6.0),'mrd1':(3.9,.8,4.5,.7),'mrd2':(5.3,.6,5.3,.6),
      'neck w':(121.,8.,104.,6.),'neck girth':(385.,24.,322.,18.),'head girth':(574.,16.,551.,16.),'v-gn':(230.,9.,216.,8.),'body/head':(7.65,.35,7.6,.35),'zy/n-gn %':(113.,7.,116.,6.),'go/zy %':(75.,4.,74.5,4.),'neck/go %':(117.,7.,107.,6.)}
def norm(k,D):
    m=NORM[k]; a,s=m[2:] if D['sex']<.5 else m[:2]
    if D['race'][0]>.5 and k in('al-al','ls-sto','sto-li','en-en'): a,s=a+{'al-al':8.,'ls-sto':4.,'sto-li':3.,'en-en':2.}[k],s*1.3          # Farkas 2005 and later: wider nose, fuller lips
    if D['race'][2]>.5 and k in('al-al','en-en','zy-zy'): a,s=a+{'al-al':4.5,'en-en':4.,'zy-zy':6.}[k],s*1.2
    if D['years']<13 and k not in('mrd1','mrd2') and '%' not in k: a*={'body/head':.82,'head girth':.93,'v-gn':.92,'tr-n':.95,'en-en':.93,'neck girth':.74,'neck w':.74}.get(k,.86 if k in('n-gn','sn-gn','n-sn','sn-sto','sto-gn','sn-prn') else .90)
    if D['years']>=60 and k in('al-al','sn-sto','n-sn','sn-prn'): a+={'al-al':2.,'sn-sto':1.5,'n-sn':1.,'sn-prn':1.}[k]
    if D['years']>=60 and k in('ls-sto','sto-li','mrd1'): a-={'ls-sto':2.4,'sto-li':1.6,'mrd1':.6}[k]; s*=1.2
    return a,s
def paint_(im,zb,X,Y,Z,sh,T):
    global _paint
    if _paint is None:
        import numba
        @numba.njit(cache=True)
        def go(im,zb,X,Y,Z,sh,T):
            for a,b,c in T:
                d=(X[b]-X[a])*(Y[c]-Y[a])-(X[c]-X[a])*(Y[b]-Y[a])
                if abs(d)<1e-6: continue
                for y in range(max(int(min(Y[a],Y[b],Y[c])),0),min(int(max(Y[a],Y[b],Y[c]))+2,im.shape[0])):
                    for x in range(max(int(min(X[a],X[b],X[c])),0),min(int(max(X[a],X[b],X[c]))+2,im.shape[1])):
                        u=((x-X[a])*(Y[c]-Y[a])-(X[c]-X[a])*(y-Y[a]))/d; v=((X[b]-X[a])*(y-Y[a])-(x-X[a])*(Y[b]-Y[a]))/d; w=1-u-v
                        if u<-.01 or v<-.01 or w<-.01: continue
                        z=w*Z[a]+u*Z[b]+v*Z[c]
                        if z>zb[y,x]: zb[y,x]=z; im[y,x]=w*sh[a]+u*sh[b]+v*sh[c]
        _paint=go
    _paint(im,zb,X,Y,Z,sh,T)
_paint=None
def picture(H,F,px=300,view=0,cols=8,names=None):
    """heads in grey, light from above left; view: degrees from ahead"""
    import cv2,math; T=[]
    for w,(P,L) in H.items():
        a=math.radians(view); R=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]]); cut=L['gn'][2]-45; K=F[(P[F][...,2].min(1)>cut)&(np.linalg.norm(P[F].mean(1)[:,:2]-[0,-60],axis=1)<130)]; Q=(P-[0,-75,0])@R.T; n=np.zeros_like(P); c=np.cross(P[F[:,2]]-P[F[:,0]],P[F[:,3]]-P[F[:,1]]); [np.add.at(n,F[:,i],c) for i in range(4)]; n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9; n=n@R.T
        if n[np.argmax(Q[:,1])][1]<0: n=-n
        im=np.zeros((int(px*1.3),px)); zb=np.full(im.shape,-1e9); k=px/235.; X=px/2-Q[:,0]*k; Y=px*.62-Q[:,2]*k; l=np.array([.45,.62,.64]); l/=np.linalg.norm(l); sh=.16+.74*np.clip(n@l,0,1)+.14*np.clip(n@np.array([-.8,.55,.2]),0,1)
        paint_(im,zb,X,Y,Q[:,1],sh,np.concatenate([K[:,[0,1,2]],K[:,[0,2,3]]]).astype(np.int64))
        im=(np.clip(im,0,1)**.8*255).astype(np.uint8); cv2.putText(im,w,(5,16),0,.45,255,1,16); T.append(im)
    while len(T)%cols: T.append(T[0]*0)
    return np.vstack([np.hstack(T[i:i+cols]) for i in range(0,len(T),cols)])
def table(names,R,GP,z,keys,out=print):
    for i in range(0,len(names),11):
        g=names[i:i+11]; out('%-11s%8s%8s '%('mm','men','women')+' '.join('%9s'%w[:9] for w in g))
        for k in keys: a=NORM[k]; out('%-11s%8s%8s '%(k,'%.4g'%a[0],'%.4g'%a[2])+' '.join('%8.1f%s'%(R[w][k],(lambda q:'*' if abs(q)>z else ' ')((R[w][k]-norm(k,GP[w])[0])/norm(k,GP[w])[1])) for w in g))
        out('')
if __name__=='__main__':
    a=[q for q in sys.argv[1:] if '=' not in q]; o=dict(q.split('=',1) for q in sys.argv[1:] if '=' in q); GP,design,age_of=cast(o.get('py')); _d=dict(np.load(NPZ)); names=a or [w for w in GP if w in _d]; R={}; H={}
    for w in names: P,s=heads(w,GP[w],design,age_of); R[w],L=measure(w,GP[w],P,s); H[w]=(P,L)
    keys=list(NORM) if not o.get('short') else ['zy-zy','go-go','n-gn','sn-gn','al-al','ex-ex','ch-ch','mrd1','neck w','neck girth','body/head','go/zy %']; table(names,R,GP,float(o.get('z',2)),keys)
    if o.get('sheet'):
        import cv2; c=int(o.get('cols',8)); f,s_=[picture(H,_d['faces'],int(o.get('px',200)),v,c) for v in(0,int(o.get('side',78)))]; h=int(int(o.get('px',200))*1.3); cv2.imwrite(o['sheet'],np.vstack([np.vstack([f[i:i+h],s_[i:i+h]]) for i in range(0,len(f),h)])); print('sheet',o['sheet'])
