"""everything on the floor of the cave: the points at metre 254 with blades, frog and check rails, long sleepers, ballast, mud and splinters, the rails of the siding to its end, the trough and the cables along the new wall, the hand lever, the old buffer stop.
All in the frame MC unless it says otherwise. u = metre, n = metres to the right of a line, h = above its rails"""
from st_siding_base import *
from geo import Kit
RP=np.array([(-62.5,0),(62.5,0),(62.5,8),(20,22),(7,38),(7,98),(14,106),(32.5,112),(32.5,136),(29,142.5),(14,145.5),(-14,145.5),(-29,142.5),(-32.5,136),(-32.5,112),(-14,106),(-7,98),(-7,38),(-20,22),(-62.5,8)])/1000.; RT=np.array([0]*9+[.8,1,1,.8]+[0]*7,float)          # the rail of track.py
SL=.62; S0=254.1; SN=30; G=.532; HE=.0325                                              # first long sleeper and their number; half gauge to the middle of the rail; half a rail head
TOE,HEEL,THROW=254.35,259.3,.118; PA=.999                                              # points: tip and heel of the blades, how far they move; a at the theoretical tip of the frog
at_a=lambda a:POINTS+math.sqrt(170.*a)                                                 # metre at which the siding is a metres away (first arc)
FROG=at_a(PA+.012); THROAT=at_a(PA-.044)
Z3=np.array([0,0,1.])
def mc(P): return back(MC,P)
def path(way,u,n,h=-.1455): u=np.asarray(u,float); P=way.p(u)+way.right(u)*np.broadcast_to(n,u.shape)[...,None]; P[...,2]+=h; return mc(P)
def right_out(K):
    """turns the faces of every closed part outwards"""
    o=0
    for i,(v,q) in enumerate(zip(K.V,K.Q)):
        p=v-v.mean(0); a,b,c,d=(p[q[:,k]-o] for k in range(4)); o+=len(v)
        if (np.cross(b-a,c-a)*a).sum()+(np.cross(c-a,d-a)*a).sum()<0: t=q[:,2]==q[:,3]; r=q[:,::-1].copy(); r[t]=np.stack([q[t,2],q[t,1],q[t,0],q[t,0]],1); K.Q[i]=r
    return K
def loft(K,S,m=0,a=None,caps=(True,True)):
    """sections (n,k,3), each a closed outline with the same number of points; the ends are closed with a fan from a point in the web"""
    S=np.asarray(S,float); n,k=S.shape[:2]; i=np.arange((n-1)*k); r,c=divmod(i,k); q=np.stack([r*k+c,r*k+(c+1)%k,(r+1)*k+(c+1)%k,(r+1)*k+c],1); v=S.reshape(-1,3); aa=np.zeros(n*k) if a is None else np.tile(np.asarray(a,float),n) if np.ndim(a)==1 and len(a)==k else np.full(n*k,float(a)) if np.ndim(a)==0 else np.asarray(a,float).ravel(); Q=[q]
    if k==20:                                                                          # the outline of a rail: two trapezes and the web
        T=np.array([(0,1,2,19),(19,2,3,18),(18,3,4,17),(17,4,5,16),(16,5,6,15),(15,6,7,14),(14,7,8,13),(13,8,9,12),(12,9,10,11)])
    else: j=np.arange(1,k-1); T=np.stack([0*j,j,j+1,j+1],1)
    if caps[0]: Q.append(T[:,::-1] if k==20 else T[:,[0,2,1,1]])
    if caps[1]: Q.append(T+(n-1)*k)
    K.add(v,np.concatenate(Q),m,aa); return K
def frames(P): T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); X=np.cross(T,Z3); X/=np.linalg.norm(X,axis=1,keepdims=True); return T,X
def rail(K,P,m=0,a=RT,prof=RP,caps=(True,True)):
    T,X=frames(P); prof=np.asarray(prof,float); S=(P[:,None]+X[:,None]*prof[...,0:1]+Z3*prof[...,1:2]) if prof.ndim==2 else P[:,None]+X[:,None]*prof[:,:,0:1]+Z3*prof[:,:,1:2]; return loft(K,S,m,a,caps)
def flare(n,s,L,w): return n+w*(np.clip((s.min()+L-s)/L,0,1)**1.5+np.clip((s-(s.max()-L))/L,0,1)**1.5)
def slab(K,P,X,Y,size,bev=.002,m=0,a=0.,z=0.): K.box(np.asarray(P)+Z3*z,size,np.stack([X,Y,np.cross(X,Y)],1),bev=bev,m=m,a=a)
def bolt(K,p,d,r=.011,l=.030,m=0,head=.019,a=0.):
    """a bolt with its square or six sided nut that sticks out along d"""
    p,d=np.asarray(p,float),np.asarray(d,float); d=d/np.linalg.norm(d); K.cyl(p,p+d*l,r,10,m=m,a=a); K.cyl(p,p+d*l*.55,head,6,m=m,a=a)
def chair(K,P,X,Y,g,m=0,long=0.,clamps=(-1,1)):
    """plate with two clamps and their screws under a rail. X across the rail, Y along"""
    l=.33+long; slab(K,P+X*(-long/2 if clamps==(1,) else long/2 if clamps==(-1,) else 0),X,Y,(l,.165,.013),m=m,z=-.1515)
    for o in clamps:
        slab(K,P+X*o*.088,X,Y,(.060,.10,.030),bev=.006,m=m,z=-.132); q=P+X*o*.108; K.cyl(q+Z3*-.142,q+Z3*(-.080+g.normal(0,.002)),.012,10,m=m); K.cyl(q+Z3*-.117,q+Z3*-.098,.021,6,m=m); K.cyl(q+Z3*-.121,q+Z3*-.117,.026,14,m=m); q=P+X*o*.145+Y*.05*o; K.cyl(q+Z3*-.144,q+Z3*-.124,.016,6,m=m)
