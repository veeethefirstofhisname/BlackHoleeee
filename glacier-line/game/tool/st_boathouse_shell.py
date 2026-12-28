"""the building of the old boathouse: stone walls against the slope, a frame of old beams, boards with battens, shingles with moss, floor, slip, gate and landing stage. Imported by st_boathouse.py (only in Blender).
Zero point: the lake level at 96, 4247.5 of the valley. +y looks away from the lake"""
from st_boathouse_kit import *
import st_boathouse_stone as ST
WX,IX,FY,FI,BY,BI,ZL,ZH,YS=ST.WX,ST.IX,ST.FY,ST.FI,ST.BY,ST.BI,ST.ZL,ST.ZH,ST.YS
TP=math.tan(math.radians(36)); CP,SP=math.cos(math.radians(36)),math.sin(math.radians(36)); PX,PZ=4.20,4.60                      # pitch; the lower side of the rafters passes over this point
raft=lambda x:PZ+(PX-abs(x))*TP                                                  # lower side of the rafters
sark=lambda x:raft(x)+.140/CP                                                    # lower side of the roof boards
TIES=(-3.24,-1.08,1.08,3.24); FR=5.46; RY=np.linspace(-FR,FR,16); EAVE=4.95; OV=6.16
GH=dict(x=1.47,y=-5.655,z0=.50,z1=3.17,w=1.47)                                   # the hinges of the gate
def slip(y): return float(np.interp(y,[-13.6,-5.6,1.5,9.],[-1.18,.42,1.0,1.0]))     # upper side of the planks of the slip
PICS={0:'rough_wood',1:'rough_wood',2:'weathered_planks',3:'brown_planks_03',4:'old_planks_02',5:'weathered_planks',6:'brown_planks_03'}
def woods():
    return [wood('bh_beam','rough_wood',(.60,.47,.36),.95,.66,dust=.85,dirt=.45,worn=.25),wood('bh_beam_out','rough_wood',(.62,.57,.52),.75,.62,moss=.75,dirt=.45),wood('bh_inside','weathered_planks',(1.05,.98,.90),.85,.86,dust=.45,dirt=.4,worn=.2),wood('bh_clad','brown_planks_03',(.86,.76,.66),.85,.62,moss=.7,dirt=.45,tone=.34,rain=(1.6,4.6)),
            wood('bh_floor','old_planks_02',(.95,.90,.84),.80,.88,dust=.55,dirt=.45,worn=.55,wornc=(.33,.27,.20)),wood('bh_slip','weathered_planks',(.90,.92,.86),.60,.80,moss=.9,dirt=.45),wood('bh_shingle','brown_planks_03',(1.02,1.,.96),.45,.86,moss=.9,dirt=.35,tone=.38)]
def bar(K,*a,m2=None,**k):
    """a board whose back has another material (the side that never saw the sun)"""
    if m2 is None: return K.bar(*a,**k)
    K.bar(*a,**k); return K
def nails(N,P,n,r=.0045,h=.0022,m=0):
    """heads of nails at the points P on a surface that looks to n"""
    if not len(P): return
    n=unit(n); u=unit(np.cross(n,[0,0,1.] if abs(n[2])<.9 else [1.,0,0])); w=np.cross(n,u); t=np.arange(8)*math.pi/4
    for p in np.atleast_2d(P):
        p=np.asarray(p,float)+u*G.normal(0,.002)+w*G.normal(0,.002); q=r*G.uniform(.85,1.2); c=np.cos(t)[:,None]*u+np.sin(t)[:,None]*w; v=np.concatenate([p-n*.002+c*q,p+n*h*.6+c*q*.95,p+n*h+c*q*.55,[p+n*h*1.1]]); j=np.arange(8); k=(j+1)%8; N.add(v,np.concatenate([np.stack([j,k,8+k,8+j],1),np.stack([8+j,8+k,16+k,16+j],1),np.stack([16+j,16+k,np.full(8,24),np.full(8,24)],1)]),m,G.random())
def clad(K,N,line,o,u0,u1,zb,zt,seed,inner=2,cut=None,bat=True,m=3,hole=None,end=None,rails=()):
    """upright boards with battens over the joints. line(u,o,z) -> place, o: back of the boards; zb, zt: functions of u; hole: (u0,u1,z0,z1) stays open; end: shape of the lower ends"""
    n=unit(np.array(line(0,1,0))-np.array(line(0,0,0))); sg=float(np.sign(np.cross([0,0,1.],n)@(np.array(line(1,0,0))-np.array(line(0,0,0))))); u=u0; js=[]; g=np.random.default_rng(seed)
    while u<u1-.02:
        w=float(np.clip(g.normal(.205,.03),.14,.27)); w=u1-u if u1-u-w<.12 else w; c=u+w/2; b,t=zb(c)+g.normal(0,.012),zt(c); k_=g.random(); b+=-g.uniform(.02,.055) if k_<.07 else g.uniform(.03,.11) if k_<.17 and t-b>1.2 else 0.; sp=[(b,t)]                        # some have slipped, of some the end has rotted away
        if hole and c+w/2>hole[0] and c-w/2<hole[1]: sp=[(b,hole[2]),(hole[3],t)]
        for i,(p,q) in enumerate(sp):
            if q-p<.05: continue
            tl=g.random(); ms=lambda P,b=b:float(np.clip(.36-(P[2]-b)*.55,.06,.4)); f0=(lambda s:G.normal(0,.002)) if end is None or i else (lambda s:-abs(s)*.055+.0); f1=(lambda s,c=c,w=w:(zt(c+sg*s*w/2)-zt(c))) if cut else None
            K.bar(line(c,o+.0125,p),line(c,o+.0125,q),w-g.uniform(.003,.008),.025,n,m,bev=.0025,seg=.45,rough=.0009,bow=.003,wet=ms,cut=(f0,f1),mid=1,a=tl)
            for r in rails:
                if p+.03<r<q-.03: nails(N,[line(c-w*.32,o+.025,r),line(c+w*.32,o+.025,r)],n)
        js.append(u); u+=w
    if bat:
        for u in js[1:]:
            b,t=zb(u)+g.normal(.0,.010),zt(u); k_=g.random(); sp=[(b,t)]
            if k_<.05: continue                                                    # a batten is missing here and there, or its lower end
            if k_<.13 and t-b>1.: sp=[(b+g.uniform(.15,.5)*(t-b),t)]
            if hole and hole[0]<u<hole[1]: sp=[(b,hole[2]),(hole[3],t)]
            for i,(p,q) in enumerate(sp):
                if q-p<.05: continue
                tl=g.random(); K.bar(line(u,o+.036,p+.004),line(u,o+.036,q),g.uniform(.046,.058),.022,n,m,bev=.003,seg=.5,rough=.0008,bow=.004,a=tl,wet=lambda P,b=b:float(np.clip(.36-(P[2]-b)*.55,.06,.4)),cut=(None if end is None or i else (lambda s:-abs(s)*.02+.03),(lambda s,u=u:(zt(u+sg*s*.026)-zt(u))) if cut else None))
                for r in rails:
                    if p+.03<r<q-.03: nails(N,[line(u,o+.047,r+.02)],n)
