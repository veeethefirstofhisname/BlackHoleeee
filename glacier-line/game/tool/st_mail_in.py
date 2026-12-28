"""the mail carriage from inside: floor, boards, ceiling, door frame, cage, sorting table with pigeonholes, bench, desk, locker. Walls at x +-XI, y YB..YF, floor at FL"""
from st_mail_out import *; from st_mail_out import _I
import st_mail_pic as pic
XI,YB,YF,UP0=HW-.101,Y0+.101,Y1-.101,1.97; PW,PH=pic.PENCIL; PY=1.20; RW=.118; DW=(DOOR[0]-.012,DOOR[1]+.012)
RIBS=(-5.68,-4.66,-3.80,-2.95,-1.98,-1.10,-.17,.70,1.57,2.45,3.42,4.42)
def W(side,a,z,o=0.):
    """local axes of a wall or of what lies on a table: x to the right for who looks at it, y up (or away), z towards him. L R F B: walls left, right, front (uphill), back; TL TR: lying, seen from the middle, on something at the left or right wall"""
    M,t={'L':([[0,0,1],[1,0,0],[0,1,0]],(-XI+o,a,z)),'R':([[0,0,-1],[-1,0,0],[0,1,0]],(XI-o,a,z)),'F':([[1,0,0],[0,0,-1],[0,1,0]],(a,YF-o,z)),'B':([[-1,0,0],[0,0,1],[0,1,0]],(a,YB+o,z)),'TL':([[0,-1,0],[1,0,0],[0,0,1]],(o,a,z)),'TR':([[0,1,0],[-1,0,0],[0,0,1]],(o,a,z))}[side]; return np.array(M,float),np.array(t,float)
def dist(p,a,b): a,b=np.asarray(a,float),np.asarray(b,float); t=np.clip(((p-a)@(b-a))/((b-a)@(b-a)),0,1); return np.linalg.norm(p-a-t[:,None]*(b-a),axis=1)
WAYS=(((1.25,.70),(.20,.70)),((.20,.70),(-.30,1.15)),((.20,.70),(.12,-2.0)),((.12,-2.0),(.10,-4.25)),((.20,.70),(.10,3.9)),((.12,-1.9),(-.35,-1.9)))
def trod(v): """where the dust is trodden away: from the door to everything she came for"""; p=np.asarray(v)[:,:2]; d=np.min([dist(p,a,b) for a,b in WAYS],0); return np.clip(.95*np.exp(-(d/.27)**2.4),0,1)
def ink(K,i0,f):
    """places on the drawn picture for everything that was added since i0"""
    off=sum(len(l[0]) for l in K.L[:i0])
    for i in range(i0,len(K.L)): v,q,n,uv,m,a,c,w,tc=K.L[i]; K.L[i]=(v,q,n,uv,m,a,c,w,f(v)[q-off]); off+=len(v)
def tune(K,i0,c=None,w=None,a=None):
    """changes the wear (c), the wiped places (w) or the piece number (a) of everything since i0 by functions of the place"""
    for i in range(i0,len(K.L)): L=list(K.L[i]); L[6]=np.clip(c(L[0],L[6]),0,1) if c else L[6]; L[7]=np.clip(w(L[0],L[7]),0,1) if w else L[7]; L[5]=np.full(len(L[0]),a) if a is not None else L[5]; K.L[i]=tuple(L)
def wallink(v):
    """where the pencil stands on the wall: three painted boards at the left; everywhere else the empty edge of the picture"""
    v=np.asarray(v); u=np.where(v[:,0]<0,np.clip((v[:,1]-PY)/PW+.5,0,1),(v[:,1]>PY)*1.); return np.stack([u,np.clip((v[:,2]-UP0)/PH,0,1),np.zeros(len(v))],1)
NAIL=rivet(.0042,.0012,8); g0=np.random.default_rng(1974); plk=lambda:PLANK[int(g0.integers(0,12))]
def floor(K):
    n=17; w=2*XI/n; js=np.arange(-6.13,5.4,.55); N=[]
    for i in range(n):
        x=-XI+w*(i+.5); y=YB
        while y<YF-.05:
            c=js[(js>y+1.6)&(js<y+4.4)]; e=float(g0.choice(c)) if len(c) else YF; e=YF if YF-e<1.3 else e; ys=np.r_[np.arange(y+.0012,e-.03,.07),e-.0012]; P=np.stack([np.full(len(ys),x)+.0006*np.sin(ys*1.3+i),ys,FL-.0142+.0006*np.sin(ys*2.1+i*2)-.0010*trod(np.c_[np.full(len(ys),x),ys])],1); K.sweep(rect(w-.0026,.028,.0028),P,(0,0,1),m=I.floor,v0=plk()-(1.5*w+.028),w=trod);
            for j in js[(js>y+.1)&(js<e-.1)]: N+=[(x-w*.30,j+g0.normal(0,.006),FL-.0006),(x+w*.30,j+g0.normal(0,.006),FL-.0006)]
            N+=[(x+s*w*.30,q,FL-.0006) for s in(1,-1) for q in(y+.022,e-.022)]; y=e
    i0=len(K.L); K.many(np.array(N),(0,0,1),NAIL,m=I.rusty); tune(K,i0,w=lambda v,w:trod(v))
    K.box((0,(YB+YF)/2,1.0170),(2*XI+.03,YF-YB+.03,.004),m=I.black,r=.001)                    # tarred sheet below the boards: no daylight through the joints
def horiz(K,side,a0,a1,z,h,th=.016,m=None,o=0.,cuts=()):
    """one lying board of a wall from a0 to a1"""
    s=1 if side in('L','F') else -1; R,t=W(side,a0 if s>0 else a1,z,o); L=a1-a0; xs=sorted({0.,L,*[abs(c-(a0 if s>0 else a1)) for c in cuts if a0<c<a1]}|set(np.arange(.3,L-.1,.3).round(3).tolist())); xs[0]+=.0008; xs[-1]-=.0008; K.push(R,t); j=g0.normal(0,.00035); K.sweep(rect(h-.0012,th,.0042),[(x,0,-th/2+j) for x in xs],(0,0,1),m=I.board if m is None else m,v0=plk()-(1.5*h+th)); K.pop()
