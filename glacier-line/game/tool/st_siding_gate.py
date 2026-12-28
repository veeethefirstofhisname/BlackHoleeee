"""the gate of 1943: a slab of concrete 5.2 m wide and 5.4 m high that hangs on a beam and slides 5.4 m into a pocket in the rock, the chamber behind it, and its machine: a weight pulls it open, two dogs hold it, a winch closes it.
Frame MG: x to the right, y into the mountain, z up; zero = top of the rails at metre 300. The rails fall by 6.5 cm per metre"""
from st_siding_base import *
from geo import Kit
import st_siding_rock as RO
from st_siding_track import right_out,loft,bolt
WAY=5.40; TIME=12.                                                                     # how far and how long the gate slides
X0,X1,Y0,Y1,ZB,ZC=-3.75,3.05,.62,2.00,-.30,6.35                                       # chamber: left and right wall, front, back (there the tunnel begins), floor, ceiling
PX,SH=-8.42,4.70                                                                               # end of the pocket
BY,BZ=.78,5.60                                                                         # runway beam: middle and lower edge
CY,CZ,CR=1.30,5.72,.21; PITCH=2*np.pi*CR/22                                            # chain: its plane, height of the shaft, radius and link
E=np.eye(3)
def R3(x,y): x,y=np.asarray(x,float),np.asarray(y,float); return np.stack([x,y,np.cross(x,y)],1)
def turn(axis,deg): a=np.asarray(axis,float); a/=np.linalg.norm(a); t=math.radians(deg); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K
def plate(K,outer,holes,O,X,Y,t,m=0,a=0.,h=.12,bev=.0):
    """a flat piece cut out of a sheet, t thick to both sides of O; one closed body"""
    from skin import cdt,dense; X,Y=np.asarray(X,float),np.asarray(Y,float); N=np.cross(X,Y); O=np.asarray(O,float); f3=lambda p,z:O+p[:,:1]*X+p[:,1:2]*Y+N*z; v,f,_=cdt(outer,holes,h=h); v,f=np.asarray(v,float),np.asarray(f,int); e1,e2=v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]; f=np.where((e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]>0)[:,None],f,f[:,::-1]); n=len(v); V=[f3(v,t/2),f3(v,-t/2)]; Q=[f[:,[0,1,2,2]],f[:,[2,1,0,0]]+n]; n*=2
    for q,s in [(outer,1)]+[(w,-1) for w in holes]:
        p=dense(q,h); k=len(p); ar=((p[:,0]*np.roll(p[:,1],-1)-np.roll(p[:,0],-1)*p[:,1]).sum()); i=np.arange(k); w=np.stack([i,(i+1)%k,k+(i+1)%k,k+i],1); V+=[f3(p,-t/2),f3(p,t/2)]; Q.append((w if (ar>0)==(s>0) else w[:,::-1])+n); n+=2*k
    K.add(np.concatenate(V),np.concatenate(Q),m,a)
def circle(r,n=32,c=(0,0),a0=0.): t=np.arange(n)*2*np.pi/n+a0; return np.stack([c[0]+r*np.cos(t),c[1]+r*np.sin(t)],1)
def gear(K,c,ax,r,w,z,m=0,bore=.03,hub=.06,spokes=6,hw=None,rim=None,a_teeth=.8,phase=0.):
    """a cast gear: teeth cut, ring, spokes, hub"""
    c,ax=np.asarray(c,float),np.asarray(ax,float); u=np.cross(ax,[0,0,1.] if abs(ax[2])<.9 else [1.,0,0]); u/=np.linalg.norm(u); v=np.cross(ax,u); mod=2*r/z; p=2*np.pi/z; A,R_=[],[]
    for k in range(z): A+=[k*p-p*.30,k*p-p*.15,k*p+p*.15,k*p+p*.30]; R_+=[r-1.2*mod,r+mod,r+mod,r-1.2*mod]
    A=np.array(A)+phase; R_=np.array(R_); n=len(A); ri=rim or r-1.2*mod-max(.022,1.6*mod); D=np.cos(A)[:,None]*u+np.sin(A)[:,None]*v; i=np.arange(n); j=(i+1)%n; V=np.concatenate([c+D*R_[:,None]-ax*w/2,c+D*R_[:,None]+ax*w/2,c+D*ri-ax*w/2,c+D*ri+ax*w/2]); al=np.r_[np.where(R_>r,a_teeth,a_teeth*.3)]; K.add(V,np.concatenate([np.stack([i,j,n+j,n+i],1),np.stack([n+i,n+j,3*n+j,3*n+i],1),np.stack([2*n+i,2*n+j,j,i],1),np.stack([3*n+i,3*n+j,2*n+j,2*n+i],1)]),m,np.r_[al,al,al*0,al*0])
    hw=hw or w*1.35; K.lathe(c-ax*hw/2,ax,[(0,bore),(0,hub*.94),(.004,hub),(hw-.004,hub),(hw,hub*.94),(hw,bore)],28,m=m)
    if spokes:
        for k in range(spokes): t=k*2*np.pi/spokes+phase; d=math.cos(t)*u+math.sin(t)*v; s=np.cross(ax,d); L=ri-hub+.012; mid=c+d*(hub+ri)/2; K.box(mid,(L,.034+.012*(r>.3),w*.42),R3(d,s),bev=.004,m=m)
    else: K.lathe(c-ax*w*.22,ax,[(0,hub*.9),(0,ri+.004),(w*.44,ri+.004),(w*.44,hub*.9)],40,m=m)
def shaft(K,p,q,r,m=0,a=.35): K.cyl(p,q,r,24,m=m,a=a)
def links(K,A,d,n,side,m=0,a=.25,p=PITCH,plate_=True):
    """a chain of flat links and pins from A along d; side: direction of the pins"""
    A,d,s=np.asarray(A,float),np.asarray(d,float),np.asarray(side,float); w=np.cross(s,d); t=np.linspace(-np.pi/2,np.pi/2,5); ov=np.r_[np.stack([p/2+.017*np.cos(t),.017*np.sin(t)],1),np.stack([-p/2-.017*np.cos(t),-.017*np.sin(t)],1)]; k=len(ov); i=np.arange(k); j=(i+1)%k; fan=np.stack([0*i[1:-1],i[1:-1],i[2:],i[2:]],1); q=np.concatenate([np.stack([i,j,k+j,k+i],1),fan[:,[0,2,1,1]],fan+k])
    for c in range(n):
        o=A+d*(p*(c+.5))
        for y in ((-.012,.012) if c%2 else (-.0175,.0175)): V=np.concatenate([o+d*ov[:,:1]+w*ov[:,1:]+s*(y-.0022),o+d*ov[:,:1]+w*ov[:,1:]+s*(y+.0022)]); K.add(V,q,m,a)
        K.cyl(A+d*p*c-s*.024,A+d*p*c+s*.024,.0075,8,m=m,a=a)
