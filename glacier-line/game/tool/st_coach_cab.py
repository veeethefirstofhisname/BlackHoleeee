"""the driver's cab of engine 614, written for the front one (the rear one is the same, turned by half a circle). x right, y forwards, z up, metres on the engine; the driver sits on the left at x -.42, the floor lies at 1.345.
build(S,us,MT,F) gives the kit with everything that stands still, the models that move {name: (kit, place)} and the list of their places (also printed as PLACE lines)"""
from st_coach_kit import *
FLZ,DX,DT,DR=1.345,-.42,2.210,2.245                                                    # floor, middle of the driver, desk in front of him, desk on the right
HY,HZ=5.430,2.203                                                                     # hinges of the levers
UP=np.array([0,1.,0])                                                                 # reading direction "up" for everything that lies on the desk
REAR=np.array([-1.,0,0])                                                              # reading direction for everything on the rear wall
def onplane(o,ex,ez): n=np.cross(ex,ez); return lambda a,b,h=0.:np.asarray(o)+np.asarray(ex)*a+np.asarray(ez)*b+n*h
# ---- instruments
TH=math.radians(50.); PZ=np.array([0,math.cos(TH),math.sin(TH)]); PN=np.array([0,-math.sin(TH),math.cos(TH)]); PC=np.array([0,5.5875,2.3085])      # the sloping front of the instrument box: up along it, away from it, its middle
DIAL=.0008                                                                            # the dial lies on the front, inside its ring; the glass 8 mm above it
def turn(v,lo,hi): return -135+270*(v-lo)/(hi-lo)
def needle(Q,l,w=.0017,m='black',h=.0030):
    """in its own frame: the dial is the plane y 0, one looks along +y at it, the needle points up"""
    P=[(-w*.9,-.20*l),(w*.9,-.20*l),(w,0),(w*.42,.93*l),(0,l),(-w*.42,.93*l),(-w,0)]; prism(Q,P,(0,-h,0),(1,0,0),(0,0,1),(0,-1,0),.0007,m); Q.lathe((0,-.0002,0),(0,-1,0),[(0,.0022),(h+.0006,.0022),(h+.0006,w*2.7),(h+.0022,w*2.5),(h+.0026,0)],24,mi(m))