def ceilz(x): return float(roofz(x,-.064))
def boards(K):
    """varnished boards below, painted ones above, everything that covers their joints"""
    w=.0985
    for side,a0,a1 in(('L',YB,YF),('R',YB,DW[0]-.02),('R',DW[1]+.02,YF),('F',-XI,XI),('B',-XI,XI)):
        n=round((a1-a0)/w); q=(a1-a0)/n
        for i in range(n):
            R,t=W(side,a0+q*(i+.5),0,abs(g0.normal(0,.0003))); K.push(R,t); K.box((0,(FL+1.957)/2,-.008),(q-.0010,1.957-FL,.016),r=.0034,g=1,v0=plk(),m=I.varnish,ins=.008,ce=.75); K.pop()
        s=1 if side in('L','F') else -1; R,t=W(side,(a0+a1)/2,0); K.push(R,t); L=a1-a0
        K.sweep(rect(.112,.018,.004),[(-L/2,FL+.056,.0085),(L/2,FL+.056,.0085)],(0,0,1),m=I.varnish,v0=plk()-(1.5*.112+.018)); K.sweep(rail_(),[(-L/2,1.962,0),(L/2,1.962,0)],(0,0,1),m=I.varnish); K.pop()
    for sx in(1,-1):                                                                      # beads in the four corners
        for y,sy in((YB,1),(YF,-1)): x=sx*XI; K.between((x-sx*.019,y-sy*.004,FL+.02),(x+sx*.004,y+sy*.019,1.955),m=I.varnish,r=.0065,g=2,v0=plk()); K.between((x-sx*.016,y-sy*.004,1.985),(x+sx*.004,y+sy*.016,3.222),m=I.post,r=.0060); K.between((x-sx*.0385,y-sy*.004,1.9385),(x+sx*.004,y+sy*.0385,1.9875),m=I.varnish,r=.0060,g=2,v0=plk())
    J={0:(-3.80,-.17,2.45),1:(-4.66,-1.98,.70,3.42),2:(-2.95,-1.10,1.57,4.42)}
    for side in('L','R'):
        k=0
        while True:
            z0=UP0+RW*k; z1=z0+RW; h=min(RW,3.215-z0)
            if h<.03: break
            cut=[YB,*J[k%3],YF]; seg=list(zip(cut[:-1],cut[1:])); out=[]
            for a,b in seg:
                parts=[(a,b)]
                for y in WINS[1 if side=='R' else -1]:
                    if z1>WZ-WH/2-.03 and z0<WZ+WH/2+.03: parts=[p for a_,b_ in parts for p in((a_,min(b_,y-WW/2-.014)),(max(a_,y+WW/2+.014),b_)) if p[1]-p[0]>.03]
                if side=='R' and z0<DOOR[3]+.01: parts=[p for a_,b_ in parts for p in((a_,min(b_,DW[0]-.02)),(max(a_,DW[1]+.02),b_)) if p[1]-p[0]>.03]
                out+=parts
            for a,b in out: horiz(K,side,a,b,z0+h/2,h,cuts=(PY-PW/2,PY+PW/2) if side=='L' else ())
            k+=1
    for side,xs in(('F',(0.,)),('B',(.52,-.52))):
        k=0
        while True:
            z0=UP0+RW*k; z1=z0+RW
            if z0>3.36: break
            if z1<3.10:
                parts=[(-XI,XI)]
                for x in xs:
                    if z1>WZ-WH/2-.03 and z0<WZ+WH/2+.03: parts=[p for a_,b_ in parts for p in((a_,min(b_,x-WW/2-.014)),(max(a_,x+WW/2+.014),b_)) if p[1]-p[0]>.03]
                [horiz(K,side,a,b,(z0+z1)/2,RW) for a,b in parts]
            else:
                q=np.linspace(-XI,XI,49); top=np.minimum(roofz(q,-.035),z1-.0008 if z1<3.36 else 9.); ok=top>z0+.004; q,top=q[ok],top[ok]; R,t=W(side,0,0,-.016); K.push(R,t); K.plate(np.concatenate([[(q[0],z0+.0008),(q[-1],z0+.0008)],np.stack([q,top],1)[::-1]]),.016,r=.004,m=I.board); K.pop()
            k+=1
    # dark lining behind the joints
    for s in(1,-1):
        H=[rrect(s*y-WW/2-.012,WZ-WH/2-.012,s*y+WW/2+.012,WZ+WH/2+.012,.05,4) for y in WINS[s]]+([np.array([(DW[0],1.02),(DW[1],1.02),(DW[1],3.09),(DW[0],3.09)])] if s>0 else []); o=[(s*(YB if s>0 else YF),1.0),(s*(YF if s>0 else YB),1.0),(s*(YF if s>0 else YB),3.21),(s*(YB if s>0 else YF),3.21)]; K.skin(sideF(s),o,H,.4,I.coal,off=.0835,flip=True)
    for e,xs in((-1,(-.52,.52)),(1,(0.,))):
        R,t=endR(e,0,0,-.0835); sg=1 if e<0 else -1; q=np.linspace(-XI,XI,25); K.skin(lambda U,R=R,t=t:(np.c_[np.asarray(U),np.zeros(len(U))]@R.T+t,(R[:,2])[None]),np.concatenate([[(-XI,1.),(XI,1.)],np.stack([q,roofz(q,-.03)],1)[::-1]]),[rrect(sg*x-WW/2-.012,WZ-WH/2-.012,sg*x+WW/2+.012,WZ+WH/2+.012,.05,4) for x in xs],.4,I.coal,flip=True)
def rail_():
    """moulding of the dado rail: x runs down, y towards the room"""
    return fil([(.026,.0),(.026,.007),(.016,.011),(.010,.021),(-.006,.026),(-.017,.026),(-.022,.021),(-.022,0)],[.0,.002,.003,.004,.004,.004,.003,0],3)