def wheel_teeth(K,c,ax,r,z,w,m=0,a=.5):
    """sprocket: a disc with rounded gaps for the pins"""
    ax=np.asarray(ax,float); u=np.cross(ax,[0,0,1.]); u/=np.linalg.norm(u); v=np.cross(ax,u); n=z*8; t=np.arange(n)*2*np.pi/n; q=(t*z/(2*np.pi))%1; R_=r+np.where(np.abs(q-.5)<.36,.012*np.maximum(np.cos((q-.5)/.36*np.pi/2),0)**.6,-.008*np.cos(np.minimum(np.minimum(q,1-q)/.14,1)*np.pi/2)); plate(K,np.stack([R_*np.cos(t),R_*np.sin(t)],1),[circle(r*.80,40)[::-1]] if False else [],c,u,v,w,m=m,a=a,h=.05)
def ibeam(K,A,B_,h,b,tw,tf,m=0,up=(0,0,1.),riv=.15):
    """a beam of plates and angles with rivets, along A-B; A,B in the middle of its height"""
    A,B_=np.asarray(A,float),np.asarray(B_,float); d=B_-A; L=np.linalg.norm(d); d/=L; up=np.asarray(up,float); s=np.cross(d,up); C=(A+B_)/2; R=R3(d,s); z=np.cross(d,s); sg=1. if z@up>0 else -1.
    K.box(C,(L,tw,h),R,bev=.002,m=m)
    for q in(-1,1):
        K.box(C+up*q*(h/2-tf/2),(L,b,tf),R,bev=.002,m=m)
        for e in(-1,1): K.box(C+up*q*(h/2-tf-.006)+s*e*(tw/2+.030),(L,.060,.010),R,bev=.002,m=m); K.box(C+up*q*(h/2-tf-.035)+s*e*(tw/2+.005),(L,.010,.060),R,bev=.002,m=m)
    if riv:
        for x in np.arange(riv/2,L,riv):
            for q in(-1,1):
                for e in(-1,1): rivet(K,A+d*x+up*q*(h/2-tf-.038)+s*e*(tw/2+.010),s*e,.0085,m); rivet(K,A+d*x+up*q*h/2+s*e*(tw/2+.034),up*q,.0085,m)
def rivet(K,p,d,r=.009,m=0): K.lathe(p,d,[(0,r*1.55),(r*.55,r*1.35),(r*.95,r*.8),(r*1.08,.0003)],9,m=m)
def bearing(K,c,ax,r,m=0,foot=None,up=(0,0,1.)):
    """a bearing block: housing in two halves, cap screws, foot plate; foot: distance from the axle to its foot (along -up)"""
    c,ax,up=np.asarray(c,float),np.asarray(ax,float),np.asarray(up,float); s=np.cross(ax,up); foot=foot or r*2.2; K.lathe(c-ax*r*1.3,ax,[(0,r*1.02),(0,r*1.75),(r*.2,r*1.9),(r*2.4,r*1.9),(r*2.6,r*1.75),(r*2.6,r*1.02)],24,m=m); K.box(c-up*foot/2,(r*2.3,r*3.6,foot),R3(ax,s),bev=.004,m=m); K.box(c-up*(foot-.010),(r*2.8,r*6.4,.020),R3(ax,s),bev=.004,m=m); [bolt(K,c-up*foot+s*e*r*2.6,up,r*.28,.045,m,r*.5) for e in(-1,1)]; K.cyl(c+up*r*1.8,c+up*r*2.35,r*.35,8,m=m)