def gauge(Q,x,z,r,lo,hi,step,fine,name,unit,zones=(),still=None,num=None,dec=0,cap=None):
    """round instrument at x, z on the sloping front. zones (from, to, colour), still: value of a needle that does not move. Gives the place of the needle"""
    o=PC+[x,0,0]+PZ*z; ex=X_; p=onplane(o,ex,PZ); cap=cap or r*.140; bl=mi('black')
    Q.lathe(o,PN,[(-.003,r*1.115),(.0026,r*1.115),(.0036,r*1.09),(.0040,r*1.045),(.0112,r*1.035),(.0126,r*1.005),(.0120,r*.975),(.0092,r*.964),(DIAL,r*.950)],72,bl); Q.lathe(o,PN,[(DIAL,r*.952),(DIAL,0)],64,mi('sheet')); Q.lathe(o,PN,[(.0090,r*.966),(.0090,0)],64,mi('pane'))
    d=lambda a:(math.sin(math.radians(a)),math.cos(math.radians(a)))
    def tick(a,r0,r1,w,m='black',h=.0010): s,c=d(a); Q.add([p(s*q-c*w*e,c*q+s*w*e,DIAL+h) for q,e in((r0,-.5),(r0,.5),(r1,.5),(r1,-.5))],[[3,2,1,0]],mi(m))
    def arc(a0,a1,r0,r1,m,h=.0006): a=np.linspace(a0,a1,max(int(abs(a1-a0)/4),2)+1); V=np.array([[p(d(q)[0]*w,d(q)[1]*w,DIAL+h) for q in a] for w in(r0,r1)]); Q.grid(V,m=mi(m),flip=a1<a0)
    for a,b,m in zones: arc(turn(a,lo,hi),turn(b,lo,hi),r*.80,r*.885,m)
    arc(-135,135,r*.878,r*.890,'black',.0003); n=int(round((hi-lo)/fine)); k=int(round(step/fine))
    for i in range(n+1): a=turn(lo+i*fine,lo,hi); big=i%k==0; half=k%2==0 and i%(k//2)==0; tick(a,r*(.745 if big else .79 if half else .82),r*.885,r*(.022 if big else .013))
    for i in range(0,n+1,k):
        v=lo+i*fine
        if num and round(v,3) not in num: continue
        s,c=d(turn(v,lo,hi)); t='%.*f'%(dec,abs(v)); label(Q,t,p(s*r*.600,c*r*.600,DIAL),ex,cap,'black',ez=PZ,res=3,off=.0010)
    label(Q,unit,p(0,-r*.36,DIAL),ex,cap*.86,'black',ez=PZ,off=.0003); label(Q,name,p(0,r*.30,DIAL),ex,cap*.60,'black',ez=PZ,font=REG,off=.0003); label(Q,'GL 614',p(0,-r*.72,DIAL),ex,cap*.42,'black',ez=PZ,font=REG,off=.0003)
    [screw(Q,p(d(a)[0]*r*1.078,d(a)[1]*r*1.078,.0034),PN,.0023,'black') for a in(45,135,225,315)] if r<.06 else None
    M=at4(*p(0,0,DIAL),0.,math.degrees(TH)-90.,0.)
    if still is not None: q=Kit(); needle(q,r*.74); put(Q,q,at4(*M[:,3],0.,math.degrees(TH)-90.,turn(still,lo,hi)))
    return M
def plaque(Q,txt,o,ex,ez,cap,w=None,h=None,m='wrinkle',ink='lettering',pad=.55,t=.0012,font=BOLD,screws=False):
    """engraved label; several lines with |"""
    L=txt.split('|'); ws=[text2d(s,cap,font,1.,1.,3)[2] for s in L]; w=w or max(ws)+cap*2*pad*1.3; h=h or cap*(1.55*len(L)-.55)+cap*2*pad; ex,ez,o=np.asarray(ex,float),np.asarray(ez,float),np.asarray(o,float); n=np.cross(ex,ez); plate(Q,o,ex,w,h,t,m,.0016,ez=ez)
    for i,s in enumerate(L): label(Q,s,o+n*t+ez*(cap*1.55*((len(L)-1)/2-i)),ex,cap,ink,ez=ez,font=font,off=.0004)
    if screws: [screw(Q,o+n*t+ex*e*(w/2-.005),n,.0024) for e in(-1,1)]
def lamp(Q,o,n,r,m,lit=False,a=.52):
    """small signal lamp: ring and coloured lens"""
    Q.lathe(o,n,[(0,r*1.45),(.0025,r*1.45),(.0042,r*1.28),(.0042,r*1.04)],28,mi('chrome')); P=[(.0036,r*1.05)]+[(.0040+r*.62*math.sin(t),r*1.0*math.cos(t)) for t in np.linspace(0,np.pi/2,7)]; Q.lathe(o,n,P,28,mi('bulb' if lit else m),a=a if lit else 0.)
def button(Q,o,n,r,m,h=.011,ring='chrome',dome=.0):
    Q.lathe(o,n,[(0,r*1.38),(.0035,r*1.38),(.0052,r*1.24),(.0052,r*1.04)],36,mi(ring)); Q.lathe(o,n,[(.001,r),(h-.0015,r),(h,r*.90),(h+dome,r*.45),(h+dome*1.15,0)],36,mi(m))
def toggle(Q,o,n,up,on=True):
    """switch with a small bat"""
    Q.lathe(o,n,[(0,.0094),(.0022,.0094),(.0022,.0072)],6,mi('chrome')); Q.lathe(o,n,[(.0020,.0072),(.0066,.0068),(.0076,.0052),(.0060,.0030)],24,mi('chrome')); d=np.asarray(n,float)+np.asarray(up,float)*(.36 if on else -.36); d/=np.linalg.norm(d); Q.lathe(np.asarray(o)+np.asarray(n,float)*.004,d,[(0,.0021),(.010,.0024),(.0180,.0036),(.0235,.0038),(.0258,.0026),(.0264,0)],20,mi('chrome'))
def rotary(Q,o,n,up,a=0.,r=.0115):
    """knob with a pointer"""
    n,up=np.asarray(n,float),np.asarray(up,float); rt=np.cross(up,n); d=up*math.cos(math.radians(a))+rt*math.sin(math.radians(a)); s=np.cross(n,d); o=np.asarray(o,float); Q.lathe(o,n,[(0,r*1.25),(.0030,r*1.22),(.0042,r),(.0150,r*.93),(.0165,r*.82),(.0165,0)],40,mi('black')); Q.box(o+n*.0125+d*r*.25,(r*.52,r*2.1,.0150),np.stack([s,d,n],1),.0022,mi('black')); Q.box(o+n*.0201+d*r*.72,(r*.13,r*1.0,.0006),np.stack([s,d,n],1),m=mi('lettering'))
def grip(Q,P,m,n=28):
    """turned handle: profile (along, radius)"""
    Q.lathe(*P[0],P[1],n,mi(m))
def quadrant(Q,x,w,a0,a1,name,scale,colour='lettering'):
    """half round housing over the hinge of a lever with a slot, marks and numbers. scale: [(pitch, text)]"""
    R=.078; c=np.array([x,HY,HZ]); t=np.radians(np.linspace(-84,84,57)); arc=np.stack([-np.sin(t)*R,np.cos(t)*R],1); P=np.concatenate([arc,[[-R*.995,-.012],[R*.995,-.012]]])[::-1]*[1,1]; P=P if poly_area(P)>0 else P[::-1]
    prism(Q,P,c+[-w/2,0,0],(0,1,0),(0,0,1),(1,0,0),w,'wrinkle'); d=lambda p:np.array([0,-math.sin(math.radians(p)),math.cos(math.radians(p))]); e=lambda p:np.array([0,math.cos(math.radians(p)),math.sin(math.radians(p))])
    def strip(p0,p1,x0,x1,m,h): q=np.linspace(p0,p1,max(int(abs(p1-p0)/3),1)+1); Q.grid(np.array([[c+[xx,0,0]+d(p)*(R+h) for p in q] for xx in(x0,x1)]),m=mi(m),flip=p1<p0)
    strip(a0+7,a1-7,-.0078,.0078,'chrome',.0004); strip(a0+6,a1-6,-.0062,.0062,'black',.0008)
    for p in np.linspace(a0,a1,21 if len(scale)>3 else 2): strip(p+.45,p-.45,.0110,.0165,colour,.0006)
    for p,s in scale: strip(p+.8,p-.8,.0110,.0190,colour,.0008); label(Q,s,c+[-.0175 if len(s)<3 else -.0160,0,0]+d(p)*R,X_,.0066,colour,ez=e(p),off=.0006)
    for s in(-1,1): Q.box(c+[s*(w/2+.0065),0,.009],(.013,.182,.006),bev=.0015,m=mi('wrinkle')); [screw(Q,c+[s*(w/2+.0065),q,.012],Z,.0033) for q in(-.080,.080)]
    plaque(Q,name,(x,HY-R-.027,DT),X_,UP,.0082 if '|' not in name else .0070)
def poly_area(P): P=np.asarray(P); q=np.roll(P,-1,0); return ((P[:,0]*q[:,1]-q[:,0]*P[:,1]).sum())/2
# ---- the levers themselves, upright, hinge at the zero point
def shaft(Q,l,r=.0062): Q.box((0,0,.045),(.0095,.024,.105),bev=.0015,m=mi('chrome')); Q.cyl((0,0,.060),(0,0,l),r,24,m=mi('chrome')); Q.lathe((0,0,l-.006),(0,0,1),[(0,r),(.001,r*1.75),(.008,r*1.75),(.009,r)],24,mi('chrome'))
def lever_power():
    Q=Kit(); shaft(Q,.150); t=np.linspace(-1.15,np.pi/2,18); Q.lathe((0,0,.150),(0,0,1),[(0,.0085),(.006,.0105)]+[(.0365+.0245*math.sin(a),.0245*math.cos(a)) for a in t],48,mi('black')); Q.lathe((0,0,.2105),(0,0,1),[(0,.0095),(.0012,.0092),(.0016,0)],32,mi('green')); return Q
def lever_brake():
    Q=Kit(); shaft(Q,.158); Q.cyl((0,0,.158),(0,0,.176),.0100,28,m=mi('chrome')); Q.lathe((-.040,0,.176),(1,0,0),[(0,0),(0,.0095),(.0025,.0125),(.010,.0140),(.040,.0128),(.070,.0140),(.0775,.0125),(.080,.0095),(.080,0)],36,mi('blue')); [Q.lathe((x,0,.176),(1,0,0),[(0,.0143),(.0016,.0146),(.0032,.0143)],36,mi('chrome')) for x in(-.0300,.0268)]; return Q
def lever_air():
    Q=Kit(); shaft(Q,.140,.0075); Q.tube(bend([(0,0,.135),(0,-.004,.172),(0,-.030,.190)],.03,7),.0080,24,mi('chrome')); Q.lathe((0,-.020,.1835),(0,-.86,.51),[(0,.0095),(.004,.0135),(.012,.0150),(.050,.0128),(.084,.0150),(.092,.0135),(.097,.0085),(.098,0)],36,mi('redplain')); return Q
def reverser():
    Q=Kit(); Q.lathe((0,0,0),(0,0,1),[(0,.0190),(.010,.0185),(.013,.0165),(.026,.0125),(.027,0)],40,mi('chrome')); P=[(-.0085,-.020),(.0085,-.020),(.0100,.0),(.0078,.050),(.0050,.064),(0,.067),(-.0050,.064),(-.0078,.050),(-.0100,.0)]; ST.slab(Q,mi('black'),mi('black'),P,((0,0,.020),X_,UP,Z),0,.0130,.0030,3); Q.box((0,.048,.0333),(.0020,.026,.0006),m=mi('lettering')); return Q
def handbrake():
    """steel wheel with four arms and a crank"""
    Q=Kit(); m=mi('black'); a=np.linspace(0,2*np.pi,61)[:-1]; r=.150; Q.tube(np.stack([r*np.cos(a),np.full(60,.052),r*np.sin(a)],1),.0125,20,m,close=True); Q.lathe((0,0,0),(0,1,0),[(0,.022),(.030,.022),(.034,.032),(.062,.030),(.066,.020),(.066,0)],40,m); Q.lathe((0,.064,0),(0,1,0),[(0,.0125),(.007,.0125),(.007,0)],6,mi('chrome'))
    for b in np.arange(4)*np.pi/2+.4: Q.sweep([(-.0085,-.0045),(.0085,-.0045),(.0085,.0045),(-.0085,.0045)],[((q*np.cos(b),.046+.006*(q/r)**2,q*np.sin(b)),(-np.sin(b),0,np.cos(b)),(0,1.,0)) for q in np.linspace(.024,r-.006,8)],m=m)
    b=.4; c=np.array([r*np.cos(b),.052,r*np.sin(b)]); Q.lathe(c,(0,1,0),[(0,.0115),(.014,.0115),(.016,.008),(.024,.008),(.027,.0135),(.034,.0155),(.075,.0135),(.098,.0165),(.108,.0135),(.111,0)],32,mi('redplain')); return Q
# ---- the seat
def seat(Q):
    k=Kit(); le,bl,ch=mi('seat'),mi('black'),mi('chrome'); hill=lambda x,z,a,b,h:h*np.clip(1-(x/a)**2,0,1)*np.clip(1-(z/b)**2,0,1)
    ST.pad(k,le,((0,.010,.400),X_,UP,Z),0,0,.2450,.2450,6,lambda x,z:.115-hill(x,z,.17,.19,.012)+.012*np.clip((np.abs(x)-.13)/.10,0,1)**2,-.005,.040,nu=84,inner=8); ST.pad(k,bl,((0,.010,.400),X_,UP,-Z),0,0,.2380,.2380,7,lambda x,z:np.full_like(x,.030),-.010,.012,nu=64,inner=2)
    t=math.radians(11); bz=np.array([0,-math.sin(t),math.cos(t)]); bn=np.array([0,math.cos(t),math.sin(t)]); o=np.array([0,-.235,.500]); F_=(o,X_,bz,bn); G_=(o,X_,bz,-bn)
    ST.pad(k,le,F_,0,.300,.2350,.3150,6,lambda x,z:.050+.020*np.exp(-((z-.17)/.13)**2)+.020*np.clip((np.abs(x)-.12)/.11,0,1)**2,-.030,.036,nu=92,inner=9); ST.pad(k,bl,G_,0,.300,.2280,.3080,7,lambda x,z:np.full_like(x,.052),.020,.018,nu=72,inner=3)
    ST.pad(k,le,F_,0,.745,.1350,.0850,4,lambda x,z:.046+.010*np.clip((np.abs(x)-.06)/.07,0,1)**2,-.022,.030,nu=64,inner=5); [k.cyl(o+X_*x+bz*.560,o+X_*x+bz*.700,.0065,16,m=ch) for x in(-.055,.055)]
    for q in(-1,1):                                                                   # piping, arm rests
        x=q*.2450; k.cyl((x+q*.012,-.200,.600),(x+q*.047,-.205,.612),.016,24,m=bl); k.box((x+q*.050,-.075,.622),(.020,.300,.034),bev=.006,m=bl); ST.pad(k,le,((x+q*.050,-.060,.640),X_,UP,Z),0,0,.0265,.1550,5,lambda a,b:np.full_like(a,.030),-.006,.013,nu=48,inner=3); k.lathe((x+q*.0615,-.205,.615),(q,0,0),[(0,.0200),(.004,.0200),(.006,.016),(.006,0)],28,ch)
    seam=[(np.sign(np.cos(u))*abs(np.cos(u))**(1/3)*.2462,.010+np.sign(np.sin(u))*abs(np.sin(u))**(1/3)*.2462,.4540) for u in np.linspace(0,2*np.pi,97)[:-1]]; k.tube(seam,.0032,8,bl,close=True)
    # pedestal: plate on the floor, bellows, slide, levers
    plate(k,(0,.0,0),X_,.420,.400,.012,'black',.04,ez=UP); [screw(k,(a*.180,b*.170,.012),Z,.0085) for a in(-1,1) for b in(-1,1)]; k.box((0,0,.055),(.300,.300,.090),bev=.014,m=bl); z=np.linspace(.100,.330,8); prof=[]
    for i in range(7): prof+=[(z[i],.158),((z[i]+z[i+1])/2,.136)]
    prof+=[(z[7],.158)]; P=np.array([(np.sign(np.cos(u))*abs(np.cos(u))**.42,np.sign(np.sin(u))*abs(np.sin(u))**.42) for u in np.linspace(0,2*np.pi,57)[:-1]]); V=np.array([[(p[0]*r,p[1]*r,q) for p in P] for q,r in prof]); n=len(P); i=np.arange(n); k.add(V.reshape(-1,3),np.concatenate([np.stack([j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i],1) for j in range(len(prof)-1)]),mi('rubber'))
    k.box((0,0,.348),(.360,.380,.030),bev=.006,m=bl); [k.box((x,.0,.374),(.030,.440,.022),bev=.003,m=ch) for x in(-.150,.150)]; k.tube(bend([(-.150,.230,.372),(-.150,.262,.360),(.150,.262,.360),(.150,.230,.372)],.03,6),.0062,14,ch)
    k.lathe((.180,.095,.350),(1,0,0),[(0,.012),(.018,.012),(.020,.030),(.026,.034),(.046,.034),(.052,.028),(.052,0)],32,bl); label(k,'KG',(.2325,.095,.350),(0,1,0),.012,'lettering'); k.tube(bend([(-.180,.060,.350),(-.222,.060,.350),(-.232,.150,.372)],.02,6),.0055,14,ch); k.lathe((-.231,.140,.3705),(-.1,.94,.24),[(0,.006),(.004,.0105),(.040,.0105),(.046,.006),(.046,0)],20,bl)
    k.V=[v+np.array([DX,4.77,FLZ]) for v in k.V]; Q.xform(k,np.eye(3),(0,0,0))          # the hands reach the levers with nearly straight arms
# ---- things people leave in a cab
def mug(Q,c,a=0.):
    ang=math.radians(a); d=np.array([math.cos(ang),math.sin(ang),0]); Q.lathe(c,(0,0,1),[(0,0),(0,.030),(.003,.035),(.010,.038),(.088,.0405),(.0915,.0395),(.0905,.0375),(.012,.0350),(.010,.030),(.0095,0)],56,mi('sheet')); Q.lathe(np.asarray(c)+[0,0,.062],(0,0,1),[(0,.0367),(0,0)],48,mi('coffee')); Q.lathe(c,(0,0,1),[(.071,.0407),(.0711,.0409),(.078,.0411),(.0781,.0409)],56,mi('redplain')); c=np.asarray(c,float); Q.tube(spl([c+d*.0375+Z*.076,c+d*.057+Z*.078,c+d*.0695+Z*.058,c+d*.063+Z*.032,c+d*.0375+Z*.022],26),.0050,14,mi('sheet'))
def flask(Q,c):
    """vacuum flask of steel with a cup on top"""
    Q.lathe(c,(0,0,1),[(0,0),(0,.034),(.002,.0365),(.020,.0375),(.021,.0365),(.024,.0365),(.180,.0365),(.198,.0325),(.205,.0290),(.206,.0290)],56,mi('green')); Q.lathe(c,(0,0,1),[(.200,.0300),(.201,.0325),(.262,.0305),(.268,.0275),(.269,0)],56,mi('chrome')); [Q.lathe(c,(0,0,1),[(z,.0325-.0003*i),(z+.001,.0332-.0003*i),(z+.002,.0325-.0003*i)],56,mi('chrome')) for i,z in enumerate((.212,.216))]
def handlamp(Q,c,yaw=0.):
    """the lamp with which a man walks ahead of the train: box, reflector, handle"""
    k=Kit(); bl,ch=mi('black'),mi('chrome'); k.box((0,0,.075),(.120,.070,.150),bev=.010,m=mi('yellow')); k.box((0,0,.006),(.124,.074,.012),bev=.004,m=bl); k.lathe((0,-.034,.088),(0,-1,0),[(0,.050),(.012,.050),(.018,.047),(.018,.0425),(.012,.0415),(-.004,.020),(-.012,.010),(-.012,0)],48,ch); k.lathe((0,-.0475,.088),(0,-1,0),[(0,.0425),(0,0)],40,mi('pane')); k.lathe((0,-.022,.088),(0,-1,0),[(0,.005),(.010,.005),(.013,.003),(.013,0)],16,mi('lettering')); k.tube(bend([(-.050,0,.148),(-.050,0,.198),(.050,0,.198),(.050,0,.148)],.022,8),.0065,16,bl); toggle(k,(.0,.012,.150),Z,(1,0,0)); label(k,'614',(0,-.0350,.022),X_,.014,'black'); a=math.radians(yaw); q=Kit(); q.xform(k,np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]]),c); Q.xform(q,np.eye(3),(0,0,0))
