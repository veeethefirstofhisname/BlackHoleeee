"""what lies, stands and hangs in the gallery: rails and sleepers, timber sets, arches of old rails, cables, lamps, boards in the wet part, loose stones, marks, and in the side chamber the tipping wagon and its track. All places in the frame of the gallery models (MG)"""
from st_gallery_base import *
from st_gallery_wood import Wood
import st_gallery_tube as TB
RAIL=np.array([(-.026,0),(.026,0),(.026,.005),(.0065,.011),(.0045,.016),(.0045,.043),(.013,.049),(.0135,.059),(.0095,.065),(-.0095,.065),(-.0135,.059),(-.013,.049),(-.0045,.043),(-.0045,.016),(-.0065,.011),(-.026,.005)]); BASE=.012
RS,RE=10.62,308.6                                                                        # the rails begin behind the door and end before the siding
settle=lambda u,s:BASE+.010*fbm(np.asarray(u,float),0*np.asarray(u,float)+s*3.3,0.,scale=3.1,oct=2,seed=701)
def seat(u,n,h=0.): """frame (right, ahead, up) at a place beside the line, seen from MG"""; return inv(MG,WAY.M(u,n,h))
def _merge(K,s): return K
def track(K,W_,a,b,seed=1):
    """rails with their joints and plates, spikes (kit) and sleepers (wood) between two metres"""
    g=np.random.default_rng(700+int(a)); a,b=max(a,RS),min(b,RE)
    if b<=a: return
    for s in(-1,1):
        J=np.arange(RS+(.0 if s<0 else 1.9),RE+5,5.0); J=np.r_[RS,J[J>RS+.5]]; J=np.r_[J[J<RE-.5],RE]
        for p,q in zip(J[:-1],J[1:]):
            x0,x1=max(p+.0035,a),min(q-.0035,b)
            if x1-x0<.05: continue
            u=np.linspace(x0,x1,max(int((x1-x0)/.42),1)+1); dip=.006*np.exp(-((u-p)/.4)**2)+.006*np.exp(-((u-q)/.4)**2); n=s*(TB.GAUGE+.0135)+.004*fbm(u,0*u+s,0.,scale=2.3,oct=2,seed=702); O=G(u,n,settle(u,s)-dip); R=WAY.right(u); loft(K,O[:,None]+R[:,None]*RAIL[None,:,:1]+Z3*RAIL[None,:,1:],0,0.)
            if a<=q<b and q<RE-.1:
                M=seat(q,s*(TB.GAUGE+.0135),settle(q,s)-.006)
                for e in(-1,1): K.box(times(M,(e*.0115,0,.030)),(.009,.34,.034),R=M[:,:3],bev=.002,m=0); [bolt(K,times(M,(e*.016,y,.030)),M[:,0]*e,.0065,.016 if e>0 else .022,0,.0115) for y in(-.125,-.055,.055,.125)]
    i0=int(np.ceil((a-RS-.2)/.655)); u=RS+.2+.655*i0
    while u<b-.05:
        r=np.random.default_rng(9000+i0); i0+=1; u0=u+r.normal(0,.022); u+=.655
        if r.random()<.035: continue
        e=r.normal(0,.016,2); w=r.uniform(.115,.165); z=-.046+r.normal(0,.004); l=r.uniform(.45,.52); W_.beam(G(u0-e[0],-l,z),G(u0+e[0],l+r.uniform(-.03,.05),z),w,.112,Z3,.012,1.5,.62,np.clip(np.interp(u0,*TB.WET)+.12,0,1),.05,.12,0.,.05)
        for s in(-1,1):
            for d in(-1,1):
                if r.random()<.06: continue
                M=seat(u0+d*r.uniform(.018,.034),s*(TB.GAUGE+.0135)+d*.031,.016+r.uniform(0,.005)); K.box(times(M,(-d*.006,0,.006)),(.026,.017,.010),R=M[:,:3],bev=.002,m=0)
# ---- timber sets
def _sets():
    out=[]
    for a,b in TB.TIMBER:
        g=np.random.default_rng(int(a)); u=a+.75
        while u<b-.7: out.append(u); u+=g.uniform(1.22,1.42)
    return np.array(out)