def fish(K,P,X,Y,m=0,g=None,L=.52):
    """plates on both sides of a joint, four bolts"""
    for s in(-1,1): K.box(P+X*s*.0145+Z3*-.0775,(.013,L,.066),np.stack([X,Y,Z3],1),bev=.004,m=m); K.box(P+X*s*.030+Z3*-.114,(.040,L,.012),np.stack([X*math.cos(.42)+Z3*s*-math.sin(.42),Y,Z3*math.cos(.42)+X*s*math.sin(.42)],1),bev=.003,m=m)
    for j,t in enumerate((-.19,-.07,.07,.19)): s=1 if j%2 else -1; bolt(K,P+Y*t+X*s*.020+Z3*-.075,X*s,.0095,.036,m,.018); K.cyl(P+Y*t-X*s*.021+Z3*-.075,P+Y*t-X*s*.030+Z3*-.075,.018,12,m=m)
# ---- the rails of the points and of the siding
def blade(side):
    """one blade where it lies against its stock rail. side -1: left blade (main line), 1: right blade (siding)"""
    u=np.r_[np.linspace(TOE,TOE+3.4,46),np.linspace(TOE+3.6,HEEL,9)]; a=aside(u); s=u-TOE; P=path(RAIL,u,-G) if side<0 else path(SIDE,u,G); 
    S=np.repeat(RP[None],len(u),0).copy(); w=np.maximum(a,.0065*np.clip(1-s/2.2,0,1)+.004)
    for i in range(len(u)):
        x=S[i,:,0]*(-side); lim=np.where(S[i,:,1]>.038,HE-w[i],np.minimum(.0645-a[i],HE-.004)); x=np.maximum(x,np.minimum(lim,HE-.004)); web=(S[i,:,1]>.030)&(S[i,:,1]<.108); x=np.where(web,np.minimum(x,HE-.002),x); S[i,:,0]=x*(-side); d=.014*(1-ss(0,2.1,s[i])); top=S[i,:,1]>.10; S[i,top,1]-=d
    return u,P,S
PIV=path(RAIL,np.array([HEEL]),-.07,0.)[0]; ANG=THROW/(HEEL-TOE-.4)                    # the blades turn around this point (frame MC)
def blades():
    """both blades with their bars, as they lie for the main line. Points in the frame MC minus PIV"""
    K=Kit(); g=np.random.default_rng(31); R=lambda p,t:np.stack([p[...,0]*math.cos(t)-p[...,1]*math.sin(t),p[...,0]*math.sin(t)+p[...,1]*math.cos(t),p[...,2]],-1)
    for side in(-1,1):
        u,P,S=blade(side); T,X=frames(P); V=P[:,None]+X[:,None]*S[:,:,:1]+Z3*S[:,:,1:2]-PIV; V=R(V,0. if side<0 else -ANG); a=np.tile(RT if side<0 else RT*.52,(len(u),1)); loft(K,V,0,a.ravel())
    # bars between the blades
    for k,(m,l) in enumerate(((254.72,.0),(256.58,.0))):
        A=R(path(RAIL,np.array([m]),-G+.012,-.098)[0]-PIV,0.); B_=R(path(SIDE,np.array([m]),G-.012,-.098)[0]-PIV,-ANG); d=(B_-A)/np.linalg.norm(B_-A); y=np.cross(Z3,d); K.box((A+B_)/2,(np.linalg.norm(B_-A),.050,.012),np.stack([d,y,Z3],1),bev=.002,m=1)
        for p,s in((A,1),(B_,-1)): K.box(p+d*s*.045+Z3*.012,(.11,.060,.012),np.stack([d,y,Z3],1),bev=.002,m=1); K.box(p+d*s*-.004+Z3*.026,(.012,.075,.055),np.stack([d,y,Z3],1),bev=.002,m=1); [bolt(K,p+d*s*(.030+.045*j)+Z3*.018,Z3,.008,.020,1,.0145) for j in(0,1)]
        if k==0: K.cyl(A+d*-.01+y*.0,A-d*.62+Z3*.0,.0145,12,m=1); K.box(A-d*.02,(.07,.045,.040),np.stack([d,y,Z3],1),bev=.005,m=1)     # rod to the lever
    return right_out(K)
