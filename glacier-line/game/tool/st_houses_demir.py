"""the house of the Demirs, fishermen at the lake: white below, grey shingles above, blue shutters; beside it the shed for nets, crates and buoys, and the foot bridge over the ditch"""
from st_houses_kit import *
from st_houses_ruedi import shutter,opening,boards,fence,lettuce
from st_houses_room import cushion
R4=lambda a,b,c,d:np.array([(a,c),(b,c),(b,d),(a,d)],float)
XC=(DX0+DX1)/2; HW,HD=(DX1-DX0)/2,(DY1-DY0)/2; TZ=math.tan(DP); DZR=DHE+HD*TZ
def shingles(K,f,u0,u1,z0,top,holes=(),m='shingle',ex=.128,ln=.29,th=.009):
    """a wall of split shingles, three deep, every one a little different"""
    g=house.g; r=0; z=z0; zt=max(top(u) for u in np.linspace(u0,u1,41)); V=[];A=[];n=0
    while z<zt-.03:
        u=u0-g.uniform(0,.06)
        while u<u1-.012:
            w=min(g.uniform(.062,.125),u1-u); uc=u+w/2; t=min(top(u+.004),top(u+w-.004)); hi_z=min(z+ln,t); a,b=max(u,u0)+.0012,u+w-.0012; bad=any(h[0]<b-.004 and h[1]>a+.004 and h[2]<z+ex*.9 and h[3]>z+.02 for h in holes); u+=w
            if hi_z-z<.03 or b-a<.012: continue
            cut=[h for h in holes if h[0]<b-.004 and h[1]>a+.004 and h[2]<hi_z and h[3]>z+.02]
            if bad:
                h=cut[0] if cut else holes[0]
                if h[0]-a>.02: b=h[0]
                elif b-h[1]>.02: a=h[1]
                elif h[3]<z+ex and h[3]>z: pass
                else: continue
            elif cut: hi_z=min(hi_z,min(h[2] for h in cut))
            if hi_z-z<.03: continue
            e=g.normal(0,.0035); o0=.021+g.normal(0,.0018); o1=.004; s=g.normal(0,.0025); zb=max(z+e,z0-.004); k=(hi_z-z)/ln; oT=o0+(o1-o0)*k
            v=np.array([(a,o0,zb+s),(b,o0,zb-s),(b,oT,hi_z),(a,oT,hi_z),(a,o0-th,zb+s),(b,o0-th,zb-s),(b,oT-th*.6,hi_z),(a,oT-th*.6,hi_z)]); K.add(f.pts(v),[[3,2,1,0],[0,1,5,4],[1,2,6,5],[3,0,4,7]],m,None,tc=v[:,[2,0,1]]+[g.uniform(0,60),g.uniform(0,60),0])
        z+=ex; r+=1
