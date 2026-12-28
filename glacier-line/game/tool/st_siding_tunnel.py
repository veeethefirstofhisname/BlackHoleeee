"""the hidden siding behind the gate, metre 302 to 344.5: concrete cast against rough boards, walkway with its drain, niches of the levers, the opening of the gallery, conductor, buffer stop, letters on the wall, water.
Frame MT (zero at metre 322). u = metre, n = metres to the right of the siding, z = metres above its rails, always plumb"""
from st_siding_base import *
from geo import Kit
from st_siding_track import right_out,loft,bolt,rail,RP,RT,G,path as _path,stone_pool,scatter,lumps
from st_siding_gate import plate,circle,R3,turn,rivet,bearing,links
A0,A1=302.00,344.50; W_,ZW,ZR,ZB=2.50,3.20,5.30,-.88                                   # beginning and end, half width, where the arch begins, its top, floor
LEV=(302.62,314.60); NW,ND,NT,EDGE=1.10,.36,2.02,.016                                            # levers: metres; their niches: width, depth, height of the lintel
GP=np.array([196.0,389.4,270.12]); GY=28.; GW,GH=1.50,2.15; OUT=2.90                   # the gallery: middle of its opening, direction, width, height; outer face of my wall
def F(u,n=0.,z=0.):
    u,n,z=np.broadcast_arrays(np.asarray(u,float),np.asarray(n,float),np.asarray(z,float)); P=SIDE.p(u)+SIDE.right(u)*n[...,None]; P[...,2]+=z; return back(MT,P)
def fr(u): """axes at a metre in the frame MT: right, ahead (level)"""; r=SIDE.right(u)@MT[:,:3]; return r,np.cross(E3,r)
E3=np.array([0,0,1.]); LV=np.array([0,1.,-SLOPE])/math.hypot(1,SLOPE)
def local(u,n=0.,z=0.): r,a=fr(u); return np.stack([r,a,E3],1),F(u,n,z)                    # turning matrix and place for things that are built in their own axes (x right, y ahead, z up)
# profile, measured along the concrete from the floor on the left, over the arch, to the floor on the right
_T=np.linspace(np.pi,0,400); _A=np.stack([W_*np.cos(_T),ZW+(ZR-ZW)*np.sin(_T)],1); _D=np.r_[0,np.cumsum(np.linalg.norm(np.diff(_A,axis=0),axis=1))]; TA=ZW-ZB; TB=_D[-1]; TT=2*TA+TB
def section(t):
    t=np.asarray(t,float); a=np.interp(np.clip(t-TA,0,TB),_D,_T); n=np.where(t<TA,-W_,np.where(t>TA+TB,W_,W_*np.cos(a))); z=np.where(t<TA,ZB+t,np.where(t>TA+TB,ZB+TT-t,ZW+(ZR-ZW)*np.sin(a))); nn=np.where(t<TA,1.,np.where(t>TA+TB,-1.,-np.cos(a)/W_)); nz=np.where((t<TA)|(t>TA+TB),0.,-np.sin(a)/(ZR-ZW)); l=np.hypot(nn,nz); return n,z,nn/l,nz/l
def shell(s,t): n,z,nn,nz=section(t); r=SIDE.right(s)@MT[:,:3]; return F(s,n,z),r*nn[:,None]+E3*nz[:,None]
# ---- the opening
_gd=np.array([math.sin(math.radians(GY)),math.cos(math.radians(GY)),0.]); _gr=np.array([_gd[1],-_gd[0],0.]); GD,GR_=_gd@MT[:,:3],_gr@MT[:,:3]; G0=back(MT,GP)   # direction of the gallery (into the siding), its right side, the middle of its floor
def doorway(off=0.):
    """outline of the opening across the gallery: (to the right, up), from the right foot over the arch to the left foot"""
    r=GW/2+off; h=GH-GW/2*.92; t=np.linspace(0,np.pi,25); return np.concatenate([[(r,0.)],np.stack([r*np.cos(t),h+(GW/2*.92+off)*np.sin(t)],1),[(-r,0.)]])
def in_door(P,off=0.):
    """negative inside of the passage (metres), for points of the frame MT"""
    q=P-G0; x=np.abs(q@GR_); z=q[:,2]; r=GW/2+off; h=GH-GW/2*.92; ry=GW/2*.92+off; return np.where(z<h,np.maximum(x-r,-z-off),(np.hypot(x/r,(z-h)/ry)-1)*r)
def to_wall(q,n):
    """from the points q (frame MT) along the gallery to the plane n metres beside the siding"""
    Q=times(MT,q); u,m,_=metre(Q,SIDE); d=_gd@SIDE.right(336.6); return q+GD*((n-m)/d)[:,None]