def rails():
    """stock rails, closure rails, frog, wings, check rails between metre 253 and 273: main line bright, siding rusty"""
    K=Kit(); K2=Kit(); g=np.random.default_rng(32); dark=RT*.42; L=lambda a,b,st=.31:np.linspace(a,b,max(int((b-a)/st),2)+1)
    P=path(RAIL,L(253,273,.5),G); rail(K,P,0,RT); u=L(253,254,.25)[:-1]; v=L(254,273,.33); P=np.concatenate([path(RAIL,u,-G),path(SIDE,v,-G)]); wear=np.clip(1-aside(np.r_[u,v])/.09,.40,1)[:,None]*RT[None]; rail(K,P,0,wear)
    # closure rails with the wings of the frog
    u=np.r_[L(HEEL+.006,THROAT),L(THROAT,THROAT+1.05,.07)[1:]]; n=np.where(u<=THROAT,-G,-aside(u)+.423); e=np.clip((u-(u.max()-.28))/.28,0,1)**1.4*.030; rail(K,path(RAIL,u,n-e),0,np.where(u[:,None]<THROAT+.55,RT[None],RT[None]*.7)); n=np.where(u<=THROAT,-aside(u)+G,-.423); rail(K,path(RAIL,u,n+e),0,np.where(u[:,None]<THROAT+.55,RT[None]*.55,RT[None]*.45))
    # tip of the frog: one cast piece that grows into two rails
    u=np.r_[L(FROG,FROG+.95,.07)]; g1=-G+HE; g2=-aside(u)+G-HE; w=g1-g2; mid=(g1+g2)/2; T_=[]
    for i in range(len(u)): h=w[i]/2; f=min(.0625+h-HE*.6,.0625+h); y=.1455-.007*(1-ss(0,.30,u[i]-FROG)); T_.append([(-f,0),(f,0),(f,.010),(h+.004,.030),(h,.050),(h,y-.012),(max(h-.004,.001),y-.002),(max(h-.014,.0005),y),(-max(h-.014,.0005),y),(-max(h-.004,.001),y-.002),(-h,y-.012),(-h,.050),(-h-.004,.030),(-f,.010)])
    T_=np.array(T_); P=path(RAIL,u,mid); rail(K,P,0,np.array([0,0,0,0,0,.3,.9,1,1,.8,.2,0,0,0.])*.9,T_); u0=u[-1]
    rail(K,path(RAIL,L(u0,273),-G),0,RT); rail(K,path(SIDE,L(u0,273),G),0,dark); X0=RAIL.right(FROG)@MC[:,:3]
    for d,(m) in((FROG-.30,0),(FROG+.12,0),(FROG+.52,0)): a=aside(d); c=path(RAIL,np.array([d]),(-G-a+G)/2,-.093)[0]; Y=RAIL.ahead(d)@MC[:,:3]; wd=.30 if d<FROG else .34; [K2.cyl(c-X0*(wd/2+.03)+Y*q,c+X0*(wd/2+.03)+Y*q,.0125,10,m=1) for q in(-.09,.09)]; [K2.cyl(c+X0*s*(wd/2-.012)+Y*q,c+X0*s*(wd/2+.012)+Y*q,.021,6,m=1) for s in(-1,1) for q in(-.09,.09)]
    P=path(RAIL,np.array([FROG+.18]),-G-.02,-.150)[0]; Y=RAIL.ahead(FROG)@MC[:,:3]; K2.box(P,(.56,1.75,.014),np.stack([X0,Y,Z3],1),bev=.003,m=1)
    # check rails with their blocks
    for way,s,(a,b) in((RAIL,1,(FROG-1.30,FROG+1.10)),(SIDE,-1,(FROG-1.30,FROG+1.10))):
        u=L(a,b,.12); n=np.full(len(u),s*(G-.105)); e=(np.clip((u.min()+.32-u)/.32,0,1)**1.3+np.clip((u-(u.max()-.32))/.32,0,1)**1.3)*.034; rail(K,path(way,u,n-s*e,-.1385),0,RT*.18)
        for q in np.linspace(a+.35,b-.35,4): p=path(way,np.array([q]),s*(G-.0525),-.075)[0]; Xn=way.right(q)@MC[:,:3]; Yn=way.ahead(q)@MC[:,:3]; K2.box(p,(.070,.115,.050),np.stack([Xn,Yn,Z3],1),bev=.006,m=1); [K2.cyl(p-Xn*(.105 if s>0 else .06)+Yn*o,p+Xn*(.06 if s>0 else .105)+Yn*o,.010,10,m=1) for o in(-.03,.03)]; [K2.cyl(p+Xn*t+Yn*o,p+Xn*(t+.016)+Yn*o,.018,6,m=1) for o in(-.03,.03) for t in((-.105,.046) if s>0 else (-.062,.089))]
    for way,u,n in((RAIL,HEEL,-G),(RAIL,FROG+.98,-G),(SIDE,FROG+.98,G),(RAIL,253.,G),(RAIL,253.,-G),(RAIL,273.,G),(RAIL,273.,-G),(SIDE,265.1,-G)): p=path(way,np.array([u]),n,0.)[0]; fish(K2,p,way.right(u)@MC[:,:3],way.ahead(u)@MC[:,:3],1)
    return right_out(K),right_out(K2)
def siding_rails():
    """the rusty rails of the siding, metre 273 to 343.5: cave part and tunnel part, frame MC; joints every twelve metres"""
    out=[]
    for a,b in((273.,300.6),(300.6,343.6)):
        K=Kit()
        for s in(-1,1): u=np.linspace(a,b,int((b-a)/.5)+1); rail(K,path(SIDE,u,s*G),0,RT*(.30 if a<300 else .24),caps=(a<300,b>340))
        for u in np.arange(277.1+(0 if a<300 else 24),b-1,12.): [fish(K,path(SIDE,np.array([u+(.0 if s>0 else 5.2)]),s*G,0.)[0],SIDE.right(u)@MC[:,:3],SIDE.ahead(u)@MC[:,:3],1) for s in(-1,1) if u+5.2<b-.5]
        out.append(right_out(K))
    return out
