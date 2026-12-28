"""what stands, lies and hangs in the old boathouse: the boat under the roof, winch, bench with tools, shelves, nets, ropes, oars, telephone, fuse box, tin box, lamps, ladder, loft and spider webs. Imported by st_boathouse.py (only in Blender).
Zero point as for the building; parts one can use have their own zero points: st_boathouse.py says where they sit"""
from st_boathouse_kit import *
from st_boathouse_engine import *
import st_boathouse_pics as PIC
from st_boathouse_shell import nails,slip,TIES,rot3
FUSE=(2.0,4.90,2.40); PHONE=(3.735,1.50,2.20); TIN=(3.60,-2.50,2.215); SHELF_Z=2.2
X,Y,Z=np.eye(3)
def uvs(n): return PIC.uv(n)
# ---- help
def turned(K,R,t,fn):
    """what fn puts into the kit of wood K is turned by R and moved to t"""
    n=len(K.V); fn(K); R=np.asarray(R,float)
    for i in range(n,len(K.V)): K.V[i]=K.V[i]@R.T+np.asarray(t,float)
def rope(K,P,r=.008,m=0,n=6,step=None,strands=3,ends=True,a=None):
    """a laid rope of three strands along the points P"""
    P=np.asarray(P,float); pitch=r*7.2; step=step or pitch/7; P=even(P,step); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; u=unit(np.cross(T[0],[0,0,1.] if abs(T[0][2])<.9 else [1.,0,0])); U=[]
    for d in T: u=unit(u-d*(u@d)); U.append(u)
    U=np.array(U); V_=np.cross(T,U); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    for k in range(strands): q=s/pitch*6.2832+k*6.2832/strands; K.tube(P+(np.cos(q)[:,None]*U+np.sin(q)[:,None]*V_)*r*.50,r*.56,n,m,a); K.mark(cav=.46)
    return K
def hang(a,b,s,n=24):
    """a line that sags by s"""
    a,b=np.asarray(a,float),np.asarray(b,float); t=np.linspace(0,1,n)[:,None]; return a+(b-a)*t-np.array([0,0,1.])*s*4*t*(1-t)
def coil_of_rope(K,o,R=.17,r=.008,k=6,m=0,n=(0,0,1),lay=2,seed=1,**q):
    """a coil: lying on n or hanging (n across)"""
    g=np.random.default_rng(seed); n=unit(n); u=unit(np.cross(n,[0,0,1.] if abs(n[2])<.9 else [1.,0,0])); w=np.cross(n,u); t=np.linspace(0,k*6.2832,k*46); ph=g.uniform(0,6.28,4); rr=R*(1-.05*np.sin(t*.5+ph[0])-.035*np.sin(t*1.37+ph[1]))+g.normal(0,.0,len(t)); h=r*1.9*((t/6.2832)/k*lay)+r*.7*np.sin(t*1.21+ph[2])+r; rope(K,np.asarray(o,float)+(np.cos(t)*rr)[:,None]*u+(np.sin(t)*rr)[:,None]*w+h[:,None]*n,r,m,**q)
def bundle_coil(K,o,L=.42,w=.17,r=.008,k=8,m=0,n=(1,0,0),seed=1,**q):
    """a rope hung up on a nail: long loops that hang down and are tied in the middle. o: the nail, n: away from the wall"""
    g=np.random.default_rng(seed); o=np.asarray(o,float); n=unit(n); s=unit(np.cross(Z,n)); t=np.linspace(0,k*6.2832,k*44); i=np.floor(t/6.2832); jw=g.uniform(.78,1.05,k+1)[i.astype(int)]; jl=g.uniform(.90,1.06,k+1)[i.astype(int)]; dp=g.uniform(.2,2.6,k+1)[i.astype(int)]; c,sn=np.cos(t),np.sin(t); x=w/2*sn*jw*(.35+.65*np.clip((1-c)/1.3,0,1)**.7); z=-(1-c)/2*L*jl; rope(K,o+s*x[:,None]+Z*z[:,None]+n*(dp*r*1.6+r)[:,None],r,m,**q)
    p=o-Z*L*.30; t=np.linspace(0,4*6.2832,120); rope(K,p+s*(np.cos(t)*w*.30)[:,None]+n*(np.sin(t)*.030+.024)[:,None]+Z*(t/6.2832*r*1.9-r*3)[:,None],r,m,**q)
def hook(K,p,n=(1,0,0),l=.06,m=BLACK,r=.0045):
    p=np.asarray(p,float); n=unit(n); K.tube(way([p-n*.02,p+n*l,p+n*l+Z*.03],.018),r,10,m); K.mark(cav=.7)
def tube_box(K,o,size,m,r=.0,seam=None,**q): K.box(np.asarray(o,float)+[0,0,size[2]/2],size,None,r,m,**q)
def tin(c,K,P,o,r,h,mat,label=None,lidm=STEEL,handle=False,open_=False,turn=0.,m=DRUMP,run=None):
    """a tin with a rolled rim, a pressed lid, a wire handle and a paper label (name of a picture)"""
    o=np.asarray(o,float); lath(K,o,Z,[(.002,0),(.002,r-.003),(0,r-.0015),(0,r+.0012),(.004,r+.0012),(.0045,r),(h-.005,r),(h-.0045,r+.0014),(h,r+.0014),(h,r-.002),(h-.006,r-.003)],36,m,.0006,.75)
    if open_: K.lathe(o,Z,[(h-.006,r-.003),(h*.55,r-.003),(h*.55,0)],36,m)
    else: lath(K,o,Z,[(h-.006,r-.0025),(h-.0045,r-.010),(h-.0045,r-.016),(h-.001,r-.018),(h-.001,r-.021),(h-.006,r-.023),(h-.006,0)],36,lidm,.0005,.8)
    if handle:
        t=np.linspace(0,math.pi,17); a=turn; d=np.array([math.cos(a),math.sin(a),0]); f=np.array([-math.sin(a),math.cos(a),0]); K.tube(np.array([o+Z*(h-.022)+d*(r+.003)*math.cos(x)+(f*.92-Z*.38)*(r+.012)*math.sin(x) for x in t]),.0016,6,STEEL); [lath(K,o+Z*(h-.022)+d*s*(r-.0005),d*s,[(0,.0075),(.0025,.006),(.0030,0)],12,STEEL,.0004) for s in(-1,1)]
    if label: cyl_label(c,o,r+.0007,h*.14,h*.80,label,mat,turn)
def cyl_label(c,o,r,z0,z1,label,mat,turn=0.,arc=5.0,k=28):
    """paper round a tin"""
    u0,v0,u1,v1=uvs(label); X_=[];T=[]
    for i in range(k+1):
        a=turn+arc*(i/k-.5)
        for j in range(2): X_.append((o[0]+r*math.cos(a),o[1]+r*math.sin(a),o[2]+(z1 if j else z0))); q=((i/k*arc/1.9)-arc/3.8+.5); T.append((u0+(u1-u0)*min(max(q,.0),1.),v1 if j else v0))
    f=np.array([(2*i,2*i+2,2*i+3,2*i+1) for i in range(k)]); emit(c,'label',np.array(X_),f,[mat],None,np.array(T)[f],crease=180)
def sheet_of(c,name,p,ax,w,h,mat,uv,bend=None,k=(12,9),back=True):
    """a sheet of paper lying or hanging: ax columns = its right, its up, the way it looks; bend(a,b) -> (along right, along up, out) in metres"""
    ax=np.asarray(ax,float); u0,v0,u1,v1=uv; X_=[];T=[]
    for j in range(k[1]):
        for i in range(k[0]): a,b=i/(k[0]-1),j/(k[1]-1); q=np.array([(a-.5)*w,(b-.5)*h,0.])+(np.array(bend(a,b)) if bend else 0); X_.append(np.asarray(p,float)+ax@q); T.append((u0+(u1-u0)*a,v0+(v1-v0)*b))
    f=np.array([(j*k[0]+i,j*k[0]+i+1,(j+1)*k[0]+i+1,(j+1)*k[0]+i) for j in range(k[1]-1) for i in range(k[0]-1)]); v=np.array(X_); T=np.array(T)
    if back: n=len(v); v=np.concatenate([v,v-ax[:,2]*.0003]); f=np.concatenate([f,f[:,::-1]+n]); T=np.concatenate([T,T])
    return emit(c,name,v,f,[mat],None,T[f],crease=180)
def web(c,mat,p,a,b,which,bow=.05,k=7,seed=0):
    """a spider web: from the corner p along a and along b (both with their length)"""
    g=np.random.default_rng(seed); p,a,b=(np.asarray(q,float) for q in(p,a,b)); n=unit(np.cross(a,b)); u0,v0,u1,v1=uvs('web%d'%which); X_=[];T=[]; e=.004
    for j in range(k):
        for i in range(k): s,t=i/(k-1),j/(k-1); X_.append(p+a*s+b*t+n*bow*(4*s*(1-s)*t+.4*math.sin(s*5+t*3+seed))*(1 if s*t>0 else 0)-Z*.06*np.linalg.norm(a)*s*t); T.append((u0+(u1-u0)*(e+s*(1-2*e)),v1-(v1-v0)*(e+t*(1-2*e))))
    f=np.array([(j*k+i,j*k+i+1,(j+1)*k+i+1,(j+1)*k+i) for j in range(k-1) for i in range(k-1)]); emit(c,'web',np.array(X_),f,[mat],None,np.array(T)[f],crease=180)
# ---- the boat under the roof
BL,BB=4.35,1.46; BOAT=(0.,2.18,3.17)
def hull(t):
    """section of the hull at t (0 stern, 1 bow): places along y, half width, height of the keel, height of the edge, fullness"""
    y=BL/2-BL*t; b=BB/2*(1-max(0,(t-.42)/.58)**2.35)*(1-.24*max(0,(.42-t)/.42)**1.8); b=max(b,.016); k=.045*(1-t)**3+.030*max(0,t-.6)**2+.42*max(0,(t-.86)/.14)**2.2; g=.50+.13*(1-min(t/.45,1))**2+.31*max(0,(t-.40)/.60)**2; return y,b,k,g
def skin(t,u,off=0.):
    """point of the skin: u 0 at the keel, 1 at the edge"""
    y,b,k,g=hull(t); full=1.55+1.1*max(0,(t-.55)/.45)-.2*(1-t); a=u*math.pi/2; x=b*math.sin(a)**(.86+.55*max(0,(t-.6)/.4)); z=k+(g-k)*(1-math.cos(a)**(1/ (full*.62)) if a<1.5707 else 1.) ; return np.array([x+off,y,z])
def section(t,n=60):
    P=np.array([skin(t,q) for q in np.linspace(0,1,n)]); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return P,s
