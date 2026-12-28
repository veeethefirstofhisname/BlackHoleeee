"""the far farm: timber nearly black from two hundred summers on a base of field stones, a stable, a manure heap, a trough, a run without chickens, a bench and a game of chess that waits for the next move"""
from st_huts_kit import *
def logs(K,f,u0,u1,z0,top,holes,h=.205,th=.16,m='sunburnt',ends=.20,odd=0,seg=5.2):
    """a wall of squared beams, laid one on the other; the ends stick out at the corners on every second row"""
    g=house.g; z=z0; i=odd
    while z<z0+20:
        zt=z+h; t0=lambda u:top(u); us=np.linspace(u0,u1,181); ok=np.array([t0(u)>z+h*.55 for u in us])
        if not ok.any(): break
        a,b=us[ok][0],us[ok][-1]; full=ok.all(); e=ends if i%2 and full else 0.; a-=e; b+=e; cuts=[(p-.0,q+.0) for p,q,c,d in holes if c<z+h*.5<d]; spans=[]; s=a
        for p,q in sorted(cuts): spans.append((s,p)); s=q
        spans.append((s,b))
        for p,q in spans:
            if q-p<.03: continue
            bx(K,f,((p+q)/2,-th/2+g.normal(0,.0025),z+h/2),(q-p,th,h-.005),.013,m,float(np.clip(g.normal(.5,.2),0,1)))
        z+=h; i+=1
def piece(K,p,k,m):
    """a chess man, turned from wood; k: 0 pawn 1 rook 2 knight 3 bishop 4 queen 5 king"""
    H=(.046,.050,.056,.064,.074,.082)[k]; r=(.0125,.0145,.0145,.0140,.0155,.0160)[k]; B=[(0,0),(0,r),(.004,r),(.0055,r*.86),(.009,r*.80),(.012,r*.55),(H*.35,r*.36)]
    if k==0: K.lathe(p,(0,0,1),B+[(H*.60,r*.33),(H*.62,r*.62),(H*.655,r*.62)]+[(H*.80-math.cos(a)*H*.17,math.sin(a)*r*.66+.0002) for a in np.linspace(.7,3.1,8)],18,m)
    elif k==1: K.lathe(p,(0,0,1),B+[(H*.66,r*.44),(H*.72,r*.72),(H*.98,r*.74),(H,r*.70),(H,r*.48),(H*.90,r*.46),(H*.90,0)],20,m)
    elif k==2:
        K.lathe(p,(0,0,1),B[:-1]+[(H*.30,r*.62),(H*.33,r*.60),(H*.34,0)],18,m); a=house.g.uniform(-.5,.5); d=np.array([math.cos(a),math.sin(a),0]); f=Fr(np.asarray(p,float),np.cross([0,0,1.],d)); s_=1 if f.ux@d>0 else -1; Q_=np.array([(-.009,.30),(.009,.30),(.004,.52),(.013,.60),(.016,.68),(.013,.76),(.006,.86),(.001,1.0),(-.003,.92),(-.010,.78),(-.012,.55)])*[1,H]; Q_[:,0]*=s_; Q_=Q_ if s_>0 else Q_[::-1]; plate(K,f,Q_,-.0055,.0055,m,.0018)
    elif k==3: K.lathe(p,(0,0,1),B+[(H*.60,r*.36),(H*.62,r*.66),(H*.65,r*.66),(H*.67,r*.40),(H*.76,r*.60),(H*.90,r*.34),(H*.93,r*.12),(H*.96,r*.16),(H,0)],18,m)
    else:
        K.lathe(p,(0,0,1),B+[(H*.62,r*.40),(H*.64,r*.72),(H*.67,r*.72),(H*.69,r*.44),(H*.86,r*.66),(H*.87,r*.50),(H*.92,r*.28),(H*.93,0)],20,m)
        if k==4: K.lathe(np.asarray(p,float)+[0,0,H*.92],(0,0,1),[(0,r*.1),(H*.03,r*.24),(H*.06,r*.2),(H*.075,0)],12,m)
        else: q=np.asarray(p,float); K.box(q+[0,0,H*.965],(.0026,.0026,H*.11),None,.0005,m); K.box(q+[0,0,H*.975],(.0080,.0026,.0026),None,.0005,m)
