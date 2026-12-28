"""the bakery (a shop window, signs and bread in front of the house that already stands there) and the five graves beside the church"""
from st_houses_kit import *
from st_houses_room import cushion,blossom
R4=lambda a,b,c,d:np.array([(a,c),(b,c),(b,d),(a,d)],float)
# ================================================================ bread
def loaf_round(K,x,y,z,r,g,cuts=2,m='bread'):
    """a round loaf, baked free on stone, burst along its cuts"""
    n,k=40,18; a=np.linspace(0,2*np.pi,n+1); h=r*g.uniform(.86,1.02); wob=1+.035*np.sin(2*a+g.uniform(0,6))+.02*np.sin(3*a+g.uniform(0,6)); X=[]; q=g.uniform(0,3); fi=np.radians(np.linspace(-58,90,k-1)); prof=[(.0,.0)]+[(max(math.cos(e),1e-3)**(.62 if e>0 else .80),(math.sin(e)+.848)/1.848) for e in fi]
    for (pr,pz) in prof: X.append(np.stack([r*pr*wob*np.cos(a),r*pr*wob*np.sin(a),np.full(n+1,h*min(pz,1.))],1))
    X=np.array(X); u=X[...,0]*math.cos(q)+X[...,1]*math.sin(q); v=-X[...,0]*math.sin(q)+X[...,1]*math.cos(q); w=X[...,2]/h; cut=np.zeros(u.shape)
    for o in np.linspace(-.30,.30,cuts): cut+=np.exp(-((u-o*r)/(.050*r))**2)*np.clip((w-.55)*3,0,1)
    if cuts>2: cut+=sum(np.exp(-((v-o*r)/(.050*r))**2)*np.clip((w-.55)*3,0,1) for o in np.linspace(-.30,.30,cuts))
    X[...,2]-=np.clip(cut,0,1)*r*.075; al=np.clip(.62-.55*np.clip(cut,0,1)+.18*(w-.5)+g.uniform(-.1,.1),0,1); K.grid(X+[x,y,z],m,al,False)
def loaf_long(K,x,y,z,l,w,h,rz,g,cuts=4):
    n,k=30,33; a=np.linspace(0,2*np.pi,n+1); t=np.linspace(-1,1,k); R=rot('z',rz); X=[]; A=[]
    for s in t:
        q=(1-abs(s)**3.2)**.55 if abs(s)<1 else .02; q=max(q,.02); c=np.zeros(n+1); 
        for o in np.linspace(-.62,.62,cuts): c+=np.exp(-((s-o-.10*np.cos(a))/.055)**2)*np.clip(np.sin(a)-.2,0,1)
        up=np.where(np.sin(a)>0,np.sin(a)*h*q,np.sin(a)*h*.16*q); X.append(np.stack([np.full(n+1,s*l/2),w/2*q*np.cos(a)*(1-.10*c),h*.16+up-.07*h*np.clip(c,0,1)*2],1)); A.append(np.clip(.60-.5*np.clip(c,0,1)+g.uniform(-.03,.03)+.10*np.sin(a),0,1))
    K.grid(np.array(X)@R.T+[x,y,z],'bread',np.array(A),False)
def plait(K,x,y,z,l,w,rz,g):
    """a plaited loaf of butter dough, brushed with egg"""
    t=np.linspace(0,1,90); R=rot('z',rz); e=np.clip(np.sin(np.pi*np.clip(t*.94+.03,0,1)),.05,1)**.62
    for k in range(3): p=2*np.pi*(t*2.6+k/3); P=np.stack([(t-.5)*l,w*.34*e*np.sin(p),.030+.030*e+.016*np.sin(2*p)*e],1)@R.T+[x,y,z]; K.tube(P,(w*.225*e+.004),14,m='bread',a=.34)
def roll(K,x,y,z,r,g): loaf_round(K,x,y,z,r,g,1)
def basket(K,x,y,z,l,w,h,g,rz=0.):
    """a flat basket of willow for rolls"""
    R=rot('z',rz); n=56; a=np.linspace(0,2*np.pi,n+1)[:-1]; pt=lambda q,e,zz:np.stack([(l/2*e)*np.sign(np.cos(q))*np.abs(np.cos(q))**.62,(w/2*e)*np.sign(np.sin(q))*np.abs(np.sin(q))**.62,0*q+zz],-1)
    for i,zz in enumerate(np.arange(.006,h,.0095)): o=.0028*np.where((np.arange(n)+i)%2,1,-1); e=.86+.14*zz/h; P=pt(a,e,zz)*(1+o[:,None]*np.array([2/l,2/w,0])); K.tube(P@R.T+[x,y,z],.0048,5,m='wickr',close=True)
    for s in(0,1.6): K.tube((pt(a+s*.03,1.01,h+.004+.004*np.sin(a*14+s*2)))@R.T+[x,y,z],.0062,6,m='wickr',close=True)
    V=np.vstack([pt(a,.87,.004)@R.T+[x,y,z],[[x,y,z+.004]]]); i=np.arange(n); K.add(V,np.stack([i,(i+1)%n,np.full(n,n),np.full(n,n)],1),'wickr')
