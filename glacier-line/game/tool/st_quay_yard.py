"""the things on the quay and in the streets, and what is solid. Every place is tested against what has to stay free; what does not fit is left out and named"""
from st_quay_base import *
WHAT={}; HARD={}
def box(*a):
    """solid boxes: (x0,y0,z0,x1,y1,z1,kind) ..."""
    s=Solid(); [s.box(q[:3],q[3:6],q[6]) for q in a]; return s
def hard(names,*a):
    for n in names.split(): HARD[n]=dict(solid=a[0][6],shape=box(*a))
W_,M_,S_='wood','metal','stone'
hard('bench_0 bench_1',(-.96,-.20,0,.96,.28,.46,W_),(-.96,-.30,.1,.96,-.16,.91,W_)); hard('bin',(-.2,-.24,0,.2,.2,1.12,M_)); hard('tub_0 tub_1 tub_2',(-.27,-.27,0,.27,.27,.42,W_)); hard('bollard_0 bollard_1 bollard_2',(-.17,-.17,0,.17,.17,.53,M_)); hard('pile_0 pile_1 pile_2',(-.11,-.11,-1.5,.11,.11,1.9,W_)); hard('lifering',(-.4,-.1,0,.4,.16,1.95,W_))
hard('crane',(-.15,-.15,0,.15,.15,2.1,M_),(-.28,-.28,0,.28,.28,.06,M_),(-.25,.0,.75,.42,.42,1.35,M_)); hard('drydock',(-.80,-2.4,.7,.80,2.4,1.4,W_),(-.75,-1.6,0,.75,-.95,.8,W_),(-.75,1.0,0,.75,1.6,.8,W_)); hard('crates_0',(-.32,-.23,0,1.0,.30,.5,M_)); hard('crates_1',(-.35,-.3,0,1.0,.45,.6,W_)); hard('nets',(-2.4,-.12,0,2.4,.22,2.1,W_),(-2.36,.2,0,-2.2,.95,1.,W_),(2.2,.2,0,2.36,.95,1.,W_)); hard('bikes_0 bikes_1',(-.25,-.85,0,.25,.85,.95,M_)); hard('rack',(-1.05,-.24,0,1.05,.24,.56,M_))
hard('shipboard',(-.6,-.08,0,.6,.14,2.3,W_)); hard('mapboard',(-.84,-.06,0,.84,.09,2.05,M_)); hard('postbox',(-.23,-.16,0,.23,.18,1.53,M_)); hard('hydrant',(-.17,-.17,0,.17,.17,1.05,M_)); hard('hplate',(-.04,-.06,0,.04,.02,2.0,M_)); hard('letterbox_0 letterbox_1 letterbox_2',(-.15,-.16,0,.15,.22,1.3,M_)); hard('logs_0',(-1.03,-.48,0,1.03,.08,1.5,W_)); hard('logs_1',(-1.43,-.48,0,1.43,.08,1.7,W_)); hard('rose_0 rose_1 rose_2',(-.9,0,0,.9,.16,2.4,W_)); hard('fence_0 fence_1 fence_2',(-1.0,-.1,-.1,.96,.02,1.0,W_)); hard('scraper',(-.19,-.03,0,.19,.04,.2,M_)); hard('pots',(-.44,-.16,0,.46,.18,.45,S_)); hard('household',(-.18,-.18,0,.7,.2,.35,M_)); hard('gardenladder',(-.25,-.1,0,.25,.1,2.4,W_))
hard('gate',(-.64,-.12,-.1,-.52,.01,1.2,W_),(.52,-.12,-.1,.64,.01,1.2,W_)); a_=.45; HARD['gate']['shape'].box((0,-.06,.05),(1.04,.02,1.05),W_,np.c_[rot3(a_) if 'rot3' in globals() else np.array([[math.cos(a_),-math.sin(a_),0],[math.sin(a_),math.cos(a_),0],[0,0,1.]]),[-.52,-.02,0]])
hard('treeseat',*[(-.8*c,-.8*s,0,.8*c,.8*s,.475,W_) for c,s in((1,.5),(.5,1),(.86,.8))]); hard('fountain',(-1.16,-.44,-.06,1.16,.44,.55,S_),(-.83,.44,0,-.41,.87,1.75,S_)); hard('lowwall_0 lowwall_1 lowwall_2',(-.6,-.21,-.12,.6,.21,.56,S_)); hard('doorstep',(-.62,-.17,0,.62,.17,.17,S_)); hard('jettystep',(-.93,0,-.05,.93,.33,.385,W_),(-.93,.33,-.05,.93,.66,.19,W_)); hard('boulder_0',(-.42,-.3,-.2,.42,.3,.42,S_)); hard('boulder_1',(-.3,-.26,-.2,.3,.26,.3,S_)); hard('boulder_2',(-.55,-.38,-.2,.55,.38,.5,S_)); hard('stairs',*[(i*.33,.24,-1.36,(i+1)*.33,1.42,1.149-.176*i,S_) for i in range(9)]); hard('stairrail',(.05,1.22,.0,.2,1.3,2.0,M_),(1.40,1.22,0,1.52,1.3,1.45,M_)); hard('ladder_' if 0 else 'ironladder',(-.23,-.36,1.3,.23,-.30,1.7,M_))
B0=[(-1.0,1.08),(-.72,1.6),(-.56,.62)]
for i in range(14): HARD['block_%02d'%i]=dict(solid='stone',e=.02,least=.2)
for c in range(6):
    for i in range(6): HARD['wall_%d%d'%(c,i)]=dict(solid='stone',e=.05,least=.2)
