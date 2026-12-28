"""what stands and hangs in the cave besides rock and track: hangers of the main wire, the dead wire of the siding, the hand lever of the points and the pipe that runs from it to the gate, the old buffer stop, the pits of the cables, the post with its plate.
All in the frame MC (places beside the lines with path()), moving parts in their own axes"""
from st_siding_base import *
from geo import Kit
from st_siding_track import right_out,loft,bolt,path,ground_height,bed_top,Z3,G
from st_siding_gate import plate,circle,R3,turn,rivet
MAIN=[260.68,268.68,276.68,284.68,292.68]; DEAD=[264.4,272.7,280.7,288.7,296.4]; HZ=4.95       # metres of the hangers; height of the wire
LEVER=(255.03,-2.42)                                                                   # the hand lever: metre, beside the main line
class Roof:
    """height of the broken roof above a point, taken from the finished rock"""
    def __init__(s,C): s.v=np.concatenate([v[v[:,2]>np.median(v[:,2])] for v,f,L in C.values()]); s.t=cKDTree(s.v[:,:2])
    def __call__(s,p): i=s.t.query_ball_point(np.asarray(p)[:2],.10); z=s.v[i,2]; z=z[z>p[2]-.4]; return float(z.min()) if len(z) else p[2]+1.6
def frame(way,u): r=way.right(u)@MC[:,:3]; return r,np.cross(Z3,r)
def hanger(K,roof,way,u,n=0.,old=False,g=None):
    """cross arm with a bell insulator under it, two rods up into the rock with their plates and nuts, like those of the main tunnel, only longer"""
    r,a=frame(way,u); B0=np.stack([r,a,Z3],1); c=path(way,np.array([u]),n,HZ)[0]; o=lambda x,y,z:c+r*x+a*y+Z3*z
    K.box(o(0,0,.360),(.96,.055,.055),B0,bev=.004,m=0); K.box(o(0,0,.145),(.150,.090,.050),B0,bev=.006,m=0); K.lathe(o(0,0,.17),Z3,[(0,.0),(0,.022),(.016,.024),(.022,.060),(.042,.062),(.050,.026),(.062,.026),(.070,.058),(.090,.060),(.098,.026),(.112,.026),(.120,.046),(.138,.046),(.146,.022),(.172,.020)],30,m=1)
    K.box(o(-.0,0,.105),(.035,.10,.035),B0,bev=.004,m=0); [K.box(o(s*.012,0,.055),(.006,.075,.085),B0,bev=.0015,m=0) for s in(-1,1)]; K.cyl(o(-.028,0,.062),o(.028,0,.062),.006,8,m=0)
    for s in(-1,1):
        p=o(s*.42,0,.30); t=roof(p); K.cyl(p,np.array([p[0],p[1],t+.14]),.0125 if old else .0135,14,m=0); [K.cyl(p+Z3*z,p+Z3*(z+.018),.026,6,m=0) for z in(.012,.092)]; q=np.array([p[0],p[1],t]); K.box(q-Z3*.030,(.14,.14,.012),B0,bev=.002,m=0); K.cyl(q-Z3*.058,q-Z3*.036,.026,6,m=0)
        [K.cyl(q+r*x+a*y-Z3*.055,q+r*x+a*y+Z3*.05,.007,8,m=0) for x in(-.05,.05) for y in(-.05,.05)]
    if roof(o(0,0,1.))-o(0,0,0)[2]>1.7:                                                # a tie between long rods
        p,q=o(-.42,0,.52),o(.42,0,1.36); K.tube([p,q],.007,8,m=0); K.tube([o(.42,0,.52),o(-.42,0,1.36)],.007,8,m=0); K.box(o(0,0,1.42),(.90,.05,.006),B0,bev=.001,m=0)
