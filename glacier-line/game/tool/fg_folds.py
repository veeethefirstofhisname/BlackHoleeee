"""folds in the clothes of the figures. The garments come smooth out of the sewing (gp_tailor.py); real cloth lies in folds where it is pulled (armpit, crotch), pushed together (elbow, hollow of the knee, waist, shoe) and where it hangs (hem of a shirt). Here every fold is a line on the garment with a width and a height; the lines are placed as they lie on people, a little different on everybody.
    F=Folds(who, garments, P, seed)     garments: {name: dict(kind, stuff, tuck, v, n, W (points x bones), out (points seen from outside))} in person space, metres
    h, g, dark = F.at(name, X, N)       height of the cloth above the smooth garment, its slope in space, and how much a point lies in a hollow (0..1)
python3 fg_folds.py WHO OUT.jpg [views: front back left right]     draws the raw garments of out/raw21 with their folds, grey, in half a minute
Used by figure.py: the height moves the points outwards, the slope goes into the normal picture, the hollows into colour and occlusion."""
import sys,os,math; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np,numba as nb
from scipy.spatial import cKDTree
unit=lambda x:x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-12)
def ease(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
# cloth: height of the folds, their width, soft dents in mm, short creases on a square metre, height of the creases in mm
STUFF=dict(linen=(1.10,.86,1.25,150,.95),poplin=(1.05,.88,1.0,90,.65),twill=(1.,1.,.80,55,.60),jersey=(.80,1.10,.75,16,.40),denim=(1.0,.98,.75,55,.65),canvas=(.95,1.14,.85,50,.70),suiting=(.62,1.45,.22,10,.35),wool=(.62,1.5,.50,12,.40),knit=(.55,1.65,.60,0,0),fleece=(.58,1.7,.75,0,0),corduroy=(.75,1.28,.60,20,.45),felt=(.5,1.6,.4,0,0))
@nb.njit(cache=True,fastmath=True)
def _one(X,N,idx,p,n,a,rad,PW,out,grad,wide,mode):
    """one fold = a row of soft drops laid along a line; p places, n directions out of the cloth, a heights, rad how far each drop reaches. Nothing in it has an edge, so the light finds no scratch. Adds height^PW and its slope"""
    m=len(p); Q=.040
    for ii in range(len(idx)):
        i=idx[ii]; h=gx=gy=gz=0.; x,y,z=X[i,0],X[i,1],X[i,2]; nx,ny,nz=N[i,0],N[i,1],N[i,2]
        for k in range(m):
            dx,dy,dz=x-p[k,0],y-p[k,1],z-p[k,2]; R2=rad[k]*rad[k]; d=dx*dx+dy*dy+dz*dz
            if d>R2+Q*Q: continue
            q=dx*n[k,0]+dy*n[k,1]+dz*n[k,2]; u=1-(q*q)/(Q*Q)
            if u<=0: continue
            t=1-(d-q*q)/R2
            if t<=0: continue
            c=nx*n[k,0]+ny*n[k,1]+nz*n[k,2]; c=(c-.05)/.45
            if c<=0: continue
            c=1. if c>1 else c*c*(3-2*c); w=a[k]*u*u*c; h+=w*t*t*t; g=-6*w*t*t/R2; gx+=g*(dx-q*n[k,0]); gy+=g*(dy-q*n[k,1]); gz+=g*(dz-q*n[k,2])
        if h<=0: continue
        if mode==1: wide[i]+=h**PW
        else: e=h**(PW-1); out[i]+=e*h; grad[i,0]+=e*gx; grad[i,1]+=e*gy; grad[i,2]+=e*gz
def drops(y,no,w,h):
    """a line of a few points as a row of drops close together. The sum of drops of height a and reach R, ds apart, is a ridge of height a*R*32/35/ds"""
    from scipy.interpolate import CubicSpline
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(y,axis=0),axis=1))]; k=max(5,int(math.ceil(L[-1]/(max(w.min(),w.max()*.5)*.85)))+1); u=np.linspace(0,L[-1],k); p=CubicSpline(L,y)(u); n=unit(CubicSpline(L,no)(u)); R=np.interp(u,L,w)*2.78; ds=L[-1]/(k-1); return p,n,np.interp(u,L,h)*ds*35/32/R,R
@nb.njit(cache=True)
def _h(i,j,k,s):
    x=(i*73856093)^(j*19349663)^(k*83492791)^(s*39916801); x=(x^(x>>13))*1274126177; x=x^(x>>16); return (x&0xffff)/65535.
@nb.njit(cache=True,fastmath=True)
def _noise(x,y,z,s):
    i,j,k=int(math.floor(x)),int(math.floor(y)),int(math.floor(z)); u,v,w=x-i,y-j,z-k; o=0.
    fu,fv,fw=u*u*u*(u*(u*6-15)+10),v*v*v*(v*(v*6-15)+10),w*w*w*(w*(w*6-15)+10)
    for a in(0,1):
        for b in(0,1):
            for c in(0,1):
                h=_h(i+a,j+b,k+c,s)*6.2832; q=_h(i+a,j+b,k+c,s+5)*2-1; r=math.sqrt(1-q*q); o+=(fu if a else 1-fu)*(fv if b else 1-fv)*(fw if c else 1-fw)*(r*math.cos(h)*(u-a)+r*math.sin(h)*(v-b)+q*(w-c))
    return o*1.5
@nb.njit(cache=True,fastmath=True)
def dents(X,size,seed):
    """a surface that is nowhere quite even"""
    o=np.zeros(len(X))
    for q in range(len(X)): x,y,z=X[q,0]/size,X[q,1]/size,X[q,2]/size; a=_noise(x*.5,y*.5,z*.5,seed+1); o[q]=_noise(x+a,y+a*.6,z*.7-a,seed+2)+.38*_noise(x*2.3+5.,y*2.3+a,z*1.7,seed+3)
    return o