def house_(c):
    g=seed(2010); K=HK(); F=Fr((XC,DY0,0),(0,-1,0)); B_f=Fr((XC,DY1,0),(0,1,0)); W=Fr((DX0,0,0),(-1,0,0)); E=Fr((DX1,0,0),(1,0,0)); w,h=.86,1.12; z1=1.12; zd=DF+2.04; dx=XC+2.3
    H={0:[],1:[],2:[],3:[]}; ops=[(0,F,2.35),(0,F,-1.95),(1,B_f,-2.2),(1,B_f,.2),(1,B_f,2.2),(2,W,-1.55),(2,W,1.35),(3,E,2.2)]
    for i,(k,f,u) in enumerate(ops): H[k].append(np.array(arch(w,z1,h,.05))+[u,0]); opening(K,f,u,w,z1,h,rise=.05,real=i in(0,2,3,5,6),T=.4,shut='bshut',sill='paint',rows=2)
    ud=-(-2.3-XC); dl=np.array(arch(.96,DF-.10,2.04+.10,.05)); H[0].append(dl+[ud,0])
    for k,(f,hw) in enumerate(((F,HW),(B_f,HW),(W,HD),(E,HD))): sheet(K,f,R4(-hw,hw,.30,DB),H[k],'white',h=.6)
    f=F.at(ud,0.); cheek(K,f,dl,0.,-.20,'white',skip=(0,)); cheek(K,f,dl,-.20,-.40,'white',skip=(0,)); zz=DF
    for s in(-1,1): bx(K,f,(s*.45,-.12,zz+1.02),(.060,.08,2.04),.006,'paint')
    bx(K,f,(0,-.12,zz+2.03),(.96,.08,.07),.006,'paint'); a_=math.radians(97); ux=np.array([-math.cos(a_),math.sin(a_),0.]); lf=Fr(np.array([-2.3+.423,DY0+.165,zz+.012]),np.cross([0,0,1.],ux)); K2=HK(); leaf(K2,lf,.836,1.985,.044,True,'bshut2',.95); K2.A=[a for a in K2.A]; merge(K,K2); bx(K,f,(0,-.10,zz+.006),(.86,.12,.012),.003,'iron')
    # ---- shingles above, windows with white casings
    top=lambda u:DHE+.02; gab=lambda u:DZR-abs(u)*TZ-.02; ww,wh=.80,1.06; zu=3.10; U=[2.35,0.,-2.35]
    q=[(u-ww/2-.10,u+ww/2+.10,zu-.05,zu+wh+.10) for u in U]
    for f,hs in((F,q),(B_f,[q[0],q[2]])): shingles(K,f,-HW-.02,HW+.02,DB+.02,top,hs); [window(K,f.at((a+b)/2,zu,.012),ww,wh,2,2,.10,None,False,case='paint') for a,b,_,_ in hs]
    for u in U: [shutter(K,F.at(0,0,.030),u+s*(ww/2+.11),zu,ww/2+.01,wh,s,'bshut') for s in(-1,1)]
    qe=[(-.40-.10,.40+.10,3.05,4.31),(-.34-.10,.34+.10,4.86,5.94)]; qw=[(-.40-.10,.40+.10,3.05,4.31)]
    for f,hs in((E,qe),(W,qw)): shingles(K,f,-HD-.02,HD+.02,DB+.02,gab,hs); [window(K,f.at((a+b)/2,c_+.05,.012),b-a-.2,d-c_-.15,2,2,.10,None,False,case='paint') for a,b,c_,d in hs]
    for f,hw in((F,HW),(B_f,HW),(W,HD),(E,HD)):
        prism(K,f,[(-.01,DB-.06),(.060,DB-.06),(.070,DB-.045),(.060,DB-.010),(.030,DB+.045),(-.01,DB+.05)],'u',(0,0,0),2*hw+.14,'paint'); [bx(K,f,(s*(hw+.030),.022,(DB+DHE)/2),(.10,.046,DHE-DB-.05),.005,'paint') for s in(-1,1)]
    k0=len(K.V); roof(K,2*HD,2*HW,DHE,DP,.62,.62,.62,deco=False,consoles=False,purl=(0,.5,1.),raf=.8,z0=.1); chimney(K,.75,-.9,DHE+(HD-.75)*TZ+.16,1.05,.52); turned_kit(K,[[0,-1,0,XC],[1,0,0,0],[0,0,1,0]],k0)
    # hood above the door: a plain sheet of zinc on two iron rods
    f=F.at(ud,0.); prism(K,f,[(0,2.60),(0,2.575),(.86,2.455),(.86,2.48)],'u',(0,0,0),1.45,'larch'); prism(K,f,[(0,2.612),(0,2.602),(.89,2.480),(.89,2.490)],'u',(0,0,0),1.50,'zinc'); [K.cyl(f.p(s*.66,.02,3.02),f.p(s*.66,.80,2.50),.007,8,m='iron') for s in(-1,1)]; lantern(K,F.at(0,0,.0),ud-.80,2.18)
    # bench of a plank on two stones, wood pile at the west side, number, tap
    f=F.at(2.35,0,.06); bx(K,f,(0,.22,.43),(1.60,.30,.055),.012,'oldwood'); [bx(K,f,(s*.55,.22,.20),(.20,.26,.41),.02,'oldwood') for s in(-1,1)]
    woodpile(K,W.at(0,0.,.05),-.55,.75,1.35,.34) if 0 else woodpile(K,B_f.at(0,0,.05),-1.35,-.60,1.0,.36); f=F.at(ud+.74,1.95); plate(K,f,R4(-.075,.075,-.055,.055),0.,.006,'enamw',.001); words(K,f,'4',.066,0,-.033,.0066,'bluep'); 
    # tins of oil with basil and peppers on a shelf below the window, rope and helmet of the daughter on a hook under the eaves
    fs=F.at(-1.95,0,.06); bx(K,fs,(0,.14,.58),(1.05,.24,.03),.004,'oldwood'); [K.tube(bend(fs.pts([(s*.42,.0,.36),(s*.42,.21,.565)]),.02,3),.007,8,m='iron') for s in(-1,1)]
    for i,u in enumerate((-.38,-.13,.13,.38)): p=fs.p(u,.14,.595); tinpot(K,p,g,('redp','cream','bluep','redp')[i],i)
    fin(c,'house',K); stones(c,'demir'); return c