# ================================================================ bakery: the frame is that of the house, zero = its middle at the height of its floor
BY=-5.25; WX=-3.21
def bakery(c):
    g=seed(500); K=HK(); C=cards(); F=Fr((0,BY,0),(0,-1,0)); f=F.at(-WX,0.); hw,dp,z0,z1=1.22,.46,.90,2.42; P=[(-hw,.0),(-hw,dp-.0),(hw,dp),(hw,.0)]      # u is mirrored: right of the frame = -x
    # ---- body: consoles, floor, panels below, corner posts, bars, roof of zinc
    for u in(-.95,0.,.95): q=np.linspace(0,1,12); prism(K,f,[(.0,z0-.40),(.05,z0-.40)]+[(.05+(dp-.12)*math.sin(t*np.pi/2)**1.4,z0-.36+.30*(1-math.cos(t*np.pi/2))) for t in q]+[(dp-.05,z0),(0,z0)],'u',(u,0,0),.075,'cream2')
    bx(K,f,(0,dp/2+.01,z0+.022),(2*hw+.06,dp+.06,.044),.010,'cream2'); bx(K,f,(0,dp/2+.0,z0-.018),(2*hw-.04,dp-.04,.036),.006,'cream2'); bx(K,f,(0,dp/2,z1+.045),(2*hw+.05,dp+.05,.09),.010,'cream2'); mold(K,Fr(f.p(0,0,z1),(0,-1,0)),[(-hw-.082,0),(hw+.082,0)],[(0,dp+.02),(0,dp+.028),(.030,dp+.045),(.055,dp+.075),(.085,dp+.082),(.085,dp+.02)],'cream2',closed=False)
    for s in(-1,1): f2=Fr(f.p(s*hw,0,z1),f.ux*s); u=(0,dp+.05) if f2.ux@f.un>0 else (-(dp+.05),0); mold(K,f2,[(u[0],0),(u[1],0)],[(0,.02),(0,.028),(.030,.045),(.055,.075),(.085,.082),(.085,.02)],'cream2',closed=False)
    top=[(0,z1+.32),(dp+.10,z1+.105),(dp+.10,z1+.090),(0,z1+.30)]; prism(K,f,top,'u',(0,0,0),2*hw+.20,'zinc'); [prism(K,f,[(0,z1+.30),(0,z1+.345),(dp+.09,z1+.130),(dp+.09,z1+.095)],'u',(u,0,0),.014,'zinc') for u in np.linspace(-hw-.07,hw+.07,6)]; [prism(K,f,[(0,z1+.09),(dp+.03,z1+.09),(0,z1+.30)],'u',(s*(hw+.02),0,0),.03,'cream2') for s in(-1,1)]
    st=.058
    for u in(-hw+st/2,hw-st/2): [bx(K,f,(u,o,(z0+z1)/2+.02),(st,st,z1-z0-.04),.006,'cream2') for o in(dp-st/2,st/2)]
    for u in(-hw/3,hw/3): bx(K,f,(u,dp-.026,(z0+z1)/2+.02),(.034,.048,z1-z0-.04),.005,'cream2')
    for z,h in((z0+.062,.040),(z1-.022,.050),(z1-.36,.026)): bx(K,f,(0,dp-.028,z),(2*hw-2*st+.004,.044,h),.005,'cream2'); [bx(K,f,(s*(hw-.026),dp/2,z),(.044,dp-2*st+.004,h),.005,'cream2') for s in(-1,1)]
    us=[-hw+st,-hw/3,hw/3,hw-st]
    for a,b in zip(us[:-1],us[1:]): fan(K,f,R4(a+.0,b-.0,z0+.075,z1-.37),dp-.028,'glass',tilt=.002); fan(K,f,R4(a,b,z1-.35,z1-.04),dp-.028,'glass',tilt=.002)
    for s in(-1,1): f2=Fr(f.p(s*(hw-.026),dp/2,0),f.ux*s); fan(K,f2,R4(-dp/2+st,dp/2-st,z0+.075,z1-.04),0,'glass',tilt=.002)
    # ---- inside: back wall, two shelves of glass on brass, cloth
    bx(K,f,(0,.105,(z0+z1)/2),(2*hw-.10,.014,z1-z0-.02),0,'cream2'); [bx(K,f,(u,.114,(z0+z1)/2),(.05,.010,z1-z0-.04),.003,'cream2') for u in np.linspace(-hw+.08,hw-.08,6)]; bx(K,f,(0,dp/2+.05,z0+.050),(2*hw-.13,dp-.13,.010),.002,'cloth'); bx(K,f,(0,dp/2,z1-.004),(2*hw-.06,dp-.04,.010),0,'cream2')
    s1,s2=z0+.50,z0+.93; [bx(K,f,(0,.215,z),(2*hw-.14,.20,.016),.003,'oak') for z in(s1,s2)]; [K.cyl(f.p(u,.305,z0+.05),f.p(u,.305,z1-.01),.007,12,m='shine') for u in(-hw+.10,-.38,.38,hw-.10)]
    zz=z0+.056; at_=lambda u,o,z:f.p(u,o,z)
    for u,o,r,cu in((-.98,.27,.125,2),(-.72,.33,.110,3),(-.74,.19,.115,2)): loaf_round(K,*at_(u,o,zz),r,g,cu)
    for i,(u,o) in enumerate(((-.40,.24),(-.18,.24))): plait(K,*at_(u,o,zz),.34,.13,math.pi/2+.1*i-.05,g)
    p=at_(.14,.26,zz); basket(K,*p,.34,.25,.075,g); [roll(K,p[0]+dx,p[1]+dy,p[2]+zq,.038,g) for dx,dy,zq in[(x_,y_,.020+.002*g.random()) for x_ in(-.105,-.035,.035,.105) for y_ in(-.055,.03)]+[(-.06,-.01,.066),(.02,-.02,.068),(.085,0,.064)]]
    # cake on a stand under no glass: nut cake cut open
    p=at_(.56,.27,zz); K.lathe(p,(0,0,1),[(0,0),(0,.060),(.006,.058),(.012,.022),(.050,.015),(.078,.024),(.085,.122),(.090,.130),(.094,.129),(.091,.118),(.091,0)],56,'china'); a=np.linspace(.6,2*np.pi,45); r=.112; h=.045; V=[]; zb=p[2]+.092
    ring=lambda q,z_:np.stack([p[0]+q*np.cos(a),p[1]+q*np.sin(a),np.full(len(a),z_)],1); L=[ring(r*.97,zb),ring(r,zb+.004),ring(r*1.02,zb+h-.006),ring(r*.99,zb+h),ring(r*.93,zb+h-.003),ring(.001,zb+h-.004+.0)]; gr(K,np.array(L),'bread',.55)
    for e in(0,-1): V=np.array([[p[0],p[1],zb],[p[0]+r*math.cos(a[e]),p[1]+r*math.sin(a[e]),zb],[p[0]+r*math.cos(a[e]),p[1]+r*math.sin(a[e]),zb+h-.003],[p[0],p[1],zb+h-.004]]); K.add(V,[[0,1,2,3]] if e==0 else [[3,2,1,0]],'crumb'); K.add(V+[0,0,0],[[3,2,1,0]] if e==0 else [[0,1,2,3]],'crumb')
    for i in range(16): b=.6+(i+.5)*(2*np.pi-.6)/16; K.lathe((p[0]+.098*math.cos(b),p[1]+.098*math.sin(b),zb+h-.003),(0,0,1),[(0,.009),(.005,.0085),(.008,.004),(.0085,0)],10,'oak')
    for i in range(4): loaf_long(K,*at_(-.92+.105*i,.215,s1+.008),.30*.62,.090,.054,math.pi/2,g,3)
    for i,u in enumerate((-.25,.02,.28)): loaf_round(K,*at_(u,.215,s1+.008),.092,g,2+i%2)
    for i in range(5): loaf_long(K,*at_(.60+.085*i,.215+.004*(i%2),s1+.008),.185,.078,.047,math.pi/2+.06*(i%2),g,3)
    for i,u in enumerate((-.86,-.58)): p=at_(u,.215,s2+.008); basket(K,*p,.24,.17,.06,g); [roll(K,p[0]+dx,p[1]+dy,p[2]+.014+.034*lv,.034,g) for dx,dy,lv in((-.07,-.035,0),(0,-.035,0),(.07,-.035,0),(-.07,.035,0),(0,.035,0),(.07,.035,0),(-.035,0,1),(.035,0,1))]
    plait(K,*at_(-.05,.215,s2+.008),.36,.13,.0,g); [loaf_round(K,*at_(u,.215,s2+.008),.085,g,2) for u in(.42,.64,.88)]
    fin(c,'shop',K)
    for i,(u,o,z) in enumerate(((-.85,.402,zz),(-.29,.395,zz),(-.62,.402,zz),(.86,.400,zz),(.56,.402,zz),(.14,.402,zz))): p=f.p(u,o,z+.001); w=.115; card(c,'price%d'%i,p+f.ux*w/2,-f.ux*w,np.array([0,.022,.069]),MAT['pic'],uv=C['card%d'%i],n=(2,2)); 
    [scan(c,'croissant',f.p(u,o,zz+.002),turn=t,size=1.) for u,o,t in((.80,.20,20),(.95,.23,-30),(.84,.315,70),(1.00,.33,10),(.90,.27,120))]
    K=HK()
    # ---- sign above the window, painted board with raised letters
    f3=F.at(-WX,2.885); bx(K,f3,(0,.030,0),(2.30,.034,.30),.006,'green'); mold(K,f3,R4(-1.15,1.15,-.15,.15),[(0,.047),(0,.056),(-.014,.060),(-.022,.052),(-.022,.012),(0,.012)],'shine2'); words(K,f3,'BAKERY',.150,0,-.075,.060,'gold',font=SEB,space=1.25,th=.012); [bx(K,f3,(u,.008,0),(.05,.016,.24),0,'iron') for u in(-.9,.9)]
    # ---- hanging sign on a wrought arm at the corner
    f4=Fr((-4.36,BY,3.30),(0,-1,0)); K.tube(f4.pts([(0,.0,0),(0,.86,0)]),.011,12,m='iron'); K.lathe(f4.p(0,.86,0),f4.un,[(0,.011),(.008,.019),(.022,.020),(.036,.010),(.044,0)],16,'iron'); bx(K,f4,(0,.006,-.10),(.05,.012,.46),.003,'iron'); K.tube(spl(f4.pts([(0,.012,-.29),(0,.12,-.24),(0,.36,-.10),(0,.52,-.012)]),30),.008,10,m='iron'); t=np.linspace(0,1,60); 
    for o0,z_,r0,sg in((.20,-.075,.055,1),(.38,-.050,.034,-1)): b=t*2*np.pi*1.55; r=r0*(1-.80*t); K.tube(f4.pts(np.stack([0*t,o0+r*np.cos(b*sg+1.2),z_+r*np.sin(b*sg+1.2)],1)),.0055,8,m='iron')
    for o in(.40,.76): K.tube(bend(f4.pts([(0,o,-.008),(0,o,-.055)]),.01,3),.0038,8,m='iron'); K.tube(np.array([f4.p(0,o+.010*math.cos(q),-.062+.010*math.sin(q)) for q in np.linspace(0,2*np.pi,17)[:-1]]),.0028,8,m='iron',close=True)
    fs=Fr(f4.p(0,.58,-.33),(-1,0,0)); q=np.linspace(0,2*np.pi,49)[:-1]; ov=np.stack([.265*np.cos(q),.235*np.sin(q)],1); plate(K,fs,ov,-.011,.011,'green',.003); K.tube(np.array([fs.p(.262*math.cos(b),0,.232*math.sin(b)) for b in q]),.013,12,m='shine2',close=True)
    for sg in(1,-1): fb=Fr(fs.p(0,.0115*sg,.0),(-sg,0,0)); pretzel(K,fb); words(K,fb,'G. FERRI',.042,0,-.165,.0015,'gold',font=SEB,space=1.1)
    # ---- hours beside the door, bell
    fh=F.at(-.0+.88,1.50); bx(K,fh,(0,.008,0),(.29,.014,.38),.004,'oak'); mold(K,fh,R4(-.128,.128,-.172,.172),[(0,.014),(0,.024),(-.016,.024),(-.016,.014)],'oak'); fan(K,fh,R4(-.128,.128,-.172,.172),.0215,'glass'); fin(c,'signs',K); card(c,'hours',fh.p(.124,.0165,-.166),-fh.ux*.248,(0,0,.331),MAT['pic'],uv=C['hours'],n=(2,2)); return c
