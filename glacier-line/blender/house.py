"""Swiss houses, built board by board and tile by tile (run inside Blender by b_house.py)"""
from skin import *
g=np.random.default_rng(5)
HN=['log','trim','plaster','stone','tile','paint','glass','lace','room','shutter','zinc','cap','box','leaf','petal','stem','door','cut','bark','iron','step','board','brass','sand','text','shingle','copper','clock']
hi={n:i for i,n in enumerate(HN)}
class HK(Kit):
    """kit that also keeps a texture frame for every piece: (along the grain, across, depth) with a random start"""
    def __init__(s): super().__init__(); s.T=[]
    def add(s,v,q,m=None,a=None,uv=None,tc=None):
        v=np.asarray(v,float).reshape(-1,3); super().add(v,q,hi[m] if isinstance(m,str) else m,g.random() if a is None else a); s.T.append(np.asarray(v if tc is None else tc,float)); return s
    def box(s,c,size,R=None,bev=0.,m=None,a=None):
        k=Kit(); k.box((0,0,0),size,None,bev); v,q=k.V[0],k.Q[0]; ax=np.argsort(-np.asarray(size,float),kind='stable'); R=np.eye(3) if R is None else np.asarray(R); return s.add(v@R.T+np.asarray(c),q,m,a,tc=v[:,ax]+[g.uniform(0,60),g.uniform(0,60),0])
    def arrays(s): d=super().arrays(); d['t']=np.concatenate(s.T).astype(np.float32); return d
class Fr:
    """a wall frame: u along the wall, o outward, z up"""
    def __init__(s,O,un): s.O=np.array(O,float); s.un=np.array(un,float); s.ux=np.cross(s.un,[0,0,1.]); s.R=np.stack([s.ux,s.un,[0,0,1.]],1)
    def p(s,u,o,z): return s.O+s.R@np.array([u,o,z],float)
    def pts(s,P): return s.O+np.asarray(P,float)@s.R.T
    def at(s,u,z,o=0.): f=Fr(s.p(u,o,z),s.un); return f
def bx(K,f,c,size,bev=0.,m=None,a=None,tilt=None):
    R=f.R if tilt is None else f.R@tilt; K.box(f.p(*c),size,R,bev,m,a)