def build(S,us,MT,F):
    Q=Kit(); ue=us(2.112); models={}; places=[]; bl,ch,pa,wr,ru=mi('black'),mi('chrome'),mi('panel'),mi('wrinkle'),mi('rubber')
    def ring(z,off=.0505,n=161): u=np.linspace(-ue,ue,n); U=np.stack([u,np.full(n,z)],1); return S.P(U)-S.N(U)*off                                      # inside of the lining from the right side round the front to the left side
    def wall(x,z,off=.0505):
        """point on the front lining: x, height, distance from the outer skin"""
        r=ring(z,off,641); r=r[r[:,1]>5.0]; i=np.argmin(np.abs(r[:,0]-x)); return r[i]
    def level(P,z,m,up=True): v,f=poly2d(P); f=np.asarray(f); Q.add(np.c_[v,np.full(len(v),z)],f if up else f[:,::-1],mi(m))
    # ---- floor, skirting, ceiling
    level(ring(FLZ)[:,:2],FLZ,'floor'); r=ring(FLZ+.03); t=np.gradient(r,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); n=np.cross(Z,t); Q.sweep([(0.,0.),(.004,.0),(.004,.070),(.0,.074)],[((p[0],p[1],FLZ),a,Z) for p,a in zip(r,n)],m=ru); Q.box((0,4.0445,FLZ+.036),(2.54,.008,.072),bev=.002,m=ru)
    level(ring(3.300)[:,:2],3.300,'ceiling',False); Q.tube([(p[0],p[1],3.297) for p in ring(3.297)[4:-4]],.0065,10,mi('ceiling')); Q.box((0,4.046,3.294),(2.54,.012,.012),bev=.002,m=mi('ceiling')); [Q.box((x,4.90,3.2985),(.003,1.70,.0016),m=bl) for x in(-.62,.62)]; [screw(Q,(x+e,y,3.3000),(0,0,-1),.0048) for x in(-.62,.62) for e in(-.022,.022) for y in(4.20,4.70,5.20,5.70)]
    # ---- desk: two boards, the right one a little higher; boxes below it
    R=ring(2.200)[:,:2]; xs=.262; k=R[:,1]>5.40; R=R[k]; xx=R[:,0]
    L_=R[xx<xs-.0015]; yb=float(np.interp(xs,xx[::-1],R[::-1,1])); s=np.linspace(0,1,12); sm=s*s*(3-2*s); left=np.concatenate([[(xs-.0015,yb)],L_,np.stack([L_[-1,0]+.18+.16*s,5.400-.098*sm],1),[(xs-.0015,5.302)]])
    ST.slab(Q,mi('desk'),mi('desk'),left,((0,0,0),X_,UP,Z),2.172,DT,.0100,4); D_=R[xx>xs+.0015]; right=np.concatenate([D_,[(xs+.0015,yb),(xs+.0015,5.352)],[(xs+.30,5.352),(D_[0,0]-.10,5.352),(D_[0,0],5.385)]]); ST.slab(Q,mi('desk'),mi('desk'),right,((0,0,0),X_,UP,Z),2.172,DR,.0100,4)
    Q.tube([(p[0],p[1],2.1905) for p in np.concatenate([[(-1.240,5.4005)],np.stack([L_[-1,0]+.18+.16*s,5.400-.098*sm],1),[(xs-.012,5.302)]])],.0135,18,ru); Q.tube([(xs+.012,5.352,2.2085),(D_[0,0]-.10,5.352,2.2085),(D_[0,0]-.01,5.383,2.2085)],.0175,18,ru)          # padded front edge
    box=lambda x0,x1,y0,y1,z0,z1,m='panel',b=.006:Q.box(((x0+x1)/2,(y0+y1)/2,(z0+z1)/2),(x1-x0,y1-y0,z1-z0),bev=b,m=mi(m))
    # the two outer cupboards: straight in front, behind they follow the round corner of the shell
    for sd,x0,y0 in((-1,-.860,5.450),(1,xs,5.430)):
        r=ring(FLZ+.40,.057,641)[:,:2]; r=r[(r[:,1]>y0)&(r[:,0]*sd>x0*sd)]; r=r[::sd]; P=np.concatenate([[(x0+.006*sd,y0),(r[0,0],y0)],r,[(x0,r[-1,1]),(x0,y0+.006)]]); prism(Q,P[::sd],(0,0,FLZ),(1,0,0),(0,1,0),(0,0,1),2.173-FLZ,'panel')
    box(-.020,xs,5.360,6.050,FLZ,2.173); box(-.862,-.018,5.900,5.960,FLZ,2.173,'cab')
    def door(x0,x1,y,z0,z1,name=None,vent=0,hinge=1):
        plate(Q,((x0+x1)/2,y,(z0+z1)/2),X_,x1-x0,z1-z0,.0150,'panel',.010,back=.003); c=np.array([x1-.030 if hinge>0 else x0+.030,y-.0150,z1-.16 if z1>1.9 else (z0+z1)/2]); Q.lathe(c,(0,-1,0),[(0,.0125),(.0018,.0125),(.0026,.0110),(.0012,.0072),(-.004,.0060)],28,ch); Q.box(c+[0,-.001,0],(.0075,.004,.0075),m=bl)
        [Q.cyl((x0+.003 if hinge>0 else x1-.003,y-.009,z-.025),(x0+.003 if hinge>0 else x1-.003,y-.009,z+.025),.0062,14,m=ch) for z in(z0+.10,z1-.10)]
        for i in range(vent): z=z0+.085+i*.030; w=(x1-x0)*.70; Q.box(((x0+x1)/2,y-.0160,z),(w,.004,.014),bev=.0014,m=bl); Q.box(((x0+x1)/2,y-.0190,z+.0065),(w+.008,.0095,.0035),np.array([[1,0,0],[0,.88,.48],[0,-.48,.88]]),bev=.001,m=pa)
        if name: plaque(Q,name,((x0+x1)/2,y-.0150,z1-.060),X_,Z,.0100,screws=True)
    door(-1.245,-.880,5.450,FLZ+.09,2.150,'AIR BRAKE',9); door(.000,.242,5.360,FLZ+.09,2.150,'FUSES|24 VOLT',0); door(.282,.755,5.430,FLZ+.09,2.150,'HEATER',10); door(.765,1.240,5.430,FLZ+.09,2.150,None,0,-1); c=np.array([1.0025,5.4148,1.92]); plate(Q,c,X_,.130,.130,.0016,'green',.006); [quad(Q,-a,-b,a,b,c+[0,-.0016,0],X_,Z,'lettering') for a,b in((.014,.044),(.044,.014))]; label(Q,'FIRST AID',c+[0,-.0001,-.085],X_,.0130,'black')
    [Q.box((x,y,FLZ+.040),(w,.012,.076),bev=.002,m=bl) for x,y,w in((-1.063,5.447,.400),(.121,5.357,.280),(.764,5.427,1.000))]
    # knee room: heater, foot rest, dead man's pedal
    for i in range(11): z=FLZ+.42+i*.026; Q.box((DX,5.8985,z),(.560,.004,.013),bev=.0014,m=bl); Q.box((DX,5.8955,z+.006),(.568,.0095,.0035),np.array([[1,0,0],[0,.88,.48],[0,-.48,.88]]),bev=.001,m=mi('cab'))
    a=math.radians(24); fy,fz=np.array([0,math.cos(a),math.sin(a)]),np.array([0,-math.sin(a),math.cos(a)]); o=np.array([DX,5.690,FLZ+.118]); plate(Q,o,X_,.760,.400,.010,'floor',.012,ez=fy,back=.006); [Q.box(o+X_*x-fz*.050-fy*.02,(.020,.360,.080),np.stack([X_,fy,fz],1),.004,bl) for x in(-.340,.340)]; [Q.box(o+fy*y+fz*.0105,(.72,.006,.003),np.stack([X_,fy,fz],1),.001,ru) for y in np.linspace(-.18,.18,16)]
    p=o+fz*.030-fy*.030; plate(Q,p,X_,.300,.120,.012,'black',.010,ez=fy); [Q.box(p+fy*y+fz*.0125,(.270,.0065,.004),np.stack([X_,fy,fz],1),.0015,ru) for y in np.linspace(-.042,.042,8)]; [Q.box(p+fy*e*.0555+fz*.0122,(.296,.006,.0016),np.stack([X_,fy,fz],1),m=mi('yellow')) for e in(-1,1)]; Q.cyl(p-X_*.10-fz*.028-fy*.05,p+X_*.10-fz*.028-fy*.05,.009,16,m=ch); plaque(Q,'KEEP PRESSED WHILE DRIVING',o+fy*.085+fz*.012,X_,fy,.0105)
    for z,y in((2.150,5.60),(2.158,5.66),(2.150,5.72)): Q.tube(bend([(-.858,y,z),(-.60,y,z-.006),(-.25,y,z),(-.022,y,z-.003)],.05),.0085,12,bl)          # cables under the desk
    # ---- box of instruments
    x0,x1=DX-.470,DX+.470; P=[(5.5200,2.2090),(5.5200,2.2280),(5.6552,2.3891),(5.6365,2.3960),(5.6365,2.4045),(5.6410,2.4075),(5.7420,2.4075),(5.7560,2.4030),(5.8050,2.3560),(5.8050,2.2090)][::-1]; P=np.array(P); P=P if poly_area(P)>0 else P[::-1]; prism(Q,P,(x0,0,0),(0,1,0),(0,0,1),(1,0,0),x1-x0,'wrinkle')
    for x in(x0,x1): s=np.sign(x-DX); Q.box((x,5.662,2.212),(.012,.300,.006),bev=.002,m=wr); [screw(Q,(x+s*.0001,y,z),(s,0,0),.0042,'black') for y,z in((5.60,2.24),(5.76,2.24),(5.70,2.37))]
    plate(Q,PC+[DX,0,0],X_,.926,.2015,.0022,'wrinkle',.004,ez=PZ); [screw(Q,PC+[DX+x,0,0]+PZ*z+PN*.0022,PN,.0034) for x in(-.453,.453) for z in(-.090,.090)]
    G={}; gx=lambda i:DX+(0 if i==0 else np.sign(i)*(.1480+.1235*(abs(i)-1))); s_=.0540; up=.0235; PC_=PN*.0022
    global PC0; o=PC.copy(); PC[:]=o+PC_                                                # the instruments sit on the plate
    gauge(Q,gx(-3),up,s_,0,12,2,.5,'MAIN AIR','bar',((8.,10.,'green'),),still=9.1)
    G['pipe']=gauge(Q,gx(-2),up,s_,0,8,1,.2,'BRAKE PIPE','bar',((4.8,5.2,'green'),(0.,3.4,'redplain'))); G['cylinder']=gauge(Q,gx(-1),up,s_,0,6,1,.2,'BRAKE CYLINDER','bar',((3.8,6.,'redplain'),))
    G['speed']=gauge(Q,DX,.0105,.0745,0,120,10,2,'SPEED','km/h',((100.,120.,'redplain'),),num=set(range(0,121,20)),cap=.0098)
    G['force']=gauge(Q,gx(1),up,s_,-200,200,50,10,'BRAKE     PULL','kN',((-200.,0.,'blue'),),num={-200,-100,0,100,200},cap=.0066); gauge(Q,gx(2),up,s_,0,16,4,1,'LINE','kV',((10.,12.5,'green'),),still=11.2); gauge(Q,gx(3),up,s_,0,48,12,2,'BATTERY','V',((0.,18.,'redplain'),),still=25.6)
    for i,t in((-3,'MAIN AIR'),(-2,'BRAKE PIPE'),(-1,'CYLINDER'),(1,'ENGINE FORCE'),(2,'LINE'),(3,'BATTERY')): plaque(Q,t,PC+[gx(i),0,0]+PZ*(-.0485),X_,PZ,.0056)
    L=[(gx(-3)-.031,'yellow','AIR|LOW',0),(gx(-3)+.031,'redplain','FIRE',0),(gx(-2)-.031,'yellow','SLIP',0),(gx(-2)+.031,'blue','SAND',0),(gx(-1)-.031,'yellow','DOORS',0),(gx(1)-.031+.022,'green','MAIN|SWITCH',1),(gx(1)+.042,'yellow','E-BRAKE',0),(gx(2)-.031,'redplain','OVER-|LOAD',0),(gx(2)+.031,'yellow','COM-|PRESSOR',1),(gx(3)-.031,'redplain','EARTH',0),(gx(3)+.031,'yellow','TRAIN|HEAT',0)]
    for x,m,t,lit in L:
        q=PC+[x,0,0]+PZ*(-.0665); lamp(Q,q,PN,.0052,m,bool(lit)); T=t.split('|')
        for i,s in enumerate(T): label(Q,s,q-PZ*(.0125+.0058*i),X_,.0039,'lettering',ez=PZ,res=2)
    PC[:]=o; q=np.array([x0+.020,5.6452,2.3893]); Q.lathe(q,X_,[(0,0),(0,.0030),(x1-x0-.040,.0030),(x1-x0-.040,0)],14,mi('bulb'),a=.10); Q.box((DX,5.6392,2.3908),(x1-x0-.020,.0014,.0120),bev=.0004,m=wr)          # small lamp under the hood, behind a shade
    # ---- switches between the levers
    c=np.array([DX-.004,5.4560,DT]); plate(Q,c,X_,.530,.108,.0040,'wrinkle',.006,ez=UP); [screw(Q,c+[a*.257,b*.046,.0040],Z,.0032) for a in(-1,1) for b in(-1,1)]
    for i,(t,k) in enumerate((('PANTO-|GRAPH','t'),('MAIN|SWITCH','t'),('COM-|PRESSOR','t'),('TRAIN|HEATING','u'),('DOORS','t'),('HEAD-|LIGHTS','r'),('CAB|LIGHT','r'),('WIPERS','r'),('BLOWER','r'))):
        p=c+[-.216+i*.054,.0145,.0040]; (toggle(Q,p,Z,UP,k=='t') if k in 'tu' else rotary(Q,p,Z,UP,{5:35,6:-35,7:-60,8:-60}[i])); T=t.split('|')
        for j,s in enumerate(T): label(Q,s,p-UP*(.0335+.0078*j-(0 if len(T)>1 else -.003)),X_,.0052,'lettering',ez=UP)
        if k in 'tu': label(Q,'ON',p+UP*.0215,X_,.0040,'lettering',ez=UP,res=2)
        else: [label(Q,s,p+UP*.0215*math.cos(a)+X_*.0215*math.sin(a),X_,.0040,'lettering',ez=UP,res=2) for s,a in(('0',-1.05),('1',0.),('2',1.05))]
    for x,t,m in((DX-.231,'HORN','black'),(DX+.231,'SAND','sheet')): p=np.array([x,5.347,DT]); plate(Q,p,X_,.052,.066,.0025,'wrinkle',.004,ez=UP); button(Q,p+[0,.0085,.0025],Z,.0135,m,.0125,dome=.002); label(Q,t,p+[0,-.0215,.0025],X_,.0075,'lettering',ez=UP)
    p=np.array([-1.075,5.560,DT]); plate(Q,p,X_,.120,.150,.0030,'yellow',.006,ez=UP); Q.lathe(p+[0,.016,.003],Z,[(0,.030),(.010,.030),(.012,.022),(.024,.018)],40,bl); Q.lathe(p+[0,.016,.003],Z,[(.022,.016),(.024,.0330),(.030,.0365),(.037,.0350),(.043,.0260),(.046,0)],48,mi('redplain')); label(Q,'EMERGENCY',p+[0,-.043,.0030],X_,.0112,'black',ez=UP); label(Q,'BRAKE',p+[0,-.060,.0030],X_,.0112,'black',ez=UP)
    # ---- levers
    quadrant(Q,DX-.375,.058,25,-45,'AIR BRAKE',[(25,'0'),(7.5,'1'),(-10,'2'),(-27.5,'3'),(-45,'4')]); quadrant(Q,DX+.352,.050,25,-45,'POWER',[(25,'0'),(11,'2'),(-3,'4'),(-17,'6'),(-31,'8'),(-45,'10')]); quadrant(Q,DX+.462,.050,25,-45,'ELECTRIC|BRAKE',[(25,'0'),(11,'2'),(-3,'4'),(-17,'6'),(-31,'8'),(-45,'10')])
    p=np.array([.170,5.425,DT]); plate(Q,p,X_,.108,.150,.0035,'wrinkle',.006,ez=UP); ex=X_; [label(Q,t,p+[.0470*math.sin(math.radians(a)),.0600*math.cos(math.radians(a))+.004,.0035],X_,.0100,'lettering',ez=UP) for t,a in(('F',-48),('0',0),('R',48))]; label(Q,'DIRECTION',p+[0,-.040,.0035],X_,.0078,'lettering',ez=UP); Q.lathe(p+[0,-.004,.0035],Z,[(0,.0245),(.0025,.0245),(.0040,.0215)],40,ch); PR=p+[0,-.004,.0045]
    for n_,q,x in(('loco_lever_air',lever_air(),DX-.375),('loco_lever_power',lever_power(),DX+.352),('loco_lever_brake',lever_brake(),DX+.462)): models[n_]=(q,at4(0,0,0)); places.append((n_,round(x,4),HY,HZ,'pitch +25 (0) .. -45 (full)'))
    models['loco_reverser']=(reverser(),at4(0,0,0)); places.append(('loco_reverser',*[round(float(v),4) for v in PR],'yaw -48 forwards, 0 none, +48 backwards'))
    k=Kit(); needle(k,.0400); models['loco_needle']=(k,at4(0,0,0)); k=Kit(); needle(k,.0560,.0021); models['loco_needle_speed']=(k,at4(0,0,0)); pit=round(math.degrees(TH)-90,3)
    for n_,k_,lo,hi in(('speed','loco_needle_speed',0,120),('pipe','loco_needle',0,8),('cylinder','loco_needle',0,6),('force','loco_needle',-200,200)): places.append((k_,n_,*[round(float(v),4) for v in G[n_][:,3]],'pitch',pit,'roll -135 at',lo,'.. +135 at',hi))
    # ---- radio with its receiver, sheet of the journey on a stalk, reading lamp
    p=np.array([.150,5.690,DT]); box(p[0]-.052,p[0]+.052,p[1]-.105,p[1]+.105,DT-.002,DT+.052,'wrinkle',.008); h=DT+.052
    Q.box((p[0]-.0265,p[1]+.004,h+.006),(.036,.150,.012),bev=.004,m=bl); Q.sweep([(-.011,-.007),(.011,-.007),(.013,0),(.011,.008),(-.011,.008),(-.013,0)],[((p[0]-.0265,p[1]+.004+y,h+.030-.010*(y/.08)**2*1.0),X_,Z) for y in np.linspace(-.062,.062,17)],m=bl); [Q.lathe((p[0]-.0265,p[1]+.004+e*.071,h+.008),Z,[(0,.0195),(.004,.0215),(.014,.0205),(.022,.0150),(.027,.0100),(.0275,0)],32,bl) for e in(-1,1)]
    Q.lathe((p[0]+.0265,p[1]+.060,h),Z,[(0,.0205),(.0012,.0205),(.0014,.0190),(.0006,0)],32,ch); [Q.lathe((p[0]+.0265+i*.0062,p[1]+.060+j*.0062,h+.0011),Z,[(0,.0019),(.0001,0)],8,bl) for i in range(-2,3) for j in range(-2,3) if abs(i)+abs(j)<4]; button(Q,np.array([p[0]+.0265,p[1]+.018,h]),Z,.0085,'yellow',.008); label(Q,'CALL',(p[0]+.0265,p[1]-.0005,h),X_,.0062,'lettering',ez=UP); rotary(Q,np.array([p[0]+.0265,p[1]-.030,h]),Z,UP,40,.0095); label(Q,'CHANNEL',(p[0]+.0265,p[1]-.0520,h),X_,.0056,'lettering',ez=UP); lamp(Q,np.array([p[0]+.0265,p[1]-.075,h]),Z,.0042,'green',True,.45); label(Q,'CONTROL  RADIO',(p[0],p[1]-.0945,h),X_,.0062,'lettering',ez=UP)
    P,r=cord([(p[0]-.0265,p[1]-.070,h+.016),(p[0]-.060,p[1]-.125,DT+.030),(p[0]-.030,p[1]-.160,DT+.0105),(p[0]+.030,p[1]-.150,DT+.0095),(p[0]+.066,p[1]-.110,DT+.0120),(p[0]+.054,p[1]-.080,DT+.024)],.0070,.0019,44,12); Q.tube(P,r,7,bl)
    sheet(Q,np.array([.240,5.795,2.600]),16.); Q.tube(bend([(.226,5.900,DT),(.226,5.900,2.420),(.236,5.812,2.478)],.05,7),.0070,18,ch); Q.lathe((.226,5.900,DT),Z,[(0,.028),(.004,.028),(.007,.022),(.010,.007)],32,bl)
    g=spl([(.365,5.930,DR),(.372,5.925,2.42),(.392,5.880,2.58),(.372,5.790,2.700),(.318,5.722,2.722)],60); Q.tube(g,.0052,14,ch); Q.lathe((.365,5.930,DR),Z,[(0,.030),(.006,.030),(.010,.024),(.014,.008)],36,bl); d=np.array([-.60,.46,-.62]); d/=np.linalg.norm(d); e=np.array([.318,5.722,2.722]); Q.lathe(e-d*.010,d,[(-.012,0),(-.012,.010),(.002,.013),(.022,.026),(.040,.031),(.0405,.0295),(.022,.0245),(.006,.012)],36,bl); Q.lathe(e-d*.010,d,[(.012,0),(.020,.0085),(.028,.0105),(.034,.0085),(.0375,0)],24,mi('bulb'),a=.50)
    # ---- things on the right desk
    mug(Q,(.735,5.660,DR),200); flask(Q,(.905,5.760,DR)); handlamp(Q,(1.085,5.560,DR),-24)
    k=np.array([.735,5.455,DR]); plate(Q,k,(.985,.174,0),.105,.148,.0075,'sheet',.001,ez=(-.174,.985,0),bev=.0004); quad(Q,-.0525,.058,.0525,.074,k+[0,0,.0075],np.array([.985,.174,0]),np.array([-.174,.985,0]),'redplain'); notes(Q,k+[0,0,.0079],np.array([.985,.174,0]),np.array([-.174,.985,0])); Q.lathe((.815,5.405,DR+.0045),(-.35,.93,0),[(0,0),(.006,.0012),(.018,.0040),(.128,.0040),(.131,.0030),(.131,0)],12,mi('blue'))          # note pad and pen
    # ---- windscreens: blinds, demister slots, motors of the wipers, bell
    for x0_,x1_,dr,m in((.110,1.000,.285,'blind'),(-1.000,-.110,.055,'blind')):
        c=wall(.55,3.250); y=c[1]-.040; Q.cyl((x0_,y,3.268),(x1_,y,3.268),.0215,24,m=mi(m)); [Q.box((x,y+.004,3.268),(.006,.060,.056),bev=.002,m=bl) for x in(x0_-.004,x1_+.004)]; q=np.linspace(0,1,9); W_=[(y+.0215+dr*.148*t*.9,3.268-dr*t) for t in q]; Q.grid(np.array([[(x,yy,zz) for x in(x0_+.008,x1_-.008)] for yy,zz in W_]),m=mi(m)); Q.grid(np.array([[(x,yy-.0008,zz) for x in(x0_+.008,x1_-.008)] for yy,zz in W_]),m=mi(m),flip=True); Q.cyl((x0_+.006,*W_[-1]),(x1_-.006,*W_[-1]),.0062,14,m=ch); Q.tube([((x0_+x1_)/2,W_[-1][0]-.006,W_[-1][1]),((x0_+x1_)/2,W_[-1][0]-.008,W_[-1][1]-.055)],.0014,6,bl); Q.lathe(((x0_+x1_)/2,W_[-1][0]-.008,W_[-1][1]-.050),(0,0,-1),[(0,.002),(.006,.0065),(.016,.0065),(.020,0)],16,bl)
    for x in np.linspace(-.93,.93,32):
        if abs(x-DX)<.0 or .19<x<.30 or .33<x<.40: continue
        y=wall(x,2.2)[1]; z=DT if x<xs else DR; Q.box((x,y-.045,z+.0008),(.040,.010,.0016),bev=.0006,m=bl); Q.box((x,y-.0508,z+.0016),(.044,.0024,.0024),bev=.0006,m=ch)
    for x in(-.665,.400): c=wall(x,3.285); Q.box((x,c[1]-.050,3.262),(.110,.090,.070),bev=.010,m=bl); Q.lathe((x-.055,c[1]-.052,3.262),(-1,0,0),[(0,.026),(.060,.026),(.066,.020),(.066,0)],28,bl); Q.tube(bend([(x+.05,c[1]-.05,3.275),(x+.11,c[1]-.05,3.275),(x+.11,c[1]-.045,3.298)],.02),.005,12,bl)
    c=wall(0,3.12,.0505); b=c+[0,-.022,-.055]; Q.tube(spl([c+[0,-.001,.018],c+[.0,-.022,.012],b+[.003,0,.028],b],16),.0028,8,mi('redplain')); Q.lathe(b,(0,0,-1),[(-.010,.003),(-.004,.008),(.000,.013),(.004,.0165),(.018,.0205),(.032,.0230),(.040,.0265),(.0415,.0262),(.036,.0215),(.010,.0150),(.006,0)],40,mi('brass')); Q.lathe(b+[0,0,-.030],(0,0,-1),[(0,.0016),(.010,.0016),(.012,.0045),(.018,.0050),(.021,0)],16,mi('brass')); Q.lathe(b+[0,0,.004],Z,[(0,.006),(.003,.0085),(.010,.0080),(.012,0)],20,mi('redplain'))          # small bell on a red ribbon
    [plaque(Q,t,wall(x,z)+[0,-.0004,0],X_,Z,cp) for t,x,z,cp in(('614',0.,2.62,.026),)]
    # ---- ceiling: lamp, loudspeaker, air
    c=np.array([.300,4.900,3.300]); Q.lathe(c,(0,0,-1),[(0,.104),(.010,.104),(.016,.099),(.018,.092)],64,ch); Q.lathe(c,(0,0,-1),[(.014,.0935)]+[(.016+.046*math.sin(t),.0925*math.cos(t)) for t in np.linspace(0,np.pi/2,12)],64,mi('bulb'),a=.345); [Q.box(c+[.099*math.cos(t),.099*math.sin(t),-.018],(.014,.010,.006),bev=.002,m=ch) for t in(.5,2.6,4.7)]
    c=np.array([-.360,5.330,3.300]); Q.lathe(c,(0,0,-1),[(0,.075),(.006,.075),(.009,.070),(.009,0)],56,pa); [Q.lathe(c+[.0095*math.cos(t)*k,.0095*math.sin(t)*k,-.0090],(0,0,-1),[(.0002,.0022),(.0003,0)],8,bl) for k in range(0,7) for t in np.arange(max(6*k,1))*2*np.pi/max(6*k,1)]; label(Q,'CONTROL',c+[0,-.095,0],REAR,.0110,'black',ez=(0,1,0))
    for x in(-.10,.60): c=np.array([x,5.360,3.300]); Q.lathe(c,(0,0,-1),[(0,.052),(.004,.052),(.010,.046),(.010,.040),(-.004,.036)],48,bl); [Q.box(c+[q,0,-.004],(.0025,2*math.sqrt(max(.037**2-q*q,1e-5)),.010),np.array([[.9,0,.43],[0,1,0],[-.43,0,.9]]),bev=.0008,m=bl) for q in np.linspace(-.030,.030,7)]
    # lining of the rear wall, over the bare bulkhead, with two joints
    e=[(ring(z)[0][0],ring(z)[-1][0],z) for z in np.linspace(FLZ,3.300,16)]; v,f=poly2d([(a,z) for a,_,z in e]+[(b,z) for _,b,z in e][::-1]); f=np.asarray(f); Q.add(np.c_[v[:,0],np.full(len(v),4.0411),v[:,1]],f[:,::-1],pa); [Q.box((x,4.0412,2.325),(.0045,.0014,1.94),m=bl) for x in(-.335,.560)]; [screw(Q,(x+s,4.0411,z),(0,1,0),.0042) for x in(-.335,.560) for s in(-.022,.022) for z in(1.50,1.95,2.40,2.85,3.20)]
    rear(Q,models,places); seat(Q)
    # ---- right wall behind the door: extinguisher; left wall: hooks with keys
    extinguisher(Q,at4(1.2745,4.325,FLZ+.42,90)); firesign(Q,(1.2742,4.325,2.36),(0,-1,0)); w=1.2742; plaque(Q,'MIND THE STEP|HOLD THE RAIL',(w,4.325,2.16),(0,-1,0),Z,.0130)
    for i,y in enumerate((4.24,4.32,4.40)): o=np.array([-w,y,2.62]); Q.lathe(o,(1,0,0),[(0,.0125),(.003,.0125),(.005,.006)],20,ch); Q.tube(bend([o,o+[.034,0,-.002],o+[.040,0,.022]],.012,6),.0032,12,ch)
    key(Q,np.array([-w+.026,4.32,2.6165]),'CABINET'); key(Q,np.array([-w+.026,4.24,2.6165]),'LAMP')
    return Q,models,places