def merge(K,K2):
    for v,q,qm,a,t in zip(K2.V,K2.Q,K2.QM,K2.A,K2.T): K.V.append(v); K.Q.append(q+K.n); K.QM.append(qm); K.A.append(a); K.T.append(t)
    K.n+=K2.n
def tinpot(K,p,g,m,i):
    x,y,z=p; r=.075; K.lathe(p,(0,0,1),[(0,0),(0,r),(.004,r+.002),(.008,r),(.05,r),(.055,r+.0015),(.06,r),(.165,r),(.170,r+.003),(.174,r),(.170,r-.004),(.150,r-.004)],32,m); K.lathe((x,y,z+.150),(0,0,1),[(0,r-.004),(.003,0)],20,'soil'); K.lathe((x,y,z+.055),(0,0,1),[(0,r+.0008),(.07,r+.0008)],32,'pale')
    from st_houses_small import bush
    bush(K,x,y,z+.17,.10,.15+.04*(i%2),g,'petal',170,0,.021)
    if i%2: [K.lathe((x+.085*math.cos(a),y+.085*math.sin(a),z+.24+.05*g.random()),(0,0,-1),[(0,.004),(.006,.011),(.035,.008),(.055,0)],10,'redp',.5) for a in g.uniform(0,6.28,7)]
