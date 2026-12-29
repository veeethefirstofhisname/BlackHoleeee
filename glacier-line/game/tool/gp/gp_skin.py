"""gp_skin.py: skin, eyes, lids and lashes of the persons of the game, made to be looked at from 60 cm. Used by gp.py; the settings stand in gp_cast.py (skin, lab, blood, shave, freckles, moles, eyes, lashes).
Marks on the skin mesh (attributes per point, 0..1): lip, ear, nose, rim (edge of the eyelids), limb (arms), dors (back of the hand and the fingers), fin (metres from the nearest finger joint along the finger).
The eyes are built anew: white of the eye with fine veins, a hollow with the iris behind a clear cornea, the line of tears on the lower lid, the pink corner."""
import sys; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/py')
from cast import *
import complexion as cx
from gp_hair import target,ss,un
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter,gaussian_filter1d,map_coordinates
def put(me,name,v): a=me.attributes.get(name) or me.attributes.new(name,'FLOAT','POINT'); a.data.foreach_set('value',np.asarray(v,np.float32))
def regions(full,A,W,names,J,palm):
    """marks the parts of the bare body mesh, point by point. A: points with the arms held out, W: weights, J: joints in A, palm: direction of the palm in A for both hands"""
    me=full.data; n=len(me.vertices); T=lambda *k:np.maximum.reduce([target(q,n) for q in k]); e=edges_of(me); deg=np.maximum(np.bincount(e.ravel(),minlength=n),1)
    def soft(v,r):
        for _ in range(r): a=np.zeros(n); np.add.at(a,e[:,0],v[e[:,1]]); np.add.at(a,e[:,1],v[e[:,0]]); v=.5*v+.5*a/deg
        return v
    ew_=T('ears/l-ear-wing-incr','ears/r-ear-wing-incr','ears/l-ear-flap-incr','ears/r-ear-flap-incr'); put(me,'earw',ew_); put(me,'ear',(T('ears/l-ear-wing-incr','ears/r-ear-wing-incr','ears/l-ear-flap-incr','ears/r-ear-flap-incr')>.05)*1.); lip=T('mouth/mouth-upperlip-volume-incr','mouth/mouth-lowerlip-volume-incr'); put(me,'lip',soft(ss(.10,.42,lip),1)); put(me,'nose',soft(ss(.02,.35,T('nose/nose-volume-incr','nose/nose-point-width-incr','nose/nose-flaring-incr')),2))
    vn=np.empty(n*3); me.vertices.foreach_get('normal',vn); vn=vn.reshape(-1,3); fin=np.full(n,-.05); do=np.zeros(n); te=np.zeros(n); hand=np.zeros(n)
    for s in 'LR':
        fi=[i for i,q in enumerate(names) if q.startswith(('finger','metacarpal','wrist')) and q.endswith('.'+s)]; h=W[:,fi].sum(1); hand=np.maximum(hand,h)
        k0=np.nonzero(h>.05)[0]; seg=[]                                                    # every point of the hand belongs to the finger whose line is nearest
        for f in range(1,6): a,b=J[f'finger{f}-1.{s}'],J[f'finger{f}-3.{s}']; d=un(b-a); l=np.clip((A[k0]-a)@d,-.09,.09); seg.append(np.linalg.norm(A[k0]-a-l[:,None]*d,axis=1))
        ow=np.argmin(seg,0)+1
        for f in range(1,6):
            k=k0[ow==f]; best=np.full(len(k),9.)
            for j in(2,3): a=J[f'finger{f}-{j}.{s}']; b=J[f'finger{f}-1.{s}'] if j==2 else J[f'finger{f}-2.{s}']; d=(A[k]-a)@un(a-b); m=np.abs(d)<np.abs(best); best[m]=d[m]
            fin[k]=np.clip(best,-.05,.05)
        g_=lambda q:J[f'{q}.{s}']; a=un((g_('finger3-1')+g_('finger4-1'))/2-g_('wrist')); c=un(g_('finger2-1')-g_('finger5-1')); pa=un(np.cross(a,c) if s=='L' else np.cross(c,a)); k=np.nonzero(h>.25)[0]; do[k]=ss(-.05,.5,-(vn[k]@pa)); w0=g_('wrist')
        for f in range(2,6): K=g_(f'finger{f}-1'); d_=un(w0+(K-w0)*.12-K); q=A[k]-K; l_=q@d_; q=q-l_[:,None]*d_; q=q-(q@pa)[:,None]*pa; te[k]=np.maximum(te[k],np.exp(-(np.linalg.norm(q,axis=1)/.0030)**2)*ss(.004,.014,l_)*ss(.092,.060,l_))
    put(me,'dors',soft(do,1)*ss(.3,.8,hand)); put(me,'tend',te*do); nk=W[:,[i for i,x in enumerate(names) if x.startswith('neck0')]].sum(1); put(me,'neck',soft(ss(.35,.8,nk),2)); put(me,'forehead',soft(ss(.15,.6,T('forehead/forehead-trans-forward')),2)); put(me,'scalp',np.zeros(n)); put(me,'rim',np.zeros(n)); put(me,'fin',fin); put(me,'hand',ss(.3,.8,hand)); return hand