def key(Q,p,txt):
    """square key on a ring with a tag"""
    a=np.linspace(0,2*np.pi,25)[:-1]; c=p+[0,0,-.016]; Q.tube(np.stack([np.full(24,c[0]),c[1]+.0165*np.sin(a),c[2]+.0165*np.cos(a)],1),.0010,8,mi('chrome'),close=True); o=c+[.001,-.006,-.017]; Q.cyl(o,o+[0,-.006,-.052],.0036,14,m=mi('chrome')); Q.box(o+[0,-.0062,-.056],(.0085,.0085,.014),bev=.001,m=mi('chrome')); t=c+[.0035,.010,-.040]; plate(Q,t,(0,1,0),.026,.044,.0012,'sheet',.005); label(Q,txt,t+[.0012,0,-.004],(0,.0001,-1.),.0046,'black',ez=(0,1,0),res=2)
def notes(Q,o,ex,ez):
    for i,(t,c) in enumerate((('LAST DAY',.0072),('signal at the bridge: 15 km/h',.0042),('barrier: 18.00',.0042),('concrete: 22.00',.0042),('bus from tomorrow  6.12',.0042))): label(Q,t,np.asarray(o)+ez*(.036-.0125*i-(0 if i==0 else .004)),ex,c,'black' if i else 'redplain',ez=ez,font=BOLD if i==0 else REG,res=2,off=.0002)
    w,f=stroke2d([(-.040,-.050),(-.010,-.049),(.018,-.0505),(.040,-.049)],.0008); Q.add(np.asarray(o)+w[:,:1]*ex+w[:,1:2]*ez+np.cross(ex,ez)*.0010,f,mi('blue'))