U_SETS=_sets(); POST=(1.085,.985,2.13,.096)                                               # posts: foot, head, height, radius
def sets(W_,St,a,b):
    """posts, caps, wedges and the poles behind them. St: collects places for stones that lie on the poles"""
    U=U_SETS[(U_SETS>=a-.01)&(U_SETS<=b+.01)]; U=[u for u in U if any(p<u<q for p,q in TB.TIMBER)]
    for i,u in enumerate(U):
        g=np.random.default_rng(int(u*100)); wet=float(np.interp(u,*TB.WET)); mo_=.10+.25*wet; lean=g.normal(0,.02,2)
        for s in(-1,1): k=0 if s<0 else 1; W_.log(G(u+lean[k],s*(POST[0]+g.normal(0,.012)),-.16),G(u+lean[k]*.2,s*POST[1],POST[2]),POST[3]*g.uniform(.95,1.10),None,22,.006,g.choice([0.,.6],p=[.7,.3]),.40,wet*.8+.1,mo_)
        r=g.uniform(.095,.112); W_.log(G(u,-1.27,POST[2]+r*.97),G(u+g.normal(0,.01),1.27,POST[2]+r*.97),r,r*.95,22,.004,g.choice([0.,.7],p=[.6,.4]),.36,wet*.8+.1,mo_)
        for s in(-1,1): W_.beam(G(u-.10,s*1.10,POST[2]+2*r+.028),G(u+.13,s*1.05,POST[2]+2*r+.022),.09,.05,Z3,.004,1.,.35,wet*.6,mo_)
        if i+1<len(U) and U[i+1]-u<1.8:
            v=U[i+1]; n=-1.04
            while n<1.05:
                rr=g.uniform(.034,.054); w=g.uniform(.12,.21)
                if g.random()>.09: W_.log(G(u-g.uniform(.08,.26),n,POST[2]+2*r+rr*.9),G(v+g.uniform(.08,.26),n+g.normal(0,.02),POST[2]+2*r+rr*.9+g.normal(0,.006)),rr,rr*g.uniform(.72,.95),11,.010,0.,.38,wet*.9+.05,mo_*1.2,step=.2)
                if g.random()<.40: St.append((*G(g.uniform(u+.1,v-.1),n+w/2,POST[2]+2*r+2*rr+.012),g.uniform(.8,1.9)))
                n+=w
            for s in(-1,1):
                h=.34
                while h<1.98:
                    if g.random()<.62: rr=g.uniform(.030,.046); q=lambda h:POST[0]+(POST[1]-POST[0])*(h+.16)/(POST[2]+.16)+POST[3]+rr+.006; W_.log(G(u-g.uniform(.06,.2),s*q(h),h),G(v+g.uniform(.06,.2),s*q(h),h+g.normal(0,.035)),rr,rr*.86,10,.008,0.,.40,wet*.9+.05,mo_*1.3,step=.22)
                    h+=g.uniform(.16,.27)