def house_(c):
    g=house.g; K=HK(); xm,ym=(AX0+AX1)/2,(AY0+AY1)/2; hx,hy=(AX1-AX0)/2,(AY1-AY0)/2; t=math.tan(AP); zr=AE+hx*t; S=Fr((xm,AY0,0),S_); N=Fr((xm,AY1,0),N_); E=Fr((AX1,ym,0),E_); W=Fr((AX0,ym,0),W_); U=lambda x:-(x-xm); gab=lambda u:zr-abs(u)*t-.02
    K.box((xm,ym+.05,AB/2-.1),(2*hx-.30,2*hy-.35,AB+.1),None,0,'mortar'); K.box((xm,AY0+.09,AB+.09),(2*hx+.10,.24,.20),None,.012,'sunburnt'); [K.box((x,ym,AB+.09),(.24,2*hy+.1,.20),None,.012,'sunburnt') for x in(AX0+.09,AX1-.09)]
    z1=AB+.19; ww,wh=.70,.92; wz=AB+.92; xs=[-8.85,-7.85,-6.1,-5.1,-4.1,-2.55]; H=[(U(x)-ww/2,U(x)+ww/2,wz,wz+wh) for x in xs]; z2=AB+3.12; xs2=[-6.9,-5.3,-3.7]; H2=[(U(x)-.31,U(x)+.31,z2,z2+.80) for x in xs2]
    logs(K,S,-hx+.04,hx-.04,z1,gab,H+H2,m='sunburnt'); logs(K,N,-hx+.04,hx-.04,z1,gab,[],m='sunburnt',odd=0); He=[(-1.6-ww/2,-1.6+ww/2,wz,wz+wh),(1.4-ww/2,1.4+ww/2,wz,wz+wh)]; [logs(K,f,-hy+.04,hy-.04,z1-.10,lambda u:AE+.05,He,m='sunburnt',odd=1) for f in(E,W)]
    for f,hs in((S,H+H2),(E,He),(W,He)):
        for a,b,z,z_ in hs: window(K,f.at((a+b)/2,z,.012),b-a-.02,z_-z-.02,2,3,.085,'hive2' if 0 else None,(f is S) and z_-z>.9)
    for x in(-8.35,-5.6,-4.6): 0
    for u_ in(U(-9.45),U(-7.25),U(-6.75),U(-3.45),U(-3.2),U(-1.9)): bx(K,S,(u_,.030,wz+wh/2),(.40,.028,wh+.05),.004,'hsteel'); [bx(K,S,(u_,.050,z),(.34,.018,.06),.003,'hsteel') for z in(wz+.14,wz+wh-.14)]
    bx(K,S,(0,.035,z2-.22),(2*hx-1.0,.05,.17),.012,'sunburnt'); n=34                                    # a carved band and the gallery under the gable
    for i in range(n): u=-hx+.75+(2*hx-1.5)*i/(n-1); prism(K,S,[(-.05,0),(.05,0),(.05,-.10),(0,-.17),(-.05,-.10)],'o',(u,0,z2-.30),.05,'sunburnt') if 0 else plate(K,S,np.array([(-.05,-.30),(0,-.37),(.05,-.30),(.05,-.22),(-.05,-.22)])+[u,z2],.030,.062,'sunburnt',.004)
    for u in(-hx+.12,0,hx-.12): [bx(K,S,(u,.18+.15*i,gab(u)-.16-.17*i*0-(2-i)*.17),(.17,.52+.34*i,.16),.015,'sunburnt') for i in range(3)]
    gable(K,xm,AY0-1.55,AY1+.50,AE,hx,AP,1.15,'shingle',ex=.185,ln=.48,purl=(0.,.5,1.),raf=.95,b=.15,th=.015,lin='sunburnt',beam='sunburnt')
    for sg in(-1,1):
        f=Slope((xm+sg*(hx+1.15),ym-.5,AE-1.15*t),(sg,0,0),AP)
        for zz in(.75,2.55,4.3):
            K.cyl(f.p(-hy-.95,.225,zz-.15),f.p(hy+.95,.220,zz-.14),.045,10,r1=.036,m='oldwood')
            for u in np.arange(-hy-.7,hy+.8,.78): p=f.p(u+g.normal(0,.12),.26,zz+.03+g.normal(0,.02)); boulder(K,p,(g.uniform(.13,.20),g.uniform(.11,.16),.17),g,n=16,squash=.75)
    x,y=xm+1.1,ym+1.2; zc=gab(x-xm)+.1; K.box((x,y,zc+.55),(.72,.62,1.9),None,.03,'white'); K.box((x,y,zc+1.52),(.84,.74,.08),None,.02,'step'); [K.box((x+a*.27,y+b*.22,zc+1.66),(.12,.12,.22),None,.008,'cap') for a in(-1,1) for b in(-1,1)]; K.box((x,y,zc+1.80),(.92,.82,.07),None,.02,'step'); K.box((x,y,zc+.05),(.80,.70,.5),None,.003,'zinc')
    # the door in the stone base, a small window with a grille beside it, the number of the year above
    f=S.at(U(ADX),0.); w,h=1.02,1.74; [bx(K,f,(s*(w/2-.02),-.16,h/2+.10),(.10,.16,h),.008,'sunburnt') for s in(-1,1)]; bx(K,f,(0,-.16,h+.10),(w+.05,.16,.10),.008,'sunburnt'); lf=f.at(0,.13,-.20); W5=(w-.14)/5; [bx(K,lf,(-(w-.14)/2+W5*(i+.5),0,h/2-.02),(W5-.004,.035,h-.05),.004,'hive2') for i in range(5)]; [bx(K,lf,(0,.022,z),(w-.20,.010,.045),.002,'iron') for z in(.34,h-.36)]; K.lathe(lf.p(-.33,.018,.86),f.un,[(0,.028),(.004,.028),(.006,.011),(.034,.011),(.038,.026),(.054,.024),(.058,0)],20,'iron'); bx(K,lf,(-.33,.020,.76),(.05,.004,.10),.001,'iron'); bx(K,f,(0,-.4,1.),(w,.02,2.),0,'dark')
    lantern(K,f,.78,1.62); 
    [K.box((AX1+.02+.33,y,G('farm',AX1+.3,y)+.05),(.64,.08,.09),None,.006,'oldwood') for y in(4.2,5.1,6.0)]; stack(K,Fr((AX1+.62,5.1,.10),E_),-1.15,1.15,1.55,.36,g)
    fin(c,'house',K,40); stones(c,'farm',lambda v:v[:,0].mean()<.3) if 0 else stones(c,'farm')