def sheet(Q,c,lean):
    """sheet of this journey in a holder, seen from the driver's side"""
    a=math.radians(lean); ez=np.array([0,math.sin(a),math.cos(a)]); ex=X_; n=np.cross(ex,ez); plate(Q,c,ex,.180,.240,.006,'black',.006,ez=ez); p=c+n*.006; plate(Q,p,ex,.162,.222,.0006,'paper',.001,ez=ez,bev=.0002); o=p+n*.0006; at_=lambda x,z:o+ex*x+ez*z
    for x in(-.070,.070): Q.box(at_(x,.109)+n*.003,(.018,.008,.014),np.stack([ex,n,ez],1),.0015,mi('chrome'))
    label(Q,'TRAIN 614',at_(-.074,.0905),ex,.0100,'black',ez=ez,mid=False,off=.0003); label(Q,'LAST SERVICE',at_(.074-text2d('LAST SERVICE',.0056,BOLD,1.,1.,3)[2],.0905),ex,.0056,'redink',ez=ez,mid=False,off=.0003); cols=(-.074,-.044,.020,.049)
    quad(Q,-.076,.0795,.076,.0805,o,ex,ez,'black',.0003); [label(Q,t,at_(x,.0725),ex,.0052,'black',ez=ez,mid=False,off=.0003,res=2) for t,x in zip(('km','place','leave','km/h'),cols)]; quad(Q,-.076,.0665,.076,.0669,o,ex,ez,'black',.0003)
    for i,(k,nm,t,v) in enumerate((('0,0','Summit','6.05','40'),('2,4','Upper tunnel','6.13','55'),('4,1','Forest halt','6.21','60'),('5,3','Signal','6.36','60'),('5,6','Great bridge','6.40','60'),('6,2','Lower tunnel','6.44','60'),('8,0','Lake shore','6.52','45'),('9,1','Station','7.02','25'))):
        z=.0560-.0165*i; [label(Q,s,at_(x,z),ex,.0062,'black',ez=ez,mid=False,off=.0003,res=2,font=BOLD if j==1 else REG) for j,(s,x) in enumerate(zip((k,nm,t,v),cols))]; quad(Q,-.076,z-.0088,.076,z-.0085,o,ex,ez,'black',.0003)
    w,f=stroke2d([(-.050,-.0065),(-.020,-.0050),(.010,-.0072),(.044,-.0050),(.072,-.0062)],[.0010,.0014,.0012,.0014,.0009]); Q.add(o+w[:,:1]*ex+w[:,1:2]*ez+n*.0011,f,mi('redink')); label(Q,'15',at_(.0655,.0008),ex,.0075,'redink',ez=ez,off=.0011,res=3)          # the red signal, written in by hand
    label(Q,'After the last run: hand in the keys.',at_(-.074,-.0860),ex,.0046,'black',ez=ez,mid=False,off=.0003,res=2,font=REG); label(Q,'GLACIER LINE',at_(-.074,-.1000),ex,.0062,'redink',ez=ez,mid=False,off=.0003)
    Q.box(at_(0,-.121)+n*.010,(.190,.030,.008),np.stack([ex,n,ez],1),.002,mi('black'))