def back_boards(K,line,o,u0,u1,zb,zt,seed,hole=None):
    """what one sees of the boards from inside: dark, dry, dusty wood just behind the outer ones"""
    n=-unit(np.array(line(0,1,0))-np.array(line(0,0,0))); sg=float(np.sign(np.cross([0,0,1.],n)@(np.array(line(1,0,0))-np.array(line(0,0,0))))); u=u0; g=np.random.default_rng(seed)
    while u<u1-.02:
        w=float(np.clip(g.normal(.205,.03),.14,.27)); w=u1-u if u1-u-w<.12 else w; c=u+w/2; sp=[(zb(c),zt(c))]
        if hole and c+w/2>hole[0] and c-w/2<hole[1]: sp=[(zb(c),hole[2]),(hole[3],zt(c))]
        for p,q in sp:
            if q-p>.05: K.bar(line(c,o,p),line(c,o,q),w-g.uniform(.002,.007),.016,n,2,bev=.002,seg=.6,rough=.0012,bow=.002,cut=(None,lambda s,c=c,w=w:(zt(c+sg*s*w/2)-zt(c))))
        u+=w
def frame(c,W,iron):
    K=PK(PICS); hb=dict(bev=.009,seg=.17,rough=.0032,bow=.007); mb=dict(bev=.007,seg=.20,rough=.0024,bow=.006)
    for s in(-1,1):
        x=s*4.16
        K.bar((x,-5.56,ZL+.085),(x,-.50,ZL+.085),.20,.19,(0,0,1),0,**hb); K.bar((x,-.58,ZH+.085),(x,5.58,ZH+.085),.20,.19,(0,0,1),0,**hb); K.bar((x,-5.58,4.49),(x,.3,4.49),.18,.18,(0,0,1),0,**hb); K.bar((x,.1,4.49),(x,5.58,4.49),.18,.18,(0,0,1),0,**hb)            # sills and wall plates
        for y in(-FR,-3.24,-1.08): K.bar((x,y,ZL+.17),(x,y,4.41),.16,.16,(-s,0,0),0,**hb)
        K.bar((x,-.50,ZL+.17),(x,-.50,4.41),.15,.16,(-s,0,0),0,**hb)
        for y in(1.08,3.24,FR): K.bar((x,y,ZH+.17),(x,y,4.41),.16,.16,(-s,0,0),0,**hb)
        for y,z,w in((-3.24,3.58,1),(-3.24,3.58,-1),(-1.08,3.58,-1)): K.bar((x-s*.005,y+w*.05,z),(x-s*.005,y+w*.83,z+.80),.12,.10,(-s,0,0),0,**mb)             # braces
        for y0,y1,z in((-5.40,-3.32,3.05),(-3.16,-2.62,2.58),(-1.70,-1.16,2.58),(-3.16,-1.16,3.36)): K.bar((x+s*.02,y0,z),(x+s*.02,y1,z),.10,.09,(-s,0,0),0,**mb)                    # rails between the posts
        K.bar((x+s*.02,-2.58,2.58),(x+s*.02,-1.74,2.58),.10,.09,(0,0,1),0,**mb)
    # tie beams with two posts, collar, king post and braces
    for y in TIES:
        K.bar((-4.27,y,4.49),(4.27,y,4.49),.20,.22,(0,0,1),0,bev=.012,seg=.16,rough=.0045,bow=.015)
        for s in(-1,1):
            K.bar((s*2.15,y,4.60),(s*2.15,y,5.88),.15,.15,(-s,0,0),0,**hb)
            for w in(-1,1):
                if abs(y+w*.7)<5.4: K.bar((s*2.15,y+w*.05,5.30),(s*2.15,y+w*.62,5.90),.10,.10,(-s,0,0),0,**mb)
        for w in(-1,1): K.bar((-2.72,y+w*.105,5.56),(2.72,y+w*.105,5.56),.16,.055,(0,w,0),0,bev=.005,seg=.2,rough=.0022,bow=.008)
        K.bar((0,y,5.46),(0,y,7.42),.15,.15,(0,-1,0),0,**hb)
        for w in(-1,1): K.bar((0,y+w*.05,6.80),(0,y+w*.60,7.38),.10,.10,(1,0,0),0,**mb)
    for s in(-1,1):
        K.bar((s*2.15,-OV,5.96),(s*2.15,-.2,5.96),.14,.18,(0,0,1),0,**hb); K.bar((s*2.15,-.4,5.965),(s*2.15,OV,5.965),.14,.18,(0,0,1),0,**hb)
        for sy in(-1,1): K.bar((s*4.16,sy*5.45,4.49),(s*4.16,sy*OV,4.49),.17,.17,(0,0,1),1,**hb)
    K.bar((0,-OV,7.49),(0,.3,7.49),.14,.20,(0,0,1),0,**hb); K.bar((0,.1,7.49),(0,OV,7.49),.14,.20,(0,0,1),0,**hb)
    # rafters: those outside of the gables are weathered
    for i,y in enumerate([*RY,-6.08,6.08]):
        out=abs(y)>5.6
        for s in(-1,1):
            n=np.array([s*SP,0,CP]); a=np.array([s*EAVE,y,raft(EAVE)]); b=np.array([0,y,raft(0)]); m=a+(b-a)*((EAVE-4.33)/EAVE)
            if out: K.bar(a+n*.07,b+n*.07,.10,.139,n,1,**mb)
            else: K.bar(a+n*.07,m+n*.07,.10,.139,n,1,cut=(lambda q:0,None),**mb); K.bar(m+n*.07,b+n*.07,.10,.139,n,0,**mb)
    # roof boards along the ridge; their ends meet on rafters
    S=EAVE/CP; ws=[]; x=0.
    while x<S-.05: w=float(np.clip(G.normal(.205,.022),.16,.25)); w=S-x if S-x-w<.12 else w; ws.append((x,w)); x+=w
    for s in(-1,1):
        n=np.array([s*SP,0,CP]); e=np.array([-s*CP,0,SP]); a=np.array([s*EAVE,0,raft(EAVE)])
        for x,w in ws:
            cuts=[-OV]+sorted(RY[j] for j in G.choice(np.arange(3,13),2,replace=False))+[OV]; cuts=cuts if cuts[2]-cuts[1]>1.4 else [cuts[0],cuts[1],cuts[3]]
            for y0,y1 in zip(cuts[:-1],cuts[1:]):
                p=a+e*(x+w/2)+n*.1515
                for q0,q1,m in((y0,min(y1,-FR-.14),1),(max(y0,-FR-.14),min(y1,FR+.14),2),(max(y0,FR+.14),y1,1)):
                    if q1-q0>.02: K.bar(p+[0,q0+.002,0],p+[0,q1-.002,0],w-.005,.022,n,m if x>.72 or m==1 else 1,bev=.002,seg=.7,rough=.0014,bow=.002)
    # short boards that close the gap between the rafters above the walls
    for s in(-1,1):
        for y0,y1 in zip(RY[:-1],RY[1:]): K.bar((s*4.30,y0+.052,4.60),(s*4.30,y1-.052,4.60),.26,.024,(-s,0,0),2,bev=.002)
    # front and back frames
    for y,s in((-FR,-1),(FR,1)):
        K.bar((-4.27,y,4.49),(4.27,y,4.49),.20,.22,(0,0,1),0,**hb); K.bar((0,y,4.60),(0,y,7.42),.15,.15,(0,s,0),0,**hb)
        for x in(-3.2,-2.15,-1.05,1.05,2.15,3.2): K.bar((x,y,4.60),(x,y,min(raft(x)-.0,5.88 if abs(x)==2.15 else 99)),.13,.13,(0,s,0),0,cut=(None,(lambda q,x=x,s=s:-np.sign(x)*q*.065*TP*(1 if s<0 else -1)) if abs(x)!=2.15 else None),**mb)
        for x0,x1,z in((-3.13,-2.22,5.05),(2.22,3.13,5.05),(-2.08,-1.12,5.9),(1.12,2.08,5.9),(-.98,-.08,6.18),(.08,.98,6.18),(-.98,-.08,4.86),(.08,.98,4.86)): K.bar((x0,y,z),(x1,y,z),.10,.09,(0,-s,0),0,**mb)
    K.bar((-4.06,FR-.02,ZH+.085),(4.06,FR-.02,ZH+.085),.20,.19,(0,0,1),0,**hb)
    for x in(-3.2,-2.15,-1.05,0,1.05,2.15,3.2): K.bar((x,FR,ZH+.17),(x,FR,4.40),.13,.14,(0,-1,0),0,**mb)
    for s in(-1,1):
        K.bar((s*1.60,-FR,ZL+.085),(s*4.06,-FR,ZL+.085),.20,.19,(0,0,1),0,**hb); K.bar((s*2.85,-FR,ZL+.17),(s*2.85,-FR,4.40),.14,.15,(0,1,0),0,**hb); K.bar((s*1.60,-FR,3.02),(s*2.78,-FR,3.02),.10,.10,(0,1,0),0,**mb); K.bar((s*2.92,-FR,3.02),(s*4.08,-FR,3.02),.10,.10,(0,1,0),0,**mb)
        K.bar((s*1.475,-FR,.44),(s*1.475,-FR,3.14),.22,.23,(0,-1,0),1,bev=.012,seg=.15,rough=.0035,bow=.004,wet=lambda P:float(np.clip(.62-(P[2]-.44)*.55,.04,.6)),cr=lambda P:float(np.clip(1.0-(P[2]-.44)*1.4,0,.9)))                                             # posts of the gate
    K.bar((-2.95,-FR,3.24),(2.95,-FR,3.24),.23,.25,(0,0,1),0,bev=.012,seg=.15,rough=.004,bow=.010); [K.bar((x,-FR,3.36),(x,-FR,4.40),.13,.13,(0,1,0),0,**mb) for x in(-1.9,-.95,0,.95,1.9)]
    puk(c,'frame',K,W)