def rowing_boat(c,W,M,seat):
    """clinker boat, bow towards the gate. Zero point: below the middle of its keel"""
    K=PK({0:'green_rough_planks',1:'wood_peeling_paint_weathered',2:'weathered_planks',3:'rough_wood'}); T_=np.r_[np.linspace(0,.80,22),np.linspace(.83,1.,9)]; n=8; S=[section(t) for t in T_]
    def at_(i,q):
        P,s=S[i]; return np.array([np.interp(q*s[-1],s,P[:,k]) for k in range(3)])
    for sd in(-1,1):
        for j in range(n):
            q0,q1=j/n,min((j+1)/n+.018,1.); g0=[];g1=[]
            for i in range(len(T_)):
                p,q=at_(i,q0),at_(i,q1); m_=at_(i,(q0+q1)/2); d=unit(q-p); nr=unit(np.cross(Y,d)); nr=nr if nr[0]>0 or nr[2]<0 else -nr; out=np.array([nr[0],0,nr[2]]); out=out if out@np.array([m_[0],0,m_[2]-.5])>0 else -out; th=.011; lift=th*(1-.9*max(0,(T_[i]-.9)/.1)); a,m2,b=p+out*lift,m_+out*lift*.62,q+out*lift*.12; g0.append([a,m2,b]); g1.append([a-out*th,m2-out*th,b-out*th])
            A,B_=np.array(g0),np.array(g1); A[...,0]*=sd; B_[...,0]*=sd; ms=0 if j>=4 else 1; tone=G.random(); K.sheet(np.transpose(A,(1,0,2)),ms,tone,axis=0,cav=np.array([[.78],[.5],[.42]]),flip=sd>0); K.sheet(np.transpose(B_,(1,0,2)),2,tone,axis=0,flip=sd<0); E=np.stack([A[:,0],B_[:,0]],0); K.sheet(E,ms,tone,axis=0,cav=.7,flip=sd<0)
        # rubbing strake, edge, ribs, knees
        for o,w,h,m_ in((.018,.034,.030,3),(-.012,.030,.026,3)):
            R=[]
            for i in range(len(T_)): p=at_(i,1.); y,b,k,g=hull(T_[i]); R.append(p+np.array([o,0,-.012 if o>0 else -.006]))
            R=np.array(R); X0=[]
            for dx,dz in((-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2),(-w/2,-h/2)): X0.append(R+[dx,0,dz])
            X0=np.array(X0); X0[...,0]=np.maximum(X0[...,0],.006)*sd; K.sheet(X0,m_,None,axis=0,cav=.62,flip=sd<0)
        for t in np.linspace(.07,.88,13):
            P=[]
            for q in np.linspace(.03,.97,12): P_,s=section(t,40); p=np.array([np.interp(q*s[-1],s,P_[:,k]) for k in range(3)]); P.append(p)
            P=np.array(P); d=np.gradient(P,axis=0); nr=np.stack([-d[:,2],0*d[:,0],d[:,0]],1); nr/=np.linalg.norm(nr,axis=1,keepdims=True); P=P+nr*.002; X0=np.array([P-Y*.013,P-Y*.013+nr*.013,P+Y*.013+nr*.013,P+Y*.013]); X0[...,0]*=sd; K.sheet(X0,3,None,axis=0,flip=sd>0)
    # keel, stem, stern board
    R=np.array([(0,hull(t)[0],hull(t)[2]) for t in np.r_[np.linspace(0,.86,20),np.linspace(.88,1.,9)]]); R=np.concatenate([R,[(0,-BL/2-.012,.62),(0,-BL/2-.030,.86)]]); d=np.gradient(R,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True); nr=np.stack([0*d[:,0],d[:,2],-d[:,1]],1); nr=np.where((nr[:,2]>0)[:,None]&(np.abs(d[:,1])>.7)[:,None],-nr,nr); nr=np.array([v if v@np.array([0,-.35,-1.])>0 else -v for v in nr]); w=.024; dp=.055; X0=np.array([R-X*w+nr*-.01,R-X*w*.8+nr*dp,R+X*w*.8+nr*dp,R+X*w-nr*.01]); K.sheet(X0,1,None,axis=0,cav=np.array([[.5],[.85],[.85],[.5]]),flip=False)
    P,s=section(0.); n_=24; L_=np.array([(p[0],p[2]) for p in P[np.linspace(0,59,n_).astype(int)]]); y0=BL/2
    for y,fl in((y0+.004,True),(y0-.020,False)): X0=np.array([[(-(p[0]+.012),y,p[1]-.006) for p in L_],[(0,y,p[1]-.006) for p in L_],[(p[0]+.012,y,p[1]-.006) for p in L_]]); K.sheet(np.transpose(X0,(1,0,2)),0 if fl else 2,None,axis=1,cav=.5,flip=not fl,wet=0.)
    X0=np.array([[(s_*(p[0]+.012),y0+.004,p[1]-.006) for p in L_] for s_ in(-1,)]);
    for s_ in(-1,1): X0=np.array([[(s_*(p[0]+.012),y,p[1]-.006) for p in L_] for y in(y0+.004,y0-.020)]); K.sheet(X0,0,None,axis=0,cav=.8,flip=s_<0)
    K.bar((-.55,y0-.008,.625),(.55,y0-.008,.625),.035,.05,Z,3,bev=.006)
    for t,h in((.17,.36),(.44,.33),(.72,.40)):                                       # benches
        P,s=section(t); x=float(np.interp(h,P[:,2],P[:,0]))-.012; K.bar((-x,hull(t)[0],h),(x,hull(t)[0],h),.22,.026,Z,2,bev=.004,cr=.1); [K.bar((s_*x,hull(t)[0]+a,h+.012),(s_*(x-.10),hull(t)[0]+a,h+.02),.03,.05,Z,3) for s_ in(-1,1) for a in(-.06,.06)]
    puk(c,'hull',K,W,crease=35); I=MK(); q=np.array([R[i]+nr[i]*(dp+.0015) for i in range(len(R))]); I.sweep([(-.011,-.0025),(.011,-.0025),(.011,.0025),(-.011,.0025)],[(p,X,n2) for p,n2 in zip(q,nr)],RUST); I.mark(cav=.8)
    [lath(I,(0,hull(t)[0],hull(t)[2]-dp-.004),-Z,[(0,.0055),(.0015,.0045),(.002,0)],10,RUST,.0004) for t in np.linspace(.05,.82,14)]
    lath(I,(0,-BL/2-.052,.60),-Y,[(-.02,.018),(.004,.018),(.007,.012),(.018,.010)],20,RUST,.001); t=np.linspace(0,6.283,25)[:-1]; I.tube(np.stack([.032*np.sin(t),0*t-BL/2-.074,.565+.032*np.cos(t)],1),.0055,10,RUST,close=True)
    for s_ in(-1,1): x=float(section(.46)[0][-1][0])*s_; lath(I,(x+.006*s_,hull(.46)[0],.505),Z,[(0,.024),(.004,.024),(.005,.011),(.030,.010),(.030,.006)],16,STEEL,.0008);
    lath(I,(.18,BL/2+.004,.115),Y,[(0,.022),(.004,.022),(.005,.013),(.016,.0115),(.018,0)],20,BRASS,.001)       # drain plug
    for sd in(-1,1):                                                                # copper rivets along the seams
        for j in range(1,n):
            for t in np.linspace(.04,.93,34): P,s=section(t,40); p=np.array([np.interp((j/n+.008)*s[-1],s,P[:,k]) for k in range(3)]); p2=np.array([np.interp((j/n+.03)*s[-1],s,P[:,k]) for k in range(3)]); d_=unit(p2-p); o_=np.array([d_[2],0,-d_[0]]); o_=o_ if o_@np.array([1,0,-.6])>0 else -o_; p=p+o_*.0125; p[0]*=sd; o2=o_*[sd,1,1]; u_=unit(np.cross(o2,Y)); a=np.arange(6)*math.pi/3; I.add(np.concatenate([p+.0038*(np.cos(a)[:,None]*u_+np.sin(a)[:,None]*np.cross(o2,u_)),[p+o2*.0014]]),[(k,(k+1)%6,6,6) for k in range(6)],COPPER)
    mkm(c,'boat_iron',I,M)
def slings(c,M,rp):
    """two slings of rope that go round the tie beams, and the falls that lead to cleats at the wall"""
    K=MK(); ox,oy,oz=BOAT
    for y,s in((1.08,1),(3.24,-1)):
        t=(BL/2-(y-oy))/BL; P,_=section(t,30); p=np.array([(-q[0]-.016,y,oz+q[2]-.022) for q in P[::-1]]+[(q[0]+.016,y,oz+q[2]-.022) for q in P[1:]]); p=p[np.abs(np.diff(np.r_[-9,p[:,0]]))>1e-4]; dp=.066; low=np.abs(p[:,0])<.05; p[:,2]=np.where(np.abs(p[:,0])<.10,np.minimum(p[:,2],oz+hull(t)[2]-dp+(np.abs(p[:,0])/.10)**2*.05),p[:,2]); xg=p[-1][0]; zt=4.38
        for dy in(-.030,.0,.030): q=p.copy(); q[:,1]+=dy; loop=np.concatenate([[(-xg-.004,y+dy,zt+.30)],[(-xg-.004,y+dy,zt)],q,[(xg+.004,y+dy,zt)],[(xg+.004,y+dy,zt+.30)]]) if dy==0 else q; rope(K,loop,.0105,0,6,ends=False)
        for sx in(-1,1):
            x=sx*(xg+.004)
            for j in range(4): a=np.linspace(0,6.2832,49); w=.105; h=.115; r_=np.maximum(np.abs(np.cos(a))/w,np.abs(np.sin(a))/h)**-1.; q=np.stack([0*a+x+(j-1.5)*.021+.010*np.sin(a*.5),y+np.cos(a)*r_*1.02,4.49+np.sin(a)*r_*1.02],1); rope(K,q,.0095,0,6)
            for j in range(3): a=np.linspace(0,6.2832,33); rope(K,np.stack([x+.021*np.cos(a),y+.046*np.sin(a),0*a+p[-1][2]+.10+j*.018],1),.0075,0,5)
        # the fall: from the beam to a block at the wall and down to a cleat
        e=(3.985*s,y,4.24); rope(K,np.concatenate([hang((xg*s+.02*s,y-.02,4.365),(e[0]-.05*s,y-.02,4.27),.05,20)]),.0085,0,6); K.box((e[0]-.02*s,y-.02,4.27),(.10,.045,.085),None,.012,GREEN); K.cyl((e[0]-.02*s,y-.050,4.27),(e[0]-.02*s,y+.010,4.27),.012,14,m=STEEL); K.tube(way([(e[0]-.02*s,y-.02,4.31),(e[0]-.02*s,y-.02,4.40)],.01),.006,8,STEEL)
        wx=4.08*s-.085*s; rope(K,hang((e[0]+.01*s,y-.015,4.235),(wx,y-.012,3.72),.0,10),.0085,0,6); cl=np.array([wx-.012*s,y,3.66]); K.box(cl+[.004*s,0,0],(.012,.032,.17),None,.002,RUST)
        for z in(-1,1): K.tube(way([cl+[0,0,z*.02],cl+[-.045*s,0,z*.025],cl+[-.055*s,0,z*.085]],.02),.009,10,RUST)
        for j in range(3): a=np.linspace(0,6.2832,41); rope(K,np.stack([cl[0]-(.030+j*.010)*s+.010*np.cos(a*2)*s,cl[1]+.030*np.sin(2*a),cl[2]+.066*np.cos(a)],1),.0085,0,6)
        rope(K,curve([cl+[-.045*s,.01,-.05],cl+[-.05*s,.02,-.25],cl+[-.045*s,.0,-.55]],.02),.0085,0,6); bundle_coil(K,cl+[-.035*s,0,-.10],.46,.17,.0085,6,0,(-s,0,0),seed=int(5+s))
    ropes(c,'slings',K,M,rp)
def ropes(c,name,K,M,rp):
    """a kit in which the material 0 is rope and the others are the metals of the machine"""
    mkm(c,name,K,[rp,*M[1:]],crease=60)
# ---- winch and the carriage on the slip
def gear(K,p,ax,R,n,w,m=BLACK,hub=.03,web=.012,tooth=None):
    """a cast gear wheel with real teeth"""
    p=np.asarray(p,float); d=unit(ax); u=unit(np.cross(d,[0,0,1.] if abs(d[2])<.9 else [1.,0,0])); v_=np.cross(d,u); h=tooth or 2.1*R/n; a=[]; r=[]
    for i in range(n):
        for f,q in((-.27,R-h*.55),(-.15,R+h*.45),(.15,R+h*.45),(.27,R-h*.55)): a.append((i+f)/n*2*math.pi); r.append(q)
    a,r=np.array(a),np.array(r); k=len(a); ring=lambda q,x:p+d*x+(np.cos(a)*q)[:,None]*u+(np.sin(a)*q)[:,None]*v_; ri=np.full(k,R-h*.55-.018); V=np.concatenate([ring(r,-w/2),ring(r,w/2),ring(ri,w/2),ring(ri,-w/2)]); j=np.arange(k); e=(j+1)%k; K.add(V,np.concatenate([np.stack([b*k+j,b*k+e,((b+1)%4)*k+e,((b+1)%4)*k+j],1) for b in range(4)]),m); K.mark(cav=np.r_[np.where(r>R,.92,.35),np.where(r>R,.92,.35),np.full(2*k,.4)])
    lath(K,p,d,[(-w*.5-.004,hub*.45),(-w*.5-.004,hub),(w*.5+.004,hub),(w*.5+.004,hub*.45)],32,m,.002)
    for i in range(5): t=i*2*math.pi/5+.3; q=u*math.cos(t)+v_*math.sin(t); s=np.cross(d,q); a0,a1=hub*.8,R-h*.55-.016; A=np.stack([s,d,q],1); cast(K,p+q*a0,[(0,.034,web,.004),((a1-a0),.022,web,.004)],m,.0015,q=3,ax=A,cap=False)