def shed(c):
    """the net shed: posts on stones, a roof of old shingles, two sides open"""
    g=seed(58); K=HK(); G=lambda x,y:float(ground('demir',x,y)); xs=np.linspace(NX0+.12,NX1-.12,3); ys=(NY0+.2,NY1-.2); h0,h1=2.65,2.30; t=math.radians(27); xm=(NX0+NX1)/2; hz=2.42; W_=NX1-NX0; zr=hz+W_/2*math.tan(t)
    for x in xs:
        for y in ys[int(x==xs[1]):]: z=G(x,y)+.15; bx(K,Fr((x,y,0),(0,-1,0)),(0,0,(z+hz)/2),(.135,.135,hz-z),.010,'oldwood')
    for y in ys: K.box((xm,y,hz+.06),(W_+.3,.13,.15),None,.010,'oldwood')
    for x in(xs[0],xs[-1]): K.box((x,(ys[0]+ys[1])/2,hz+.19),(.13,ys[1]-ys[0]+1.0,.13),None,.010,'oldwood')
    for y in ys:                                                                       # braces, king post
        for x,s in((xs[0],1),(xs[-1],-1)): prism(K,Fr((x,y,0),(0,-1,0)),[(0,hz-.62),(-s*.0-.0,hz-.50),(-s*.56,hz+.0),(-s*.68,hz+.0)][::1],'o',(0,0,0),.07,'oldwood')
        K.box((xm,y,(hz+zr)/2+.05),(.12,.12,zr-hz-.1),None,.008,'oldwood')
    k0=len(K.V); n0=NY1-NY0; roof(K,W_-.24,n0-.4,hz+.12,t,.45,.35,.40,m='tile',deco=False,consoles=False,purl=(1.,),raf=.9,gut=False); turned_kit(K,[[1,0,0,xm],[0,1,0,(NY0+NY1)/2],[0,0,1,0]],k0)
    # boards on the north-east and the back side, gaps between them
    for f,a,b,tp in((Fr((xm,ys[1]+.08,0),(0,1,0)),-W_/2,W_/2,lambda u:hz+.10+(W_/2-abs(u))*math.tan(t)*.96),(Fr((xs[-1]+.075,(NY0+NY1)/2,0),(1,0,0)),-n0/2+.1,n0/2-.1,lambda u:hz+.24)): boards(K,f,a,b,.12,tp,(),'oldwood',w=(.12,.21),strip_=False,gap=.016)
    # poles across, on which nets hang
    for i,(y,z) in enumerate(((ys[0]+.75,2.30),(ys[0]+1.75,2.36),(ys[0]+2.9,2.32))): K.cyl((NX0-.10,y,z),(NX1-.10,y+.05,z+.02),.034,14,r1=.028,m='oldwood')
    bench(K,xs,ys,G,g); fin(c,'shed',K); return c