class Folds:
    P_=2.6                                                                                 # how folds that meet are joined: a high number leaves a sharp hollow between them
    def __init__(s,who,garments,P,seed=1,strong=2.1):
        s.P=P; s.G=garments; s.k=(P['head'][2]-P['foot_l'][2])/1.47 if 'head' in P else 1.; s.r=np.random.default_rng(seed); s.S={}; s.damp={}; s.strong=strong; s.seed=seed; from fg_rig import IX; g=lambda *n:[IX[x] for x in IX if any(x.startswith(q) for q in n)]
        s.arm={t:[IX[x] for x in IX if x.endswith(t) or (t+'_') in x or x[-len(t)-3:-3]==t] for t in('_l','_r')}
        s.arm={t:[IX[x] for x in IX if (x.startswith('upperarm') or x.startswith('lowerarm') or x.startswith('hand') or x.startswith('elbow') or x.startswith('shoulder')) and t in x[-6:]] for t in('_l','_r')}; s.leg={t:[IX[x] for x in IX if (x.startswith('thigh') or x.startswith('calf') or x.startswith('foot') or x.startswith('knee') or x.startswith('ball')) and t in x[-6:]] for t in('_l','_r')}
        for n,q in garments.items():
            s.S[n]=[]; q['stuff_']=STUFF.get(q.get('stuff'),STUFF['twill']); o=q['out']; q['tree']=cKDTree(q['v'][o]); q['no']=np.nonzero(o)[0]
            if q['kind'] in('shirt','tee','jacket','knit','fleece','blazer'): s.top(n,q)
            elif q['kind']=='pants': s.pants(n,q)
            elif q['kind']=='apron': s.apron(n,q)
            s.worn(n,q)
    # ---------------------------------------------------------------- one line on the cloth
    def line(s,n,guess,w,a,peak=.5,sharp=1.,lean=None,near=.05,only=None):
        """guess: points somewhere near the cloth (m x 3) with the direction from which they are looked for; they are laid onto the garment"""
        q=s.G[n]; am,wm=q['stuff_'][:2]; g,e=guess; r=s.r; g=np.asarray(g,float); m=len(g); g=g+unit(np.cross(np.gradient(g,axis=0),e))*(np.interp(np.linspace(0,1,m),np.linspace(0,1,4),r.normal(0,1,4))*.0045)[:,None]
        u0=np.linspace(0,1,m); far=g+e*.06; d,i=q['tree'].query(far,k=40); i=q['no'][np.minimum(i,len(q['no'])-1)]; p,pn=q['v'][i],q['n'][i]; o=((p-g[:,None])*e[:,None]).sum(2); side=np.linalg.norm(p-g[:,None]-o[...,None]*e[:,None],axis=2); fine=(side<.034)&((pn*e[:,None]).sum(2)>0)
        if only is not None: fine&=only(i)
        top=np.where(fine,o,-9.).max(1); w_=np.where(fine&(o>top[:,None]-.014),np.exp(-(side/.011)**2),0)+1e-30; good=fine.any(1)&(np.abs(top)<near+.05); w_/=w_.sum(1)[:,None]; y=g+e*(o*w_).sum(1)[:,None]; no=(pn*w_[...,None]).sum(1)
        if good.mean()<.7: return
        f=np.nonzero(good)[0]; y=y[f[0]:f[-1]+1]; no=no[f[0]:f[-1]+1]; ok_=good[f[0]:f[-1]+1]; j_=np.arange(len(y)); y=np.stack([np.interp(j_,j_[ok_],y[ok_,c]) for c in range(3)],1); no=np.stack([np.interp(j_,j_[ok_],no[ok_,c]) for c in range(3)],1)
        for _ in range(2): y[1:-1]=(y[:-2]+2*y[1:-1]+y[2:])/4; no[1:-1]=no[:-2]+2*no[1:-1]+no[2:]
        no=unit(no); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(y,axis=0),axis=1))]
        if L[-1]<.03: return
        u=u0[f[0]:f[-1]+1]; t=np.where(u<peak,u/max(peak,1e-3),(1-u)/max(1-peak,1e-3)); t=np.sin(np.clip(t,0,1)*np.pi/2)**(1.3*sharp); h=r.uniform(.72,1.28)*a*am*s.strong*t*s.k; wd=r.uniform(.84,1.2)*w*wm*(.62+.38*t)*s.k; sd=unit(np.cross(no,np.gradient(y,axis=0)))*((r.uniform(.5,.95)*r.choice([-1,1]) if lean is None else lean)*wd)[:,None]; s.S[n].append((drops(y,no,wd,h*.78),drops(y+sd,no,wd*1.75,h*.34) if w>.005 else None,drops(y,no,wd*2.3,h*.8)))
    def worn(s,n,q):
        """short creases as in cloth that somebody has worn since the morning; on arms and legs they run rather across"""
        _,_,_,many,mm=q['stuff_']; r=s.r; own=q['no']; many=int(many*dict(shirt=1.25,tee=.9,jacket=1.4,pants=1.35,apron=.45).get(q['kind'],1.2)*s.k**2); V,N=q['v'][own],q['n'][own]; limb=sum(q['W'][own][:,s.arm[t]+s.leg[t]].sum(1) for t in('_l','_r'))
        if not many: return
        c=(V/.03).round().astype(int); _,i=np.unique(c,axis=0,return_index=True)                # points evenly over the cloth, not where the mesh is fine
        for j in r.choice(i,many,replace=many>len(i)):
            e=N[j]; up=np.array([0,0,1.])-e*e[2]; up=up/max(np.linalg.norm(up),1e-6); x=np.cross(e,up); an=r.normal(0,.55) if limb[j]>.6 else r.uniform(-1.57,1.57); d=x*math.cos(an)+up*math.sin(an); t=np.linspace(-.5,.5,7)[:,None]; l=r.uniform(.030,.105); g=V[j]+t*l*d+np.cross(e,d)*(r.normal(0,.0035)*(4*t*t-1)*l/.05); a_,w_,_,_,_=q['stuff_']; s.line(n,(g,np.tile(e,(7,1))),r.uniform(.0020,.0036)/w_,mm*.001*r.uniform(.25,1.35)/a_/1.45,near=.03)
    # ---------------------------------------------------------------- coordinates: along a limb and around it; around the trunk
    def limb(s,a,b,c,front):
        """a: upper joint, b: middle, c: lower one. gives (metres from a, degrees from the front) -> place and direction outwards"""
        A,B,C=(np.asarray(s.P[x],float) for x in(a,b,c)); L1,L2=np.linalg.norm(B-A),np.linalg.norm(C-B); d1,d2=(B-A)/L1,(C-B)/L2
        def at(t,phi,R):
            t,phi=np.broadcast_arrays(np.asarray(t,float),np.asarray(phi,float)); u=ease(L1-.05,L1+.05,t)[:,None]; ax=np.where((t<L1)[:,None],A+d1*t[:,None],B+d2*(t-L1)[:,None]); d=unit(d1*(1-u)+d2*u); f=unit(front-d*(d@front)[:,None]); g=np.cross(d,f); p=np.radians(phi)[:,None]; e=f*np.cos(p)+g*np.sin(p); return ax+e*R,e
        return at,L1,L2
    def trunk(s,n,own):
        v=s.G[n]['v'][own]; z=np.linspace(v[:,2].min(),v[:,2].max(),24); my=np.array([np.median(v[np.abs(v[:,2]-q)<.03][:,1]) if (np.abs(v[:,2]-q)<.03).any() else np.nan for q in z]); my=np.where(np.isfinite(my),my,np.nanmedian(my))
        def at(th,h,R=.13): th,h=np.broadcast_arrays(np.radians(np.asarray(th,float)),np.asarray(h,float)); e=np.stack([np.sin(th),np.cos(th),0*th],1); return np.c_[0*h,np.interp(h,z,my),h]+e*R,e
        return at
    def damper(s,n,d): s.damp[n]=d
    def top(s,n,q):
        P,k,r,kind=s.P,s.k,s.r,q['kind']; W=q['W']; v=q['v']; arm=sum(W[:,s.arm[t]].sum(1) for t in('_l','_r')); own=(arm<.4)&q['out']; T=s.trunk(n,own); on=lambda i:arm[i]<.6; m=9; t=np.linspace(0,1,m); hem=float(np.quantile(v[own][:,2],.012)); hip=(P['thigh_l'][2]+P['thigh_r'][2])/2; waist=hip+.165*k; belt=q.get('belt'); tuck=bool(q.get('tuck')) and belt is not None; J=lambda x,y:r.uniform(x,y); open_=kind in('jacket','fleece','blazer') ; big=1.3 if kind in('jacket','fleece','knit','blazer') else 1.
        sh=(P['upperarm_l'][2]+P['upperarm_r'][2])/2; pit=sh-.115*k; low=max(hem,belt or -9) if tuck else hem
        for sg in(-1,1):
            for back in(0,1):
                f=lambda a:sg*(180-a if back else a)                                         # degrees from the middle of the front or of the back
                for a0,z0,a1,z1,w,a in((74,.022,30,.040,.0085,.0042),(76,-.004,24,-.028,.0090,.0052),(78,-.030,34,-.098,.0100,.0052),(82,-.060,52,-.165,.0110,.0044)):       # pulled from the armpit across chest and back
                    if r.random()<.10: continue
                    g=T(f(a0+J(-5,5)+(a1+J(-12,12)-a0)*t),pit+z0*k+J(-.010,.010)+(z1-z0+J(-.035,.02))*k*t-.010*np.sin(np.pi*t)); s.line(n,g,w*big,a*J(.8,1.45)*(.85 if back else 1.),peak=.30,only=on)
                x,y=J(70,82),J(16,40); s.line(n,T(f(x+(y-x)*t),pit-.02*k-J(.17,.27)*k*t**1.25),.0115*big,.0046,peak=.35,only=on)          # one long one down to the front edge or the small of the back
                if back: x,y=J(48,62),J(12,30); s.line(n,T(f(x+(y-x)*t),sh-.055*k-J(.13,.20)*k*t),.0135*big,.0034,peak=.45,only=on)          # over the shoulder blade
                for i in range(r.integers(2,4)): c,z=J(62,112),waist+J(-.05,.075)*k; sl=J(.012,.035)*r.choice([-1,1]); g=T(f(c)+sg*np.linspace(-1,1,m)*J(18,34),z+sl*np.linspace(-1,1,m)-.008*np.sin(np.pi*t)); s.line(n,g,.0085*big,.0036,only=on)       # pushed together above the hip
            g=T(sg*(52-44*t),sh-.055*k-(.125*k)*t); (not back and 0) or s.line(n,g,.0125*big,.0022 if kind!='tee' else .0016,peak=.4,only=on)
        for i in range(3): z=waist+(.012+.050*i+J(-.012,.012))*k; c,wd=180+J(-22,22),J(34,60); s.line(n,T(c+np.linspace(-1,1,m)*wd,z+.020*k*(np.linspace(-1,1,m)**2)),.0125*big,.0034,only=on)          # swags in the small of the back
        if tuck:                                                                                # a shirt that hangs a little over the belt, gathered below it
            c=-180+J(0,14)
            while c<180:
                if abs(c)>12: L=J(.055,.125)*k; s.line(n,T(c+J(-6,6)*t,belt-.035+(L+.035)*t),J(.0055,.0090),J(.0026,.0056),peak=.34,only=on)
                c+=J(11,21)
            for i in range(7): c=J(-170,170); s.line(n,T(c+np.linspace(-1,1,m)*J(16,30),belt+J(.035,.085)*k+J(-.010,.010)*np.linspace(-1,1,m)),.0095,.0034,only=on)
        elif hem<waist+.05:                                                                   # what hangs free falls in pipes that grow towards the hem
            c=-180+J(0,20)
            while c<180:
                L=J(.20,.40)*k; (abs(c)>14 or not open_) and s.line(n,T(c+J(-11,11)*t,hem-.05+(L+.05)*t),J(.012,.019)*big,J(.0032,.0066)*(.85 if open_ else 1.),peak=.24,only=on); c+=J(20,34)
        for u,sg in(('_l',-1),('_r',1)): s.sleeve(n,q,u,sg,W[:,s.arm[u]].sum(1),big)
        # stiff parts: collar, front edge, cuffs
        neck=np.array(P['neck_01'],float)
        def damp(X,N):
            d=ease(.082*k,.125*k,np.hypot(X[:,0]-neck[0],X[:,1]-neck[1])); d=1-(1-d)*ease(sh-.075*k,sh-.005*k,X[:,2]); d=d*(1-.6*(1-ease(.012,.028,np.abs(X[:,0])))*(X[:,1]>neck[1])*(kind in('shirt','jacket','blazer')))
            for u in('_l','_r'):
                e=q.get('cuff'+u)
                if e is not None: S_,D_,end=e; along=(X-S_)@D_; d=np.where((np.sign(X[:,0])==np.sign(S_[0]))&(np.abs(X[:,0])>.9*abs(S_[0])-.0),d*(1-.85*ease(end-.055,end-.038,along)),d)
            return d
        s.damper(n,damp)
    def sleeve(s,n,q,u,sg,w,big):
        P,k,r=s.P,s.k,s.r; S,E,H=(np.array(P[x+u],float) for x in('upperarm','lowerarm','hand')); own=(w>.6)&q['out']
        if own.sum()<60: return
        at,L1,L2=s.limb('upperarm'+u,'lowerarm'+u,'hand'+u,unit((S+H)/2-E)); v=q['v'][own]; d1,d2=unit(E-S),unit(H-E); al=np.where((v-E)@d2>0,L1+(v-E)@d2,(v-S)@d1); end=float(np.quantile(al,.99)); m=9; t=np.linspace(0,1,m); c_=np.linspace(-1,1,m); J=lambda x,y:r.uniform(x,y); on=lambda i:w[i]>.35; long=end>L1+.45*L2; R=.05
        if long and q['kind'] in('shirt','jacket','blazer'): q['cuff'+u]=(E,d2,end-L1)
        out_=90*(1 if np.cross(d1,unit((S+H)/2-E))[0]*sg>0 else -1)                             # degrees that look away from the trunk
        for a0,t0,a1,t1,w_,a in((out_*.9,.010,out_*.1,.105,.0100,.0038),(out_*1.3,.020,out_*2.1,.115,.0100,.0036),(out_*.5,.045,-out_*.4,.155,.0092,.0032)): s.line(n,at((t0+J(-.01,.01)+(t1-t0+J(-.015,.015))*t)*k,a0+(a1-a0)*t,R),w_*big,a,peak=.4,only=on)
        if end>L1-.06:                                                                       # elbow: pushed together inside, zigzag
            z=-1
            for x in np.arange(-.085,.080,.0235 if big==1. else .031)*k:
                z=-z; s.line(n,at(L1+x+J(-.005,.005)+z*J(.007,.017)*c_,J(-34,34)+c_*J(58,92),R),.0074*big,.0052*math.exp(-.5*(x/(.052*k))**2)+.0012,only=on)
            for i in range(3): s.line(n,at(L1+J(-.06,.03)+J(.05,.09)*c_,180+J(-55,55)+c_*J(4,14),R),.0092*big,.0022,only=on)
        for i in range(3 if end>.16 else 0): x=J(.085,max(.10,min(end,L1)-.075)); s.line(n,at(x+J(.012,.030)*r.choice([-1,1])*c_,J(-180,180)+c_*J(40,75),R),.0092*big,.0028,only=on)
        if long:
            z=1; x=L1+.105*k
            while x<end-.055: z=-z; s.line(n,at(x+z*J(.008,.024)*c_,J(-70,70)+(180 if r.random()<.35 else 0)+c_*J(55,100),R),.0084*big,.0020+.0026*ease(L1+.06,end-.05,x),only=on); x+=J(.026,.040)*big*k
        elif end<L1-.03: [s.line(n,at(end+.03-J(.08,.13)*t,c+J(-8,8)*t,R),.011*big,.0028,peak=.35,only=on) for c in np.arange(-160,180,58)+J(-12,12)]
    def pants(s,n,q):
        P,k,r=s.P,s.k,s.r; v=q['v']; o=q['out']; J=lambda x,y:r.uniform(x,y); m=9; t=np.linspace(0,1,m); c_=np.linspace(-1,1,m); wide=q.get('cut')=='wide'; W=q['W']; top=float(np.quantile(v[o][:,2],.995)); H=(np.array(P['thigh_l'])+np.array(P['thigh_r']))/2; mid=o&(np.abs(v[:,0])<.012)&(v[:,2]<H[2]+.06*k); zc=float(np.quantile(v[mid][:,2],.03)) if mid.sum()>5 else H[2]-.075*k; T=s.trunk(n,o&(v[:,2]>zc))
        def flat(x,z,back): x,z=np.broadcast_arrays(np.asarray(x,float),np.asarray(z,float)); e=np.tile([0.,-1. if back else 1.,0.],(len(x),1)); e[:,0]=x*2.2; e=unit(e); return np.c_[x,np.full(len(x),H[1]+(-.05 if back else .05)),z],e
        for sg in(-1,1):
            for i,(x0,z0,x1,z1,a) in enumerate(((.022,.048,.118,.082,.0036),(.024,.026,.128,.044,.0046),(.026,.004,.126,.004,.0050),(.030,-.022,.120,-.040,.0044),(.034,-.050,.112,-.088,.0034))):
                if r.random()<.88: s.line(n,flat(sg*k*(x0+J(-.006,.022)+(x1-x0+J(-.055,.016))*t),zc+k*(z0+J(-.011,.011)+(z1-z0+J(-.018,.018))*t-J(.004,.016)*np.sin(np.pi*t)),0),.0080*J(.8,1.25),a*J(.55,1.35),peak=J(.2,.45))          # rays from the crotch
            for i,(x0,z0,x1,z1,a) in enumerate(((.026,.018,.125,.050,.0034),(.030,-.010,.135,.010,.0046),(.034,-.040,.130,-.040,.0044),(.038,-.072,.120,-.092,.0032))):
                if r.random()<.85: s.line(n,flat(sg*k*(x0+J(-.006,.022)+(x1-x0+J(-.055,.016))*t),zc+k*(z0+J(-.012,.012)+(z1-z0+J(-.018,.018))*t-J(.006,.020)*np.sin(np.pi*t)),1),.0088*J(.8,1.3),a*J(.55,1.3),peak=J(.25,.5))          # below the seat
        for u,sg in(('_l',-1),('_r',1)):
            w=W[:,s.leg[u]].sum(1); own=(w>.6)&o
            if own.sum()<80: continue
            A,B,C=(np.array(P[x+u],float) for x in('thigh','calf','foot')); fr=np.array([0,1.,0]); at,L1,L2=s.limb('thigh'+u,'calf'+u,'foot'+u,fr); g=v[own]; d2=unit(C-B); d1=unit(B-A); al=np.where((g-B)@d2>0,L1+(g-B)@d2,(g-A)@d1); end=float(np.quantile(al,.992)); on=lambda i,w=w:w[i]>.3; R=.075; out_=90*(1 if np.cross(d1,fr)[0]*sg>0 else -1)
            if end>L1+.10:
                z=1
                for x in np.arange(-.085,.080,.024)*k: z=-z; s.line(n,at(L1+x+z*J(.006,.018)*c_,180+J(-28,28)+c_*J(48,80),R),.0084*(1.2 if wide else 1),(.0052*math.exp(-.5*(x/(.050*k))**2)+.0012)*(.6 if wide else 1),only=on)          # hollow of the knee
                for i in range(5 if not wide else 2): y=r.choice([-1,1]); x=J(-.075,.065)*k; s.line(n,at(L1+x+J(.010,.032)*y*r.choice([-1,1])*t,y*(26+J(0,14)+J(45,70)*t),R),.0082,.0026,peak=.35,only=on)          # beside the kneecap
                for i in range(3): s.line(n,at(L1+J(.07,.12)+J(.12,.20)*t,J(-150,150)+J(-18,18)*t,R),.0125,.0024 if not wide else .0040,only=on)
            for i in range(3): p0=out_*J(.2,.9); s.line(n,at((J(.06,.13)+J(.16,.27)*t)*k,p0-out_*J(.5,1.0)*t,R),.0135,.0030,peak=.4,only=on)
            for i in range(2): s.line(n,at((J(.05,.12)+J(.14,.26)*t)*k,180+J(-60,60)+J(-20,20)*t,R),.0130,.0028,peak=.35,only=on)
            if end>L1+.75*L2 and not wide:                                                   # it stands on the shoe
                z=1; x=end-.026
                while x>end-.150*k: z=-z; far=(end-x)/(.15*k); s.line(n,at(x+z*J(.006,.018)*c_,J(-60,60)+(180 if r.random()<.4 else 0)+c_*J(60,115),R),.0098,.0070*(1-.72*far),only=on); x-=J(.021,.032)*k
            if wide or end<L1: [s.line(n,at(end+.05-J(.19,.40 if wide else .26)*k*t,c+J(-10,10)*t,R),.0165 if wide else .012,J(.0040,.0078) if wide else .0036,peak=.24,only=on) for c in np.arange(-165,190,42)+J(-10,10)]
            q['end'+u]=(B,d2,end-L1)
        def damp(X,N):
            d=1-ease(top-.052,top-.040,X[:,2])
            for u in('_l','_r'):
                if 'end'+u in q: B_,D_,e=q['end'+u]; d=np.where(np.sign(X[:,0])==np.sign(B_[0]),d*(1-.75*ease(e-.024,e-.010,(X-B_)@D_)),d)
            return d
        s.damper(n,damp)
    def apron(s,n,q):
        P,k,r=s.P,s.k,s.r; v=q['v'][q['out']]; T=s.trunk(n,q['out']); J=lambda x,y:r.uniform(x,y); hem=float(np.quantile(v[:,2],.01)); t=np.linspace(0,1,9); my=float(np.median(v[:,1])); z_=np.arange(hem+.2,float(v[:,2].max()),.01); th_=np.array([np.quantile(np.abs(np.arctan2(v[q][:,0],v[q][:,1]-P['pelvis'][1])),.98) if (q:=np.abs(v[:,2]-a)<.006).sum()>6 else 0 for a in z_]); wa=float(z_[np.nonzero(th_>1.15)[0].max()]) if (th_>1.15).any() else (P['thigh_l'][2]+P['thigh_r'][2])/2+.26*k
        for c in np.arange(-62,70,24)+J(-6,6): s.line(n,T(c+J(-6,6)*t,hem-.05+(min(wa-hem,.5)+.05-J(.03,.12))*t),.0165,J(.0034,.0060),peak=.25)
        for c in np.arange(-66,70,17): s.line(n,T(c+J(-9,9)+J(-12,12)*t,wa+.004-J(.05,.17)*t),.0085,J(.0018,.0046),peak=.12)          # gathered under the string
        for i in range(3): s.line(n,T(J(-40,40)+np.linspace(-1,1,9)*J(14,26),wa+J(.03,.16)+J(-.012,.012)*np.linspace(-1,1,9)),.0095,.0026)
        s.damper(n,lambda X,N:np.ones(len(X)))
    # ---------------------------------------------------------------- the cloth itself
    def at(s,n,X,N,eps=.0006):
        """height, slope (a vector along the cloth) and how much each point lies in a hollow"""
        X=np.ascontiguousarray(X,float); N=np.ascontiguousarray(unit(np.asarray(N,float))); q=s.G[n]; P_=s.P_; o,wd,g=np.zeros(len(X)),np.zeros(len(X)),np.zeros((len(X),3)); tree=cKDTree(X) if len(X)<4e6 else None; no_=np.zeros((1,3))
        for one,two,far in s.S.get(n,()):
            for k,d in enumerate((one,two,far)):
                if d is None: continue
                p,nn,a,R=d; lo,hi=p.min(0)-R.max()-.002,p.max(0)+R.max()+.002; i=np.nonzero((X[:,0]>lo[0])&(X[:,0]<hi[0])&(X[:,1]>lo[1])&(X[:,1]<hi[1])&(X[:,2]>lo[2])&(X[:,2]<hi[2]))[0] if tree is None else np.sort(np.unique(np.concatenate([np.asarray(j,int) for j in tree.query_ball_point(p[::max(1,int(R.max()*.5/max(np.linalg.norm(p[-1]-p[0])/len(p),1e-4)))],R.max()*1.45)]))) if len(p) else no_
                if len(i): _one(X,N,i,p,nn,a,R,P_,o,g,wd,1 if k==2 else 0)
        h=np.maximum(o,1e-30)**(1/P_); g*=np.where(o>1e-24,h/np.maximum(o,1e-24),0)[:,None]; h=np.where(o>1e-24,h,0); wd=wd**(1/P_)
        a=np.where(np.abs(N[:,2:3])<.8,np.array([[0,0,1.]]),np.array([[1.,0,0]])); a=unit(np.cross(a,N)); b=np.cross(N,a); D=s.damp.get(n) or (lambda X,N:np.ones(len(X))); C=lambda X:q['stuff_'][2]*.0011*dents(np.ascontiguousarray(X),.046,s.seed); d,c=D(X,N),C(X)
        for e in(a,b): u,v=X+e*eps,X-e*eps; g+=e*((C(u)-C(v))/(2*eps))[:,None]; q_=(D(u,N)-D(v,N))/(2*eps); g[:]=np.where(True,g,g); s_=((h+c)*q_)[:,None]*e; g+=s_/np.maximum(d,.05)[:,None]
        g*=d[:,None]; g-=N*(g*N).sum(1)[:,None]; l=np.linalg.norm(g,axis=1,keepdims=True); g=g*(np.tanh(l/1.15)*1.15/np.maximum(l,1e-9)); return (h+c)*d,g,np.clip(np.maximum(wd-h,0)*d/.0032,0,1)