SEB='/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'
def pretzel(K,f,s=.120):
    t=np.linspace(0,1,120); P=np.array([(-.10,-.78),(.42,-.42),(.90,.16),(.78,.72),(.30,.74),(.02,.28),(-.08,-.10),(-.40,-.62)]); L=np.array([(-.52,-.66),(-.16,-.10),(.20,.36),(.62,.80),(1.02,.40),(.80,-.30),(.30,-.72),(0,-.78)]); Q=np.vstack([L,(L*[-1,1])[::-1][1:]]); C=spl(np.c_[Q,0*Q[:,0]],120); u=np.linspace(-1,1,120); r=.105+.050*np.exp(-(u/.35)**2); o=.010+.010*np.exp(-((np.abs(u)-.72)/.10)**2)*(u>0); K.tube(f.pts(np.stack([C[:,0]*s,o,C[:,1]*s+.030],1)),r*s,12,m='gold')
def bakery_out(c):
    """what stands before the house: the board, crates with bread on the bench, sacks of flour. Zero as above"""
    g=seed(77); K=HK(); C=cards(); z=-.03; y=-6.02
    # board on the pavement, two leaves with a chain
    x,yy=-.98,-7.05; w,h=.58,.92
    for sg in(1,-1):
        f=Fr((x,yy-sg*.24,z),(0,-sg,0)); f.R=f.R@rot('u',-.24 if 1 else 0); f.un=f.R[:,1]; mold(K,f,R4(-w/2+.045,w/2-.045,.13,h-.045),[(.0,-.004),(.0,.012),(-.045,.012),(-.045,-.014),(0,-.014)],'oldwood'); [bx(K,f,(s*(w/2-.022),-.001,.07),(.045,.026,.14),.003,'oldwood') for s in(-1,1)]; bx(K,f,(0,-.004,(h+.09)/2),(w-.08,.006,h-.17),0,'dark')
        card(c,'board%d'%sg,f.p(w/2-.045,.0005,.13),-f.ux*(w-.09),f.R[:,2]*(h-.175),MAT['pic'],uv=C['board'],n=(2,2))
    # crates on the bench: bread in linen
    for i,(cx,cz,t) in enumerate(((-3.86,.0,3.),(-2.92,.0,-4.))):
        zc=z+.47; R=rot('z',math.radians(t)); L_,W_,H_=.56,.36,.20; q=lambda a,b,c_:np.array([cx,y+.04,zc])+R@np.array([a,b,c_])
        for s in(-1,1):
            for k in range(2): K.box(q(0,s*(W_/2-.006),.055+k*.092),(L_,.011,.080),R,.002,'larch'); K.box(q(s*(L_/2-.007),0,.055+k*.092),(.013,W_-.024,.080),R,.002,'larch')
            for e in(-1,1): K.box(q(s*(L_/2-.026),e*(W_/2-.024),.10),(.024,.024,.20),R,.002,'larch')
        for k in range(4): K.box(q(0,-W_/2+.05+k*.087,.006),(L_-.03,.075,.010),R,.002,'larch')
        n=25; s_,t_=np.meshgrid(np.linspace(-1,1,n),np.linspace(-1,1,n)); e=np.maximum(np.abs(s_),np.abs(t_)); X=np.stack([s_*(L_/2+.012),t_*(W_/2+.012),np.where(e>.90,.205+.006*np.sin(s_*9+t_*7)-.55*(e-.90)*(1+.5*np.sin(s_*13+t_*17)),.03+.18*np.clip((e-.72)/.18,0,1)**1.5+.004*np.sin(s_*11)*np.cos(t_*9))],-1); X=X@R.T+q(0,0,0); gr(K,X,'cloth'); gr(K,X-[0,0,.0012],'cloth',.5,True)
        for k in range(3 if i else 5):
            if i==0: p=q(-.20+.10*k,.0,.045); loaf_long(K,*p,.27,.098,.066,math.pi/2+math.radians(t)+g.normal(0,.05),g,3)
            else: p=q(-.17+.17*k,g.normal(0,.01),.045); loaf_round(K,*p,.092,g,2+k%2)
    for i,(x_,y_,t,h_) in enumerate(((-4.62,-5.72,.1,.0),(-4.60,-6.12,-.2,.0),(-4.62,-5.90,.35,.21))): sack(K,(x_,y_,z+h_),t,g)
    fin(c,'before',K); return c