# ---- arches of bent rails
ARCH=TB.Prof(.932,1.15,2.135,.22); A0,A1=170.75,195.4
U_ARCH=np.arange(A0,A1,1.06)
def arches(K,W_,Sh,a,b):
    """arches of old rails with their foot on a stone, tie rods, planks behind them, some corrugated iron. Sh: list of sheets (points n x m x 3)"""
    U=U_ARCH[(U_ARCH>=a-.01)&(U_ARCH<=b)]; s=np.linspace(0,ARCH.S,72); T=[ARCH.at(.55,False),ARCH.at(1.5,False),ARCH.S/2,ARCH.at(1.5,True),ARCH.at(.55,True)]
    for i,u in enumerate(U):
        g=np.random.default_rng(int(u*10)); O,N=TB.surf(ARCH,u,s); D=WAY.ahead(u); q=RAIL*1.16; loft(K,O[:,None]+D*q[None,:,:1]+N[:,None]*(.040-q[None,:,1:]),0,.02)
        for z,sd in((1.05,-1),(1.05,1)): k=ARCH.at(z,sd>0); P,N1=TB.surf(ARCH,u,k); M=np.c_[np.stack([D,N1,np.cross(D,N1)],1),P]; [K.box(times(M,(e*.012,.0,0)),(.009,.034,.42),R=M[:,:3],bev=.002,m=0) for e in(-1,1)]; [bolt(K,times(M,(.016,0,y)),D,.007,.020,0,.0125) for y in(-.15,-.06,.06,.15)]
        if i+1==len(U): continue
        v=U[i+1]
        for t in T: P,_=TB.surf(ARCH,np.array([u,v]),np.array([t,t]),.004); pipe(K,P,.0085,8,0,.05)
        wet=float(np.interp(u,*TB.WET)); t=.42
        while t<ARCH.S-.40:
            w=g.uniform(.15,.23); side=min(t,ARCH.S-t)<1.35; k=t+w/2
            if g.random()>(.42 if side else .06): P,N1=TB.surf(ARCH,np.array([u-g.uniform(.05,.14),v+g.uniform(.05,.14)]),np.array([k,k+g.normal(0,.012)]),.040+.016+g.uniform(0,.006)); W_.beam(P[0],P[1],w-.012,g.uniform(.026,.034),N1.mean(0),.003,1.,.40,wet*.9+.05,.25,.16,g.normal(0,.004),.02)
            t+=w+g.uniform(.004,.03)
    for c in((179.4,1.9),(184.7,2.1),(187.0,2.0)):
        if not(a<=c[0]<b): continue
        t=np.arange(0,1.72,.0095); u=np.linspace(c[0],c[0]+c[1],7); U_,T_=np.meshgrid(u,t,indexing='ij'); x=.0095*np.sin(T_/.0762*2*np.pi)+.012*fbm(U_.ravel(),T_.ravel(),0*U_.ravel(),scale=.6,oct=3,seed=711).reshape(U_.shape); S_=ARCH.S/2-.86+T_; P,N1=TB.surf(ARCH,U_.ravel(),S_.ravel(),.108+x.ravel()); Sh.append((P.reshape(*U_.shape,3),N1.reshape(*U_.shape,3)))
# ---- cable on hooks
HC=1.74
def _hooks():
    """where the cable is held: metre, place on the wall, direction away from it"""
    out=[]; g=np.random.default_rng(77); u=9.6
    while u<309.2:
        k=next((c for a,b,c in TB.SEC if a<=u<b),'cast')
        if k=='sets':
            q=U_SETS[(U_SETS>u-.35)&(U_SETS<u+1.6)]
            if len(q): u=q[0]; h=HC; n=POST[0]+(POST[1]-POST[0])*(h+.16)/(POST[2]+.16)-POST[3]*1.02; out.append((u,G(u,-n,h),WAY.right(u))); u=u+.4; continue
        if k=='arches':
            q=U_ARCH[(U_ARCH>u-.3)&(U_ARCH<u+1.4)]
            if len(q): u=q[0]; P,N=TB.surf(ARCH,u,ARCH.at(1.5,False),-.036); P=P+Z3*(HC-1.5); P,N=TB.surf(ARCH,u,ARCH.at(1.62,False) if ARCH.a>1.62 else np.interp(HC,*(lambda q_:(ARCH(q_)[1],q_))(np.linspace(0,ARCH.S/2,400))),-.036); out.append((u,P,-N)); u=u+.4; continue
        P,N,_,_=TB.wall(u,HC,False); out.append((u,P,N)); u+=g.uniform(1.15,1.45)
    return out
_HK=[]
def hooks():
    if not _HK: _HK.extend(kept('hooks',_hooks,'2',inspect_(TB._depth),inspect_(_hooks)))
    return _HK