def skin_mat(name,D,path,age):
    """skin as it is measured on people, with everything a camera sees from 60 cm: pores, fine lines, blood in cheeks, nose, ears and finger joints, lips with creases, moist rims of the lids, shaved beard, freckles, moles.
    age: 0 young .. 1 old"""
    (L_,a_,b_),blood,beard,freck,mole=D['lab'],D['blood'],D['shave'],D['freckles'],D['moles']; ref=np.array(cx.FACE_OF[os.path.basename(os.path.dirname(path))]); dark=L_<48; tint=tuple(float(v) for v in cx.lab(L_,a_,b_+(1.3 if L_>55 else .5))*1.03/ref); m,t=material(name); f=ROOT+'assets/faceskin/'+os.path.basename(path); f=f if os.path.exists(f) else ROOT+'assets/eyeskin/'+os.path.basename(path); path=f if os.path.exists(f) else path
    im=t('TexImage'); im.image=bpy.data.images.load(path,check_existing=True); im.interpolation='Cubic'; P=OBJ(t); mt=t.math; mm=lambda *a,**k:mt('MULTIPLY',*a,**k); ad=lambda *a,**k:mt('ADD',*a,**k); A=lambda n:ATT(t,n); c=t.mix(1,im.outputs[0],tint,'MULTIPLY'); mul=lambda f,x,col:t.mix(f,x,t.mix(1,x,col,'MULTIPLY')); amt=lambda f,k:mt('MULTIPLY',f,k,clamp=True)
    def zone(f): i=t('TexImage'); i.image=bpy.data.images.load(ROOT+'assets/'+f,check_existing=True); i.image.colorspace_settings.name='Non-Color'; return i.outputs[0]
    z=t('SeparateColor',{0:zone('zones.png')}); red,brd,eye=z.outputs[0],z.outputs[1],z.outputs[2]; oil=zone('zones2.png'); lip,ear,nose,rim,hand,fin,li=A('lip'),A('ear'),A('nose'),A('rim'),A('hand'),A('fin'),A('limb'); face=mt('MAXIMUM',red,mm(oil,.7)); nolip=mt('SUBTRACT',1.,lip,clamp=True)
    vor=lambda s,feat='F1',out=0,**k:(lambda v:(setattr(v,'feature',feat),v.outputs[out])[1])(t('TexVoronoi',{'Vector':P,'Scale':s,**k})); bell=lambda x,c0,w:mt('EXPONENT',mm(-1.,mt('POWER',mt('DIVIDE',mt('SUBTRACT',x,c0),w),2.)))
    # colour: clouds of blood, large and small
    c=mul(amt(mm(red,t.ramp(noise(t,P,30.,5.,.62),[(.36,.45),(.66,1.)])),blood),c,(1.05,.74,.70) if not dark else(1.02,.80,.80)); c=mul(amt(t.ramp(noise(t,P,14.,3.,.5),[(.45,0),(.75,1)]),.13*blood),c,(1.02,.80,.76)); c=mul(amt(t.ramp(noise(t,P,42.,5.,.6),[(.42,0),(.72,1)]),.14*blood),c,(1.02,.86,.82)); c=mul(amt(t.ramp(noise(t,P,120.,4.,.6),[(.44,0),(.70,1)]),.12),c,(.96,.90,.80))
    c=mul(amt(ear,.14*blood+.03),c,(1.03,.79,.74)); dors=A('dors'); male=1. if D['sex']>.5 else .45; vn=t.ramp(noise(t,t('Mapping',{0:P,3:(1.,1.,.42)}),36.,2.,.45),[(.445,0),(.50,1),(.555,0)]); c=mul(amt(mm(vn,dors),.34*male),c,(.80,.92,.98)); c=mul(amt(mm(nose,t.ramp(noise(t,P,60.,4.,.6),[(.3,.4),(.7,1)])),.17*blood),c,(1.03,.78,.73)); knee=mm(bell(fin,0.,.0065),hand); c=mul(amt(knee,.55*blood),c,(1.03,.72,.66)); c=mul(amt(hand,.16),c,(1.02,.86,.80))
    vein=t.ramp(noise(t,t('Mapping',{0:P,3:(1.,1.,1.)}),330.,4.,.7),[(.485,0),(.50,1),(.515,0)]); c=mul(amt(mm(mm(vein,mt('MAXIMUM',mm(red,.8),nose)),mt('SUBTRACT',1.,hand,clamp=True)),.30*blood*(1-.5*dark)),c,(1.02,.68,.64)); c=mul(amt(eye,D.get('tired',.12)+.25*age),c,(.84,.73,.78))
    def sheet(n): i=t('TexImage',{'Vector':t('CombineXYZ',{0:A('fu'),1:A('fv')})}); i.image=bpy.data.images.get(f'sheet_{n}_{name[5:]}') or bpy.data.images.new(f'sheet_{n}_{name[5:]}',8,8); i.image.colorspace_settings.name='Non-Color'; i.interpolation='Cubic'; i.extension='EXTEND'; return t('SeparateColor',{0:i.outputs[0]}).outputs
    rel,fold,vein2=sheet('a'); stub,spots,pink=sheet('b'); c=mul(amt(pink,.50*blood),c,(1.04,.77,.73) if not dark else (1.02,.80,.80)); c=mul(amt(vein2,.75*blood*(1-.7*dark)),c,(1.0,.60,.58)); c=mul(amt(spots,.80),c,(.62,.44,.33)); c=mul(amt(fold,.62),c,(.66,.47,.42) if not dark else (.55,.45,.42))
    if beard: den=mm(brd,nolip); st=t.ramp(noise(t,P,620.,2.,.5),[(.36,.55),(.62,1.)]); c=mul(amt(mm(den,st),beard*(.18+.38*D['hair']['mel'])),c,(.72,.70,.70) if not dark else(.42,.42,.44)); sc=D['hair']; dk=tuple(max(.02,.21*(1-sc['mel'])**1.6*q) for q in(1.,.72,.50)); gy=min(1.,sc.get('grey',0.)*1.1); dk=tuple(q*(1-gy)+.38*gy for q in dk) if not dark else (.012,.010,.010); c=t.mix(amt(mm(stub,t.ramp(den,[(.06,0),(.40,1)])),min(.95,.45+beard*.62)),c,(*dk,1))
    c=t.mix(1,c,t.ramp(noise(t,P,150.,5.,.62),[(.30,(.91,.88,.86)),(.52,(1.,1.,1.)),(.74,(1.06,1.045,1.035))]),'MULTIPLY')
    if freck: fz=t.ramp(noise(t,P,26.,3.,.5),[(.36,.15),(.62,1.)]); on=mm(ad(mm(face,.95),mm(li,.45),clamp=True),fz) if True else 0; f1=t.ramp(noise(t,P,330.,3.,.5),[(.57,0),(.66,1)]); f2=t.ramp(noise(t,P,620.,2.,.5),[(.60,0),(.68,1)]); c=mul(amt(mm(mt('MAXIMUM',f1,mm(f2,.7)),mm(on,nolip)),freck),c,(.64,.44,.32))
    v=t('TexVoronoi',{'Vector':P,'Scale':13.}); v.feature='F1'; vc=t('SeparateColor',{0:v.outputs[1]}); size=ad(.006,mm(vc.outputs[1],.011)); wob=mm(mt('SUBTRACT',noise(t,P,700.,2.),.5),.008); spot=mm(t.ramp(mt('DIVIDE',ad(v.outputs[0],wob),size),[(.75,1),(1.05,0)]),mt('LESS_THAN',vc.outputs[0],mole)); spot=mm(spot,nolip); c=t.mix(mm(spot,.70),c,t.mix(1,c,(.36,.21,.15),'MULTIPLY')); c=mul(amt(t.ramp(noise(t,P,190.,3.),[(.60,0),(.70,1)]),.16*age),c,(.52,.36,.27)); c=mul(mm(mm(t.ramp(noise(t,P,24.,6.,.62),[(.38,0),(.70,1)]),.15),li),c,(1.04,.82,.76))
    lc=tuple(float(q) for q in cx.lab(*D.get('lips',(L_*.84,a_+11.5,b_*.92) if D['sex']<.5 else(L_*.85,a_+8,b_*.98)))); x3=t('SeparateXYZ',{0:P}); lines=noise(t,t('CombineXYZ',{0:mm(x3.outputs[0],1150.),1:mm(x3.outputs[1],160.),2:mm(x3.outputs[2],160.)}),1.,3.,.6); lcol=t.mix(1,(*lc,1),t.ramp(lines,[(.30,(.80,.74,.74)),(.60,(1.08,1.06,1.05))]),'MULTIPLY'); c=t.mix(mm(lip,.62),c,lcol); c=t.mix(mm(rim,.52),c,tuple(float(q) for q in cx.lab(L_*.88,a_+9,b_*.72))+(1,))
    hr=D['hair']; rt=tuple(max(.02,.30*(1-hr['mel'])**1.7*k) for k in(1.,.70,.46)); rt=tuple(q*(1-.45*hr.get('grey',0.))+.13*hr.get('grey',0.) for q in rt); c=t.mix(mm(A('scalp'),t.ramp(noise(t,P,1900.,3.,.6),[(.30,.40),(.70,.60)])),c,(*rt,1))
    # relief in millimetres
    por=t.ramp(vor(880.),[(.0,0),(.26,1)]); big=mt('MAXIMUM',mm(nose,1.),mm(oil,.75)); h=mm(por,ad(.020,mm(big,.048))); cells=t.ramp(vor(2300.,'DISTANCE_TO_EDGE'),[(.0,0),(.10,1)]); h=ad(h,mm(cells,.011+.006*age)); h=ad(h,mm(noise(t,t('Mapping',{0:P,3:(1.,1.,2.4)}),260.,6.,.62),.075+.10*age)); h=ad(h,mm(noise(t,P,72.,3.,.55),.13+.05*age)); h=ad(h,mm(noise(t,P,30.,2.,.5),.20)); h=mm(h,mt('SUBTRACT',1.,mm(lip,.75)))
    h=ad(h,mm(mm(mt('POWER',lines,1.),lip),.32)); wv=mt('SINE',ad(mm(fin,6.2832/.00125),mm(noise(t,P,260.,3.,.6),9.))); h=ad(h,mm(mm(wv,mm(bell(fin,0.,.0046),dors)),.17)); h=ad(h,mm(A('tend'),.75*male+.1)); h=ad(h,mm(mm(vn,dors),.42*male)); h=ad(h,mm(mm(bell(ad(fin,mm(mt('SUBTRACT',noise(t,P,180.,2.),.5),.0022)),0.,.00042),hand),-.34)); h=ad(h,mm(mm(vor(1500.,'DISTANCE_TO_EDGE'),hand),.16)); c=mul(amt(mm(mm(mt('SUBTRACT',.5,mm(wv,.5)),bell(fin,0.,.0046)),dors),.34),c,(.80,.62,.56)); 
    neck=A('neck'); ring=noise(t,t('Mapping',{0:P,3:(9.,9.,95.)}),1.,3.,.55); h=ad(h,mm(mm(t.ramp(ring,[(.44,0),(.50,1),(.56,0)]),neck),-(.10+.35*age)))
    h=ad(h,mm(mt('SUBTRACT',rel,.5),1.2))
    bu=t('Bump',{'Height':h,'Strength':1.,'Distance':.001}); r=ad(ad(.455,mm(li,.09)),mm(noise(t,P,95.,5.,.65),.16)); r=mt('SUBTRACT',r,mm(oil,.13)); r=t.mix(mm(lip,.85),r,ad(.27,mm(lines,.22))); r=t.mix(rim,r,.20); r=ad(r,mm(mt('SUBTRACT',1.,por),.10))
    t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':r,'Specular IOR Level':.42,'Subsurface Weight':t.mix(ear,.85,.55),'Subsurface Radius':(1.,.36,.19) if not dark else(1.,.42,.26),'Subsurface Scale':.0024 if not dark else .0014,'Coat Weight':ad(mm(oil,.14),mm(ad(lip,rim,clamp=True),.35)),'Coat Roughness':.24,'Normal':bu})); return m