def winch(c,W,M,rp):
    """the hand winch at the head of the slip"""
    K=MK(); P=PK({0:'rough_wood'}); o=np.array([0,1.93,1.0]); [P.bar(o+[s*.42,-.36,.055],o+[s*.42,.36,.055],.13,.11,Z,0,bev=.008,seg=.15,rough=.003,cr=.35) for s in(-1,1)]
    for s in(-1,1):                                                                # cast side frames like an A
        x=s*.42; A=np.stack([Y,X,Z],1); foot=o+[x,0,.11]
        for a,b,w0,w1 in((-.24,-.035,.055,.05),(.24,.035,.055,.05)): p0,p1=foot+[0,a,.02],foot+[0,b,.50]; d=unit(p1-p0); q=np.cross(X,d); cast(K,p0,[(0,w0,.030,.006),(np.linalg.norm(p1-p0),w1,.030,.006)],BLACK,.003,q=3,ax=np.stack([q,X*np.sign(np.linalg.det(np.stack([q,X,d],1))),d],1))
        cast(K,foot,[(0,.60,.075,.010),(.016,.60,.075,.010),(.022,.56,.045,.010)],BLACK,.003,ax=A*np.array([1,-1,1])); [bolt(K,foot+[0,y,.017],Z,.008,RUST,stud=.012) for y in(-.265,.265,0)]
        K.box(foot+[0,0,.25],(.022,.26,.045),None,.004,BLACK)
        for z,y in((.50,0.),(.235,.150)): lath(K,foot+[-.028*s,y,z],X*s,[(0,.020),(0,.044),(.056,.044),(.060,.040),(.060,.020)],32,BLACK,.003,wet=.75); lath(K,foot+[0,y,z+.040],Z,[(0,.007),(.010,.007),(.012,.010),(.020,.009),(.022,.0)],14,BRASS,.0006)
    ax1=o+[0,0,.61]; ax2=o+[0,.150,.345]
    lath(K,ax1-X*.52,X,[(0,0),(0,.017),(1.04,.017),(1.04,0)],24,STEEL,.002); lath(K,ax2-X*.70,X,[(0,0),(0,.0145),(1.40,.0145),(1.40,0)],24,STEEL,.002)
    lath(K,ax1-X*.27,X,[(0,.02),(0,.150),(.012,.150),(.016,.072),(.508,.072),(.512,.150),(.524,.150),(.524,.02)],56,BLACK,.003,.85)                                                # drum
    rc=.0055; k=int(.485/(2*rc)); t=np.linspace(0,k*6.2832,k*30); K.tube(ax1+np.stack([-.250+rc+t/6.2832*2*rc,(.072+rc)*np.cos(t),(.072+rc)*np.sin(t)],1),rc,7,STEEL,cap=False); K.mark(cav=.42,wet=.55); t=np.linspace(0,14*6.2832,14*30); K.tube(ax1+np.stack([-.250+rc*2+t/6.2832*2*rc,(.072+rc*2.8)*np.cos(t),(.072+rc*2.8)*np.sin(t)],1),rc,7,STEEL,cap=False); K.mark(cav=.45,wet=.5)
    gear(K,ax1+X*.345,X,.235,58,.034,GREEN,.045); gear(K,ax2+X*.345,X,.069,17,.042,STEEL,.024,tooth=.0085); lath(K,ax1-X*.335,X,[(-.010,.03),(-.010,.115),(.010,.115),(.010,.03)],22,RUST,.002)                                    # brake disc / ratchet wheel
    for i in range(20): a=i*2*math.pi/20; q=Y*math.cos(a)+Z*math.sin(a); K.box(ax1-X*.335+q*.118,(.018,.012,.020),np.stack([X,np.cross(q,X),q],1),.001,RUST)
    K.box(ax1+[-.335,-.150,.035],(.016,.130,.020),rotx(-.35),.003,RUST); K.cyl(ax1+[-.40,-.205,.06],ax1+[-.31,-.205,.06],.009,14,m=STEEL)
    for s,a in((-1,2.3),(1,-.85)):                                                  # cranks at both ends
        q=Y*math.cos(a)+Z*math.sin(a); p=ax2+X*s*.665; lath(K,p,X*s,[(-.022,.014),(-.022,.027),(.022,.027),(.022,.014)],26,RUST,.002); cast(K,p+q*.015,[(0,.036,.016,.005),(.30,.026,.014,.005)],RUST,.002,q=3,ax=np.stack([np.cross(X,q),X*np.sign(np.linalg.det(np.stack([np.cross(X,q),X,q],1))),q],1)); g=p+q*.305; lath(K,g,X*s,[(-.012,0),(-.012,.016),(.010,.016),(.010,.0085),(.150,.0085),(.152,.012),(.158,.012),(.158,0)],20,STEEL,.001); P.pole(g+X*s*.016,g+X*s*.146,.0165,.0165,0,20,.02,.0002,0,cr=.7,prof=lambda x:.88+.18*math.sin(math.pi*min(max(x,0),1)))
    # the cable to the carriage: over the planks, slack
    y0=-.16; q=[ax1+[.02,-.080,-.0],np.array([.02,1.72,1.28]),np.array([.03,1.42,1.045]),np.array([.05,1.0,.985]),np.array([-.03,.55,slip(.55)+.007]),np.array([.0,.15,slip(.15)+.10]),np.array([0,y0+.03,slip(y0)+.155])]; K.tube(curve(q,.02),rc,8,STEEL,cap=False); K.mark(cav=.45,wet=.4)
    mkm(c,'winch',K,M,grease=lambda p:.25); puk(c,'winch_wood',P,[W])
def carriage(c,W,M):
    """a low carriage with four wheels that carries the boats out of the water"""
    K=MK(); P=PK({0:'rough_wood'}); y0,y1=-.16,-1.86; ang=math.atan2(slip(y0)-slip(y1),y0-y1); R=rotx(ang); o=np.array([0,(y0+y1)/2,(slip(y0)+slip(y1))/2+.082]); f=lambda x,y,z:o+R@np.array([x,y,z]); L=abs(y1-y0)
    for s in(-1,1): P.bar(f(s*.37,-L/2,.095),f(s*.37,L/2,.095),.11,.13,R@Z,0,bev=.010,seg=.14,rough=.0035,bow=.004,cr=.35,wet=.2)
    for y in(-.62,.0,.62): P.bar(f(-.52,y,.205),f(.52,y,.205),.13,.09,R@Z,0,bev=.009,seg=.16,rough=.003,cr=.2)
    for y in(-.62,.62):
        for s in(-1,1): P.bar(f(s*.14,y,.262),f(s*.50,y,.330),.10,.055,R@(Z-X*s*.3),0,bev=.008,seg=.2,rough=.002); K.box(f(s*.33,y,.325),(.30,.10,.006),R@roty(-s*.19),.001,RUBBER); [bolt(K,f(s*.37,y+a,.252),R@Z,.007,RUST) for a in(-.04,.04)]
    for y in(-.56,.56):
        lath(K,f(-.66,y,.055),X,[(0,0),(0,.0135),(1.32,.0135),(1.32,0)],20,RUST,.002)
        for s in(-1,1): lath(K,f(s*.56,y,.055),X*s,[(-.040,.015),(-.040,.028),(-.031,.034),(-.031,.075),(-.026,.079),(-.019,.075),(-.016,.055),(.030,.052),(.032,.028),(.045,.026),(.045,.015)],40,RUST,.002,.9); K.box(f(s*.37,y,.030),(.05,.075,.055),R,.005,BLACK)
    K.box(f(0,L/2+.004,.095),(.86,.012,.075),R,.002,RUST); t=np.linspace(0,6.283,25)[:-1]; K.tube(np.array([f(.045*math.cos(a),L/2+.045+.045*math.sin(a),.095) for a in t]),.009,10,RUST,close=True); [bolt(K,f(s*.37,L/2+.010,.095),R@Y,.008,RUST) for s in(-1,1)]; mkm(c,'carriage',K,M); puk(c,'carriage_wood',P,[W])
# ---- work bench and tool wall
def bench(c,W,M,labels):
    P=PK({0:'old_planks_02',1:'rough_wood',2:'weathered_planks'}); K=MK(); x0,x1,y0,y1,z=-3.42,-.62,4.34,4.965,1.88; N=Kit()
    ys=np.linspace(y0,y1,4); [P.bar((x0,(a+b)/2,z-.03),(x1,(a+b)/2,z-.03),b-a-.004,.06,Z,0,bev=.006,seg=.16,rough=.0016,bow=.002,cr=lambda p:float(np.clip(.9-math.hypot((p[0]+2.1)/.7,(p[1]-4.55)/.4),0,.8))) for a,b in zip(ys[:-1],ys[1:])]
    for x in(x0+.10,(x0+x1)/2,x1-.10):
        for y in(y0+.07,y1-.07): P.bar((x,y,1.0),(x,y,z-.06),.095,.095,(0,-1,0),1,bev=.006,seg=.25,rough=.002)
        P.bar((x,y0+.12,z-.115),(x,y1-.12,z-.115),.09,.07,Z,1,bev=.005); P.bar((x,y0+.12,1.24),(x,y1-.12,1.24),.08,.06,Z,1,bev=.005)
    P.bar((x0+.02,y0+.03,z-.125),(x1-.02,y0+.03,z-.125),.12,.035,(0,-1,0),0,bev=.004,rough=.0012); [P.bar((x0+.06,y,1.285),(x1-.06,y,1.285),.18,.028,Z,2,bev=.003) for y in(y0+.17,y0+.36,y0+.55)]
    for x in(-2.75,-2.25):                                                          # two drawers
        P.bar((x-.21,y0-.004,z-.150),(x+.21,y0-.004,z-.150),.15,.022,(0,-1,0),0,bev=.004,a=.7); lath(K,(x,y0-.015,z-.150),-Y,[(0,.012),(.004,.012),(.010,.007),(.018,.015),(.026,.0165),(.030,.012),(.031,0)],20,BRASS,.001)
    # the board behind it, with nails and the painted outlines of tools
    for i in range(5): zz=2.17+i*.205; P.bar((-3.30,4.955,zz),(-.70,4.955,zz),.200,.022,(0,-1,0),2,bev=.002,rough=.001,bow=.002,a=.25+.12*i)
    [P.bar((x,4.985,2.06),(x,4.985,3.10),.06,.03,(0,-1,0),1) for x in(-3.1,-2.0,-.9)]
    P.bar((-3.30,4.90,3.115),(-.70,4.90,3.115),.13,.022,Z,2,bev=.003); P.bar((-1.62,4.905,2.24),(-.78,4.905,2.24),.075,.026,Z,0,bev=.003); P.bar((-1.62,4.925,2.215),(-.78,4.925,2.215),.026,.03,Z,0,bev=.002)
    # chisels and files in the rack, spanners on nails: made here because they stand in a row
    for i in range(9):
        x=-1.56+i*.085+G.normal(0,.006); l=G.uniform(.10,.17); w=G.choice([.008,.012,.018,.026]); tl=G.normal(0,.04); K.box((x,4.905,2.225-l/2),(w,.0045,l),roty(tl),.0008,STEEL if i%3 else RUST); lath(K,(x,4.905,2.256),unit([tl*.5,0,1]),[(0,.0065),(.006,.0085),(.010,.0085),(.012,.010),(.050,.0145),(.088,.0135),(.102,.0095),(.104,0)],18,BRASS if i==20 else RUBBER if i%4==1 else GREEN if i==6 else BLACK,.001) if i%2 else P.pole((x,4.905,2.254),(x+tl*.05,4.905,2.360),.0135,.0125,0,16,.02,.0003,0,prof=lambda q:.62+.42*math.sin(math.pi*min(max(q*.9+.08,0),1))**.6,round_=.003)
    for i in range(8):
        x=-3.22+i*.066; s=1.-.075*i; q=np.array([x,4.936,2.93]); L=.21*s; K.box(q+[0,0,-L/2],(.014*s,.0045,L-.03*s),None,.0012,STEEL); lath(K,q+[0,.003,0],-Y,[(0,.0085*s),(0,.0175*s),(.006,.0175*s),(.006,.0085*s)],6 if i%2 else 18,STEEL,.001)
        for t_ in(-1,1): K.box(q+[t_*.0125*s,0,-L-.004*s],(.009*s,.005,.030*s),roty(t_*.18),.001,STEEL)
        K.box(q+[0,0,-L+.010*s],(.030*s,.005,.014*s),None,.001,STEEL); N.cyl(q+[0,.004,.0]+[0,.0,.006*s],q+[0,-.022,.006*s+.004],.0016,8,m=0)
    # a sledge hammer leans at the end of the bench
    h0,h1=np.array([-.435,4.70,1.034]),np.array([-.578,4.775,1.835]); h=unit(h1-h0); a_=unit(np.cross(h,X)); P.pole(h0-h*.030,h1,.0172,.0165,1,20,.10,.0006,.004,a=.62,cr=lambda p:float(np.clip((p[2]-1.45)*1.8,0,.45)),prof=lambda t:1.+.10*math.cos(t*6.283)+.16*max(0,(t-.93)/.07)); cast(K,h0,[(-.076,.044,.044,.015),(-.072,.053,.053,.014),(-.058,.0555,.0555,.012),(.058,.0555,.0555,.012),(.072,.053,.053,.014),(.076,.044,.044,.015)],STEEL,.002,3,np.stack([np.cross(a_,h),h,a_],1),.9)
    puk(c,'bench',P,W); mkm(c,'bench_iron',K,M); pum(c,'bench_nails',N,[M[RUST]],cav=lambda v:np.full(len(v),.5))
def saw_outline(c,mat): pass
# ---- shelves with tins at the east wall
def shelves(c,W,M,labels):
    P=PK({0:'weathered_planks',1:'rough_wood'}); K=MK(); y0,y1=2.35,4.55; x0=3.40; xb=3.76
    for y in(y0,3.42,y1): P.bar((x0+.03,y,1.0),(x0+.03,y,3.15),.06,.045,(-1,0,0),1,bev=.004,seg=.4); P.bar((xb,y,1.0),(xb,y,3.15),.06,.045,(-1,0,0),1,bev=.004,seg=.4); [P.bar((x0+.01,y+.035,z-.030),(xb+.01,y+.035,z-.030),.045,.030,Z,1) for z in(1.20,1.62,2.06,2.50,2.92)]
    for z in(1.20,1.62,2.06,2.50,2.92):
        for x in(x0+.095,x0+.285): P.bar((x,y0-.05,z),(x,y1+.05,z),.186,.024,Z,0,bev=.003,rough=.0012,bow=.006,cr=lambda p:float(np.clip(.55-abs(math.sin(p[1]*7+z*3))*1.1,0,.5)))
    g=np.random.default_rng(12); lab=['lab0','lab1','lab2','lab3','lab4','lab5','lab6','lab8','lab9']; it=0
    for z,lo,hi,rr in((1.632,.09,.17,(.055,.095)),(2.072,.08,.19,(.040,.080)),(2.512,.07,.20,(.035,.072)),(2.932,.09,.16,(.050,.085))):
        y=y0+.09
        while y<y1-.06:
            r=float(g.uniform(*rr));
            if abs(y+r-3.42)<r+.03: y=3.42+.035+.001;
            if y+2*r>y1-.03: break
            if g.random()<.16: y+=g.uniform(.05,.16); continue
            h=float(g.uniform(lo,hi)); x=x0+.085+r+g.uniform(0,max(.30-2*r-.03,.0)); k=g.random()
            if k<.16: jar(c,K,(x,y+r,z),min(r,.05),h*.9,M,g)
            elif k<.26: boxtin(c,K,(x,y+r,z),(min(2*r,.17),2*r*.96,h*.7),g.normal(0,.12),(RUST,GREEN,DRUMP)[g.integers(3)],labels,lab[(it*5+2)%9])
            else: tin(c,K,P,(x,y+r,z),r,h,labels,lab[it%9] if g.random()<.80 else None,(STEEL,RUST)[int(g.random()<.45)],g.random()<.5 and r>.055,g.random()<.12,math.pi+g.normal(0,.6),(DRUMP,RUST,STEEL,GREEN)[g.choice(4,p=[.30,.34,.24,.12])]); it+=1
            if g.random()<.22 and h<.12: tin(c,K,P,(x+g.normal(0,.008),y+r+g.normal(0,.008),z+h),r*.86,h*.8,labels,lab[it%9],STEEL,False,False,math.pi+g.normal(0,.6),(RUST,STEEL)[g.integers(2)]); it+=1
            y+=2*r+float(g.uniform(.006,.045))
    puk(c,'shelves',P,W); mkm(c,'tins',K,M)