def sleepers():
    """thirty long sleepers under the points, with plates and slide chairs"""
    K=Kit(); I=Kit(); g=np.random.default_rng(33); Y0=lambda u:RAIL.ahead(u)@MC[:,:3]
    for k in range(SN):
        u=S0+k*SL+g.normal(0,.008); a=float(aside(u)); lo=-a-1.01+g.normal(0,.03); hi=1.01+g.normal(0,.02)
        if k in(1,2): lo=-2.75+g.normal(0,.02)                                         # they also carry the lever
        X=RAIL.right(u)@MC[:,:3]; Y=RAIL.ahead(u)@MC[:,:3]; Y=Y-X*(Y@X); Zz=np.cross(X,Y); c=path(RAIL,np.array([u]),(lo+hi)/2,-.232+g.normal(0,.002))[0]; ti=g.normal(0,.004); X2=X*math.cos(ti)+Y*math.sin(ti); Y2=np.cross(Zz,X2); n=max(int((hi-lo)/.30),4); xs=np.linspace(-(hi-lo)/2,(hi-lo)/2,n); w=.235+g.normal(0,.008); val=g.random()
        # a beam of wood that is no longer quite straight: worn edges, a hollow top
        pr=lambda e:np.array([(-w/2+.012,-.075),(w/2-.012,-.075),(w/2,-.063),(w/2,.060-e),(w/2-.010-e,.073-e*.4),(w/2-.028,.075),(0,.075-.004),(-w/2+.028,.075),(-w/2+.010+e,.073-e*.4),(-w/2,.060-e),(-w/2,-.063)]); S=[]
        for i,x in enumerate(xs): e=max(0,g.normal(.004,.004)); p=pr(e); p=p+g.normal(0,.0012,p.shape); S.append(c+X2*x+Y2*p[:,:1]+Zz*p[:,1:])
        S=np.array(S); E=lambda q,d:q.mean(0)+(q-q.mean(0))*np.array([.95])+X2*d; loft(K,np.concatenate([[E(S[0],-.010)],S,[E(S[-1],.010)]]),0,val)
        for sd in(-1,1): K.box(c+X2*sd*((hi-lo)/2-.10)+Zz*.0,(.030,w+.008,.158),np.stack([X2,Y2,Zz],1),bev=.001,m=1) if g.random()<.4 else None                                              # iron bands against splitting
        # chairs
        R_=[(RAIL,G,0.),(SIDE,-G,0.)]; blade_=u<HEEL-.15
        for way,n,_ in R_:
            p=path(way,np.array([u]),n,0.)[0]; Xr,Yr=way.right(u)@MC[:,:3],way.ahead(u)@MC[:,:3]; s=1 if n>0 else -1
            if blade_: chair(I,p,Xr,Yr,g,1,.17,(s,)); slab(I,p-Xr*s*.155,Xr,Yr,(.19,.12,.0055),m=1,a=.7,z=-.1425)
            else: chair(I,p,Xr,Yr,g,1)
        if not blade_:
            for way,n in((RAIL,-G),(SIDE,G)):
                if THROAT-.1<u<FROG+.9: continue
                p=path(way,np.array([u]),n,0.)[0]; chair(I,p,way.right(u)@MC[:,:3],way.ahead(u)@MC[:,:3],g,1)
        elif u<HEEL-.15: pass
    return right_out(K),right_out(I)
# ---- stones
def stone_pool(k=700):
    """whole stones out of the ballast of the main line: (corners, triangles) around their own middle"""
    def make():
        import glm; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; out=[]
        H,v,n,c,f=glm.read(PK+'ballast_1.glm'); q=np.round(v/.0004).astype(np.int64); _,ix,w=np.unique(q,axis=0,return_index=True,return_inverse=True); w=w.ravel(); g=w[f]; m=len(ix); v=v[ix].astype(float); r=coo_matrix((np.ones(2*len(g)),(np.r_[g[:,0],g[:,1]],np.r_[g[:,1],g[:,2]])),shape=(m,m)); _,lab=connected_components(r,False); o=np.argsort(lab[g[:,0]],kind='stable'); g=g[o]; tl=lab[g[:,0]]; st=np.flatnonzero(np.r_[True,tl[1:]!=tl[:-1],True])
        for a,b in zip(st[:-1],st[1:]):
            t=g[a:b]; E=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1)
            if len(t)<20 or len(t)>44 or (np.unique(E,axis=0,return_counts=True)[1]!=2).any(): continue
            u,i=np.unique(t,return_inverse=True); p=v[u]; p=p-p.mean(0); i=i.reshape(-1,3); vol=(np.cross(p[i[:,1]]-p[i[:,0]],p[i[:,2]]-p[i[:,0]])*p[i[:,0]]).sum(); out.append((p,i if vol>0 else i[:,::-1]))
        rg=np.random.default_rng(5); return [out[i] for i in rg.permutation(len(out))[:k]]
    return kept('stones%d'%k,make,stone_pool)
def scatter(pool,P,size,g,L,flat=0.):
    """stones at the points P, turned at random; L (n,k) layers per stone, the last of them is replaced by nothing. Gives v,f,layers"""
    n=len(P); i=g.integers(len(pool),size=n); q=g.normal(size=(n,4)); q[:,1:3]*=1-flat; q/=np.linalg.norm(q,axis=1,keepdims=True); w,x,y,z=q.T; R=np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],1).reshape(-1,3,3); V,F,A=[],[],[]; m=0; size=np.broadcast_to(size,n)
    for j in range(n): v,f=pool[i[j]]; V.append(v@R[j].T*size[j]+P[j]); F.append(f+m); A.append(np.repeat(L[j:j+1],len(v),0)); m+=len(v)
    return np.concatenate(V),np.concatenate(F),np.concatenate(A)