# ---- the face as a sculpture and as a picture of its own ----
# The sheet: the face unrolled around the head, 30 x 26 cm; across: metres to the left of the person along a circle of 9 cm around the middle of the head, up: metres above the eyes. The skin knows its place in it by the marks fu, fv (0..1).
SW,SH,SN=.30,.26,2000; V0=-.165
def flat_of(s,P): d=np.asarray(P,float)-s.mid; return np.stack([np.arctan2(d[...,0],-(d[...,1]-.090*s.kh))*.09,d[...,2]],-1)
def marks(s,v,at):
    """places of the face that everything is measured from, in the sheet: corner of the mouth, lips, wing of the nose, tip of the chin; the left side of the person counts, the right one is its mirror"""
    q=flat_of(s,v); lip,nose=at('lip')>.45,at('nose')>.45; k=lip&(np.abs(v[:,0]-s.mid[0])<.045); L=q[k]; c=np.quantile(np.abs(L[:,0]),.985); z=np.median(L[np.abs(L[:,0])>c*.92][:,1]); mid=np.abs(L[:,0])<.004; n=q[nose]; w=np.abs(n[:,0]).max(); nz=np.median(n[np.abs(n[:,0])>w*.86][:,1]); lo=q[(np.abs(q[:,0])<.006)&(q[:,1]<L[:,1].min()-.004)&(q[:,1]>-.15)&(v[:,1]<s.mid[1]+.03)]
    M=dict(mouth=(float(c),float(z)),up=float(np.quantile(L[mid][:,1],.99)),low=float(np.quantile(L[mid][:,1],.01)),wing=(float(w),float(nz)),chin=float(lo[:,1].min()) if len(lo) else -.115); print('   marks of the face mm',{k_:np.round(np.array(v_)*1000,1).tolist() for k_,v_ in M.items()}); return M
def bow(*P,n=60):
    """a soft line through some places"""
    from scipy.interpolate import PchipInterpolator as PI; P=np.array(P,float); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return PI(t,P)(np.linspace(0,t[-1],n))
def lids_to(s,v,nn):
    """opens or closes the lids until the upper one covers the upper edge of the iris and the lower one touches its lower edge; the lid lies on the ball and leaves room for the cornea that slides under it"""
    D=s.D; R=s.R; up_,low_=D.get('lids',(4.35,-5.75)); s.lid={}
    for x_ in 'LR':
        c=s.eye[x_]; sx=1 if x_=='L' else -1; o=bpy.data.objects.new('t',bpy.data.meshes.new('t')); o.data.from_pydata(v.tolist(),[],s.poly); tree=bvh_of([o]); bpy.data.objects.remove(o,do_unlink=True)
        x,zu,zd=outline(tree,c,R); q=np.abs(x)<.004; hi,lo=np.median(zu[q])*1000,np.median(zd[q])*1000; f=lambda z:np.arcsin(np.clip(z/R,-.95,.95)); d=v-c; k=np.nonzero(np.linalg.norm(d,axis=1)<.040)[0]; p=d[k]; e=np.arctan2(p[:,2],-p[:,1]); r=np.hypot(p[:,1],p[:,2]); fr=-p[:,1]>-.002
        rr=lambda z:np.sqrt(np.maximum(R*R-(x*1000)**2,25.)); eu,el=np.arcsin(np.clip(zu*1000/rr(0),-.95,.95)),np.arcsin(np.clip(zd*1000/rr(0),-.95,.95)); gap=np.maximum(zu-zd,0); wx=np.clip(gap/gap.max(),0,1)**.6; px=np.clip(p[:,0],x[0],x[-1]); side=ss(.006,0,np.maximum(x[0]-p[:,0],p[:,0]-x[-1])); U,L,Wx=np.interp(px,x,eu),np.interp(px,x,el),np.interp(px,x,wx)*side; mid=(U+L)/2
        du,dl=f(up_)-f(hi),f(low_)-f(lo); de=np.where(e>mid,du*Wx*np.where(e>U,ss(.66,.0,e-U),ss(-.0,.6,(e-mid)/np.maximum(U-mid,.02)+.4)),dl*Wx*np.where(e<L,ss(.60,.0,L-e),ss(-.0,.6,(mid-e)/np.maximum(mid-L,.02)+.4))); e2=np.where(fr,e+de,e); p2=np.stack([p[:,0],-r*np.cos(e2),r*np.sin(e2)],1)
        out=(nn[k]*d[k]).sum(1)>0; U2,L2=U+du*Wx,L+dl*Wx; dist=np.linalg.norm(p2,axis=1)*1000; w=ss(13.,8.,np.abs(p[:,0])*1000)*fr*out; need=R+np.where(e2>U2-.02,.40+.50*ss(.0,.16,e2-U2),np.where(e2<L2+.02,.45+.50*ss(.0,.10,L2-e2),0.)); on_=((e2>U2-.02)&(e2<U2+.75))|((e2<L2+.02)&(e2>L2-.75)); g=np.where(on_,np.maximum(need-dist,0),0)*w; p2*=(1+g/np.maximum(dist,1))[:,None]
        old=D.get('hood',0.)
        if old: b=ss(.12,.34,e2-U2)*ss(1.05,.62,e2-U2)*fr*out*side; lat=ss(-.012,.012,sx*p[:,0]); e3=np.arctan2(p2[:,2],-p2[:,1])-old*b*(.10+.13*lat); r3=np.hypot(p2[:,1],p2[:,2])+old*b*.0011; p2=np.stack([p2[:,0],-r3*np.cos(e3),r3*np.sin(e3)],1)
        v[k]=c+p2; s.lid[x_]=[x,np.sin(eu+du*wx)*rr(0)*.001,np.sin(el+dl*wx)*rr(0)*.001]; print(f'   lids {x_}: edges {hi:.1f} {lo:.1f} -> {up_} {low_} mm, pushed out {g.max():.2f} mm, opening {np.ptp(x)*1000:.0f} mm')
    return v