def outside(c,W,iron):
    """boards of the walls"""
    K=PK(PICS); N=Kit(); side=lambda s:(lambda u,o,z:(s*(4.325+o),u,z)); fro=lambda u,o,z:(u,-(5.625+o),z); bak=lambda u,o,z:(u,5.625+o,z); top=lambda u:4.62
    for s,sd in((-1,11),(1,12)):
        L=side(s); zb=lambda u:(ZL if u<YS-.06 else ZH)-.13; h=(-2.58,-1.74,2.62,3.32)
        clad(K,N,L,0,-5.66,YS-.06,zb,top,sd,hole=h,rails=(1.86,3.05,4.49)); clad(K,N,L,0,YS-.06,5.66,zb,top,sd+4,rails=(3.50,4.49)); back_boards(K,L,-.012,-5.5,YS,lambda u:ZL+.05,top,sd+20,h); back_boards(K,L,-.012,YS,5.5,lambda u:ZH+.05,top,sd+24)
        # the window: frame, sash with four panes, outside two shutters that have been closed for decades
        x=lambda o:s*(4.325+o)
        for y in(h[0]+.025,h[1]-.025): K.bar((x(-.05),y,h[2]),(x(-.05),y,h[3]),.05,.13,(-s,0,0),0,bev=.004)
        for z in(h[2]+.02,h[3]-.02): K.bar((x(-.05),h[0]+.05,z),(x(-.05),h[1]-.05,z),.04,.13,(-s,0,0),0,bev=.004)
        for y in(h[0]+.075,-2.16,h[1]-.075): K.bar((x(-.085),y,h[2]+.04),(x(-.085),y,h[3]-.04),.045,.036,(-s,0,0),0,bev=.004)
        for z in(h[2]+.065,2.97,h[3]-.065): K.bar((x(-.085),h[0]+.05,z),(x(-.085),h[1]-.05,z),.045,.036,(-s,0,0),0,bev=.004)
        for k,(y0,y1) in enumerate(((h[0]-.03,-2.165),(-2.155,h[1]+.03))):
            for j in range(3): w=(y1-y0)/3; K.bar((x(.062),y0+w*(j+.5),h[2]-.06),(x(.062),y0+w*(j+.5),h[3]+.06),w-.004,.022,(s,0,0),3,bev=.003,wet=.2,a=.75+.1*j-.15*k)
            for z in(h[2]+.10,h[3]-.10): K.bar((x(.084),y0+.03,z),(x(.084),y1-.03,z),.09,.022,(s,0,0),3,bev=.003,wet=.25,a=.6); yy=y0+.05 if k==0 else y1-.05; N.box((x(.098),yy+(.10 if k==0 else -.10),z),(.005,.26,.032),None,.0015,1); N.cyl((x(.096),yy-(.045 if k==0 else -.045),z-.03),(x(.096),yy-(.045 if k==0 else -.045),z+.03),.009,14,m=1); nails(N,[(x(.101),yy+(q if k==0 else -q),z) for q in(.04,.12,.20)],(s,0,0),.006,.003,1)
        N.box((x(.102),-2.16,2.97),(.006,.13,.028),None,.0015,1); N.tube(np.array([(x(.105),-2.13,2.97),(x(.125),-2.13,2.97),(x(.125),-2.13,2.93)]),.004,10,m=1)
        K.bar((x(.075),h[0]-.10,h[3]+.10),(x(.075),h[1]+.10,h[3]+.10),.15,.024,(s*.5,0,.87),3,bev=.003,wet=.5)                                      # a small roof above it
    # front: lower boards on the stone, a band above the gate, then the gable in front of it with pointed ends
    lo=lambda u:ZL-.13
    for s,sd in((-1,31),(1,32)): clad(K,N,fro,0,min(s*1.585,s*4.36),max(s*1.585,s*4.36),lo,lambda u:4.44,sd,rails=(1.86,3.02,4.36)); back_boards(K,fro,-.012,min(s*1.6,s*4.26),max(s*1.6,s*4.26),lambda u:ZL+.05,lambda u:4.5,sd+10)
    clad(K,N,fro,0,-1.585,1.585,lambda u:3.215,lambda u:4.44,33,rails=(3.28,4.36)); back_boards(K,fro,-.012,-1.6,1.6,lambda u:3.2,lambda u:4.5,43)
    zt=lambda u:sark(u)-.004; clad(K,N,fro,.028,-4.36,4.36,lambda u:4.30,zt,34,cut=True,hole=(-.52,.52,4.78,6.06),end=True,rails=(4.49,5.05,5.9)); back_boards(K,fro,-.012,-4.26,4.26,lambda u:4.5,lambda u:sark(u)-.004,44,(-.52,.52,4.78,6.06))
    clad(K,N,bak,0,-4.36,4.36,lambda u:ZH-.13,zt,35,cut=True,rails=(3.5,4.49,5.05,5.9)); back_boards(K,bak,-.012,-4.26,4.26,lambda u:ZH+.05,lambda u:sark(u)-.004,45)
    for s in(-1,1):
        for z in(GH['z0']+.27,GH['z1']-.27): N.box((s*GH['x'],-5.618,z-.075),(.030,.090,.030),None,.003,1); N.cyl((s*GH['x'],GH['y'],z-.092),(s*GH['x'],GH['y'],z+.075),.0095,18,m=1); N.box((s*GH['x'],-5.578,z-.075),(.075,.008,.150),None,.002,1); nails(N,[(s*GH['x']+a,-5.583,z-.075+b) for a in(-.024,.024) for b in(-.055,.055)],(0,-1,0),.008,.004,1)                      # pins on which the gate turns
        for y,o in((-5.655,-1),(5.655,1)): K.bar((s*4.355,y,(ZL if o<0 else ZH)-.15),(s*4.355,y,4.60),.13,.024,(s,0,0),3,bev=.003,wet=.3); K.bar((s*4.31,y+o*.030,(ZL if o<0 else ZH)-.15),(s*4.31,y+o*.030,4.55),.12,.024,(0,o,0),3,bev=.003,wet=.3)          # corner boards
    # the hatch in the gable: two leaves, a beam with a pulley above it
    for s in(-1,1):
        for j in range(3): w=.515/3; K.bar((s*(.004+w*(j+.5)),-5.672,4.75),(s*(.004+w*(j+.5)),-5.672,6.09),w-.004,.026,(0,-1,0),3,bev=.003,a=.35+.1*j+.1*s,wet=.12)
        for z in(4.98,5.86): K.bar((s*.03,-5.697,z),(s*.50,-5.697,z),.11,.024,(0,-1,0),3,bev=.003,a=.5,wet=.1); N.box((s*.40,-5.712,z),(.34,.006,.034),None,.0015,1); N.cyl((s*.575,-5.708,z-.035),(s*.575,-5.708,z+.035),.010,14,m=1); nails(N,[(s*q,-5.715,z) for q in(.27,.36,.45)],(0,-1,0),.007,.003,1)
        K.bar((s*.545,-5.690,4.74),(s*.545,-5.690,6.12),.055,.026,(0,-1,0),3,bev=.003,wet=.12)
    K.bar((-.60,-5.700,6.13),(.60,-5.700,6.13),.11,.035,(0,-.95,.3),3,bev=.004,wet=.3); K.bar((-.56,-5.692,4.72),(.56,-5.692,4.72),.09,.05,(0,-.3,.95),3,bev=.004,wet=.35); N.box((0,-5.715,5.42),(.16,.007,.030),None,.0015,1); N.cyl((.045,-5.712,5.42),(.045,-5.74,5.42),.007,12,m=1)
    K.bar((0,-4.6,6.43),(0,-6.62,6.43),.12,.15,(0,0,1),1,bev=.010,seg=.2,rough=.003,wet=.35)
    N.box((0,-6.50,6.43),(.135,.05,.165),None,.002,1); N.cyl((0,-6.50,6.35),(0,-6.50,6.28),.009,14,m=1)
    puk(c,'boards',K,W); pum(c,'boards_iron',N,[iron['nail'],iron['rust']])
    return K