def inspect_(f): import inspect; return inspect.getsource(f)
CHAMBER=(TB.CH-1.25,TB.CH+1.25)
def cable(K,a,b):
    """hooks (0) and two cables (1): the lead covered one for the lamps and a thin one below it"""
    H_=hooks(); U=np.array([h[0] for h in H_]); i0=max(np.searchsorted(U,a)-1,0); i1=min(np.searchsorted(U,b)+1,len(U)); g=np.random.default_rng(5+int(a)); P1,P2=[],[]
    for j in range(i0,i1):
        u,P,n=H_[j]; n=np.array([n[0],n[1],0.])/np.hypot(n[0],n[1]); c=P+n*.070; r=np.random.default_rng(int(u*50))
        if a<=u<b: pipe(K,[P-n*.05,P+n*.030,P+n*.052-Z3*.016,P+n*.070-Z3*.022,P+n*.088-Z3*.014,P+n*.094+Z3*.012],.0055,9,0,.05); K.cyl(P-n*.02,P+n*.006,.018,12,m=0)
        if j+1<i1:
            v,Q,m=H_[j+1]; m=np.array([m[0],m[1],0.])/np.hypot(m[0],m[1]); d=Q+m*.070; l=np.linalg.norm(d-c); k=max(int(l/.13),3); t=np.linspace(0,1,k+1)[:-1]; s1=(.030+.030*r.random())*(l/1.3)**2; s2=(.05+.10*r.random())*(l/1.3)**2; W=lambda t,sg,dz,x:c*(1-t)[:,None]+d*t[:,None]+Z3*(dz-4*sg*t*(1-t))[:,None]+(n*(1-t)[:,None]+m*t[:,None])*x; P1.append(np.c_[u+(v-u)*t,W(t,s1,0*t,0.)]); P2.append(np.c_[u+(v-u)*t,W(t,s2,0*t-.018,-.012)])
    for P,r,k in((P1,.0135,10),(P2,.0042,6)):
        P=np.concatenate(P); e=np.clip(P[:,0],a,b); X=P[(P[:,0]>=a)&(P[:,0]<=b)]; at=lambda q:np.array([np.interp(q,P[:,0],P[:,i]) for i in(1,2,3)]); pts=np.concatenate([[at(a)] if P[0,0]<a else np.zeros((0,3)),X[:,1:],[at(b)] if P[-1,0]>b else np.zeros((0,3))]); pts=pts[np.r_[True,np.linalg.norm(np.diff(pts,axis=0),axis=1)>.004]]; pipe(K,pts,r,k,1,0.)
# ---- lamps
def _lamps():
    g=np.random.default_rng(12); u=12.6; out=[]; on=[1,0,1,1,0,1,0,1,1,0,1,0,0,1,1,0,1,0,1,0,1,1,0]
    while u<306: out.append((u,on[len(out)%len(on)])); u+=g.uniform(12.2,14.8)
    return out
LAMPS=[(u if not CHAMBER[0]-.3<u<CHAMBER[1]+.3 else CHAMBER[1]+.8,o) for u,o in _lamps()]; HL=1.93
def lamp_place(u):
    """place on the wall and direction in which it looks (level, a little down)"""
    P,N,_,_=TB.wall(u,HL,False); k=next((c for a,b,c in TB.SEC if a<=u<b),'cast')
    if k=='sets': i=np.abs(U_SETS-u).argmin(); u=U_SETS[i]; n=POST[0]+(POST[1]-POST[0])*(HL+.16)/(POST[2]+.16)-POST[3]*1.0; P,N=G(u,-n,HL),WAY.right(u)
    if k=='arches': i=np.abs(U_ARCH-u).argmin(); u=U_ARCH[i]; q=np.linspace(0,ARCH.S/2,400); P,N=TB.surf(ARCH,u,np.interp(HL,ARCH(q)[1],q),-.034); N=-N
    n=np.array([N[0],N[1],0.]); n/=np.linalg.norm(n); d=n*.94-Z3*.34; return P,d/np.linalg.norm(d)
def lamp(K,P,d,on):
    """an old lamp for wet rooms: cast base, thick glass, wire guard. Materials: 0 iron, 2 glass that glows, 3 glass that is dark"""
    x=np.cross(d,Z3); x/=np.linalg.norm(x); y=np.cross(x,d); t=np.linspace(0,2*np.pi,25)[:-1]; C=np.cos(t)[:,None]*x+np.sin(t)[:,None]*y; ring=lambda prof,m,a=.03:loft(K,np.array([P+d*z+C*r for r,z in prof]),m,a)
    ring([(.070,-.05),(.074,.004),(.074,.026),(.068,.034),(.062,.036),(.062,.052),(.058,.054),(.048,.054)],0); ring([(.050,.046),(.0515,.060),(.0515,.105),(.048,.128),(.038,.147),(.022,.159),(.006,.163)],2 if on else 3,0.)
    for q in np.arange(4)*np.pi/2+.4: c=math.cos(q)*x+math.sin(q)*y; pipe(K,[P+c*.064+d*.040,P+c*.066+d*.110,P+c*.058+d*.145,P+c*.036+d*.170,P+c*.0+d*.178],.0028,7,0,.1)
    pipe(K,np.array([P+(math.cos(q)*x+math.sin(q)*y)*.0665+d*.100 for q in np.linspace(0,2*np.pi,33)]),.0028,7,0,.1); K.cyl(P-y*.060+d*.012,P-y*.104+d*.012,.014,12,m=0); pipe(K,[P-y*.10+d*.012,P-y*.135+d*.016,P-Z3*.175+np.array([d[0],d[1],0])*.050],.0062,8,1); [bolt(K,P+x*s*.083+d*.004,d,.0045,.012,0,.0085) for s in(-1,1)]; [K.box(P+x*s*.080+d*.004,(.030,.030,.010),R=np.stack([x,d,y],1)[:,[0,2,1]],bev=.002,m=0) for s in(-1,1)]