def garments(D,I,raw,P,wear,who):
    """the pieces of clothing of one figure as Folds wants them. D, I: raw.npz and raw.json, raw: points in person space, wear: the wardrobe of the person (gp_wear.py)"""
    import fg_rig as rg; d=dict(tee='jersey',shirt='linen',jacket='twill',pants='twill',knit='knit',fleece='fleece',blazer='suiting',apron='canvas'); names={int(p):x for p,x in I['parts'].items()}; G={}; list_={}
    for g in wear: g['kind'] in d and list_.setdefault(who+'_'+('jacket' if g['kind'] in('blazer','fleece') and who+'_'+g['kind'] not in names.values() else g['kind']),g)
    for k in sorted(x[:-2] for x in D.files if x.endswith('|v') and x.startswith('cloth')):
        part=D[k+'|part']; lv=D[k+'|lv']; tl=D[k+'|tl']; fl=raw['flip']; n=np.zeros((len(raw[k]),3)); np.add.at(n,lv[tl.ravel()],D[k+'|n'].astype(float)[tl.ravel()]*fl); n=unit(n); ins=D[k+'|a_inside'] if k+'|a_inside' in D.files else np.zeros(len(part))
        for p in np.unique(part[lv[tl.ravel()]]):
            nm=names.get(int(p),''); g=list_.get(nm)
            if g is None: continue
            at=np.nonzero(part==p)[0]; pos=np.full(len(part),-1); pos[at]=np.arange(len(at)); gv=pos[D[k+'|gv']]; q=gv>=0; W=rg.gather(raw[k][at],I['slots'][k]['groups'],D[k+'|gi'][q].astype(int),gv[q],D[k+'|gw'][q].astype(float),P); G[nm]=dict(kind=g['kind'],stuff=g.get('stuff',d[g['kind']]),tuck=g.get('tuck',False),cut=g.get('cut'),v=raw[k][at],n=n[at],W=W,out=(ins[at]<.5)&(np.linalg.norm(n[at],axis=1)>.5),slot=k,part=int(p),at=at)
    pa=[q for q in G.values() if q['kind']=='pants']
    for q in G.values():
        if pa: q['belt']=float(np.quantile(pa[0]['v'][:,2],.99))
    return G