def barn_(c):
    g=house.g; K=HK(); xm,ym=(SX0+SX1)/2,(SY0+SY1)/2; hx,hy=(SX1-SX0)/2,(SY1-SY0)/2; t=math.tan(SP); S=Fr((xm,SY0,0),S_); N=Fr((xm,SY1,0),N_); E=Fr((SX1,ym,0),E_); W=Fr((SX0,ym,0),W_); U=lambda x:-(x-xm); zr=SE+hy*t; gab=lambda u:zr-abs(u)*t-.03; ev=lambda u:SE+.05
    K.box((xm,ym+.05,SB/2-.05),(2*hx-.3,2*hy-.35,SB-.02),None,0,'mortar'); sd=(U(STX)-.50,U(STX)+.50,SB-.2,1.92); gd=(U(SGX)-1.38,U(SGX)+1.38,SB-.2,2.75)
    boards(K,S,-hx-.03,hx+.03,SB+.0,ev,[sd,gd],'oldwood',(.16,.26),.028,.0,False,.008); boards(K,N,-hx-.03,hx+.03,SB+.4,ev,[],'oldwood',(.18,.28),.028,.0,False,.008); [boards(K,f,-hy-.03,hy+.03,SB+.0,gab,[],'oldwood',(.16,.26),.028,.0,False,.008) for f in(E,W)]
    for f,h_,tp in((S,hx,SE),(N,hx,SE),(E,hy,SE),(W,hy,SE)): sheet(K,f,R4(-h_+.1,h_-.1,SB-.1,tp),[],'dark',o=-.12,h=.9); bx(K,f,(0,.02,SB+.02),(2*h_+.12,.16,.16),.012,'oldwood')
    # stable door in two halves, the upper one open; barn door shut, with its beam
    f=S.at(U(STX),0.); [bx(K,f,(s*.52,.02,1.0),(.12,.14,1.95),.010,'oldwood') for s in(-1,1)]; bx(K,f,(0,.02,1.97),(1.16,.14,.14),.010,'oldwood'); bx(K,f,(0,-.9,1.),(.98,.02,2.),0,'dark'); [bx(K,f,(-.44+.22*(i+.5),-.01,.55),(.216,.035,.92),.004,'sunburnt') for i in range(4)]; [bx(K,f,(0,.020,z),(.84,.030,.10),.004,'sunburnt') for z in(.25,.86)]; K.tube(bend(f.pts([(.36,.03,.86),(.36,.075,.86),(.22,.075,.86),(.22,.03,.86)]),.02,4),.007,8,m='iron')
    d=Fr(f.p(-.46,.11,1.03),f.un); [bx(K,d,(-.98+.09+.215*(i+.5)-.0,.0,.44),(.211,.030,.86),.004,'sunburnt') for i in range(4)]; [bx(K,d,(-.46,.026,z),(.80,.028,.09),.004,'sunburnt') for z in(.16,.72)]; K.box(f.p(0,-.45,.05),(1.0,.9,.10),None,.01,'step')
    f=S.at(U(SGX),0.); W_2=2.72; n=12
    for s in(-1,1):
        [bx(K,f,(s*(.006+(i+.5)*W_2/n),.0+g.normal(0,.002),1.42),(W_2/n-.005,.034,2.62),.005,'oldwood') for i in range(6)]; [bx(K,f,(s*W_2/4,.030,z),(W_2/2-.10,.032,.13),.005,'oldwood') for z in(.40,1.45,2.50)]; [bx(K,f,(s*W_2/4,.030,z),(.12,.028,1.36),.005,'oldwood',tilt=rot('o',s*.86)) for z in(.92,1.98)]; [bx(K,f,(s*(W_2/2-.26),.048,z),(.50,.006,.05),.002,'iron') for z in(.40,2.50)]
    [bx(K,f,(s*(W_2/2+.10),.012,1.42),(.20,.10,2.70),.010,'oldwood') for s in(-1,1)]
    bx(K,f,(0,.085,1.45),(1.5,.06,.10),.008,'oldwood'); [bx(K,f,(s*.55,.075,1.45),(.05,.13,.16),.003,'iron') for s in(-1,1)]; bx(K,f,(0,.02,2.80),(3.0,.12,.16),.012,'oldwood'); bx(K,f,(0,.30,.03),(2.9,.8,.10),.012,'step')
    for x in np.arange(SX0+.5,SX1,1.45): [K.cyl(S.p(U(x),-.02,2.86),S.p(U(x),.10,2.86),.02,8,m='oldwood')]
    gable(K,-ym,SX0-.55,SX1+.75,SE,hy,SP,.95,'shingle',ex=.185,ln=.48,M=ALONGX(),purl=(0.,1.),raf=1.0,b=.14,th=.015,lin='oldwood',beam='oldwood')
    # what leans and hangs on the front: rake, fork, scythe, chains, an old yoke
    def shaft(x,y,z,dx,L,r=.0135): a=np.array([x,y,z]); b=np.array([x+dx,SY0-.045,z+math.sqrt(max(L*L-dx*dx-(y-SY0+.045)**2,.01))]); K.cyl(a,b,r,12,r1=r*.9,m='larch'); return a,b
    a,b=shaft(3.55,SY0-.35,.0,.10,1.75); [K.tube(spl([b+[q*.4,0,-.02],b+[q,-.02,.06],b+[q*1.05,-.045,.20],b+[q*1.02,-.10,.36]],10),.0042,7,m='steel') for q in(-.075,-.025,.025,.075)]; K.cyl(b+[-.08,-.01,.03],b+[.08,-.01,.03],.007,8,m='steel')
    a,b=shaft(3.98,SY0-.38,.0,.06,1.85); K.box(b,(.68,.045,.035),None,.005,'larch'); [K.cyl(b+[q,-.0,0],b+[q,-.085,-.012],.006,7,m='larch') for q in np.linspace(-.31,.31,14)]
    p=S.p(U(8.35),.10,2.10); K.tube(spl([p,p+[.45,-.02,-.10],p+[1.0,-.02,-.02],p+[1.35,-.02,-.22]],24),.016,10,m='larch'); q=p+[0,-.01,0]; n=22; a_=np.linspace(0,1,n); P=np.stack([q[0]+.02-.02*a_,np.full(n,q[1]-.01),q[2]-.72*a_],1); w=.055*(1-a_)**.6+.004; b_=.13*np.sin(a_*2.4); K.grid(np.stack([P+np.stack([b_,0*b_,0*b_],1),P+np.stack([b_+w,0*b_-.006,0*b_],1)],1),'steel'); K.grid(np.stack([P+np.stack([b_+w,0*b_-.004,0*b_],1),P+np.stack([b_,0*b_+.002,0*b_],1)],1),'rust')
    [K.lathe(S.p(U(4.45)+.0,.05,1.86-.036*i),(1,0,0) if i%2 else (0,1,0),[(-.004,.013),(0,.018),(.004,.013),(0,.010),(-.004,.013)],12,'rust') for i in range(16)]; K.cyl(S.p(U(4.45),-.02,1.88),S.p(U(4.45),.09,1.89),.008,8,m='rust')
    fin(c,'barn',K,40)