def panes(c,glass):
    """the old glass of the two windows; one pane is gone"""
    V=[];F=[]
    for s in(-1,1):
        x=s*(4.325-.085)
        for i,(y0,y1) in enumerate(((-2.4825,-2.178),(-2.142,-1.8375))):
            for j,(z0,z1) in enumerate(((2.7075,2.9475),(2.9925,3.2325))):
                if (s,i,j)==(1,1,1): continue
                n=len(V); V+=[(x,y0,z0),(x,y1,z0),(x,y1,z1),(x,y0,z1)]; F.append((n,n+1,n+2,n+3) if s<0 else (n+3,n+2,n+1,n))
    emit(c,'panes',np.array(V),np.array(F),[glass],crease=180)
def shingles(c,W,moss):
    """split shingles of larch, laid by hand, and the moss that lives on them"""
    S=EAVE/CP+.045; ex=.185; ln=.40; rows=int((S-.02)/ex)+1; V=[];F=[];T=[];A=[];C=[];D=[]; n0=0; K=PK(PICS); st=lambda:K.strip(6,.13); from mathutils import noise as mn
    f1=lambda y,s,k:mn.noise((y*.55,s*.55,k*7.3))+.5*mn.noise((y*1.7,s*1.7,k*3.1+5)); Mo=[]
    for sg in(-1,1):
        n=np.array([sg*SP,0,CP]); e=np.array([-sg*CP,0,SP]); a0=np.array([sg*(EAVE+.036),0,raft(EAVE+.036)])+n*.163
        for r in range(rows):
            y=-OV-.03-G.uniform(0,.1); s0=r*ex
            while y<OV+.03:
                w=float(np.clip(G.normal(.125,.032),.07,.21)); y1=min(y+w,OV+.035); w=y1-y
                if w<.04: break
                l=min(ln,S-s0+.03); db=G.normal(0,.006); tk=G.uniform(.010,.016); lift=abs(G.normal(0,.0022))+(.016 if G.random()<.03 else 0); an=G.normal(0,.006); us=np.array([.0015,w*G.uniform(.35,.65),w-.0015]); cup=G.normal(0,.0022); h0=.030+lift
                ls=np.array([db,ex*.55,ex*1.05,l]); top=np.zeros((4,3,3)); bot=np.zeros((2,3,3))
                for i,q in enumerate(ls):
                    f=q/ln; z=h0*(1-f)+.004+tk*(1-f*.75);
                    for j,u in enumerate(us): top[i,j]=a0+e*(s0+q)+np.array([0,y+u+an*q,0])+n*(z+(cup if j==1 else 0)+G.normal(0,.0009))
                for i,q in enumerate(ls[[0,2]]): bot[i]=top[(0,2)[i]]-n*tk*(1-.4*i)-n*.001
                mo=float(np.clip(.30+.42*f1(y,s0,sg)+(.12 if sg>0 else 0)-.20*max(0,(s0-4.4)/1.6)+(.16 if s0<.6 else 0),0,.9)); v=np.concatenate([top.reshape(-1,3),bot.reshape(-1,3)]); q=[]; g=st(); uv=[]
                P2=np.array([[ls[i],us[j]] for i in range(4) for j in range(3)]+[[ls[i],us[j]] for i in(0,2) for j in range(3)]); up=lambda k:g(P2[k][0],P2[k][1])
                for i in range(3):
                    for j in range(2): k=i*3+j; q.append((k,k+1,k+4,k+3))
                for j in range(2): q.append((12+j,13+j,j+1,j))
                q+=[(12,0,6,15),(14,17,8,2)]
                if sg<0: q=[t[::-1] for t in q]
                K.add(v,q,np.array([[up(k) for k in t] for t in q]),6,None,np.r_[.75,.62,.75,np.full(9,.5),np.full(6,.25)],np.r_[np.full(3,mo+.18),np.full(3,mo+.05),np.full(6,mo-.05),np.full(6,mo)],0.)
                if mo>.42 and G.random()<(mo-.38)*2.6: Mo.append((a0+e*(s0+G.uniform(-.02,.05))+np.array([0,y+G.uniform(0,w),0])+n*(h0+tk+.002),n,G.uniform(.018,.055)*(.7+mo),e))
                y=y1+G.uniform(.002,.007)
    # ridge: two boards, on the side of the weather over the other one
    for s in(-1,1):
        n=np.array([s*SP,0,CP]); e=np.array([-s*CP,0,SP]); p=np.array([0,0,raft(0)])+n*.163+n*.066-e*.10
        for y0,y1 in((-6.22,-2.1),(-2.1,2.3),(2.3,6.22)): K.bar(p+[0,y0+.003,0]+n*(.014 if s>0 else 0),p+[0,y1-.003,0]+n*(.014 if s>0 else 0),.23,.026,n,1,bev=.004,seg=.3,rough=.0018,bow=.006,wet=.45)
        for y,o in((-OV-.03,-1),(OV+.03,1)):                                          # boards along the slanted edges
            q=np.array([s*(EAVE+.02),y,raft(EAVE+.02)])+n*.09; t=np.array([0,y,raft(0)])+n*.09; K.bar(q,t,.20,.026,(0,o,0),1,bev=.004,seg=.3,rough=.0016,bow=.004,wet=.38,cut=(None,lambda z,s=s,o=o:z*.10*TP*(1 if s*o>0 else -1))); K.bar(q+n*.105+[0,o*.02,0],t+n*.105+[0,o*.02,0],.085,.022,n,1,bev=.003,wet=.5)
        # a round log on iron hooks holds the snow back
        x=.95; q=np.array([s*EAVE,0,raft(EAVE)])+e*x+n*.30; K.pole(q+[0,-5.9,0],q+[0,5.95,0],.062,.052,1,24,.25,.0028,.02,wet=lambda P:.42)
    puk(c,'shingles',K,W); return Mo