def ceiling(K):
    S=np.linspace(-1.262,1.262,19); w=S[1]-S[0]; soot=lambda v:.5-.42*np.exp(-((np.hypot(v[:,0]+.80,v[:,1]-2.10)/.40)**2))
    for i in range(18):
        s=(S[i]+S[i+1])/2; J=[YB,*((-2.95,.70,3.42) if i%2 else (-4.66,-1.10,2.45)),YF]
        for a,b in zip(J[:-1],J[1:]): ys=np.r_[np.arange(a+.0008,b-.06,.30),b-.0008]; p,n=onroof(np.full(len(ys),s),ys,-.058+g0.normal(0,.0003)); K.sweep(rect(w-.0012,.012,.0034),p,n[0],m=I.board,v0=plk()-.5*w)
    i0=0
    for y in(*RIBS,YB+.026,YF-.026):
        S2=np.linspace(-1.245,1.245,56); p,n=onroof(S2,np.full(56,y),-.0695); K.sweep(rect(.050,.012,.0036),p,n,m=I.post); q,m_=onroof(np.linspace(-1.12,1.12,11),np.full(11,y),-.0757); K.many(q,-m_,SCR,m=I.post)
        if abs(y)<5.3:
            for side in(('L',) if DOOR[0]-.10<y<DOOR[1]+.10 else ('L','R')): R,t=W(side,y,0); K.push(R,t); K.box((0,(1.985+3.19)/2,.006),(.050,3.19-1.985,.012),g=1,r=.0036,m=I.post); K.many([(0,z,.0121) for z in np.linspace(2.06,3.08,5)],(0,0,1),SCR,m=I.post); K.pop()
    tune(K,i0,c=lambda v,c:np.minimum(c,soot(v)))
    for side in('L','R'): R,t=W(side,(YB+YF)/2,ceilz(XI)+.004); K.push(R,t); L=(YF-YB)/2; K.sweep(fil([(0,0),(.024,0),(.022,.010),(.010,.022),(0,.024)],[0,.001,.008,.008,.001],3),[(-L,0,0),(L,0,0)],(0,0,1),m=I.post); K.pop()
    for y in(-4.65,-1.55,.75,4.35):                                                      # the ventilators from below: ring and turning disc
        z=float(roofz(0,-.064)); K.lathe((0,y,z+.004),(0,0,-1),[(0,.135),(.008,.135),(.014,.128),(.014,.108),(.006,.104)],48,I.post,.003); K.lathe((0,y,z-.001),(0,0,-1),[(0,.0),(0,.106),(.004,.106),(.004,0)],48,I.coal,.001)
        for a in np.arange(12)*math.pi/6: d=np.array([math.cos(a),math.sin(a),0]); K.box(np.array([0,y,z-.008])+d*.064,(.074,.022,.0030),rot((0,0,1),math.degrees(a)),r=.0010,m=I.post)
        K.lathe((0,y,z-.004),(0,0,-1),[(0,.030),(.006,.030),(.010,.012),(.026,.010),(.032,.014),(.038,.012),(.041,0)],24,I.brass,.002)