def yard_(c):
    g=house.g; from scipy.ndimage import gaussian_filter as gf; K=HK()
    # bench along the wall, chess on a table with one leg; whose move is it
    f=Fr((ABX,AY0-.10,0),S_); [bx(K,f,(0,.10+.145*i,.455),(1.75,.137,.050),.012,'paleo') for i in range(3)]; [bx(K,f,(s*.66,.24,.215),(.075,.38,.43),.012,'oldwood') for s in(-1,1)]; [bx(K,f,(0,.02,.74+.15*i),(1.75,.036,.11),.010,'paleo') for i in range(2)]
    x,y=ACX,ACY; zt=.735; K.box((x,y,zt-.02),(.74,.64,.040),None,.010,'paleo'); K.box((x,y,.36),(.13,.13,.68),None,.014,'oldwood'); [K.box((x,y,.05),(.62,.09,.09),rot('z',a),.012,'oldwood') for a in(.78,-.78)]; K.box((x,y,zt-.07),(.52,.10,.06),None,.008,'oldwood')
    s=.0475; K.box((x,y,zt+.008),(8*s+.05,8*s+.05,.016),None,.003,'log'); [K.box((x+(i-3.5)*s,y+(j-3.5)*s,zt+.0163),(s-.0006,s-.0006,.0012),None,0,'larch' if (i+j)%2 else 'sunburnt') for i in range(8) for j in range(8)]
    po={'larch':[(5,6,0),(1,5,0),(3,5,1),(0,0,0) if 0 else (0,0,1)]+[(0,a,1) for a in(0,1,5,6,7)]+[(0,2,3),(0,3,2) if 0 else (0,3,3),(2,5,2),(3,2,3),(4,3,2)],'dark':[(5,6,7),(1,5,7),(4,3,7),(0,2,5) if 0 else (0,2,6),(0,3,5),(0,4,4),(0,5,6),(0,6,6),(0,7,5),(0,0,6),(2,5,5),(2,1,7),(3,4,6)]}
    for m,L in po.items(): [piece(K,(x+(i-3.5)*s+g.normal(0,.002),y+(j-3.5)*s+g.normal(0,.002),zt+.017),k,m) for k,i,j in L]
    [piece(K,(x+.30+g.normal(0,.012),y-.20+.045*i,zt),k,m) for i,(k,m) in enumerate(((0,'dark'),(3,'dark'),(0,'dark'),(2,'dark') if 0 else (1,'dark')))]; [piece(K,(x-.30+g.normal(0,.012),y+.02+.045*i,zt),k,'larch') for i,k in enumerate((0,0,3))]; mugh(K,(x-.29,y-.17,zt),2.4)
    # trough: a hollowed trunk, water from an iron pipe
    x,y=-4.8,-4.5; L=2.5; n=25; a=np.linspace(-np.pi,0,n); q=np.linspace(-L/2,L/2,24); R_=.31; Z0=.42
    gr(K,np.array([[(x+u,y+R_*math.cos(b)*(1+.02*math.sin(u*5)),Z0+.12+R_*math.sin(b)) for b in a] for u in q]),'bark',.5); gr(K,np.array([[(x+u,y+(R_-.07)*math.cos(b),Z0+.12+(R_-.09)*math.sin(b)) for b in a] for u in np.linspace(-L/2+.12,L/2-.12,20)]),'oldwood',.3,True)
    for s_ in(-1,1): P=np.array([(R_*math.cos(b),Z0+.12+R_*math.sin(b)) for b in a]); fe=Fr((x+s_*L/2,y,0),(s_,0,0)); K.add(fe.pts([(p[0]*(1 if fe.ux[1]>0 else -1),0,p[1]) for p in P]+[(0,0,Z0+.12)]),[[i,i+1,n,n] for i in range(n-1)],'log'); fi=Fr((x+s_*(L/2-.12),y,0),(-s_,0,0)); K.add(fi.pts([(p[0]*.8*(1 if fi.ux[1]>0 else -1),0,Z0+.12+(p[1]-Z0-.12)*.75) for p in P]+[(0,0,Z0+.12)]),[[i,i+1,n,n] for i in range(n-1)],'oldwood')
    for s_ in(-1,1): K.box((x,y+s_*(R_-.035),Z0+.12),(L-.02,.072,.014),None,.006,'oldwood'); K.box((x+s_*(L/2-.06),y,Z0+.12),(.12,2*R_-.06,.014),None,.006,'oldwood'); K.box((x+s_*.85,y,.17),(.16,.72,.36),None,.02,'oldwood')
    X,Y=np.meshgrid(np.linspace(x-L/2+.12,x+L/2-.12,40),np.linspace(y-R_+.075,y+R_-.075,14)); gr(K,np.stack([X,Y,Z0+.07+.0015*np.sin(X*17)*np.cos(Y*23)],-1),'glass'); gr(K,np.stack([X,Y,0*X+Z0-.02],-1),'mossy' if 0 else 'slate')
    K.cyl((x+.2,y+.52,-.2),(x+.2,y+.52,1.16),.095,18,r1=.085,m='bark'); K.lathe((x+.2,y+.52,1.155),(0,0,1),[(0,.086),(.03,.07),(.032,0)],18,'log'); K.tube(bend(np.array([(x+.2,y+.45,.96),(x+.2,y+.12,.96),(x+.2,y+.10,.88)]),.04,5),.017,14,m='rust'); K.cyl((x+.2,y+.10,.885),(x+.2,y+.095,Z0+.07),.0065,10,r1=.005,m='glass')
    # manure heap between planks, neatly squared off, with straw
    hx,hy,wx,wy=8.4,-.4,3.2,2.6
    for s_ in(-1,1): [K.box((hx+s_*(wx/2+.04),hy,.13+.23*i),(.05,wy+.1,.22),None,.008,'oldwood') for i in range(3)]; [K.box((hx+s_*(wx/2+.11),hy+q,.36),(.10,.10,1.0),None,.010,'oldwood') for q in(-.9,.0,.9)]
    [K.box((hx,hy+wy/2+.04,.13+.23*i),(wx+.1,.05,.22),None,.008,'oldwood') for i in range(3)]
    xs,ys=np.linspace(hx-wx/2-.03,hx+wx/2+.03,96),np.linspace(hy-wy/2-.15,hy+wy/2+.03,80); X,Y=np.meshgrid(xs,ys); e=np.clip((Y-ys[0])/.65,0,1); nz=gf(g.normal(0,1,X.shape),3)*3; n2=gf(g.normal(0,1,X.shape),1.1)*1.2; es=np.clip(np.minimum(np.minimum(X-xs[0],xs[-1]-X),ys[-1]-Y)/.55,0,1); es=es*es*(3-2*es); Z=.02+(.56+(.30+.14*nz+.05*np.sin(X*3))*es)*e**.6+.045*n2*np.clip(e*3,0,1)*(.3+.7*es); gr(K,np.stack([X,Y,Z],-1),'dung',.5)
    for _ in range(620): i,j=int(g.integers(3,78)),int(g.integers(2,94)); p=np.array([X[i,j],Y[i,j],Z[i,j]+.006]); a=g.uniform(0,6.28); L_=g.uniform(.05,.16); K.cyl(p-[L_*math.cos(a),L_*math.sin(a),g.normal(0,.012)],p+[L_*math.cos(a),L_*math.sin(a),g.normal(.01,.015)],.0024,4,m='straw2',cap=False)
    # the run: posts, wire, a small house on legs with its ladder, door open. No hens
    x0,x1,y0,y1=-11.4,-7.4,-3.0,1.6; P=[(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)]
    for a,b in zip(P[:-1],P[1:]):
        a,b=np.array(a),np.array(b); L=np.linalg.norm(b-a); u=(b-a)/L; m_=int(round(L/1.3))
        for i in range(m_+1): p=a+u*L*i/m_; K.cyl((*p,-.3),(p[0]+g.normal(0,.02),p[1]+g.normal(0,.02),1.32),.034,10,r1=.030,m='bark')
        gate=lambda t:(a[0]==x1 and b[0]==x1 and 1.3<t<2.2)
        for t in np.arange(0,L,.055):
            if gate(t): continue
            for s_ in(-1,1): q=t+s_*1.15*.5; q0,q1=t,q; q1=min(max(q1,0),L); fz=abs(q1-q0)/(.575); fz>.02 and not(a[0]==x1==b[0] and (1.3<q1<2.2 or min(q0,q1)<1.3<max(q0,q1) or min(q0,q1)<2.2<max(q0,q1))) and [K.cyl((*(a+u*q0),.04+.61*k),(*(a+u*q1),.04+.61*k+.61*fz),.00085,3,m='zinc',cap=False) for k in(0,1)]
        [K.cyl((*a,z),(*b,z),.0014,4,m='zinc',cap=False) for z in(.04,1.26)]
    hx_,hy_=-10.3,.6; [K.box((hx_+a*.5,hy_+b*.4,.25),(.07,.07,.7),None,.006,'oldwood') for a in(-1,1) for b in(-1,1)]; F=[Fr((hx_+.62*d[0],hy_+.50*d[1],0),d) for d in(E_,W_,S_,N_)]
    for f_,hw in zip(F,(.50,.50,.62,.62)): boards(K,f_,-hw,hw,.55,lambda u,hw=hw:1.28+(.0 if hw>.55 else .0)+(.35*(.5-abs(u)) if hw<.55 else 0),[(-.15,.15,.60,.98)] if f_ is F[0] else [],'oldwood',(.10,.15),.020,0.,False,.004)
    K.box((hx_,hy_,.57),(1.2,.96,.03),None,.003,'oldwood'); K.box((hx_,hy_,.92),(.9,.7,.6),None,0,'dark'); [K.box((hx_,hy_+s_*.32,1.44),(1.5,.76,.022),rot('u',-s_*.35),.003,'zinc') for s_ in(-1,1)]; lad=np.array([hx_+.66,hy_,.60]); en=np.array([hx_+1.55,hy_,.02]); d=en-lad; K.box((lad+en)/2,(np.linalg.norm(d),.22,.022),rot('o',math.atan2(-d[2],d[0])),.003,'oldwood'); [K.box(lad+d*q+[0,0,.022],(.022,.20,.016),None,.003,'oldwood') for q in np.linspace(.08,.94,9)]; K.lathe((-8.6,-1.7,.0),(0,0,1),[(0,0),(0,.15),(.004,.165),(.075,.18),(.077,.176),(.012,.158),(.010,0)],28,'zinc')
    [K.add([(px,py,pz),(px+.05*math.cos(a),py+.05*math.sin(a),pz+.012),(px+.10*math.cos(a+.25),py+.10*math.sin(a+.25),pz+.004),(px+.05*math.cos(a+.5),py+.05*math.sin(a+.5),pz+.008)],[[0,1,2,3]],'whitew') for px,py,a in zip(g.uniform(-11.,-7.8,14),g.uniform(-2.6,-.2,14),g.uniform(0,6.28,14)) for pz in(.03,)]
    fin(c,'things',K,40); scan(c,'hand_truck',(5.2,2.55,0.),turn=170.); scan(c,'wooden_bucket_02',(3.35,2.60,0.),turn=20.); scan(c,'wooden_axe',(.55,3.6,.36),axis=[[1,0,0],[0,.94,-.34],[0,.34,.94]]) if 0 else None; scan(c,'wooden_ladder_02',(9.3,2.75,0.),turn=0.) if 0 else None; scan(c,'rubber_boots',(ADX+.95,AY0-.32,.0),turn=5.,only='^rubber_boots_[lr]_LOD0$'); scan(c,'wooden_broom',(ADX-.88,AY0-.16,.0),turn=0.) if 0 else None; scan(c,'modified_thermos',(ABX+.62,AY0-.32,.48),turn=30.)
    # the trodden yard: from the path at the lake to house, stable and heap
    xs=np.arange(-6.6,10.7,.16); ys=np.arange(-9.2,3.3,.16); X,Y=np.meshgrid(xs,ys); seg=lambda a,b:(lambda t_:np.hypot(X-a[0]-t_*(b[0]-a[0]),Y-a[1]-t_*(b[1]-a[1])))(np.clip(((X-a[0])*(b[0]-a[0])+(Y-a[1])*(b[1]-a[1]))/((b[0]-a[0])**2+(b[1]-a[1])**2),0,1)); d=np.minimum.reduce([seg((5.6,-9.0),(5.0,-4.0))-.75,seg((5.0,-4.0),(5.4,1.8))-1.6,seg((3.6,-1.0),(-3.2,1.2))-1.15,seg((3.0,.5),(2.8,3.))-1.4,seg((5.4,.8),(8.4,-1.4))-1.3,seg((-3.,-.4),(-4.6,-3.4))-.45]); d=d+.28*gf(g.normal(0,1,X.shape),3)*3
    on_=np.clip((.25-d)/.6,0,1); Z=ground('farm',X,Y)+np.where(d<.55,.014-.035*np.clip((d-.15)/.4,0,1)+.007*gf(g.normal(0,1,X.shape),1.6)*3,np.nan); turf(c,'path',np.stack([X,Y,Z],-1),mead=1-on_,path=on_*.8,gravel=on_*np.clip(.25+gf(g.normal(0,1,X.shape),2)*2,0,.6),wet=on_*.35*np.exp(-((X-7.8)**2+(Y+2.)**2)/2.5))
JOBS=dict(hut_farm_house=house_,hut_farm_barn=barn_,hut_farm_yard=yard_)