def folds(s,M):
    """the lines that age draws: (points in the sheet, depth, width, swelling beside it (all mm), which side swells, how the depth runs along). a: 0 at 30 years, 1 at 80"""
    a=s.a; F=[]; (cu,cz),(wu,wz)=M['mouth'],M['wing']; k=s.kh; mm=.001*k; T=lambda *y:(np.linspace(0,1,len(y)),np.array(y,float)); st=s.D.get('folds',1.)
    n=(.16+1.5*a)*st; F.append((bow((wu+1.5*mm,wz+5*mm),(wu+5*mm,wz-3*mm),(cu+6*mm,cz+5*mm),(cu+8*mm,cz-5*mm)),n,2.0,1.35*n,1,T(.55,1,.9,.25)))
    if a>.3: q=(a-.25)*1.7*st; F.append((bow((cu+1.5*mm,cz-2*mm),(cu+5*mm,cz-9*mm),(cu+7*mm,cz-24*mm)),q,1.9,.9*q,1,T(.5,1,0)))
    x,zu,zd=s.lid['L']; ex=s.eye['L'][0]-s.mid[0]; i=np.linspace(4,len(x)-5,7).astype(int); base=flat_of(s,np.stack([ex+x[i]+s.mid[0],np.full(7,s.eye['L'][1]-.012),zd[i]+s.eye['L'][2]],1)); s.under=base
    q=(.20+1.1*a)*st; F.append((bow(*(base+np.c_[np.linspace(-2.,3.,7),-np.array([4.5,7.,9.,10.,9.5,8.,6.])]*mm)),q,2.4,q*1.25,-1,T(1.,.9,.6,.3)))
    if a>.4: q=(a-.3)*.9*st; F.append((bow(*(base+np.c_[np.linspace(-1.,4.,7),-np.array([7.,12.,16.,18.,17.,14.,10.])]*mm)),q,3.2,q*.9,-1,T(.6,1.,.6,.2)))
    return F
def form(s):
    """shape of the face on the finished skin: lids, folds, sagging; then the places in the sheet, and the sheet itself. s: the Person of gp.py"""
    full,D=s.full,s.D; me=full.data; v=cov(full); s.mid=(s.eye['L']+s.eye['R'])/2; s.poly=[tuple(p.vertices) for p in me.polygons]; at=lambda n:np.array([q.value for q in me.attributes[n].data]) if n in me.attributes else np.zeros(len(v)); s.kh=float(D['tall']/1.72)**.35; yrs=D['years']; s.a=float(np.clip((yrs-30)/50.,0,1.15))
    def nrm(v): q=np.empty(len(v)*3); me.vertices.foreach_set('co',v.ravel()); me.update(); me.vertices.foreach_get('normal',q); return q.reshape(-1,3)
    n=nrm(v); v=lids_to(s,v,n); n=nrm(v); M=s.marks=marks(s,v,at); fl=flat_of(s,v); near=(np.abs(v[:,0]-s.mid[0])<.085)&(v[:,1]<s.mid[1]+.075)&(fl[:,1]>-.15)&(fl[:,1]<.09); ear=at('ear'); k=np.nonzero(near&(ear<.2)&((n@np.array([0,-1.,0]))>-.35))[0]; f=fl[k].copy(); sg=np.sign(f[:,0]); f[:,0]=np.abs(f[:,0]); out=np.zeros(len(k)); mv=np.zeros((len(k),3)); a=s.a; mm=.001*s.kh; (cu,cz),(wu,wz)=M['mouth'],M['wing']; keep=1-ss(.2,.6,at('lip')[k])
    for P,dp,wd,bl,sd,(t0,t1) in folds(s,M):
        d,j=cKDTree(P).query(f); T_=np.gradient(P,axis=0); T_=un(T_); r=f-P[j]; s_=(T_[j][:,0]*r[:,1]-T_[j][:,1]*r[:,0])*1000*sd; end=((j==0)|(j==len(P)-1)); run=np.interp(j/(len(P)-1),t0,t1)*np.exp(-(np.where(end,d*1000,0)/3.)**2); d=d*1000; out+=run*(-dp*np.exp(-(d/wd)**2)+bl*np.exp(-((s_-2.1*wd)/(1.5*wd))**2)*(s_>0))
    blob=lambda u,z,ru,rz:np.exp(-((f[:,0]-u)/(ru*mm))**2-((f[:,1]-z)/(rz*mm))**2); g=D.get('sag',1.)*a
    if g>.1: jw=blob(cu+17*mm,M['chin']+17*mm,12,11); out+=2.4*g*jw; mv[:,2]-=3.4*g*jw+1.8*g*blob(cu+16*mm,cz+16*mm,14,14); out-=1.5*g*blob(cu+24*mm,cz+13*mm,13,17); out-=1.7*g*blob(.062*s.kh,.014,13,17); out-=.9*g*blob(.0,M['low']-6*mm,9,4)
    full_=D.get('cheeks',0.)
    if full_: out+=full_*blob(cu+11*mm,wz-3*mm,17,16)
    w=ss(.075,.055,np.abs(v[k,0]-s.mid[0]))*keep; v[k]+=n[k]*(out*w)[:,None]*.001+mv*w[:,None]*.001*np.array([1,1,1.]); me.vertices.foreach_set('co',v.ravel()); me.update()
    fl=flat_of(s,v); d=v-s.mid; an=np.degrees(np.arctan2(np.abs(d[:,0]),-(d[:,1]-.090*s.kh))); fv=(fl[:,1]-V0)/SH; fv=np.where((an>112)|(np.linalg.norm(d,axis=1)>.30),-1.,fv); put(me,'fu',fl[:,0]/SW+.5); put(me,'fv',np.clip(fv,-1,2)); paint(s,M)