def sack(K,p,t,g):
    """a full sack of flour, lying"""
    n,m=49,33; u=np.linspace(-1,1,m); a=np.linspace(0,2*np.pi,n); X=np.zeros((m,n,3)); R=rot('z',t); f=g.uniform(0,6,4)
    for i,s in enumerate(u): e=(1-abs(s)**4.5)**.5 if abs(s)<1 else 0; w=.21*(.62+.38*e)*(1+.02*math.sin(5*s+f[0])); h=.115*e+.006; wr=.010*np.sin(a*7+f[1]+s*3)*(abs(s)**3)*3; X[i]=np.stack([np.sign(np.cos(a))*np.abs(np.cos(a))**.8*(w+wr),np.full(n,s*.33),h*1.0+h*np.sign(np.sin(a))*np.abs(np.sin(a))**.85+.004*np.sin(a*3+s*9+f[2])],1)
    X[...,2]=np.maximum(X[...,2],.0); gr(K,X@R.T+np.asarray(p,float),'flour'); 
    for s in(-1,1): P=np.array([[x,s*.328,.0085+.003*math.sin(x*60)] for x in np.linspace(-.13,.13,40)])@R.T+np.asarray(p,float); K.tube(P,.0028,5,m='rope')
# ================================================================ graves. Zero = GRAVE point, heights = heights of the valley
def slab(K,x,z,L,d,m,g,rough=.012,y=.30,lean=(0.,0.),n=7,face=.0,back=True):
    """an upright stone: smooth front with a worked edge, rough sides and back. L: outline (u,z) counter-clockwise, dense; gives the frame of its front"""
    f=Fr((x,y,z),(0,-1,0)); f.R=f.R@rot('o',lean[0])@rot('u',lean[1]); f.un=f.R[:,1]; f.ux=f.R[:,0]; L=np.asarray(L,float); I=grow(L,.012); R_=[(I,0.)]+[(L,-.004)]+[(None,-d*t) for t in np.linspace(.06,1,n)[:-1]]+[(L,-d+.004),(I,-d)]; k=len(L); ph=g.uniform(0,6,3); nn=L-grow(L,1.); V=[]
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))]
    for P,o in R_:
        if P is None: r=rough*(1+.8*np.sin(s*23+o*40+ph[0])+.6*np.sin(s*51-o*70+ph[1])+g.normal(0,.35,k)); P=L+nn*r[:,None]*.8-0*L
        V.append(np.c_[P[:,0],np.full(k,o),P[:,1]])
    V=np.concatenate(V); m_=len(R_); i=np.arange((m_-1)*k); r,c=divmod(i,k); K.add(f.pts(V),np.stack([r*k+c,r*k+(c+1)%k,(r+1)*k+(c+1)%k,(r+1)*k+c],1),m,.5)
    for o,out in((0.,1),(-d,-1)): v,q,_=cdt(I,h=.06); w=np.zeros(len(v)); K.add(f.pts(np.c_[v[:,0],np.full(len(v),o),v[:,1]]),q[:,::-1] if out>0 else q,m,.5)
    return f