TOPS=('shirt','tee','knit','fleece')          # jackets are lined and come out smooth
def calm_where(P,q,k=1.):
    """where the sewing leaves a nest of small round hills: the shoulders, from the armpits upwards, and the first hand's width of the sleeves; not the collar, not the front edge with its buttons or its zip"""
    from fg_rig import IX; v=q['v']; sh=(P['upperarm_l'][2]+P['upperarm_r'][2])/2; pit=sh-.115*k; neck=np.array(P['neck_01'],float); arm=q['W'][:,[IX[x] for x in IX if any(x.startswith(y) for y in('upperarm','lowerarm','hand','elbow'))]].sum(1); far=np.minimum(*[np.linalg.norm(v-np.array(P['upperarm'+s],float),axis=1) for s in('_l','_r')])
    at=np.where(arm>.5,1-ease(.10*k,.16*k,far),ease(pit-.035*k,pit-.003*k,v[:,2])); at=at*np.maximum(ease(.080*k,.115*k,np.hypot(v[:,0]-neck[0],v[:,1]-neck[1])),ease(sh-.02*k,sh-.075*k,v[:,2])); return at*np.where(v[:,1]>neck[1],ease(.026,.046,np.abs(v[:,0])),1.) if q['kind']!='tee' else at
def calm(F,D,say=print):
    """works out for every garment of the trunk how far each point has to move so that the round hills go (fg_calm.py)"""
    import fg_calm
    for n,q in F.G.items():
        q['calm']=np.zeros(len(q['at']))
        if q['kind'] not in TOPS: continue
        pos=np.full(len(D[q['slot']+'|part']),-1); pos[q['at']]=np.arange(len(q['at'])); f=pos[D[q['slot']+'|lv'][D[q['slot']+'|tl']]]; f=f[(f>=0).all(1)]; out=D[q['slot']+'|a_inside'][q['at']]<.5 if q['slot']+'|a_inside' in D.files else q['out']; f=f[out[f].all(1)]
        if len(f)>200: q['calm']=fg_calm.calm(q['v'],f,calm_where(F.P,q,F.k),say,n)[0]