def paint(s,M):
    """the sheet as two pictures. A: relief (.5 is level, 1.2 mm from 0 to 1), dark of the folds, fine veins. B: stubble, spots of age, blood"""
    import cv2; from scipy.ndimage import gaussian_filter as G; D=s.D; g=np.random.default_rng(D['face']*31+5); nx,ny=SN,int(SN*SH/SW); px=nx/SW/1000; a=s.a; H=np.zeros((ny,nx),np.float32); C=np.zeros_like(H); k=s.kh; mm=.001*k; X=lambda P:np.stack([(np.asarray(P)[...,0]/SW+.5)*nx,(np.asarray(P)[...,1]-V0)/SH*ny],-1); (cu,cz),(wu,wz)=M['mouth'],M['wing']; st=D.get('folds',1.); layers={}
    def line(P,depth,width,dark=1.,ends=(.25,.25),both=True,wob=.25):
        """a crease of the skin: depth and width in mm"""
        for sd in((1,-1) if both else (1,)):
            Q=np.array(P,float); n=len(Q); w=G(g.normal(0,1,(n,2)),(n/9,0)); Q=Q+w/max(w.std(),1e-6)*wob*mm; Q[:,0]*=sd; q=X(Q); dp=depth*g.uniform(.8,1.2)*(1+.3*G(g.normal(0,1,n),n/12)/.12*.3); t=np.linspace(0,1,n); e=np.clip(np.minimum(t/max(ends[0],1e-3),(1-t)/max(ends[1],1e-3)),0,1)**.8; key=round(width,2); h,c=layers.setdefault(key,(np.zeros((ny,nx),np.float32),np.zeros((ny,nx),np.float32)))
            for i in range(n-1): y=float(abs(dp[i])*e[i]); cv2.line(h,tuple(int(z*16) for z in q[i]),tuple(int(z*16) for z in q[i+1]),y,max(1,int(round(width*px*.8))),shift=4); cv2.line(c,tuple(int(z*16) for z in q[i]),tuple(int(z*16) for z in q[i+1]),float(e[i]*dark*min(1,abs(dp[i])*2.2)),max(1,int(round(width*px*.8))),shift=4)
    for P,dp,wd,bl,sd,(t0,t1) in folds(s,M): line(P,min(.12+.35*dp,.5)*st,.9 if a>.3 else 1.3,.9*min(1.,.25+a),(.15,.3))
    ex=s.eye['L'][0]-s.mid[0]; x,zu,zd=s.lid['L']; yb=s.eye['L'][1]-.0115; i=np.linspace(3,len(x)-3,9).astype(int); edge=lambda z,dz,dx=0:flat_of(s,np.stack([ex+x[i]+s.mid[0],np.full(9,yb),z[i]+s.eye['L'][2]],1))+np.stack([np.full(9,float(dx))*mm,np.broadcast_to(np.asarray(dz,float),(9,))*mm],1)
    cr=D.get('crease',2.6); arc=np.sin(np.linspace(.35,math.pi-.25,9)); line(bow(*edge(zu,1.0+cr*arc)),.42,.8,.95,(.12,.12),wob=.1)                                    # the fold above the upper lid
    if a>.25: line(bow(*edge(zu,2.6+cr*arc*1.25)),.30*a,.6,.6,(.3,.2),wob=.2)
    for q in range(2+int(4*a)): line(bow(*edge(zd,-(1.6+1.7*q+g.normal(0,.25))*np.sin(np.linspace(.5,math.pi-.3,9)),g.normal(0,.6))),(.05+.22*a)*st*g.uniform(.6,1.1),.45,.30+.35*a,(.25,.35),wob=.3)
    oc=edge(zu,0)[-1]; f=max(0,a-.02)
    if f>.02:
        for q in range(3+int(5*f)): an=np.radians(np.interp(q,[0,2+int(5*f)],[28,-34])+g.normal(0,4)); l=g.uniform(9,17)*(.6+.8*f); p0=oc+np.array([3.5+g.uniform(0,2),1.5*math.sin(an)*3])*mm; line(bow(p0,p0+np.array([math.cos(an),math.sin(an)])*l*.5*mm,p0+np.array([math.cos(an*1.25),math.sin(an*1.25)-.10])*l*mm),(.10+.32*f)*st,.55,.75*min(1,f+.25),(.2,.6),wob=.35)
        bz=.016*k; top=D.get('forehead_top',.052)*k
        for q in range(3+int(2*f)): z=bz+6*mm+(top-bz-6*mm)*(q+.5)/(3+int(2*f))+g.normal(0,1.2)*mm; w_=g.uniform(.026,.042); uu=np.linspace(-w_+g.normal(0,.006),w_+g.normal(0,.006),9); line(bow(*np.c_[uu,z+2.2*mm*np.cos(uu/.014)*(1 if q<2 else .5)-g.uniform(1,3)*mm*(uu/.04)**2]),(.07+.34*f)*st*g.uniform(.5,1.1),.75,.70*min(1,f+.2),(.3,.3),both=False,wob=.5)
        for sd in(1,-1): line(bow((sd*(6.5+g.normal(0,.8))*mm,.006*k),(sd*(5.5+g.normal(0,.6))*mm,.014*k),(sd*(7.+g.normal(0,1))*mm,.025*k)),(.06+.36*f)*st,.75,.7*min(1,f+.2),(.25,.45),both=False,wob=.3)
    if a>.45:
        for q in range(int(9+12*a)): u=g.uniform(-cu*.82,cu*.82); z0=M['up']-g.uniform(.0,.8)*mm; line(bow((u,z0),(u*1.03,z0+g.uniform(2,4)*mm),(u*1.10,z0+g.uniform(5,9)*mm)),.26*(a-.2)*st,.4,.6*a,(.1,.7),both=False,wob=.2)
        for q in range(int(7*a)): u=g.uniform(-cu*.7,cu*.7); z0=M['low']; line(bow((u,z0),(u*1.03,z0-g.uniform(2,3)*mm),(u*1.08,z0-g.uniform(4,7)*mm)),.20*(a-.2)*st,.4,.5*a,(.1,.7),both=False,wob=.2)
        for q in range(int(16*a)): u0=cu+g.uniform(8,34)*mm; z0=cz+g.uniform(-22,26)*mm; an=np.radians(g.normal(-62,14)); l=g.uniform(8,20)*mm; line(bow((u0,z0),(u0+l*.5*math.cos(an)+1*mm,z0+l*.5*math.sin(an)),(u0+l*math.cos(an),z0+l*math.sin(an))),.20*(a-.25)*st,.45,.42*a,(.4,.4),wob=.35)
    for q in range(2+int(2*a)): z=M['chin']-(9+9.*q+g.normal(0,1.5))*mm; uu=np.linspace(-.075,.075,11); line(bow(*np.c_[uu,z+(uu/.05)**2*5*mm]),(.10+.25*a)*st,1.0,.35+.3*a,(.2,.2),both=False,wob=.8)
    for w,(h,c) in layers.items(): sg=max(w*px*.42,.6); h2=G(h,sg); c2=G(c,sg*1.1); H-=h2*1.5; H+=G(h,sg*3.2)*.55; C=np.maximum(C,np.clip(c2*1.4,0,1))
    # skin of its own: fields of fine lines that cross, coarser with age; small dents of the pores on nose and cheeks
    n1=G(g.normal(0,1,(ny,nx)).astype(np.float32),(.9*px*2.6,.9*px*.55)); n2=G(g.normal(0,1,(ny,nx)).astype(np.float32),(.5*px*.6,.5*px*2.4)); H+=(n1/n1.std()+n2/n2.std())*(.004+.016*a); yy,xx=np.mgrid[0:ny,0:nx].astype(np.float32); U=(xx/nx-.5)*SW; Z=yy/ny*SH+V0; aU=np.abs(U); bl=lambda u,z,ru,rz:np.exp(-((aU-u)/(ru*mm))**2-((Z-z)/(rz*mm))**2)
    pz=np.clip(bl(0,wz+4*mm,20,18)+.75*bl(.030*k,wz+2*mm,15,17)+.4*bl(0,M['chin']+12*mm,16,10)+.35*bl(0,.035*k,28,14),0,1); im=np.zeros((ny,nx),np.float32); N=int(9000); p=np.c_[g.uniform(0,nx,N),g.uniform(0,ny,N)]; [cv2.circle(im,(int(x_*16),int(y_*16)),int(g.uniform(.12,.30)*px*16),float(g.uniform(.4,1.)),-1,shift=4) for x_,y_ in p]; po=G(im,.10*px)*pz*D.get('pores',1. if D['sex']>.5 else .65)*(1 if D['years']>14 else .2); H-=po*.075; C=np.maximum(C,po*.30)
    # fine veins on the wings of the nose and the cheeks
    im=np.zeros((ny,nx),np.float32); vz=np.clip(bl(wu+3*mm,wz+1*mm,8,9)+.7*bl(.036*k,wz+3*mm,14,11),0,1); 
    for _ in range(int(60+520*D.get('veins',.25+.6*a))):
        x_,y_=g.uniform(-.06,.06)*k,wz+g.uniform(-14,20)*mm; q=X(np.array([x_,y_])); an=g.uniform(0,6.28)
        for _ in range(int(g.integers(8,26))): an+=g.normal(0,.45); q2=q+np.array([math.cos(an),math.sin(an)])*.35*px; cv2.line(im,tuple(int(z*16) for z in q),tuple(int(z*16) for z in q2),float(g.uniform(.5,1)),1,shift=4); q=q2
    vein=np.clip(G(im,.55)*1.3,0,1)*vz
    # stubble: hairs shorter than two millimetres, laid downwards
    S=np.zeros((ny,nx),np.float32)
    if D['shave']>.05:
        ln=D.get('stubble',.35+.6*D['shave']); N=int(16000*min(1.,.45+D['shave']*.6)); x_=g.uniform(-.105,.105,N)*k; y_=g.uniform(-.150,.010,N)*k; an=-np.pi/2+np.clip(x_/.06,-1,1)*.45+g.normal(0,.35,N); l=ln*np.clip(g.normal(1,.25,N),.4,1.7)*mm; q=X(np.c_[x_,y_]); q2=X(np.c_[x_+np.cos(an)*l,y_+np.sin(an)*l]); [cv2.line(S,(int(a_[0]*16),int(a_[1]*16)),(int(b_[0]*16),int(b_[1]*16)),float(z_),1,shift=4) for a_,b_,z_ in zip(q,q2,g.uniform(.5,1.,N))]; S=np.clip(G(S,.5)*1.5,0,1)
    # spots of age, and blood where a face has it
    O=np.zeros((ny,nx),np.float32); nt=G(g.normal(0,1,(ny,nx)).astype(np.float32),.5*px); nt/=nt.std()
    for _ in range(int(D.get('spots',26*max(0,a-.45)*1.5))): r=np.clip(g.lognormal(.25,.45),.6,3.4)*mm; sd=g.choice([-1,1]); u,z=((sd*g.uniform(.045,.090)*k,g.uniform(-.045,.045)*k) if g.random()<.75 else (g.uniform(-.045,.045)*k,g.uniform(.022,.060)*k)); d=np.hypot((U-u)/(1+.4*g.random()),Z-z)/r; O=np.maximum(O,ss(1.12,.72,d+.10*nt)*g.uniform(.3,.85))
    B=np.clip(.45*bl(0,wz+5*mm,11,10)+.45*bl(wu,wz,7,7)+.80*bl(.036*k,wz+2*mm,19,15)+.45*bl(0,M['chin']+9*mm,13,9)+.55*bl(ex-.013*k,-.002,6,7)+.30*bl(ex,.007*k,14,4)+.35*bl(ex,-.009*k,15,5)+.25*bl(0,.040*k,26,12),0,1)*(.72+.28*np.clip(G(g.normal(0,1,(ny,nx)).astype(np.float32),2.6*px)*2.6*px*3.5*.8+.4,0,1.3))
    fade=np.minimum(ss(0,.05,xx/nx),ss(0,.05,1-xx/nx))*np.minimum(ss(0,.03,yy/ny),ss(0,.03,1-yy/ny)); 
    for n,L_ in(('a',(H/1.2*fade+.5+g.uniform(-.5,.5,H.shape)/255,C*fade,vein*fade)),('b',(S*fade,O*fade,B*fade))):
        im=bpy.data.images.get(f'sheet_{n}_{s.who}') or bpy.data.images.new(f'sheet_{n}_{s.who}',nx,ny,alpha=False); im.colorspace_settings.name='Non-Color'; im.scale(nx,ny) if tuple(im.size)!=(nx,ny) else None; im.pixels.foreach_set(np.clip(np.stack([*L_,np.ones_like(H)],-1),0,1).astype(np.float32).ravel()); im.update(); im.pack()
    print(f'   sheet of the face {nx} x {ny}, relief mm {H.min():.2f} {H.max():.2f}, age {a:.2f}')