# ---- the slab
def slab_front(): return RO.gate_face()[:3]
def slab_body():
    """sides and back of the slab: beams of concrete around ten panels, steel edges with rivets, hangers. Kits: concrete, iron"""
    C=Kit(); I=Kit(); B0=.55; PB=.365; zs=np.linspace(.03,5.43,120); XR=RO.xr(zs)-.003; rows=[.03,.31,1.78,2.02,3.49,3.73,5.15,5.43]; cols=[-2.6,-2.38,-1.42,-1.18,-.12,.12,1.18,1.42,2.36,2.56]
    # right edge follows the crooked joint, the other three are straight
    g=RO.gate_face()[0]; g=g[np.abs(g[:,0]-RO.xr(g[:,2])+.003)<2e-3]; g=g[np.argsort(g[:,2])]; V=np.stack([np.stack([XR,np.interp(zs,g[:,2],g[:,1]),zs],1),np.stack([XR,0*zs+B0,zs],1)]); C.add(V.reshape(-1,3),[[i,i+1,120+i+1,120+i] for i in range(119)],0)
    C.grid(np.array([[(-2.6,0.,z),(-2.6,B0,z)] for z in(.03,5.43)]),0); C.grid(np.array([[(x,0.,.03),(x,B0,.03)] for x in(-2.6,XR[0])]),0); C.grid(np.array([[(x,0.,5.43),(x,B0,5.43)] for x in(-2.6,XR[-1])]),0,flip=True)
    # back: ribs and panels. The last column ends at the crooked edge
    b=.018
    def quadb(x0,x1,z0,z1,y): C.add([(x0,y,z0),(x1,y,z0),(x1,y,z1),(x0,y,z1)],[[1,0,3,2]],0)
    xc=cols[:-1]+[None]
    for j in range(7):
        z0,z1=rows[j],rows[j+1]; rib=j%2==0
        for i in range(9):
            x0=cols[i]; x1=cols[i+1]; r2=i%2==0
            if i==8:
                n=max(int((z1-z0)/.09),2); zz=np.linspace(z0,z1,n); C.grid(np.stack([np.stack([0*zz+x0,0*zz+B0,zz],1),np.stack([RO.xr(zz)-.003,0*zz+B0,zz],1)],1),0,flip=True); continue
            if rib or r2: quadb(x0+(0 if rib or i==0 else 0),x1,z0,z1,B0); continue
            quadb(x0+.05,x1-.05,z0+.05,z1-.05,PB); o=[(x0,z0),(x1,z0),(x1,z1),(x0,z1)]; q=[(x0+.05,z0+.05),(x1-.05,z0+.05),(x1-.05,z1-.05),(x0+.05,z1-.05)]
            for k in range(4): a,c=o[k],o[(k+1)%4]; d,e=q[(k+1)%4],q[k]; C.add([(a[0],B0,a[1]),(c[0],B0,c[1]),(d[0],PB,d[1]),(e[0],PB,e[1])],[[1,0,3,2]],0)
    # steel edges
    def angle(A,B_,n1,n2,w=.085,t=.009):
        A,B_=np.array(A,float),np.array(B_,float); d=(B_-A); L=np.linalg.norm(d); d/=L; n1,n2=np.array(n1,float),np.array(n2,float); c=(A+B_)/2; I.box(c+n1*t/2-n2*w/2,(L,t,w),R3(d,n1) if np.cross(d,n1)@n2>0 else R3(d,n1),bev=.002,m=0); I.box(c+n2*t/2-n1*w/2,(L,w,t),R3(d,n1),bev=.002,m=0)
        for x in np.arange(.09,L,.24): rivet(I,A+d*x+n1*t-n2*.045,n1,.009); rivet(I,A+d*x+n2*t-n1*.045,n2,.009)
    y,z,x=E[1],E[2],E[0]; angle((-2.6,B0,.03),(-2.6,B0,5.43),y,-x); angle((-2.6,B0,5.43),(2.53,B0,5.43),y,z); angle((-2.6,B0,.03),(2.53,B0,.03),y,-z)
    # three hangers with their yokes under the beam
    for xh in(-2.,0.,2.):
        for dx in(-.13,.13): plate(I,[(0,0),(.012,0),(.40,.62),(.40,.86),(0,.86)] if False else np.array([(0.,-.70),(.03,-.70),(.33,-.10),(.33,.06),(0.,.06)]),[circle(.022,16,(.25,-.02))],(xh+dx,B0+.006,5.37),y,z,.016,m=0,h=.2)
        I.box((xh,B0+.012,5.06),(.44,.020,.74),bev=.003,m=0); [bolt(I,(xh+a,B0+.02,5.06+c),y,.012,.035,0,.021) for a in(-.185,.185) for c in(-.30,-.10,.10,.30)]; I.cyl((xh-.17,B0+.256,5.35),(xh+.17,B0+.256,5.35),.021,20,m=0,a=.4); [I.cyl((xh+s*.17,B0+.256,5.35),(xh+s*.195,B0+.256,5.35),.034,6,m=0) for s in(-1,1)]
        # carriage: two side plates that carry four rollers
        for s in(-1,1): plate(I,np.array([(-.27,.02),(.27,.02),(.27,.19),(.20,.24),(-.20,.24),(-.27,.19)]) if False else np.array([(-.10,-.30),(.10,-.30),(.27,.0),(.27,.20),(.20,.24),(-.20,.24),(-.27,.20),(-.27,.0)]),[circle(.018,14,(q,.14)) for q in(-.16,.16)],(xh,BY+s*.142,5.60),x,z,.012,m=0,h=.12)
        I.box((xh,BY,5.345),(.10,.30,.10),bev=.006,m=0); [I.cyl((xh+q,BY+s*.150,5.74),(xh+q,BY+s*.176,5.74),.028,6,m=0) for q in(-.16,.16) for s in(-1,1)]
    # arm that holds the chain, at the right end
    I.box((2.12,(BY+CY)/2+.08,5.52),(.10,CY-BY+.10,.10),bev=.005,m=0); I.box((2.12,CY,5.72),(.09,.050,.46),bev=.004,m=0); I.cyl((2.12,CY-.05,CZ+CR),(2.12,CY+.05,CZ+CR),.016,16,m=0,a=.4); links(I,(2.12-.0,CY,CZ+CR),(-1,0,0),int((2.12+3.2)/PITCH)+1+int(WAY/PITCH),(0,1.,0),0)
    I.box((-2.606,.46,1.31),(.012,.17,.95),bev=.003,m=0,a=.55); [I.lathe((-2.612,.46+q,1.31+w),(-1.,0,0),[(0,.013),(.002,.012),(.002,.0004)],14,m=0) for q in(-.05,.05) for w in(-.40,-.2,0,.2,.40)]      # what the dogs press against
    orient(C,lambda c,n:np.where(np.abs(n[:,1:2])>.12,np.array([0,1.,0]),np.where(np.abs(n[:,:1])>.5,np.sign(c[:,:1])*np.array([1.,0,0]),np.sign(c[:,2:]-2.73)*np.array([0,0,1.])))); return C,right_out(I)
ROLL=[(xh+q) for xh in(-2.,0.,2.) for q in(-.16,.16)]
def roller():
    """one axle with its two rollers; zero point in the middle of the axle, x along the gate"""
    K=Kit()
    for s in(-1,1): K.lathe((0,s*.030,0),(0,s,0),[(0,.02),(0,.104),(.004,.110),(.052,.110),(.056,.118),(.074,.118),(.078,.112),(.078,.05),(.070,.045),(.070,.02)],48,m=0,a=.8); [K.cyl((.068*math.cos(t),s*.110,.068*math.sin(t)),(.068*math.cos(t),s*.1085,.068*math.sin(t)),.014,12,m=0,a=0.) for t in np.arange(5)*2*np.pi/5]
    K.cyl((0,-.165,0),(0,.165,0),.018,16,m=0,a=.4); return K