def keepfree():
    """(x,y,r) of the persons and things of the story, the start, the doors"""
    import re; o=[(-168.5,2741.5,1.9)]
    for l in open(HT+'../story/places.txt'):
        w=l.split()
        if len(w)<3 or l[0]=='#': continue
        m=re.match(r'^(-?\d+\.?\d*),(-?\d+\.?\d*),',w[2])
        if m and X0<float(m[1])<X1 and Y0<float(m[2])<Y1: o.append((float(m[1]),float(m[2]),1.5 if w[1]=='person' else 1.0))
    return o
def hedges():
    """bushes and hedges that stand already"""
    from scipy.spatial import cKDTree; z=np.load(PL+'forest.npz'); N=[str(n) for n in z['names']]; k=np.array([any(w in n for w in('plants_bu','broad','trees')) for n in N])[z['kind']]&(z['x']>X0)&(z['x']<X1)&(z['y']>Y0)&(z['y']<Y1); print('hedges',int(k.sum()),sorted({N[i] for i in z['kind'][k]})[:14]); return cKDTree(np.c_[z['x'][k],z['y'][k]].astype(float))
def place(b,q,S,A,HS,tr,done):
    HD=hedges()
    g=np.random.default_rng(17); s_=np.linspace(S.s0,S.s1,6000); PX=S.at(s_)[0][:,0]; su=lambda x:float(s_[np.argmin(abs(PX-x))]); KF=keepfree(); used=[(x,y,.2) for x,y,_ in tr]; out=[]
    lamps=[(-224.7,2758.3),(-209,2751.1),(-192.2,2746.7),(-175,2744.9),(-157.7,2745.8),(-140.7,2749.3),(-124.8,2756.1),(-110.8,2766.1)]; olds=[(-220.6,2755.2),(-204.3,2748.9),(-187.3,2745.2),(-169.9,2744.2),(-152.6,2746.),(-135.6,2750.2),(-120.1,2758.1),(-106.5,2768.9)]; used+=[(x,y,.25) for x,y in lamps]+[(x,y,.95) for x,y in olds]+[(-157.6,2741.6,.9),(-181,2742,4.2)]; BUS=[]
    yaw=lambda d:math.degrees(math.atan2(d[0],d[1]))
    def ok(n,p,r,road=True):
        why=None
        for x,y,k in KF:
            if math.hypot(p[0]-x,p[1]-y)<k+r: why='person or thing of the story (%.0f,%.0f)'%(x,y)
        if segs(p[0],p[1],CARS)<1.3+r: why='car'
        if road and pick(A['lane'],p[0]+r*np.array([1,-1,0,0,0]),p[1]+r*np.array([0,0,1,-1,0])).max()>.4: why='asphalt'
        for x,y,k in used:
            if math.hypot(p[0]-x,p[1]-y)<k+r-.02: why='thing at (%.0f,%.0f)'%(x,y)
        if why: out.append((n,round(float(p[0]),1),round(float(p[1]),1),why)); return False
        used.append((*p,r)); return True
    def stand(n,p,d,r,turn=0.,upright=True,hx=.3,hy=.2,road=True,must=False,sink=.004):
        d=np.asarray(d,float); a=math.radians(yaw(d)+turn); f=np.array([math.sin(a),math.cos(a)])
        if not must and not ok(n,p,r,road): return False
        if upright: z=min(float(gz(p[0]+u,p[1]+v)) for u,v in((0,0),(hx*.7,0),(-hx*.7,0),(0,hy*.7),(0,-hy*.7))); q.put(n,at(p[0],p[1],z-sink,yaw(f)))
        else: q.put(n,lay(p,[f[1],-f[0]],hx,hy,-sink,.006))
        return True
    def shore_(n,x,o,r,turn=0.,land=False,**k): p,t,nn=S.at(su(x),o); return stand(n,p,-nn if land else nn,r,turn,**k)
    def fixed(n,x,o,z,land=False,turn=0.): p,t,nn=S.at(su(x),o); q.put(n,at(p[0],p[1],z,yaw(-nn if land else nn)+turn)); return p
    # ------------------------------------------------ the edge
    RG={}
    for x in(-222,-218.2,-207.4,-198.5,-189.5,-178.4,-170.6,-165,-150,-141,-130,-119,-107): p,t,nn=S.at(su(x),.215); q.put('ring',at(p[0],p[1],.93,yaw(nn))); RG[x]=np.array([*S.at(su(x),.28)[0],.79])
    for x in(-184.5,-146.): fixed('ironladder',x,.255,0.)
    for k,(x,o) in enumerate(((-215.4,.55),(-210.2,.55),(-190.9,.56),(-154.3,.58),(-148.6,.55),(-137.2,.57),(-134.6,.55),(-122.,.56))): fixed('pile_%d'%(k%3),x,o,g.normal(0,.05),turn=g.uniform(0,360))
    for k,x in enumerate((-219.3,-206.2,-171.6,-143.2)): p=fixed('bollard_%d'%(2,0,1,0)[k],x,-.56,1.292,turn=g.uniform(-20,20)); used.append((*p,.25))
    p,t,nn=S.at(su(-198.6)); 
    for n in('stairs','stairrail'): q.put(n,flat(p,t,0.))
    p,t,nn=S.at(su(-157.0),.27); q.put('jettystep',flat(p,t,.742))
    for k,(e,sg) in enumerate(((S.s0,-1),(S.s1,1))):
        for j,(o,u,i) in enumerate(((.3,.55,2),(-.55,.75,0),(1.15,.5,1),(.55,1.55,1),(-.2,1.75,3),(1.6,1.4,0),(-1.4,.65,3),(1.9,.3,3))): p=S.at(e+sg*u,o)[0]; i=(i+k)%4; q.put('boulder_%d'%i,at(p[0],p[1],float(gz(*p))-.02,g.uniform(0,360),g.uniform(-6,6),g.uniform(-6,6)))
    # ------------------------------------------------ in the paving
    for x,y,_ in tr: s=S.near(x,y)[0]; t=S.at(s)[1]; q.put('grate_%d'%g.integers(2),lay((x,y),t,.68,.68,.002))
    for x,o,n in((-194.5,-4.55,'manhole'),(-147.2,-4.8,'manhole'),(-163.,-3.42,'gully'),(-214.,-3.42,'gully'),(-129.,-3.42,'gully')): p,t,nn=S.at(su(x),o); q.put(n,lay(p,t,.3,.3,.002))
    # ------------------------------------------------ what people have put there
    shore_('crane',-201.5,-.98,.45); shore_('coil_0',-202.5,-1.25,.3,upright=False,must=True); shore_('crates_0',-200.3,-1.2,.62,turn=8); shore_('crates_1',-206.9,-1.75,.62,turn=-14); shore_('drydock',-222.9,-4.45,1.2,turn=96,upright=False,hx=.7,hy=1.6); shore_('coil_1',-221.6,-4.9,.3,must=True); shore_('nets',-215.4,-5.3,1.2,turn=5,hx=.2,hy=.2)
    shore_('lifering',-161.2,-.98,.4,land=True); shore_('shipboard',-154.6,-1.15,.6,land=True,turn=-8); shore_('mapboard',-173.6,-5.75,.7,turn=6)
    for x,o,tu,k in((-195.4,-2.35,3,0),(-164.2,-2.5,-4,1),(-145.6,-2.3,2,0),(-128.4,-2.6,-5,1),(-113.4,-2.2,3,0),(-196.3,-5.6,0,1)): shore_('bench_%d'%k,x,o,.85,turn=tu,upright=False,hx=.7,hy=.28)
    for x,o in((-197.4,-2.3),(-161.6,-5.6),(-147.4,-2.35),(-111.6,-2.2),(-174.9,-5.9)): shore_('bin',x,o,.25,turn=g.uniform(-12,12))
    for x,o,k in((-190.2,-5.9,0),(-172.2,-5.9,1),(-155.9,-5.75,2),(-132.5,-5.6,1),(-137.6,-1.2,2),(-118.6,-4.6,0)): shore_('tub_%d'%k,x,o,.32,turn=g.uniform(0,360),hx=.25,hy=.25)
    shore_('rack',-133.7,-5.7,1.,upright=False,hx=1.,hy=.2); shore_('bikes_0',-134.1,-5.55,.3,turn=3,must=True); shore_('bikes_1',-160.2,-5.2,.8,turn=72)
    x,y=tr[int(np.argmin([math.hypot(a-(-140.75),b_-2745.9) for a,b_,_ in tr]))][:2]; q.put('treeseat',at(x,y,float(gz(x,y))-.003,yaw(S.at(S.near(x,y)[0])[2])))
    # ------------------------------------------------ in the streets
    LN={n:np.asarray(line(n)[1],float) for n in('lane_main','lane_left','lane_right','lane_up','lane_water')}
    def beside(n,x,y,side,r,turn=0.,off=None,**k):
        """beside the street nearest to (x,y), turned to it"""
        T=min(BO,key=lambda T:T.near(x,y)[1]); s=T.near(x,y)[0]; p,t,nn=T.at(s,off if off else .75); return stand(n,p,-nn,r,turn,**k)
    BO=borders(A['lane'],.5,12.); H0=[M[:2,3] for _,M,_ in HS]
    fx,fy=min(((x,y) for x in np.arange(-179,-166,.5) for y in np.arange(2718,2731,.5) if not inhouse(x,y,HS,2.2) and pick(A['lane'],x+2.*np.cos(np.arange(8)*.785),y+2.*np.sin(np.arange(8)*.785)).max()<.2 and segs(x,y,CARS)>3.2 and min(math.hypot(x-a,y-c)-k for a,c,k in KF)>2.2),key=lambda c:math.hypot(c[0]+172.5,c[1]-2724),default=(None,None))
    if fx:
        T=min(BO,key=lambda T:T.near(fx,fy)[1]); s=T.near(fx,fy)[0]; nn=T.at(s)[2]; stand('fountain',(fx,fy),-nn,1.35,must=True,sink=.03); used.append((fx,fy,1.5)); c=np.array([fx,fy]); F=at(fx,fy,float(gz(fx,fy)),yaw(-nn)); b.loop('quay_fountain','fountain' if 'fountain' in SND else 'stream_small',F@[-.62,0,.6,1],.5,14.) if SND&{'fountain','stream_small'} else None
        for i in range(-3,4):                                                             # paving round it
            for j in range(-3,4):
                w=F@[i*1.0+.0,j*.5,0,1]; 
                if pick(A['lane'],w[0],w[1])<.2 and not(abs(i)<=1 and abs(j)<=0) and np.hypot(done[:,0]-w[0],done[:,1]-w[1]).min()>.45: q.put('sett_%d'%g.integers(4),lay(w[:2],F[:2,0],.5,.25,.004))
        for e,k in((1.75,0),(-1.8,1)): w=F@[e,.35,0,1]; stand('tub_%d'%k,w[:2],-nn,.3)
        w=F@[-3.4,1.2,0,1]; stand('bench_1',w[:2],-nn,.8,turn=-35,upright=False,hx=.7,hy=.28)
        print('fountain',fx,fy)
    beside('postbox',-172.,2697.,1,.3); beside('hydrant',-190.,2733.,1,.25); beside('hplate',-191.6,2733.,1,.1,off=1.3); beside('hydrant',-129.,2700.,1,.25); beside('hplate',-127.,2700.,1,.1,off=1.4); beside('mapboard',-141.,2726.,1,.8,off=1.1); beside('bench_1',-141.,2716.,1,.85,off=1.3,upright=False,hx=.7,hy=.28); beside('bin',-141.6,2718.,1,.25,off=1.2)
    # ------------------------------------------------ at the houses
    fk=0
    for h,(n,M,(a,c_,d,e,dr)) in enumerate(HS):
        if math.hypot(M[0,3]+175.89,M[1,3]-2673.65)<11 or n=='church': continue
        W=lambda u,v:(M[:2,:2]@np.array([u,v],float))+M[:2,3]; D=lambda u,v:M[:2,:2]@np.array([u,v],float)
        if dr=='x-': f0,al,o_=np.array([a,0.]),np.array([0,1.]),np.array([-1.,0]); lo,hi=d,e; sd=[(np.array([(a+c_)/2,d]),np.array([1.,0]),np.array([0,-1.]),a,c_),(np.array([(a+c_)/2,e]),np.array([1.,0]),np.array([0,1.]),a,c_)]; dx=0.
        else: f0,al,o_=np.array([0.,d]),np.array([1.,0]),np.array([0,-1.]); lo,hi=a,c_; dx=1.4 if n=='town_b' else 0.; sd=[(np.array([a,(d+e)/2]),np.array([0,1.]),np.array([-1.,0]),d,e),(np.array([c_,(d+e)/2]),np.array([0,1.]),np.array([1.,0]),d,e)]
        fr=lambda s,o:(lambda w:W(*w))(f0+al*(dx+s)+o_*o); fd=D(*o_); used.append((*fr(0,.9),.75)); barn=n.startswith('barn')
        if not barn: stand('scraper',fr(g.choice([-1,1])*.98,.42),fd,.10); stand('pots',fr((-1)**h*1.75,.34),fd,.36) if h%3!=1 else stand('household',fr((-1)**h*1.7,.36),fd,.33)
        for k,(m0,ax,oo,u0,u1) in enumerate(sd):
            if (h+k)%3==2 and not barn: continue
            e_=(u0+1.25) if (h+k)%2 else (u1-1.25); pw=lambda s,o:W(*(ax*s+oo*(o+abs(m0@oo)*(1 if m0@oo>=0 else -1)*1.0))) if 0 else W(*(ax*s+oo*0+(m0*np.abs(oo))+oo*o)); what=('logs_%d'%((h//2)%2),'rose_%d'%(h%3),'gardenladder' if h%4==0 else 'rose_%d'%((h+1)%3) if h%2 else 'logs_0')[(h*2+k)%3] if not barn else 'logs_1'
            if what[:4]=='logs': stand(what,pw(e_+(.55 if (h+k)%2 else -.55)*(what=='logs_1'),.50),D(*oo),.72,hx=1.,hy=.3)
            elif what[:4]=='rose': stand(what,pw(e_,.02),D(*oo),.60,hx=.1,hy=.1)
            else:
                p=pw(e_,.62); 
                if ok(what,p,.35): q.put(what,at(p[0],p[1],float(gz(*p))-.01,yaw(-D(*oo)),-0.) if 0 else at(p[0],p[1],float(gz(*p))-.01,yaw(-D(*oo))))
        # the garden to the street
        p=fr(0,0); T=min(BO,key=lambda T:T.near(*p)[1]); s0,dist=T.near(*p); 
        side=T.at(s0)[2]@(p-T.at(s0)[0]); 
        if barn: continue
        box_=lambda o,sd=1.35:stand('letterbox_%d'%(h%3),T.at(s0+sd,o)[0],-T.at(s0)[2],.2,must=o<.5)
        if not 4.6<dist<16 or side<0: box_(.62 if dist>3.7 else dist-.35); continue
        kind='lowwall' if fk%3==1 else 'fence'; L=1.21 if kind=='lowwall' else 1.93; off=.72; fk+=1; q0,t0,n0=T.at(s0,off)
        def freeline(s,r):
            p=T.at(s,off)[0]; far=T.at(s,off+3.1)[0]; return pick(A['quay'],*p)<.3 and pick(A['path'],*p)<.55 and pick(A['lane'],*p)<.3 and pick(A['lane'],*far)<.3 and not inhouse(far[0],far[1],HS,.0) and not inhouse(p[0],p[1],HS,.4) and T.near(*p)[1]>off-.12 and ok(kind,p,r,False)
        if HD.query(q0)[0]<.8: box_(.62); continue
        keep_=len(used); gate=kind=='lowwall' or freeline(s0,.6); row=[]
        for w in(-1,1):
            s=s0+w*(.64+L/2 if kind=='fence' else 1.3); m=0
            for i in range(6 if kind=='fence' else 7):
                if not(2<s<T.end-2) or HD.query(T.at(s,off)[0])[0]<L/2+.2 or not freeline(s,L/2-.05): break
                p,t,nn=T.at(s,off); za,zb=float(gz(*(p-t*L/2))),float(gz(*(p+t*L/2))); pi=(zb-za)/L
                if abs(pi)>.12: break
                row.append(('%s_%d'%(kind,g.choice(3,p=[.6,.15,.25]) if kind=='fence' else g.integers(3)),flat(p,-t if kind=='fence' else t,(za+zb)/2-.01,-pi if kind=='fence' else pi),w)); s+=w*L; m+=1
        if not gate or len({x[2] for x in row})<2: del used[keep_:]; box_(.62); continue                # a fence or a wall only where it goes on to both sides of the way in
        if kind=='fence': q.put('gate',at(q0[0],q0[1],float(gz(*q0)),yaw(-n0)))
        [q.put(a_,b_) for a_,b_,_ in row]; box_(.34,.95)
    # ------------------------------------------------ the two boats
    p,t,nn=S.at(su(-212.8),1.72); y0=yaw(-t); boat0=at(p[0],p[1],0,yaw(-t)); u=S.at(su(-174.6)); p1=u[0]+u[2]*(.36+.75+3.2); boat1=at(p1[0],p1[1],0,yaw(u[2]))
    print('boat story/quay_sail_0 %.3f %.3f %.1f'%(boat0[0,3],boat0[1,3],yaw(-t))); print('boat story/quay_sail_1 %.3f %.3f %.1f'%(boat1[0,3],boat1[1,3],yaw(u[2]))); P=lambda M,*v:(M@np.array([*v,1.]))[:3].round(3).tolist(); pb=lambda x:[*map(float,S.at(su(x),-.56)[0]),1.62]
    L0=[(P(boat0,0,-3.25,1.09),pb(-219.3) if P(boat0,0,-3.25,0)[0]<-213 else pb(-206.2),.10),(P(boat0,.78 if (boat0[:3,0]@[*nn,0])<0 else -.78,3.45,.86),pb(-206.2) if P(boat0,0,-3.25,0)[0]<-213 else pb(-219.3),.12)]; L1=[(P(boat1,.02,-2.65,1.09),RG[-178.4].tolist(),.12),(P(boat1,-.02,-2.65,1.09),RG[-170.6].tolist(),.10),(P(boat1,.55,2.85,.86),[float(p1[0]+u[2][0]*9.5),float(p1[1]+u[2][1]*9.5),.06],.55)]
    old=None; f=B+'geo/st_quay_lines.json'; new=json.dumps([L0,L1]); old=open(f).read() if os.path.exists(f) else ''; open(f,'w').write(new); print('mooring lines',L0[0][1][:2],'changed: build and pack mooring_[ab] again' if new!=old else 'as before')
    for n in('mooring_a','mooring_b'): q.put(n,at(0,0,0))
    if out: print('left out',len(out),[o for o in out if not o[0].startswith(('fence','lowwall'))])
    from collections import Counter; print({k:len(v) for k,v in q.P.items() if not k.startswith(('block','wall_','rim','kerb','gutter','slab','sett','pebble','runnel','tuft'))}); print('stones',sum(len(v) for k,v in q.P.items() if k.startswith(('block','wall_','rim','kerb','gutter','slab','sett','pebble','runnel'))))
    inv=B+'game/inv/st_quay.json'
    if os.path.exists(inv): N=list(json.load(open(inv))['materials']); b.slots(both=[m for m in N if m.split('_')[-1] in('leaf','petal','petal2','daisy','nett','leafy','paper')])
    b.J['pictures'].update({'st_quay_plan':'map of the village, drawn for the game from its own ground','st_quay_ship':'times of the ship, drawn for the game','st_quay_signs':'small plates and names, drawn for the game'})
SND=set(json.load(open(HT+'../sounds/sounds.json'))) if os.path.exists(HT+'../sounds/sounds.json') else set()