def cushions(c,Mo,mat,name='moss'):
    """moss: places, direction, size, along the slope. From every place a mat of uneven lumps spreads along the edge of the shingles"""
    V=[];F=[];A=[]; n0=0; from mathutils import noise as mn
    for p,n,r,e in Mo:
        n=unit(n); e=unit(np.asarray(e)-n*(np.asarray(e)@n)); w=np.cross(n,e); hue=G.random(); m=1+int(min(G.poisson(1.7),5)); at_=0.
        for _ in range(m):
            q=float(np.clip(r*G.lognormal(-.25,.50),.008,.080)); o=G.uniform(0,99,3); el=G.uniform(1.,2.1); hi=q*G.uniform(.24,.50); at_+=G.normal(0,1.5)*r; b=p+w*at_+e*G.uniform(-.35,.55)*r; k=7 if q<.016 else 10 if q<.045 else 14; ph=G.uniform(0,6.28); tw=G.normal(0,.5); ca,sa=math.cos(tw),math.sin(tw); vs=[b+n*hi]
            for g,h in ((.40,.96),(.72,.74),(.93,.34),(1.03,-.35)):
                for j in range(k):
                    t=j*6.283/k+ph; x,y=math.cos(t),math.sin(t); f=g*(1+.42*mn.noise((o[0]+x*1.3,o[1]+y*1.3,o[2]))+.26*mn.noise((o[0]+x*3.1,o[1]+y*3.1,o[2]+7))*g); x,y=x*f*el,y*f; x,y=x*ca-y*sa,x*sa+y*ca; vs.append(b+w*x*q+e*y*q+n*hi*h*(1+.75*mn.noise((o[0]+x*2.6,o[1]+y*2.6,o[2]+3))))
            f=[(0,1+j,1+(j+1)%k,1+(j+1)%k) for j in range(k)]+[(1+i*k+j,1+(i+1)*k+j,1+(i+1)*k+(j+1)%k,1+i*k+(j+1)%k) for i in range(3) for j in range(k)]; V.append(np.array(vs)); F.append(np.array(f)+n0); A.append(np.full(len(vs),np.clip(hue+G.normal(0,.12),0,1))); n0+=len(vs)
    if V:
        v,f,a_=np.concatenate(V),np.concatenate(F),np.concatenate(A); a=v[f[:,0]]; nn=np.cross(v[f[:,1]]-a,v[f[:,2]]-a); up=np.array([0,0,1.]); f=f if (nn@up).mean()>0 else f[:,::-1]; emit(c,name,v,f,[mat],None,None,dict(a=a_),crease=179)
def masonry(c,mats,folder):
    for n in ST.walls():
        q=np.load(folder+n+'.npz'); v=q['v']; out=q['mi'].min()==0; ys=np.interp(v[:,1],[-5.6,-4.2,-3.2,-1.5,.5,2.5,4.5,6.2],[-.10,.40,.62,1.25,1.95,2.55,3.05,3.30])
        low=np.where(v[:,1]<-5.2,v[:,2]-.05,v[:,2]-ys); w=np.clip(.62-low*.75,0,.62)*(np.abs(v[:,0])>1.5)                                 # moss: just above the ground and the water
        soot=np.exp(-(((v[:,1]-1.9)/.50)**2+(np.minimum(v[:,2]-2.95,0)/.30)**2+(np.maximum(v[:,2]-2.95,0)/.60)**2))*(v[:,0]<-3.0)*(v[:,1]<5)*(np.abs(v[:,0])<3.95); vi=np.zeros(len(v),bool); vi[q['f'][q['mi']==1].ravel()]=True; w=np.where(vi,np.clip(soot,0,1),w)
        emit(c,'stone_'+n,v,q['f'],mats,q['mi'],None,dict(a=q['a'],sid=q['sid'],cav=q['cav'],wet=w),normals=q['n'])