def beam():
    """runway beam with its hangers, from the pocket to the right wall"""
    K=Kit(); ibeam(K,(PX+.05,BY,BZ+.21),(X1+.02,BY,BZ+.21),.42,.20,.014,.022,0)
    for x in(-7.4,-5.6,-3.9,-1.0,1.0,2.75): K.box((x,BY,6.36),(.30,.26,.64),bev=.006,m=0); K.box((x,BY,6.035),(.36,.32,.022),bev=.003,m=0); [bolt(K,(x+a,BY+b,6.046),(0,0,1),.012,.035,0,.02) for a in(-.13,.13) for b in(-.12,.12)]
    K.box((2.93,BY,5.70),(.05,.30,.20),bev=.004,m=0)
    # angles of steel on the edges of the pier, where the gate passes, and along its top
    for ys,s,top in((.64,-1,SH+.005),(.96,1,ZC)):
        z0=-.36; m_,l=(z0+top)/2,top-z0; K.box((-3.0195,ys-s*.0275,m_),(.013,.071,l),bev=.0015,m=0,a=.35); K.box((-3.0525,ys+s*.0015,m_),(.079,.013,l),bev=.0015,m=0,a=.35)
        for z in np.arange(z0+.28,top-.1,.62): K.lathe((-3.013,ys-s*.036,z),(1.,0,0),[(0,.013),(.003,.012),(.0045,.006),(.0045,.0004)],12,m=0)
    K.box((-3.0195,.80,SH-.030),(.013,.32,.071),bev=.0015,m=0,a=.35); K.box((-3.055,.80,SH+.0015),(.085,.32,.013),bev=.0015,m=0,a=.35)
    return right_out(K)
def weight():
    """the counterweight: plates of cast iron on two rods, its chain going up"""
    K=Kit(); g=np.random.default_rng(41); w,d=.34,.54; z=0.
    for i in range(9): h=.092; o=g.normal(0,.0025,2); K.box((o[0],o[1],z+h/2),(w,d,h-.004),bev=.007,m=0); K.box((o[0],o[1],z+h/2),(w-.02,d-.02,h),m=0); z+=h
    K.box((0,0,-.012),(w+.05,.16,.024),bev=.004,m=0); K.box((0,0,z+.014),(w+.05,.16,.028),bev=.004,m=0); [K.cyl((s*.0,q,-.06),(s*.0,q,z+.10),.014,14,m=0) for s in(1,) for q in(-.19,.19)]; [K.cyl((0,q,z+.028),(0,q,z+.054),.028,6,m=0) for q in(-.19,.19)]; [K.cyl((0,q,-.052),(0,q,-.024),.028,6,m=0) for q in(-.19,.19)]
    K.box((0,0,z+.10),(.05,.44,.05),bev=.004,m=0); K.box((0,0,z+.17),(.035,.10,.12),bev=.006,m=0); K.cyl((0,-.05,z+.20),(0,.05,z+.20),.014,14,m=0); links(K,(0,0,z+.20),(0,0,1.),int((WAY+.25)/PITCH)+3,(0,1.,0),0)
    for q in(-1,1):
        for zz in(.08,z-.08): K.box((0,q*(d/2+.02),zz),(.09,.05,.08),bev=.004,m=0,a=.4)
    return right_out(K)
WX,WZ=-3.2-CR,4.92                                                                     # the weight while the gate is closed: its middle and its foot
def guides():
    """two channels that lead the weight, the pit under it, the shaft high under the ceiling with its bearings, the housing of the chain wheel"""
    K=Kit()
    for s in(-1,1):
        y=CY+s*.345; K.box((WX,y+s*.012,2.95),(.12,.010,6.5),bev=.002,m=0); [K.box((WX+q*.055,y-s*.015,2.95),(.010,.05,6.5),bev=.002,m=0) for q in(-1,1)]
        for z in(.2,1.7,3.2,4.7,6.0): K.box((WX-.11,y+s*.012,z),(.12,.09,.012),bev=.002,m=0); K.box(((X0+WX-.10)/2,y+s*.012,z),(abs(X0-WX+.10)+.02,.06,.010),bev=.002,m=0); bolt(K,(X0+.004,y+s*.012+.02,z+.02),(1,0,0),.008,.02,0,.015)
    for x in(-2.95,-.92,1.15,2.00): K.box((x,CY,(ZC+CZ+.10)/2),(.05,.10,ZC-CZ-.06),bev=.004,m=0); K.box((x,CY,ZC-.010),(.18,.30,.020),bev=.003,m=0); [bolt(K,(x+a,CY+b,ZC-.02),(0,0,-1),.010,.03,0,.018) for a in(-.06,.06) for b in(-.11,.11)]; bearing(K,(x,CY,CZ),(1.,0,0),.030,0,.115,(0,0,-1.))
    # a guard of sheet iron over the lower half of the chain wheel
    t=np.linspace(np.pi*.98,np.pi*1.72,18); out=np.stack([(CR+.075)*np.cos(t),(CR+.075)*np.sin(t)],1); [K.box((-3.2+p[0],CY,CZ+p[1]),(.055,.11,.003),R3((-math.sin(a),0,math.cos(a)),(0,1,0)),m=0) for p,a in zip(out,t)]
    # a box of sheet iron in which the end of the chain runs into the wall
    K.box((-3.60,CY,CZ+CR+.085),(.32,.15,.004),bev=.001,m=0); [K.box((-3.60,CY+s*.075,CZ+CR+.005),(.32,.004,.16),bev=.001,m=0) for s in(-1,1)]; K.box((-3.60,CY,CZ+CR-.075),(.32,.15,.004),bev=.001,m=0); [rivet(K,(-3.60+dx,CY+s*.077,CZ+CR+dz),(0,s,0),.005) for dx in(-.13,-.045,.045,.13) for dz in(-.055,.065) for s in(-1,1)]; [K.box((-3.742,CY+s*.095,CZ+CR+.005),(.006,.05,.14),bev=.001,m=0) for s in(-1,1)]
    return right_out(K)
def line_shaft():
    """what turns on the long shaft: chain wheel, bevel wheel. Zero point: on the axis at x = 0"""
    K=Kit(); shaft(K,(-3.42,0,0),(2.32,0,0),.030,0,.30); wheel_teeth(K,(-3.2,0,0),(1.,0,0),CR,22,.020,0); K.lathe((-3.26,0,0),(1.,0,0),[(0,.03),(0,.062),(.12,.062),(.12,.03)],28,m=0); [K.box((-3.2,math.cos(t)*.13,math.sin(t)*.13),(.010,.05,.05),turn((1,0,0),math.degrees(t)),m=0) for t in np.arange(6)*np.pi/3]
    bevel(K,(UX-.17,0,0),(1.,0,0),.17,28); [K.lathe((x,0,0),(1.,0,0),[(0,.03),(0,.052),(.034,.052),(.034,.03)],20,m=0) for x in(-3.02,-.99,1.08,1.93)]; return right_out(K)