def wires(C):
    """hangers of both wires and the dead wire of the siding from its anchor in the roof to the rock above the gate. Slots: iron, porcelain, wire, old iron"""
    roof=Roof(C); K=Kit(); [hanger(K,roof,RAIL,u) for u in MAIN]; D=Kit(); [hanger(D,roof,SIDE,u,0.,True) for u in DEAD]
    # the wire: hangs a little between the hangers, crosses the main wire at the points
    a0=path(RAIL,np.array([253.6]),.62,HZ+.33)[0]; P=[a0]; x=[258.0]+DEAD; at_=lambda u,z,n=0.:path(SIDE,np.array([u]),n,HZ+z)[0]; P.append(at_(257.9,.055,.10)); 
    for i,(u,w) in enumerate(zip(DEAD,DEAD[1:]+[298.6])):
        P.append(at_(u,.0)); m=(u+w)/2; [P.append(at_(u+(w-u)*t,-.085*4*t*(1-t))) for t in(.25,.5,.75)]
    end=at_(298.6,.10); P.append(end); q=np.array(P); S=[]
    for a,b in zip(q[:-1],q[1:]): S+=[a+(b-a)*t for t in np.linspace(0,1,7)[:-1]]
    D.tube(np.array(S+[end]),.0058,8,m=2)
    # both ends: two insulators, a turnbuckle, an eye in the rock
    def anchor(p,q_):
        d=q_-p; L=np.linalg.norm(d); d/=L; s=np.cross(d,Z3); s/=np.linalg.norm(s); D.cyl(p-d*.02,p+d*.10,.013,10,m=0); D.tube([p+d*.08,p+d*L*.40],.005,8,m=0)
        for k in(.12,.30): c=p+d*L*k; D.lathe(c-d*.07,d,[(0,.0),(0,.020),(.014,.022),(.022,.050),(.040,.054),(.050,.028),(.064,.028),(.074,.054),(.092,.050),(.102,.022),(.126,.020),(.127,.0)],26,m=1)
        c=p+d*L*.55; [D.box(c+s*e*.022,(.20,.008,.016),R3(d,s),bev=.002,m=0) for e in(-1,1)]; [D.box(c+d*e*.10,(.024,.052,.020),R3(d,s),bev=.003,m=0) for e in(-1,1)]; D.tube([p+d*L*.38,p+d*L*.62],.006,8,m=0); D.tube([p+d*L*.60,q_-d*.05],.006,8,m=0); t=np.linspace(0,2*np.pi,20,endpoint=False); D.tube(np.stack([q_+d*(.028*math.cos(e)-.03)+Z3*.028*math.sin(e) for e in t]),.008,8,m=0,close=True); D.cyl(q_-d*.005,q_+d*.12,.011,10,m=0); D.lathe(q_+d*.012,-d,[(0,.0),(0,.055),(.007,.055),(.009,.0)],20,m=0)
    w=back(MC,times(MG,(0.10,-.02,6.02))); anchor(end,w); t=a0.copy(); r=roof(np.r_[a0[:2],a0[2]]); u_=path(RAIL,np.array([252.75]),.70,HZ+.0)[0]; anchor(a0,np.array([u_[0],u_[1],min(roof(u_),a0[2]+.55)+.01]))
    return right_out(K),right_out(D)
# ---- the hand lever of the points
def lever_stand():
    """cast stand of the lever, frame MC: on the long ends of two sleepers"""
    K=Kit(); u,n=LEVER; r,a=frame(RAIL,u); a2=RAIL.ahead(u)@MC[:,:3]; up=np.cross(r,a2); B0=np.stack([r,a2,up],1); c=path(RAIL,np.array([u]),n,-.157)[0]; o=lambda x,y,z:c+r*x+a2*y+up*z
    K.box(o(0,0,.011),(.34,.86,.022),B0,bev=.004,m=0); [bolt(K,o(x,y,.022),up,.012,.045,0,.021) for x in(-.13,.13) for y in(-.375,-.245,.245,.375)]
    prof=np.array([(-.15,.022),(.15,.022),(.13,.06),(.055,.27),(.050,.31),(.030,.335),(-.030,.335),(-.050,.31),(-.055,.27),(-.13,.06)])
    for y in(-.115,.115): plate(K,prof,[circle(.024,18,(0,.285)),np.array([(-.075,.075),(.075,.075),(.028,.225),(-.028,.225)])],o(0,y,0),r,up,.020,m=0,h=.06); K.lathe(o(0,y-.018,.285),a2,[(0,.024),(0,.046),(.036,.046),(.036,.024)],24,m=0)
    K.box(o(0,0,.05),(.22,.21,.056),B0,bev=.008,m=0); K.box(o(.12,0,.11),(.012,.21,.12),B0,bev=.003,m=0); [K.box(o(s*.095,0,.205),(.018,.21,.030),B0@turn((0,1,0),s*22),bev=.004,m=0) for s in(-1,1)]      # stops for the lever
    # rod towards the points and the crank of the pipe to the gate
    b=path(RAIL,np.array([254.72]),-1.18,-.095)[0]; p0=o(.10,-.03,.085); K.tube([p0,p0+r*.12,b-r*.10,b],.0145,12,m=0,a=.15); K.box(b+r*.0,(.09,.05,.045),B0,bev=.006,m=0); K.box(o(-.02,.30,.045),(.10,.16,.046),B0,bev=.006,m=0); K.lathe(o(-.02,.30,.07),up,[(0,.05),(.03,.05),(.034,.03),(.05,.03),(.052,.0)],24,m=0)
    return right_out(K)