def boxtin(c,K,o,s,t,m,labels,name):
    """a tin box with a lid that reaches over it, a paper label on its front"""
    R=rotz(t); o=np.asarray(o,float); a,b,h=s; hl=min(.026,h*.32); K.box(o+[0,0,(h-.003)/2],(a-.003,b-.003,h-.003),R,.0022,m); K.box(o+[0,0,h-hl/2],(a,b,hl),R,.0026,m); K.box(o+[0,0,h-hl+.0016],(a+.0016,b+.0016,.0028),R,.0010,m)
    w=min(b*.80,(h-hl)*1.45); f=R@np.array([-1.,0,0]); plate(c,'boxlabel',o+f*(a/2-.0009)+[0,0,(h-hl)*.50],f,Z,w,min((h-hl)*.72,w*.62),labels,uvs(name),bow=.0006)
def jar(c,K,o,r,h,M,g):
    """a glass with a lid of sheet metal, screws in it"""
    o=np.asarray(o,float); gl=GLASS[0]; k=28; t=np.arange(k)*2*np.pi/k; pr=[(.001,0.),(.001,r*.86),(.006,r),(h*.74,r),(h*.84,r*.80),(h*.90,r*.78)]; v=np.concatenate([np.stack([o[0]+q*np.cos(t),o[1]+q*np.sin(t),0*t+o[2]+z],1) for z,q in pr]); a,b=divmod(np.arange(5*k),k); emit(c,'jar',v,np.stack([a*k+b,a*k+(b+1)%k,(a+1)*k+(b+1)%k,(a+1)*k+b],1),[gl],crease=70); lath(K,o,Z,[(h*.86,r*.80),(h*.86,r*.86),(h*.985,r*.86),(h,r*.82),(h,0)],28,(STEEL,RUST,GREEN)[g.integers(3)],.0008)
    for _ in range(int(46*r/.05)): p=o+[g.uniform(-1,1)*r*.62,g.uniform(-1,1)*r*.62,g.uniform(.006,h*.42)]; d=unit(g.normal(0,1,3)*[1,1,.5]); K.cyl(p-d*.010,p+d*.010,.0018,6,m=(STEEL,RUST)[int(g.random()<.6)]); K.lathe(p+d*.010,d,[(0,.0018),(0,.004),(.002,.0035),(.0025,0)],6,(STEEL,RUST)[int(g.random()<.6)])
GLASS=[None]
# ---- things on the walls
def oar(P,m=0,l=2.85,blade=.155,sp=.0):
    """an oar along +y, handle at the origin"""
    P.pole((0,0,0),(0,l*.80,0),.0215,.0190,m,18,.10,.0005,.006,prof=lambda x:.72 if x<.055 else 1.0+.06*math.exp(-((x-.35)/.1)**2)); ys=np.linspace(l*.74,l,16); X0=[];X1=[]
    for y in ys:
        f=(y-l*.74)/(l*.26); w=.017+(blade/2-.017)*np.clip(f/.45,0,1)**1.3*(1-.10*np.clip((f-.8)/.2,0,1)**2); th=.017*(1-np.clip(f/.5,0,1))+.0045+.002*(1-f); q=np.linspace(-1,1,9); X0.append([(w*a,y,th*(1-a*a)**.5*.9+.0032*(1-abs(a)**6)) for a in q]); X1.append([(w*a,y,-th*(1-a*a)**.5*.9-.0032*(1-abs(a)**6)) for a in q])
    e=.5+.35*np.abs(np.linspace(-1,1,9))**4; P.sheet(np.array(X0),m,None,axis=1,cav=e,flip=False); P.sheet(np.array(X1),m,None,axis=1,cav=e,flip=True); return P
def walls_west(c,W,M,rp,net_m):
    """oars, boat hooks, life rings, ropes and a net at the front part of the west wall, and the pegs at the front wall"""
    P=PK({0:'weathered_planks',1:'rough_wood',2:'wood_peeling_paint_weathered'}); K=MK(); xw=-4.05
    for y in(-4.75,-2.95):                                                           # two wooden racks for the oars, below the window
        P.bar((-3.99,y,1.92),(-3.99,y,3.0),.08,.05,(1,0,0),1,bev=.004)
        for j,z in enumerate((2.02,2.18,2.34,2.50)): P.bar((-3.98,y,z),(-3.76,y,z+.035),.045,.030,Z,1,bev=.004)
    for j,(z,m,l,off) in enumerate(((2.075,0,2.9,.0),(2.235,2,2.75,.12),(2.395,0,2.9,-.08),(2.555,0,2.6,.05))):
        fl=1 if j%2 else -1; th=.6*j; turned(P,rotz(0 if fl>0 else math.pi)@roty(1.35+.1*j),(-3.875+.01*j,(-5.02+off) if fl>0 else (-2.12+off),z),lambda Q,m=m,l=l:oar(Q,m,l,.15))
        yy=-3.8+off; lath(K,(-3.875+.01*j,yy-.10,z),Y,[(0,.0225),(.001,.0245),(.17,.0245),(.171,.0225)],20,RUBBER,.001)                               # leather sleeve
    # two boat hooks and a long pole stand in the corner
    for i,(x,y,tx,ty,l) in enumerate(((-3.62,-4.98,-3.92,-5.12,3.05),(-3.50,-4.95,-3.80,-5.14,2.8),(-3.38,-4.99,-3.62,-5.13,3.2))):
        a,b=np.array([x,y,1.0]),np.array([tx,ty,1.0+l]); P.pole(a,b,.0185,.0165,0 if i else 2,16,.15,.0006,.012); d=unit(b-a)
        if i<2: lath(K,b-d*.05,d,[(0,.0165),(.0,.020),(.085,.019),(.11,.010),(.20,.006),(.21,.0)],16,RUST,.001); s=unit(np.cross(d,Y)); K.tube(way([b+d*.05,b+d*.06+s*.05,b+d*.02+s*.075,b-d*.02+s*.07],.03),.006,10,RUST)
    # life rings
    for o,n,t in(((-3.955,-1.05,3.62),(1,0,0),.3),((2.72,-5.245,2.55),(0,1,0),1.0)):
        o,n=np.asarray(o,float),np.asarray(n,float); u=unit(np.cross(n,Z)); w=np.cross(n,u); R,r=.292,.062; na,nb=72,20; A=np.arange(na)*2*np.pi/na; B_=np.arange(nb)*2*np.pi/nb; V=[]
        for a in A: q=math.cos(a)*u+math.sin(a)*w; V.append(o+q*R+n*.055+(np.cos(B_)*r)[:,None]*q+(np.sin(B_)*r*.80)[:,None]*n+0)
        V=np.concatenate(V); i=np.arange(na*nb); a_,b_=divmod(i,nb); q=np.stack([a_*nb+b_,((a_+1)%na)*nb+b_,((a_+1)%na)*nb+(b_+1)%nb,a_*nb+(b_+1)%nb],1); e1=V[q[0,1]]-V[q[0,0]]; e2=V[q[0,3]]-V[q[0,0]]; out=V[q[0,0]]-(o+(math.cos(0)*u+math.sin(0)*w)*R+n*.055); q=q if np.cross(e1,e2)@out>0 else q[:,::-1]; band=np.mod((A[a_]+t)/(math.pi/2)+.0,1.)<.24; K.add(V,q,m=0); K.QM[-1]=np.where(band,12,11); K.mark(cav=.5+.35*np.maximum(0,np.tile(np.sin(B_),na))**4)
        for k in range(4): a0,a1=k*math.pi/2+t*0+.18-t,(k+1)*math.pi/2-t+.18-.0; aa=np.linspace(a0,a1,24); q=[o+(math.cos(a)*u+math.sin(a)*w)*(R+r+.008+.030*math.sin(math.pi*(a-a0)/(a1-a0)))+n*.055-Z*.018*math.sin(math.pi*(a-a0)/(a1-a0)) for a in aa]; rope(K,q,.0062,10,5)
        hook(K,o+w*(R-r-.004)*(1 if w[2]>0 else -1)-n*.03,n,.12,RUST,.007)
    # ropes on hooks
    for p,n,s,L,r in(((-3.99,-.86,2.62),(1,0,0),3,.50,.011),((-3.99,-1.30,2.42),(1,0,0),4,.40,.0075),((3.96,-1.38,3.15),(-1,0,0),5,.52,.0095),((3.96,-3.62,3.05),(-1,0,0),6,.46,.0115),((-2.30,-5.28,2.95),(0,1,0),7,.44,.0085)): hook(K,np.asarray(p,float)+[0,0,-.01],n,.075,RUST,.006); bundle_coil(K,np.asarray(p,float)+[0,0,.0]+np.asarray(n)*.012,L,.19,r,8,10,n,seed=s)
    mats=[*M]; mats[10]=rp; mats=mats[:11]+[RINGW[0],RINGR[0]]; mkm(c,'west_iron',K,mats,crease=50); puk(c,'west_wood',P,W)
RINGW=[None]; RINGR=[None]
def net(c,name,fn,nu,nv,mat,r=.0011,floats=None,M=None,seed=2):
    """a fishing net of real thread: fn(a,b) -> place, a and b from 0 to 1; meshes stand on their corners"""
    g=np.random.default_rng(seed); Q=np.zeros((nv+1,nu+1,3));
    for j in range(nv+1):
        for i in range(nu+1): Q[j,i]=fn((i+(.5 if j%2 else 0.))/(nu+.5),j/nv)+g.normal(0,.0035,3)
    E=[(j*(nu+1)+i,(j+1)*(nu+1)+i) for j in range(nv) for i in range(nu+1)]+[(j*(nu+1)+i,(j+1)*(nu+1)+i+(1 if j%2 else -1)) for j in range(nv) for i in range(nu+1) if 0<=i+(1 if j%2 else -1)<=nu]; E=np.array([e for e in E if g.random()>.012]); P=Q.reshape(-1,3); a,b=P[E[:,0]],P[E[:,1]]; d=b-a; l=np.linalg.norm(d,axis=1,keepdims=True); d/=np.maximum(l,1e-6); u=np.cross(d,[.31,.52,.79]); u/=np.linalg.norm(u,axis=1,keepdims=True); w=np.cross(d,u); m=(a+b)/2-np.array([0,0,1.])*l*.05; V=[]
    for p in(a,m,b):
        for k in range(3): t=k*2*math.pi/3; V.append(p+(math.cos(t)*u+math.sin(t)*w)*r*(1.9 if p is not m else 1.))
    V=np.stack(V,1); n=len(E); o=np.arange(n)[:,None]*9; F=[]
    for s in range(2):
        for k in range(3): F.append(np.concatenate([o+s*3+k,o+s*3+(k+1)%3,o+s*3+3+(k+1)%3,o+s*3+3+k],1))
    emit(c,name,V.reshape(-1,3),np.concatenate(F),[mat],None,None,dict(a=np.repeat(g.random(n)*.15+.4,9),cav=np.full(n*9,.5)),crease=180); return Q
def nets(c,W,M,rp,thread):
    """one net hangs over a pole on the east wall in front, another one lies over the edge of the loft"""
    K=MK(); P=PK({0:'rough_wood'}); y0,y1=-5.02,-3.62; z=3.30; xw=3.80
    P.pole((xw-.10,y0-.06,z),(xw-.10,y1+.10,z+.02),.028,.026,0,18,.15,.0012,.01); [K.tube(way([(4.02,y,z-.07),(xw-.10,y,z-.07),(xw-.145,y,z+.01)],.05),.009,10,RUST) for y in(y0+.05,y1-.05)]
    f=lambda a,b:np.array([xw-.10-(.034+.085*abs(b-.42)*2*.6+.030*math.sin(a*41+b*2.)*min(abs(b-.42)*5,1)+.012*math.sin(a*77+b*5))*(1 if b<.42 else -.40)-(.03 if b<.42 else 0),y0+.04+(y1-y0-.02)*(a+.030*math.sin(a*23+b*4)*min(abs(b-.42)*4,1)),z+.030-abs(b-.42)*2.85+.05*math.sin(a*9)*(abs(b-.42)>.35)]); net(c,'net1',f,64,60,thread,.0011,seed=3)
    for i in range(11): a=(i+.5)/11; p=f(a,.0); d=unit(np.array([.1,1,.15*math.sin(i*3)])); lath(K,p-d*.03,d,[(0,.006),(0,.022),(.004,.026),(.056,.026),(.060,.022),(.060,.006)],14,11,.002)
    rope(K,np.array([f(a,.0) for a in np.linspace(0,1,60)]),.004,10,5)
    ye=-3.10; f2=lambda a,b:np.array([-2.75+1.75*(a+.022*math.sin(a*19+b*3)*min(b*3,1)),(ye-.55+1.15*b if b<.5 else ye+.035+.045*abs(math.sin(a*15+b))+.02*math.sin(a*33)),(4.655+.10*abs(math.sin(a*7+b*9))*(1-b) if b<.5 else 4.66-(b-.5)*2.3+.09*math.sin(a*8.)*(b-.5))]); net(c,'net2',f2,66,44,thread,.0011,seed=4)
    for i in range(13): a=(i+.5)/13; p=f2(a,1.); lath(K,p-X*.03,X+Z*.2*math.sin(i*2.1),[(0,.006),(0,.020),(.004,.024),(.052,.024),(.056,.020),(.056,.006)],14,11,.002)
    rope(K,np.array([f2(a,1.) for a in np.linspace(0,1,60)]),.004,10,5); mats=[*M]; mats[10]=rp; mkm(c,'net_iron',K,mats[:11]+[CORK[0]],crease=50); puk(c,'net_pole',P,[W[1]])