def bench(K,xs,ys,G,g):
    """work bench along the back with what lies on it, crates of fish, buoys, floats, oars, rope"""
    y=ys[1]-.32; z=G(4.3,y)+.86; K.box((4.35,y,z),(3.0,.60,.06),None,.008,'oldwood'); [K.box((x,y+dy,z/2-.02),(.08,.08,z+.0),None,.006,'oldwood') for x in(3.0,4.35,5.72) for dy in(-.22,.22)]; K.box((4.35,y,.36),(2.8,.45,.03),None,.004,'oldwood')
    for i,(x,yy,a) in enumerate(((3.05,-1.1,.05),(3.07,-1.1,.0),(3.75,-1.35,.3),(5.35,-2.3,-.08),(5.36,-2.28,.03),(5.33,-2.31,-.02))):          # crates for fish: grey and blue plastic, with holes
        zc=G(x,yy)+.01+(.185 if i in(1,4) else .37 if i==5 else 0); R=rot('z',a); L_,W2,H_=.60,.40,.18; m='bluep' if i%3 else 'grey'; q=lambda a_,b_,c_:np.array([x,yy,zc])+R@np.array([a_,b_,c_]); K.box(q(0,0,.006),(L_-.03,W2-.03,.010),R,.002,m)
        for s in(-1,1):
            for l,ax in((L_,0),(W2,1)):
                n=7 if ax==0 else 4
                for k in range(n): u=(k-(n-1)/2)*l/n; K.box(q(*((u,s*(W2/2-.012)) if ax==0 else (s*(L_/2-.012),u)),.09),((l/n-.024,.008,.12) if ax==0 else (.008,l/n-.024,.12)),R,.001,m)
                for z_ in(.024,.160): K.box(q(*((0,s*(W2/2-.012)) if ax==0 else (s*(L_/2-.012),0)),z_),((l-.012,.022,.036) if ax==0 else (.022,l-.012,.036)),R,.004,m)
    # buoys on a rope, corks, a coil of rope, the daughter's climbing rope (a gift in one of the letters)
    f=Fr((xs[0],ys[0],0),(-1,0,0)); 
    for i,(u,z_,r,m) in enumerate(((.12,1.62,.125,'buoy'),(-.10,1.42,.115,'buoy'),(.14,1.22,.10,'cream'))): p=f.p(u,.18,z_); K.lathe(p,(0,0,1),[(-r*1.05,0),(-r*.96,r*.40),(-r*.6,r*.80),(0,r),(r*.6,r*.82),(r*.95,r*.45),(r*1.12,r*.20),(r*1.30,r*.18),(r*1.34,.0)],28,m); K.tube(np.array([[p[0],p[1],p[2]+r*1.3],[p[0]+.02,p[1]*1.,2.05],f.p(0,.07,2.12)]),.005,6,m='rope')
    a=np.linspace(0,2*np.pi*7,320); K.tube(np.stack([5.55+(.17+.012*np.sin(a*1.31))*np.cos(a),y-.05+(.13+.012*np.cos(a*1.7))*np.sin(a),z+.045+.006*a/6.28+.004*np.sin(a*2.3)],1),.0085,8,m='rope'); a=np.linspace(0,2*np.pi*9,420); f=Fr((4.4,ys[1]-.02,0),(0,-1,0)); K.tube(f.pts(np.stack([(.105+.010*np.sin(a*.71))*np.sin(a),.05+.022*np.sin(a*.37)+.0016*a/6.28,1.62+(.25+.012*np.cos(a*.53))*np.cos(a)],1)),.0055,8,m='redp'); a=np.linspace(0,2*np.pi*5,90); K.tube(f.pts(np.stack([.055*np.cos(a),.055+.050*np.sin(a),1.78+.0115*a/6.28],1)),.0055,8,m='redp'); K.cyl(f.p(0,-.02,1.90),f.p(0,.09,1.915),.007,10,m='iron')
    for k,(x,a_) in enumerate(((5.62,.06),(5.74,.03))):                                 # oars leaning in the corner
        p0=np.array([x,-1.9+.18*k,G(x,-2)+.02]); p1=np.array([x+.22,-1.75+.2*k,2.38]); d=(p1-p0)/np.linalg.norm(p1-p0); K.cyl(p0+d*.55,p1,.022,14,r1=.019,m='larch'); R=np.stack([np.cross([0,1.,0],d),[0,1.,0],d],1); R[:,0]/=np.linalg.norm(R[:,0]); R[:,1]=np.cross(R[:,2],R[:,0]); K.box(p0+d*.30,(.145,.018,.60),R,.008,'larch')
    # knife, needle and twine on the bench; box with floats
    K.box((3.6,y-.05,z+.10),(.42,.30,.012),None,.002,'larch'); [K.box((3.6+s*.21,y-.05,z+.09),(.012,.30,.12),None,.002,'larch') for s in(-1,1)]; [K.box((3.6,y-.05+s*.15,z+.09),(.42,.012,.12),None,.002,'larch') for s in(-1,1)]
    for i in range(26): p=np.array([3.6+g.uniform(-.16,.16),y-.05+g.uniform(-.10,.10),z+.12+.03*g.random()]); d=g.normal(0,1,3)*[1,1,.3]; d/=np.linalg.norm(d); K.lathe(p-d*.03,d,[(0,.006),(.004,.016),(.030,.024),(.056,.016),(.060,.006)],14,('wickr','buoy','cream')[i%3])
    K.box((4.6,y-.12,z+.034),(.26,.012,.004),rot('z',.4),.001,'chrome'); K.box((4.76,y-.05,z+.038),(.12,.026,.022),rot('z',.4),.005,'larch')