# ---- boards over the water that always stands in the lowest part
DECK=(109.4,142.2); ZW=258.79
deck=lambda u:np.maximum(ZW-WAY.p(u)[...,2],.062)                                        # height of the boards above the line of the floor
def boards_(W_,a,b):
    a,b=max(a,DECK[0]),min(b,DECK[1])
    if b-a<.5: return
    for s in(-1,1):
        u=DECK[0]; i=0
        while u<DECK[1]:
            g=np.random.default_rng(int(u*7)+s+5); l=g.uniform(2.6,3.9); m=u+l/2; i+=1
            if a<=m<b: z=lambda q:deck(q)-.020+.0; n=s*.128+g.normal(0,.006,2); W_.beam(G(u+.01,n[0],z(u)+g.uniform(0,.006)),G(min(u+l,DECK[1]),n[1],z(min(u+l,DECK[1]))+g.uniform(0,.006)),g.uniform(.215,.240),.040,Z3,.005,1.2,.50,.75,.06,.18,-.008,.03)
            u+=l
    for u in np.arange(DECK[0]+.15,DECK[1],1.18):
        if a<=u<b: g=np.random.default_rng(int(u*13)); z=float(deck(np.array(u)))-.040; W_.beam(G(u,-.275,z-.030),G(u+g.normal(0,.02),.275,z-.030),.11,.058,Z3,.006,1.3,.6,.9,.05,.14); z>.13 and [W_.beam(G(u,s*.20,z-.062),G(u,s*.20,-.10),.10,.12,WAY.ahead(u),.006,1.,.6,.9,.05) for s in(-1,1)]
# ---- loose stones
def rubble(a,b):
    """pieces of rock at the foot of the walls and splinters: list of (points, triangles, layers a edge cav wet)"""
    B_=rocks(); S_=rocks_small(); P_=stone_pool(); out=[]; L=lambda u,g:(g.uniform(.30,.85),g.uniform(0,.2),g.uniform(.35,.8),float(np.clip(np.interp(u,*TB.WET)+.1,0,1))); u=a+.2; g=np.random.default_rng(800+int(a)); kind=next(c for p,q,c in TB.SEC if p<=(a+b)/2<q); tight=kind in('cast','stone')
    while u<b-.2:
        s=g.choice([-1,1]); r=g.uniform(.07,.17)*(1.7 if g.random()<.10 and not tight else 1.); n=s*g.uniform(.80,.98) if tight else s*g.uniform(.86,1.10)
        if not(CHAMBER[0]<u<CHAMBER[1] and s<0): h,_=TB.ground(np.array(u),np.array(n),False,False); put_rock(out,B_ if r>.15 else S_,g,G(u,n,float(h)),r,1.,.22,L(u,g))
        u+=g.exponential(.95 if tight else .34)+.04
    k=int((b-a)*(4 if tight else 15)); U=g.uniform(a+.05,b-.05,k); n=g.normal(0,1,k); n=np.sign(n)*np.clip(.62+.24*np.abs(n),.1,1.25 if not tight else 1.02); h,_=TB.ground(U,n,False,False); q=G(U,n,h+.004); lay=np.stack([g.uniform(.25,.9,k),g.uniform(0,.15,k),g.uniform(.3,.8,k),np.clip(np.interp(U,*TB.WET)+.1,0,1)],1); out.append(scatter(P_,q,g.uniform(.35,1.25,k),g,lay,.7)); return out