def lay(F,src,LIT,D,say=print,shoes=()):
    """the folds are not only light: the points of the outermost layer move with them, so that the outline of a sleeve shows them too. What something else lies on (a strap, an apron, the jacket) stays where it is, and beside it the cloth rises slowly"""
    calm(F,D,say); foot=[src[k]['v'][np.isin(D[k+'|part'][src[k]['at']],list(shoes))] for k in src]; foot=np.concatenate(foot) if foot else np.zeros((0,3)); foot=cKDTree(foot) if len(foot) else None
    for n,q in F.G.items():
        k=q['slot']
        if k not in src: continue
        M=src[k]; at=M['at']; mine=np.nonzero(D[k+'|part'][at]==q['part'])[0]
        if len(mine)<50: continue
        ins=D[k+'|a_inside'][at[mine]]>.5 if k+'|a_inside' in D.files else np.zeros(len(mine),bool); v,no=M['v'][mine],unit(M['n'][mine]); lit=LIT[k][at[mine]]; o=np.nonzero(~ins)[0]; bright=o[lit[o]>.05]; hid=o[lit[o]<.020]; w=np.ones(len(mine))
        if len(bright)<50: continue
        if len(hid): d,_=cKDTree(v[bright]).query(v[hid],distance_upper_bound=.007); hid=hid[~np.isfinite(d)]          # not what lies under one's own pocket or button strip
        if len(hid): d,_=cKDTree(v[hid]).query(v,distance_upper_bound=.05); w=ease(.005,.030,np.where(np.isfinite(d),d,.05))
        w[~ins]*=ease(.010,.045,np.maximum(lit[~ins],0)+.04*(w[~ins]>.99))
        if foot is not None and q['kind']=='pants': d,_=foot.query(v,distance_upper_bound=.07); w*=ease(.015,.055,np.where(np.isfinite(d),d,.07))          # a hem that lies on the shoe stays as it was sewn
        pos=np.full(len(D[k+'|part']),-1); pos[q['at']]=np.arange(len(q['at'])); still=q['calm'][pos[at[mine]]]*w; q['still']=np.zeros(len(q['at'])); q['still'][pos[at[mine][o]]]=still[o]
        h=np.zeros(len(mine)); h[o]=np.maximum(F.at(n,v[o],no[o])[0],-.0012)*w[o]+still[o]
        if ins.any(): d,j=cKDTree(v[o]).query(v[ins],k=24,distance_upper_bound=.018); j=np.where(np.isfinite(d),j,len(o)); h[ins]=np.minimum(np.r_[h[o],9.][j].min(1),h[o].max()); h[ins]=np.where(h[ins]<1,h[ins],0)-.0002          # the inner side has large flat triangles: it follows the lowest place of the outer side near it, else it looks through the hollows between two folds
        M['v'][mine]=v+np.where(ins[:,None],-no,no)*h[:,None]; say('   folds of',n,len(F.S[n]),'lines,','height mm',(np.quantile(h[~ins],[.5,.9,.99])*1000).round(1).tolist())