def dense_(P,h=.03,close=True): P=np.asarray(P,float); return np.vstack([p+(q-p)*np.linspace(0,1,max(int(np.linalg.norm(q-p)/h),1),endpoint=False)[:,None] for p,q in zip(P,np.roll(P,-1,0))])
def grave_light(K,x,y,z):
    """a small red lantern with a candle, as they stand on graves"""
    K.lathe((x,y,z),(0,0,1),[(0,0),(0,.052),(.010,.053),(.014,.047),(.018,.045)],24,'iron'); K.lathe((x,y,z+.018),(0,0,1),[(0,.043),(.10,.043)],24,'redg'); K.lathe((x,y,z+.018),(0,0,1),[(0,.0415),(.10,.0415)][::-1],24,'redg'); K.lathe((x,y,z+.018),(0,0,1),[(0,0),(0,.030),(.055,.030),(.056,.026),(.053,0)],24,'pale'); K.cyl((x,y,z+.071),(x+.001,y,z+.080),.0009,5,m='dark'); K.lathe((x,y,z+.118),(0,0,1),[(0,.047),(.004,.050),(.010,.048),(.030,.024),(.034,.014),(.046,.014),(.052,.018),(.058,.012),(.062,0)],24,'iron')
    for a in np.arange(6)*np.pi/3: K.cyl((x+.0455*math.cos(a),y+.0455*math.sin(a),z+.016),(x+.0455*math.cos(a),y+.0455*math.sin(a),z+.120),.0022,6,m='iron')