def rot(ax,a):
    c,s=np.cos(a),np.sin(a); return np.array({'u':[[1,0,0],[0,c,-s],[0,s,c]],'o':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[ax])
def prism(K,f,poly,axis,c,th,m,a=None):
    """flat shape pulled along one axis. axis 'u': poly=(o,z); axis 'o': poly=(u,z)"""
    P=np.asarray(poly,float); n=len(P); Q=np.vstack([P,P.mean(0)]); L=[]
    for s_ in(-1,1):
        X=np.zeros((n+1,3)); X[:,0 if axis=='u' else 1]=s_*th/2; X[:,1 if axis=='u' else 0]=Q[:,0]; X[:,2]=Q[:,1]; L.append(X+np.asarray(c,float))
    v=np.vstack(L); i=np.arange(n); j=(i+1)%n; q=np.concatenate([np.stack([j,i,np.full(n,n),np.full(n,n)],1),np.stack([n+1+i,n+1+j,np.full(n,2*n+1),np.full(n,2*n+1)],1),np.stack([i,j,n+1+j,n+1+i],1)])
    ext=v.max(0)-v.min(0); ax=np.argsort(-ext,kind='stable'); K.add(f.pts(v),q,m,a,tc=v[:,ax]+[g.uniform(0,60),g.uniform(0,60),0])
def strip(K,f,U,lo,hi_,o,th,m,a=None,plane='uz'):
    """board with a shaped edge: U positions, lower and upper outline"""
    U,lo,hi_=np.asarray(U,float),np.broadcast_to(lo,len(U)).astype(float),np.broadcast_to(hi_,len(U)).astype(float); n=len(U); L=[]
    for oo in(o-th/2,o+th/2):
        for zz in(lo,hi_): L.append(np.stack([U,np.full(n,oo),zz],1))
    v=np.vstack(L); i=np.arange(n-1); A,B,C,D=0,n,2*n,3*n; q=np.concatenate([np.stack([C+i,C+i+1,D+i+1,D+i],1),np.stack([A+i+1,A+i,B+i,B+i+1],1),np.stack([A+i,A+i+1,C+i+1,C+i],1),np.stack([B+i+1,B+i,D+i,D+i+1],1),[[A,C,D,B],[A+n-1,B+n-1,D+n-1,C+n-1]]])
    vv=v if plane=='uz' else v[:,[2,1,0]]; K.add(f.pts(vv),q if plane=='uz' else q[:,::-1],m,a,tc=v[:,[0,2,1]]+[g.uniform(0,60),g.uniform(0,60),0])
def quad(K,f,P,m,a=None): K.add(f.pts(P),[[0,1,2,3]],m,a)
GER=[]                                                                       # flower boxes: position, turn, length, kind
def flowers(f,u,z,o,L=1.): p=f.p(u,o,z); GER.append((*p,math.atan2(f.ux[1],f.ux[0]),L,int(g.integers(0,5))))
def curtain(K,f,w,h,kind):
    def sheet(u0,u1,z0,z1,o,wv,tie=0.):
        nu=max(int(abs(u1-u0)/(.034 if LIGHT else .011)),6)+1; nz=(5 if LIGHT else 9) if tie else 3; s=np.linspace(0,1,nu); zz=np.linspace(z0,z1,nz); ph=g.uniform(0,6.28); X=np.zeros((nz,nu,3))
        for i,z in enumerate(zz):
            k=1-tie*math.exp(-((z-(z0+.38*(z1-z0)))/(.26*(z1-z0)))**2); X[i,:,0]=u0+(u1-u0)*s*k; X[i,:,1]=o+.017*np.sin(2*np.pi*wv*s+ph+.3*np.sin(3*s+z))*(.7+.3*np.sin(9*s)); X[i,:,2]=z
        v=X.reshape(-1,3); i=np.arange((nz-1)*(nu-1)); r,c=divmod(i,nu-1); q=np.stack([r*nu+c,r*nu+c+1,(r+1)*nu+c+1,(r+1)*nu+c],1); K.add(f.pts(v),q,'lace',tc=v)
    if kind in('drape','both'): t=g.uniform(.25,.5); d=g.uniform(.27,.40)*w; sheet(-w/2+.02,-w/2+.02+d,.02,h-.03,-.17,d/.055,t); sheet(w/2-.02,w/2-.02-d,.02,h-.03,-.17,d/.055,t)
    if kind in('cafe','both'): z1=h*g.uniform(.46,.58); sheet(-w/2+.03,w/2-.03,.04,z1,-.135,w/.075); K.cyl(f.p(-w/2,-.135,z1),f.p(w/2,-.135,z1),.005,6,m=hi['brass'])
    if kind=='cafe': sheet(-w/2+.03,w/2-.03,h*.84,h-.03,-.14,w/.06)
def room(K,f,w,h,d=1.7):
    a,b,c,e=-(w/2+.35),(w/2+.35),-.55,h+.45; y0,y1=-.125,-d; P=np.array([(a,y0,c),(b,y0,c),(b,y0,e),(a,y0,e),(a,y1,c),(b,y1,c),(b,y1,e),(a,y1,e)]); K.add(f.pts(P),[[4,5,6,7],[0,4,7,3],[1,2,6,5],[0,1,5,4],[3,7,6,2]],'room')
def window(K,f,w,h,sash=2,rows=3,casing=.10,shut=None,box=True,curt=None,frame='paint',case='trim',sill=True,deep=0.):
    """f: bottom centre of the opening on the outer face of the wall. deep: recess of the frame (thick stone walls)"""
    y=-deep; 
    if casing:
        for s in(-1,1): bx(K,f,(s*(w/2+casing/2),.020,h/2),(casing,.046,h),.006,case)
        bx(K,f,(0,.026,h+casing/2),(w+2*casing+.05,.058,casing),.007,case)
        if sill: bx(K,f,(0,.045,-.032),(w+2*casing+.05,.135,.056),.010,case)
    for s in(-1,1): bx(K,f,(s*(w/2-.004),y-.055,h/2),(.014,.15,h),0,case if not deep else 'plaster')
    bx(K,f,(0,y-.057,h-.004),(w-.024,.146,.014),0,case); bx(K,f,(0,y-.057,.004),(w-.024,.146,.014),0,case); fr=.042
    for s in(-1,1): bx(K,f,(s*(w/2-fr/2-.006),y-.062,h/2),(fr,.05,h-.02),.004,frame)
    for z in(fr/2+.008,h-fr/2-.008): bx(K,f,(0,y-.063,z),(w-.022,.047,fr),.004,frame)
    iw=w-2*fr-.012; sw=iw/sash; st=.040
    for i in range(sash):
        u=-iw/2+sw*(i+.5)
        for s in(-1,1): bx(K,f,(u+s*(sw/2-st/2-.001),y-.050,h/2),(st,.036,h-2*fr-.02),.004,frame)
        for z in(fr+st/2+.01,h-fr-st/2-.01): bx(K,f,(u,y-.050,z),(sw-2*st,.036,st),.004,frame)
        z0,z1=fr+st+.01,h-fr-st-.01; gw=sw-2*st; gh=(z1-z0)/rows
        for r in range(1,rows): bx(K,f,(u,y-.049,z0+gh*r),(gw,.026,.020),.003,frame)
        for r in range(rows):
            zc=z0+gh*(r+.5); tx,tz=np.radians(g.normal(0,.22,2)); q=[(-1,-1),(1,-1),(1,1),(-1,1)]; quad(K,f,[(u+a*gw/2,y-.052+a*gw/2*tx+b*gh/2*tz,zc+b*gh/2) for a,b in q],'glass')
    f2=f.at(0,0,-deep); curtain(K,f2,w,h,curt or g.choice(['drape','cafe','both','none'],p=[.44,.24,.24,.08])); room(K,f2,w,h)
    if shut:
        for s in(-1,1):
            pw,ph=w/2+.035,h+.05; an=np.radians(g.uniform(3,9))*(-s); hx=s*(w/2+casing+.012); f3=Fr(f.p(hx,.050,-.025),f.un); f3.R=f.R@rot('z',an); f3.ux=f3.R[:,0]; f3.un=f3.R[:,1]
            if shut=='slat':
                for e in(.03,pw-.03): bx(K,f3,(s*e,0,ph/2),(.06,.032,ph),.004,'shutter')
                for z in(.035,ph*.5,ph-.035): bx(K,f3,(s*pw/2,0,z),(pw-.11,.030,.07),.004,'shutter')
                for a_,b_ in((.075,ph*.5-.04),(ph*.5+.04,ph-.075)):
                    for z in np.arange(a_+.012,b_,.034): bx(K,f3,(s*pw/2,0,z),(pw-.12,.034,.006),0,'shutter',tilt=rot('u',.62))
            else:
                nb=max(int(round(pw/.12)),2)
                for k in range(nb): bx(K,f3,(s*(k+.5)*pw/nb,0,ph/2),(pw/nb-.003,.026,ph),.004,'shutter')
                for z in(.16,ph-.16): bx(K,f3,(s*pw/2,.022,z),(pw-.03,.020,.075),.004,'shutter')
            for z in(.12,ph-.12): bx(K,f3,(s*.06,.020,z),(.13,.006,.022),0,'iron')
    if box: flowers(f,0,-.055,.17,(w+casing)/1.)
def wallrows(K,f,uL,uR,z0,row,nrow,holes,m='log',th=.12,ext=0.,off=0.,bev=.014,slope=None,cutmax=5.6):
    """log wall in courses, left open at the holes. slope=(zeave,tan): courses get shorter under a gable"""
    for i in range(nrow):
        a,b=z0+off+i*row,z0+off+(i+1)*row; zc=(a+b)/2; l,r=uL-ext,uR+ext
        if slope and b>slope[0]:
            hw=(slope[2]-b)/slope[1]; l,r=max(l,-hw),min(r,hw)
            if r-l<.25: continue
        iv=[(l,r)]
        for(h0,h1,k0,k1) in holes:
            if k0<b-row*.35 and k1>a+row*.35:
                nv=[]
                for p,q in iv:
                    if h1<=p or h0>=q: nv.append((p,q)); continue
                    if h0-p>.03: nv.append((p,h0))
                    if q-h1>.03: nv.append((h1,q))
                iv=nv
        for p,q in iv:
            cs=[p]
            while q-cs[-1]>cutmax: cs.append(cs[-1]+g.uniform(.45,.75)*(q-cs[-1]))
            cs.append(q)
            for s,e in zip(cs[:-1],cs[1:]): bx(K,f,((s+e)/2,-th/2+g.normal(0,.0025),zc),(e-s-.002,th,row-.001),bev,m)
def flat(K,f,uL,uR,z0,z1,holes,m,deep=.16,top=None):
    """smooth wall with openings and their reveals"""
    us=sorted({uL,uR,*[h for q in holes for h in q[:2]]}); zs=sorted({z0,z1,*[h for q in holes for h in q[2:4]]})
    us=[u for u in us if uL-1e-6<=u<=uR+1e-6]; zs=[z for z in zs if z0-1e-6<=z<=z1+1e-6]
    for a,b in zip(us[:-1],us[1:]):
        for c,d in zip(zs[:-1],zs[1:]):
            if any(h[0]<(a+b)/2<h[1] and h[2]<(c+d)/2<h[3] for h in holes): continue
            nu,nz=max(int((b-a)/.5),1),max(int((d-c)/.5),1); U,Z=np.meshgrid(np.linspace(a,b,nu+1),np.linspace(c,d,nz+1)); X=np.stack([U,0*U,Z],-1); i=np.arange(nz*nu); r,q=divmod(i,nu); w=nu+1; K.add(f.pts(X.reshape(-1,3)),np.stack([r*w+q,r*w+q+1,(r+1)*w+q+1,(r+1)*w+q],1)[:,::-1],m,.5)
    for h0,h1,k0,k1 in holes:
        for P in([(h0,0,k0),(h0,0,k1),(h0,-deep,k1),(h0,-deep,k0)],[(h1,0,k1),(h1,0,k0),(h1,-deep,k0),(h1,-deep,k1)],[(h0,0,k1),(h1,0,k1),(h1,-deep,k1),(h0,-deep,k1)],[(h1,0,k0),(h0,0,k0),(h0,-deep,k0),(h1,-deep,k0)]): quad(K,f,P,m,.5)
def tiles(K,P0,eu,es,en,L,S,m='tile',ex=.155,w=.172,ln=.33,th=.014,inside=None):
    """beaver-tail tiles, every second course shifted by half"""
    nr,nc=int(S/ex)+1,int(L/w)+2; r,c=(q.ravel() for q in np.meshgrid(np.arange(nr),np.arange(nc),indexing='ij')); u=(c+.5*(r%2))*w; s=r*ex; k=(u>w*.2)&(u<L-w*.2)&(s<S-.05); r,c,u,s=r[k],c[k],u[k],s[k]
    if inside is not None: k=inside(u,s); u,s=u[k],s[k]
    n=len(u); hw=(w-.004)/2; sh=np.array([(-hw,ln),(hw,ln),(hw,.050),(hw*.62,.014),(0,0),(-hw*.62,.014),(-hw,.050)]); ang=g.normal(0,.008,n); lif=np.abs(g.normal(0,.0022,n)); x=sh[None,:,0]*np.cos(ang)[:,None]-sh[None,:,1]*np.sin(ang)[:,None]+(u+g.normal(0,.0016,n))[:,None]; y=sh[None,:,1]*np.cos(ang)[:,None]+sh[None,:,0]*np.sin(ang)[:,None]+(s+g.normal(0,.002,n))[:,None]
    y=np.minimum(y,S+.02); sag=.016*np.sin(u*.83+s*.31+1)+.012*np.sin(u*.37-s*.9+2); z=2.1*th*(1-sh[None,:,1]/ln)+th+lif[:,None]+sag[:,None]; top=P0+x[...,None]*eu+y[...,None]*es+z[...,None]*en; bot=top-en*th
    v=np.concatenate([top,bot],1).reshape(-1,3); b=np.arange(n)[:,None]*14; F=np.array([(0,1,2,6),(6,2,3,5),(5,3,4,4)]+[(k_,7+k_,7+(k_+1)%7,(k_+1)%7) for k_ in range(1,7)]); q=(b[:,:,None]+F[None]).reshape(-1,4); q=q[:,::-1]
    if LIGHT: v=np.concatenate([top[:,[0,1,3,5]],bot[:,[3,5]]],1).reshape(-1,3); b=np.arange(n)[:,None]*6; q=(b[:,:,None]+np.array([(3,2,1,0),(3,5,4,2)])[None]).reshape(-1,4)
    k_=6 if LIGHT else 14; a=np.repeat(g.random(n),k_); K.add(v,q,m,a,tc=np.repeat(np.stack([u,s,0*u],1),k_,0)); return n
def roof(K,W,D,he,p,ovF,ovB,ovE,m='tile',raf=.75,consoles=True,purl=(0,.5,1.),deco=True,gut=True,z0=0.):
    """gable roof, ridge along Y, front at -Y. he: height where the roof passes the outer wall face"""
    t=math.tan(p); cs,sn=math.cos(p),math.sin(p); zr=he+W/2*t; y0,y1=-D/2-ovF,D/2+ovB; L=y1-y0; S=(W/2+ovE)/cs
    for sg in(-1,1):
        es=np.array([-sg*cs,0,sn]); en=np.array([sg*sn,0,cs]); eu=np.array([0,1.,0]); E=np.array([sg*(W/2+ovE),y0,he-ovE*t]); Rm=np.stack([eu,es,en],1)
        nr=int(L/raf); 
        for y in np.linspace(.09,L-.09,nr+1): K.box(E+eu*y+es*(S/2)+en*.075,(.105,S-.02,.15),Rm,.008,'trim')
        nb=int(S/.17); bw=S/nb
        for i in range(nb): K.box(E+eu*L/2+es*(i+.5)*bw+en*.163,(L,bw-.004,.024),Rm,.003,'board')
        top=E+en*.212; tiles(K,top if sg>0 else top+eu*L,eu if sg>0 else -eu,es,en,L,S,m)
        for s0 in((.70,)+((S*.56,) if S>6.6 else ()) if S>3.6 else ()):                      # rails that hold back the snow
            o_=E+es*s0+en*.262
            for h_ in(.050,.128): K.tube(np.array([o_+eu*.28+en*h_,o_+eu*L/2+en*(h_-.004),o_+eu*(L-.28)+en*h_]),.0125,8,m=hi['iron'])
            for y in np.arange(.42,L-.3,.82): K.box(o_+eu*y+en*.060,(.030,.010,.180),Rm,.002,'iron'); K.box(o_+eu*y+es*.085+en*.052,(.024,.200,.007),Rm,0.,'iron')
        # board along the eaves, gutter and pipes
        K.box(E+eu*L/2-es*.012+en*.09,(L,.026,.19),Rm,.005,'trim')
        if gut:
            a=np.linspace(np.pi,2*np.pi,11); q=E-es*.055+en*.115; pr=np.stack([.068*np.cos(a),.068*np.sin(a)],1); pr=np.vstack([pr,pr[::-1]*.93]); X=np.array([sg*1.,0,0]); K.sweep(pr,[(q+eu*y+np.array([sg*.05,0,0]),X,np.array([0,0,1.])) for y in(-.02,L+.02)],m=hi['zinc']); K.T.append(np.zeros((len(K.V[-1]),3))) if len(K.T)<len(K.V) else None
            for y in np.arange(.4,L,.8): c=q+eu*y+np.array([sg*.05,0,0]); K.box(c+[0,0,-.005],(.155,.022,.006),m='zinc')
            for y in(ovF+.15,): 
                c=q+eu*y+np.array([sg*.05,0,-.06]); w=np.array([sg*(W/2+.09),c[1],c[2]-.75]); P=np.array([c,c+[0,0,-.12],w+[sg*.05,0,.22],w,w+[0,0,-max(w[2]-z0-.15,.5)]]); K.tube(bend(P,.09,6),.042,12,m=hi['zinc'])
    # ridge caps
    nk=int(L/.34); a=np.linspace(-.25,np.pi+.25,10)
    for i in range(nk+1):
        y=y0+i*L/nk-.02; r0,r1=.105,.098; X=np.array([[np.array([r*np.cos(b),yy,zr+.212/cs+.012+.95*r*np.sin(b)-.030]) for b in a] for yy,r in((y,r0),(y+.40,r1))]); v=np.concatenate([X.reshape(-1,3),(X-[0,0,.014]).reshape(-1,3)]); k=np.arange(9); K.add(v,np.concatenate([np.stack([k+1,k,10+k,11+k],1),np.stack([k,k+1,21+k,20+k],1)]),m)
    # purlins that carry the overhang, with stepped and rounded consoles below them
    fF=Fr((0,-D/2,0),(0,-1,0)); fB=Fr((0,D/2,0),(0,1,0))
    for q in purl:
        for sg in((1,) if q==0 else(-1,1)):
            x=sg*q*W/2*(1. if q<1 else .985); zt=he+(W/2-abs(x))*t-(.0 if q else .06); hh=.24
            for f,ov in((fF,ovF),(fB,ovB)):
                u=x*f.ux[0]; e=ov-.16; o0=-.6; A=lambda ex,r,zz,h_:[(o0,zz-h_),(ex-r,zz-h_)]+[(ex-r+r*math.sin(b),zz-h_+r-r*math.cos(b)) for b in np.linspace(.2,np.pi/2,6)]+[(ex,zz),(o0,zz)]
                prism(K,f,A(e,.13,zt-.01,hh),'u',(u,0,0),.20,'trim')
                if consoles and ov>.9:
                    z_=zt-.01-hh; 
                    for j,l_ in enumerate((.68,.42,.22)): prism(K,f,A(ov*l_,.12,z_,.17),'u',(u,0,0),.18,'trim'); z_-=.17
    # carved boards on the gable edges
    for f,ov in((fF,ovF),(fB,ovB)):
        for sg in(-1,1):
            n=int(S/.02); s=np.linspace(0,S,n); wave=.028*np.abs(np.sin(np.pi*s/.155)) if deco else 0*s; es=np.array([-sg*cs,0,sn]); en=np.array([sg*sn,0,cs]); E=np.array([sg*(W/2+ovE),f.O[1]+f.un[1]*(ov+.012),he-ovE*t]); 
            for o_,lo,hi__,th in((0.,-.07,.235,.030),(.024,.10,.262,.022)):
                L_=[]
                for oo in(o_-th/2,o_+th/2):
                    for zz in((lo+(wave if o_==0 else 0*s)),np.full(n,hi__)): L_.append(E+es*s[:,None]+en*np.asarray(zz)[:,None]+f.un*oo)
                v=np.vstack(L_); i=np.arange(n-1); A_,B_,C_,D_=0,n,2*n,3*n; K.add(v,np.concatenate([np.stack([C_+i,C_+i+1,D_+i+1,D_+i],1),np.stack([A_+i+1,A_+i,B_+i,B_+i+1],1),np.stack([A_+i,A_+i+1,C_+i+1,C_+i],1),np.stack([B_+i+1,B_+i,D_+i,D_+i+1],1),[[A_,C_,D_,B_],[A_+n-1,B_+n-1,D_+n-1,C_+n-1]]]),'trim',tc=np.tile(np.stack([s,0*s,0*s],1),(4,1))+[g.uniform(0,50),g.uniform(0,50),0])
    return zr
BAL=None
def baluster(K,f,u,z,o,h,kind,w=.132,th=.022):
    s=np.linspace(0,1,25)
    if kind==0: k=.5-.17*np.exp(-((s-.68)/.085)**2)-.10*np.exp(-((s-.30)/.10)**2)
    elif kind==1: k=.5-.20*np.exp(-((s-.5)/.13)**2)*(1-.55*np.exp(-((s-.5)/.04)**2))
    else: k=.5-.13*(np.sin(s*np.pi*3)**2)*(s>.08)*(s<.92)
    L=[]; zz=z+s*h
    for oo in(o-th/2,o+th/2): L+= [np.stack([u-w*k,np.full(25,oo),zz],1),np.stack([u+w*k,np.full(25,oo),zz],1)]
    v=np.vstack(L); n=25; i=np.arange(n-1); q=np.concatenate([np.stack([2*n+i,3*n+i,3*n+i+1,2*n+i+1],1),np.stack([n+i,i,i+1,n+i+1],1),np.stack([i,2*n+i,2*n+i+1,i+1],1),np.stack([3*n+i,n+i,n+i+1,3*n+i+1],1)]); K.add(f.pts(v),q,'trim',tc=v[:,[2,0,1]]+[g.uniform(0,60),g.uniform(0,60),0])
def balcony(K,f,uL,uR,z,dep=1.25,kind=0,ends=(1,1),fl=True,posts=None):
    """timber gallery: beams, floor boards, carved boards in the rail, flower boxes outside"""
    L=uR-uL; uc=(uL+uR)/2
    for u in np.arange(uL+.25,uR-.1,max((L-.5)/max(round(L/1.35),1),.5)): prism(K,f,[(-.3,z-.24),(dep-.14,z-.24),(dep-.05,z-.17),(dep-.02,z-.05),(-.3,z-.05)],'u',(u,0,0),.13,'trim')
    for i in range(int(dep/.135)): bx(K,f,(uc,.07+.135*i,z-.025),(L,.130,.036),.004,'board')
    bx(K,f,(uc,dep+.005,z-.06),(L+.04,.05,.20),.008,'trim'); h=.98
    def rail(f_,u0,u1,o):
        l=u1-u0; c=(u0+u1)/2; bx(K,f_,(c,o,z+h),(l+.06,.105,.060),.012,'trim'); bx(K,f_,(c,o,z+.10),(l,.055,.085),.008,'trim'); bx(K,f_,(c,o+.034,z+h-.13),(l,.028,.10),.006,'trim'); n=int(l/.150); 
        for i in range(n): baluster(K,f_,u0+(i+.5)*l/n,z+.12,o,h-.17,kind)
        for u in np.linspace(u0+.045,u1-.045,max(int(round(l/2.2)),1)+1): bx(K,f_,(u,o,z+h/2),(.09,.09,h),.010,'trim')
        if fl:
            nb=int((l-.2)/1.02); 
            for i in range(nb): flowers(f_,c+(i-(nb-1)/2)*1.02,z+h-.07,o+.15,1.)
    rail(f,uL,uR,dep-.05)
    for s,e in((-1,ends[0]),(1,ends[1])):
        if e:
            u=uL if s<0 else uR; f2=Fr(f.p(u,0,0),f.ux*s); a,b=(-dep+.10,-.02); a,b=(a,b) if np.dot(f2.ux,-f.un)<0 else(a,b); L0=sorted([float(np.dot(f.un,f2.ux)*q) for q in(.02,dep-.10)]); fl_,fl2=fl,0
            l=L0[1]-L0[0]; c=sum(L0)/2; o=-.05; bx(K,f2,(c,o,z+h-.003),(l,.101,.056),.012,'trim'); bx(K,f2,(c,o,z+.10),(l,.050,.080),.008,'trim'); n=int(l/.150); [baluster(K,f2,L0[0]+(i+.5)*l/n,z+.12,o,h-.17,kind) for i in range(n)]
    for u in(posts or ()): bx(K,f,(u,dep-.07,z/2+posts_z0(z)),(.14,.14,z),.012,'trim')
def posts_z0(z): return 0.
def door(K,f,w=.98,h=2.08,glass=True,case='trim'):
    for s in(-1,1): bx(K,f,(s*(w/2+.06),.020,h/2),(.12,.06,h),.008,case)
    bx(K,f,(0,.026,h+.07),(w+.30,.075,.14),.010,case); y=-.07; bx(K,f,(0,y,h/2),(w,.045,h),.004,'door')
    for a,b in((.12,.78),(.90,1.02)): bx(K,f,(0,y+.030,(a+b)/2),(w-.26,.018,b-a),.008,'door')
    if glass:
        bx(K,f,(0,y+.026,1.56),(w-.24,.012,.80),.004,'door')
        for i in(-1,0,1): quad(K,f,[(i*.235-.105,y+.036,1.20),(i*.235+.105,y+.036,1.20),(i*.235+.105,y+.036,1.92),(i*.235-.105,y+.036,1.92)],'glass')
    K.cyl(f.p(w/2-.09,y+.02,1.02),f.p(w/2-.09,y+.085,1.02),.010,10,m=hi['brass']); K.cyl(f.p(w/2-.09,y+.080,1.02),f.p(w/2-.21,y+.080,1.02),.009,10,m=hi['brass'])
    bx(K,f,(0,.36,-.09),(w+.7,.75,.18),.025,'step'); bx(K,f,(0,.60,-.27),(w+1.1,1.1,.18),.025,'step')
def lantern(K,f,u,z):
    K.tube(f.pts(bend(np.array([(u,0,z),(u,.16,z+.02),(u,.20,z-.06)]),.05,5)),.010,8,m=hi['iron']); 
    for a,b,r in((-.10,-.08,.085),(-.34,-.32,.070)): K.lathe(f.p(u,.20,z+a),(0,0,1),[(0,0),(0,r),(.02,r*.9),(.05 if a>-.2 else .02,0)],6,hi['iron'])
    for i in range(6): t=i*np.pi/3; K.cyl(f.p(u+.066*np.cos(t),.20+.066*np.sin(t),z-.32),f.p(u+.074*np.cos(t),.20+.074*np.sin(t),z-.09),.005,5,m=hi['iron'])
def woodpile(K,f,uL,uR,h,dep=.42):
    for i,z in enumerate(np.arange(.07,h,.105)):
        for u in np.arange(uL+.06+(i%2)*.055,uR-.05,.112):
            n=int(g.integers(3,7)); r=g.uniform(.046,.068); t=np.sort(g.uniform(0,2*np.pi,n)) if n>4 else np.arange(n)*2*np.pi/n+g.uniform(0,6); P=np.stack([u+g.normal(0,.007)+r*np.cos(t),z+g.normal(0,.006)+r*np.sin(t)],1); o=dep+g.normal(0,.022); i_=np.arange(n); j=(i_+1)%n; v=np.vstack([np.c_[P[:,0],np.full(n,o),P[:,1]],np.c_[P[:,0],np.full(n,.02),P[:,1]]]); a=g.random(); K.add(f.pts(v),np.stack([i_,j,n+j,n+i_],1),'bark',a,tc=v[:,[1,0,2]]+g.uniform(0,40)); c=P.mean(0); K.add(f.pts(np.vstack([v[:n],[[c[0],o,c[1]]]])),np.stack([i_,j,np.full(n,n),np.full(n,n)],1),'cut',a,tc=np.c_[np.vstack([P-c,[[0,0]]]),np.zeros(n+1)])
    for u in(uL,uR): bx(K,f,(u,.22,h/2+.1),(.07,.07,h+.25),.006,'trim')
def bench(K,f,u,l=1.7):
    for s in(-1,1): bx(K,f,(u+s*(l/2-.2),.30,.21),(.07,.32,.42),.01,'trim')
    for i in range(3): bx(K,f,(u,.18+i*.12,.44),(l,.112,.035),.008,'board')
    for i in range(2): bx(K,f,(u,.07,.66+i*.15),(l,.028,.11),.008,'board')
def chimney(K,x,y,zb,h=1.35,w=.62):
    K.box((x,y,zb+h/2-.4),(w,w*1.25,h+.8),None,.012,'cap'); K.box((x,y,zb+h+.03),(w+.12,w*1.25+.12,.07),None,.012,'step')
    for a in(-1,1):
        for b in(-1,1): K.box((x+a*(w/2-.07),y+b*(w*.625-.07),zb+h+.16),(.09,.09,.20),None,.004,'cap')
    K.box((x,y,zb+h+.29),(w+.20,w*1.25+.20,.065),None,.014,'step'); K.box((x,y,zb+.02),(w+.05,w*1.25+.05,.34),None,.002,'zinc')
def frieze(K,f,uL,uR,z,h=.17,txt=None):
    bx(K,f,((uL+uR)/2,.012,z+h/2),(uR-uL,.05,h),.008,'trim'); n=int((uR-uL)/.095)
    if txt: pass
    for i in range(n): bx(K,f,(uL+(i+.5)*(uR-uL)/n,.040,z-.022),(.048,.040,.044),.004,'trim')
    if txt:
        v,q,w=text2d(txt,.105,REG,.95); K.add(f.pts(np.c_[-(v[:,0]-w/2),np.full(len(v),.0385),v[:,1]+z+.034]),q[:,::-1],'text')
def group(c,n,w,gap=.204): return [c+(i-(n-1)/2)*(w+gap) for i in range(n)]
def chalet(W=10.4,D=10.2,fl=2,hb=2.6,pitch=24.,ovF=2.1,ovB=1.0,ovE=1.35,wins=((2,2),(3,3),(2,2)),shut='slat',balk=1,balz=2,side=True,txt='Erbaut 1786',chim=(.23,.18),pile=True,attic=2):
    """Bernese Oberland log house: plastered ground floor, timber floors, broad gable to the front"""
    K=HK(); GER.clear(); ro=.195; p=math.radians(pitch); t=math.tan(p); he=hb+fl*12*ro; zr=he+W/2*t; ww,wh=.80,6*ro; F=Fr((0,-D/2,0),(0,-1,0)); B=Fr((0,D/2,0),(0,1,0)); R_=Fr((W/2,0,0),(1,0,0)); L_=Fr((-W/2,0,0),(-1,0,0))
    # ground floor in lime plaster on a stone foot
    gz0,gz1=.85,.85+1.10; gw=.92; hF=[(u-gw/2,u+gw/2,gz0,gz1) for u in(group(-W*.27,wins[0][0],gw,1.24)+group(W*.27,wins[0][1],gw,1.24))]; hS=[(u-gw/2,u+gw/2,gz0,gz1) for u in(-D*.30,-D*.04,D*.24)]; ex=.03
    for f,hw,h_ in((F,W/2,hF),(B,W/2,hS[:2]),(R_,D/2,hS),(L_,D/2,hS)):
        dr=[(-.49+(.0),.49,0.,2.08)] if f is L_ else []; hh=[h for h in h_ if not(dr and h[0]<.9 and h[1]>-.9)]; f2=f.at(0,0,ex)
        flat(K,f2,-hw-ex,hw+ex,0.,hb,hh+dr,'plaster'); flat(K,f.at(0,0,ex+.05),-hw-ex-.05,hw+ex+.05,-3.2,.34,[(q[0]-.2,q[1]+.2,-.4,.4) for q in dr],'stone'); bx(K,f,(0,ex+.03,.355),(2*hw+2*ex+.12,.10,.05),.01,'step') if not dr else None
        for h in hh: window(K,f2.at((h[0]+h[1])/2,h[2]),gw,gz1-gz0,2,2,0.,None,True,None,'paint','sand',False,.10); bx(K,f2,((h[0]+h[1])/2,.03,h[2]-.04),(gw+.24,.16,.075),.012,'sand'); [bx(K,f2,((h[0]+h[1])/2+s*(gw/2+.055),.012,(h[2]+h[3])/2),(.11,.03,h[3]-h[2]),.006,'sand') for s in(-1,1)]; bx(K,f2,((h[0]+h[1])/2,.014,h[3]+.06),(gw+.22,.034,.12),.006,'sand')
        if dr: door(K,f2); lantern(K,f2,.95,2.25)
        for h in hh:
            for s in(-1,1):
                pw,ph=gw/2+.02,h[3]-h[2]+.04; u=(h[0]+h[1])/2+s*(gw/2+.125+pw/2)
                if abs(u)+pw/2>hw+.05: continue
                f3=f2.at(u,h[2]-.02,.045)
                for e in(-1,1): bx(K,f3,(e*(pw/2-.03),0,ph/2),(.06,.032,ph),.004,'shutter')
                for z in(.035,ph*.5,ph-.035): bx(K,f3,(0,0,z),(pw-.11,.030,.07),.004,'shutter')
                for a_,b_ in((.075,ph*.5-.04),(ph*.5+.04,ph-.075)):
                    for z in np.arange(a_+.012,b_,.034): bx(K,f3,(0,0,z),(pw-.12,.034,.006),0,'shutter',tilt=rot('u',.62))
    # timber floors
    holes={k:[] for k in 'FBRL'}; zf=[hb+i*12*ro for i in range(fl+1)]; W_=[]
    for i in range(fl):
        z0=zf[i]+4*ro; n1,n2=wins[min(i+1,len(wins)-1)]
        for u in group(-W*.255,n1,ww)+group(W*.255,n2,ww): W_.append((F,'F',u,z0,ww,wh))
        for u in(-D*.27,D*.05,D*.31): W_+= [(R_,'R',u,z0,ww,wh),(L_,'L',u,z0,ww,wh)]
        for u in(-W*.2,W*.2): W_.append((B,'B',u,z0,ww,wh))
    na=int((zr-he)/ro)
    if attic:
        for u in group(0,attic,ww): W_.append((F,'F',u,zf[fl]+3*ro,ww,5*ro if zr-he<2.4 else wh))
        W_.append((B,'B',0,zf[fl]+3*ro,ww,5*ro))
    bd=[]                                                          # glazed door behind the gallery
    if balk: bd=[('F',0.,zf[balz-1],.86,10*ro)]
    for f,k,u,z,w,h in W_: holes[k].append((u-w/2,u+w/2,z,z+h))
    for k,u,z,w,h in bd: holes[k].append((u-w/2,u+w/2,z,z+h))
    tot=fl*12+na+1
    for f,k,hw in((F,'F',W/2),(B,'B',W/2)): wallrows(K,f,-hw,hw,hb,ro,tot,holes[k],ext=.17,slope=(he,t,zr))
    for f,k,hw in((R_,'R',D/2),(L_,'L',D/2)): wallrows(K,f,-hw,hw,hb,ro,fl*12,holes[k],ext=.17,off=0.)
    for f,k,u,z,w,h in W_: at_=z>zf[fl]; window(K,f.at(u,z),w,h,2,3 if h>1.05 else 2,.10 if k!='F' else .10,shut if(k in'RL') else None,not(balk and k=='F' and abs(z-(zf[balz-1]+4*ro))<.01),None)
    for k,u,z,w,h in bd: f=F.at(u,z); window(K,f,w,h,2,3,.10,None,False,'drape')
    for i in range(fl+1 if zr-he>1.2 else fl): 
        z=zf[i]; hw=W/2-.02 if i<fl else W/2-.35/t*.0-.5; frieze(K,F,-hw,hw,z+ro*.1,.17,txt if i==min(1,fl-1) else None) if i or 1 else None
    if balk: hw_=W/2+.25 if balz-1<fl else (zr-zf[fl]-1.55)/t; balcony(K,F,-hw_,hw_,zf[balz-1]+.02,1.30,balk-1,(1,1))
    if side: balcony(K,R_,-D/2+.8,D/2-.6,zf[1]+.02 if fl>1 else zf[0]+.02,1.10,balk-1 if balk else 0,(1,1))
    z_=roof(K,W,D,he,p,ovF,ovB,ovE); cx,cy=chim[0]*W/1.,chim[1]*D; chimney(K,cx,cy,he+(W/2-abs(cx))*t+.2/math.cos(p),1.25)
    if pile: woodpile(K,R_,-D/2+.5,-D/2+2.3,1.5); bench(K,F,W*.02,1.8)
    return K,[tuple(q) for q in GER]
def barn(W=6.6,D=7.4,h=3.1,pitch=26.,txt=None):
    """hay barn: dry stone foot, dark upright boards with narrow gaps"""
    K=HK(); GER.clear(); p=math.radians(pitch); t=math.tan(p); zr=h+W/2*t; F=Fr((0,-D/2,0),(0,-1,0)); B=Fr((0,D/2,0),(0,1,0)); R_=Fr((W/2,0,0),(1,0,0)); L_=Fr((-W/2,0,0),(-1,0,0)); hb=.95; dw=2.0
    for f,hw in((F,W/2),(B,W/2),(R_,D/2),(L_,D/2)):
        flat(K,f.at(0,0,.08),-hw-.08,hw+.08,-3.,hb,[(-dw/2,dw/2,0.,hb)] if f is F else [],'stone',.3); gab=f in(F,B); bx(K,f,(0,.02,hb+.06),(2*hw+.1,.20,.14),.01,'trim') if f is not F else [bx(K,f,(s*(hw/2+dw/4),.02,hb+.06),(hw-dw/2+.02,.20,.14),.01,'trim') for s in(-1,1)]
        u=-hw
        while u<hw-.05:
            w=min(g.uniform(.13,.22),hw-u); uc=u+w/2; top=(zr-abs(uc)*t if gab else h)-.03; z0=hb+.13; 
            if f is F and abs(uc)<dw/2: z0=2.25
            if gab and abs(uc-0)<.45 and f is B: pass
            bx(K,f,(uc,g.normal(.0,.004)-.01,(z0+top)/2),(w-g.uniform(.004,.016),.028,top-z0),.003,'log'); u+=w
        K.box(f.p(0,-.14,(hb+h)/2),(2*hw-.2,.02,h-hb) ,f.R,0,'room')
    for s in(-1,1):
        for i in range(6): bx(K,F,(s*(.02+(i+.5)*(dw/2-.02)/6),.035,1.12),((dw/2-.02)/6-.006,.032,2.2),.004,'door')
        for z in(.35,1.15,1.95): bx(K,F,(s*dw/4,.065,z),(dw/2-.1,.028,.12),.005,'door'); bx(K,F,(s*(dw/2-.25),.083,z),(.5,.007,.045),0,'iron')
    for s in(-1,1): bx(K,F,(s*(dw/2+.09),.03,1.15),(.18,.16,2.3),.01,'trim')
    bx(K,F,(0,.03,2.36),(dw+.5,.18,.20),.01,'trim'); room(K,F.at(0,.5,-.2),1.2,1.2)
    roof(K,W,D,h,p,1.15,.7,.85,consoles=False,purl=(0,1.),deco=False,gut=False); return K,[]
def townhouse(W=9.2,D=10.5,fl=3,pitch=33.,txt=None,bal=True):
    """plastered village house with stone window frames and green shutters"""
    K=HK(); GER.clear(); p=math.radians(pitch); t=math.tan(p); hf=2.75; he=fl*hf; zr=he+W/2*t; F=Fr((0,-D/2,0),(0,-1,0)); B=Fr((0,D/2,0),(0,1,0)); R_=Fr((W/2,0,0),(1,0,0)); L_=Fr((-W/2,0,0),(-1,0,0)); w,h=.96,1.38
    for f,hw,k in((F,W/2,'F'),(B,W/2,'B'),(R_,D/2,'R'),(L_,D/2,'L')):
        n=3 if hw<5 else 4; us=[(i-(n-1)/2)*(2*hw-1.9)/(n-1)*.88 for i in range(n)]; H=[]; 
        for i in range(fl):
            for u in us: H.append((u-w/2,u+w/2,i*hf+.92,i*hf+.92+h))
        D_=[]
        if k=='F': H=[q for q in H if not(q[2]<hf and abs((q[0]+q[1])/2)<.3)]; D_=[(-.52,.52,0.,2.16)] if n==3 else [(us[1]-.52,us[1]+.52,0.,2.16)]; H=[q for q in H if not(q[2]<hf and D_[0][0]<(q[0]+q[1])/2<D_[0][1])]
        G_=[]
        if k in'FB' and zr-he>2.2: G_=[(-.85-w*.4,-.85+w*.4,he+.55,he+.55+1.1),(.85-w*.4,.85+w*.4,he+.55,he+.55+1.1)]
        flat(K,f,-hw,hw,.45,he,H+[(a,b,.45,d) for a,b,c,d in D_],'plaster'); flat(K,f.at(0,0,.05),-hw-.05,hw+.05,-3.,.47,[(D_[0][0]-.135,D_[0][1]+.135,0.,.48)] if D_ else [],'stone')
        if k in'FB':
            nz=14; zz=np.linspace(he,zr,nz)
            for a,b in zip(zz[:-1],zz[1:]):
                l0,l1=(zr-a)/t,(zr-b)/t; cs=[(-1,1)]
                hs=[q for q in G_ if q[2]<(a+b)/2<q[3]]; ed=[-1e9]+sum([[q[0],q[1]] for q in hs],[])+[1e9]
                for x0,x1 in zip(ed[0::2],ed[1::2]):
                    P=[(max(x0,-l0),0,a),(min(x1,l0),0,a),(min(x1,l1),0,b),(max(x0,-l1),0,b)]
                    if P[1][0]-P[0][0]>.02: quad(K,f,P[::-1],'plaster',.5)
        for q in H+G_: 
            uc=(q[0]+q[1])/2; ww=q[1]-q[0]; hh=q[3]-q[2]; window(K,f.at(uc,q[2]),ww,hh,2,3,0.,None,bool(g.random()<.55),None,'paint','sand',False,.10)
            for P,S_ in(((uc,.03,q[2]-.045),(ww+.26,.17,.085)),((uc,.014,q[3]+.065),(ww+.24,.036,.13)),((uc-ww/2-.06,.012,(q[2]+q[3])/2),(.12,.032,hh)),((uc+ww/2+.06,.012,(q[2]+q[3])/2),(.12,.032,hh))): bx(K,f,P,S_,.007,'sand')
            for s in(-1,1):
                pw,ph=ww/2+.02,hh+.04; u=uc+s*(ww/2+.13+pw/2)
                if abs(u)+pw/2>(hw if q[2]<he else (zr-q[3])/t)+.02 or q in G_: continue
                f3=f.at(u,q[2]-.02,.045)
                for e in(-1,1): bx(K,f3,(e*(pw/2-.03),0,ph/2),(.06,.032,ph),.004,'shutter')
                for z in(.035,ph*.5,ph-.035): bx(K,f3,(0,0,z),(pw-.11,.030,.07),.004,'shutter')
                for a_,b_ in((.075,ph*.5-.04),(ph*.5+.04,ph-.075)):
                    for z in np.arange(a_+.012,b_,.036): bx(K,f3,(0,0,z),(pw-.12,.034,.006),0,'shutter',tilt=rot('u',.62))
        for q in D_: door(K,f.at((q[0]+q[1])/2,0),q[1]-q[0],2.08,True,'sand'); lantern(K,f,(q[0]+q[1])/2+.85,2.3)
        bx(K,f,(0,.03,he-.10),(2*hw+.1,.10,.20),.015,'plaster') if k in'RL' else None
    if bal: balcony(K,F,-1.7,1.7,hf+.02,1.05,1,(1,1))
    roof(K,W,D,he,p,.95,.8,.80,consoles=False); chimney(K,-W*.2,D*.2,he+(W*.3)*t+.1,1.3); return K,[tuple(q) for q in GER]

def arch(w,h,n=14): a=np.linspace(0,np.pi,n); r=w/2; return np.vstack([[(r,0)],np.c_[r*np.cos(a),h-r+r*np.sin(a)],[(-r,0)]])
def archwin(K,f,w,h,louver=False,ring=.16):
    """round headed opening with a stone band; f at the foot, on the wall"""
    A=arch(w,h); O_=arch(w+2*ring,h+ring); n=len(A); v=np.vstack([np.c_[A[:,0],np.full(n,.05),A[:,1]],np.c_[O_[:,0],np.full(n,.05),O_[:,1]],np.c_[A[:,0],np.full(n,-.16),A[:,1]],np.c_[O_[:,0],np.full(n,-.02),O_[:,1]]]); i=np.arange(n-1); K.add(f.pts(v),np.concatenate([np.stack([i,i+1,n+i+1,n+i],1),np.stack([i+1,i,2*n+i,2*n+i+1],1),np.stack([n+i,n+i+1,3*n+i+1,3*n+i],1)]),'sand'); bx(K,f,(0,.05,-.06),(w+2*ring+.1,.22,.12),.01,'sand')
    if louver:
        for z in np.arange(.08,h-.05,.13):
            ww=w if z<h-w/2 else 2*math.sqrt(max((w/2)**2-(z-(h-w/2))**2,0)); bx(K,f,(0,-.01,z),(max(ww-.02,.05),.16,.022),.002,'shingle',tilt=rot('u',.65)); 
    m=len(A); c=np.array([[0,h*.45]]); Q=np.vstack([A,c]); i=np.arange(m); K.add(f.pts(np.c_[Q[:,0],np.full(m+1,.012),Q[:,1]]),np.stack([i,(i+1)%m,np.full(m,m),np.full(m,m)],1),'room' if louver else 'glass')
    if not louver:
        for u in np.linspace(-w/2,w/2,5)[1:-1]: bx(K,f,(u,.022,(h-.12-abs(u)*.35)/2),(.018,.02,h-.12-abs(u)*.35),0,'iron')
        for z in np.arange(.4,h-w*.4,.42): bx(K,f,(0,.022,z),(w-.02,.02,.016),0,'iron')
        K.add(f.pts(np.c_[Q[:,0],np.full(m+1,.004),Q[:,1]]),np.stack([i,(i+1)%m,np.full(m,m),np.full(m,m)],1),'room')
def church():
    """white village church with a needle spire; tower at the front (-Y)"""
    K=HK(); GER.clear(); W,D,h=10.4,18.,7.2; p=math.radians(47); t=math.tan(p); zr=h+W/2*t; yN=2.0
    for un,off,hw,k in(((0,-1,0),yN-0.,W/2,'F'),((0,1,0),yN+D,W/2,'B'),((1,0,0),W/2,D/2,'R'),((-1,0,0),W/2,D/2,'L')):
        O=(0,yN,0) if k=='F' else (0,yN+D,0) if k=='B' else ((W/2,yN+D/2,0) if k=='R' else(-W/2,yN+D/2,0)); f=Fr(O,un); flat(K,f,-hw,hw,.6,h,[],'plaster'); flat(K,f.at(0,0,.08),-hw-.08,hw+.08,-3.,.62,[],'stone')
        if k in'FB': quad(K,f,[(-hw,0,h),(0,0,zr),(0,0,zr),(hw,0,h)],'plaster',.5)
        if k in'RL':
            for u in(-5.6,-1.4,2.8,6.6): archwin(K,f.at(u if k=='R' else -u,2.1),1.25,3.9)
            for u in(-7.6,-3.5,.7,4.7,8.6): bx(K,f,((u if k=='R' else -u),.28,2.3),(.62,.60,4.6),.02,'plaster'); bx(K,f,((u if k=='R' else -u),.26,4.68),(.72,.70,.16),.02,'sand')
            bx(K,f,(0,.10,h-.18),(D+.3,.30,.30),.05,'sand')
    KY=HK(); n0=len(K.V); T0=yN+D/2; tmp=HK(); roof(tmp,W,D,h,p,.12,.35,.42,m='tile',raf=1.1,consoles=False,purl=(0,),deco=False,gut=True)
    for v,q,qm,a,tt in zip(tmp.V,tmp.Q,tmp.QM,tmp.A,tmp.T): b=q.min(); K.V.append(v+[0,T0,0]); K.Q.append(q-b+K.n); K.QM.append(qm); K.A.append(a); K.T.append(tt); K.n+=len(v)
    # tower
    s=2.75; H=18.6
    for un in((0,-1,0),(0,1,0),(1,0,0),(-1,0,0)):
        f=Fr(np.array(un,float)*s,un); flat(K,f,-s,s,.8,H,[(-.8,.8,.8,3.2)] if un==(0,-1,0) else [],'plaster'); flat(K,f.at(0,0,.10),-s-.1,s+.1,-3.,.82,[(-1.,1.,0.,.83)] if un==(0,-1,0) else [],'stone')
        for z in(6.2,11.4): bx(K,f,(0,.04,z),(2*s+.16,.16,.20),.04,'sand')
        for u in(-.72,.72): archwin(K,f.at(u,13.9),.86,2.7,True,.12)
        # clock
        a=np.linspace(0,2*np.pi,49)[:-1]; c=np.array([0,10.05]); R=1.05; 
        for r0,r1,o0,o1,m in((0,R,.07,.07,'clock'),(R-.02,R+.09,.075,.075,'brass')):
            v=np.vstack([np.c_[c[0]+r0*np.cos(a),np.full(48,o0),c[1]+r0*np.sin(a)],np.c_[c[0]+r1*np.cos(a),np.full(48,o1),c[1]+r1*np.sin(a)]]); i=np.arange(48); K.add(f.pts(v),np.stack([i,(i+1)%48,48+(i+1)%48,48+i],1),m)
        for i in range(12): b=i*np.pi/6; bx(K,f,(R*.84*math.sin(b),.085,10.05+R*.84*math.cos(b)),(.05,.012,.20),0,'brass',tilt=rot('o',-b*-1))
        for b,l,w in((np.radians(97),.56,.075),(np.radians(222),.84,.055)): bx(K,f,(l/2*math.sin(b),.10,10.05+l/2*math.cos(b)),(w,.012,l+.12),0,'brass',tilt=rot('o',b))
        if un==(0,-1,0): door(K,f.at(0,.8),1.5,2.3,False,'sand'); [bx(K,f,(0,.95+.32*i,.44-.17*i),(3.0+.5*i,1.7+.64*i,.17),.02,'step') for i in range(1,6)]
    for x in(-1,1):
        for y in(-1,1):
            for i in range(int(H/.62)): l=.46 if i%2 else .30; K.box((x*(s-l/2+.035),y*(s-.13+.035),.95+i*.62),(l,.26,.56),None,.02,'sand')
    K.box((0,0,H+.1),(2*s+.7,2*s+.7,.28),None,.08,'sand')
    # spire: square at the foot, eight sided above, wooden shingles
    nz=60; zz=np.linspace(0,1,nz); hh=16.5; na=8; base=H+.22
    prof=lambda z:(s+.55)*(1-ss_(0,.16,z)*.46)*(1-z)**.94+.05
    nr=70; 
    for i in range(nr):
        z0,z1=i/nr,(i+1.35)/nr; r0,r1=prof(z0)+.02,prof(min(z1,1.)); sq0,sq1=[1-ss_(.03,.20,z) for z in(z0,min(z1,1.))]; m_=max(int(2*np.pi*r0/.16),8); a=np.linspace(0,2*np.pi,m_+1)+(.5*(i%2))*2*np.pi/m_
        def rad(a,r,sq): 
            c8=np.cos(np.pi/8)/np.cos((a+np.pi/8)%(np.pi/4)-np.pi/8); c4=1/np.maximum(np.abs(np.cos(a)),np.abs(np.sin(a))); return r*(c8*(1-sq)+c4*sq)
        lo=np.c_[rad(a,r0,sq0)*np.cos(a),rad(a,r0,sq0)*np.sin(a),np.full(m_+1,base+z0*hh)+g.normal(0,.012,m_+1)]; up=np.c_[rad(a,r1,sq1)*np.cos(a),rad(a,r1,sq1)*np.sin(a),np.full(m_+1,base+min(z1,1.)*hh)]; j=np.arange(m_); v=np.concatenate([np.stack([lo[:-1],lo[1:]+(lo[:-1]-lo[1:])*.03,up[1:],up[:-1]],1).reshape(-1,3)]); K.add(v,j[:,None]*4+np.arange(4)[None],'shingle',np.repeat(g.random(m_),4),tc=np.stack([v[:,2],np.repeat(a[:-1],4)*3,0*v[:,0]],1))
    K.cyl((0,0,base+hh-.3),(0,0,base+hh+1.9),.035,8,m=hi['brass']); K.lathe((0,0,base+hh+.15),(0,0,1),[(0,0),(.04,.13),(.18,.20),(.32,.13),(.36,0)],16,hi['brass']); K.box((0,0,base+hh+1.35),(.9,.05,.05),None,0,'brass')
    return K,[]
def ss_(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def boathouse(W=5.2,D=8.0,h=2.5):
    """shed on piles over the water, open to the lake (-Y)"""
    K=HK(); GER.clear(); p=math.radians(28); t=math.tan(p); zr=h+W/2*t; F=Fr((0,-D/2,0),(0,-1,0)); B=Fr((0,D/2,0),(0,1,0)); R_=Fr((W/2,0,0),(1,0,0)); L_=Fr((-W/2,0,0),(-1,0,0))
    for f,hw in((F,W/2),(B,W/2),(R_,D/2),(L_,D/2)):
        gab=f in(F,B); u=-hw
        while u<hw-.05:
            w=min(g.uniform(.14,.20),hw-u); uc=u+w/2; top=(zr-abs(uc)*t if gab else h)-.03; z0=-.15+g.normal(0,.02) if f is not F or abs(uc)>W/2-.55 else 2.05; bx(K,f,(uc,g.normal(0,.004)+.01,(z0+top)/2),(w-g.uniform(.004,.012),.026,max(top-z0,.05)),.003,'log'); u+=w
        for u in np.linspace(-hw,hw,2 if f is F else 3 if gab else 4): K.cyl(f.p(u,-.02,-3.2),f.p(u,-.02,h),.09,12,m=hi['trim'])
        for z in(.25,h-.15): bx(K,f,(0,-.05,z),(2*hw,.10,.14),.01,'trim') if not(f is F and z<1) else None
    for i in range(int(D/.16)): K.box((-W/2+.45,-D/2+.08+i*.16,.10),(.9,.150,.04),None,.004,'board')
    roof(K,W,D,h,p,.7,.5,.55,consoles=False,purl=(0,1.),deco=False,gut=False); return K,[]
def rowboat(L=4.3,B=1.45,H=.52):
    """clinker rowing boat, bow at -Y"""
    K=HK(); GER.clear(); n=33; y=np.linspace(-L/2,L/2,n); u=(y+L/2)/L; hb=B/2*np.where(u<.55,1-(1-np.minimum(u/.55,1))**2.1,1-.24*(np.maximum(u-.55,0)/.45)**1.8); hb[0]=.015; sheer=H+.24*(1-u)**2.6+.08*u**2.5; keel=.02+.20*np.maximum(.10-u,0)/.10
    st=7; prof=[(0.,0.),(.42,.03),(.68,.12),(.84,.28),(.94,.50),(.985,.75),(1.,1.)]
    for sd in(-1,1):
        P=np.array([[(sd*hb[i]*a,y[i],keel[i]+(sheer[i]-keel[i])*b) for a,b in prof] for i in range(n)])
        for k in range(st-1):
            o=.012*k*0+.010; A=np.stack([P[:,k],P[:,k+1]],1); nn=np.cross(np.gradient(P[:,k],axis=0),P[:,k+1]-P[:,k]); nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9; nn*=np.sign((nn[:,:1]*sd)); lo=P[:,k]+nn*o; hi_=P[:,k+1]+nn*.0; loi=P[:,k]-nn*.004; hii=P[:,k+1]-nn*.012; v=np.vstack([lo,hi_,loi,hii]); i=np.arange(n-1); q=np.concatenate([np.stack([i,i+1,n+i+1,n+i],1),np.stack([2*n+i+1,2*n+i,3*n+i,3*n+i+1],1),np.stack([i+1,i,2*n+i,2*n+i+1],1)]); K.add(v,q,'shutter' if k==5 else 'paint',g.random(),tc=np.c_[v[:,1],v[:,2],v[:,0]])
        K.sweep([(-.02,-.02),(.02,-.02),(.02,.02),(-.02,.02)],[(P[i,-1]+[0,0,.01],np.array([1.,0,0]),np.array([0,0,1.])) for i in range(n)],m=hi['trim'])
        K.box((sd*(hb[17]+.01),y[17],sheer[17]+.06),(.05,.16,.06),None,.006,'iron'); K.cyl((sd*hb[17],y[17]+.0,sheer[17]+.10),(sd*(hb[17]+.0)*.35,y[17]-1.25,sheer[17]+.02),.021,8,m=hi['board']); K.cyl((sd*hb[17],y[17],sheer[17]+.10),(sd*hb[17]*.30,y[17]+1.05,sheer[17]-.02),.021,8,m=hi['board'])
    j=n-1; K.box((0,L/2,(keel[j]+sheer[j])/2),(2*hb[j]*.86,.035,sheer[j]-keel[j]),None,.004,'paint')
    for yy in(-.95,.15,1.35): i=int(np.argmin(abs(y-yy))); K.box((0,yy,.34),(2*hb[i]*.93,.26,.030),None,.006,'board')
    for yy in np.arange(-1.5,1.9,.30): i=int(np.argmin(abs(y-yy))); K.tube([(-hb[i]*a*.965,yy,keel[i]+(sheer[i]-keel[i])*b*.97+.022) for a,b in prof[::-1]]+[(hb[i]*a*.965,yy,keel[i]+(sheer[i]-keel[i])*b*.97+.022) for a,b in prof[1:]],.011,5,m=hi['board'])
    for x in(-.18,0,.18): K.box((x,.1,.075),(.15,2.4,.018),None,.003,'board')
    return K,[]