def lining():
    """walls and arch with niches and opening cut out. Gives v,f,L (a tone cr cav wet),uv"""
    ties=([1.23,2.43,3.63,TT-1.23,TT-2.43,TT-3.63],1.4167); v,f,L,U=boards(shell,A0-.01,A1,0.,TT,301,(.10,.155),4.25,.17,ties); A=np.c_[L,U]
    Q=times(MT,v); u,n,_=metre(Q,SIDE); z=v[:,2]-F(u)[:,2]; left=n<-2.0
    for m in LEV: r,a=fr(m); p=v-F(m,-W_,0.); x=p@a; g=np.where((p@r<.5)&(np.abs(x)<1.5),np.maximum(np.abs(x)-NW/2-EDGE,p[:,2]-NT-EDGE),9.); g=np.where(p[:,2]<-.60,9.,g); v,f,A,_=cut(v,f,A,g)          # the niches stand plumb
    Q=times(MT,v); u,n,_=metre(Q,SIDE); left=n<-2.0
    g=np.where(left,in_door(v,.0),9.); v,f,A,_=cut(v,f,A,g); return v,f,dirt(v,A[:,:5]),A[:,5:]
def dirt(v,L,more=0.):
    """what eighty years do: mud above the floor, soot, water that runs from cracks, the line up to which the water has stood"""
    L=L.copy(); Q=times(MT,v); u=np.interp(v[:,1],SIDE_Y[1],SIDE_Y[0]); h=v[:,2]-np.interp(u,*SIDE_Z); b=fbm(v[:,0],v[:,1],v[:,2],scale=1.3,oct=4,seed=311); wl=269.93+.02*fbm(v[:,0],v[:,1],0.,scale=.5,oct=3,seed=312); low=ss(.02,-.05,Q[:,2]-wl)
    L[:,1]=np.clip(L[:,1]+more+.10+.45*np.clip(b,-.2,1)+.50*(1-ss(-.35,.25,h+.25*b))+.35*low+.30*np.exp(-((Q[:,2]-wl)/.022)**2),0,1); w=.12+1.0*fbm(v[:,0]*.5,v[:,1],v[:,2]*.18,scale=1.15,oct=4,seed=313)+.42*ss(322,335,u)+.35*np.exp(-((u-309.2)/.9)**2)+.4*low; L[:,4]=np.clip(w,0,1); return L
_u=np.linspace(299,346,95); SIDE_Y=(_u,F(_u)[:,1]); SIDE_Z=(_u,F(_u)[:,2])
def merge(parts):
    """(v,f,L,uv) several become one"""
    n=0; R_=[[],[],[],[]]
    for v,f,L,u in parts: R_[0].append(v); R_[1].append(f+n); R_[2].append(L); R_[3].append(u); n+=len(v)
    return tuple(np.concatenate(q) for q in R_)
def pieces():
    """the flat concrete of the niches, the end wall and the passage to the gallery"""
    out=[]
    for i,m in enumerate(LEV):
        r,a=fr(m); O=F(m,-W_,0); w,d=NW/2,ND; f0=-.24; h=NT-f0; o=lambda x,y,z:O+r*x+a*y+E3*z
        out+=[boards(flat(o(-d,-w-.012,f0),a,E3),0,NW+.024,0,h+.012,320+i,sect=9.),boards(flat(o(-.012,-w,f0),-r,E3),0,d,0,h+.012,322+i,sect=9.,step=.12),boards(flat(o(-d-.012,w,f0),r,E3),0,d,0,h+.012,324+i,sect=9.,step=.12),boards(flat(o(-d-.012,-w-.012,NT),a,r),0,NW+.024,0,d,326+i,sect=9.),chamfer([o(0,-w,f0),o(0,-w,NT),o(0,w,NT),o(0,w,f0)],[-a,-a+E3,a+E3,a],-r,EDGE,i)]
    r,a=fr(A1); O=F(A1,-W_-.02,ZB); out.append(boards(flat(O,r,E3),0,2*W_+.04,0,ZR-ZB+.02,330,sect=99.,ties=([1.2,2.4,3.6],1.25))); v,f,L,U=merge(out)
    # the passage: its outline carried from my inner face to the outer one
    p=doorway(); k=len(p); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; q=np.linspace(0,d[-1],64); p=np.stack([np.interp(q,d,p[:,i]) for i in(0,1)],1); C=G0+GR_*p[:,:1]+E3*p[:,1:]; S=[to_wall(C,-W_+.004)]; far=to_wall(C,-OUT); S=np.array([S[0]*(1-t)+far*t for t in np.linspace(0,1,7)]); g=gridf(7,64); V=S.reshape(-1,3); mid=(G0+E3*1.2); no=normals(V,g); g=g if ((mid-V)*no).sum(1).mean()>0 else g[:,::-1]; ln=np.linalg.norm(S-S[:1],axis=2); T_=np.repeat(q[None],7,0); V=V+normals(V,g)*(fbm(V[:,0],V[:,1],V[:,2],scale=.35,oct=4,seed=333)*.010)[:,None]; out=[(v,f,L,U),(V,g,np.stack([.5+0*ln.ravel(),0*ln.ravel(),.0*ln.ravel(),0*ln.ravel(),0*ln.ravel()],1),np.stack([T_.ravel(),ln.ravel()],1))]
    v,f,L,U=merge(out); return v,f,dirt(v,L),U