def floor(c,W,iron):
    K=PK(PICS); N=Kit(); ed=1.085
    oil=lambda P:float(max(0,1.15-math.hypot((P[0]+2.45)/.95,(P[1]-1.75)/1.45)))*1.0; way=lambda P:float(np.clip(1.0-abs(abs(P[0])-2.0)/.75,0,1))
    y=FI+.02; i=0
    while y<1.50:                                                                  # planks across on both sides of the slip
        w=float(np.clip(G.normal(.225,.03),.16,.29)); w=1.50-y if 1.50-y-w<.14 else w
        for s in(-1,1):
            z=.9775+G.normal(0,.0012); e=ed+G.normal(0,.012); a=G.random(); nw=s>0 and i in(9,10)                                        # two planks have been renewed long ago
            K.bar((s*e,y+w/2,z),(s*3.84,y+w/2,z),w-G.uniform(.004,.011),.045,(0,0,1),4,bev=.004,seg=.28,rough=.0011,bow=.003,a=a if not nw else .98,cr=lambda P:max(oil(P),float(np.clip(1.4-abs(P[1]+5.6)*.9,0,.8))),wet=0.); P=K.V[-1]; tp=P[:,2]>.985; K.C[-1]=np.where(tp,np.clip(K.C[-1]+.30*np.array([way(q) for q in P])-.42*np.array([float(np.clip((abs(q[0])-3.35)/.4,0,1)) for q in P]),0,1),K.C[-1])
            nails(N,[(s*x,y+w*f,.9995+G.normal(0,.0006)) for x in(1.20,2.5,3.68) for f in(.25,.75)],(0,0,1),.0055,.0012)
        y+=w; i+=1
    while y<BI+.02:                                                                # behind the slip over the whole width, in two or three lengths
        w=float(np.clip(G.normal(.225,.03),.16,.29)); w=BI+.02-y if BI+.02-y-w<.14 else w; cu=[-3.84]+sorted(G.choice([-2.5,-1.2,0,1.2,2.5],1+int(G.random()<.35),replace=False).tolist())+[3.84]
        for x0,x1 in zip(cu[:-1],cu[1:]):
            z=.9775+G.normal(0,.0012); K.bar((x0+.002,y+w/2,z),(x1-.002,y+w/2,z),w-G.uniform(.004,.010),.045,(0,0,1),4,bev=.004,seg=.28,rough=.0011,bow=.003,cr=oil); P=K.V[-1]; K.C[-1]=np.where(P[:,2]>.985,np.clip(K.C[-1]+.22*np.array([float(np.clip(1.2-abs(q[1]-3.0)/1.1,0,1))*float(abs(q[0])<3.2) for q in P])-.42*np.array([float(np.clip((max(abs(q[0])-3.35,q[1]-4.5))/.45,0,1)) for q in P]),0,1),K.C[-1])
            nails(N,[(x,y+w*f,.9995+G.normal(0,.0006)) for x in(x0+.05,x1-.05,*[k for k in(-2.5,-1.2,0,1.2,2.5) if x0+.2<k<x1-.2]) for f in(.25,.75)],(0,0,1),.0055,.0012)
        y+=w
    dk=lambda P:float(np.clip(1.15-(P[2]-slip(P[1]))*1.6,0,.85)); gr=lambda P:float(np.clip(.55-(P[2]-.35)*1.1,0,.5))
    for s in(-1,1):                                                                # below them: beams, short posts, boards towards the slip
        K.bar((s*1.20,FI+.05,.865),(s*1.20,1.55,.865),.15,.17,(0,0,1),1,bev=.009,seg=.18,rough=.003,cr=dk,wet=gr)
        for x in(2.5,3.68): K.bar((s*x,FI+.05,.875),(s*x,BI,.875),.12,.15,(0,0,1),0,bev=.007,seg=.4)
        for y in(-4.95,-3.55,-2.15,-.75,.55): K.bar((s*1.19,y,.10),(s*1.19,y,.79),.15,.15,(-s,0,0),1,bev=.008,seg=.18,rough=.003,cr=dk,wet=gr)
        for y0,y1 in((-5.05,-2.17),(-2.13,.62),(.62,1.5)):
            z=.78
            while z>slip((y0+y1)/2)-.32: w=float(np.clip(G.normal(.17,.02),.13,.22)); K.bar((s*1.285,y0,z-w/2),(s*1.285,y1,z-w/2),w-.006,.03,(-s,0,0),5,bev=.003,seg=.4,rough=.0015,cr=dk,wet=gr); z-=w
    K.bar((-3.8,1.56,.875),(3.8,1.56,.875),.13,.16,(0,0,1),0,bev=.007,seg=.4)
    # the slip: sleepers, two rails with flat iron, planks between them and beside them
    dm=lambda P:float(np.clip(.95-(P[2]-.10)*1.05,0,1)); al=lambda P:float(np.clip(.92-max(P[2]+.05,0)*1.75-max(-.05-P[2],0)*.35,0,.85))                       # algae: thick at the water line, a hand above it only here and there
    for y in np.arange(1.15,-13.3,-.82): z=slip(y); K.bar((-1.12,y,z-.115),(1.12,y,z-.115),.17,.14,(0,0,1),1,bev=.010,seg=.2,rough=.004,bow=.008,cr=dm,wet=al)
    segs=((1.48,-2.0),(-2.0,-5.55),(-5.55,-9.4),(-9.4,-13.55))
    for y0,y1 in segs:
        for s in(-1,1): K.bar((s*.56,y0,slip(y0)+.0),(s*.56,y1,slip(y1)+.0),.125,.15,(0,0,1),1,bev=.008,seg=.2,rough=.002,cr=dm,wet=al)
    for x0,x1 in((-1.06,-.86),(-.855,-.64),(-.475,-.245),(-.24,-.005),(.0,.235),(.24,.475),(.64,.85),(.855,1.06)):
        y=1.485
        while y>-13.4:
            l=G.uniform(2.6,4.2); y2=max(y-l,-13.5); y2=-13.5 if y2<-12.6 else y2
            for a,b in([(y,y2)] if not(y>-5.6>y2) else [(y,-5.6),(-5.6,y2)]):
                if a-b<.03: continue
                if a<-8.6 and G.random()<.30: continue                                  # under water some have gone
                K.bar(((x0+x1)/2,a-.002,slip(a)-.0225),((x0+x1)/2,b+.002,slip(b)-.0225),abs(x1-x0)-.006,.045,(0,0,1),5,bev=.004,seg=.3,rough=.0016,bow=.004,cr=dm,wet=al)
                nails(N,[((x0+x1)/2+q*.06,yy,slip(yy)+.0005) for yy in np.arange(1.15,-13.3,-.82) if b<yy<a for q in(-1,1)],(0,0,1),.0055,.0012)
            y=y2-.004
    for s in(-1,1):
        for y0,y1 in segs: a,b=np.array([s*.56,y0-.01,slip(y0)+.0785]),np.array([s*.56,y1+.01,slip(y1)+.0785]); d=unit(b-a); N.box((a+b)/2,(.055,np.linalg.norm(b-a),.008),np.stack([[1,0,0],d,np.cross([1,0,0],d)],1),.0022,2,a=G.random()); [N.lathe(a+(b-a)*f+[0,0,.0035],(0,0,1),[(0,.009),(.0025,.008),(.0038,.004),(.004,0)],14,1,.4) for f in np.arange(.06,1,.12)]
    for s in(-1,1):                                                                # a step at the gate from the slip to the floor
        x=s*.955; zs=.752; [K.bar((x,y,slip(y)-.004),(x,y,zs-.045),.245,.05,(0,1,0),1,bev=.006,seg=.2,rough=.0025,cr=.5,wet=.12) for y in(-4.72,-4.18)]; [K.bar((x+q*.068,-4.86,zs-.0225),(x+q*.068,-4.04,zs-.0225),.130,.045,(0,0,1),5,bev=.006,seg=.2,rough=.0016,cr=lambda P:float(np.clip(1.1-abs(P[1]+4.45)/.35,0,.8)),wet=.12) for q in(-1,1)]; nails(N,[(x+q*.068+e*.035,y,zs+.0006) for q in(-1,1) for e in(-1,1) for y in(-4.72,-4.18)],(0,0,1),.0055,.0014)
    puk(c,'floor',K,W); pum(c,'floor_iron',N,[iron['nail'],iron['rust'],iron['rail']],cav=lambda v:np.where((np.abs(np.abs(v[:,0])-.56)<.03)&(v[:,1]>-6.5),.8,.5))