def paint(F,k,x,M,D,flip,spread):
    """the slope of the folds goes into the picture of the normals (16 bit, in space); gives back how much every pixel lies in a hollow"""
    S=x.shape[0]; dark=np.zeros((S,S),np.float32); part=D[k+'|part'][M['at']]; ins=(D[k+'|a_inside'][M['at']]>.5).astype(float) if k+'|a_inside' in D.files else np.zeros(len(part))
    for n,q in F.G.items():
        if q['slot']!=k: continue
        f=M['f'][(part[M['f']]==q['part']).all(1)]
        if not len(f): continue
        import fg_calm; pos=np.full(len(D[k+'|part']),-1); pos[q['at']]=np.arange(len(q['at'])); fr=pos[D[k+'|lv'][D[k+'|tl']]]; fr=fr[(fr>=0).all(1)]; out_=D[k+'|a_inside'][q['at']]<.5 if k+'|a_inside' in D.files else q['out']; fr=fr[out_[fr].all(1)]; sl=np.zeros((len(M['v']),3)); my=np.nonzero(part==q['part'])[0]
        if np.abs(q.get('still',np.zeros(1))).max()>1e-5: sl[my]=fg_calm.slope(q['v'],fr,q['still'])[pos[M['at'][my]]]
        A,m=spread(M['uv'],f,np.c_[M['v'],M['n'],ins,sl],S); yy,xx=np.nonzero(m); A=A[yy,xx].astype(float)
        for c in range(0,len(yy),400000):
            a=A[c:c+400000]; y_,x_=yy[c:c+400000],xx[c:c+400000]; sg=np.where(a[:,6]>.5,-1.,1.)[:,None]; N=unit(a[:,3:6]); h,g,d=F.at(n,a[:,:3],N*sg); g=g+a[:,7:10]; b=x[y_,x_].astype(float)/32767.5-1; b=unit(b)*flip; g=g*sg; b=unit(b-(g-b*(g*b).sum(1)[:,None])); x[y_,x_]=np.clip((b*flip+1)*32767.5+.5,0,65535).astype(x.dtype); dark[y_,x_]=np.where(sg[:,0]>0,d,0)
    return dark