# ---- the chamber
XR=lambda x,a,h=0.:G(TB.CH+x,a,h)
def chamber_frame(x,a,h=0.,yaw=0.): return inv(MG,WAY.M(TB.CH+x,a,h,yaw))
WAGON=chamber_frame(.0,-3.62,.012+.065,-90.)
def stub(K,W_):
    """a short track into the chamber, the iron plate on which the wagons were turned"""
    a=np.linspace(-.66,-5.05,9)
    for s in(-1,1): O=XR(s*(TB.GAUGE+.0135),a,BASE); loft(K,O[:,None]+WAY.ahead(TB.CH)*RAIL[None,:,:1]+Z3*RAIL[None,:,1:],0,0.)
    [W_.beam(XR(-.47,q,-.045),XR(.49,q,-.045),.13,.11,Z3,.012,1.4,.6,.2,.05,.12) for q in np.arange(-.85,-5.2,-.66)]; M=chamber_frame(0,-.93); K.box(times(M,(0,0,.024)),(.50,1.05,.012),R=M[:,:3],bev=.003,m=0); [K.box(XR(s*(TB.GAUGE+.0135),-5.12,.10),(.09,.05,.17),R=M[:,:3],bev=.006,m=0) for s in(-1,1)]; W_.beam(XR(-.52,-5.17,.21),XR(.54,-5.17,.21),.17,.16,Z3,.01,1.2,.45,.2,.05)