def bush(K,x,y,z,r,h,g,m='petal',nl=170,nf=22,lf=.020):
    """a low plant full of small leaves and flowers"""
    for i in range(nl):
        a=g.uniform(0,6.28); e=math.asin(g.uniform(.02,1.)); q=g.uniform(.72,1.05); d=np.array([math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)]); p=np.array([x,y,z])+d*[r*q,r*q,h*q]; n_=d+g.normal(0,.35,3); n_/=np.linalg.norm(n_); u=np.cross(n_,g.normal(0,1,3)); u/=np.linalg.norm(u); w=np.cross(n_,u); s=lf*g.uniform(.7,1.3); K.add([p-u*s,p-u*s*.2+w*s*.55-n_*s*.10,p+u*s-n_*s*.25,p-u*s*.2-w*s*.55-n_*s*.10,p-u*s*.2],[[0,4,1,1],[1,4,2,2],[2,4,3,3],[3,4,0,0]],'leaf',float(np.clip(.25+.5*q*math.sin(e)+g.normal(0,.12),0,1)))
    for i in range(nf):
        a=g.uniform(0,6.28); e=math.asin(g.uniform(.25,1.)); d=np.array([math.cos(a)*math.cos(e),math.sin(a)*math.cos(e),math.sin(e)]); p=np.array([x,y,z])+d*[r*1.05,r*1.05,h*1.08]; blossom(K,p,d*.7+[0,0,.4],m,g)