# ---- eyes ----
# colours of the iris, linear light: ground between the fibres, fibres, ring around the pupil
IRIS=dict(grey=((.030,.037,.043),(.155,.175,.185),(.150,.130,.092)),blue=((.018,.034,.056),(.110,.165,.220),(.140,.132,.096)),lightblue=((.028,.046,.064),(.145,.195,.235),(.160,.150,.112)),bluegreen=((.020,.036,.040),(.112,.150,.145),(.135,.106,.058)),green=((.022,.027,.014),(.115,.124,.066),(.150,.092,.034)),brown=((.012,.006,.0035),(.100,.043,.017),(.125,.052,.018)),brownlight=((.020,.011,.005),(.135,.072,.028),(.155,.078,.025)))
RL,RP,RC=5.85,1.80,7.8                                                                   # millimetres: radius of the iris, of the pupil, of the bend of the cornea
def eye_picture(name,col,seed=1,n=1400,red=.5):
    """the front of an eyeball, 24.8 mm wide, nose side on the right"""
    g=np.random.default_rng(seed); y,x=np.mgrid[0:n,0:n]; X=((x+.5)/n*2-1)*12.4; Y=((y+.5)/n*2-1)*12.4; r=np.hypot(X,Y); ph=np.arctan2(Y,X); q=(r-RP)/(RL-RP); dk,li,ce=[np.array(v) for v in IRIS[col]]
    def fld(a,b,sa,sb): f=gaussian_filter(g.normal(0,1,(a,b)),(sa,sb),mode=('wrap','nearest')); return (f-f.mean())/f.std()
    at=lambda f,p,s:map_coordinates(f,[(p/(2*np.pi)%1)*f.shape[0],np.clip(s,0,1)*(f.shape[1]-1)],order=1,mode='grid-wrap'); wv=at(fld(60,10,1.5,1.8),ph,q)*.035; f1=at(fld(900,48,1.3,10.),ph+wv,q); f2=at(fld(300,40,1.2,6.),ph+wv*1.6,q); f3=at(fld(40,14,1.4,1.6),ph,q); f=np.clip(.50+.17*f1+.17*f2+.10*f3,0,1)**1.15; I=dk+(li-dk)*f[...,None]; col_=.34+.05*at(fld(34,3,1.2,1.),ph,q*0+.5); z=np.clip((col_+.10-q)/.20,0,1); z=(z*z*(3-2*z))*np.clip(.75+.25*f2*.5,0,1); I=I*(1-z[...,None])+(ce*(.45+.95*f[...,None]))*z[...,None]; I*=(1+.34*np.exp(-((q-col_)/.045)**2)*(1+.4*f2))[...,None]
    for _ in range(int(g.integers(7,12))): a=g.uniform(-np.pi,np.pi); b=g.uniform(.38,.62); s=np.exp(-(((ph-a+np.pi)%(2*np.pi)-np.pi)*3.4/g.uniform(.20,.42))**2-((q-b)*4./g.uniform(.35,.65))**2); I*=(1-.55*s)[...,None]
    I=I*.70+.30*(I@np.array([.3,.6,.1]))[...,None]; I*=(1-.78*ss(.66,.98,q))[...,None]; I=I*(1-.8*np.exp(-(q/.035)**2))[...,None]+np.array([.020,.010,.006])*np.exp(-(q/.035)**2)[...,None]
    S=np.ones((n,n,3))*np.array([.435,.372,.340]); side=ss(5.5,12.,np.abs(X)); S*=1-side[...,None]*np.array([.06,.24,.27])*(.6+.6*red); cl=gaussian_filter(g.normal(0,1,(n,n)),60); cl/=cl.std(); S*=1+cl[...,None]*np.array([.012,.020,.032]); S*=1-.06*np.exp(-((np.abs(X)-8.2)/1.2)**2-(Y/1.1)**2)[...,None]*np.array([.2,.6,2.2])
    M1,M2=np.zeros((n,n)),np.zeros((n,n)); px=n/24.8
    for i in range(46):
        a=(0 if i%2 else np.pi)+g.normal(0,.42); p=np.array([math.cos(a),math.sin(a)])*12.2; d=-p/12.2; stop=6.4+g.exponential(1.6); m_=M1 if i<13 else M2; w=g.uniform(.45,1.); st=[(p,d,w,stop)]
        while st:
            p,d,w,stop=st.pop(); tn=g.normal(0,.03)
            for _ in range(420):
                tn=.90*tn+g.normal(0,.055); d=np.array([d[0]*math.cos(tn)-d[1]*math.sin(tn),d[0]*math.sin(tn)+d[1]*math.cos(tn)]); d=un(d-.012*p/np.linalg.norm(p)); p=p+d*.035; w*=.9965; j=((p/12.4+1)/2*n).astype(int)
                if np.linalg.norm(p)<stop or (j<1).any() or (j>n-2).any() or w<.12: break
                m_[j[1],j[0]]=max(m_[j[1],j[0]],w)
                if g.random()<.007 and len(st)<4: st.append((p.copy(),un(d+g.normal(0,.55,2)),w*.65,stop+g.uniform(0,1.5)))
    V=np.clip(gaussian_filter(M1,px*.030)*px*.105+gaussian_filter(M2,px*.016)*px*.045,0,1); S*=1-(V*(.45+.75*red))[...,None]*np.array([.16,.62,.62]); lim=ss(.93,1.10,q+.018*at(fld(50,3,1.2,1.),ph,q*0+.5)); O=I*(1-lim[...,None])+S*lim[...,None]; O[r<RP]=.0015; O*=1-(ss(5.6,11.6,r)*(1-.6*ss(4.,7.,np.abs(Y))))[...,None]*np.array([.26,.44,.50])-(ss(3.4,7.2,np.abs(Y))*ss(5.5,6.5,r))[...,None]*np.array([.42,.55,.60]); O*=(1-.58*ss(1.2,4.4,Y)-.14*ss(-3.2,-5.6,Y))[...,None]; O=np.clip(gaussian_filter(np.maximum(O,.0012),(.7,.7,0)),0,1); O=np.where(O<=.0031308,O*12.92,1.055*O**(1/2.4)-.055); im=bpy.data.images.new(name,n,n,alpha=False); im.colorspace_settings.name='sRGB'; im.pixels.foreach_set(np.concatenate([O,np.ones((n,n,1))],2).astype(np.float32).ravel()); im.update(); im.pack(); return im