def bevel(K,c,ax,r,z,m=0):
    """a cone wheel whose teeth look along ax; its large end lies r behind the point where the axes meet"""
    c,ax=np.asarray(c,float),np.asarray(ax,float); u=np.cross(ax,[0,0,1.] if abs(ax[2])<.9 else [1.,0,0]); u/=np.linalg.norm(u); v=np.cross(ax,u); p=2*np.pi/z; A=np.concatenate([[k*p-p*.29,k*p-p*.13,k*p+p*.13,k*p+p*.29] for k in range(z)]); h=np.tile([0,1.,1.,0],z); D=np.cos(A)[:,None]*u+np.sin(A)[:,None]*v; mod=2*r/z; n=len(A); i=np.arange(n); j=(i+1)%n; q=.68; big=lambda e:c+D*((r+mod*(h*2-1.1)*.7)*e)[:,None]+ax*((r*(1-e)-mod*(h*2-1.1)*.0)-0)[:,None] if np.ndim(e) else c+D*(r+mod*(h*2-1.1)*.7)[:,None]*e+ax*(r*(1-e)); V=np.concatenate([big(1.),big(q),c+D*r*.62-ax*.030,c+D*.045-ax*.030,c+D*.045+ax*r*.42]); K.add(V,np.concatenate([np.stack([a*n+i,a*n+j,b*n+j,b*n+i],1) for a,b in((0,1),(2,0),(3,2),(1,4))]),m,np.r_[h*.7,h*.7,h*0,h*0,h*0]); K.lathe(c-ax*.075,ax,[(0,.03),(0,.055),(.10,.055)],24,m=m)
UX=2.45; VZ=1.52                                                                    # the standing shaft: its x, height of its lower bevel wheel
def standing_shaft():
    """turns around z; zero point: where the axes of the upper bevel wheels meet"""
    K=Kit(); K.cyl((0,0,-.02),(0,0,-(CZ-VZ)+.02),.026,24,m=0,a=.3); bevel(K,(0,0,-.17),(0,0,1.),.17,28); bevel(K,(0,0,-(CZ-VZ)+.12),(0,0,-1.),.12,22); [K.lathe((0,0,z),(0,0,1.),[(0,.026),(0,.05),(.035,.05),(.035,.026)],20,m=0) for z in(-1.10,-2.62)]; return right_out(K)
GX,GZ=2.80,.98; GR,PR=.42,.084                                                          # the winch: its big wheel and its pinion
MUL=GR/PR; FAN=3.
def winch():
    """the frame of the winch at the right wall: two cast shields on a foot of concrete, bearings, brake, name plate"""
    K=Kit(); C=Kit(); C.box((2.76,CY,-.10),(.62,1.16,.46),bev=.02,m=0)
    A=[(-.50,-.86),(-.34,-.86),(-.24,-.42),(.24,-.42),(.34,-.86),(.50,-.86),(.40,-.10),(.34,.36),(.17,.62),(-.17,.62),(-.34,.36),(-.40,-.10)]
    for x in(2.60,2.98): plate(K,np.array(A),[circle(.034,20),np.array([(-.17,-.32),(.17,-.32),(.22,-.10),(.10,-.075),(-.10,-.075),(-.22,-.10)]),np.array([(-.22,.12),(.22,.12),(.20,.34),(.10,.47),(-.10,.47),(-.20,.34)])],(x,CY,GZ),(0,1.,0),(0,0,1.),.026,m=0,h=.09); [K.box((x,CY+s*.42,GZ-.85),(.09,.20,.024),bev=.004,m=0) for s in(-1,1)]; [bolt(K,(x+q*.025,CY+s*(.42+q*.05),GZ-.84),(0,0,1),.011,.035,0,.02) for s in(-1,1) for q in(-1,1)]; K.lathe((x-.035,CY,GZ),(1.,0,0),[(0,.032),(0,.062),(.07,.062),(.07,.032)],28,m=0)
    for y,z in((-.30,.36),(.30,.36),(-.42,-.5),(.42,-.5)): K.cyl((2.60,CY+y,GZ+z),(2.98,CY+y,GZ+z),.014,14,m=0); [K.cyl((x,CY+y,GZ+z),(x+s*.022,CY+y,GZ+z),.026,6,m=0) for x,s in((2.587,-1),(2.993,1))]
    PY,PZ=CY-(GR+PR)*math.cos(.62),GZ+(GR+PR)*math.sin(.62)
    q=np.array([(-.36,.06),(-.29,.26),(-.27,.44),(-.335,.80),(-.485,.80),(-.50,.22),(-.42,.06)]); w=np.array([PY-CY,PZ-GZ])
    for x in(2.60,2.98): plate(K,q,[circle(.022,16,w),circle(.013,14,w+[0,.42])],(x,CY,GZ),(0,1.,0),(0,0,1.),.030,m=0,h=.09); K.lathe((x-.032,PY,PZ),(1.,0,0),[(0,.021),(0,.042),(.064,.042),(.064,.021)],22,m=0); K.lathe((x-.026,PY,PZ+.42),(1.,0,0),[(0,.012),(0,.028),(.052,.028),(.052,.012)],18,m=0)
    # fan box: open cage
    for t in np.arange(8)*np.pi/4: K.cyl((2.44,PY+.33*math.cos(t),PZ+.42+.33*math.sin(t)),(2.60,PY+.33*math.cos(t),PZ+.42+.33*math.sin(t)),.006,8,m=0)
    from skin import bend
    for x in(2.44,2.60): K.tube([(x,PY+.33*math.cos(t),PZ+.42+.33*math.sin(t)) for t in np.arange(40)*2*np.pi/40],.007,8,m=0,close=True)
    K.box((2.585,CY+.02,GZ+.03),(.006,.17,.09),bev=.002,m=0); return right_out(K),C,(PY,PZ)
def big_wheel():
    """turns around x with the lower bevel wheel; zero point in its middle"""
    K=Kit(); gear(K,(.02,0,0),(1.,0,0),GR,.085,60,0,.03,.075,6); gear(K,(.02,0,0),(1.,0,0),GR,.085,60,0,.03,.075,0) if False else None; shaft(K,(-.26,0,0),(.20,0,0),.030,0,.3); K.lathe((-.262,0,0),(1.,0,0),[(0,.001),(0,.026),(.004,.030)],24,m=0); return right_out(K)