def graves(c):
    g=seed(1974); K=HK(); G=lambda x,y=0.:float(ground('grave',x,y)); P=GR
    # earth of the plots, a little raised, with crumbs
    for i,(x,w) in enumerate(P):
        xs,ys=np.linspace(x-w+.09,x+w-.09,20),np.linspace(-1.46,.42,28); X,Y=np.meshgrid(xs,ys); e=np.minimum(np.minimum(X-xs[0],xs[-1]-X),np.minimum(Y-ys[0],ys[-1]-Y)); Z=ground('grave',X,Y)+.035+.045*np.clip(e/.25,0,1)+g.normal(0,.007,X.shape); gr(K,np.stack([X,Y,Z],-1),'soil' if i!=2 else 'gravel')
    # 1: cross of wrought iron on a rough stone
    x=P[0][0]; z=G(x,.25); f=slab(K,x,z-.25,dense_([(-.24,0),(.24,0),(.20,.62),(.10,.68),(-.12,.67),(-.21,.60)]),.26,'gstone',g,.020,y=.12); fc=Fr((x,.25,z+.42),(0,-1,0)); fc.R=fc.R@rot('o',.018)
    H_=1.02; t=.011; K.box(fc.p(0,0,H_/2),(.030,.012,H_),fc.R,.002,'iron'); K.box(fc.p(0,0,H_*.68),(.60,.012,.030),fc.R,.002,'iron'); b=np.linspace(0,2*np.pi,49)[:-1]; K.tube(np.array([fc.p(.155*math.cos(q),0,H_*.68+.155*math.sin(q)) for q in b]),.0065,8,m='iron',close=True); K.lathe(fc.p(0,.0,H_*.68),fc.un,[(-.012,.050),(.010,.050),(.014,.040),(.020,.020),(.021,0)],24,'gold')
    s=np.linspace(0,1,40)
    for sx in(-1,1):
        for sz in(-1,1): q=s*2*np.pi*1.25; r=.062*(1-.78*s); K.tube(fc.pts(np.stack([sx*(.045+.062-r*np.cos(q)),0*s,H_*.68+sz*(.200+.020*s+r*np.sin(q))],1)),.0045,8,m='iron')
        q=s*2*np.pi*1.2; r=.070*(1-.78*s); K.tube(fc.pts(np.stack([sx*(.020+.070-r*np.cos(q)),0*s,.16+r*np.sin(q)*1.5+.10*s],1)),.0050,8,m='iron')
    for u,z_ in((0,H_),(-.30,H_*.68),(.30,H_*.68)): d=np.array([np.sign(u),0,0]) if u else np.array([0,0,1.]); d=fc.R@d; K.lathe(fc.p(u,0,z_)-d*.004,d,[(0,.014),(.012,.018),(.024,.012),(.036,.020),(.052,.022),(.068,.012),(.076,0)],14,'gold')
    # 2: Jakob Steiner. Grey granite, broken from the rock of the tunnel, only its front dressed
    x=P[1][0]; z=G(x,.25); a=[(-.36,-.30),(.37,-.30),(.355,.30),(.34,.72),(.29,.93),(.17,1.04),(.02,1.085),(-.14,1.05),(-.26,.97),(-.325,.80),(-.345,.35)]; q=dense_(a,.035); f=slab(K,x,z,q,.21,'gstone',g,.020,y=.16,lean=(-.006,-.012)); k=.0012
    # a dressed field with the letters, a wheel and a rail cut in and filled
    plate(K,f,grow(np.array([(-.27,.25),(.27,.25),(.27,.74),(.22,.84),(.10,.905),(-.10,.905),(-.22,.84),(-.27,.74)]),.0),-.004,.0022,'gdark',.0015); o=.0032; cw=(0,.775); b=np.linspace(0,2*np.pi,65)[:-1]
    ringf=lambda r0,r1:K.add(f.pts(np.concatenate([np.stack([cw[0]+r*np.cos(b),np.full(64,o),cw[1]+r*np.sin(b)],1) for r in(r0,r1)])),np.stack([np.arange(64),(np.arange(64)+1)%64,64+(np.arange(64)+1)%64,64+np.arange(64)],1)[:,::-1],'gold',.5); ringf(.062,.054); ringf(.018,.010)
    for q_ in np.arange(8)*np.pi/4: c0,s0=math.cos(q_),math.sin(q_); K.add(f.pts([(cw[0]+r*c0-w_*s0,o,cw[1]+r*s0+w_*c0) for r,w_ in((.017,.0025),(.055,.0018),(.055,-.0018),(.017,-.0025))]),[[0,1,2,3]],'gold',.5)
    for u in(-1,1): bx(K,f,(u*.150,o-.0004,.7125),(.150,.0006,.004),0,'gold'); bx(K,f,(u*.150,o-.0004,.704),(.150,.0006,.0022),0,'gold')
    words(K,f,'JAKOB STEINER',.043,0,.572,o,'gold',font=SEB,space=1.04,sx=.84); words(K,f,'Engine Driver',.036,0,.480,o,'gold',font=SEB.replace('Bold','Italic')); words(K,f,'1974',.050,0,.355,o,'gold',font=SEB,space=1.12)
    # 3: marble with a round head, washed out; only a year can still be read
    x=P[2][0]; z=G(x,.28); b=np.linspace(0,np.pi,24); f=slab(K,x,z+.10,dense_([(-.27,0),(.27,0),(.27,.72)]+[(.27*math.cos(t),.72+.27*math.sin(t)) for t in b[1:]]),.11,'marble',g,.0015,y=.17,lean=(.012,-.03)); fb=slab(K,x,z-.25,dense_([(-.36,0),(.36,0),(.36,.355),(-.36,.355)]),.26,'marble',g,.002,y=.09); mold(K,f,grow(np.array([(-.27,0.03),(.27,0.03),(.27,.72)]+[(.27*math.cos(t),.72+.27*math.sin(t)) for t in b[1:]]),.040),[(0,.0),(0,.003),(.006,.005),(.012,.003),(.012,0)],'marble'); words(K,f,'1931',.060,0,.30,.0008,'gstone',font=SEB); words(K,f,'REST IN PEACE',.030,0,.56,.0008,'gstone',font=SEB,space=1.1)
    # 4: high pillar of sandstone with a cornice and an urn, its corner broken
    x=P[3][0]; z=G(x,.28); 
    for a_,b_,h0,h1 in((.31,.26,-.25,.16),(.25,.20,.16,.24)): K.box((x,.30,z+(h0+h1)/2),(2*a_,2*b_,h1-h0),None,.012,'dress',.4)
    K.box((x,.30,z+.72),(.40,.32,.96),rot('o',.006),.008,'dress',.4); K.box((x,.30,z+1.215),(.48,.40,.045),None,.010,'dress',.4); K.box((x,.30,z+1.26),(.56,.48,.050),None,.014,'dress',.4); K.box((x,.30,z+1.30),(.34,.30,.04),None,.010,'dress',.4); K.lathe((x,.30,z+1.32),(0,0,1),[(0,.080),(.018,.082),(.030,.050),(.050,.036),(.075,.046),(.120,.095),(.180,.128),(.225,.130),(.240,.118),(.255,.124),(.268,.110),(.285,.060),(.300,.030),(.325,.026),(.345,0)],40,'dress',.4); f=Fr((x,.139,z+.46),(0,-1,0)); mold(K,f,R4(-.145,.145,-.02,.56),[(0,.0),(0,.006),(.010,.010),(.020,.004),(.020,0)],'dress'); words(K,f,'1908',.055,0,.10,.0012,'gstone',font=SEB)
    # 5: wooden cross with its little roof
    x=P[4][0]; z=G(x,.28); R=rot('o',-.02); K.box((x,.28,z+.55),(.095,.060,1.45),R,.006,'oldwood'); K.box((x+.0,.262,z+.86),(.58,.050,.090),R,.006,'oldwood')
    for s in(-1,1): d=np.array([s*.34,0,-.30]); l=np.linalg.norm(d); u=d/l; p=np.array([x+.004,.25,z+1.36]); n_=np.cross([0,1.,0],u)*s; [K.box(p+u*(l*(k+.5)/4)+n_*(.004+.004*(k==0)),(l/4+.02,.21,.012),np.stack([u*s,[0,1.,0],n_],1),.002,'shingle') for k in range(4)]; K.box((x+s*.12,.235,z+1.16),(.35,.022,.035),np.stack([u*s,[0,1.,0],n_],1),.003,'oldwood')
    f=Fr((x,.236,z+.86),(0,-1,0)); plate(K,f,R4(-.105,.105,-.032,.032),0,.003,'enamw',.0008); words(K,f,'1962',.034,0,-.017,.0034,'dark',font=SEB); K.lathe((x,.246,z+1.04),(0,-1,0),[(0,.034),(.004,.034),(.012,.018),(.014,0)],16,'iron')
    # ---- plants and lights
    J=P[1][0]
    for x_,y_,r,h,m in((J-.42,-.28,.17,.20,'petal'),(J+.42,-.30,.16,.18,'petal'),(J-.18,-1.05,.13,.12,'petal2'),(J+.17,-1.08,.13,.13,'petal2'),(J-.48,-1.05,.12,.12,'daisy'),(J+.48,-1.02,.12,.12,'daisy')): bush(K,x_,y_,G(x_,y_)+.05,r,h,g,m)
    vz=G(J+.02,-.22)+.075; K.lathe((J+.02,-.20,vz),(0,0,1),[(0,0),(0,.045),(.006,.047),(.05,.052),(.14,.066),(.150,.071),(.154,.069),(.14,.062),(.05,.046),(.012,.040)],32,'zinc')
    for i in range(16): b=g.uniform(0,6.28); q=g.uniform(.03,.15); top=np.array([J+.02+q*math.cos(b),-.20+q*math.sin(b),vz+g.uniform(.27,.40)]); K.tube(spl(np.array([[J+.02+.01*math.cos(b),-.20,vz+.03],[J+.02+.035*math.cos(b),-.20+.035*math.sin(b),vz+.17],top]),9),.0014,5,m='stem'); blossom(K,top,np.array([math.cos(b)*q*5,math.sin(b)*q*5-.15,1.]),('daisy','petal','petal2')[i%3],g)
    bush(K,J+.02,-.20,vz+.15,.10,.08,g,'daisy',70,0,.030); grave_light(K,J-.17,-.52,G(J-.17,-.52)+.072); grave_light(K,P[4][0]+.22,-.35,G(P[4][0]+.22,-.35)+.07)
    for i,n in((0,5),(3,3),(4,5)):
        for k in range(n): x_=P[i][0]+g.uniform(-.38,.38)*P[i][1]/.7; y_=g.uniform(-1.25,-.15); bush(K,x_,y_,G(x_,y_)+.05,g.uniform(.09,.15),g.uniform(.08,.15),g,('petal2','petal','daisy')[(i+k)%3],130,int(g.integers(4,20)))
    for k in range(3): x_=P[2][0]+(-.35,.0,.36)[k]; bush(K,x_,-.02 if k!=1 else -.95,G(x_,-.2)+.05,.13,.17,g,'petal',210,0,.014)
    fin(c,'graves',K); stones(c,'grave'); wz=ground('grave',4.55,2.05)+.62; scan(c,'watering_can_metal_01',(4.9,1.55,G(4.9,1.55)+.005),turn=40.); return c
def flower(n):
    def mk(c): seed(300+n); fin(c,'flowers',geranium(61+n*7))
    return mk
JOBS=dict(houses_flowers_0=flower(0),houses_flowers_1=flower(1),bakery_shop=bakery,bakery_before=bakery_out,graves=graves)