def nets(c):
    """nets hung up to dry over the poles: real meshes of twine, heavy at the foot line with leads, corks on the head line"""
    g=seed(91); K=HK(); ys0=NY0+.2
    for y,z,x0,x1,dr in((ys0+.75,2.30,2.75,4.55,1.25),(ys0+1.75,2.36,3.9,5.75,1.35)):
        for sd in(-1,1):
            n=int((x1-x0)/.026); m=int(dr/.045); s=np.linspace(0,1,n+1); t=np.linspace(0,1,m+1); X=np.zeros((m+1,n+1,3)); ph=g.uniform(0,6,5); wv=lambda q,v:.5+.5*np.sin(q*17+ph[0]+1.2*np.sin(v*2+ph[1]))
            for i,v in enumerate(t): fold=.055*(1+.6*v)*np.sin(s*2*np.pi*4.5+ph[2]+.9*v+.4*np.sin(s*9)); cx=x0+(x1-x0)*(.5+(s-.5)*(1-.12*v)); X[i]=np.stack([cx+.02*np.sin(v*7+s*20),y+sd*(.040+.05*np.sin(v*np.pi*.5))+fold*sd*min(1,v*6+.2),z+.036*np.exp(-v*18)-dr*v*(1-.05*np.sin(s*7+ph[3]+sd))],1)
            V=[];Q=[];k=0; r=.0011                                                       # diamonds: threads as thin strips crossing each other
            for d_ in(1,-1):
                for j0 in range(-m,n+1,1):
                    i=np.arange(m+1); j=j0+i if d_>0 else j0+m-i; ok=(j>=0)&(j<=n)
                    if ok.sum()<2 or (j0%2): continue
                    P=X[i[ok],j[ok]]; T=np.gradient(P,axis=0); w=np.cross(T,[0,1.,.25]); w/=np.linalg.norm(w,axis=1,keepdims=True)+1e-9; q=len(P); V.append(np.concatenate([P-w*r,P+w*r])); a=np.arange(q-1); Q.append(np.stack([a,a+1,q+a+1,q+a],1)+k); k+=2*q
            K.add(np.concatenate(V),np.concatenate(Q),'nett'); [K.lathe(X[-1,j]-[.011,0,0],(1,0,0),[(0,.002),(.002,.0065),(.020,.0065),(.022,.002)],8,'grey') for j in range(0,n+1,7)]; K.tube(X[-1,::2],.0030,6,m='rope')
        s=np.linspace(0,1,30); [K.lathe((x0+(x1-x0)*q-.02,y+.052*(1 if i%2 else -1),z+.022),(1,0,0),[(0,.006),(.004,.022),(.036,.022),(.040,.006)],14,'wickr') for i,q in enumerate(s)]; 
    fin(c,'nets',K); return c