def rear(Q,models,places):
    """rear wall of the cab: door to the machine room, breakers, handbrake"""
    y=4.0405; bl,ch,pa=mi('black'),mi('chrome'),mi('panel'); W_=lambda x,z,h=0.:np.array([x,y+h,z])
    # door
    x,w,z0,z1=.020,.640,FLZ+.035,3.215; c=W_(x,(z0+z1)/2); plate(Q,c,REAR,w+.080,z1-z0+.070,.010,'cab',.030); plate(Q,c+[0,.010,0],REAR,w+.012,z1-z0+.010,.0012,'black',.024); plate(Q,c+[0,.008,0],REAR,w,z1-z0,.020,'panel',.020); d=y+.028
    q=np.array([x,d,2.790]); plate(Q,q,REAR,.300,.420,.0055,'black',.050); plate(Q,q+[0,.0050,0],REAR,.262,.382,.0012,'black',.036); Q.lathe(W_(x-w/2+.055,2.330,.028),(0,1,0),[(0,.0250),(.006,.0250),(.0085,.0225),(.0085,.0110),(.030,.0100)],36,ch); Q.tube(bend([W_(x-w/2+.055,2.330,.050),W_(x-w/2+.055,2.330,.080),W_(x-w/2+.180,2.330,.080)],.022,8),.0095,18,ch); Q.lathe(W_(x-w/2+.055,2.240,.028),(0,1,0),[(0,.0155),(.004,.0155),(.0055,.0130),(.0035,.0062),(-.002,.0055)],28,ch)
    [Q.cyl((x+w/2+.004,d-.004,z),(x+w/2+.004,d-.004,z+.090),.0085,16,m=ch) for z in(1.56,2.28,2.98)]; lightning(Q,W_(x,2.500,.0282),REAR,Z,.090); plaque(Q,'HIGH VOLTAGE',W_(x,2.400,.028),REAR,Z,.0165,m='yellow',ink='black'); plaque(Q,'Lower the pantograph and earth the engine|before you open this door.',W_(x,2.120,.028),REAR,Z,.0088,m='sheet',ink='black',font=REG)
    for i in range(9): z=1.500+i*.032; Q.box((x,d+.002,z),(.420,.004,.015),bev=.0014,m=bl); Q.box((x,d+.0045,z+.0070),(.430,.010,.0038),np.array([[1,0,0],[0,.88,-.48],[0,.48,.88]]),bev=.001,m=pa)
    # behind the driver: cabinet with breakers, main switch of the battery, what to do
    x0,x1=-1.255,-.385; cx=(x0+x1)/2; Q.box((cx,y+.050,(FLZ+3.215)/2),(x1-x0,.102,3.215-FLZ),bev=.006,m=pa); d=y+.101; W2=lambda x,z,h=0.:np.array([x,d+h,z])
    f=np.array([cx,d,2.930]); plate(Q,f,REAR,.780,.420,.012,'black',.012); plate(Q,f+[0,.0118,0],REAR,.744,.384,.0006,'panel',.006)
    names=(('CAB LIGHT','HEAD LAMPS','TAIL LAMPS','RADIO','WIPERS','HEATER','BLOWER','HORN'),('CONTROL','BRAKE','PUMP 1','PUMP 2','FANS','DOORS','TRAIN','SPARE'))
    for r,row in enumerate(names):
        z=3.030-r*.185; Q.box(f*[1,1,0]+[0,.0165,z],(.700,.010,.036),bev=.002,m=ch)
        for i,t in enumerate(row):
            xx=cx+.0820*(3.5-i)*1.02; n_=2 if (i+r)%3 else 3
            for j in range(n_):
                a=xx+(j-(n_-1)/2)*.0180; Q.box((a,d+.036,z),(.0172,.044,.082),bev=.0016,m=mi('sheet')); Q.box((a,d+.0615,z),(.0172,.010,.044),bev=.0014,m=mi('sheet')); up=-1 if (r,i,j)==(1,7,0) else 1; Q.box((a,d+.0705,z+up*.006),(.0095,.016,.011),bev=.0014,m=bl if up>0 else bl); quad(Q,-.0060,-.0045,.0060,.0,(a,d+.0665,z-.0125),REAR,Z,'green' if up<0 else 'redplain')
            Q.cyl; Q.box((xx,d+.0655,z),(.0182*n_-.004,.0012,.0022),m=bl) if n_==3 else None; plate(Q,(xx,d+.0124,z-.066),REAR,.076,.0165,.0008,'sheet',.001,bev=.0002); label(Q,t,(xx,d+.0132,z-.066),REAR,.0062,'black',off=.0003,res=2)
    [screw(Q,f+[a*.374,.0120,b*.196],(0,1,0),.0040) for a in(-1,1) for b in(-1,1)]
    p=np.array([-.545,d,2.500]); plate(Q,p,REAR,.150,.180,.0030,'yellow',.008); Q.lathe(p+[0,.003,.010],(0,1,0),[(0,.042),(.010,.042),(.012,.036),(.018,.034)],44,bl); Q.box(p+[0,.036,.010],(.026,.034,.092),bev=.008,m=mi('redplain')); label(Q,'BATTERY',p+[0,.003,-.062],REAR,.0130,'black'); label(Q,'ON',p+[0,.003,.074],REAR,.0100,'black'); label(Q,'OFF',p+[-.060,.003,.010],REAR,.0085,'black')
    p=np.array([-1.030,d,2.485]); plate(Q,p,REAR,.250,.330,.0050,'black',.004); plate(Q,p+[0,.0050,0],REAR,.232,.312,.0004,'sheet',.001,bev=.0001); o=p+[0,.0054,0]; label(Q,'IF THE MAIN SWITCH TRIPS',o+[0,0,.130],REAR,.0118,'redplain'); quad(Q,-.105,.1165,.105,.1175,o,REAR,Z,'black')
    for i,t in enumerate(('1   Put the power lever to 0.','2   Look at the line voltage.','3   Wait ten seconds.','4   Close the main switch once.','5   If it trips again: stop at a safe','     place, call control on the radio.','','IF THE BRAKE PIPE LOSES AIR','1   Let the train stop. Do not fight it.','2   Turn the handbrake.','3   Walk along the train and listen.')): t and label(Q,t,o+[.104,0,.0985-.0190*i],REAR,.0078 if t[0]!='I' else .0088,'black' if t[0]!='I' else 'redplain',mid=False,font=REG if t[0]!='I' else BOLD,off=.0004,res=2)
    for z0,z1 in((FLZ+.10,1.800),(1.812,2.300)): plate(Q,(cx,d,(z0+z1)/2),REAR,x1-x0-.026,z1-z0,.014,'panel',.010,back=.003); c=np.array([x0+.050,d+.014,(z0+z1)/2]); Q.lathe(c,(0,1,0),[(0,.0125),(.0018,.0125),(.0026,.0110),(.0012,.0072),(-.004,.0060)],28,ch); Q.box(c+[0,.001,0],(.0075,.004,.0075),m=bl)
    plaque(Q,'TOOLS',(cx,d+.014,2.240),REAR,Z,.0120,screws=True); plaque(Q,'CHAINS   LAMPS   FLAGS',(cx,d+.014,1.740),REAR,Z,.0120,screws=True)
    # right side: handbrake with its housing and chain, countdown to the last day
    c=W_(.815,2.260); Q.box(c+[0,.020,-.010],(.230,.044,.300),bev=.012,m=pa); Q.lathe(c+[0,.040,0],(0,1,0),[(0,.060),(.012,.060),(.020,.046),(.030,.030)],44,bl); Q.box((.815,y+.018,1.720),(.085,.040,.740),bev=.006,m=pa); [screw(Q,c+[a*.098,.042,b],(0,1,0),.0060) for a in(-1,1) for b in(-.140,.120)]; plaque(Q,'HANDBRAKE',W_(.815,2.485),REAR,Z,.0200,screws=True); plaque(Q,'hold  >',W_(.900,2.120+.0,.0420) if 0 else W_(.815,2.446),REAR,Z,.0115,font=REG)
    M=at4(*(c+[0,.068,0])); models['loco_handbrake']=(handbrake(),at4(0,0,0)); places.append(('loco_handbrake',*[round(float(v),4) for v in M[:,3]],'roll 0 loose .. -1080 tight (three turns)'))
    p=W_(.815,2.860,.0016); plate(Q,p,(-.9994,0,.035),.330,.120,.0006,'paper',.001,ez=(.035,0,.9994),bev=.0002); ex,ez=np.array([-.9994,0,.035]),np.array([.035,0,.9994]); o=p+[0,.0006,0]; label(Q,'days to go',o-ex*.150+ez*.040,ex,.0140,'blue',ez=ez,font=REG,mid=False)
    for i in range(7):
        q=o+ex*(-.135+.045*i)-ez*.014; label(Q,str(7-i),q,ex,.034,'blue',ez=ez,font=REG)
        if i<6: w,f=stroke2d([(-.017,-.022+.004*(i%3)),(.002,.002),(.018,.024-.003*(i%2))],[.0014,.0024,.0012]); Q.add(q+w[:,:1]*ex+w[:,1:2]*ez+np.array([0,.0009,0]),f,mi('redplain'))
    a=np.linspace(0,2*np.pi,40); Q.tube(np.stack([o[0]+ex[0]*(.135+.022*np.cos(a)),np.full(40,o[1]+.0006),o[2]-.0138+ex[2]*.135+.0265*np.sin(a)],1),.0012,6,mi('redplain')); [plate(Q,o+ex*e*.150+ez*.054,ex,.040,.014,.0007,'sheet',.001,ez=ez,bev=.0002) for e in(-1,1)]
    for x_ in(.600,1.090): o=W_(x_,3.060); Q.lathe(o,(0,1,0),[(0,.017),(.004,.017),(.007,.008)],24,ch); Q.tube(bend([o,o+[0,.055,-.004],o+[0,.064,.030]],.018,7),.0045,14,ch); Q.lathe(o+[0,.064,.030],Z,[(-.006,.005),(0,.0075),(.006,.005),(.008,0)],16,ch)
    cap_(Q,W_(1.090,3.040,.040))