def wagon():
    """tipping wagon for 60 cm gauge: frame, two axles, stands, the tub. x right, y along its track, z up, zero on top of the rails. Kit (0 rusty iron), and where the stones lie in it"""
    K=Kit(); g=np.random.default_rng(66); B_=lambda c,s,**k:K.box(c,s,bev=k.pop('bev',.003),m=0,**k)
    for s in(-1,1):
        S=[]; prof=np.array([(-.026,-.045),(.026,-.045),(.026,-.037),(-.018,-.037),(-.018,.037),(.026,.037),(.026,.045),(-.026,.045)])*[s,1]
        loft(K,np.array([[(s*.235+x,y,.345+z) for x,z in prof] for y in(-.80,-.40,0,.40,.80)]),0,.03)
        for y in(-.27,.27):                                                              # wheels and boxes
            t=np.linspace(0,2*np.pi,49)[:-1]; pr=np.array([(.020,.052),(.045,.052),(.050,.030),(.118,.018),(.126,.044),(.150,.046),(.152,-.010),(.156,-.014),(.176,-.018),(.176,-.030),(.126,-.032),(.118,-.012),(.050,-.024),(.045,-.045),(.020,-.045)]); C=lambda r,x:np.stack([0*t+s*(TB.GAUGE+.016+x),y+r*np.cos(t),.150+r*np.sin(t)],1); loft(K,np.array([C(r,x) for r,x in pr]+[C(*pr[0])]),0,np.repeat([.02]*4+[.06]*2+[.42]*3+[.1]*7,48),(False,False))
            B_((s*.235,y,.215),(.085,.13,.12),bev=.008); B_((s*.235,y,.285),(.05,.16,.035))
        B_((0,s*.78,.345),(.50,.05,.09)); K.box((0,s*.835,.345),(.30,.055,.15),bev=.016,m=0); K.cyl((0,s*.80,.345),(0,s*.905,.345),.020,12,m=0); t=np.linspace(-.3,4.4,18); pipe(K,np.stack([.036*np.cos(t),0*t+s*.905,.345-.030+.036*np.sin(t)],1),.0085,8,0,.1)
        # stands with the curved track on which the tub rolls
        y=s*.615
        for q in(-1,1): loft(K,np.array([[(q*x0+dx,y+dy,z0) for dx,dy in((-.022,-.005),(.022,-.005),(.022,.005),(-.022,.005))] for x0,z0 in((.225,.39),(.33,.74))]),0,.03); loft(K,np.array([[(q*x0+dx,y+dy,z0) for dx,dy in((-.018,-.005),(.018,-.005),(.018,.005),(-.018,.005))] for x0,z0 in((.06,.39),(.24,.735))]),0,.03)
        t=np.linspace(-.40,.40,15); pipe(K,np.stack([t,0*t+y,.725+.10*np.abs(t/.40)**2.2],1),.013,10,0,.3); B_((0,y,.395),(.52,.05,.012))
    for y in(-.27,.27): K.cyl((-.30,y,.150),(.30,y,.150),.024,16,m=0,a=.05)
    # the tub: two skins with dents
    Q=np.array([(-.575,1.175),(-.520,1.03),(-.470,.905),(-.330,.715),(-.185,.560),(-.100,.500),(0,.480),(.100,.500),(.185,.560),(.330,.715),(.470,.905),(.520,1.03),(.575,1.175)]); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; q=np.linspace(0,d[-1],58); q2=CubicSpline(d,Q,axis=0)(q); T=np.gradient(q2,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True); Nn=np.stack([-T[:,1],T[:,0]],1); y=np.linspace(-.585,.585,31); Y,I=np.meshgrid(y,np.arange(58),indexing='ij')
    for inn in(0,1):
        X=q2[I]+Nn[I]*(.0045 if inn else 0.); P=np.stack([X[...,0],Y,X[...,1]],-1); w=fbm(P[...,0].ravel(),P[...,1].ravel(),P[...,2].ravel()*0+1,scale=.28,oct=3,seed=67).reshape(Y.shape)*.011*ss(0,.12,.585-np.abs(Y))*ss(0,.15,np.minimum(q[I],d[-1]-q[I])); P[...,0]+=w*Nn[I][...,0]; P[...,2]+=w*Nn[I][...,1]; f=gridf(31,58); f=facing(P.reshape(-1,3),f,np.stack([Nn[I][...,0],0*Y,Nn[I][...,1]],-1).reshape(-1,3)*(1 if inn else -1)); K.add(P.reshape(-1,3),np.c_[f,f[:,2]],0,np.where(np.minimum(q[I],d[-1]-q[I])<.02,.25,.02).ravel())
    c=np.array([0,1.02])
    for s in(-1,1):
        for inn in(0,1):
            k=np.linspace(0,1,9); P=np.array([[(c[0]+(a[0]-c[0])*e,s*(.585-(.0045 if inn else 0.))+0*e,c[1]+(a[1]-c[1])*e) for a in q2] for e in k]).reshape(-1,3); P[:,1]+=s*.010*fbm(P[:,0],P[:,2],0*P[:,0]+s,scale=.35,oct=3,seed=68)*np.repeat(ss(1,.7,k),58); f=facing(P,gridf(9,58),np.array([0,s*(-1. if inn else 1.),0])); K.add(P,np.c_[f,f[:,2]],0,.02)
            t=np.linspace(0,1,9); top=np.stack([q2[0,0]*(1-t)+q2[-1,0]*t,0*t+s*(.585-(.0045 if inn else 0.)),0*t+1.175],1); low=np.stack([0*t,top[:,1],0*t+1.02],1); V=np.concatenate([top,low]); f=facing(V,gridf(2,9),np.array([0,s*(-1. if inn else 1.),0])); K.add(V,np.c_[f,f[:,2]],0,.02)
        pipe(K,[(-.578,s*.588,1.172),(-.2,s*.590,1.176),(.2,s*.590,1.176),(.578,s*.588,1.172)],.0125,10,0,.35); pipe(K,[(s*.578,-.59,1.172),(s*.582,-.2,1.170),(s*.580,.2,1.174),(s*.578,.59,1.172)],.0125,10,0,.35); pipe(K,np.stack([q2[8:-8,0]*1.012,0*q2[8:-8,0]+s*.594,q2[8:-8,1]-.004],1),.009,8,0,.1)
        [K.cyl((x,s*.590,.80),(x,s*.640,.80),.032,20,m=0,a=.3) for x in(-.13,.13)]
    return K
def heap(n=230,seed=9):
    """broken rock in the tub: points, triangles, layers a edge cav wet (seen from the wagon)"""
    g=np.random.default_rng(seed); P_=rocks_small(); out=[]
    for i in range(n): y=g.uniform(-.50,.50); x=g.uniform(-.44,.44); top=.985+.09*(1-(x/.5)**2)*(1-(y/.6)**2)-.05*abs(x); z=top-g.uniform(0,.10); s=g.uniform(.09,.21); v,f=P_[g.integers(len(P_))]; q,_=np.linalg.qr(g.normal(size=(3,3))); out.append((v*s@q.T+[x*.92,y,z],f,np.tile([g.uniform(.3,.8),.1,g.uniform(.4,.8),.2],(len(v),1))))
    return join(out)