def wardrobe(who):
    import importlib.util; B=os.environ.get('GL_B','/tmp/claude-0/s/952884577171/scratchpad/b3d'); os.environ['GP_WEAR']='all'; q=importlib.util.spec_from_file_location('gp_wear',next(p for p in(B+'/py/gp_wear.py',os.path.dirname(os.path.abspath(__file__))+'/gp/gp_wear.py') if os.path.exists(p))); m=importlib.util.module_from_spec(q); q.loader.exec_module(m); return m.WEAR[who]['wear']
@nb.njit(cache=True,fastmath=True)
def _raster(Q,F,H,W,z,tid,ba):
    for t in range(len(F)):
        a,b,c=F[t]; ax,ay,bx,by,cx,cy=Q[a,0],Q[a,1],Q[b,0],Q[b,1],Q[c,0],Q[c,1]; D=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        if abs(D)<1e-9: continue
        for y in range(max(0,int(math.ceil(min(ay,by,cy)))),min(H-1,int(math.floor(max(ay,by,cy))))+1):
            for x in range(max(0,int(math.ceil(min(ax,bx,cx)))),min(W-1,int(math.floor(max(ax,bx,cx))))+1):
                w1=((x-ax)*(cy-ay)-(y-ay)*(cx-ax))/D; w2=((bx-ax)*(y-ay)-(by-ay)*(x-ax))/D; w0=1-w1-w2
                if w0<0 or w1<0 or w2<0: continue
                d=w0*Q[a,2]+w1*Q[b,2]+w2*Q[c,2]
                if d<z[y,x]: z[y,x]=d; tid[y,x]=t; ba[y,x,0]=w0; ba[y,x,1]=w1; ba[y,x,2]=w2