def bed_top(u,n):
    """height of the ballast above the rails, for both tracks: flat, then falling to the floor"""
    a=aside(u); f=lambda d,w:np.where(d<w,0.,-(d-w)*.78); m=-.200+f(np.abs(n),1.22); s=-.215-.030*ss(0,2.5,a)+f(np.abs(n+a),1.18+.35*ss(1,5,a)); k=.10; e=np.clip(.5+.5*(m-s)/k,0,1); return s+(m-s)*e+k*e*(1-e)
def lumps(u,n,s=.6,sd=80): return fbm(u,n,0.,scale=s,oct=4,seed=sd)
def ballast_points():
    """the stones around the points, metre 253.9 to 272.5; rusty beside the rails, with more and more mud towards the siding"""
    g=np.random.default_rng(34); c=.0465; U,N=np.meshgrid(np.arange(253.83,272.56,c),np.arange(-4.4,1.95,c),indexing='ij'); u=U.ravel()+g.uniform(-.45,.45,U.size)*c; n=N.ravel()+g.uniform(-.45,.45,U.size)*c; a=aside(u); k=(n>-a-2.30-.1*lumps(u,n,.5,81))&(n<1.86); u,n,a=u[k],n[k],a[k]; h=bed_top(u,n)
    s=np.clip(g.lognormal(0,.20,len(u)),.65,1.55); mud=ss(.6,2.6,a)*ss(-.2,-1.0,n+a*.35); j=(u-S0)/SL; on=(np.abs(j-np.round(j))*SL<.128)&(j>-.4)&(j<SN-.6)&(n>-a-1.02)&(n<1.02)
    r=np.min([np.abs(n-G),np.abs(n+a+G),np.where(u>HEEL,np.abs(n+G),9),np.where(u>HEEL,np.abs(n+a-G),9)],0); inner=(n<G-.02)&(n>-a-G+.02); fr=(u>THROAT-.35)&(u<FROG+1.1)&(np.abs(n+G+(a-1.064)/2)<.20)
    lie=on&(g.random(len(u))<.030+.16*mud); keep=(~on|lie)&(r>.055+.018*s)&~fr&(g.random(len(u))<np.where(h>-.30,.93,.80)); keep&=~((u<HEEL-.3)&(np.abs(r)<.16)&inner&on)
    z=h+g.normal(0,.013,len(u))-.018-.012*mud+lumps(u,n,.45,82)*.016; z=np.where(lie,-.157+.020*s,z); near=(u<HEEL)&inner; z=np.where(near,np.minimum(z,-.195),z)-np.where((r<.15),.022,0.); u,n,z,s,r,mud,h=(x[keep] for x in(u,n,z,s,r,mud,h))
    P=path(RAIL,u,n,0.); P[:,2]+=z; L=np.stack([g.random(len(u))**.95,np.clip(1.15-r/.52,0,1)*(1-.3*mud),np.clip(mud*.75+.12+.5*ss(-.3,-.75,h),0,1),.20*ss(-.35,-.75,h)+.15*mud],1); print('stones at the points',len(u),flush=True)
    return scatter(stone_pool(),P,s,g,L)
def base_sheet():
    """what one sees between the stones: fines and mud under the ballast of the points"""
    U,N=np.meshgrid(np.arange(253.84,272.62,.06),np.arange(-5.2,2.10,.06),indexing='ij'); u,n=U.ravel(),N.ravel(); a=aside(u); h=bed_top(u,n)-.052+lumps(u,n,.30,84)*.02; j=(u-S0)/SL; on=(np.abs(j-np.round(j))*SL<.16)&(n>-a-1.0)&(n<1.0); h=np.where(on,np.minimum(h,-.30),h); P=path(RAIL,u,n,0.); P[:,2]+=h; f=gridf(U.shape[0],U.shape[1]); f=f if normals(P,f)[:,2].mean()>0 else f[:,::-1]; L=np.stack([.30+0*u,0*u+.15,0*u+.75,.2+0*u],1); v,f,L,_=cut(P,f,L,np.minimum(h+.93,-1.20-n)); return thin(v,f,L,.004,lock=False)      # further to the right lies the bed of the main line
def boulder(seed,flat=.8,lev=4):
    """a piece of blasted rock, about one metre long: a body cut by a dozen planes, with a broken skin"""
    import bmesh; g=np.random.default_rng(seed); bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=lev,radius=1.); d=np.array([v.co[:] for v in bm.verts]); f=np.array([[v.index for v in q.verts] for q in bm.faces]); bm.free(); J=np.concatenate([JOINTS[g.integers(4,size=7)]*g.choice([-1,1],7)[:,None]+g.normal(0,.22,(7,3)),g.normal(size=(8,3))]); J/=np.linalg.norm(J,axis=1,keepdims=True); h=np.r_[g.uniform(.30,.50,7),g.uniform(.36,.62,8)]; q=d@J.T; r=np.where(q>.05,h/np.maximum(q,.05),9.).min(1); r=np.minimum(r,.62); v=d*r[:,None]; v=v*np.array([1.,g.uniform(.62,.92),g.uniform(.45,.78)*flat/.8]); o=v+seed*7.3; n=normals(v,f); v=v+n*((ridged(o[:,0],o[:,1],o[:,2],scale=.42,oct=5,seed=88)-.45)*.030+fbm(o[:,0],o[:,1],o[:,2],scale=.10,oct=4,seed=89)*.016)[:,None]; v,f,_=thin(v,f,np.zeros((len(v),1)),.0042,lock=False); return v,f