def eye_mats(who,D):
    """the eyeball (one picture) and the clear parts: cornea and tears"""
    m,t=material('eyeball_'+who); i=t('TexImage'); i.image=eye_picture('eye_'+who,D['eyes'],D['face']+7,red=D.get('eye_red',.45)); i.interpolation='Cubic'; w=ATT(t,'white'); bu=t('Bump',{'Height':noise(t,OBJ(t),420.,3.,.5),'Strength':.25,'Distance':.00035}); t.surf(t('BsdfPrincipled',{'Base Color':i.outputs[0],'Roughness':t.mix(w,.55,.30),'Specular IOR Level':t.math('MULTIPLY',w,.5),'Subsurface Weight':t.math('MULTIPLY',w,.45),'Subsurface Radius':(1,.45,.30),'Subsurface Scale':.0014,'Coat Weight':t.math('MULTIPLY',w,.9),'Coat Roughness':.045,'Coat Normal':bu})); a=m
    m,t=material('clear_'+who); s=t('MixShader',{0:t('Fresnel',{0:1.38}).outputs[0],1:t('BsdfTransparent',{'Color':(1,1,1,1)}),2:t('BsdfGlossy',{'Color':(1,1,1,1),'Roughness':.015})}); lp=t('LightPath'); t.surf(t('MixShader',{0:lp.outputs['Is Shadow Ray'],1:s,2:t('BsdfTransparent',{'Color':(1,1,1,1)})})); m['clear']=1; return a,m
def bulge(rho,R):
    """how far ahead of its middle the eye reaches, rho millimetres beside the line of sight"""
    rho=np.asarray(rho,float); b=np.sqrt(np.maximum(R*R-rho**2,0)); hl=math.sqrt(R*R-RL*RL); c=hl+np.sqrt(np.maximum(RC**2-np.minimum(rho,RC)**2,0))-math.sqrt(RC**2-RL**2); w=ss(5.1,6.7,rho); return np.maximum(c,b)*(1-w)+(b+.02)*w
def turn_round(prof,n,c,sx,uv=None):
    """a body of revolution around the line of sight (towards -y)"""
    a=np.arange(n)*2*np.pi/n; V=[];F=[];U=[]
    for q,(r,h) in enumerate(prof): V+=[(c[0]+r*math.cos(b)*.001,c[1]-h*.001,c[2]+r*math.sin(b)*.001) for b in a]; ru=uv[q] if uv is not None else r; U+=[(.5-sx*ru*math.cos(b)/24.8,.5+ru*math.sin(b)/24.8) for b in a]
    for q in range(len(prof)-1): F+=[(q*n+i,(q+1)*n+i,(q+1)*n+(i+1)%n,q*n+(i+1)%n) for i in range(n)]
    return V,F,U
def outline(tree,c,R,step=.00022):
    """the opening between the lids as it is seen from the front: x, upper and lower edge (metres from the middle of the eyeball)"""
    xs=np.arange(-.021,.021,step*1.6); zs=np.arange(-.0125,.0125,step); up,lo=np.full(len(xs),np.nan),np.full(len(xs),np.nan); d=Vector((0,1,0))
    for i,x in enumerate(xs):
        rho=np.hypot(x,zs)*1000; vis=np.zeros(len(zs),bool)
        for j in np.nonzero(rho<R*.985)[0]: h=tree.ray_cast(Vector((c[0]+x,c[1]-.05,c[2]+zs[j])),d,.09)[0]; vis[j]=h is None or h.y-c[1]>-bulge(rho[j],R)*.001+.00004
        if vis.sum()<2: continue
        k=np.flatnonzero(np.diff(np.r_[0,vis.astype(int),0])).reshape(-1,2); k=k[np.argmax(k[:,1]-k[:,0])]; lo[i],up[i]=zs[k[0]],zs[k[1]-1]
    ok=~np.isnan(up); k=np.flatnonzero(np.diff(np.r_[0,ok.astype(int),0])).reshape(-1,2); k=k[np.argmax(k[:,1]-k[:,0])]; s=slice(*k); return xs[s],gaussian_filter1d(up[s],2.,mode='nearest'),gaussian_filter1d(lo[s],2.,mode='nearest')
def tubes(X,r0,r1,sides=3):
    """hairs as thin tubes: X (hairs, points, 3)"""
    n,m,_=X.shape; T=un(np.gradient(X,axis=1)); a=un(np.cross(T,np.array([.31,.17,.93]))); b=np.cross(T,a); r=(r0+(r1-r0)*np.linspace(0,1,m)**1.5)[None,:,None]; V=np.stack([X+r*(a*math.cos(2*np.pi*k/sides)+b*math.sin(2*np.pi*k/sides)) for k in range(sides)],2).reshape(-1,3); i,j,k=[q.ravel() for q in np.meshgrid(np.arange(n),np.arange(m-1),np.arange(sides),indexing='ij')]; o=i*m*sides+j*sides; k2=(k+1)%sides; return V,np.stack([o+k,o+k2,o+sides+k2,o+sides+k],1)
def mesh_of(name,V,F,mats,C,mi=None):
    me=bpy.data.meshes.new(name); me.from_pydata(np.asarray(V).tolist(),[],[list(map(int,f)) for f in F]); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool)); me.update(); o=bpy.data.objects.new(name,me); C.objects.link(o)
    if mi is not None: me.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    return o