def wing(c,W,iron,left):
    """one wing of the gate. Zero point: its hinge line at the height of the lake; closed it reaches to the middle, left = the western one"""
    K=PK(PICS); N=Kit(); s=1 if left else -1; w0,w1=.055,GH['w']-.004; z0,z1=GH['z0'],GH['z1']; yb=.045; u=w0; n=np.array([0,-1.,0]); js=[]; wd=(.235,.215,.250,.225,.240,.246) if left else (.246,.225,.240,.250,.205,.245); k=(w1-w0)/sum(wd)
    wt=lambda P:float(np.clip(.80-(P[2]-z0)*.85,.05,.8)); dm=lambda P:float(np.clip(.95-(P[2]-z0)*1.5,0,.9))
    for i,q in enumerate(wd):                                                      # boards; their lower ends are eaten by water and ice
        w=q*k; c0=G.uniform(0,9); K.bar((s*(u+w/2),yb,z0+abs(G.normal(0,.012))),(s*(u+w/2),yb,z1+G.normal(0,.004)),w-G.uniform(.004,.007),.030,n,3,bev=.003,seg=.30,rough=.0011,bow=.004,wet=wt,cr=dm,mid=2,cut=(lambda x,c0=c0:.014*math.sin(x*3+c0)+.010*math.sin(x*8+c0*2)-.012,None)); js.append(u+w/2); u+=w
    yi=yb+.015+.0225
    for z in(z0+.27,(z0+z1)/2+.04,z1-.27): K.bar((s*.125,yi,z),(s*(w1-.035),yi,z),.135,.045,(0,1,0),2,bev=.005,seg=.25,rough=.0014,cr=dm); [nails(N,[(s*x,yi+.0225,z+q) for q in(-.035,.035)],(0,1,0),.006,.003) for x in js]; [nails(N,[(s*x,yb-.015,z+q) for q in(-.04,.04)],n,.006,.003) for x in js]
    for a,b in((z0+.34,(z0+z1)/2-.03),((z0+z1)/2+.11,z1-.34)): K.bar((s*.16,yi,a),(s*(w1-.12),yi,b),.125,.043,(0,1,0),2,bev=.005,seg=.25,rough=.0014,cr=dm)
    for z in(z0+.27,z1-.27):                                                       # long hinges, forged, with a point like a leaf
        U=np.array([.0,.05,.3,.62,.80,.84,.89,.94]); h=np.array([.026,.026,.024,.020,.016,.026,.022,.002]); P=[(s*a,q) for a,q in zip(U,h)]; v=np.array([[p[0],yb-.0155-t,z+sg*p[1]] for t in(0,.0055) for p in P for sg in(-1,1)]); m=len(U); q=[]
        for i in range(m-1): a=2*i; b=a+2*m; q+=[(b,b+1,b+3,b+2),(a,b,b+2,a+2),(a+1,a+3,b+3,b+1)]
        q=[t if not left else t[::-1] for t in q]; N.add(v,q,1,G.random()); N.cyl((0,0,z-.045),(0,0,z+.045),.0165,20,m=1); N.box((s*.022,.012,z),(.046,.024,.088),None,.003,1); [N.lathe((s*x,yb-.021,z),(0,-1,0),[(0,.013),(.004,.0125),(.008,.008),(.0095,0)],16,1) for x in(.12,.36,.58,.74)]
    if left:                                                                       # staple for the padlock, the sign and a ring
        x=GH['w']-.075; N.box((s*x,yb-.018,1.46),(.055,.006,.10),None,.0015,1); N.tube(np.array([(s*x,yb-.020,1.482),(s*x,yb-.052,1.480),(s*x,yb-.060,1.470),(s*x,yb-.052,1.460),(s*x,yb-.020,1.458)]),.0055,14,m=1); nails(N,[(s*x+a,yb-.021,1.46+b) for a in(-.018,.018) for b in(-.04,.04)],n,.005,.0025,1)
    else:                                                                          # the hasp: a new one, screwed on over the shadow of the old one
        x=GH['w']-.045; N.box((s*(x-.062+.0),yb-.0185,1.47),(.085,.0045,.045),None,.0012,3); [N.cyl((s*(x-.015),yb-.022,1.47+q),(s*(x-.015),yb-.022,1.47+q+.014),.0045,14,m=3) for q in(-.0215,-.007,.0075)]; N.box((s*(GH['w']+.028),yb-.030,1.47),(.172,.004,.040),None,.0012,3); [N.lathe((s*(x-.10+a),yb-.0207,1.47+b),(0,-1,0),[(0,.0055),(.0016,.005),(.0022,.002),(.0022,0)],14,3) for a in(.012,.062) for b in(-.014,.014)]
    N.lathe((s*(GH['w']-.17),yb-.015,1.30),(0,-1,0),[(0,.024),(.004,.024),(.006,.020),(.012,.012),(.018,.010),(.018,0)],20,1); t=np.linspace(0,6.283,29); N.tube(np.stack([s*(GH['w']-.17)+.040*np.sin(t),yb-.036+0*t,1.255+.045*np.cos(t)],1)[:-1],.0055,12,m=1,close=True)
    if not left:                                                                   # inside: an iron bar that once held the gate, hanging down now
        N.box((s*(w1-.05),yi+.028,1.62),(.05,.008,.08),None,.002,1); N.cyl((s*(w1-.05),yi+.030,1.62),(s*(w1-.05),yi+.052,1.62),.011,16,m=1); N.box((s*(w1-.045),yi+.046,1.30),(.034,.010,.70),rot3((0,1,0),.05),.002,1)
    puk(c,'wing',K,W); pum(c,'wing_iron',N,[iron['nail'],iron['rust'],iron['rail'],iron['new']],cav=lambda v:np.where((np.abs(v[:,2]-1.255)<.07)&(np.abs(np.abs(v[:,0])-(GH['w']-.17))<.07),.75,.5)); return K
def rot3(ax,a):
    ax=unit(ax); c,s=math.cos(a),math.sin(a); x,y,z=ax; return np.array([[c+x*x*(1-c),x*y*(1-c)-z*s,x*z*(1-c)+y*s],[y*x*(1-c)+z*s,c+y*y*(1-c),y*z*(1-c)-x*s],[z*x*(1-c)-y*s,z*y*(1-c)+x*s,c+z*z*(1-c)]])