def closed():
    """a plate of concrete behind the opening, set only as long as there is no gallery"""
    K=Kit(); rr=SIDE.right(336.6)@MT[:,:3]; K.box(to_wall(G0[None],-OUT-.075)[0]+E3*1.12,(2.7,.12,2.7),np.stack([LV,-rr,E3],1)); return K
def frame_door():
    """a raised collar of concrete around the opening, on my side"""
    K=Kit(); p=doorway(); o=doorway(.17); C=lambda q:to_wall(G0+GR_*q[:,:1]+E3*q[:,1:],-W_+0.); r=SIDE.right(336.6)@MT[:,:3]; a,b=C(p),C(o); a[:,2]=np.maximum(a[:,2],G0[2]); b[:,2]=np.maximum(b[:,2],G0[2]); h=.055; S=np.stack([a-r*.03,a+r*(h-.012),a+(b-a)*.07+r*h,b-(b-a)*.07+r*h,b+r*(h-.012),b-r*.03],1); loft(K,S,0,.5,(True,True)); return right_out(K)
def slabs():
    """walkway, covers of the drain, steps to the gallery, floor plates of the niches, store floor on the right. Two kits: concrete, covers"""
    K=Kit(); D=Kit(); g=np.random.default_rng(51)
    def bar(u0,u1,n0,n1,top,th,bev=.012,dz=0.):
        u=(u0+u1)/2; r,a=fr(u); y=np.array(a)*LV[1]+E3*LV[2]; K.box(F(u,(n0+n1)/2,top-th/2+dz),(n1-n0,(u1-u0)/LV[1],th),R3(r,y),bev=bev,m=0)
    x=np.arange(A0-.02,335.2,2.12); x=np.r_[x[x<334.9],335.30]
    for a,b in zip(x[:-1],x[1:]): bar(a+.002,b-.002,-2.275,-1.42,-.20,.50,.012,g.normal(0,.0022))
    for a,b in((335.30,336.62),(336.62,337.95)): bar(a+.002,b-.002,-2.30,-1.42,-.20,.50)
    x=np.arange(337.95,A1+.02,2.183)
    for a,b in zip(x[:-1],x[1:]): bar(a+.002,min(b,A1)-.002,-2.275,-1.42,-.20,.50,.012,g.normal(0,.0022))
    for m in LEV: bar(m-NW/2-.012,m+NW/2+.012,-W_-ND-.012,-2.29,-.205,.30)
    # covers with two slots each
    for i,u in enumerate(np.arange(A0+.02,A1-.3,.5)):
        if any(abs(u+.25-m)<NW/2+.24 for m in LEV) or 334.95<u<338.0: continue
        if i in(57,58,79): continue
        r,a=fr(u+.25); y=a*LV[1]+E3*LV[2]; n=np.cross(r,y); o=F(u+.25,-2.387,-.226)+n*g.normal(0,.0025); plate(D,np.array([(-.104,-.246),(.104,-.246),(.104,.246),(-.104,.246)]),[np.array([(-.052,s-.013),(.052,s-.013),(.052,s+.013),(-.052,s+.013)]) for s in(-.12,.12)],o,r,y,.045,m=0,a=g.random(),h=.5)
    # two steps down from the walkway to the gallery: they fill the passage
    top=F(336.6,0,-.20)[2]; h=top-G0[2]
    for k in range(2):
        z=G0[2]+h*(k+1)/3; w=doorway()[[0,-1]]; d0=.30*(2-k)-.02; Q=np.array([(GW/2+.05,0),(-GW/2-.05,0)]); C=G0+GR_*Q[:,:1]; near=to_wall(C,-W_+.22); far=to_wall(C,-W_+.04)-GD*d0; P=np.concatenate([near,far[::-1]]); P=P[:,:2]; lo=G0[2]-.25; b=.012; c=P.mean(0); S=[np.c_[P,np.full(4,lo)],np.c_[P,np.full(4,z-b)],np.c_[c+(P-c)*(1-b/.6),np.full(4,z)]]; loft(K,np.array(S),0,.4)
    # store floor on the right, where the crates stand
    for a in np.arange(319.9,333.9,2.0): bar(a+.002,a+1.998,1.42,2.52,-.20,.60,.012,g.normal(0,.002))
    return right_out(K),right_out(D)