def rocks():
    return kept('rocks',lambda:[boulder(700+i) for i in range(26)],boulder)
def ground_height(u,n):
    """floor of the cave above the rails of the main line (square to them), without the loose things"""
    a=aside(u); e=ss(0,.8,np.minimum(u-U0,U1-u)); base=-.86+(lumps(u,n,.62,90)*.07+np.abs(lumps(u,n,.17,91))*.035)*e; d=np.exp(-((n-2.28)/.20)**2)*.17; h=base-d; b=bed_top(u,n)-.055; h=np.maximum(h,np.where(u>272.4,b,-9.)); w=-(a+2.62)-n; h=h+.42*ss(-.75,.25,w)*ss(0,6,a)*(1-ss(296.5,299,u)*0)*e*(.5+lumps(u,n,.9,92)); return h
def ground():
    """floor between the tracks and up to the walls: rubble trodden into mud"""
    U,N=np.meshgrid(np.r_[U0-.10,np.arange(U0,U1,.065),U1+.08],np.arange(-10.6,3.35,.065),indexing='ij'); u,n=U.ravel(),N.ravel(); h=ground_height(np.clip(u,U0,U1),n); P=path(RAIL,u,n,0.); P[:,2]+=h; f=gridf(U.shape[0],U.shape[1]); f=f if normals(P,f)[:,2].mean()>0 else f[:,::-1]; a=aside(u); dt=np.exp(-((n-2.28)/.2)**2); L=np.stack([np.clip(.22+lumps(u,n,.17,91)*.4,0,1),.35+0*u,np.clip(dt*1.6+.30+1.0*lumps(u,n,1.6,93),0,1)],1)
    g=np.min([n+a+3.45,(u-U0+.11),(U1+.07-u)],0); g=np.minimum(g,np.where(u<272.3,np.maximum(n-1.6,-(n+a)-1.6),np.abs(n)-1.6)); v,f,L,_=cut(P,f,L,g); return thin(v,f,L,.006,lock=False)
def splinters():
    """what fell from the roof in eighty years: small and large pieces on the floor beside the tracks, more along the walls"""
    g=np.random.default_rng(35); n_=9000; u=g.uniform(U0+.3,U1-.5,n_); a=aside(u); t=g.random(n_); n=2.75-t*(a+5.45); wall=np.minimum(2.9-n,n+a+2.95); p=.16+.85*np.exp(-np.clip(wall,0,9)/.55)+.25*ss(.2,.9,lumps(u,n,1.3,95)+.5); main=np.abs(n)<1.75; side=np.abs(n+a)<1.5; ditch=(np.abs(n-2.28)<.22); p=np.where(main,0,np.where(side&(u<273),0,p)); p=np.where(ditch,p*.35,p); k=g.random(n_)<p; u,n=u[k],n[k]; s=np.clip(g.lognormal(.15,.42,len(u)),.6,3.4); h=ground_height(u,n); P=path(RAIL,u,n,0.); P[:,2]+=h+.016*s; L=np.stack([g.random(len(u))*.8+.1,0*u+.05,g.uniform(.25,.85,len(u)),np.clip(.35+1.2*lumps(u,n,1.6,93),0,1)],1); print('splinters',len(u),flush=True); return scatter(stone_pool(),P,s,g,L,.55)
def put_rock(parts,R_,g,p,size,flat=1.,sink=.18):
    """one piece of rock lying at p (frame MC), sunk a little into the ground"""
    v,f=R_[g.integers(len(R_))]; t=g.uniform(0,2*np.pi); c,s=math.cos(t),math.sin(t); ax=g.normal(0,.22,2); M=np.array([[c,-s,ax[0]],[s,c,ax[1]],[-ax[0]*c-ax[1]*s,ax[0]*s-ax[1]*c,1.]]); q,_=np.linalg.qr(M); q*=np.sign(np.diag(_)); w=v*size*np.array([1,1,flat])@q.T; lo=w[:,2].min(); w=w+np.asarray(p)+[0,0,-lo-sink*size*.4]; parts.append((w,f,np.stack([np.zeros(len(w)),np.full(len(w),g.uniform(.05,.35)),np.full(len(w),np.clip(g.normal(.45,.25),0,1))],1))); return w
def big_rocks():
    """larger pieces: along the walls, between the tracks, on the old siding"""
    g=np.random.default_rng(36); R_=rocks(); parts=[]
    for _ in range(150):
        u=g.uniform(256,298.5); a=float(aside(u)); q=g.random()
        if q<.50: n=-a-g.uniform(2.35,3.0); s=float(np.clip(g.lognormal(-1.25,.45),.12,.75))
        elif q<.62: n=g.uniform(2.55,2.85); s=g.uniform(.10,.24)
        elif a>3.6: n=g.uniform(-a+1.6,-2.0); s=float(np.clip(g.lognormal(-1.55,.45),.09,.50))
        else: continue
        p=path(RAIL,np.array([u]),n,0.)[0]; p[2]+=float(ground_height(np.array([u]),np.array([n]))[0]); put_rock(parts,R_,g,p,s)
    for u in np.sort(g.uniform(281,298.,26)): n=-float(aside(u))+g.uniform(-1.0,1.0); s=g.uniform(.09,.30)*(1+.5*(u>291)); p=path(RAIL,np.array([u]),n,0.)[0]; p[2]+=float(ground_height(np.array([u]),np.array([n]))[0]); put_rock(parts,R_,g,p,s)
    return join(parts)