STX=(2.98,4.26); STY=(-5.80,-14.30); STZ=.52; APZ=.42
def stage(c,W,iron):
    """landing stage beside the slip: logs driven into the ground of the lake, beams, planks across; and the planks from it to the slip"""
    K=PK(PICS); N=Kit(); g=np.random.default_rng(77); al=lambda P:float(np.clip(.95-abs(P[2]+.08)*1.6,.10,.85)); dm=lambda P:float(np.clip(1.0-(P[2]-.02)*1.5,.12,1)); x0,x1=STX
    ys=np.linspace(STY[0]-.35,STY[1]+.30,5)
    for i,y in enumerate(ys):
        gz=float(np.interp(y,[-13.5,-11.5,-9.5,-7.5,-6,-5],[-1.5,-1.15,-.8,-.5,-.35,-.1]))
        for s,x in((-1,x0+.13),(1,x1-.13)): up=(.98+g.uniform(-.06,.10)) if (i in(2,4) or (i==0 and s>0)) else STZ-.055; K.pole((x+g.normal(0,.02),y+g.normal(0,.02),gz-.9),(x+g.normal(0,.03),y+g.normal(0,.03),up),.098,.088,1,28,.20,.0032,.006,wet=al,cr=dm,round_=.012)
        K.bar((x0-.02,y+.135,STZ-.215),(x1+.02,y+.135,STZ-.215),.13,.16,(0,0,1),1,bev=.009,seg=.2,rough=.003,wet=al,cr=dm); [N.lathe((x,y+.203,STZ-.215),(0,1,0),[(0,.020),(.003,.020),(.004,.012),(.013,.0115),(.0145,.008),(.015,0)],6 if g.random()<.5 else 18,1) for x in(x0+.13,x1-.13)]
        if i in(1,3): K.bar((x0+.15,y-.10,-.02),(x1-.15,y-.10,STZ-.17),.10,.05,(0,-1,0),1,bev=.006,seg=.25,rough=.002,wet=al,cr=dm)
    for x in(x0+.20,(x0+x1)/2,x1-.20): K.bar((x,STY[0],STZ-.0925),(x,STY[1],STZ-.0925),.11,.095,(0,0,1),1,bev=.008,seg=.25,rough=.003,wet=al,cr=dm)
    y=STY[0]; i=0
    while y>STY[1]+.05:
        w=float(np.clip(g.normal(.165,.02),.12,.21)); post=[q for q in ys if abs(y-w/2-q)<w/2+.10]; i+=1
        if i==31: y-=w+.012; continue                                                 # one plank is missing
        a,b=x0-g.uniform(-.01,.05),x1+g.uniform(-.01,.05); mw=lambda P,w0=g.uniform(.05,.42):w0+(.22 if P[0]<x0+.12 or P[0]>x1-.12 else 0)
        if post and any(k in(2,4) or k==0 for k in [int(np.argmin(abs(ys-post[0])))]): a=x0+.245 if int(np.argmin(abs(ys-post[0]))) in(2,4) else a; b=x1-.245
        K.bar((a,y-w/2,STZ-.0225+g.normal(0,.002)),(b,y-w/2,STZ-.0225+g.normal(0,.002)),w-g.uniform(.008,.016),.045,(0,0,1),5,bev=.005,seg=.22,rough=.0018,bow=.006,wet=mw,cr=lambda P:.30,a=.97 if i in(12,13) else None); P=K.V[-1]; K.C[-1]=np.where(P[:,2]>STZ-.008,np.clip(K.C[-1]+.25*np.clip(1-np.abs(P[:,0]-(x0+x1)/2)/.4,0,1),0,1),K.C[-1]); nails(N,[(x,y-w*f,STZ+.0008) for x in(x0+.20,(x0+x1)/2,x1-.20) for f in(.28,.72)],(0,0,1),.0055,.0014); y-=w
    # planks to the slip, on two bearers; the wing of the gate swings over them
    y=-5.79; xs=(1.10,x0-.012)
    for x in(1.32,2.02,2.74): K.bar((x,-5.76,APZ-.105),(x,-6.98,APZ-.105),.12,.12,(0,0,1),1,bev=.008,seg=.25,rough=.003,wet=al,cr=dm); K.pole((x,-6.86,-1.0),(x,-6.86,APZ-.165),.075,.070,1,24,.2,.003,.004,wet=al,cr=dm)
    for w in(.235,.215,.245,.225,.24): K.bar((xs[0]+g.normal(0,.01),y-w/2,APZ-.0225),(xs[1]-abs(g.normal(0,.006)),y-w/2,APZ-.0225),w-.010,.045,(0,0,1),5,bev=.005,seg=.25,rough=.0016,bow=.005,wet=.30,cr=.4); nails(N,[(x,y-w*f,APZ+.0008) for x in(1.32,2.02,2.74) for f in(.28,.72)],(0,0,1),.0055,.0014); y-=w
    K.bar((x0-.03,-5.80,APZ+.028),(x0-.03,-6.98,APZ+.028),.05,.09,(-1,0,0),5,bev=.005,wet=.35,cr=.4)
    # a way of planks from the bank to the stage, for those who come on foot; a rail on the side of the water
    p0,p1=np.array([4.13,-6.99,STZ+.049]),np.array([6.66,-2.96,.615]); d=unit(p1-p0); nr=unit(np.cross(d,[0,0,1.])); L=np.linalg.norm(p1-p0); f=lambda l,a,h:p0+d*l+nr*a+np.array([0,0,h])
    for q,a,b in((-.245,.0,L-.10),(.0,-.14,L+.05),(.245,.08,L-.02)): K.bar(f(a,q,-.0225),f(b,q,-.0225),.232,.045,(0,0,1),5,bev=.006,seg=.25,rough=.0022,bow=.010,wet=lambda P:.42,cr=.30); [nails(N,[f(l,q+e*.07,.0008) for e in(-1,1)],(0,0,1),.0055,.0014) for l in(1.42,2.92)]
    for l,gz in((1.42,-.62),(2.92,-.40)):
        for e in(-1,1): up=1.52 if e>0 else .50; K.pole(f(l,e*.43,0)*[1,1,0]+[0,0,gz-.5],f(l,e*.43,0)*[1,1,0]+[0,0,up],.062 if e>0 else .070,.052 if e>0 else .066,1,22,.18,.0026,.008,wet=al,cr=dm,round_=.010)
        K.bar(f(l,-.50,-.105),f(l,.50,-.105),.11,.10,(0,0,1),1,bev=.008,seg=.2,rough=.0025,wet=al,cr=dm)
    K.pole(f(.92,.43,.93),f(3.62,.43,.90),.040,.034,1,20,.16,.0020,.018,wet=lambda P:.30,round_=.010); K.bar(f(L-.03,-.48,-.105),f(L-.03,.48,-.105),.20,.12,(0,0,1),1,bev=.012,seg=.2,rough=.004,wet=lambda P:.55,cr=.6)
    # iron: a ring to moor, a ladder into the water, an old tyre is a scan (see st_boathouse.py)
    for y in(ys[1]+.35,ys[3]+.35):
        N.lathe((x0-.055,y,STZ-.09),(-1,0,0),[(0,.045),(.006,.045),(.009,.040),(.010,.016),(.022,.014),(.026,.010),(.027,0)],24,1); t=np.linspace(0,6.283,33); N.tube(np.stack([x0-.082+.012*np.cos(t),y+.055*np.sin(t),STZ-.145+.055*np.cos(t)],1)[:-1],.0075,14,m=1,close=True)
    xl=x1+.045
    for s in(-1,1): P=[(xl-.36,-11.9+s*.20,STZ+.012),(xl-.05,-11.9+s*.20,STZ+.012),(xl,-11.9+s*.20,STZ-.035),(xl,-11.9+s*.20,-.95)]; N.tube(np.array([P[0],(xl-.09,-11.9+s*.20,STZ+.012),(xl-.05,-11.9+s*.20,STZ+.008),(xl-.012,-11.9+s*.20,STZ-.012),P[2],(xl,-11.9+s*.20,STZ-.09),(xl,-11.9+s*.20,-.3),P[3]]),.015,16,m=1); N.box((xl-.33,-11.9+s*.20,STZ+.004),(.07,.06,.008),None,.002,1)
    for z in(.30,.05,-.20,-.45,-.70): N.cyl((xl,-12.09,z),(xl,-11.71,z),.0115,16,m=1)
    puk(c,'stage',K,W); pum(c,'stage_iron',N,[iron['nail'],iron['rust']],wet=lambda v:np.zeros(len(v)))
def ground_patch(c,mat):
    """the ground beside and behind the walls: scree, old leaves and moss lie in the gap to the rock. It dives into the hill on its outer side"""
    from mathutils import noise as mn
    import st_boathouse_hill as HL
    pts,o=HL.way(.16); r=np.r_[0,.10,.22,.36,.52,.70,.9,1.12,1.36,1.62,1.9,2.2]; X=np.zeros((len(r),len(pts),3)); La=np.zeros((len(r),len(pts),8))
    for j,(p,q) in enumerate(zip(pts,o)):
        for i,t in enumerate(r):
            x=p+q*t; n1=mn.noise((x[0]*.9,x[1]*.9,1.))+.5*mn.noise((x[0]*2.3,x[1]*2.3,4.)); n2=mn.noise((x[0]*7,x[1]*7,2.)); X[i,j]=(x[0],x[1],HL.strip(p,q,t,n1,n2)); g_=float(np.clip(.55+.9*n1-.4*t,0,1)); La[i,j]=(0,0,.0,g_,-float(np.clip(.95-g_*.7,0,1)),float(np.clip(.25-n1*.6,0,.4)),0,float(np.clip(.75-t,0,.6)))
    ny,nx=X.shape[:2]; i=np.arange(nx*ny).reshape(ny,nx); f=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); v=X.reshape(-1,3); a=v[f[:,0]]; nn=np.cross(v[f[:,1]]-a,v[f[:,2]]-a); f=f if nn[:,2].mean()>0 else f[:,::-1]; at=dict(zip(('lane','quay','rock','gravel','mead','path','edge','wet'),La.reshape(-1,8).T)); emit(c,'ground',v,f,[mat],None,None,at,crease=179); return X