def gutter():
    """the ditch on the right side and the bottom of the drain: mud, sand and splinters"""
    out=[]; g=np.random.default_rng(52)
    for a,b in((A0-.05,319.95),(333.8,A1)):
        u,n=np.meshgrid(np.arange(a,b+.05,.08),np.linspace(1.28,2.56,18),indexing='ij'); u,n=np.minimum(u.ravel(),b),n.ravel(); z=np.where(n<1.42,-.285,-.285-ss(1.42,1.86,n)*.46)+lumps(u,n,.4,340)*.05+lumps(u,n,.09,341)*.012; P=F(u,n,z); f=gridf(len(u)//18,18); f=f if normals(P,f)[:,2].mean()>0 else f[:,::-1]; out.append((P,f,np.stack([.2+0*u,.05+0*u,.85+0*u,np.clip(.25+ss(322,331,u)*.7+.5*lumps(u,n,.8,342),0,1)],1)))
    u,n=np.meshgrid(np.arange(A0,A1,.12),np.linspace(-2.52,-2.25,5),indexing='ij'); u,n=u.ravel(),n.ravel(); P=F(u,n,-.47+lumps(u,n,.3,343)*.03); f=gridf(len(u)//5,5); f=f if normals(P,f)[:,2].mean()>0 else f[:,::-1]; out.append((P,f,np.stack([.2+0*u,.0*u,.9+0*u,np.clip(.45+ss(318,328,u)*.6,0,1)],1)))
    return join(out)
def crumbs():
    """small stones and flakes of concrete on floor and walkway, most of them in the corners"""
    g=np.random.default_rng(53); n_=1500; u=g.uniform(A0+.1,A1-.2,n_); k=g.random(n_); n=np.where(k<.35,g.uniform(1.5,2.45,n_),np.where(k<.6,-2.26+np.abs(g.normal(0,.10,n_)),np.where(k<.8,-1.44-np.abs(g.normal(0,.09,n_)),g.uniform(-2.4,-1.45,n_)))); right=n>0; store=right&(u>319.9)&(u<333.9); z=np.where(right,np.where(store,-.195,-.285-ss(1.42,1.86,n)*.46+.01),-.193); keep=~((u>335.2)&(u<338.1)&~right); s=np.where(right&~store,g.lognormal(-.1,.35,n_),np.clip(g.lognormal(-1.25,.45,n_),.08,.8)); P=F(u,n,z+.012*s); L=np.stack([g.random(n_)*.8+.1,0*u+.05,g.uniform(.5,1,n_),np.clip(ss(322,331,u)*.7,0,1)],1); return scatter(stone_pool(),P[keep],s[keep],g,L[keep],.5)
def conductor():
    """the stiff conductor under the arch with its insulators, metre 301.2 to 330"""
    K=Kit(); u=np.linspace(301.2,330.,60); P=F(u,0.,4.95); r=SIDE.right(u)@MT[:,:3]; pr=np.array([(-.045,.112),(-.045,.100),(-.010,.090),(-.010,.035),(-.024,.020),(-.014,.004),(.014,.004),(.024,.020),(.010,.035),(.010,.090),(.045,.100),(.045,.112)]); loft(K,P[:,None]+r[:,None]*pr[None,:,:1]+E3*pr[None,:,1:],0,0.); K.tube(P,.0068,8,m=2)
    for m in np.arange(303.6,330,4.35):
        q=F(m,0,4.95); R_,a=fr(m); K.box(q+E3*.105,(.09,.13,.035),R3(R_,a),bev=.006,m=1); K.lathe(q+E3*.12,E3,[(0,.0),(0,.020),(.018,.022),(.026,.058),(.044,.060),(.050,.026),(.060,.026),(.068,.056),(.086,.058),(.092,.026),(.104,.024)],28,m=3); K.cyl(q+E3*.21,q+E3*.352,.016,14,m=1); K.box(q+E3*.334,(.20,.12,.014),R3(R_,a),bev=.003,m=1); [bolt(K,q+E3*.327+R_*s*.07,-E3,.007,.02,1,.013) for s in(-1,1)]
    e=F(330.,0,4.95); R_,a=fr(330.); K.box(e+E3*.10+a*.03,(.07,.10,.08),R3(R_,a),bev=.006,m=1); return right_out(K)
def buffer_stop():
    """two bent rails with a beam of oak across, in front of the end wall. Kits: rail steel and iron, timber"""
    K=Kit(); T=Kit(); R_,a=fr(343.9); O=F(343.95); B0=np.stack([R_,a,E3],1); o=lambda x,y,z:O+R_*x+a*y+E3*z
    for s in(-1,1):
        x=s*.56; c=np.array([(-.62,-.1455),(-.30,-.13),(-.10,-.02),(.0,.18),(.03,.45),(.03,1.18)]); from skin import spl; q=spl(np.c_[c[:,0]*0,c],26)[:,1:]; t=np.gradient(q,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); nn=np.stack([-t[:,1],t[:,0]],1); S=[[o(x+p[0],y+n[0]*p[1],z+n[1]*p[1]) for p in RP] for (y,z),n in zip(q,nn)]; loft(K,np.array(S),0,0.); K.box(o(x,.33,.36),(.10,.80,.012),B0@turn((1,0,0),-62),bev=.002,m=0); K.box(o(x,.50,.02),(.24,.03,.30),B0,bev=.003,m=0)
        for z in(.68,.92): bolt(K,o(x+.055,-.36,z),-a,.012,.025,0,.022); bolt(K,o(x-.055,-.36,z),-a,.012,.025,0,.022)
        K.box(o(x,-.354,.80),(.17,.012,.34),B0,bev=.002,m=0); K.lathe(o(x*.93,-.36,.80),-a,[(0,.07),(.06,.07),(.10,.055),(.12,.055),(.125,.15),(.140,.165),(.155,.16),(.160,.10),(.162,.0005)],40,m=0)
    T.box(o(0,-.20,.80),(2.30,.28,.30),B0,bev=.010,m=0,a=.35); T.box(o(0,.12,-.32),(2.5,.30,.26),B0,bev=.012,m=0,a=.2); [K.box(o(s*1.02,-.20,.80),(.05,.292,.312),B0,bev=.002,m=0) for s in(-1,1)]; return right_out(K),right_out(T)
# ---- letters
from st_siding_letters import stencil
def finer(v,f,h):
    """triangles cut in halves until no edge is longer than h"""
    for _ in range(9):
        e=np.stack([np.linalg.norm(v[f[:,(k+1)%3]]-v[f[:,k]],axis=1) for k in range(3)],1); k=e.argmax(1); bad=e.max(1)>h
        if not bad.any(): break
        q=f[bad]; k=k[bad]; i=np.arange(len(q)); a,b,c=q[i,k],q[i,(k+1)%3],q[i,(k+2)%3]; key=np.sort(np.stack([a,b],1),1); u,iv=np.unique(key,axis=0,return_inverse=True); m=len(v)+iv.ravel(); v=np.concatenate([v,(v[u[:,0]]+v[u[:,1]])/2]); f=np.concatenate([f[~bad],np.stack([a,m,c],1),np.stack([m,b,c],1)])
    return v,f
class Wall:
    """lays flat drawings on the wall as it really is, a millimetre in front of it"""
    def __init__(s,v): s.v=v; Q=times(MT,v); u,n,_=metre(Q,SIDE); s.k={}; [s.k.__setitem__(e,(cKDTree(np.c_[u[m],v[m,2]]),v[m])) for e,m in((-1,n<-2.3),(1,n>2.3))]
    def lay(s,p,side,u0,z0,lift=.0014,h=.05,f=None):
        """p: drawing (metres, x to the right as one reads it), its zero at metre u0, z0 above the rails"""
        p,f=finer(np.asarray(p,float),np.asarray(f),h); u=u0+p[:,0]*(1 if side<0 else -1); P=F(u,side*W_,z0+p[:,1]); t,v=s.k[side]; d,i=t.query(np.c_[u,P[:,2]],k=4); w=1/(d+.004); r=SIDE.right(u)@MT[:,:3]; off=(((v[i]-P[:,None])*r[:,None]).sum(-1)*w).sum(1)/w.sum(1); P=P+r*(off-side*lift)[:,None]; g=normals(P,f); f=f if (g*(-side*r)).sum(1).mean()>0 else f[:,::-1]; return P,f
def rect(w,h,x=0.,y=0.): return np.array([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],float),np.array([(0,1,2),(0,2,3)])
def arrow(l,h,x=0.,y=0.): v=np.array([(0,.34*h),(l-h*.75,.34*h),(l-h*.75,0),(l,h/2),(l-h*.75,h),(l-h*.75,.66*h),(0,.66*h)]); return v+[x,y],np.array([(0,1,5),(0,5,6),(2,3,1),(1,3,5),(3,4,5)])
def stencils(wall):
    """all that is written on the walls: (dark paint, white fields): each (v,f,uv)"""
    Dk,Wt=[],[]
    def put_(kind,p,f,side,u,z,lift=.0014): P,f=wall.lay(p,side,u,z,lift,.05,f); (Dk if kind else Wt).append((P,f,np.zeros((len(P),1)),np.stack([P[:,2],P[:,1]],1)))
    def write(t,cap,side,u,z,mid=True): v,f,w=stencil(t,cap); v=v-[w/2 if mid else 0,0]; put_(1,v,f,side,u,z,.0026)
    def field(w,h,side,u,z): p,f=rect(w,h,-w/2,0); put_(0,p,f,side,u,z,.0013)
    write('SIDING F',.34,1,336.4,1.46); write('1943',.16,1,336.4,1.18); write('SIDING F',.30,-1,328.5,1.52); write('GATE',.17,1,334.6,1.42); v,f=arrow(.62,.17); put_(1,v,f,1,334.05,1.42,.0026); write('GATE',.17,-1,305.6,1.42); v,f=arrow(.62,.17); put_(1,np.c_[-v[:,0],v[:,1]],f[:,::-1],-1,304.95,1.42,.0026)
    for m in(310,320,330,340):
        for s in(-1,1):
            if m==310 and s<0: continue
            field(.46,.24,s,m,1.86); write(str(m),.15,s,m,1.905)
    write('DRAIN',.13,-1,326.75,1.18); v,f=arrow(.46,.13); put_(1,np.c_[-v[:,0],v[:,1]],f[:,::-1],-1,326.35,1.18,.0026); write('TELEPHONE',.075,-1,322.55,1.66); write('NO FIRE  NO OPEN LIGHT',.12,1,325.6,1.75); write('MAX 2 T',.13,1,329.7,1.36); write('GALLERY 7',.15,-1,334.2,1.44); v,f=arrow(.50,.15); put_(1,v,f,-1,334.10,1.20,.0026); write('TOOLS',.09,1,322.35,1.86); write('END 344',.20,1,342.6,1.35)
    return merge(Dk),merge(Wt)
def lever_stand():
    """the iron stand of a big lever, in its own axes: zero at the pivot, x into the room, y downhill, z up; it stands in the niche"""
    K=Kit(); t=np.linspace(math.radians(38),math.radians(142),24); arc=lambda r:np.stack([r*np.cos(t),r*np.sin(t)],1); K_=np.concatenate([arc(.50),arc(.44)[::-1]])
    for s in(-1,1): plate(K,np.array([(-.24,-.42),(.24,-.42),(.10,.05),(.045,.09),(-.045,.09),(-.10,.05)]),[circle(.021,18),np.array([(-.12,-.34),(.12,-.34),(.045,-.09),(-.045,-.09)])],(s*.052,0,0),(0,1.,0),(0,0,1.),.018,m=0,h=.08); plate(K,K_,[],(s*.052,0,0),(0,1.,0),(0,0,1.),.012,m=0,a=.25,h=.05); [K.box((s*.052,y*.115,.24),(.012,.035,.42),turn((1,0,0),-y*20),bev=.002,m=0) for y in(-1,1)]
    K.box((0,0,-.432),(.30,.62,.024),bev=.004,m=0); [bolt(K,(x,y,-.42),(0,0,1),.012,.04,0,.022) for x in(-.11,.11) for y in(-.26,.26)]; [K.cyl((-.052,y,z),(.052,y,z),.011,12,m=0) for y,z in((-.19,-.38),(.19,-.38))]; return right_out(K)
def lever():
    """the lever itself; it turns around x. It leans uphill while the gate is closed. Kits: iron, wood"""
    K=Kit(); W=Kit(); R=turn((1,0,0),24.); p=lambda x,y,z:R@np.array([x,y,z],float); K.lathe((-.040,0,0),(1.,0,0),[(0,.02),(0,.052),(.004,.056),(.076,.056),(.080,.052),(.080,.02)],32,m=0); K.cyl((-.10,0,0),(.10,0,0),.020,20,m=0,a=.3); [K.cyl((s*.082,0,0),(s*.104,0,0),.034,6,m=0) for s in(-1,1)]
    S=[]; prof=lambda w,h:np.array([(-w,-h+.004),(-w+.004,-h),(w-.004,-h),(w,-h+.004),(w,h-.004),(w-.004,h),(-w+.004,h),(-w,h-.004)])
    for z in np.linspace(.03,.98,8): w,h=.013,.034-.013*z; S.append([p(a,b,z) for a,b in prof(w,h)])
    loft(K,np.array(S),0,.18); K.tube([p(0,0,.97),p(0,0,1.0),p(0,0,1.06)],[.013,.0155,.0155],16,m=0,a=.9); W.lathe(p(0,0,1.03),R[:,2],[(0,.016),(.004,.0205),(.05,.0225),(.10,.021),(.15,.0225),(.185,.021),(.192,.012),(.193,.0003)],24,m=0,a=.7)
    K.tube([p(.0,.042,.99),p(0,.052,1.02),p(0,.060,1.10),p(0,.052,1.18)],.0065,10,m=0,a=.8); K.cyl(p(0,.036,.99),p(0,.030,.52),.005,10,m=0,a=.3); K.box(p(0,.030,.49),(.030,.030,.07),R,bev=.003,m=0,a=.5); [K.box(p(0,.030,z),(.030,.022,.018),R,bev=.002,m=0) for z in(.60,.90)]
    # the short arm with the weight, bent back
    q=[np.array([0,0,0.]),np.array([0,.14,-.02]),np.array([0,.30,.03]),np.array([0,.40,.06])]; K.tube(q,[.030,.026,.024,.022],14,m=0); c=np.array([0,.34,.045]); K.lathe(c-[.045,0,0],(1.,0,0),[(0,.0005),(0,.118),(.008,.128),(.082,.128),(.090,.118),(.090,.0005)],48,m=0); return right_out(K),right_out(W)
def valve():
    """pipe with a gate valve, own axes: zero at the middle of the hand wheel, x into the room, z up. It comes out of the wall and disappears in the floor"""
    K=Kit(); fl=lambda z,r=.150,t=.024:(K.lathe((0,0,z-t),(0,0,1.),[(0,.08),(0,r-.003),(.003,r),(t-.003,r),(t,r-.003),(t,.08)],48,m=0),[bolt(K,(.122*math.cos(q),.122*math.sin(q),z-t if r>.14 else z),(0,0,-1.),.008,.024,0,.0145) for q in np.arange(8)*np.pi/4+.39])
    K.cyl((0,0,-1.4),(0,0,-.50),.084,48,m=0,cap=False); fl(-.50); fl(-.474); K.lathe((0,0,-.474),(0,0,1.),[(0,.084),(.03,.084),(.05,.118),(.09,.132),(.15,.128),(.185,.095),(.20,.092)],48,m=0); K.lathe((0,0,-.274),(0,0,1.),[(0,.09),(0,.125),(.018,.125),(.018,.09)],40,m=0); K.lathe((0,0,-.254),(0,0,1.),[(0,.09),(0,.125),(.018,.125),(.022,.085),(.05,.060),(.075,.045),(.075,.022)],40,m=0); [K.cyl((.105*math.cos(q),.105*math.sin(q),-.285),(.105*math.cos(q),.105*math.sin(q),-.222),.013,6,m=0) for q in np.arange(6)*np.pi/3]
    for s in(-1,1): K.tube([(s*.070,0,-.232),(s*.074,0,-.17),(s*.060,0,-.10),(s*.028,0,-.055)],[.014,.013,.013,.013],12,m=0)
    K.lathe((0,0,-.066),(0,0,1.),[(0,.018),(0,.036),(.028,.036),(.028,.018)],28,m=0); K.cyl((0,0,-.185),(0,0,.075),.0145,18,m=0,a=.55)
    K.tube([(-.10,0,-.385),(-.16,0,-.385),(-.36,0,-.385)],.084,40,m=0,cap=False); K.lathe((-.155,0,-.385),(1.,0,0),[(0,.08),(0,.150),(.024,.150),(.024,.08)],44,m=0); K.lathe((-.181,0,-.385),(1.,0,0),[(0,.08),(0,.150),(.024,.150),(.024,.08)],44,m=0); [bolt(K,(-.131,.122*math.cos(q),-.385+.122*math.sin(q)),(1.,0,0),.008,.02,0,.0145) for q in np.arange(8)*np.pi/4+.39]; K.lathe((-.285,0,-.385),(1.,0,0),[(0,.08),(0,.17),(.010,.17),(.012,.09)],44,m=0); return right_out(K)
def hand_wheel():
    """the wheel of the valve, turns around z"""
    K=Kit(); r=.235; t=np.arange(72)*2*np.pi/72; K.tube(np.stack([r*np.cos(t),r*np.sin(t),0*t],1),.0165+.0015*np.cos(t*18),14,m=0,close=True,a=.62)
    for k in range(5): q=k*2*np.pi/5+.2; d=np.array([math.cos(q),math.sin(q),0]); s=np.array([-d[1],d[0],0]); K.tube([d*.03+E3*-.018,d*.10+s*.012+E3*-.016,d*.17+s*.012+E3*-.006,d*.228],[.013,.011,.010,.011],12,m=0,a=.3)
    K.lathe((0,0,-.036),(0,0,1.),[(0,.0148),(0,.038),(.003,.040),(.036,.038),(.040,.030),(.040,.0148)],32,m=0); K.cyl((0,0,.004),(0,0,.022),.024,6,m=0); return right_out(K)
# ---- light
LAMPS=[(303.4,1),(309.1,0),(315.9,0),(321.4,1),(327.6,0),(333.2,1),(339.6,0)]; LZ=2.62    # metre, does it burn; height
def lamp(on):
    """a bulkhead lamp in its cage, own axes: x into the room, zero at the wall. Kits: iron, glass, bulb"""
    K=Kit(); GL=Kit(); BU=Kit(); K.lathe((0,0,0),(1.,0,0),[(0,.0005),(0,.098),(.004,.104),(.040,.104),(.046,.100),(.050,.092),(.050,.080)],56,m=0); GL.lathe((.048,0,0),(1.,0,0),[(0,.079),(.030,.078),(.070,.070),(.100,.050),(.116,.026),(.121,.0005)],48,m=0)
    for k in range(6): q=k*np.pi/3; d=np.array([0,math.cos(q),math.sin(q)]); K.tube([d*.092+[.046,0,0],d*.093+[.09,0,0],d*.082+[.135,0,0],d*.045+[.172,0,0],d*.012+[.182,0,0]],.0032,8,m=0)
    t=np.arange(48)*2*np.pi/48
    for x,r in((.088,.0935),(.140,.080)): K.tube(np.stack([0*t+x,r*np.cos(t),r*np.sin(t)],1),.0030,8,m=0,close=True)
    K.lathe((.178,0,0),(1.,0,0),[(0,.0003),(0,.014),(.004,.015),(.009,.010),(.010,.0003)],20,m=0); [K.box((.018,y,z),(.036,.03,.03),bev=.004,m=0) for y,z in((.115,0),(-.115,0))]; [K.cyl((.036,y,0),(.043,y,0),.0085,6,m=0) for y in(-.115,.115)]; K.lathe((.02,0,.098),(0,0,1.),[(0,.016),(.02,.016),(.022,.019),(.04,.019),(.042,.0125)],20,m=0); K.cyl((.050,0,0),(.066,0,0),.018,20,m=0); BU.lathe((.064,0,0),(1.,0,0),[(0,.013),(.012,.014),(.026,.024),(.042,.0285),(.056,.026),(.066,.014),(.070,.0004)],28,m=0); return right_out(K),right_out(GL),right_out(BU)
def pipes():
    """conduit of the lamps on the left wall with its clips and boxes, the pulleys and wires of the two levers"""
    K=Kit(); up=LZ+.30
    def line_(u0,u1,n,z,r,m=0): u=np.linspace(u0,u1,max(int((u1-u0)/.8),2)+1); K.tube(F(u,n,z),r,12,m=m)
    x=[A0+.02]+[q for q,_ in LAMPS]+[343.9]; line_(x[0],x[-1],-W_+.026,up,.0125)
    for q,_ in LAMPS:
        r,a=fr(q); B0=np.stack([r,a,E3],1); c=F(q,-W_+.032,up); K.box(c,(.055,.11,.11),B0,bev=.005,m=0); K.box(c+r*.029,(.005,.098,.098),B0,bev=.002,m=0); [K.cyl(c+r*.030+a*s*.038+E3*w*.038,c+r*.0355+a*s*.038+E3*w*.038,.005,8,m=0) for s in(-1,1) for w in(-1,1)]; K.cyl(c-E3*.05,F(q,-W_+.026,LZ+.13),.0125,12,m=0)
    for u in np.arange(A0+.6,343.8,1.15):
        if min(abs(u-q) for q,_ in LAMPS)<.15: continue
        r,a=fr(u); c=F(u,-W_+.008,up); K.box(c,(.018,.020,.066),np.stack([r,a,E3],1),bev=.002,m=0); K.cyl(c+r*.006+E3*.024,c+r*.014+E3*.024,.005,6,m=0)
    for i,z in enumerate((2.28,2.36)):                                                 # the wires: A ends at the first niche, B at the second
        m=LEV[i]; e=m-NW/2-.10; u=np.linspace(A0-.05,e,max(int((e-A0)/1.2),2)+1); K.tube(F(u,-W_+.055,z-.006*np.sin((u-A0)*2.6)**2),.0042,8,m=0,a=.3); p=F(e,-W_+.055,z); r,a=fr(e); K.lathe(p-E3*.05-r*.012,r,[(0,.012),(0,.052),(.004,.055),(.009,.046),(.015,.046),(.020,.055),(.024,.052),(.024,.012)],32,m=0,a=.3); K.cyl(p-E3*.05-r*.055,p-E3*.05+r*.025,.010,12,m=0); K.cyl(p+a*.046-E3*.05,F(e+.046,-W_+.055,NT+.02),.0042,8,m=0,a=.3); K.cyl(F(e+.046,-W_+.055,NT+.02),F(e+.13,-W_-.02,1.55),.0042,8,m=0,a=.3)
        for q in np.arange(A0+1.3,e-.4,2.6): r,a=fr(q); c=F(q,-W_+.03,z-.022); K.box(c,(.06,.03,.008),np.stack([r,a,E3],1),bev=.001,m=0); K.cyl(c+r*.022-a*.013,c+r*.022+a*.013,.013,14,m=0,a=.3)
    return right_out(K)