def heap(side,seed):
    """the fallen rock in front of the gate, frame MG: y < 0 is the cave. side 0: as it lies for eighty years, over the rails; 1: cleared away to both sides"""
    g=np.random.default_rng(seed); R_=rocks(); parts=[]; top=lambda x,y:-y*SLOPE-.22+(.62+.18*math.sin(x*1.7+.6))*math.exp(-((y+.55)/.78)**2)*(1-.30*math.exp(-((x-.2)/.8)**2)) if side==0 else -y*SLOPE-.24+.85*max(0,abs(x+.1)-1.55)*math.exp(-((y+.8)/1.0)**2)
    N=230 if side==0 else 190
    for i in range(N):
        big=i<(46 if side==0 else 40); s=float(np.clip(g.lognormal(-1.0,.30),.22,.68)) if big else float(np.clip(g.lognormal(-1.95,.38),.07,.30)); x=g.uniform(-2.75,3.05); y=-abs(g.normal(0,.95))-s*.36-.03
        if side==1:
            if abs(x+.0)<1.52+s*.42: x=(1.56+s*.42+abs(g.normal(0,.36)))*(1 if g.random()<.5 else -1)
            y=-abs(g.normal(0,1.1))-s*.36-.05
        if x<-2.9+s*.3: x=-2.9+s*.3+g.uniform(0,.2)
        z=top(x,y)-s*.32*g.uniform(.6,1.3); w=put_rock(parts,R_,g,(x,y,z),s,sink=0.); over=w[:,1].max()+.035
        if over>0: w[:,1]-=over
        parts[-1]=(w,parts[-1][1],np.stack([np.zeros(len(w)),np.full(len(w),g.uniform(.1,.35)),np.full(len(w),np.clip(g.normal(.30,.2),0,.8))],1))
    return join(parts)
def heap_small(side,seed):
    g=np.random.default_rng(seed); n=1500 if side==0 else 900; x=g.uniform(-2.8,3.2,n); y=-np.abs(g.normal(0,1.25,n))-.05; k=np.ones(n,bool) if side==0 else np.abs(x)>1.45; x,y=x[k],y[k]; top=-y*SLOPE+(-.24+(.52+.18*np.sin(x*1.7+.6))*np.exp(-((y+.55)/.80)**2)*(1-.30*np.exp(-((x-.2)/.8)**2)) if side==0 else -.25+.70*np.maximum(0,np.abs(x+.1)-1.6)*np.exp(-((y+.8)/1.0)**2)); s=np.clip(g.lognormal(.25,.4,len(x)),.6,2.6); y=np.minimum(y,-.05*s-.03); P=np.stack([x,y,top+g.uniform(-.02,.05,len(x))],1); L=np.stack([g.random(len(x))*.8+.1,0*x,g.uniform(.3,.9,len(x)),0*x+.15],1); return scatter(stone_pool(),P,s,g,L,.4)
# ---- the old siding: pieces of 1.86 m, their own frame (x right, y ahead, z up, zero at the top of the rails)
def bed_piece(seed,mud,cave):
    """three rotten sleepers half in the ballast, plates, stones. Gives (kit of wood and iron, stones, sheet)"""
    g=np.random.default_rng(seed); K=Kit(); I=Kit(); L_=1.86; X,Y=np.eye(3)[0],np.eye(3)[1]
    for j in range(3):
        y=.31+j*SL+g.normal(0,.03); dz=-.236-g.uniform(0,.012); w=.232+g.normal(0,.01); ln=2.0+g.normal(0,.04); ti=g.normal(0,.022); X2=np.array([math.cos(ti),math.sin(ti),0]); Y2=np.array([-math.sin(ti),math.cos(ti),0]); xs=np.linspace(-ln/2,ln/2,9); S=[]; val=g.random()*.6
        for i,x in enumerate(xs): e=abs(g.normal(.007,.007)); en=abs(x)/(ln/2); p=np.array([(-w/2+.012,-.07),(w/2-.012,-.07),(w/2,-.06),(w/2-.3*e,.052-e),(w/2-.012-e,.071-e*.5),(w/2-.030,.075-e*.2),(0,.071),(-w/2+.030,.075-e*.2),(-w/2+.012+e,.071-e*.5),(-w/2+.3*e,.052-e),(-w/2,-.06)])*(1-.05*en**6)+g.normal(0,.002,(11,2)); S.append(np.array([0,y,dz])+X2*x+Y2*p[:,:1]+Z3*p[:,1:])
        loft(K,S,0,val)
        for s in(-1,1): P=np.array([s*G,y,0.]); chair(I,P,X,Y,g,1,0.,(-1,1) if g.random()<.8 else (-s,))
    c=.050; U,N=np.meshgrid(np.arange(0,L_,c)+c/2,np.arange(-1.9,1.92,c),indexing='ij'); y=U.ravel()+g.uniform(-.45,.45,U.size)*c; x=N.ravel()+g.uniform(-.45,.45,U.size)*c; W_=1.52 if cave else 1.36; k=np.abs(x)<W_+.25*lumps(y,x,.5,seed)*0; x,y=x[k],y[k]; j=(y-.31)/SL; on=(np.abs(j-np.round(j))*SL<.125)&(np.abs(x)<1.0); r=np.abs(np.abs(x)-G); h=-.215-.02*mud-np.maximum(np.abs(x)-1.18,0)*.62; per=lumps(np.cos(y/L_*2*np.pi)*.5,x,.40,seed+1); s=np.clip(g.lognormal(0,.24,len(x)),.6,1.7); bare=ss(.02,.28,per)*mud; lie=on&(g.random(len(x))<.05+.30*mud); keep=(~on|lie)&(r>.050+.018*s)&(g.random(len(x))<.92-.72*bare); z=h+g.normal(0,.014,len(x))-.016-.022*mud+per*.02; z=np.where(lie,-.166+.018*s,z)-np.where(r<.14,.02,0); L=np.stack([g.random(len(x))*.85,np.clip(1.1-r/.40,0,1)*.9,np.clip(.35+.5*mud+.3*per,0,1),np.clip((.30 if cave else .12)+.6*per,0,1)],1)[keep]; st=scatter(stone_pool(),np.stack([x,y,z],1)[keep],s[keep],g,L)
    yy=np.linspace(0,L_,32); xx=np.arange(-1.62 if cave else -1.42,(1.63 if cave else 1.43),.06); Yg,Xg=np.meshgrid(yy,xx,indexing='ij'); y,x=Yg.ravel(),Xg.ravel(); per=lumps(np.cos(y/L_*2*np.pi)*.5,x,.40,seed+1); h=-.215-.02*mud-np.maximum(np.abs(x)-1.18,0)*.62-.040+.030*mud+per*.025; j=(y-.31)/SL; on=(np.abs(j-np.round(j))*SL<.15)&(np.abs(x)<1.02); h=np.where(on,np.minimum(h,-.185-.02*(1-mud)),h); h=np.where(np.abs(x)>1.40 if cave else np.abs(x)>1.30,h-.10,h); v=np.stack([x,y,h],1); f=gridf(len(yy),len(xx)); f=f if normals(v,f)[:,2].mean()>0 else f[:,::-1]
    return right_out(K),right_out(I),st,(v,f,np.stack([.22+0*x,.1+0*x,.8+0*x,np.clip((.30 if cave else .1)+.6*per,0,1)],1))