def doorframe(K):
    """posts, head, threshold; at the rear post somebody tried for a long time to get out"""
    for y,s in((DOOR[0],-1),(DOOR[1],1)): K.between((1.190,y+s*.001,FL),(1.3005,y+s*.030,3.080),m=I.post,r=.004,w=lambda v,yy=y:.85*np.exp(-((v[:,2]-2.05)/.45)**2)); K.between((XI-.016,y-s*.004,FL),(XI+.001,y+s*.082,3.135),m=I.varnish,r=.004,g=2,ins=.01,v0=plk(),w=lambda v:.8*np.exp(-((v[:,2]-2.05)/.5)**2)); K.many([(XI-.0162,y+s*.040,z) for z in np.linspace(FL+.15,3.0,7)],(-1,0,0),SCR,m=I.brass)
    K.between((1.190,DOOR[0]-.03,DOOR[3]),(1.3005,DOOR[1]+.03,DOOR[3]+.03),m=I.post,r=.004); K.between((XI-.017,DOOR[0]-.095,DOOR[3]-.004),(XI+.001,DOOR[1]+.095,DOOR[3]+.082),m=I.varnish,r=.004,g=1,ins=.01,v0=plk())
    # threshold of ribbed plate, bright in the middle
    K.between((1.150,DOOR[0]-.001,FL-.006),(1.3205,DOOR[1]+.001,FL+.0035),m=I.worn,r=.0016,w=trod); X,Y=np.meshgrid(np.arange(1.166,1.312,.021),np.arange(DOOR[0]+.02,DOOR[1]-.01,.036)); P=np.stack([X.ravel(),Y.ravel()+.018*((np.arange(X.size)//1)%X.shape[1]%2),np.full(X.size,FL+.0035)],1); knob=MK(6); knob.lathe((0,0,0),(0,0,1),[(-.0005,.0118),(.0008,.0100),(.0016,.0060),(.0018,0)],10,0,c=[.2,.8,1.,1.]); L=knob.L[0]; V=L[0].copy(); V[:,1]*=.36; knob.L[0]=(V,*L[1:]); q=[P[(np.arange(len(P))%2)==j] for j in(0,1)]; [K.many(q[j],(0,0,1),kn(knob,45 if j else -45),m=I.worn,turn=False,w=.8) for j in(0,1)]
    # where the handle was: a blank plate; scratches and gouges beside it
    R,t=W('R',DOOR[1]+.040,1.84,.0172); K.push(R,t); K.plate(rr(.052,.150,.006,3),.0022,(0,-.16,0),r=.0008,m=I.iron); K.many([(sx*.018,-.16+sy*.062,.0022) for sx in(1,-1) for sy in(1,-1)],(0,0,1),SCR,m=I.steel); g=np.random.default_rng(14)
    for i in range(26):
        a=math.radians(g.normal(20,26)); l=g.uniform(.012,.062); c=np.array([g.normal(.004,.016),g.normal(.045,.085)]); w=g.uniform(.0007,.0030); d=np.array([math.cos(a),math.sin(a)]); n=np.array([-d[1],d[0]]); u=np.linspace(-1,1,7); wv=w*np.sqrt(np.clip(1-np.abs(u)**1.7,0,1)); mid=c+d*u[:,None]*l/2+n*(u[:,None]**2)*l*g.normal(0,.10)
        if np.abs(mid[:,0]).max()>.036: continue
        V=np.concatenate([np.c_[mid-n*wv[:,None],np.full(7,.0004)],np.c_[mid,np.full(7,.00065)],np.c_[mid+n*wv[:,None],np.full(7,.0004)]]); j=np.arange(6); K.add(V,np.concatenate([np.stack([j,j+1,j+8,j+7],1),np.stack([j+7,j+8,j+15,j+14],1)]),(0,0,1),np.c_[V[:,0],V[:,1]+plk()],I.raw,None,.5,.3)
    K.pop()
def kn(k,deg): o=MK(7); o.copy(k,rot((0,0,1),deg)); return o
def sills(K):
    """a narrow board under every window"""
    for side,ys in(('L',WINS[-1]),('R',WINS[1]),('F',(0.,)),('B',(.52,-.52))):
        for y in ys: R,t=W(side,y,2.178); K.push(R,t); K.box((0,-.010,.026),(.80,.020,.052),r=.005,g=0,m=I.varnish,ins=.01,v0=plk()); [K.box((x,-.045,.012),(.018,.052,.022),r=.003,g=1,m=I.varnish) for x in(-.3,.3)]; K.pop()
def wood(K,lo,hi,m=None,g=None,r=.003,ins=.012,**k): K.between(lo,hi,m=I.oak if m is None else m,g=g,r=r,ins=ins,v0=k.pop('v0',g0.random()*3),**k)
def sorting(K,labels=True):
    """the sorting table with its pigeonholes at the left wall, y -3.15 to -.65"""
    y0,y1,xw=-3.15,-.65,-XI; xf=-.622; zt=1.850
    wood(K,(xw+.002,y0,zt-.040),(xf-.018,y1,zt-.0035),g=1); K.between((xw+.004,y0+.003,zt-.0036),(xf-.020,y1-.003,zt),m=I.lino,r=.0012,w=lambda v:.55*np.exp(-((v[:,1]+1.85)/.55)**4)); K.between((xf-.020,y0-.004,zt-.042),(xf,y1+.004,zt+.0015),m=I.varnish,g=1,r=.007,seg=2,ins=.0,v0=plk(),w=lambda v:.85*np.exp(-((v[:,1]+1.85)/.7)**4))
    for y in(y0+.045,-1.9,y1-.045):                                                      # legs with chamfered edges, rails, drawers
        for x in(xf-.075,xw+.045): K.sweep(rect(.056,.056,.006,seg=2),[(x,y,FL),(x,y,zt-.040)],(0,1,0),m=I.varnish);
        wood(K,(xw+.05,y-.014,FL+.14),(xf-.08,y+.014,FL+.20),I.varnish,0)
    wood(K,(xf-.060,y0+.05,zt-.150),(xf-.038,y1-.05,zt-.040),I.varnish,1); wood(K,(xf-.090,y0+.05,FL+.145),(xf-.062,y1-.05,FL+.195),I.varnish,1)
    for i,y in enumerate((-2.72,-2.18,-1.55,-1.02)):
        o=(.012,.0,.055,.004)[i]; wood(K,(xf-.052+o,y-.205,zt-.142),(xf-.034+o,y+.205,zt-.050),I.varnish,1,.004); cup(K,(xf-.034+o,y,zt-.092))
        if o>.04: wood(K,(xf-.30,y-.195,zt-.135),(xf-.052+o,y-.183,zt-.060),I.pine,0); wood(K,(xf-.30,y+.183,zt-.135),(xf-.052+o,y+.195,zt-.060),I.pine,0); wood(K,(xf-.30,y-.183,zt-.134),(xf-.052+o,y+.183,zt-.127),I.pine,1)
    # shelf below for bags
    for k in range(4): wood(K,(xw+.03+k*.125,y0+.05,FL+.200),(xw+.03+k*.125+.118,y1-.05,FL+.218),I.raw,1)
    # the frame: back boards, sides, uprights, shelves with a slot for the label
    nx,nz=11,8; z0,z1=zt+.120,3.052; x0,x1=xw+.004,xw+.285; q=(y1-y0-.036)/nx; h=(z1-z0-.022)/nz
    for k in range(9): wood(K,(xw+.001,y0+.01,z0+k*(z1-z0)/9+.0006),(xw+.011,y1-.01,z0+(k+1)*(z1-z0)/9-.0006),I.pine,1,.0015)
    for y in(y0,y1-.020): wood(K,(xw+.002,y,zt),(x1+.012,y+.020,z1+.020),I.varnish,2,.004)
    wood(K,(xw+.002,y0-.012,z1),(x1+.022,y1+.012,z1+.022),I.varnish,1,.005); C=[]
    for j in range(nz):
        z=z0+j*h; wood(K,(x0+.006,y0+.020,z),(x1,y1-.020,z+.012),I.oak,1,.0025,w=0.); K.between((x1-.003,y0+.020,z-.0065),(x1+.0065,y1-.020,z+.0195),m=I.oak,g=1,r=.002,v0=.3+j*.31)
        for i in range(nx+1):
            y=y0+.018+i*q
            if 0<i<nx: wood(K,(x0+.006,y-.0045,z+.012),(x1-.004,y+.0045,z+h),I.oak,2,.0022)
            if i<nx: C.append((x1+.0066,y+q/2,z+.0065,j,i))
    lab=[]; pr=[0,1,2,0,1,2]+list(range(3,47)); g=np.random.default_rng(8); order=[]
    for j in range(nz):
        for i in range(nx): order.append((nz-1-j)*nx+i)
    names=(pr+[int(g.integers(47,50)) for _ in range(60)])[:nx*nz]
    for (x,y,z,j,i),n in zip(C,[names[k] for k in order]):
        if n>=47 and g.random()<.45: continue
        lab.append(n); R,t=W('L',y,z,0); t[0]=x; r=rot((0,0,1),g.normal(0,.7)); K.push(R@r,t); slip(K,'label%d'%n,.106,.0196,.0004,bow=.0006*g.random()); [K.box((sx*.0545,0,.0012),(.004,.0225,.0028),r=.0006,m=I.brass) for sx in(1,-1)]; K.box((0,-.0108,.0010),(.110,.0020,.0024),r=.0006,m=I.brass); K.pop()
    return dict(x0=x0+.012,x1=x1,y0=y0+.018,q=q,z0=z0+.012,h=h,nx=nx,nz=nz,names=[names[k] for k in order])
def cup(K,p,n=(1,0,0)):
    """a cup pull of brass on a drawer"""
    F=np.stack([np.cross((0,0,1),n),(0,0,1),np.asarray(n,float)],1); K.push(F,p); u=np.linspace(0,np.pi,15); v=np.linspace(0,np.pi/2,7); U,V=np.meshgrid(u,v); X=np.stack([.042*np.cos(U)*np.cos(V*.0),.018*np.sin(U)*np.cos(V)-.004,.0012+.020*np.sin(V)*np.sin(U)],-1); K.grid(X,None,I.brass,.5,.8,w=.7); K.grid(X[:, ::-1]*[1,.94,.90],None,I.brass,.5,.2); K.plate([(-.050,-.006),(.050,-.006),(.047,.016),(.02,.021),(-.02,.021),(-.047,.016)],.0014,r=.0005,cr=.004,m=I.brass); K.many([(s*.045,.004,.0014) for s in(1,-1)],(0,0,1),SCR,m=I.brass); K.pop()
def slip(K,name,w,h,z=0.,bow=0.,m=None,n=5,c=.5):
    """a piece of printed paper from one of the two sheets, lying in local x,y, slightly bowed, seen from +z"""
    u0,v0,u1,v1=pic.R[name]; m=(I.paper if name[:5] in('label','lette') else I.sheet) if m is None else m; X,Y=np.meshgrid(np.linspace(-1,1,n),np.linspace(-1,1,3)); Z=z+bow*(1-X**2) if np.isscalar(bow) else z+bow(X,Y); e=np.where((np.abs(X)>.99)|(np.abs(Y)>.99),.62,.5); K.grid(np.stack([X*w/2,Y*h/2,Z],-1),np.stack([u0+(X+1)/2*(u1-u0),v0+(Y+1)/2*(v1-v0)],-1),m,None,c if c!=.5 else e)
def cage(K):
    """the wire partition in front of the valuables, its door stands open"""
    y=-3.35; L_=Lp(.040,.005); xa,xb,zt=-.28,.66,3.052; g=np.random.default_rng(31)
    def frame_(x0,x1,z0,z1,R=None,t=(0,0,0),mid=()):
        K.push(R,t); [K.sweep(L_,[(x,0,z0),(x,0,z1)],(0,1,0) if s>0 else (-1,0,0),m=I.grey) for x,s in((x0,-1),(x1,1))]; [K.between((x0,-.003,z-.020),(x1,.003,z+.020),m=I.grey,r=.0012) for z in(z0+.02,z1-.02,*mid)]; [K.many([(x,.003,z) for z in np.linspace(z0+.05,z1-.05,8)],(0,1,0),RIV,m=I.grey) for x in(x0+.012,x1-.012)]
        # woven wire: every wire waves over and under the crossing ones
        p=.0475; r=.0016
        for ax in(0,1):
            lo,hi,a0,a1=(x0+.004,x1-.004,z0+.004,z1-.004) if ax==0 else (z0+.004,z1-.004,x0+.004,x1-.004)
            for j,a in enumerate(np.arange(lo+p*.6,hi,p)): b=np.arange(a0,a1+p/4,p/2); b[-1]=min(b[-1],a1); q=r*1.05*np.cos(np.pi*(b-a0-p*.5)/p+np.pi*(j+ax)); W_=.0010*np.sin(b*3+j); P=np.stack([a+W_,q,b],1) if ax==0 else np.stack([b,q,a+W_],1); K.tube(P,r,5,I.grey,ends=None,c=.62)
        K.pop()
    for x0,x1 in((-XI+.002,xa),(xb,XI-.002)): frame_(x0,x1,FL+.002,zt,None,(0,y,0),(2.05,))
    K.between((xa-.02,y-.004,zt-.04),(xb+.02,y+.004,zt),m=I.grey,r=.0012); x=np.linspace(-XI+.01,XI-.01,40); K.plate(np.concatenate([[(-XI+.01,zt),(XI-.01,zt)],np.stack([x,roofz(x,-.070)],1)[::-1]]),.012,(0,y+.006,0),(1,0,0),(0,0,1),r=.002,m=I.varnish)
    R=rot((0,0,1),118.); w=xb-xa-.012; frame_(-w,-.004,FL+.012,zt-.045,R,(xb-.002,y-.004,0),(2.05,))
    for z in(1.45,2.65): K.cyl((xb+.002,y+.004,z-.035),(xb+.002,y+.004,z+.035),.0085,16,m=I.steel); K.box((xb+.020,y+.005,z),(.034,.005,.052),m=I.steel,r=.001)
    K.push(R,(xb-.002,y-.004,0)); K.box((-w+.028,.010,2.04),(.058,.020,.110),m=I.black,r=.003); K.lathe((-w+.028,.020,2.055),(0,1,0),[(0,.013),(.004,.013),(.006,.007),(.030,.0065),(.034,.014),(.046,.016),(.052,.010),(.053,0)],20,I.brass,.002,w=.7); K.box((-w+.028,.0205,2.012),(.004,.002,.013),m=I.coal,r=.0005); K.pop(); K.box((xa-.004,y+.012,2.045),(.030,.024,.080),m=I.black,r=.002)
    R_,t=W('F',.19,3.115); t[1]=y+.006+.0008; K.push(np.array([[-1,0,0],[0,0,1],[0,1,0]],float),(-.80,y+.0062,2.62)); K.plate(rr(.300,.110,.010,4),.0016,r=.0006,m=I.enamel); K.many([(sx*.135,sy*.041,.0016) for sx in(1,-1) for sy in(1,-1)],(0,0,1),SCR,m=I.steel); K.pop(); e=(np.array([[-1,0,0],[0,0,1],[0,1,0]],float)); text(K,'VALUABLES',.030,e,np.array([-.80,y+.0062,2.632]),I.enamelb,off=.0020,sp=1.08); text(K,'CLERK ONLY',.018,e,np.array([-.80,y+.0062,2.590]),I.red,off=.0020,sp=1.12)
def bench(K):
    """a chest to sit on, at the right wall, y 2.95 to 4.75: tools and wedges are inside"""
    y0,y1,x0=2.95,4.75,.795; zs=1.500
    for i in range(3): z0=FL+.03+i*.137; wood(K,(x0+.020,y0+.02,z0),(x0+.038,y1-.02,z0+.135),I.varnish,1,.004)
    for y in(y0+.012,(y0+y1)/2,y1-.012): wood(K,(x0+.004,y-.030,FL),(x0+.022,y+.030,zs-.028),I.varnish,2,.004)
    for y in(y0,y1-.018): [wood(K,(x0+.02,y,FL+.01+i*.21),(XI-.002,y+.018,FL+.01+i*.21+.208),I.varnish,0,.004) for i in range(2)]
    wood(K,(x0+.004,y0,zs-.052),(x0+.030,y1,zs-.026),I.varnish,1,.004)
    for a,b in((y0-.012,(y0+y1)/2-.002),((y0+y1)/2+.002,y1+.012)):                       # two lids of three boards each
        for i in range(3): d=(XI-.030-x0+.018)/3; K.between((x0-.018+d*i,a,zs-.026),(x0-.018+d*(i+1)-.0014,b,zs),m=I.oak,g=1,r=.005 if i else .009,seg=2,ins=.014,v0=.2+.31*i+a*.1,w=lambda v:.75*np.exp(-((v[:,1]-4.10)/.30)**2)*np.exp(-((v[:,0]-.95)/.16)**2))
        for y in(a+.22,b-.22): K.box((x0+.17,y,zs-.034),(.30,.052,.016),m=I.varnish,r=.002); K.box((XI-.040,y,zs+.0012),(.070,.030,.0024),m=I.iron,r=.0008); K.cyl((XI-.030,y-.028,zs+.002),(XI-.030,y+.028,zs+.002),.0055,12,m=I.iron); K.many([(XI-.052,y+s*.009,zs+.0024) for s in(1,-1)],(0,0,1),SCR,m=I.steel)
        K.box((x0+.001,(a+b)/2,zs-.070),(.006,.046,.090),m=I.iron,r=.001); K.tube(ringat((x0-.004,(a+b)/2,zs-.098),(1,0,0),.014,22),.0026,8,I.steel,close=True)
    # back rest: two boards on the wall
    for z in(1.80,1.90): R,t=W('R',(y0+y1)/2,z); K.push(R,t); K.box((0,0,.016),(y1-y0,.088,.020),r=.007,seg=2,g=0,ins=.012,m=I.oak,v0=.4+z); K.pop()
def desk(K):
    """the desk of the clerk under the left window, y 3.50 to 4.62"""
    y0,y1,x0,x1=3.50,4.62,-XI,-.705; zt=1.842
    for i in range(4): d=(x1-x0-.012)/4; K.between((x0+.002+d*i,y0,zt-.026),(x0+.002+d*(i+1)-.0008,y1,zt),m=I.oak,g=1,r=.0028 if i<3 else .008,seg=2,ins=.012,v0=.21+.23*i,w=lambda v:.7*np.exp(-((v[:,1]-4.05)/.32)**2)*np.exp(-((v[:,0]+.80)/.14)**2))
    K.between((x0+.001,y0-.004,zt),(x0+.019,y1+.004,zt+.075),m=I.varnish,g=1,r=.004)
    for y in(y0+.035,y1-.035): [K.sweep(rect(.048,.048,.006),[(x,y,FL),(x,y,zt-.026)],(0,1,0),m=I.varnish) for x in(x1-.05,x0+.03)]; wood(K,(x0+.03,y-.011,zt-.13),(x1-.06,y+.011,zt-.026),I.varnish,0)
    wood(K,(x1-.056,y0+.04,zt-.045),(x1-.038,y1-.04,zt-.026),I.varnish,1); wood(K,(x1-.056,y0+.04,zt-.150),(x1-.038,y1-.04,zt-.132),I.varnish,1)
    for a,b,o in((y0+.065,y0+.55,.0),(y0+.565,y1-.065,.030)):
        wood(K,(x1-.050+o,a,zt-.130),(x1-.032+o,b,zt-.047),I.varnish,1,.004); cup(K,(x1-.032+o,(a+b)/2,zt-.086))
        if o: wood(K,(x1-.40,a+.01,zt-.125),(x1-.04+o,a+.022,zt-.060),I.pine,0); wood(K,(x1-.40,b-.022,zt-.125),(x1-.04+o,b-.01,zt-.060),I.pine,0); wood(K,(x1-.40,a+.022,zt-.125),(x1-.04+o,b-.022,zt-.118),I.pine,1)
    K.tube([(x1-.05,y0+.06,FL+.16),(x1-.05,y1-.06,FL+.16)],.011,14,I.worn,w=.5,c=.8)
def stool(K,c=(-.50,4.02)):
    """the stool of the clerk: a turned seat on an iron foot that is screwed to the floor"""
    x,y=c; K.lathe((x,y,FL),(0,0,1),[(0,.105),(.010,.105),(.016,.060),(.040,.030),(.10,.022),(.40,.022),(.405,.030),(.425,.030),(.43,.016),(.50,.016)],32,I.iron,.004); K.many([(x+.086*math.cos(a),y+.086*math.sin(a),FL+.010) for a in(.8,2.37,3.94,5.5)],(0,0,1),SCR,m=I.steel,size=1.6); K.lathe((x,y,FL+.485),(0,0,1),[(0,0),(0,.060),(.006,.060),(.010,.02)],24,I.iron,.002); K.lathe((x,y,FL+.495),(0,0,1),[(0,0),(0,.150),(.012,.166),(.026,.168),(.034,.158),(.029,.100),(.026,0)],56,I.oak,.006,w=.6,uv=1.); K.box((x,y,FL+.505),(.026,.24,.018),m=I.oak,r=.003)
    K.lathe((x,y,FL+.22),(0,0,1),[(0,.023),(0,.032),(.022,.032),(.022,.023)],24,I.iron,.002); K.tube(ringat((x,y,FL+.215),(0,0,1),.125,56),.0075,10,I.worn,close=True,w=.6,c=.9); [K.rod((x+.030*math.cos(a),y+.030*math.sin(a),FL+.226),(x+.122*math.cos(a),y+.122*math.sin(a),FL+.216),.0055,8,I.iron) for a in(.4,1.97,3.54,5.11)]
def locker(K):
    """a narrow cupboard in the corner uphill on the left, with the signal flags"""
    x0,x1,y0,y1=-XI+.002,-.74,4.98,YF-.002; z0,z1=FL+.06,2.12
    wood(K,(x0,y0+.02,z0),(x0+.018,y1,z1),I.varnish,2); wood(K,(x1-.018,y0+.02,z0),(x1,y1,z1),I.varnish,2); wood(K,(x0-.0,y0-.012,z1),(x1+.014,y1,z1+.024),I.varnish,0,.006); wood(K,(x0,y0+.02,z0),(x1,y1,z0+.02),I.varnish,0); wood(K,(x0+.01,y0+.03,FL),(x1-.02,y1,z0),I.varnish,0)
    a,b=x0+.004,x1-.004; e=.062
    for lo,hi,g in(((a,z0+.004),(a+e,z1-.004),2),((b-e,z0+.004),(b,z1-.004),2),((a+e,z0+.004),(b-e,z0+.09),0),((a+e,z1-.085),(b-e,z1-.004),0),((a+e,1.58),(b-e,1.65),0)): wood(K,(lo[0],y0,lo[1]),(hi[0],y0+.020,hi[1]),I.varnish,g,.0035)
    for lo,hi in((z0+.088,1.582),(1.648,z1-.083)):
        n=3; d=(b-a-2*e)/n; [wood(K,(a+e+d*i,y0+.008,lo),(a+e+d*(i+1)-.0008,y0+.015,hi),I.varnish,2,.0028) for i in range(n)]
    K.box((b-.030,y0-.003,1.62),(.026,.006,.070),m=I.brass,r=.001,w=.6); K.lathe((b-.030,y0-.005,1.635),(0,-1,0),[(0,.007),(.012,.006),(.016,.013),(.024,.014),(.029,.008),(.030,0)],20,I.brass,.002,w=.8); [K.cyl((a-.001,y0-.002,z-.03),(a-.001,y0-.002,z+.03),.005,12,m=I.brass) for z in(1.32,1.95)]
def frames(K):
    """hooks, switch, cables, fuse box: what is screwed to the walls"""
    # rail with hooks for the bags at the right wall
    R,t=W('R',-2.42,2.135); K.push(R,t); K.box((-.06,0,.012),(1.68,.075,.022),g=0,r=.006,seg=2,ins=.012,m=I.varnish,v0=plk()); [K.many([(x,0,.0232)],(0,0,1),SCR,m=I.brass) for x in(-.84,-.52,.0,.37,.74)]
    for x in HOOKS: bighook(K,(x,-.004,.023))
    K.pop()
    R,t=W('L',3.02,2.660); K.push(R,t); K.box((0,0,.011),(.74,.070,.020),g=0,r=.006,seg=2,ins=.012,m=I.varnish,v0=plk()); K.many([(x,.0,.0212) for x in(-.31,0,.31)],(0,0,1),SCR,m=I.brass); [coathook(K,(x,0,.021)) for x in(-.25,-.085,.085,.25)]; K.pop()
    # switch beside the door, cable in clips up to the ceiling
    R,t=W('R',1.665,2.40); K.push(R,t); K.box((0,0,.007),(.095,.095,.014),r=.003,m=I.varnish); K.lathe((0,0,.014),(0,0,1),[(0,.036),(.006,.036),(.018,.030),(.026,.018),(.026,0)],32,I.enamel,.003,w=.7); K.box((0,0,.046),(.008,.034,.014),m=I.coal,r=.003,w=.9); K.lathe((0,0,.038),(0,0,1),[(0,.008),(.004,.008),(.004,0)],14,I.coal,.001); K.pop()
    cable(K,[(XI-.006,1.665,2.448),(XI-.006,1.665,3.10),(XI-.010,1.665,3.150)]); S=np.linspace(1.235,0.,20); p,n=onroof(S,np.full(20,1.665),-.069); K.tube(p,.0042,8,I.coal); K.tube([(.045,y,ceilz(.045)-.0045) for y in np.linspace(-1.9,3.30,18)],.0042,8,I.coal)
    [K.box((.045,y,ceilz(.045)-.006),(.026,.007,.008),m=I.steel,r=.001) for y in np.arange(-1.7,3.2,.44)]
    R,t=W('F',.80,2.62); K.push(R,t); K.between((-.13,-.11,.0),(.13,.11,.075),m=I.grey,r=.006,seg=2); K.between((-.12,-.10,.075),(.12,.10,.084),m=I.grey,r=.004); K.lathe((.095,0,.084),(0,0,1),[(0,.012),(.010,.012),(.016,.009),(.016,0)],18,I.black,.002); [K.cyl((-.128,s*.06,.082),(-.128,s*.10,.082),.005,12,m=I.grey) for s in(1,-1)]; K.pop(); text(K,'FUSES',.020,*(lambda q:(q[0],q[1]))(W('F',.80,2.625,.0842)),m=I.cream,sp=1.1); cable(K,[(.80,YF-.012,2.73),(.80,YF-.012,3.12),(.80,YF-.012,ceilz(.80)-.004)]);
def cable(K,P):
    P=bend(P,.03,5); K.tube(P,.0042,8,I.coal); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    for s in np.arange(.06,d[-1]-.03,.24): c=np.array([np.interp(s,d,P[:,i]) for i in range(3)]); K.box(c,(.012,.012,.007),m=I.steel,r=.001)
HOOKS=(.58,.11,-.32,-.72)                                                               # along the rail, from the cage to the door, seen from the middle
def bighook(K,p):
    """a forged double hook for bags, seen in the axes of the wall"""
    K.push(None,p); K.plate(rr(.030,.066,.012,4),.004,r=.0012,m=I.iron); K.many([(0,.024,.004),(0,-.024,.004)],(0,0,1),SCR,m=I.steel); K.tube(curve([(0,.004,.003),(0,.000,.030),(0,-.014,.052),(0,-.016,.075),(0,.004,.090),(0,.030,.092)],24),np.linspace(.0062,.0050,24),12,I.iron,w=.5,c=.8); K.lathe((0,.030,.092),(0,1,0),[(0,.0050),(.002,.0078),(.008,.0078),(.011,0)],14,I.iron,.002); K.pop()
def coathook(K,p):
    K.push(None,p); K.plate(rr(.018,.050,.008,4),.0025,r=.0008,m=I.brass); K.many([(0,.018,.0025),(0,-.018,.0025)],(0,0,1),SCR,m=I.brass); K.tube(curve([(0,.002,.002),(0,.016,.030),(0,.040,.058),(0,.062,.064)],20),.0042,12,I.brass,w=.6,c=.9); K.lathe((0,.062,.064),(0,1,.1),[(0,.0042),(.002,.0078),(.008,.0080),(.012,0)],16,I.brass,.002,w=.6); K.tube(curve([(0,-.004,.002),(0,-.018,.016),(0,-.020,.030),(0,-.008,.038),(0,.004,.038)],18),.0040,12,I.brass,w=.6,c=.9); K.lathe((0,.004,.038),(0,1,0),[(0,.0040),(.002,.0070),(.007,.0070),(.010,0)],16,I.brass,.002); K.pop()
def shelves(K):
    """a wall board for mugs on the wall uphill, the frame for the rules, the calendar with its nail"""
    R,t=W('F',.80,2.245); K.push(R,t); K.box((0,0,.075),(.62,.020,.150),g=0,r=.004,ins=.01,m=I.oak,v0=.33); [K.sweep(rect(.018,.018,.003),[(x,-.115,.010),(x,-.012,.128)],(1,0,0),m=I.varnish) for x in(-.24,.24)]; [K.box((x,-.065,.009),(.030,.130,.016),g=1,r=.003,m=I.varnish) for x in(-.24,.24)]; K.box((0,.020,.147),(.62,.018,.006),g=0,r=.002,m=I.oak); K.pop()
    R,t=W('F',-.585,2.50); g=lambda X,Y:.0010+.0060*np.clip(-Y,0,1)**2*(1+.4*X)+.0012*np.sin(X*3)*(Y<0); K.push(R@rot((0,0,1),-1.1),t); K.box((0,0,.0016),(.243,.341,.0030),r=.0010,m=I.sheet,tc=None); slip(K,'calendar',.240,.3375,.0032,bow=lambda X,Y:g(X,Y),n=9); K.lathe((0,.160,0),(0,.25,1),[(0,.0014),(.014,.0014),(.014,.0042),(.0155,.0042),(.0155,0)],12,I.steel,.0004); K.pop()
    R,t=W('L',4.78,2.47); K.push(R,t); slip(K,'rules',.232,.328,.0045,bow=lambda X,Y:.0008*np.sin(X*4+Y*2)); [K.box(c,s,r=.0035,g=gx,m=I.varnish) for c,s,gx in(((0,.170,.007),(.268,.018,.014),0),((0,-.170,.007),(.268,.018,.014),0),((.125,0,.007),(.018,.322,.014),1),((-.125,0,.007),(.018,.322,.014),1))]; K.pop()
def emergency(K):
    """the red handle that the clerk may pull"""
    R,t=W('L',.02,2.62); K.push(R,t); K.box((0,0,.014),(.150,.210,.028),r=.006,seg=2,m=I.red); K.box((0,-.018,.0285),(.112,.120,.0016),r=.0006,m=I.enamel); K.tube(bend([(-.034,-.010,.030),(-.034,-.012,.056),(.034,-.012,.056),(.034,-.010,.030)],.010,5),.0055,12,I.red,c=.8); K.tube(curve([(.034,-.014,.050),(.040,-.030,.040),(.038,-.045,.031)],10),.0008,6,I.steel); K.lathe((.038,-.048,.029),(0,0,1),[(0,0),(0,.0065),(.004,.0065),(.004,0)],16,I.seal,.001); K.pop()
    text(K,'PULL ONLY',.0130,R,t+R@np.array([0,.082,0]),I.enamel,off=.0288,sp=1.05); text(K,'IN DANGER',.0130,R,t+R@np.array([0,.063,0]),I.enamel,off=.0288,sp=1.05); K.tube([(-XI+.016,.02,2.725),(-XI+.016,.02,3.185)],.0085,12,I.red); [K.box((-XI+.012,.02,z),(.022,.040,.012),r=.002,m=I.red) for z in(2.85,3.08)]