LZ=None
def lever_frame():
    """place and axes of the lever: zero on its shaft, y along the track. It turns around y"""
    u,n=LEVER; r=RAIL.right(u); a=RAIL.ahead(u); up=np.cross(r,a); c=RAIL(u,n,0.); c=RAIL.p(u)+r*n+np.array([0,0,-.157])+up*.285; return np.c_[np.stack([r,a,up],1),c]
def lever():
    """arm with its round weight, half white and half black as they all were. It lies away from the track (-x). Slots: iron, white paint, black paint"""
    K=Kit(); K.cyl((0,-.165,0),(0,.165,0),.0235,20,m=0,a=.3); K.lathe((0,-.055,0),(0,1.,0),[(0,.0235),(0,.050),(.004,.054),(.106,.054),(.110,.050),(.110,.0235)],28,m=0); d=np.array([-math.cos(.44),0,math.sin(.44)]); q=np.array([d[2],0,-d[0]]); B0=R3(d,(0,1.,0)); S=[]
    for t in np.linspace(.04,.70,7): w,h=.030-.010*t,.017-.004*t; S.append([d*t+q*z+np.array([0,y,0]) for y,z in((-w,-h),(w,-h),(w,h),(-w,h))])
    loft(K,np.array(S),0,.15); K.tube([d*.69,d*.95],[.0125,.0115],14,m=0,a=.75); K.lathe(d*.945,d,[(0,.0115),(.004,.018),(.016,.021),(.028,.018),(.033,.0004)],18,m=0,a=.8)
    c=d*.50; r,t=.150,.105; pr=[(0,.0005),(0,r*.80),(.014,r*.95),(.030,r),(t-.030,r),(t-.014,r*.95),(t,r*.80),(t,.0005)]; N=64; ang=np.arange(N+1)*2*np.pi/N
    for k,(a0,a1) in enumerate(((0,N//2),(N//2,N))):                                  # the lens in two colours: the half towards the shaft is black
        an=ang[a0:a1+1]+np.pi/2; P=np.array([[c+np.array([0,-t/2+x,0])+d*(R_*math.cos(e))*-1+q*(R_*math.sin(e)) for x,R_ in pr] for e in an]); K.grid(P,1+k)
    K.box(c+q*(r+.012),(.07,.05,.030),B0,bev=.004,m=0); bolt(K,c+q*(r+.02),q,.010,.03,0,.018); return right_out_soft(K)
def right_out_soft(K):
    """like right_out; open halves are turned away from the middle of the weight"""
    c=np.array([-math.cos(.44),0,math.sin(.44)])*.50
    for i,(v,q) in enumerate(zip(K.V,K.Q)):
        o=sum(len(w) for w in K.V[:i]); p=v[q-o]; n=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])+np.cross(p[:,2]-p[:,0],p[:,3]-p[:,0]); m=c if len(q)==32*7 else v.mean(0); s=((p.mean(1)-m)*n).sum()
        if s<0: t=q[:,2]==q[:,3]; r=q[:,::-1].copy(); r[t]=np.stack([q[t,2],q[t,1],q[t,0],q[t,0]],1); K.Q[i]=r
    return K
def rodding():
    """a pipe on small rollers from the lever along the siding: it runs to the gate and disappears under the fallen rock. Whoever looks at it asks why"""
    K=Kit(); g=np.random.default_rng(61); N_=-1.80; h=lambda u:-.255-.05*ss(259,264,u); u=np.arange(255.75,288.4,.40); z=h(u); dn=ss(286.2,288.2,u); z=z-.55*dn; n=N_+.004*np.sin(u*1.9)
    P=path(SIDE,u,n,0.); P[:,2]+=z; K.tube(P,.0168,12,m=0,a=.12); c=path(RAIL,np.array([LEVER[0]+.30]),LEVER[1]-.02,-.095)[0]; K.tube([c,c+(P[0]-c)*.35+Z3*-.01,P[0]+(P[0]-P[1])*.3,P[0]],.0168,12,m=0,a=.12); K.lathe(P[0]-(P[1]-P[0])*.12,(P[1]-P[0])/np.linalg.norm(P[1]-P[0]),[(0,.017),(0,.026),(.10,.026),(.10,.017)],18,m=0)
    for m in np.arange(258.2,286.2,3.1): i=np.abs(u-m).argmin(); d=P[i+1]-P[i]; d/=np.linalg.norm(d); K.lathe(P[i],d,[(0,.017),(0,.0255),(.11,.0255),(.11,.017)],16,m=0); [K.cyl(P[i]+d*q-Z3*.036,P[i]+d*q+Z3*.036,.005,8,m=0) for q in(.03,.08)]
    for m in np.arange(256.9,286.4,2.35):
        r,a=frame(SIDE,m); B0=np.stack([r,a,Z3],1); p=path(SIDE,np.array([m]),N_,0.)[0]; zp=float(h(np.array([m]))[0]); gz=min(float(bed_top(np.array([m]),np.array([N_-float(aside(m))]))[0])+.02,zp-.13); lo=max(gz-.18,zp-.62); y=turn((0,0,1),g.normal(0,4))@B0; K.box(p+Z3*(lo+zp-.075)/2,(.09,.10,zp-.075-lo),y,bev=.004,m=0,a=.0); K.box(p+Z3*(zp-.071),(.15,.09,.010),y,bev=.002,m=0)
        [K.box(p+r*s*.045+Z3*(zp-.020),(.007,.045,.105),B0,bev=.001,m=0) for s in(-1,1)]; K.lathe(p+Z3*(zp-.038)-r*.034,r,[(0,.004),(0,.022),(.010,.0205),(.058,.0205),(.068,.022),(.068,.004)],18,m=0,a=.45); K.cyl(p+Z3*(zp-.038)-r*.056,p+Z3*(zp-.038)+r*.056,.005,8,m=0); K.cyl(p+Z3*(zp+.028)-r*.056,p+Z3*(zp+.028)+r*.056,.005,8,m=0)
    return right_out(K)
# ---- the old buffer stop, the post, the pits
def beam_(K,a,b,w,h,up,g,m=0,wear=.010):
    """an old squared timber from a to b with worn edges and a cracked end"""
    a,b,up=np.asarray(a,float),np.asarray(b,float),np.asarray(up,float); d=b-a; L=np.linalg.norm(d); d/=L; s=np.cross(d,up); s/=np.linalg.norm(s); up=np.cross(s,d); n=max(int(L/.16),4); S=[]; val=g.random()
    for t in np.linspace(0,L,n):
        e=[abs(g.normal(wear,wear*.7)) for _ in range(4)]; p=np.array([(-w/2+e[0],-h/2),(w/2-e[1],-h/2),(w/2,-h/2+e[1]),(w/2,h/2-e[2]),(w/2-e[2],h/2),(-w/2+e[3],h/2),(-w/2,h/2-e[3]),(-w/2,-h/2+e[0])])+g.normal(0,.0016,(8,2)); S.append(a+d*t+s*p[:,:1]+up*p[:,1:])
    S=np.array(S); E=lambda q,x:q.mean(0)+(q-q.mean(0))*.94+d*x; loft(K,np.concatenate([[E(S[0],-.007)],S,[E(S[-1],.007)]]),m,val)
def old_stop():
    """own axes, as it once stood: x across the track, y ahead, z up, zero = ground. Slots: wood (sleeper), iron, red paint, white paint"""
    K=Kit(); I=Kit(); g=np.random.default_rng(62)
    for s in(-1,1): beam_(K,(s*.56,0,-.50),(s*.56+g.normal(0,.01),.0,1.16+.05*s),.235,.150,(0,1.,0),g); beam_(K,(s*.56,.18,.86),(s*.56,1.42,-.24),.20,.145,(0,0,1.),g); beam_(K,(s*.56,-.20,-.28),(s*.56,1.75,-.26),.235,.150,(0,0,1.),g)
    beam_(K,(-1.12,-.150,.84),(1.10,-.150,.80),.250,.150,(0,1.,0),g,0,.014); beam_(K,(-1.05,.150,.42),(1.12,.150,.46),.21,.14,(0,1.,0),g)
    for s in(-1,1):
        for x,z in((-.055,.90),(.055,.75)): I.cyl((s*.56+x,-.262,z),(s*.56+x,.115,z),.010,10,m=0); I.cyl((s*.56+x,-.250,z),(s*.56+x,-.228,z),.020,6,m=0); I.box((s*.56+x,-.2275,z),(.07,.005,.07),bev=.001,m=0); I.cyl((s*.56+x,.080,z),(s*.56+x,.098,z),.020,6,m=0)
        I.box((s*.56,.62,.52),(.215,.45,.006),turn((1,0,0),-41.5),bev=.001,m=0); [I.cyl((s*.56+q,.075+.0,.45),(s*.56+q,.235,.45),.009,8,m=0) for q in(-.05,.05)]
    # a round plate, red with a white bar, hangs on one nail
    c=np.array([.10,-.235,.80]); R=turn((0,1,0),24.); t=np.arange(48)*2*np.pi/48; D=Kit(); D.lathe(c,(0,-1.,0),[(0,.0005),(0,.205),(.004,.210),(.0055,.207),(.006,.0005)],64,m=0); b=[c+R@np.array([x,-.0068,z]) for x,z in((-.17,-.036),(.17,-.036),(.17,.036),(-.17,.036))]; D.add(b,[[0,1,2,3]],1); K_=D; I.cyl(c+R@np.array([0,-.004,.17]),c+R@np.array([0,-.016,.17]),.008,10,m=0)
    return right_out(K),right_out(I),K_
def stop_place():
    """where it lies: thrown over to the side of the siding, half on the rubble, turned"""
    M=SIDE.M(291.2,2.62,-.50,yaw=-24.,level=True); R=turn((1,0,0),-61.)@turn((0,1,0),9.); return np.c_[M[:,:3]@R,M[:,3]]
def post():
    """post with the plate 'end of track' in the middle of the old siding, own axes: x to the right of who comes from the points, y ahead, zero = top of the rails. Kits: wood, iron; middle of the plate"""
    K=Kit(); I=Kit(); g=np.random.default_rng(63); beam_(K,(0,0,-.55),(.0,.0,1.62),.085,.085,(0,1.,0),g,0,.006); beam_(K,(.02,.055,-.22),(-.02,.60,-.40),.07,.05,(0,0,1.),g,0,.005); [I.cyl((x,-.060,z),(x,-.050,z),.007,8,m=0) for x,z in((0,1.46),(0,1.26))]; [I.box((0,-.047,z),(.70,.006,.035),bev=.001,m=0) for z in(1.47,1.25)]; return right_out(K),right_out(I),(0.,-.056,1.36)
def pit(A,B_,w,cover=0.,g=None):
    """a pit of the cables between A and B (points of the frame MC on the ground), w wide: concrete rim, frame of angle iron, plates of ribbed steel; cover: how far the last plate is pushed aside. Kits: concrete, iron"""
    C=Kit(); I=Kit(); A,B_=np.asarray(A,float),np.asarray(B_,float); d=B_-A; L=np.linalg.norm(d); d/=L; s=np.cross(d,Z3); s/=np.linalg.norm(s); up=np.cross(s,d); B0=np.stack([s,d,up],1); o=lambda x,y,z:A+s*x+d*y+up*z; t=.10; h=.75
    for q in(-1,1): C.box(o(q*(w/2+t/2),L/2,-h/2),(t,L+2*t,h),B0,bev=.012,m=0); C.box(o(0,L/2+q*(L/2+t/2),-h/2),(w,t,h),B0,bev=.012,m=0)
    C.box(o(0,L/2,-h-.03),(w+.1,L+.1,.06),B0,m=0)
    for q in(-1,1): I.box(o(q*(w/2-.004),L/2,-.006),(.045,L,.006),B0,bev=.001,m=0); I.box(o(q*(w/2+.016),L/2,.0),(.006,L+.04,.020),B0,bev=.001,m=0)
    n=max(int(round(L/.5)),1); l=L/n
    for k in range(n):
        off=cover if k==n-1 else 0.; R=B0@turn((0,0,1),7. if off else 0.); c=o(off*.9,(k+.5)*l+off*.35,.0045+(.009 if off else 0)); I.box(c,(w-.015,l-.006,.007),R,bev=.0015,m=0); S=R[:,0],R[:,1]
        for i in range(int(w/.045)):                                                   # the ribs of the plate, alternating
            for j in range(int(l/.045)): x,y=(i+.5)*.045-w/2+.01,(j+.5)*.045-l/2+.008; a_=.8 if (i+j)%2 else -.8; e=S[0]*math.cos(a_)+S[1]*math.sin(a_); I.box(c+S[0]*x+S[1]*y+up*.0042,(.026,.006,.0022),R3(e,np.cross(up,e)),bev=.0008,m=0,a=.5)
        [I.box(c+S[1]*q*(l/2-.07)+up*.006,(.09,.018,.006),R,bev=.002,m=0) for q in(-1,1)]
    return right_out(C),right_out(I)
def pits():
    """both pits: at the end of the trough beside the gate, and at the foot of the pillar where the cables come up again"""
    a=path(SIDE,np.array([298.05]),-2.31,-.40)[0]; b=path(SIDE,np.array([299.05]),-2.31,-.40)[0]; c=path(RAIL,np.array([298.85]),-2.62,-.42)[0]; e=path(RAIL,np.array([299.95]),-2.62,-.42)[0]; P=pit(a,b,.46); Q=pit(c,e,.46,.17); return P,Q