def eyes_new(who,D,C,skin,centre,R,lash=1.):
    """eyes, tears, corner and lashes of one person. skin: the finished skin mesh, centre: middle of both eyeballs by side, R: their radius in millimetres.
    returns the objects eyes (moves with the bones eye.L/R), wet and lashes (move with the skin beside them)"""
    a,cl=eye_mats(who,D); tree=bvh_of([skin]); g=np.random.default_rng(D['face']); hl=math.sqrt(R*R-RL*RL); tl=math.asin(RL/R); V=[];F=[];U=[];MI=[];WH=[];SD=[]; wV=[];wF=[];wM=[]; LX=[]; lids={}
    th=np.r_[np.linspace(math.pi,1.25,12),np.linspace(1.15,tl+.03,14)]; ball=[(R*math.sin(q),R*math.cos(q)) for q in th]+[(RL,hl),(RL-.10,hl-.09),(RL-.32,hl-.30)]; ir=np.linspace(RL-.45,RP,9); iv=[(r,hl-.36+.42*((RL-.45-r)/(RL-.45-RP))**1.3) for r in ir]; hp=iv[-1][1]; pu=[(RP-.06,hp-.06),(RP-.10,hp-.40),(.9,hp-1.2),(.01,hp-1.4)]; prof=ball+iv+pu; uv=[r if q<=math.pi/2 else R+.25*(q-math.pi/2) for (r,_),q in zip(ball[:len(th)],th)]+[p[0] for p in prof[len(th):]]; white=[1.]*(len(th)+1)+[.5,.0]+[0.]*(len(iv)+len(pu)); rc=np.r_[0.01,np.linspace(.6,7.,18)]; cor=[(r,float(bulge(r,R))-(.06 if r>6.8 else 0)) for r in rc][::-1]
    for s,sx in(('L',1),('R',-1)):
        c=np.array(centre[s]); x,zu,zd=outline(tree,c,R); q=np.abs(x)<.004; hi,lo=np.median(zu[q]),np.median(zd[q]); dz=float(np.clip((hi+lo)/2+.0008,-.0022,.0022)); c=c+[0,0,dz]; centre[s]=c; print(f'   eye {s}: lids {hi*1000:.1f} above and {-lo*1000:.1f} mm below the middle, eyeball moved by {dz*1000:.1f} mm')          # the upper lid covers the edge of the iris, the lower one touches it
        v,f,u=turn_round(prof,48,c,sx,uv); n=len(V); V+=v; F+=[tuple(q+n for q in w) for w in f]; U+=u; MI+=[0]*len(f); WH+=list(np.repeat(white,48)); SD+=[s]*len(v); v,f,u=turn_round(cor,48,c,sx); n=len(V); V+=v; F+=[tuple(q+n for q in w) for w in f]; U+=u; MI+=[1]*len(f); WH+=[1.]*len(v); SD+=[s]*len(v)
        x,zu,zd=outline(tree,c,R); lids[s]=(x,zu,zd); print(f'   eye {s}: radius {R:.1f} mm, opening {np.ptp(x)*1000:.1f} x {(zu-zd).max()*1000:.1f} mm'); y=lambda x,z:c[1]-bulge(np.hypot(x,z)*1000,R)*.001
        i=np.linspace(2,len(x)-3,40).astype(int); X=np.stack([c[0]+x[i],y(x[i],zd[i])-.00004,c[2]+zd[i]+.00002],1); m=len(i); rr=.00024*np.sin(np.linspace(.12,math.pi-.12,m))**.5; T_=un(np.gradient(X,axis=0)); e1=un(np.cross(T_,[0,-1.,0])); e2=np.cross(T_,e1); q=np.stack([X+rr[:,None]*(e1*math.cos(k*math.pi/3)+e2*math.sin(k*math.pi/3)) for k in range(6)],1).reshape(-1,3); n=len(wV); wV+=q.tolist(); f=[(n+j*6+k,n+j*6+(k+1)%6,n+j*6+6+(k+1)%6,n+j*6+6+k) for j in range(m-1) for k in range(6)]; wF+=f; wM+=[0]*len(f)
        xi=x[0] if sx>0 else x[-1]; xm=xi+sx*.0013; zm=float(np.interp(xm,x,(zu+zd)/2)); cc=np.array([c[0]+xm,y(xm,zm)+.0007,c[2]+zm]); n=len(wV); nu,nv=12,7; tt=np.linspace(.05,math.pi-.05,nv); sph=[(cc+np.array([.0022*math.sin(a_)*math.cos(b_),.0014*math.cos(a_)*-1 if False else -.0014*math.sin(a_)*math.sin(b_),.0015*math.cos(a_)])*(1+.10*math.sin(3*b_+a_*2))).tolist() for a_ in tt for b_ in np.arange(nu)*2*math.pi/nu]; wV+=sph; f=[(n+j*nu+k,n+j*nu+(k+1)%nu,n+(j+1)*nu+(k+1)%nu,n+(j+1)*nu+k) for j in range(nv-1) for k in range(nu)]; wF+=f; wM+=[1]*len(f)
        W=x[-1]-x[0]
        for up,cnt,L in((True,118,.0094),(False,58,.0053)):
            u=np.sort(g.uniform(.13,.985,cnt)); u=u if sx>0 else 1-u; xx=x[0]+W*u; lat=(u if sx>0 else 1-u); z0=np.interp(xx,x,zu)+.0009+g.normal(0,.00014,cnt) if up else np.interp(xx,x,zd)-.0010+g.normal(0,.00016,cnt); R0=[]
            for a_,b_ in zip(xx,z0): h=tree.ray_cast(Vector((c[0]+a_,c[1]-.05,c[2]+b_)),Vector((0,1,0)),.09)[0]; R0.append(tuple(h) if h is not None else (c[0]+a_,y(a_,b_),c[2]+b_))
            R0=np.array(R0); R0[:,1]+=.00025; w=lat*2-1; d=un(np.stack([sx*w*.62,np.full(cnt,-1.),np.full(cnt,-.10 if up else -.50)],1)+g.normal(0,.075,(cnt,3))); lift=np.array([0,.10,1.]) if up else np.array([0,-.15,-.35]); l=L*lash*g.uniform(.55,1.08,cnt)*np.interp(lat,[.1,.35,.72,1.],[.48,.80,1.,.84]); s_=np.linspace(0,1,6)[None,:,None]; tent=g.normal(0,.10,(cnt,1,3))*s_**2; LX.append(R0[:,None]+(d[:,None]*(s_-.16*s_**2)+lift*((-.06*s_+.60*s_**2) if up else .22*s_**2)+tent)*l[:,None,None])
    E=mesh_of(who+'_eyes',V,F,[a,cl],C,MI); lay=E.data.uv_layers.new(name='UVMap'); lv=np.empty(len(E.data.loops),np.int64); E.data.loops.foreach_get('vertex_index',lv); lay.data.foreach_set('uv',np.array(U,np.float32)[lv].ravel()); put(E.data,'white',WH)
    for s in 'LR': E.vertex_groups.new(name='eye.'+s).add([i for i,q in enumerate(SD) if q==s],1.,'REPLACE')
    wt=mesh_of(who+'_wet',wV,wF,[cl,plain('eyecorner_'+who,tuple(float(q) for q in cx.lab(D['lab'][0]*.72,24,13)),.18,coat=.8)],C,wM); v,f=tubes(np.concatenate(LX),.000048,.000010); q=.35*(1-D['hair']['mel'])**2; la=mesh_of(who+'_lashes',v,f,[plain('lash_'+who,(.010+q*.09,.007+q*.055,.005+q*.03),.42)],C); print(f'   lashes {len(f)*2} triangles')
    # moist rim of the lids on the skin
    v=cov(skin); rim=np.zeros(len(v))
    for s in 'LR':
        c=np.array(centre[s]); x,zu,zd=lids[s]; T=cKDTree(np.r_[np.c_[x,zu],np.c_[x,zd]]); q=v-c; k=(np.linalg.norm(q,axis=1)<.026)&(q[:,1]<-.004); d=T.query(q[k][:,[0,2]])[0]; rim[k]=ss(.0019,.0005,d)
    put(skin.data,'rim',rim); return E,wt,la