CORK=[None]
def loft(c,W,M,rp,canvas):
    """boards over the front bay, sails, masts and boxes on them; a ladder that has lost some rungs"""
    P=PK({0:'weathered_planks',1:'rough_wood',2:'old_planks_02'}); K=MK(); x=-3.95; g=np.random.default_rng(8)
    while x<3.92:
        w=float(np.clip(g.normal(.23,.03),.17,.29)); w=min(w,3.95-x); miss=1.02<x<1.42; e=-3.10+g.uniform(-.10,.10); P.bar((x+w/2,-5.34,4.6145+g.normal(0,.0015)),(x+w/2,e if not miss else -4.2,4.6145),w-g.uniform(.004,.012),.028,Z,0,bev=.003,seg=.35,rough=.0014,bow=.003); x+=w
    for x0 in(-.42,-.12,.20): P.bar((x0+.10,-3.25,4.632+.014),(x0+.10,-.95,4.632+.0),.26,.032,Z,2,bev=.004,seg=.35,rough=.0016,bow=.006)                                # a way of planks to the next beam
    # masts, a boom and oars that lie over the beams
    for x0,y0,y1,r in((-3.25,-5.2,1.3,.050),(-3.05,-5.0,-.2,.036),(3.30,-5.25,.4,.044)): P.pole((x0,y0,4.665+r),(x0+.12,y1,4.665+r),r,r*.68,1 if r>.04 else 0,22,.25,.0012,.02); [K.lathe((x0+.12*(y-y0)/(y1-y0),y,4.665+r),Y,[(0,r*.9),(0,r+.003),(.03,r+.003),(.03,r*.85)],22,RUST) for y in(y0+.3,)]
    # rolled sails with lashings
    for (cx,cy,cz),l,r0,an,sd in(((-1.95,-4.62,4.63),2.5,.17,.12,1),((-1.75,-4.30,4.63),2.1,.13,-.05,2),((2.35,-4.55,4.63),2.2,.15,.06,3)):
        from mathutils import noise as mn; na,nb=int(l/.035),44; d=np.array([math.cos(an),math.sin(an),0]); s=np.array([-math.sin(an),math.cos(an),0]); X_=[];T=[]
        for i in range(na+1):
            f=i/na; lash=min(abs(f-q) for q in(.12,.38,.63,.88)); rr=r0*(1-.42*math.exp(-(lash*l/.045)**2))*(1-.25*max(0,abs(f-.5)-.42)/.08)
            for j in range(nb+1): t=j/nb*2*math.pi; q=rr*(1+.16*mn.noise((math.cos(t)*2.2+sd*9,math.sin(t)*2.2,f*l*1.1))+.10*mn.noise((math.cos(t)*6,math.sin(t)*6+sd*5,f*l*2.6))); z=max(q*math.sin(t)*.72+r0*.62,.004+.01*abs(math.cos(t*3))); X_.append(np.array([cx,cy,cz])+d*(f-.5)*l+s*q*math.cos(t)*1.12+Z*z); T.append((f*l,j/nb*2*math.pi*r0))
        i=np.arange(na*nb); a,b=divmod(i,nb); q=np.stack([a*(nb+1)+b,(a+1)*(nb+1)+b,(a+1)*(nb+1)+b+1,a*(nb+1)+b+1],1); X_=np.array(X_); nrm=np.cross(X_[q[nb//4,1]]-X_[q[nb//4,0]],X_[q[nb//4,3]]-X_[q[nb//4,0]]); q=q if nrm[2]>0 else q[:,::-1]; emit(c,'sail',X_,q,[canvas],None,np.array(T)[q],crease=180)
        for f in(.12,.38,.63,.88):
            for k in range(3): t=np.linspace(0,2*math.pi,40); rr=r0*.62; rope(K,np.array([np.array([cx,cy,cz])+d*((f-.5)*l+(k-1)*.013)+s*rr*math.cos(a)*1.14+Z*max(rr*math.sin(a)*.76+r0*.60,.006) for a in t]),.005,10,5)
    # ladder
    a,b=np.array([2.78,-1.62,1.0]),np.array([2.78,-3.0,5.05]); w=.40
    for s in(-1,1): P.pole(a+X*s*w/2,b+X*s*w/2*.86,.031,.027,1,16,.2,.0014,.012)
    n=13
    for i in range(1,n+1):
        f=(i-.35)/n; p=a+(b-a)*f; ww=w/2*(1-.14*f)
        if i in(3,4,8):
            if i!=4: P.pole(p-X*ww,p-X*(ww-.06),.013,.007,1,10,.02,.002,0)
            continue
        if i==7: P.pole(p-X*ww,p+X*ww-Z*.13,.0145,.0145,0,12,.1,.0006,.004); continue
        P.pole(p-X*(ww+.012),p+X*(ww+.012),.0150,.0145,0,12,.1,.0006,.004)
    for i in range(3): coil_of_rope(K,(3.2-.02*i,-3.75+.05*i,4.63+.03*i),.20-.02*i,.010,4,10,seed=i+20)
    mats=[*M]; mats[10]=rp; mkm(c,'loft_iron',K,mats[:11],crease=50); puk(c,'loft_wood',P,W)
# ---- fuse box, telephone, tin box
def fuse_box(c,M,plates,signs,W):
    """the box itself, without its door. Zero point as the building; it hangs on two wooden blocks, so there is room for paper behind it"""
    K=MK(); P=PK({0:'rough_wood'}); x,y,z=FUSE; w,h,d=.42,.56,.17; yb=4.945; yf=yb-d; t=.0025
    for q in(-.20,.20): P.bar((x-.24,4.985,z+q),(x+.24,4.985,z+q),.07,.05,(0,-1,0),0,bev=.004,seg=.2)
    K.box((x,yb-t/2,z),(w,t,h),None,.0006,GREEN); [K.box((x+s*(w/2-t/2),yb-d/2,z),(t,d,h),None,.0006,GREEN) for s in(-1,1)]; [K.box((x,yb-d/2,z+s*(h/2-t/2)),(w,d,t),None,.0006,GREEN) for s in(-1,1)]
    for s in(-1,1): K.box((x+s*(w/2-.010),yf+.001,z),(.020,t,h),None,.0006,GREEN); K.box((x,yf+.001,z+s*(h/2-.010)),(w,t,.020),None,.0006,GREEN)
    v,f,e=rough_box((x-w/2+.02,yb-.028,z-h/2+.03),(x+w/2-.02,yb-.006,z+h/2-.03),.12,.002,.0002,.001); K.add(v,f,SLATE,.7)
    A=np.stack([X,Z,-Y],1); fy=yb-.028
    lath(K,(x,fy,z+.155),-Y,[(0,.062),(.020,.060),(.026,.052),(.030,.030),(.034,.026)],40,CHINA,.0016); K.box((x,fy-.045,z+.155),(.016,.030,.092),roty(.0),.004,RUBBER); lath(K,(x,fy-.034,z+.155),-Y,[(0,.022),(.014,.021),(.016,.010)],24,BRASS,.0008)        # main switch
    for r in range(2):
        for i in range(5):
            p=np.array([x-.140+i*.070,fy,z+.020-r*.115]); cast(K,p,[(0,.050,.072,.010),(.012,.050,.072,.010),(.018,.044,.064,.012)],CHINA,.0016,ax=A,q=4)
            if (r,i) in((1,3),): lath(K,p-Y*.018,-Y,[(0,.0165),(.008,.0165),(.008,.0135),(.001,.013),(.001,0)],24,BRASS,.0006); continue                                                     # one fuse has been taken out
            lath(K,p-Y*.016,-Y,[(0,.0185),(.010,.0185),(.012,.0165),(.026,.0155),(.032,.012),(.034,.0075),(.032,.0065),(.032,0)],26,CHINA,.001); lath(K,p-Y*.0478,-Y,[(0,.0066),(.0004,0)],16,(RUST,COPPER,GREEN)[(r+i)%3],.0002)
    for i in range(10): q=x-.155+i*.034; K.tube(curve([(q,fy-.004,z-.150),(q+.004*math.sin(i),fy-.020,z-.175),(q+.010*math.cos(i*2),fy-.012,z-.215),(q*.6+x*.4,fy-.010,z-.262)],.012),.0030,8,(RUBBER,CLOTH,RUST)[i%3])
    K.box((x,fy-.006,z-.150),(.34,.012,.020),None,.002,CHINA); [bolt(K,(x-.155+i*.034,fy-.012,z-.150),-Y,.0022,BRASS,washer=False) for i in range(10)]
    for i,a in enumerate((-.13,-.045,.045,.13)): lath(K,(x+a,yb-.085,z+h/2),Z,[(0,.017),(.012,.017),(.012,.0135),(.022,.0135),(.022,.0105)],6 if i%2 else 20,BRASS,.0008); pipe(K,[(x+a,yb-.085,z+h/2+.018),(x+a,yb-.085,z+h/2+.12),(x+a*1.3,4.935,z+h/2+.20),(x+a*1.3,4.935,3.62),(x+a*1.3,5.24,3.78) if 0 else (x+a*1.3,4.935,4.30)],.0095,BLACK,14,.05); [clip(K,(x+a*1.3,4.937,q),n=(0,-1,0),r=.0095) for q in(3.02,3.33)]
    for s in(-1,1): K.box((x-w/2-.004,yf+.010,z+s*.18),(.008,.016,.050),None,.001,STEEL); K.cyl((x-w/2-.006,yf-.003,z+s*.18-.028),(x-w/2-.006,yf-.003,z+s*.18+.028),.0045,12,m=STEEL)
    mkm(c,'fuse_box',K,M); puk(c,'fuse_blocks',P,[W])
def fuse_door(c,M,signs):
    """zero point: on its hinge line, middle of the height; closed it reaches along +x, outside looks to -y"""
    K=MK(); w,h=.415,.555; K.box((w/2+.003,-.004,0),(w,.0025,h),None,.0008,GREEN); [K.box((w/2+.003,.004,s*(h/2-.004)),(w-.03,.014,.0025),None,.0006,GREEN) for s in(-1,1)]; K.box((w-.004,.004,0),(.0025,.014,h-.03),None,.0006,GREEN); cast(K,(w/2+.003,-.0052,-.215),[(0,w-.10,.075,.02),(.0035,w-.115,.060,.02)],GREEN,.002,ax=np.stack([X,Z,-Y],1)); [K.cyl((0,0,s*.18-.045),(0,0,s*.18-.0285 if s<0 else s*.18-.0285),.0045,12,m=STEEL) for s in(-1,1)]; [K.box((.018,-.0045,s*.18),(.036,.004,.044),None,.0008,STEEL) for s in(-1,1)]
    lath(K,(w-.045,-.005,0),-Y,[(0,.020),(.004,.020),(.006,.012),(.014,.011)],24,BRASS,.0008); K.box((w-.045,-.022,0),(.012,.010,.066),None,.003,BRASS); mkm(c,'fuse_door',K,M); plate(c,'danger',(w/2-.02,-.0068,.075),-Y,Z,.168,.236,signs,uvs('danger'))
    plate(c,'list',(w/2,-.0024,.05),Y,Z,.20,.187,PAPER[1],uvs('service'),bow=.004)
PAPER=[None,None]
def map_sheet(c,paper):
    """the folded map behind the fuse box: zero point = middle of the box at the wall; only its right side and a corner look out"""
    u0,v0,u1,v1=uvs('sheet'); th=0.; g=np.random.default_rng(4); x0=.232; R=roty(-.10)
    for i in range(6):                                                               # six layers of folded paper
        w,h=.205+.002*(i%2),.262-.0015*i; dy=-.0045-.0042*i; b=lambda a,q,i=i:(0,0,.0024*math.sin(a*3+i)+(.010*max(0,a-.75)**2*16*(1 if i==5 else .5))); A=np.stack([R@X,R@Z,-Y],1); uv=(u0,v0+(v1-v0)*(.667),u0+(u1-u0)*.5,v1) if i%2==0 else (u0+(u1-u0)*.5,v0+(v1-v0)*.333,u1,v0+(v1-v0)*.667); sheet_of(c,'map%d'%i,np.array([x0-w/2+.040+.0015*(i%3),dy,.055+.001*i]),A,w,h,paper,uv,b)
def phone(c,M,signs,W,paper):
    """old telephone in a black case on a board. Zero point as the building"""
    K=MK(); P=PK({0:'old_planks_02'}); x,y,z=PHONE; P.bar((3.775,y-.0,z-.31),(3.775,y,z+.27),.27,.026,(-1,0,0),0,bev=.006,seg=.2,a=.75,cr=.35); f=3.762; A=np.stack([-Y,Z,-X],1)
    o=np.array([f,y,z]); cast(K,o+[0,0,-.045],[(0,.176,.225,.020),(.014,.176,.225,.020),(.018,.166,.214,.024),(.075,.160,.206,.026),(.094,.138,.182,.030),(.100,.110,.150,.030)],RUBBER,.004,ax=A,q=6)
    for s in(-1,1): lath(K,o+[-.030,s*.047,.105],-X,[(0,.006),(.010,.006),(.014,.036),(.020,.0375),(.030,.034),(.038,.022),(.040,.0)],36,STEEL,.0012,.7); lath(K,o+[-.070,s*.047,.105],-X,[(0,.006),(.004,.005),(.005,0)],12,BRASS,.0004)
    K.cyl(o+[-.052,0,.085],o+[-.052,0,.112],.0022,8,m=STEEL); lath(K,o+[-.052,0,.112],Z,[(-.007,0),(-.005,.005),(0,.007),(.005,.005),(.007,0)],14,BRASS,.0004)
    lath(K,o+[-.100,0,-.060],-X,[(0,.052),(.004,.052),(.007,.046),(.008,.0)],44,BLACK,.0016); plate(c,'dialplate',o+[-.1085,0,-.060],-X,Z,.052,.052,signs,(uvs('phone')[0]+.02,uvs('phone')[1]+.02,uvs('phone')[2]-.02,uvs('phone')[1]+.13))
    lath(K,o+[-.045,-.088,-.060],-Y,[(0,.017),(.006,.017),(.008,.008),(.030,.007),(.032,.012),(.040,.012)],20,STEEL,.0008); K.box(o+[-.045,-.124,-.030],(.010,.007,.070),rotx(.0),.002,STEEL); lath(K,o+[-.045,-.128,.002],-Y,[(0,.004),(.004,.0045),(.007,.0095),(.022,.011),(.030,.0085),(.032,0)],18,RUBBER,.0012,.9)          # crank for the bell
    K.tube(way([o+[-.020,.0,-.150],o+[-.030,.0,-.175],(f-.006,y,z-.24),(f-.006,y,z-.34)],.02),.0042,10,RUBBER); lath(K,o+[-.085,.03,-.158],-Z,[(0,.007),(.010,.007),(.012,.0045)],14,RUBBER,.0008)
    pipe(K,[(f+.004,y,z-.30),(f+.004,y,z-.60) if 0 else (3.768,y+.16,z-.30),(3.768,y+.16,4.30)],.006,BLACK,12,.04) if 0 else K.tube(way([(f-.006,y,z-.33),(3.764,y,z-.40),(3.764,y+.22,z-.40),(3.764,y+.22,3.40),(3.98,y+.22,3.62),(3.98,y+.22,4.30)],.04),.0045,10,RUBBER); [clip(K,(3.766,y+.22,q),n=(-1,0,0),r=.0045) for q in(1.95,2.35,2.75,3.15)]
    [bolt(K,(f,y+a*.115,z+b),-X,.003,BRASS,washer=False) for a in(-1,1) for b in(-.285,.25)]; lath(K,(f+.0,y,z+.190),-X,[(0,.013),(.004,.013),(.006,.006),(.052,.0055)],16,STEEL,.0008); mkm(c,'phone',K,M); puk(c,'phone_board',P,[W]); plate(c,'phone_sign',(3.765,y+.37,z+.05),-X,Z,.21,.27,signs,uvs('phone'),bow=.002); sheet_of(c,'numbers',(3.765,y-.27,z+.06),np.stack([-Y,Z,-X],1),.17,.14,paper,uvs('numbers'),lambda a,b:(0,0,.004+.012*(1-b)**2+.004*math.sin(a*4)))
    # pencil on a string
    q=np.array([f-.004,y-.165,z+.13]); K2=MK(); K2.tube(curve([q,q+[-.004,.004,-.14],q+[-.006,-.004,-.30]],.03),.0010,5,0); K2.cyl(q+[-.007,-.004,-.30],q+[-.010,-.006,-.41],.0038,6,m=1); K2.cyl(q+[-.010,-.006,-.41],q+[-.0105,-.0063,-.424],.0038,6,r1=.0006,m=2); mkm(c,'pencil',K2,[M[CLOTH],RINGR[0],M[RUST]],crease=25)
def fork(c,M):
    """the fork that carries the handset: zero point where it leaves the case; it goes up when the handset is lifted"""
    K=MK(); K.cyl((.030,0,0),(-.046,0,0),.0055,14,m=STEEL)
    for s in(-1,1): K.tube(way([(-.040,0,0),(-.044,s*.050,.002),(-.044,s*.066,.004),(-.052,s*.069,.024)],.016),.0050,12,STEEL); K.tube(way([(-.044,s*.060,.004),(-.068,s*.064,.002),(-.078,s*.066,.022)],.012),.0045,12,STEEL)
    mkm(c,'fork',K,M)
def handset(c,M):
    """the handset with its cord: zero point in the middle of its handle, which lies along y; ear and mouth piece look down"""
    K=MK(); R=[]; k=np.arange(20)*2*np.pi/20; ys=np.linspace(-.078,.078,17)
    for y in ys: q=abs(y)/.078; z=.010*(1-q*q)+0; a_=.0125+.004*q**3; b_=.0105+.004*q**3; R.append(np.stack([np.cos(k)*a_,0*k+y,np.sin(k)*b_+z],1))
    v=np.concatenate(R); a,b=divmod(np.arange(16*20),20); K.add(v,np.stack([a*20+b,(a+1)*20+b,(a+1)*20+(b+1)%20,a*20+(b+1)%20],1)[:,::-1],RUBBER,.3); K.mark(cav=.6)
    for s,dz,rr in((-1,.0,.0265),(1,.0,.0285)): d=unit([0,s*.22,-1]); p=np.array([0,s*.086,.016]); lath(K,p,d,[(-.004,0),(-.002,.013),(.004,.019),(.012,.0205),(.026,rr),(.036,rr+.0015),(.044,rr),(.046,rr-.006),(.043,rr-.009),(.043,0)],36,RUBBER,.002,.85); [K.lathe(p+d*.0432+(X*math.cos(t)+np.cross(d,X)*math.sin(t))*.010,d,[(0,.0018),(.0001,0)],6,BLACK) for t in np.arange(6)*1.047]
    a=np.array([0,.088,-.026]); K.tube(curve([a+[0,.006,-.004],a+[.004,.012,-.05],a+[.018,-.02,-.20],a+[.022,-.055,-.285],a+[.018,-.075,-.255],a+[.012,-.066,-.205]],.010),.0036,8,CLOTH); mkm(c,'handset',K,M)
def tin_box(c,M,label):
    """the box on the shelf: zero point = middle of its foot, front looks to -x; its lid is another model"""
    K=MK(); w,l,h,t=.185,.27,.105,.0012; K.box((0,0,t/2),(w,l,t),None,.0004,12); [K.box((s*(w/2-t/2),0,h/2),(t,l,h),None,.0004,12) for s in(-1,1)]; [K.box((0,s*(l/2-t/2),h/2),(w-2*t,t,h),None,.0004,12) for s in(-1,1)]
    for s in(-1,1): K.cyl((s*(w/2-.0004),-l/2,h),(s*(w/2-.0004),l/2,h),.0017,10,m=STEEL); K.cyl((-w/2,s*(l/2-.0004),h),(w/2,s*(l/2-.0004),h),.0017,10,m=STEEL)
    pressed(K,(-w/2,0,h*.80),PLATE,.046,.024,.003,[(0,0,.6),(0,.0008,.7),(.0006,.0014,.8),(.0030,.0019,.6),(.0080,.0022,.5)],BRASS); lath(K,(-w/2-.0020,0,h*.80),-X,[(0,.0062),(.0010,.0058),(.0016,.0045),(.0016,.0036),(.0004,.0032),(.0004,0)],24,STEEL,.0002); K.box((-w/2-.0024,0,h*.80-.0006),(.0010,.0016,.0052),None,.0002,RUBBER)          # the lock with its keyhole
    [K.box((w/2+.001,s*.08,h-.006),(.003,.030,.016),None,.0008,BRASS) for s in(-1,1)]
    g=np.random.default_rng(4); [K.box((g.normal(0,.004),g.normal(0,.008),.0075+i*.0122),(.150-.006*(i%3),.222-.010*((i+1)%3),.0114),rotz(g.normal(0,.035)),.0022,CLOTH,a=.13*i) for i in range(6)]            # old letters below the receipts, so that these lie just under the rim
    mkm(c,'tin',K,[*M[:11],M[11],BOXM[0]])
BOXM=[None]
def tin_lid(c,M):
    """zero point: on the hinge at the back; closed it reaches along -x. One pressed sheet with round edges, its rim goes 7 mm over the box, at the hinge it is cut short"""
    K=MK(); w,l,o,z0=.1908,.2758,(-.0925,0,0),.0131; zb=lambda d:lambda P:-.007+d+.0088*np.clip((P[:,0]-.073)/.0127,0,1)
    F=[(.0185,.0121,.5),(.0165,.0120,.5),(.0140,.0111,.5),(.0125,.0109,.5),(.0046,.0109,.5),(.0030,.0104,.5),(.0018,.0092,.5),(.0011,.0074,.5),(.0010,.0060,.5),(.0010,zb(0),.66),(.0004,zb(-.0004),.80),(0,zb(.0002),.80),(0,.0074,.62),(.0003,.0090,.74),(.0012,.0106,.82),(.0026,.0116,.80),(.0044,.0119,.62),(.0125,.0119,.5),(.0140,.0121,.55),(.0165,.0130,.68),(.0185,.0131,.56),(.0300,.0131,.5)]
    pressed(K,o,np.eye(3),w,l,.0042,F,12); lath(K,(0,0,0),(0,1,0),[(-l/2+.022,.0024),(l/2-.022,.0024)],12,STEEL,.0002)
    pressed(K,(-.1879,0,-.0030),PLATE,.034,.024,.003,[(0,0,.6),(0,.0008,.7),(.0005,.0013,.8),(.0025,.0016,.6)],BRASS)          # the hasp over the lock
    for s in(-1,1): lath(K,(-.0925,s*.034,z0),Z,[(-.0002,.0078),(.0010,.0078),(.0016,.0064),(.0016,0)],24,BRASS,.0003); K.cyl((-.0925,s*.0292,z0+.0046),(-.0925,s*.0388,z0+.0046),.0036,16,m=BRASS)
    R=[]                                                                             # the folding handle lies on the lid, its ends stick in the two eyes
    for a,b,q in(((0,.034),None,0),((0,.0435),((0,1),(-1,0)),.0035),((-.030,.0435),((-1,0),(0,-1)),.013),((-.030,-.0435),((0,-1),(1,0)),.013),((0,-.0435),((1,0),(0,1)),.0035),((0,-.034),None,0)):
        if b is None: R.append(np.array([a],float)); continue
        d1,d2=np.array(b,float); f=np.linspace(0,math.pi/2,9)[:,None]; m=np.array(a)-d1*q+d2*q; R.append(m-d2*q*np.cos(f)+d1*q*np.sin(f))
    R=np.concatenate(R); K.tube(np.stack([-.0925+R[:,0],R[:,1],z0+.0046+R[:,0]/.030*.0014],1),.0027,12,BRASS); mkm(c,'lid',K,[*M[:11],M[11],BOXM[0]])
PLATE=np.array([[0,0,-1.],[-1.,0,0],[0,1.,0]])                                       # a plate on the front of the box: right, up, out as columns
def pressed(K,o,A,w,h,r,prof,m,q=5):
    """pressed sheet: rounded rectangles one after the other. prof: (how far inside the outline, how high - number or function of the points -, how much rubbed)"""
    n=q+1; e=[(.03,.06,.10,.5),(.25,.5,.75),(.5,.90,.94,.97),(.25,.5,.75)]; o=np.asarray(o,float); V=[];C=[]
    for i,z,cv in prof:
        P=rrect(w-2*i,h-2*i,max(r-i,.0003),q); P=np.concatenate([np.concatenate([P[k*n:(k+1)*n],P[(k+1)*n-1]+(P[(k+1)*n%(4*n)]-P[(k+1)*n-1])*np.array(e[k])[:,None]]) for k in range(4)]); z=z(P) if callable(z) else np.full(len(P),float(z)); V.append(o+P[:,:1]*A[:,0]+P[:,1:]*A[:,1]+z[:,None]*A[:,2]); C+=[cv]*len(P)
    N=len(V[0]); k=len(V); j=np.arange(N); g=(j+1)%N; c0=k*N; Q=[np.stack([i*N+j,i*N+g,(i+1)*N+g,(i+1)*N+j],1) for i in range(k-1)]+[np.stack([g,j,j*0+c0,j*0+c0],1),np.stack([(k-1)*N+j,(k-1)*N+g,j*0+c0+1,j*0+c0+1],1)]
    K.add(np.concatenate([*V,[V[0].mean(0),V[-1].mean(0)]]),np.concatenate(Q),m); K.mark(cav=np.array(C+[prof[0][2],prof[-1][2]])); return K
def tin_papers(c,paper):
    """receipts with a paper band round them, in the tin. Zero point like the box"""
    for i,(n,dx,dy,z,a) in enumerate((('rec3',.0,.006,.076,.05),('rec2',.003,-.004,.080,-.03),('rec1',-.004,.003,.084,.06),('rec0',-.002,-.002,.089,-.05))): A=np.stack([rotz(a-math.pi/2)@X,rotz(a-math.pi/2)@Y,Z],1); sheet_of(c,'receipt%d'%i,(dx,dy,z),A,.205,.139,paper,uvs(n),lambda p,q,i=i:(0,0,.004*math.sin(p*3+i)+.010*(p-.5)**2*(1+i*.4)))
    u=uvs('band'); A=np.stack([rotz(-math.pi/2+.03)@Y,-(rotz(-math.pi/2+.03)@X),Z],1); X0=[];T=[]; k=26; L=.149
    for i in range(k+1):                                                             # the band goes over the sheets and round their edges
        f=i/k*(L+.028)-(L+.028)/2; x=max(-L/2,min(L/2,f)); z=.0864-max(0,abs(f)-L/2)*.9
        for s in(-1,1): q=rotz(.03)@np.array([x,s*.0145,0]); X0.append((q[0],q[1],z)); T.append((u[0]+(u[2]-u[0])*(.0+.62*(1-i/k)),u[1] if s>0 else u[3]))
    f=np.array([(2*i,2*i+2,2*i+3,2*i+1) for i in range(k)]); X0=np.array(X0); T=np.array(T); n=len(X0); emit(c,'band',np.concatenate([X0,X0-[0,0,.0004]]),np.concatenate([f,f[:,::-1]+n]),[paper],None,np.concatenate([T,T])[np.concatenate([f,f[:,::-1]+n])],crease=180)
def tin_shelf(c,W,M):
    """the shelf below the window of the east wall"""
    P=PK({0:'weathered_planks',1:'rough_wood'}); K=MK()
    for i,x in enumerate((3.585,3.785)): P.bar((x,-3.36,SHELF_Z),(x,-1.66,SHELF_Z),.196 if i==0 else .19,.028,Z,0,bev=.003,seg=.25,rough=.0014,bow=.004)
    for y in(-3.15,-1.85): P.bar((3.90,y,SHELF_Z-.034),(3.50,y,SHELF_Z-.034),.05,.040,Z,1); P.bar((3.99,y,SHELF_Z+.01),(3.99,y,1.95),.07,.05,(-1,0,0),1); P.bar((3.96,y,1.955),(3.56,y,SHELF_Z-.055),.045,.045,Z,1)
    puk(c,'tin_shelf',P,W); mkm(c,'x',K,M) if K.n else 0
# ---- lamps
SHADES=dict(l1=((0,-1.08,3.74),'cable',4.38),l6=((.55,-3.24,3.60),'cable',4.38),l2=((-1.95,4.32,3.30),'wall_n',4.95),l3=((2.55,3.24,3.36),'cable',4.38),l4=((-2.45,1.08,3.36),'cable',4.38),l5=((0,-6.06,3.86),'wall_s',-5.70))
def lamps(c,M,white):
    """enamel shades with sockets; bulbs are models of their own"""
    K=MK(); mats=[*M[:11],M[11],white]
    for n,((x,y,z),kind,e) in SHADES.items():
        o=np.array([x,y,z]); r=.165 if n!='l5' else .185; pr=[(.020,r),(.026,r+.004),(.030,r+.002),(.032,r-.006),(.055,r-.040),(.085,r-.090),(.098,.045),(.104,.038),(.150,.036),(.156,.030),(.158,.012)]; inn=[(p[0]-.0016,max(p[1]-.0022,.002)) for p in pr[2:8]][::-1]
        if n!='l1': lath(K,o,Z,pr,56,GREEN,.0015,.9); K.lathe(o,Z,[(.104,0),*inn[:1],*inn,(.0265,r+.0005),(.0215,r-.0006),(.020,r)],56,12); K.mark(cav=.5)
        else: lath(K,o,Z,[(.098,0),(.098,.0235),(.112,.0235),(.120,.017),(.146,.0125),(.152,.0060),(.152,0)],28,BLACK,.001)                              # the one over the slip is a bare bulb: it lights the hull above it and the rafters
        lath(K,o,-Z,[(-.103,.0225),(-.070,.0225),(-.066,.0245),(-.052,.0245),(-.050,.0165)],28,CHINA,.0008)
        if kind=='cable':
            K.tube(np.array([o+[0,0,.150],o+[.002,0,(e-z)*.5+.08],[x,y,e+.02]]),.0036,8,RUBBER); lath(K,(x,y,e),-Z,[(-.004,.0),(-.004,.034),(.010,.034),(.022,.020),(.030,.008)],26,CHINA,.0014)
        else:
            s=1 if kind=='wall_n' else -1; w=np.array([x,e,z+.20]); K.tube(way([o+[0,0,.150],o+[0,0,.235],np.array([x,y+(e-y)*.45,z+.265]),w],.07),.0098,14,BLACK); lath(K,w,-Y*s,[(-.006,.044),(.004,.044),(.008,.036),(.012,.013),(.030,.0125)],30,BLACK,.002); [bolt(K,w-Y*s*.003+[a*.030,0,b*.030],-Y*s,.003,washer=False) for a,b in((-.7,-.7),(.7,.7),(-.7,.7),(.7,-.7))]
    # cables along the beams, on little rollers of porcelain
    def line(P,every=.55,n=(0,0,-1),two=True):
        P=np.asarray(P,float); n=unit(n)
        for a,b in zip(P[:-1],P[1:]):
            d=unit(b-a); s=np.cross(d,n)*.011; L=np.linalg.norm(b-a); m=max(int(L/every),1)
            for q in((-1,1) if two else (0,)):
                R=[]
                for i in range(m): p0,p1=a+(b-a)*i/m,a+(b-a)*(i+1)/m; R+=[p0+(p1-p0)*t+s*q-n*0+np.array([0,0,-.010*4*t*(1-t)]) for t in(0,.25,.5,.75)]
                K.tube(np.array(R+[b+s*q]),.0026,6,CLOTH)
            for i in range(m+1): p=a+(b-a)*i/m; lath(K,p-n*.022,n,[(0,.0125),(.006,.0125),(.010,.0085),(.014,.0085),(.018,.0125),(.024,.0125),(.027,.008),(.027,0)],16,CHINA,.0008)
    zc=4.38-.024
    line([(-3.90,1.08,zc),(-2.45,1.08,zc),(-.2,1.08,zc)]); line([(1.9,3.24-.0,zc),(2.55,3.24,zc),(3.9,3.24,zc)]); line([(-3.88,3.24,zc),(-1.95,3.24,zc)]); line([(3.9,-3.24,zc),(.55,-3.24,zc)]); line([(1.90,-1.08,zc),(.05,-1.08,zc),(-3.0,-1.08,zc)]); line([(3.98,-5.2,4.36),(3.98,-1.08,4.36),(3.98,3.2,4.36)],n=(0,0,-1),every=.72)
    mkm(c,'lamps',K,mats)
def bulbs(c,glass,M,glow_m=None):
    """six frosted bulbs; glow_m: they shine"""
    K=MK(); V=[];F=[]; n0=0
    for n,((x,y,z),kind,e) in SHADES.items():
        pr=[(-.052,.0125),(-.040,.0135),(-.026,.020),(-.010,.0285),(.008,.030),(.022,.0255),(.030,.0155),(.0335,.004),(.0338,0)]; k=26; t=np.arange(k)*2*np.pi/k; v=np.concatenate([np.stack([x+r*np.cos(t),y+r*np.sin(t),0*t+z+.012-h],1) for h,r in pr]); a,b=divmod(np.arange((len(pr)-1)*k),k); f=np.stack([a*k+b,(a+1)*k+b,(a+1)*k+(b+1)%k,a*k+(b+1)%k],1); V.append(v); F.append(f+n0); n0+=len(v); o=np.array([x,y,z+.012]); lath(K,o,Z,[(.036,.0132),(.062,.0132)],20,BRASS,.0004)
    mkm(c,'caps',K,M)
    v=np.concatenate(V); emit(c,'bulbs',v,np.concatenate(F),[glow_m or glass],None,None,None if glow_m else dict(a=np.repeat(np.arange(6)*.21,len(v)//6),cav=np.full(len(v),.5),wet=np.zeros(len(v))),crease=180)
    p=np.array([BOARD[0]+.026,BOARD[1],BOARD[2]+.235]); L=MK(); (lath(L,p,X,[(0,.009),(.004,.010),(.014,.0095),(.022,.006),(.024,0)],18,0,.0006)); mkm(c,'pilot',L,[glow_m or RINGR[0]])
# ---- webs
def webs(c,mat):
    g=np.random.default_rng(31); D=[]
    for y in TIES:
        for s in(-1,1): D+=[((s*4.02,y+.10,4.37),(-s*g.uniform(.5,.85),0,0),(0,0,-g.uniform(.45,.8)),int(g.integers(0,2))),((s*2.06,y+.09,4.61),(-s*g.uniform(.5,.9),0,0),(0,0,g.uniform(.4,.75)),int(g.integers(0,2)))]
    D+=[((-3.78,4.98,3.37),(.75,0,0),(0,-.70,0),0),((3.78,4.98,3.36),(-.8,0,0),(0,0,-.75),1),((3.77,4.97,3.38),(0,-.85,0),(0,0,-.6),0),((-3.78,4.97,3.33),(0,-.7,0),(0,0,-.65),1),((-3.77,-5.06,4.35),(.9,0,0),(0,0,-.75),0),((3.77,-5.06,4.35),(-.8,0,0),(0,0,-.8),1),((4.04,-2.55,3.30),(0,.42,0),(0,0,-.40),0),((-4.04,-1.78,3.30),(0,-.45,0),(0,0,-.42),1),
        ((-.70,1.10,4.36),(1.35,0,0),(0,0,-.55),2),((-.65,3.26,4.36),(1.30,0,0),(0,0,-.50),2),((-2.6,-3.15,4.58),(1.5,0,0),(0,0,-.62),2),((1.4,-3.16,4.58),(1.5,0,0),(0,0,-.55),2),((-3.60,1.02,2.98),(.0,.62,0),(0,0,-.40),2),((3.42,2.36,2.90),(0,1.0,0),(0,0,-.36),2),((-3.3,4.92,3.09),(1.1,0,0),(0,0,-.42),2),((1.80,4.93,2.10),(.0+.45,0,0),(0,-.02,-.42),2),
        ((-1.10,5.20,4.60),(.95,0,0),(0,0,.80),0),((1.10,5.20,4.60),(-.95,0,0),(0,0,.80),1),((-3.72,-.20,3.30),(.55,0,0),(0,.60,0),3),((.06,1.17,5.6),(.8,0,0),(0,0,.8),0),((-.06,3.33,5.6),(-.8,0,0),(0,0,.8),1),((2.2,1.17,4.62),(.9,0,0),(0,.0,.75),0),((-2.2,-.98,4.62),(-.9,0,0),(0,0,.75),1),((.72,3.30,3.80),(.02,0,.56),(.75,0,.50),3),((-3.40,4.38,1.80),(.6,0,0),(0,0,-.5),1),((3.46,4.50,1.60),(0,-.8,0),(0,0,-.36),1)]
    for i,(p,a,b,w) in enumerate(D): web(c,mat,p,a,b,w,seed=i)
# ---- lock, exhaust outside, signs
def padlock(c,M,new):
    """the new lock. Zero point: middle of its body; it hangs in the staple of the gate"""
    K=MK(); A=np.stack([X,Z,-Y],1); cast(K,(0,.0112,0),[(0,.050,.043,.0055),(.0224,.050,.043,.0055)],11,.0022,ax=A,q=6); cast(K,(0,-.0113,-.001),[(0,.040,.030,.004),(.0007,.039,.029,.004)],11,.0003,ax=A,q=5)
    s=.0145; K.tube(np.concatenate([[(-s,0,.012),(-s,0,.040)],[(-s*math.cos(t),0,.0485+s*math.sin(t)) for t in np.linspace(.0,math.pi,17)],[(s,0,.040),(s,0,.012)]]),.0040,16,STEEL); K.mark(cav=.5); [lath(K,(q,0,.0212),Z,[(0,.0062),(.0012,.0058),(.0012,.0042)],18,STEEL,.0003) for q in(-s,s)]; lath(K,(0,0,-.0213),-Z,[(0,.0085),(.0008,.0080),(.0008,.0)],22,STEEL,.0002); K.box((0,0,-.0223),(.0085,.0014,.0006),None,.0001,RUBBER); mkm(c,'lock',K,[*M[:11],new])
def silencer(c,M):
    """the exhaust outside, held by two straps"""
    K=MK(); x=-4.60; z=EXZ; P=way([(-3.80,EXY,z),(x,EXY,z),(x,EXY+.30,z)],.08,9); K.tube(even(P,.012),.0265,22,RUST); K.mark(cav=.5); lath(K,(-4.315,EXY,z),-X,[(0,.090),(.003,.090),(.005,.036),(.022,.034)],36,RUST,.001); lath(K,(x,EXY+.26,z),Y,[(0,.026),(.004,.034),(.03,.040),(.05,.082),(.058,.088),(.50,.088),(.508,.082),(.53,.038),(.555,.030),(.560,.026)],40,RUST,.003); Q=way([(x,EXY+.80,z),(x,EXY+1.02,z),(x-.16,EXY+1.14,z-.05)],.09,9); K.tube(even(Q,.012),.0240,22,RUST); lath(K,Q[-1],Q[-1]-Q[-2],[(-.004,.0245),(0,.0245),(0,.021),(-.05,.021),(-.05,0)],22,RUBBER,.0006)
    for y in(EXY+.36,EXY+.70):
        t=np.linspace(0,2*math.pi,41); K.sweep([(-.014,-.0012),(.014,-.0012),(.014,.0012),(-.014,.0012)],[(np.array([x+.0895*math.cos(a),y,z+.0895*math.sin(a)]),Y,np.array([math.cos(a),0,math.sin(a)])) for a in t],BLACK); K.box((-4.42,y,z+.098),(.27,.030,.006),None,.001,BLACK); K.box((-4.305,y,z+.098),(.012,.10,.10),None,.002,BLACK); [bolt(K,(-4.311,y+s*.033,z+.098+s*.03),-X,.006,RUST) for s in(-1,1)]
    mkm(c,'silencer',K,M)
def enamel_sign(c,M,mat,p,n,w,h,name,tilt=0.):
    """a sign of enamel: bent sheet with holes and screws"""
    p,n=np.asarray(p,float),unit(n); r=unit(np.cross(Z,n)); u=np.cross(n,r); ca,sa=math.cos(tilt),math.sin(tilt); r2,u2=r*ca+u*sa,u*ca-r*sa; sheet_of(c,'sign_'+name,p,np.stack([r2,u2,n],1),w,h,mat,uvs(name),lambda a,b:(0,0,.008-.020*(a-.5)**2-.014*(b-.5)**2),back=True); K=MK(); [lath(K,p+r2*s*(w/2-w*.045)+u2*q*(h/2-h*.11)+n*.0010,n,[(0,.0075),(.0025,.0065),(.004,0)],14,RUST,.0008) for s in(-1,1) for q in(-1,1)]; mkm(c,'screws_'+name,K,M)
LAY=rotx(math.pi/2)                                                                  # lays an upright scan on its flat side
def things(c,which):
    """scanned objects of Poly Haven (CC0): asset, place, turn, further words for scan()"""
    for a,p,t,*k in which: scan(c,a,p,turn=t,**(k[0] if k else {}))
def tilt(lean,turn=0.):
    """axis for something that leans: lean degrees against the direction turn (0: towards +y)"""
    return rotz(math.radians(turn))@rotx(-math.radians(lean))
TOOLS=[('bench_vice_01',(-1.12,4.42,1.88),180),('hand_plane_no4',(-2.42,4.63,1.88),16),('metal_toolbox',(-3.12,4.70,1.88),6),('small_oil_can_01',(-1.86,4.66,1.88),38),('oil_tin',(-1.52,4.83,1.88),12),('brass_blowtorch',(-.80,4.80,1.88),205),('screwdrivers_02',(-2.02,4.50,1.88),62),('pliers',(-1.60,4.58,1.889),0,dict(axis=rotz(.6)@LAY,tint=(.34,.24,.24))),
       ('handsaw_wood',(-2.28,4.925,2.865),90),('rusted_hacksaw',(-2.30,4.925,2.665),0),('vintage_hand_drill',(-2.62,4.868,2.13),0),('adjustable_wrench',(-2.22,4.928,2.36),0),('cross_pein_hammer',(-1.72,4.93,2.66),0),('wooden_hammer_01',(-1.50,4.93,2.66),0),('hatchet',(-1.28,4.93,2.68),90),('pipe_wrench',(-1.06,4.925,2.58),0),('crowbar_01',(-.83,4.925,2.47),90),
       ('wooden_crate_01',(-2.92,4.63,1.300),2,dict(tint=(.66,.66,.70))),('oil_tin',(-2.15,4.60,1.300),70),('can_rusted',(-1.95,4.70,1.300),10),('can_rusted',(-1.80,4.56,1.300),130),('metal_jug',(-1.42,4.66,1.300),50)]
FLOOR=[('wine_barrel_01',(.42,4.54,1.0),30,dict(tint=(.50,.56,.66))),('metal_jerrycan',(-2.68,.24,1.0),72,dict(tint=(.52,.40,.38))),('wooden_stool_01',(-2.86,3.90,1.0),20),('wooden_crate_02',(-3.42,-3.72,1.0),91,dict(tint=(.52,.56,.64))),('wicker_basket_01',(-3.44,-3.98,1.46),20),('wooden_bucket_02',(3.32,-.62,1.0),20,dict(tint=(.62,.66,.74))),('wooden_broom',(1.02,4.60,1.0),0,dict(axis=tilt(9,-4))),('rusted_spade_01',(.98,4.74,1.0),0,dict(axis=tilt(6,-14))),
       ('wooden_bucket_01',(-2.62,-4.42,1.0),60,dict(tint=(.64,.68,.74))),('hand_truck',(3.42,-4.45,1.0),-90)]
ONSHELF=[('Lantern_01',(3.64,-1.92,2.214),20),('oil_tin',(3.63,-3.16,2.214),80),('can_rusted',(3.62,-2.94,2.214),0)]
ONLOFT=[('wicker_basket_02',(-.75,-4.6,4.632),30),('wooden_crate_01',(.62,-4.75,4.632),8,dict(tint=(.66,.66,.70))),('wooden_bucket_01',(-3.55,-3.62,4.632),10,dict(tint=(.64,.68,.74)))]
def anchor(K,R,t):
    """an old iron anchor: its crown at the zero point, the shank upwards, the arms along x"""
    Q=MK(); z=np.linspace(0,1.02,16); Q.tube(np.stack([0*z,0*z,z],1),np.linspace(.027,.019,16),20,RUST); a=np.linspace(-1.05,1.05,29); r0=.40; arm=np.stack([r0*np.sin(a),0*a,r0-r0*np.cos(a)],1); Q.tube(arm,.029-.015*np.abs(a/1.05)**1.4,18,RUST); lath(Q,(0,0,.035),X,[(-.05,.0),(-.045,.030),(0,.040),(.045,.030),(.05,0)],20,RUST,.002)
    for s in(-1,1):
        q=.86*s; p=np.array([r0*math.sin(q),0,r0-r0*math.cos(q)]); d=np.array([math.cos(q),0,math.sin(q)])*s; n=np.array([-math.sin(q),0,math.cos(q)]); O_=[(-.115,.010),(-.075,.062),(.0,.080),(.055,.062),(.125,.004),(.125,-.004),(.055,-.062),(.0,-.080),(-.075,-.062),(-.115,-.010)]; m=len(O_); v=np.array([p+d*u+Y*w+n*(h+.02*(w/.08)**2) for h in(.014,.024) for u,w in O_]+[p+d*.0+n*.014,p+d*.0+n*.024]); i=np.arange(m); e=(i+1)%m; f=np.concatenate([np.stack([e,i,m+i,m+e],1),np.stack([i,e,np.full(m,2*m),np.full(m,2*m)],1),np.stack([m+e,m+i,np.full(m,2*m+1),np.full(m,2*m+1)],1)]); f=f if s>0 else np.concatenate([f[:m,::-1],f[m:,[1,0,2,3]]]); Q.add(v,f,RUST)
    y=np.linspace(-.44,.36,14); st=np.stack([0*y,y,0*y+.90],1); Q.tube(way(np.concatenate([st,[(0,.44,.90),(0,.44,1.02)]]),.05),.0125,16,RUST); [lath(Q,c0,Z,[(-.024,0),(-.021,.012),(-.012,.021),(0,.024),(.012,.021),(.021,.012),(.024,0)],18,RUST,.001) for c0 in((0,-.45,.90),(0,.44,1.03))]; lath(Q,(0,0,.90),Y,[(-.035,.018),(-.035,.026),(.035,.026),(.035,.018)],20,RUST,.002); t_=np.linspace(0,2*math.pi,33)[:-1]; Q.tube(np.stack([.05*np.cos(t_),0*t_,1.045+.05*np.sin(t_)],1),.0085,12,RUST,close=True); K.into(Q,R,t)
def east(c,W,M,rp):
    """what lies along the east wall: an anchor, spare boards, a coil of heavy rope"""
    K=MK(); P=PK({0:'weathered_planks',1:'rough_wood'}); anchor(K,rotz(1.57)@rotx(.30),(3.40,-1.32,1.030)); g=np.random.default_rng(15)
    for i,(x,z,y0,y1,w) in enumerate(((3.51,1.016,-.24,2.16,.20),(3.70,1.016,-.12,2.05,.17),(3.52,1.047,-.18,1.86,.22),(3.69,1.047,-.27,2.20,.16),(3.60,1.078,-.05,2.02,.19))): P.bar((x,y0,z),(x+g.normal(0,.012),y1,z+.001),w,.029,Z,int(i==3),bev=.003,seg=.4,rough=.0013,bow=.004)
    coil_of_rope(K,(3.56,.30,1.094),.205,.0145,6,10,seed=9,lay=2.2); coil_of_rope(K,(3.565,.305,1.150),.150,.0145,4,10,seed=10,lay=1.6); rope(K,curve([(3.56-.20,.32,1.112),(3.30,.52,1.055),(3.36,.82,1.018),(3.20,1.02,1.016)],.02),.0145,10,6)
    mats=[*M]; mats[10]=rp; mkm(c,'anchor',K,mats[:11],crease=50); puk(c,'boards',P,W)
RA,RB='rock_moss_set_01','rock_moss_set_02'                                          # rocks 1 to 6 and 7 to 13
ROCKS=[(RA,'rock01$',-1.70,-6.46,-0.44,72,0.36),(RA,'rock02$',-2.86,-6.16,-0.32,140,0.44),(RA,'rock03$',-3.84,-6.10,-0.31,250,0.56),(RA,'rock04$',-2.20,-7.36,-0.61,310,0.40),(RB,'rock07$',-3.46,-7.14,-0.57,80,0.95),(RB,'rock08$',-4.86,-5.56,-0.21,200,1.15),(RA,'rock05$',-5.56,-4.70,0.11,95,0.50),(RB,'rock13$',-6.30,-5.25,-0.10,20,0.60),(RB,'rock10$',-5.05,-6.95,-0.53,30,0.80),(RB,'rock09$',5.02,-4.92,-0.11,60,0.95),(RB,'rock10$',5.92,-3.86,-0.14,170,0.66),(RA,'rock06$',4.98,-3.98,0.30,15,0.36),(RA,'rock03$',7.35,-3.70,-0.04,115,0.50),(RB,'rock11$',-5.32,-2.72,1.08,30,0.55),(RB,'rock12$',5.38,-1.42,1.76,215,0.62),(RB,'rock13$',-5.42,1.90,3.76,120,0.52),(RA,'rock02$',5.40,2.60,2.75,75,0.34),(RA,'rock04$',1.55,6.72,3.05,190,0.36),(RB,'rock12$',-2.05,6.80,3.67,40,0.60)]
def rocks(c):
    """boulders at the foot of the front wall, where one can step from the shallow water onto the slip, and in the scree beside the walls"""
    for a,o,x,y,z,t,k in ROCKS: scan(c,a,(x,y,z),turn=t,size=k,only=o,tint=(.74,.83,.93))                  # the scans are brown, the rock of this valley is grey
PLANTS=[('fern_02',k+'$',x,y,z,t,s_) for k,x,y,z,t,s_ in(('a',-4.78,-2.05,1.15,10,1.0),('b',-4.86,-0.35,1.64,130,1.0),('c',-4.98,0.95,2.12,250,1.1),('d',-4.80,3.05,2.62,60,1.0),('a',-4.98,4.35,2.93,200,1.1),('b',-2.70,6.12,3.11,20,1.0),('c',-0.60,6.36,3.08,150,1.0),('d',2.75,6.10,3.12,300,1.1),('b',4.78,4.20,2.90,80,1.0),('a',4.95,1.55,2.22,190,1.0),('c',4.86,-0.40,1.61,320,1.0),('d',4.98,-2.60,0.86,45,0.9),('a',5.22,-3.10,0.64,265,1.0),('d',-5.10,-2.10,1.74,100,0.8),('d',-4.72,1.85,2.30,170,0.8),('a',3.62,6.45,3.03,30,0.9))]+[('dry_branches_medium_01','_a$',-4.86,-1.30,1.48,8,1.),('dry_branches_medium_01','_b$',0.70,6.10,3.11,82,1.),('dry_branches_medium_01','_c$',4.86,3.35,2.67,-6,1.)]
def plants(c,model):
    """ferns and dead branches in the damp strip between the walls and the hill, a tyre as fender"""
    for a,o,x,y,z,t,k in PLANTS: scan(c,a,(x,y,z),turn=t,size=k,only=o)
def fenders(c,M,rp):
    """two old tyres on ropes at the side of the stage where boats lie"""
    from st_boathouse_shell import STX,STZ; K=MK(); x=STX[0]-.105
    for y,t in((-8.05,6),(-10.95,-9)):
        scan(c,'old_tyre',(x,y,STZ-.80),axis=rotx(math.radians(t))@rotz(math.pi/2)); zt=STZ-.80+.555
        for d in(-.07,.07): rope(K,way([(x+.02,y+d*.6,zt-.10),(x-.075,y+d*.7,zt-.03),(x-.02,y+d,zt+.09),(x+.045,y+d,STZ-.02),(x+.075,y+d,STZ+.012),(x+.36,y+d*1.2,STZ+.012)],.04),.0095,10,6)
        K.tube(way([(x+.36,y-.11,STZ-.01),(x+.36,y-.11,STZ+.026),(x+.36,y+.11,STZ+.026),(x+.36,y+.11,STZ-.01)],.018),.007,10,RUST)
    mats=[*M]; mats[10]=rp; mkm(c,'fenders',K,mats[:11],crease=50)