def boat(c):
    """the old rowing boat on two trestles, waiting for paint. Zero = the ground below its middle"""
    from house import rowboat
    seed(3); K,_=rowboat(4.4,1.5,.54); n0=0
    for i,(v,q) in enumerate(zip(K.V,K.Q)):                                               # the planks: on one side of the boat their faces look the wrong way
        w=q-n0; n0+=len(v)
        if len(v)==132 and len(w)==96: h=v[w[:32]]; nn=np.cross(h[:,1]-h[:,0],h[:,2]-h[:,0]); K.Q[i]=q if (nn[:,0]*h[:,:,0].mean(1)).sum()>0 else q[:,::-1]
        if len(v)==132 and len(w)==128: h=v[w]; nn=np.cross(h[:,1]-h[:,0],h[:,2]-h[:,0]); m_=v.reshape(33,4,3).mean(1)[w.min(1)//4]; K.Q[i]=q if (nn*(h.mean(1)-m_)*[1,0,1]).sum()>0 else q[:,::-1]        # the rail on top
    turned_kit(K,[[1,0,0,0],[0,1,0,0],[0,0,1,.52]])
    for qm in K.QM: qm[qm==hi['shutter']]=hi['bshut']
    K.box((0,-2.206,1.025),(.055,.055,.63),None,.010,'trim')
    for y in(-1.15,1.15):
        K.box((0,y,.47),(1.25,.10,.09),None,.008,'oldwood'); [K.box((sx*.50,y+sy*.15,.22),(.07,.055,.50),rot('u',.30*sy)@rot('o',0.),.005,'oldwood') for sx in(-1,1) for sy in(-1,1)]; K.box((0,y,.18),(.98,.028,.07),None,.004,'oldwood')
    fin(c,'boat',K); return c
def bridge(c):
    """foot bridge over the ditch, letter box, low fence, rack where fish were smoked"""
    g=seed(12); K=HK(); G=lambda x,y:float(ground('demir',x,y)); x,y0,y1,w=BR['x'],BR['y0'],BR['y1'],BR['w']; z0,z1=G(x,y0)+.05,G(x,y1)+.05; L=math.hypot(y1-y0,z1-z0); d=np.array([0,(y1-y0)/L,(z1-z0)/L]); r=np.array([-1.,0,0]); u=np.cross(r,d); R=np.stack([d,r,u],1); P=lambda a,b,c_:np.array([x,y0,z0])+d*a+r*b+u*c_
    for s in(-1,1): K.box(P(L/2,s*.42,-.135),(L+.5,.14,.19),R,.014,'oldwood')
    n=int(L/.148)
    for i in range(n): K.box(P((i+.5)*L/n,g.normal(0,.006),-.020+g.normal(0,.0018)),(L/n-.008,w,.040),R@rot('o',0.),.005,'deck')
    for s in(-1,1):
        for a in np.linspace(.12,L-.12,5): K.box(P(a,s*(w/2-.03),.42),(.075,.075,1.10),np.stack([[0,1.,0],[1.,0,0],[0,0,1.]],1),.007,'oldwood')
        for h_,t_ in((.97,(.085,.055)),(.52,(.030,.095))): K.box(P(L/2,s*(w/2-.03-(0 if h_>.9 else .05)),h_),(L-.06,t_[0],t_[1]),R,.008,'oldwood')
    # letter box on a post by the road
    p=np.array([x+1.05,y1-.35]); zp=G(*p); f=Fr((*p,zp),(0,-1,0)); bx(K,f,(0,0,.50),(.08,.08,1.12),.006,'oldwood'); bx(K,f,(0,.03,1.14),(.34,.20,.25),.012,'bluep'); prism(K,f,[(-.09,1.265),(.16,1.265),(.17,1.275),(.03,1.325),(-.09,1.285)],'u',(0,0,0),.38,'zinc'); bx(K,f,(0,.132,1.20),(.24,.004,.030),0,'dark'); bx(K,f,(0,.138,1.215),(.25,.012,.036),.003,'zinc',tilt=rot('u',.35)); card(c,'box_name',f.p(-.07 if f.ux[0]>0 else .07,.1312,1.085),(.14,0,0),(0,0,.042),MAT['pic'],uv=cards()['box_demir'],n=(2,2))
    fence(K,[(-6.0,-5.9),(x-.95,-5.9)],'demir',.80); fence(K,[(x+.95,-5.9),(6.2,-5.9)],'demir',.80)
    # flower tubs at the bridge: halved barrels
    for tx in(x-1.35,x+1.35):
        zt=G(tx,-5.35); K.lathe((tx,-5.35,zt),(0,0,1),[(0,0),(0,.235),(.02,.245),(.16,.285),(.33,.30),(.335,.275),(.30,.27)],30,'oldwood'); [K.lathe((tx,-5.35,zt+q),(0,0,1),[(0,rr),(.0,rr+.004),(.030,rr+.007),(.030,rr)],30,'iron') for q,rr in((.05,.255),(.24,.292))]; K.lathe((tx,-5.35,zt+.295),(0,0,1),[(0,.272),(.01,0)],20,'soil')
        from st_houses_small import bush
        bush(K,tx,-5.35,zt+.31,.30,.26,g,'petal2' if tx<x else 'petal',420,60,.024)
    fin(c,'bridge',K); return c
JOBS=dict(demir_house=house_,demir_shed=shed,demir_nets=nets,demir_boat=boat,demir_bridge=bridge)
import st_houses_kitchen; JOBS.update(st_houses_kitchen.JOBS)