def props(W_):
    """a pile of spare posts against the right wall of the chamber, a bench of planks"""
    g=np.random.default_rng(31); k=0
    for row,m in((0,5),(1,4),(2,2)):
        for i in range(m): r=g.uniform(.075,.098); x=1.98-.19*i-.095*row; z=.085+.165*row; W_.log(XR(x+g.normal(0,.01),-2.75-g.uniform(0,.2),z),XR(x+g.normal(0,.01),-5.0-g.uniform(0,.35),z+g.normal(0,.006)),r,r*.9,20,.004,0.,.34,.12,.18)
    for q in(-2.55,-3.75): [W_.beam(XR(-1.98+s*.0,q,.0),XR(-1.98,q,.44),.11,.11,None,.004,1.,.4,.1,.1) for s in(0,)]; W_.beam(XR(-2.14,q,.465),XR(-1.70,q,.465),.10,.05,Z3,.004,1.,.4,.1,.1); W_.beam(XR(-1.76,q,.0),XR(-1.76,q,.44),.10,.10,None,.004,1.,.4,.1,.1)
    [W_.beam(XR(-2.06+.225*i,-2.30,.512),XR(-2.05+.225*i,-4.02,.512),.215,.042,Z3,.004,1.,.5,.1,.08,.18) for i in range(2)]
# ---- marks: strokes of a brush
def _curve(p,n=40): p=np.asarray(p,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; return CubicSpline(d,p,axis=0)(np.linspace(0,d[-1],n))
GLYPH={'0':[_curve([(.30,1),(.06,.76),(.04,.35),(.28,0),(.54,.24),(.56,.68),(.34,1)])],'1':[[(.12,.74),(.34,1),(.33,0)]],'2':[_curve([(.05,.76),(.26,1),(.52,.76),(.34,.40),(.04,.02)]),[(.04,.02),(.58,.04)]],'3':[_curve([(.06,.90),(.30,1),(.50,.78),(.24,.54)]),_curve([(.24,.54),(.56,.34),(.34,.02),(.03,.12)])],'5':[[(.54,1),(.11,.98),(.08,.56)],_curve([(.08,.56),(.38,.60),(.55,.32),(.32,.01),(.04,.10)])],'7':[[(.04,.98),(.56,1),(.20,0)]],
'F':[[(.06,0),(.08,1),(.56,.98)],[(.08,.54),(.44,.55)]],'>':[[(-.04,.48),(1.02,.50)],[(.70,.78),(1.05,.50),(.68,.24)]],'m':[[(.04,0),(.06,.55)],_curve([(.06,.40),(.22,.56),(.32,.40),(.32,.0)]),_curve([(.32,.40),(.48,.56),(.58,.40),(.58,.0)])]}
WIDE={'>':1.25,'1':.48,'m':.80,' ':.40}
def strokes(text):
    out=[]; x=0.
    for c in text: out+=[np.asarray(q,float)+[x,0] for q in GLYPH.get(c,[])]; x+=WIDE.get(c,.74)
    return out,x
def brush(text,X,Y,w=.075,seed=1):
    """positive inside the strokes of the text (letters one unit high), worn"""
    S,_=strokes(text); d=np.full(X.shape,9.)
    for p in S:
        for a,b in zip(p[:-1],p[1:]): e=b-a; t=np.clip(((X-a[0])*e[0]+(Y-a[1])*e[1])/(e@e+1e-9),0,1); d=np.minimum(d,np.hypot(X-a[0]-t*e[0],Y-a[1]-t*e[1]))
    n=fbm(X.ravel()*1.,Y.ravel(),0*X.ravel()+seed,scale=.20,oct=5,seed=720).reshape(X.shape); m=fbm(X.ravel(),Y.ravel()*.3,0*X.ravel()+seed+5,scale=.07,oct=3,seed=721).reshape(X.shape); return np.minimum(w+.014*n-d,(.46-n-.35*m)*.10)
MARKS=[(12.4,1.42,'F>',.20),(25.6,1.38,'25 m',.15),(69.4,1.40,'F>',.19),(72.6,1.42,'75 m',.15),(99.2,1.27,'100 m',.15),(118.4,1.40,'F>',.18),(125.,1.44,'125 m',.15),(150.,1.40,'150 m',.16),(174.8,1.30,'175 m',.14),(200.2,1.40,'200 m',.15),(207.5,1.42,'F>',.19),(225.,1.38,'225 m',.15),(275.,1.40,'275 m',.15),(292.,1.42,'F>',.20),(300.,1.40,'300 m',.16)]