if __name__=='__main__':
    import json,time,cv2,fg_rig as rg; t0=time.time(); who,out=sys.argv[1:3]; views=[x for x in sys.argv[3:] if '=' not in x] or ['front','back','left']; opt=dict(x.split('=',1) for x in sys.argv[3:] if '=' in x); B=os.environ.get('GL_B','/tmp/claude-0/s/952884577171/scratchpad/b3d'); folder=opt.get('raw',B+'/out/raw21/'+who); D=np.load(folder+'/raw.npz'); I=json.load(open(folder+'/raw.json')); J=I['joints']; turn=rg.ahead(J); flip=np.array([turn,turn,1.]); keys=[k[:-2] for k in D.files if k.endswith('|v')]; raw={k:D[k+'|v'].astype(float)*flip for k in keys}; P=rg.skeleton({n:np.array(q)*[turn,turn,1,turn,turn,1] for n,q in J.items()}); raw['flip']=flip; G=garments(D,I,raw,P,wardrobe(who),who); F=Folds(who,G,P,sum(map(ord,who)),float(opt.get("strong",2.1))); print({n:(q['kind'],q['stuff'],len(F.S[n]),'lines') for n,q in G.items()},'%.1f s'%(time.time()-t0)); H,W=int(opt.get('h',860)),int(opt.get('w',520)); I_=[]
    lo,hi=np.quantile(np.concatenate([q['v'][:,2] for q in G.values()]),[.0,1.]); mid,span=(lo+hi)/2,(hi-lo)*1.06
    if 'z' in opt: mid,span=[float(x) for x in opt['z'].split(',')]
    for vw in views:
        ang=math.radians(dict(front=0,back=180,left=-90,right=90,q=35,qb=145).get(vw,0)); e=np.array([math.sin(ang),math.cos(ang),0]); rt=np.array([-e[1],e[0],0]); s=H/span; z=np.full((H,W),1e9); tid=np.full((H,W),-1); ba=np.zeros((H,W,3)); V,N,T_,C,K=[],[],[],[],0; own=[]
        for i,(n,q) in enumerate(G.items()):
            tl=D[q['slot']+'|tl']; lv=D[q['slot']+'|lv']; f=lv[tl]; pos=np.full(len(D[q['slot']+'|part']),-1); pos[q['at']]=np.arange(len(q['at'])); f=pos[f]; f=f[(f>=0).all(1)]; V.append(q['v']); N.append(q['n']); T_.append(f+K); own.append(np.full(len(f),i)); K+=len(q['v'])
        sk=D['skin|lv'][D['skin|tl']]; V.append(raw['skin']); N.append(raw['skin']*0+[0,0,1]); T_.append(sk+K); own.append(np.full(len(sk),-1)); V,N,T_,own=np.concatenate(V),np.concatenate(N),np.concatenate(T_),np.concatenate(own); c0=(P['foot_l']+P['foot_r'])/2 if vw in('left','right') else np.zeros(3)
        Q=np.c_[((V-c0)@rt)*s+W/2,(mid-V[:,2])*s+H/2,-(V@e)]; _raster(Q,T_,H,W,z,tid,ba); im=np.full((H,W,3),.42); hit=tid>=0; t=tid[hit]; b=ba[hit]; X=(V[T_[t]]*b[...,None]).sum(1); M=unit((N[T_[t]]*b[...,None]).sum(1)); fc=unit(np.cross(V[T_[t][:,1]]-V[T_[t][:,0]],V[T_[t][:,2]]-V[T_[t][:,0]])); M=np.where(own[t][:,None]<0,fc*np.sign(fc@e)[:,None],M); dk=np.zeros(len(t))
        if opt.get('plain')!='1':
            for i,n in enumerate(G):
                j=np.nonzero(own[t]==i)[0]
                if len(j): h,g,d=F.at(n,X[j],M[j]); M[j]=unit(M[j]-(g-M[j]*(g*M[j]).sum(1)[:,None])); dk[j]=d
        L=unit(rt*-.75+e*.75+np.array([0,0,.95])); al=np.where(own[t][:,None]<0,np.array([[.52,.36,.29]]),np.array([[.46,.47,.50],[.30,.33,.40],[.55,.53,.48],[.35,.40,.36]])[own[t]%4]); c=al*(.30*(.62+.38*M[:,2:3])*(1-.45*dk[:,None])+1.0*np.clip(M@L,0,1)[:,None]*(1-.10*dk[:,None])); im[hit]=c; I_.append((np.clip(im,0,1)**(1/2.2)*255).astype(np.uint8)[...,::-1])
    cv2.imwrite(out,np.hstack(I_),[1,90]); print('ready',out,'%.1f s'%(time.time()-t0))