def upper_wheel():
    """the bevel wheel on the shaft above the winch and its small gear that drives the big wheel; around x, zero point on the standing shaft"""
    K=Kit(); bevel(K,(.12,0,0),(-1.,0,0),.12,22); shaft(K,(.07,0,0),(.60,0,0),.022,0,.3); gear(K,(.37,0,0),(1.,0,0),.12,.09,17,0,.022,.05,0); return right_out(K)
def pinion():
    """the quick shaft: pinion, brake wheel, crank with its wooden grip. Around x, zero on the axis at x = 2.80"""
    K=Kit(); W_=Kit(); gear(K,(.02,0,0),(1.,0,0),PR,.10,12,0,.02,.045,0); gear(K,(-.13,0,0),(1.,0,0),.315,.03,60,0,.02,.05,5); shaft(K,(-.42,0,0),(.20,0,0),.020,0,.35); K.lathe((-.33,0,0),(1.,0,0),[(0,.02),(0,.10),(.006,.115),(.040,.115),(.046,.10),(.046,.02)],40,m=0,a=.35); K.box((-.415,0,-.15),(.018,.045,.34),bev=.004,m=0); K.lathe((-.43,0,0),(1.,0,0),[(0,.0005),(0,.030),(.004,.034),(.035,.034)],24,m=0); K.cyl((-.415,0,-.30),(-.56,0,-.30),.010,12,m=0,a=.4); W_.lathe((-.435,0,-.30),(-1.,0,0),[(0,.011),(0,.017),(.02,.021),(.06,.022),(.10,.019),(.115,.014),(.118,.0005)],24,m=0); return right_out(K),right_out(W_)
def fan():
    """four vanes that keep the speed down; around x, zero at x = 2.80"""
    K=Kit(); K.cyl((-.40,0,0),(.20,0,0),.011,14,m=0,a=.4); K.lathe((-.305,0,0),(1.,0,0),[(0,.011),(0,.03),(.05,.03),(.05,.011)],20,m=0); gear(K,(-.13,0,0),(1.,0,0),.105,.034,20,0,.011,.03,0)
    for k in range(4): R=turn((1,0,0),90*k); K.box(R@np.array([-.28,.155,0]),(.010,.25,.020),R,bev=.002,m=0); K.box(R@np.array([-.28,.215,0]),(.11,.15,.0022),R@turn((0,1,0),12),m=0); [rivet(K,R@np.array([-.274,.17+.06*j,0]),R@np.array([1.,0,0]),.005) for j in(0,1)]
    return right_out(K)
DX,DY=-2.95,.80; DOGS=(1.02,1.60)                                                      # hinge of the dogs and their heights
def dog():
    """a dog of forged steel in the shape of an L: it stands in the way of the slab. Zero point: its hinge; it swings out around z"""
    K=Kit(); S=np.array([(-.05,-.05),(.235,-.05),(.262,-.12),(.262,-.375),(.338,-.375),(.338,.022),(.305,.055),(-.02,.055),(-.17,.028),(-.17,-.022)]); plate(K,S,[circle(.020,18),circle(.009,12,(-.145,.003))],(0,0,0),(1.,0,0),(0,1.,0),.052,m=0,a=0.,h=.06); K.lathe((0,0,-.045),(0,0,1.),[(0,.0195),(0,.046),(.09,.046),(.09,.0195)],28,m=0); K.box((.339,-.30,0),(.006,.13,.056),bev=.002,m=0,a=.9); K.cyl((-.145,.003,-.05),(-.145,.003,.05),.009,12,m=0,a=.4); return right_out(K)
def dog_post():
    """the pin on which both dogs turn with its brackets at the pier, the wires from the levers, the guard in front of the pocket"""
    K=Kit(); K.cyl((DX,DY,.70),(DX,DY,1.95),.019,20,m=0,a=.3)
    for z in(.80,1.31,1.86): K.box((DX-.045,DY,z),(.15,.085,.05),bev=.006,m=0); K.lathe((DX,DY,z-.034),(0,0,1.),[(0,.02),(0,.044),(.068,.044),(.068,.02)],24,m=0); K.box((-3.012,DY,z),(.016,.20,.15),bev=.003,m=0); [bolt(K,(-3.004,DY+a,z+b),(1,0,0),.009,.026,0,.017) for a in(-.075,.075) for b in(-.05,.05)]
    for z in DOGS: K.cyl((DX-.145,DY+.003,z+.036),(DX-.145,Y1+.05,z+.036),.0045,8,m=0,a=.3); K.lathe((DX-.145,Y1-.05,z+.036),(0,1.,0),[(0,.008),(0,.020),(.06,.020)],16,m=0)
    X,Y_=(-3.72,-3.16),.985; [K.box((q,Y_,.98),(.045,.045,2.5),bev=.004,m=0) for q in X]; [K.box((sum(X)/2,Y_,z),(X[1]-X[0],.035,.035),bev=.003,m=0) for z in(-.12,1.0,2.18)]; [K.cyl((q,Y_,-.12),(q,Y_,2.18),.008,10,m=0) for q in np.linspace(X[0]+.10,X[1]-.10,5)]; return right_out(K)