# ---- trough and cables
def trough():
    """the concrete channel for the cables with its loose lids: along the wall of the cave, then down to a pit in front of the gate; the rest of it behind the pillar"""
    import stone; g=np.random.default_rng(37); s=stone.Stones(77); m0=U0-.004; ends=[]
    def along(a,b,n0,n1,z0,z1,r,boss,cell):
        """a box beside the siding from metre a to b"""
        k=len(s.V); stone.box(s,0.,b-a,n0,n1,z0,z1,r=r,kind=1,boss=boss,cell=cell); v=s.V[k]; u=a+v[:,0]; s.V[k]=np.c_[u,-v[:,1],v[:,2]]
    x=np.arange(m0,298.0,.5)
    for i,a in enumerate(x):
        b=min(a+.5,298.0)
        if b-a<.2: continue
        along(a-.001,b+.001,2.08,2.15,-.95,-.425,.006,.004,.16); along(a-.001,b+.001,2.47,2.54,-.95,-.425,.006,.004,.16); dz=g.normal(0,.0045); tl=0.
        if i in(31,32,58): continue                                                    # lids that are missing
        along(a+.006,b-.006,2.05+g.normal(0,.007),2.565+g.normal(0,.004),-.420+dz,-.350+dz,.008,.004,.10)
        if i in(30,57): s.V[-1][:,2]+=.045*(s.V[-1][:,0]-a)/.5*2; s.V[-1][:,1]+=.03*(s.V[-1][:,0]-a)
    along(m0,298.0,2.14,2.48,-.96,-.90,.004,.003,.25); v=np.concatenate(s.V); P=path(SIDE,v[:,0],v[:,1],0.); P[:,2]+=v[:,2]; f=np.concatenate(s.F); sid=np.concatenate(s.S); tn=np.concatenate(s.T); return P,f,sid,tn
def cable_lines():
    """three cables: on the hooks of the wall, down into the trough at metre 297, and again from the pit up the pillar to where those of the next piece begin"""
    out=[]
    for i,(z,r) in enumerate(((1.46,.021),(1.60,.027),(1.74,.021))):
        u=np.arange(252.79,295.6,.33); sag=-.018*np.sin(np.pi*((u-1)%2)/2)**2; P=path(SIDE,u,-2.545,0.); P[:,2]+=z-.006+sag; o=.10*(i-1); q=[(296.3,-2.55,z-.02),(296.85+o,-2.54,z-.28),(297.05+o,-2.50,z-.75),(297.15+o,-2.36,-.1),(297.25+o,-2.32,-.55),(297.7,-2.31,-.70)]; Q=np.array([path(SIDE,np.array([a]),b,c)[0] for a,b,c in q]); from skin import spl; k=len(P); C=np.concatenate([P[-1:],Q]); C=spl(C,34)[1:]; out.append((np.concatenate([P,C]),r))
        q=[(299.05+o*.6,-2.70,-.75),(299.12+o*.6,-2.68,-.25),(299.2+o*.6,-2.585,.35),(299.45+o*.4,-2.55,z-.38),(299.85,-2.548,z-.06),(300.29,-2.545,z-.006)]; Q=np.array([path(RAIL,np.array([a]),b,c)[0] for a,b,c in q]); out.append((spl(Q,30),r))
    return out