def cap_(Q,p):
    """the driver's red signal flag, rolled round its stick, hangs on the hook"""
    Q.cyl(p+[0,.006,.012],p+[.018,.004,-.460],.0065,16,m=mi('brass')); Q.tube(np.array([p+[0,.006,.012],p+[0,.010,.030],p+[0,.020,.030],p+[0,.022,.014],p+[0,.008,.006]]),.0018,8,mi('sheet')); a=np.linspace(0,1,40)
    n=26; V=[]; z=np.linspace(-.040,-.330,18)
    for i,h in enumerate(z): t=(h+.040)/(-.290); c=p+[.018*(-h/.46),.0055,h]; r=.0110+.0085*math.sin(math.pi*min(max(t,.02),.98))**.5; u=np.linspace(0,2*np.pi,n,endpoint=False); w=r*(1+.16*np.sin(3*u+h*22)+.07*np.sin(7*u-h*40)); V.append(np.stack([c[0]+w*np.cos(u),c[1]+w*np.sin(u),np.full(n,c[2])],1))
    V=np.array(V); i=np.arange(n); Q.add(V.reshape(-1,3),np.concatenate([np.stack([j*n+(i+1)%n,j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n],1) for j in range(len(z)-1)]),mi('redplain')); Q.tube([p+[.018*(.19/.46)+.0215*np.cos(u),.0055+.0215*np.sin(u),-.190] for u in np.linspace(0,2*np.pi,25)[:-1]],.0016,6,mi('sheet'),close=True)