# ---- rock and concrete around it
def jambs():
    """behind the edge of the rock wall: the ledge in front of the pocket, the joint on the right, the lintel. Returns concrete kit and the rough pocket (v,f,layers cr tone wet)"""
    C=Kit(); z=np.linspace(-1.0,5.98,210); x=RO.xr(z)+.006; r=RO.wall(x,z)[0]; n=len(z); V=np.concatenate([np.stack([x,r,z],1),np.stack([x,0*z+Y0+.02,z],1)]); C.add(V,[[i,n+i,n+i+1,i+1] for i in range(n-1)],0); orient(C,lambda c,q:np.array([[-1.,0,0]]))
    L=[]
    zz=np.linspace(-1.0,6.0,170); xx=RO.xl(zz); k=len(zz); y0=RO.wall(xx,zz)[0]; f=np.concatenate([[(i,i+1,k+i+1),(i,k+i+1,k+i)] for i in range(k-1)]); lay=lambda n,w:np.stack([np.r_[np.zeros(n//2)+.55,np.ones(n-n//2)],np.zeros(n)+.75,np.zeros(n)+w],1); L.append((np.concatenate([np.stack([xx,y0,zz],1),np.stack([xx,0*zz-.015,zz],1)]),f,lay(2*k,.4)))
    xx=np.linspace(-2.62,2.75,150); zt=RO.zt(xx); y0=RO.wall(xx,zt)[0]; k=len(xx); f=np.concatenate([[(i,k+i+1,i+1),(i,k+i,k+i+1)] for i in range(k-1)]); L.append((np.concatenate([np.stack([xx,y0,zt],1),np.stack([xx,0*xx-.015,zt],1)]),f,lay(2*k,.4)))
    for i,w in enumerate(((1.,0,0),(0,0,-1.))): v,f,A=L[i]; L[i]=(v,f if (normals(v,f)@np.array(w)).mean()>0 else f[:,::-1],A)
    return C,L
def pocket():
    """the slot into which the gate slides: broken rock, never lined. One skin that runs round (front, roof, behind the beam, back, floor), closed at its end; at the mouth it is smooth, so that ledge, pier and lintel join it"""
    C=np.array([(-.015,-.16),(-.015,ZC),(.952,ZC),(.952,SH),(.64,SH),(.64,-.16)]); amp=(.09,.34,.0,.02,.28,.07); st=.07; XM=-3.02; Q,O,Am=[],[],[]; out=[]
    lay=lambda P,k:np.stack([k*.8,.45+0*k,np.clip(.35+fbm(P[:,0],P[:,1],P[:,2],scale=1.6,oct=3,seed=28),0,1)],1)
    for k in range(6): p,q=C[k],C[(k+1)%6]; d=q-p; l=np.linalg.norm(d); n=max(int(l/st),2); t=np.arange(n)/n; Q.append(p+d*t[:,None]); O.append(np.tile([-d[1]/l,d[0]/l],(n,1))); Am.append(np.full(n,amp[k]))
    Q,O,Am=np.concatenate(Q),np.concatenate(O),np.concatenate(Am); w=np.array([.1,.2,.4,.2,.1]); O=sum(np.roll(O,j-2,0)*w[j] for j in range(5)); O/=np.linalg.norm(O,axis=1,keepdims=True); Am=sum(np.roll(Am,j-2)*w[j] for j in range(5)); x=np.linspace(PX,XM,int((XM-PX)/st)); nx,ns=len(x),len(Q)
    P=np.stack([np.repeat(x,ns),np.tile(Q[:,0],nx),np.tile(Q[:,1],nx)],1); d,k=broken(P,11,0.,.8); f=np.repeat(ss(PX,PX+.35,x)*(1-ss(XM-.40,XM-.02,x)),ns); P[:,1:]+=np.tile(O,(nx,1))*(np.clip(d,0,.8)/.8*np.tile(Am,nx)*f)[:,None]
    i=np.arange((nx-1)*ns); r,c=divmod(i,ns); e=(c+1)%ns; F_=np.concatenate([np.stack([r*ns+c,r*ns+e,(r+1)*ns+e],1),np.stack([r*ns+c,(r+1)*ns+e,(r+1)*ns+c],1)]); F_=F_ if (normals(P,F_)*(np.array([-5.7,.31,2.7])-P)).sum(1).mean()>0 else F_[:,::-1]; out.append((P,F_,lay(P,k)))
    def sheet_(P,a,b,N,nu,nv,am,seed,ends=(1,1,1,1)):
        """a rough piece on a grid of places; its bumps go against N and die out at those ends that touch something"""
        d,k=broken(P,seed,0.,.8); q=[ss(0,.12,a),1-ss(.88,1,a),ss(0,.06,b),1-ss(.94,1,b)]; m=np.ones(len(P)); m=np.minimum.reduce([m]+[x_ for x_,on_ in zip(q,ends) if on_]); P=P-np.asarray(N,float)*(np.clip(d,0,.8)/.8*am*m)[:,None]; f=gridf(nu,nv); f=f if (normals(P,f)@np.asarray(N,float)).mean()>0 else f[:,::-1]; out.append((P,f,lay(P,k)))
    ab=lambda nu,nv:[q.ravel() for q in np.meshgrid(np.linspace(0,1,nu),np.linspace(0,1,nv),indexing='ij')]
    a,b=ab(10,94); sheet_(np.stack([0*a+PX,-.015+.655*a,-.16+(ZC+.16)*b],1),a,b,(1.,0,0),10,94,.35,16); a,b=ab(6,15); sheet_(np.stack([0*a+PX,.64+.312*a,SH+(ZC-SH)*b],1),a,b,(1.,0,0),6,15,.15,18)
    a,b=ab(110,6); x_=XM+(2.75-XM)*a; zt=RO.zt(np.maximum(x_,-2.62)); sheet_(np.stack([x_,-.015+0*a,zt+(5.50-zt)*b],1),a,b,(0,1.,0),110,6,.0,20)      # behind the ledge over the gate
    X,Z=np.meshgrid(np.arange(-2.75,.2,.024),np.arange(3.4,5.56,.024),indexing='ij'); m=X.shape; x_,z=X.ravel(),Z.ravel(); v=np.stack([x_,0*x_+RO.CAP,z],1); u,n,h=metre(times(MG,v)); g=np.minimum.reduce([RO.beside(u,n,h)+.05,x_-RO.xl(z)+.02,RO.zt(x_)-z+.02]); f=gridf(*m); f=f if normals(v,f)[:,1].mean()>0 else f[:,::-1]; v,f,L,_=cut(v,f,lay(v,0*x_),g); v[:,1]-=.06*np.clip(fbm(v[:,0],v[:,2],0.,scale=.25,oct=3,seed=7),0,1)*ss(.0,.14,np.interp(RO.beside(*metre(times(MG,v)))-.0,[0,.3],[0,.3])); out.append((v,f,L))      # the roof of the cave comes lower than the corner of the gate: the rock seen from behind
    a,b=ab(9,120); z=-.60+6.12*b; sheet_(np.stack([XM+(RO.xl(z)-XM)*a,-.015+0*a,z],1),a,b,(0,1.,0),9,120,.05,19); a,b=ab(9,16); sheet_(np.stack([XM+.50*a,-.31+1.0*b,-.16+0*a],1),a,b,(0,0,1.),9,16,.05,17)
    return out
def chamber():
    """walls and ceiling of the room behind the gate, cast against boards; they look into the room. Gives points, triangles, layers, texture places"""
    out=[]; x,y,z=E; b=lambda O,X,Y,ls,lt,sd,**k:out.append(boards(flat(O,X,Y),0,ls,0,lt,sd,**k)); zb=ZB-.75; h=ZC-zb
    b((X0,.948,zb),y,z,Y1-.936,h+.012,201,sect=9.); b((X1,Y1+.012,zb),-y,z,Y1+.024,h+.012,202,sect=9.,ties=([1.9,3.3],.9)); b((X0-.02,Y1,ZC),x,-y,X1-X0+.04,Y1+.25,203,sect=9.); b((X1+.012,Y0,zb),-x,z,X1-2.488,h+.012,204,sect=9.); v,f,A,u=out.pop(); v,f,A,_=cut(v,f,np.c_[A,u],np.where(v[:,2]<5.46,v[:,0]-RO.xr(v[:,2])-.006,1.)); out.append((v,f,A[:,:5],A[:,5:])); b((-3.02,.64,zb),y,z,.32,SH-zb,205,sect=9.); b((-3.02,.96,zb),-x,z,X0*-1-3.008,h+.012,206,sect=9.) ; b((X1+.012,.0,5.46),-x,z,X1-X0+.02,ZC-5.448,207,sect=9.)
    # the wall with the arch of the tunnel
    v,f,L,u=boards(flat((X0-.012,Y1,zb),x,z),0,X1-X0+.024,0,h+.012,208,sect=99.,step=.10); p=v@np.array([[1.,0],[0,0],[0,1]]); X,Z=p[:,0],p[:,1]+SLOPE*Y1; g=np.where(Z<3.2,np.abs(X)-2.5,np.hypot(X/2.5,np.maximum(Z-3.2,0)/2.1)*2.3-2.3)+.014; v,f,A,_=cut(v,f,np.c_[L,u],g); f=f if normals(v,f)[:,1].mean()<0 else f[:,::-1]; out.append((v,f,A[:,:5],A[:,5:])); n=0; R_=[[],[],[],[]]
    for v,f,L,u in out: R_[0].append(v); R_[1].append(f+n); R_[2].append(L); R_[3].append(u); n+=len(v)
    # the slanted edge between this wall and the lining of the tunnel
    t=np.linspace(0,np.pi,49); w=np.concatenate([np.c_[np.full(24,1.),np.linspace(-1.1,3.2,25)[:-1],np.zeros(24)],np.c_[np.cos(t),3.2+0*t,np.sin(t)],np.c_[np.full(24,-1.),np.linspace(3.2,-1.1,25)[1:],np.zeros(24)]]); Rg=[np.c_[(2.5+e)*w[:,0],np.full(len(w),yy),w[:,1]+(2.1+e)*w[:,2]-SLOPE*yy] for e,yy in((-.0135,Y1-.001),(-.006,Y1+.012),(.024,Y1+.11))]; v=np.concatenate(Rg); f=gridf(3,len(w)); c=np.array([0,Y1,2.]); f=f if (normals(v,f)*(c-v)).sum(1).mean()>0 else f[:,::-1]; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Rg[0],axis=0),axis=1))]; R_[0].append(v); R_[1].append(f+n); R_[2].append(np.c_[np.full(len(v),.5),np.zeros(len(v)),np.repeat([.0,.0,.7],len(w)),np.zeros(len(v)),np.zeros(len(v))]); R_[3].append(np.c_[np.repeat([0,.015,.12],len(w)),np.tile(d,3)]); n+=len(v)
    v,f,L,u=(np.concatenate(q) for q in R_); L[:,1]=np.clip(.25+.35*fbm(v[:,0],v[:,1],v[:,2],scale=1.1,oct=4,seed=77)+.45*(1-ss(-.3,.5,v[:,2])),0,1); L[:,4]=np.clip(.25+.9*fbm(v[:,0],v[:,1],v[:,2]*.3,scale=1.2,oct=3,seed=78),0,1); return v,f,L,u
def sill():
    """threshold of concrete: the gate closes above it; the rails lie in grooves, a guide rail for the foot of the slab"""
    C=Kit(); I=Kit()
    def bar(x0,x1,y0,y1,top=-.016):
        c=np.array([(x0+x1)/2,(y0+y1)/2]); ln=y1-y0; d=np.array([0,1.,-SLOPE]); d/=np.linalg.norm(d); C.box((c[0],c[1],top-SLOPE*c[1]-.45),(x1-x0,ln,.90),R3((1.,0,0),d),bev=.012,m=0)
    for a,b in((-2.58,-.575),(-.455,.455),(.575,2.64)):
        for y0,y1 in((-.28,.20),(.26,.64)): bar(a,b,y0,y1)
        for y in(.200,.260): I.box(((a+b)/2,y,-.016-SLOPE*y-.03),(b-a-.02,.008,.07),bev=.001,m=0,a=.5)
    for y0,y1 in((.0,.20),(.26,.64)): bar(PX+.12,-2.584,y0,y1)
    for y in(.200,.260): I.box(((PX+.12-2.584)/2,y,-.016-SLOPE*y-.03),(-2.60-PX-.12,.008,.07),bev=.001,m=0,a=.6)
    for s in(-1,1): I.box((s*.450,.18,-.02-SLOPE*.18-.03),(.012,.92,.07),R3((1.,0,0),np.array([0,1,-SLOPE])/math.hypot(1,SLOPE)),bev=.001,m=0,a=.4)
    return right_out(C),right_out(I)
def floor():
    """floor of the chamber beside the track: concrete at the height of the walkway, on the right a foot for the winch; pit under the weight with its frame"""
    C=Kit(); d=np.array([0,1.,-SLOPE]); d/=np.linalg.norm(d); R=R3((1.,0,0),d)
    for x0,x1 in((-3.10,-1.42),(1.42,X1+.05)): y0,y1=.64,Y1+.06; C.box(((x0+x1)/2,(y0+y1)/2,-.20-SLOPE*(y0+y1)/2-.35),(x1-x0,y1-y0,.70),R,bev=.012,m=0)
    for y0,y1 in((.64,.955),(1.66,Y1+.06)): C.box(((X0-3.10)/2-.02,(y0+y1)/2,-.20-SLOPE*(y0+y1)/2-.35),(3.75-3.10+.04,y1-y0,.70),R,bev=.012,m=0)
    C.box((X0+.35,1.30,-1.25),(.80,.80,.10),bev=.0,m=0); C.box((0,1.33,-.62),(2.90,1.45,.50),R,bev=.01,m=0); return right_out(C)
