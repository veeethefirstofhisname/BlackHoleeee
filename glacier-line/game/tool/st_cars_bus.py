"""the inside of the yellow post bus: driver's place, saloon, 16 seats, poles, ceiling: python st_cars_bus.py [part ...] -> geo/cars_car_bus*.npz"""
from st_cars_kit import *
NW[0]=.0024
AT=A((-.55,3.10,.64)); WC,WA,WR=A((-.55,3.62,1.45)),A((0,-.545,.839)),.235; TILT=math.radians(25.8486); CN=A((0,-math.cos(TILT),math.sin(TILT))); CR=frame(CN); CC=A((-.55,3.985,1.355)); FL=.50; DF=.64
LEFT=[(3.70,2.72,.98),(2.55,.98,1.22),(.88,-.72,1.22),(-.82,-2.42,1.22),(-2.52,-3.88,1.22)]; RIGHT=[(2.38,.76,1.22),(-.98,-2.42,1.22),(-2.52,-3.88,1.22)]; DOORS=[(3.78,2.68),(.60,-.82)]
def edge(fn,P,n,e=.004): return np.clip(1+ev(fn,P-n*e)/e,0,1)
def used(fn,k=1.,s=9.,seed=5,e=.005): return lambda P,n:np.clip(1.4*edge(fn,P,n,e)*np.clip(.5+.8*rnd(P*s,seed),0,1)*k+.5*np.clip(rnd(P*s*.5,seed+2)-.9,0,1),0,1)
def rc(a,b,k): return np.where((a<k)&(b<k),k-np.hypot(np.maximum(k-a,0),np.maximum(k-b,0)),np.minimum(a,b))
def inside(P):
    x,y,z=P.T; cl=lambda a,b:np.clip((z-a)/(b-a),0,1); q=.085*cl(1.15,2.75)**1.6; a=1.175-q-np.abs(x); f=4.35-q-.34*cl(.98,2.75)**1.25-x*x/9.2-y; r=y+4.35-q-.10*cl(1.2,2.75)**1.5-x*x/30; return rc(rc(a,f,.34),r,.22)
def panes(P):
    x,y,z=P.T; o=np.full(len(P),9.); R=lambda u,a,b,lo,hi,r:rr2(u-(a+b)/2,z-(lo+hi)/2,abs(a-b)/2,(hi-lo)/2,r)
    for a,b,q in LEFT: o=np.minimum(o,np.where(x<-.9,R(y,a,b,q,2.36,.06),9))
    for a,b,q in RIGHT: o=np.minimum(o,np.where(x>.9,R(y,a,b,q,2.36,.06),9))
    for a,b in DOORS: o=np.minimum(o,np.where(x>.9,R(y,a,b,.36,2.44,.05),9))
    o=np.minimum(o,np.where(y>3.8,R(x,-.985,.985,1.04,2.30,.10),9)); return np.minimum(o,np.where(y<-4.0,R(x,-.86,.86,1.42,2.34,.09),9))
def shell(lo,hi):
    def f(P):
        x,y,z=P.T; s=inside(P); q=panes(P); t=.050+.006*np.clip((.028-np.abs(q-.022))/.004,0,1)+(.022*(1-ss(z,1.115,1.135)))*(np.abs(x)>.9)*(q>.05)
        for c in(2.635,.93,-.77,-2.47): t=t+np.where((np.abs(x)>.9)&(z>1.13),.010*np.clip((.050-np.abs(y-c))/.016,0,1),0)
        d=np.maximum(s-t,-(s-.014)); d=smax(d,-(q-.0015),.006); return np.maximum(np.maximum(d,z-hi),lo-z)
    return f
upper,lower=shell(1.128,2.50),shell(.42,1.124)
def house(P,r):
    """the room of the wheels, open to the outside"""
    return np.maximum(np.hypot(np.minimum(np.abs(P[:,1]-1.92),np.abs(P[:,1]+2.55)),P[:,2]-.41)-r,.675-np.abs(P[:,0]))
def lower2(P):
    d=lower(P); y=P[:,1]
    for g in(2.10,.95,.70,-.95,-1.75,-3.10): d=groove(d,np.where(np.abs(P[:,0])>.9,y-g,1),.004,.02,.002)
    return smax(d,-house(P,.527),.004)
def arch(P,yc,g=0.): x,y,z=P.T; return np.minimum(ext(np.hypot(y-yc,z-.41)-.535+g,np.abs(x)-1.0,.345,.03),1e3)
def podium(P):
    x,y,z=P.T; l=box(P,(-.70,-2.45,.60),(.50,.53,.12),.012); r=box(P,(.86,-2.39,.60),(.30,.61,.12),.012); return np.minimum(l,r)
def floor(P):
    x,y,z=P.T; f=z-FL; a=np.minimum(arch(P,1.92),arch(P,-2.55)); g=np.abs(np.abs(x-.20)-0)-.36; g_=(np.abs(x-.19)<.37)&(y<2.55)&(y>-4.0); f=f+.0016*np.clip(np.cos(x*TAU/.024)*4-2.4,0,1)*np.where(g_,1,0); d=smin(f,podium(P),.006); d=smin(d,a,.012); d=smax(d,-house(P,.518),.003); return np.maximum(np.maximum(d,-(z-.455)),-(inside(P)-.012))
def drv(P):
    """the raised floor of the driver with its edge, tunnel to the dashboard"""
    x,y,z=P.T; d=box(P,(-.61,3.45,.545),(.565,.86,.095),.012); r=.0016*np.clip(np.cos(y*TAU/.024)*4-2.4,0,1)*((np.abs(x+.55)<.33)&(y<3.85)&(z>.62)); return np.maximum(d+r,-(inside(P)-.012))
PROF=[(4.30,1.045),(4.02,1.035),(3.885,1.010),(3.862,.985),(3.870,.70),(3.935,.64),(3.935,.45),(4.34,.45),(4.34,1.045)]
def desk(P):
    x,y,z=P.T; sh=.045*np.cos(np.clip(x/1.1,-1,1)*math.pi/2)*0; d=poly(y+sh,z,PROF); d=np.maximum(d,-(inside(P)-.012)); k=np.where((np.abs(x+.55)<.36),1,0); d=smax(d,-ext(rr2(x+.55,z-.80,.30,.155,.05),y-3.90,.10,.01),.012)
    d=groove(d,x+.02,.004,.02,.003); d=groove(d,x-.62,.004,.02,.003); d=groove(d,np.where(y<4.0,z-.955,1),.004,.02,.003); q=np.maximum(np.abs(x-.32)-.25,0)*0+rr2(x-.32,z-.82,.24,.085,.02); d=groove(d,np.where(y<3.95,q,1),.004,.02,.0025); return smax(d,x-.985-9*(z<1.2)*0,.02)
BIN=[(4.250,1.400),(4.105,1.500),(3.990,1.498),(3.978,1.487),(4.030,1.4545),(4.0375,1.4465),(3.9365,1.2380),(3.930,1.215),(3.955,1.00),(4.280,1.00)]
def binnacle(P):
    x,y,z=P.T; u=x+.55; w=np.maximum(np.abs(u)-.15,0); Y=y+w*.36; d=ext(poly(Y,z,BIN),u,.375,.018)*.93; d=soft(d,np.where(y<4.02,np.abs(u)-.155,1),.0045,.0025); return np.maximum(d,-(inside(P)-.014))
def gauge(P): q=L(P,CC,CR); u=q[:,0]; e=np.minimum(np.minimum(np.hypot(np.abs(u)-.0825,q[:,2])-.0575,np.hypot(u,np.abs(q[:,2])-.029)-.0262),9); b=ext(rr2(u,q[:,2],.146,.066,.03),q[:,1]+.0010,.0042,.002); return smax(b,-np.maximum(e,q[:,1]+.0006),.0016)
def console(P):
    x,y,z=P.T; d=ext(poly(y,z,[(3.90,.60),(3.90,.985),(3.72,.995),(3.12,.945),(3.00,.90),(3.00,.60)]),x+1.03,.105,.02); return np.maximum(d,-(inside(P)-.02))
def counter(P):
    """the wall between driver and entrance, as high as an elbow, with the board for the change"""
    x,y,z=P.T; a=ext(poly(y,z,[(3.30,.50),(3.30,1.185),(3.36,1.215),(3.84,1.215),(3.92,1.16),(3.92,.50)]),x+.045,.060,.02); b=box(P,(-.02,3.58,1.222),(.125,.235,.016),.012); d=smin(a,b,.02); t=ext(rr2(x-.030,y-3.52,.050,.085,.03),z-1.250,.022,.004); return smax(d,-t,.006)
def machine(P):
    q=L(P,(-.055,3.665,1.355),frame(nrm((-.35,-.80,.42)))); x,y,z=q.T; d=box(q,(0,.055,0),(.115,.060,.082),.014); d=smax(d,-ext(rr2(x,z-.022,.083,.040,.006),y+.012,.010,.002),.003); d=smin(d,cyl(P,(-.055,3.70,1.25),(0,0,1),.032,.06,.006),.02); s=ext(rr2(x-.0,z+.055,.032,.0045,.003),y,.012,.001); return smax(d,-s,.002)
def halfdoor(P): x,y,z=P.T; d=ext(rr2(y-2.965,z-.905,.300,.345,.06),x+.045,.018,.008); d=np.maximum(d,-(ext(rr2(y-2.965,z-.905,.235,.280,.04),x+.045-.024,.010,.004))); return np.maximum(d,-(ext(rr2(y-2.965,z-.905,.235,.280,.04),x+.045+.024,.010,.004)))
def partition(P): x,y,z=P.T; d=ext(rr2(x+.575,z-1.05,.550,.78,.09),y-2.605,.016,.007); return np.maximum(d,-(inside(P)-.03))
def ceiling(P):
    x,y,z=P.T; s=inside(P); a=np.abs(x); d=np.maximum(2.585-z,z-2.64); d=smax(d,-(s-.012),.01); c=np.maximum(.085-s,2.44-z)*-1; cove=smax(smax(s-.075,2.445-z,.02),-(s-.010),.006); 
    duct=smax(smax(.755-a,(2.438-z)+(a-.755)*0,.05),-(s-.014),.02); duct=np.maximum(duct,np.abs(y+.55)-3.28); d=smin(d,cove,.09); d=smin(d,duct,.03); d=smax(d,-ext(rr2(a-.55,y+.40,.070,2.9,.02),z-2.585,.022,.002),.004); [d:=groove(d,y-g,.0035,.02,.002) for g in(2.72,1.60,.40,-.80,-2.00,-3.20)]
    for g in np.arange(-3.4,2.6,.80): d=smax(d,-cyl(P,(math.copysign(1,1)*.88,g,2.438),(0,0,1),.042,.014,.003),.003); d=smax(d,-cyl(P,(-.88,g,2.438),(0,0,1),.042,.014,.003),.003)
    return np.maximum(d,z-2.615)
def board(P): x,y,z=P.T; d=ext(poly(y,z,[(3.98,2.60),(3.74,2.60),(3.70,2.57),(3.74,2.36),(3.77,2.335),(4.06,2.30),(4.06,2.60)]),x,.97,.02); d=np.maximum(d,-(inside(P)-.02)); return groove(groove(d,np.where(y<3.9,rr2(x-.42,z-2.47,.42,.070,.01),1),.003,.02,.002),np.where(y<3.9,rr2(x+.52,z-2.47,.32,.070,.01),1),.003,.02,.002)
def engine(P): x,y,z=P.T; return np.maximum(ext(poly(y,z,[(-4.35,1.385),(-4.24,1.37),(-4.17,1.33),(-4.14,.49),(-4.35,.49)]),x,1.14,.03),-(inside(P)-.02))
def seat():
    M=Model('car_bus_seat'); K=M.K; st,al=M.m('grey'),M.m('alu')
    def cu(P): x,y,z=P.T; t=.452+.010*np.clip(np.abs(x)/.2,0,1.2)**3-.010*np.exp(-((x/.13)**2+((y+.02)/.13)**2))-.10*np.clip((y-.13)/.13,0,1.2)**3*.5; d=smax(np.maximum(z-t,.375-z),rr2(x,y-.0,.213,.215,.06),.030); return soft(d,np.where(z>.41,np.abs(x)-.150,1),.0026,.0035)-.0008*rnd(P*14,3)
    BR=A([[1,0,0],[0,.978,.208],[0,-.208,.978]]).T
    def bk(P): x,y,z=L(P,(0,-.255,.770),BR).T; w=.212-.030*np.clip((z-.10)/.25,0,1)**2; d=smax(np.maximum(y-.030-.016*np.clip(np.abs(x)/.2,0,1.1)**3-.008*np.exp(-((z+.20)/.10)**2),-(y+.022)),rr2(x,z,.210,.355,.10),.026); return soft(d,np.where(y>0,np.abs(x)-.148,1),.0026,.0035)-.0007*rnd(P*14,4)
    def pan(P): x,y,z=L(P,(0,-.255,.770),BR).T; d=smax(np.maximum(y+.018,-(y+.036)),rr2(x,z,.213,.360,.10),.008); p=smax(np.maximum(P[:,2]-.388,.365-P[:,2]),rr2(P[:,0],P[:,1],.216,.218,.06),.008); return smin(d,p,.03)
    w=lambda P,n:np.clip(np.exp(-((P[:,0]/.12)**2+((P[:,1]+.03)/.14)**2))*.9,0,1); M.body(cu,(-.22,-.23,.37),(.22,.23,.48),.0034,'moquette',w,.0002,.012,say='cushion'); M.body(bk,(-.22,-.40,.40),(.22,-.12,1.14),.0036,'moquette',lambda P,n:np.clip(np.exp(-((P[:,0]/.13)**2+((P[:,2]-.80)/.16)**2))*.7,0,1),.0002,.012,say='back'); M.body(pan,(-.22,-.40,.35),(.22,.23,1.14),.0036,'grey',lambda P,n:np.clip(rnd(P*11,2)-.5,0,1),.0002,.01,say='pan')
    for s in(-1,1): K.tube(spl([(s*.155,.13,.365),(s*.155,.10,.20),(s*.155,.02,.055),(s*.155,-.12,.015),(s*.155,-.21,.010)],22),.0135,12,al); K.lathe((s*.155,-.20,0),(0,0,1),[(0,.026),(.005,.026),(.008,.022),(.008,0)],24,al)
    K.cyl((-.155,.045,.075),(.155,.045,.075),.010,12,m=al); p=spl([(-.10,-.355,1.085),(-.10,-.385,1.120),(-.075,-.395,1.150),(0,-.397,1.160),(.075,-.395,1.150),(.10,-.385,1.120),(.10,-.355,1.085)],36); K.tube(p,.0125,14,M.m('pole')); M.save()
def driver():
    M=Model('car_bus_driver'); K=M.K; bl,al,ru=M.m('hard'),M.m('alu'),M.m('rubber'); K.box((0,0,.018),(.36,.40,.036),bev=.006,m=bl); [K.box((s*.17,.0,.030),(.035,.46,.022),bev=.004,m=al) for s in(-1,1)]
    def bel(P): x,y,z=P.T; r=.150+.012*np.cos(z*TAU/.036); return (smax(rr2(x,y,r,r+.01,.05),np.abs(z-.150)-.115,.004))*.6
    M.body(bel,(-.17,-.18,.03),(.17,.18,.27),.0032,'rubber',None,.0002,.012,say='bellows'); K.box((0,0,.278),(.40,.42,.026),bev=.006,m=bl)
    def cu(P): x,y,z=P.T; t=.405+.022*ss(np.abs(x),.14,.205)-.012*np.exp(-((x/.13)**2+((y+.03)/.14)**2))-.03*np.clip((y-.15)/.10,0,1.2)**2; d=smax(np.maximum(z-t,.292-z),rr2(x,y-.01,.248,.245,.06),.036); d=soft(d,np.where(z>.34,np.abs(x)-.155,1),.0028,.005); return soft(d,np.where((z>.34)&(np.abs(x)<.155),y-.11,1),.0028,.004)-.0009*rnd(P*13,3)
    BR=A([[1,0,0],[0,.985,.17],[0,-.17,.985]]).T
    def bk(P):
        x,y,z=L(P,(0,-.262,.735),BR).T; hd=ss(z,.30,.36); w=.232-.055*ss(z,.12,.40); f=.040+.030*ss(np.abs(x),.125,.200)*(1-hd)+.012*np.exp(-((z+.18)/.12)**2); d=smax(np.maximum(y-f,-(y+.045)),rr2(x,z-.05,.235,.420,.12)+(.235-w)*.8,.034); d=soft(d,np.where(y>0,np.abs(x)-.140,1),.0028,.005); [d:=soft(d,np.where((y>0)&(np.abs(x)<.14),z-g,1),.0028,.004) for g in(-.16,-.02,.12,.27)]; return d-.0009*rnd(P*13,4)
    w=lambda P,n:np.clip(np.exp(-((P[:,0]/.13)**2+((P[:,1]+.03)/.15)**2))*1.,0,1); M.body(cu,(-.255,-.245,.285),(.255,.265,.44),.0032,'moquette',w,.0002,.012,say='cushion'); M.body(bk,(-.25,-.42,.29),(.25,-.10,1.25),.0036,'moquette',lambda P,n:np.clip(np.exp(-((P[:,0]/.14)**2+((P[:,2]-.75)/.2)**2))*.8,0,1),.0002,.012,say='back')
    M.body(lambda P:(lambda q:smax(np.maximum(q[:,1]+.036,-(q[:,1]+.066)),rr2(q[:,0],q[:,2],.222,.355,.10),.012))(L(P,(0,-.262,.735),BR)),(-.24,-.44,.34),(.24,-.20,1.12),.0042,'hard',None,.0002,.012,say='shell')
    K.cyl((.235,-.235,.60),(.290,-.235,.60),.022,20,m=bl); M.body(lambda P:smin(box(P,(.272,-.055,.612),(.026,.180,.022),.016),box(P,(.272,-.22,.603),(.018,.035,.030),.014),.02),(.24,-.27,.56),(.31,.14,.65),.0028,'leather',lambda P,n:np.clip(np.exp(-((P[:,1]-.03)/.07)**2),0,1),.00015,.008,say='arm rest'); [K.tube(spl([(s*.215,.10,.300),(s*.255,.15,.302),(s*.262,.21,.306)],12),.0065,12,al) for s in(-1,1)]; [K.lathe((s*.262,.200,.3055),(0,1,.03),[(0,.0075),(.003,.011),(.030,.0115),(.038,.007),(.039,0)],20,bl) for s in(-1,1)]; knob(K,(-.248,-.02,.340),(-1,0,0),.026,.024,bl,16); M.save()
def wheel():
    M=Model('car_bus_wheel'); K=M.K; bl=M.m('hard'); an=lambda P:np.arctan2(P[:,0],P[:,2]); r=lambda P:np.hypot(P[:,0],P[:,2])
    def f(P):
        a=an(P); q=r(P); rim=np.hypot(q-WR,P[:,1])-.0155-.0007*np.cos(a*52)*np.clip(P[:,1]/.010-.1,0,1); sp=np.full(len(P),9.)
        for c in(1.30,-1.30,2.55,-2.55): t=np.clip((q-.06)/.17,0,1); w=.019-.004*t; u=np.abs((a-c+math.pi)%TAU-math.pi); sp=np.minimum(sp,np.maximum(rr2(q*np.sin(np.minimum(u,1.5)),P[:,1]-.030*(1-t)**1.3,w,.0085,.006),np.where(u<1.5,np.maximum(q-WR,.03-q),9)))
        hub=smax(ext(q-.088,P[:,1]-.028,.030,.012),-(P[:,1]+.012+.10*q*q)*-1*0-9,.001); d=smin(rim,sp,.014); return smin(d,hub,.02)
    M.body(f,(-.255,-.02,-.255),(.255,.062,.255),.0024,'hard',lambda P,n:np.clip(1.0*np.exp(-((np.abs(an(P))-1.05)/.45)**2)*(r(P)>.20)+.25*rnd(P*22,4),0,1),.0001,.006,say='wheel'); K.lathe((0,.002,0),(0,-1,0),[(0,.066),(.004,.066),(.008,.062),(.0105,.050),(.0125,.025),(.013,0)],64,M.m('gloss')); K.lathe((0,-.0015,0),(0,-1,0),[(0,.0695),(.002,.0695),(.0035,.0675),(.0035,.066)],64,M.m('satin'))
    for s in(-1,1):
        for i in range(3): K.box((s*(.108+.0),.004+.0,-.030+.0-i*.0-.0+(i*.0)),(.001,.001,.001),m=bl)
        R=A([[1,0,0],[0,1,0],[0,0,1]]); [K.box((s*(.107+i*.021),.0125-.002*i,.030),(.017,.008,.019),R,bev=.003,m=M.m('black')) for i in range(2)]
    M.save()
def pedals():
    for n,w,l in(('brake',.043,.215),('gas',.034,.235)):
        M=Model('car_bus_'+n); K=M.K; t=nrm(A((0,.16,.19))); N=nrm(np.cross(t,[1,0,0])); N=N if N[1]<0 else -N; R=np.stack([[1,0,0],-N,t],1)
        def f(P): q=L(P,t*(l/2+.004)+A((0,0,.012)),R); g=np.abs(q[:,0])<w-.006; b=.0018*np.clip(np.cos(q[:,2]*TAU/.013)*4-1.8,0,1)*g*(np.abs(q[:,2])<l/2-.012); return ext(rr2(q[:,0],q[:,2],w,l/2,.012),q[:,1]-.004+b/2,.0075+b/2,.003)*.8
        M.body(f,(-.05,-.02,0),(.05,.18,.21),.0017,'rubber',lambda P,n_:np.clip(np.exp(-((P[:,2]-.15)/.05)**2)*1.1,0,1),.0001,.004,say='pad'); K.cyl((-w-.008,0,.010),(w+.008,0,.010),.009,16,m=M.m('steel')); [K.box((s*(w+.012),0,.008),(.006,.034,.028),bev=.002,m=M.m('steel')) for s in(-1,1)]; e=t*(l*.72)+A((0,.012,.012)); K.cyl(e,e+A((0,.085,-.035)),.008,12,m=M.m('steel')); M.save()
def icons(): 
    """where the switches of the desk sit: middle, axes"""
    o=[]
    for s in(-1,1):
        a=math.atan(.36)*s; n=nrm(CN+A((-s*.34*.9,0,0))); R=frame(n)
        for j in range(2):
            for i in range(4): u=.196+i*.044; v=.030-j*.062; p=CC+CR[:,2]*v; p=p+A((s*u,-(u-.15)*.36,0)); o.append((p,R))
    return o
SHOW=A((.42,3.7195,2.4715)),frame(nrm((0,-.985,-.17)))                                      # the display under the ceiling, where the passengers read the next stop
def digits():
    """what changes while one drives: the digits of the clocks (o: instruments of the coupe, b: its radio, g: the display of the bus; 10 is the colon) and the names of the stops. Zero point: the middle, they look to -y; gl_cabin.h puts them in front of the prints"""
    import st_cars_art as Q; F=frame(A((0,-1.,0)))
    for row,(c,h) in enumerate((('o',.0070),('b',.0044),('g',.0300))):
        for i in range(11): M=Model('car_digit_%s_%d'%(c,i)); x,y=Q.cell(row,i); w=.85 if i<10 else .37; M.pic((0,0,0),F,w*h,1.36*h,((x-w/2*Q.HI)/2048,(y-.68*Q.HI)/1024,(x+w/2*Q.HI)/2048,(y+.68*Q.HI)/1024),'print_show',off=0); M.save()
    for i in range(len(Q.STOPS)): M=Model('car_bus_next_%d'%i); x,y=Q.stop_at(i); M.pic((0,0,0),F,.500,.028,((x-500)/2048,(y-28)/1024,(x+500)/2048,(y+28)/1024),'print_show',off=0); M.save()
def dials():
    M=Model('car_bus_dials'); p='print_bus'; k=7.2
    for s,c in((-1,430),(1,1618)): M.disc(CC+CR[:,0]*s*.0825,CR,.0560,(c/2048,430/1536),(56*k/2048,56*k/1536),p,off=.0006,n=96)
    for s in(-1,1): M.disc(CC+CR[:,2]*s*.029,CR,.0250,(1024/2048,(430-s*29*k)/1536),(25*k/2048,25*k/1536),p,off=.0008)
    for i,(c,R) in enumerate(icons()): u,v=120+(i%8)*240,980+(i//8)*180; M.pic(c+R[:,2]*.008-R[:,1]*.0092,R@A([[1,0,0],[0,math.cos(.10),-math.sin(.10)],[0,math.sin(.10),math.cos(.10)]]),.018,.018,((u-68)/2048,(v-68)/1536,(u+68)/2048,(v+68)/1536),p,off=.0002)
    F=frame(nrm((-.35,-.80,.42))); M.pic(A((-.055,3.665,1.355))+F[:,2]*.022,F,.160,.074,((1240-450)/2048,(1370-150)/1536,(1240+450)/2048,(1370+150)/1536),p,off=.0035)
    M.pic(*SHOW,.62,.130,(32/2048,6/1024,2016/2048,422/1024),'print_show',off=.004); M.save(); a=dict(np.load(B+'geo/cars_car_bus_dials.npz')); a['mats']=np.array([str(m)+'_lit' for m in a['mats']]); np.savez(B+'geo/cars_car_bus_dials_lit.npz',**a)
def lamps():
    for l in('','_lit'):
        M=Model('car_bus_lamps'+l); K=M.K
        for s in(-1,1):
            for i in range(6): K.box((s*.55,-2.82+i*.968,2.5865),(.118,.940,.010),bev=.004,m=M.m('tube'+(l or '_off')))
        M.save()
def car():
    M=Model('car_bus'); K=M.K; al,st,po,bl,ru,sc=[M.m(q) for q in('alu','steel','pole','hard','rubber','steel')]; W=1.19
    for s in(-1,1): M.body(upper,(min(s*.86,s*W),-4.36,1.12),(max(s*.86,s*W),4.36,2.51),.0066,'wall',used(upper,.35,7.),.0003,.02,keep=(inside,.020),say='windows'); M.body(lower2,(min(s*.86,s*W),-4.36,.42),(max(s*.86,s*W),4.36,1.13),.0066,'grey',lambda P,n:np.clip(used(lower,.6,7.)(P,n)+.7*np.exp(-((P[:,2]-.56)/.09)**2)*np.clip(rnd(P*[1,9,3],3),0,1),0,1),.0003,.02,keep=(inside,.020),say='walls')
    for y0,y1 in((-4.37,-4.05),(3.75,4.36)): M.body(upper,(-.875,y0,1.12),(.875,y1,2.51),.0066,'wall',None,.0003,.02,keep=(inside,.020),say='ends')
    M.body(floor,(-1.17,-4.34,.46),(1.17,4.34,1.0),.0058,'busfloor',lambda P,n:np.clip((.75*np.exp(-((P[:,0]-.2)/.25)**2)+.25*rnd(P*5,3)-.15)*(n[:,2]>.6)+.8*edge(podium,P,n,.006)*(P[:,2]>.6)*(np.abs(P[:,0])<1),0,1),.00025,.02,say='floor'); M.body(drv,(-1.18,2.58,.45),(-.04,4.33,.65),.0050,'busfloor',lambda P,n:np.clip(np.exp(-(((P[:,0]+.5)/.2)**2+((P[:,1]-3.5)/.2)**2)),0,1),.0002,.015,say='driver floor')
    M.body(desk,(-1.17,3.85,.45),(1.0,4.34,1.05),.0052,'dark',used(desk,.7),.0002,.015,say='desk'); M.body(binnacle,(-.93,3.76,1.0),(-.17,4.29,1.51),.0040,'dark',used(binnacle,.7),.00016,.012,say='binnacle'); M.body(gauge,CC-(.15,.06,.07),CC+(.15,.06,.07),.0017,'gloss',None,.00008,.004,say='gauges'); M.body(console,(-1.16,2.99,.60),(-.92,3.91,1.0),.0044,'dark',used(console,.8),.0002,.014,say='console'); M.body(counter,(-.16,3.29,.50),(.12,3.93,1.25),.0040,'grey',used(counter,1.2),.00018,.012,say='counter'); M.body(machine,(-.20,3.55,1.19),(.09,3.78,1.47),.0026,'black',None,.00012,.006,say='machine'); M.body(halfdoor,(-.075,2.65,.55),(-.015,3.28,1.26),.0036,'grey',used(halfdoor,1.3),.00015,.01,say='half door'); M.body(partition,(-1.13,2.58,.5),(-.02,2.63,1.84),.0044,'grey',used(partition,.8),.0002,.012,say='partition')
    M.body(board,(-.98,3.69,2.29),(.98,4.05,2.61),.0052,'wall',None,.0002,.015,say='board'); M.body(engine,(-1.15,-4.34,.48),(1.15,-3.96,1.40),.0062,'grey',used(engine,.8),.0003,.02,say='engine'); [M.body(ceiling,(-1.13 if s<0 else 0,-4.3,2.42),(0 if s<0 else 1.13,4.1,2.60),.0064,'white',None,.0003,.025,keep=lambda c:(c[:,2]<2.6135)&(inside(c)>.013),say='ceiling') for s in(-1,1)]
    # column and pedals' floor plate, stalks
    ax=-WA; o=WC; K.cyl(o+ax*.055,o+ax*.93,.030,32,m=st); K.lathe(o+ax*.060,ax,[(0,.029),(0,.040),(.01,.052),(.16,.054),(.20,.046),(.21,.032)],40,bl); K.lathe(o+ax*.80,ax,[(0,.032),(.01,.055),(.03,.050),(.05,.068),(.07,.062),(.09,.084),(.115,.080),(.14,.11)],40,ru)
    for s in(-1,1): d=nrm(A((s*1.,.02,.10))); K.tube([o+ax*.105+d*.045,o+ax*.105+d*.10,o+ax*.10+d*.165],[.0062,.0055,.0065],14,bl); K.lathe(o+ax*.10+d*.160,d,[(0,.0065),(.004,.0095),(.034,.0100),(.040,.006),(.041,0)],24,bl)
    # switches
    for i,(c,R) in enumerate(icons()): K.box(c-R[:,1]*.0015,(.030,.012,.040),R@A([[1,0,0],[0,math.cos(.10),-math.sin(.10)],[0,math.sin(.10),math.cos(.10)]]),bev=.0022,m=M.m('black')); K.box(c-R[:,1]*.0002,(.034,.005,.044),R,bev=.0015,m=M.m('satin'))
    F=frame(nrm((-.35,-.80,.42))); mc=A((-.055,3.665,1.355))
    for i in range(6): K.box(mc+F@A(((i-2.5)*.027,-.0055,-.0375)),(.021,.007,.011),F,bev=.002,m=M.m('white') if i<5 else M.m('redplastic'))
    M.pic(mc+F@A((0,-.012,-.085)),frame(nrm((-.35,-.70,.62))),.056,.060,(1090/2048,30/2048,1500/2048,470/2048),'print_paper',n=6,bow=.004)
    # coins on the board, parking brake, gear buttons
    r=np.random.RandomState(4)
    for i in range(14): p=A((.030+r.uniform(-.035,.035),3.52+r.uniform(-.065,.065),1.2305+r.uniform(0,.003))); K.lathe(p,(r.normal(0,.05),r.normal(0,.05),1),[(0,0),(0,.0105),(.0018,.0105),(.0018,0)],24,M.m('brass') if i%3 else M.m('steel'))
    K.box((-1.03,3.30,.968),(.075,.13,.012),A([[1,0,0],[0,.9965,-.083],[0,.083,.9965]]).T,bev=.003,m=M.m('black')); K.tube(spl([(-1.03,3.29,.965),(-1.03,3.27,1.005),(-1.03,3.235,1.030)],10),.006,12,st); K.lathe((-1.03,3.246,1.024),(0,-.78,.62),[(0,.007),(.004,.012),(.030,.0135),(.040,.009),(.042,0)],24,bl)
    for i in range(3): K.box((-1.03,3.50+i*.045,.985+i*.0037),(.034,.034,.012),bev=.003,m=M.m(['redplastic','white','yellow'][i]))
    # poles, rails, stop buttons
    yl=M.m('yellow'); P_=[(.33,2.30),(.46,.66),(.46,-.88),(-.20,.93),(-.20,-1.45),(.46,-2.0),(-.20,-3.05)]
    for x,y in P_:
        K.cyl((x,y,.495),(x,y,2.59),.0165,20,m=po); [K.lathe((x,y,z),(0,0,s),[(0,.040),(.005,.040),(.009,.034),(.030,.022),(.032,.0166)],28,al) for z,s in((.50,1),(2.586,-1))]
        b=A((x,y-.0,1.32)); K.box(b+(0,-.026,0),(.048,.040,.080),bev=.008,m=yl); K.lathe(b+(0,-.045,.008),(0,-1,0),[(0,.0175),(.003,.0175),(.005,.0155),(.0075,.0130),(.008,0)],32,M.m('redplastic')); K.lathe((x,y,1.275),(0,0,1),[(0,.0168),(0,.022),(.09,.022),(.09,.0168)],20,yl)
    for x in(-.30,.40):
        K.cyl((x,2.35,2.20),(x,-3.70,2.20),.0150,16,m=po); [K.lathe((x,y,2.20),(0,s,0),[(0,.015),(.002,.0175),(.012,.0165),(.015,0)],16,po) for y,s in((2.35,1),(-3.70,-1))]
        for y in(2.1,1.0,-.1,-1.2,-2.3,-3.4): K.cyl((x,y,2.20),(x,y,2.588),.0095,12,m=al); K.lathe((x,y,2.20),(0,0,1),[(-.018,.0170),(-.018,.0195),(.022,.0195),(.028,.010)],20,al)
        for y in np.arange(1.7,-3.3,-.42): K.tube(spl([(x-.0,y,2.216),(x-.017,y,2.205),(x-.018,y,2.12),(x-.004,y,2.045),(x+.004,y,2.045),(x+.018,y,2.12),(x+.017,y,2.205),(x+.0,y,2.216)],34),np.full(34,.0060),8,M.m('leather')); K.tube(spl([(x,y-.050,2.035),(x,y-.044,2.052),(x,y,2.056),(x,y+.044,2.052),(x,y+.050,2.035),(x,y+.035,2.000),(x,y,1.990),(x,y-.035,2.000)],30),.0085,12,yl,close=True)
    # luggage shelves above the front wheels
    for s in(-1,1):
        x0,x1=.69,1.10; K.tube(bend([(s*x0,1.42,.93),(s*x0,1.42,1.16),(s*x0,2.42,1.16),(s*x0,2.42,.93)]),.0125,14,al); [K.cyl((s*x,1.44,1.0),(s*x,2.40,1.0),.0085,12,m=al) for x in np.linspace(x0+.03,x1-.02,6)]; [K.cyl((s*x0,y,1.0),(s*(x1+.01),y,1.0),.0100,12,m=al) for y in(1.44,1.92,2.40)]
    if 1: 
        c=A((-.90,1.90,1.158)); R=A([[.99,.12,0],[-.12,.99,0],[0,0,1]]).T; M.body(lambda P:(lambda q:groove(smax(box(q,(0,0,0),(.150,.235,.148),.045)-.004*rnd(q*9,2),-9+0*q[:,0],.01),q[:,2]-.055,.003,.01,.004))(L(P,c,R)),c-(.21,.29,.16),c+(.21,.29,.16),.0046,'glove',lambda P,n:np.clip(.7*rnd(P*12,3),0,1),.0002,.012,say='travel bag'); K.tube(spl([c+R@A((.02,-.08,.146)),c+R@A((.03,-.075,.20)),c+R@A((.03,0,.222)),c+R@A((.03,.075,.20)),c+R@A((.02,.08,.146))],24),.0085,12,M.m('leather')); [K.box(c+R@A((.152,y,.03)),(.004,.030,.10),R,bev=.0015,m=M.m('leather')) for y in(-.12,.12)]
    # doors: bright edges, handles; floor edges in yellow
    for a,b in DOORS: K.box((1.105,(a+b)/2,.501),(.050,abs(a-b)-.03,.010),bev=.002,m=al); K.box((1.045,(a+b)/2,.5015),(.045,abs(a-b)-.05,.005),bev=.001,m=yl); [K.box((1.045+q*.009,(a+b)/2,.5042),(.0022,abs(a-b)-.05,.002),m=M.m('black')) for q in(-1.5,-.5,.5,1.5)]
    K.box((-.225,-2.45,.7215),(.045,1.02,.005),bev=.001,m=yl); K.box((.585,-2.39,.7215),(.045,1.18,.005),bev=.001,m=yl); K.box((-.055,3.45,.6415),(.035,1.68,.005),bev=.001,m=yl); [K.box((x,-.7,.5012),(.022,6.4,.0035),bev=.001,m=al) for x in(-.185,.565)]
    for yy,z in((-.82,1.0),): x=.985; s=1 if yy>0 else -1; K.tube(bend([(1.07,yy+s*.045,.62),(x,yy+s*.045,.62),(x,yy+s*.045,1.92),(1.05,yy+s*.045,1.92)]),.0155,16,po)
    K.tube(bend([(.03,2.605,.56),(.03,2.605,2.05),(-.55,2.605,2.05),(-1.07,2.605,2.05)]),.0155,16,po); K.cyl((-.02,2.605,1.30),(.03,2.605,1.30),.010,12,m=al)
    # route map on the partition, signs
    BK=frame((0,-1,0)); M.pic((-.57,2.588,1.48),BK,.82,.202,(20/2048,1070/2048,2028/2048,1560/2048),'print_paper',off=.0012); K.box((-.57,2.5885,1.48),(.845,.0016,.226),bev=.0004,m=al); M.pic((-.80,2.588,1.20),BK,.20,.130,(690/2048,1610/2048,1320/2048,2020/2048),'print_paper',off=.0008)
    for x,y in((1.0655,2.61),(1.0655,.68)): M.pic((x-.003,y,1.60),frame((-1,0,0)),.105,.068,(20/2048,1610/2048,640/2048,2020/2048),'print_paper',off=.0008)
    # mirror, sun blind, wipers' motor cover, fire extinguisher, driver's flask, ticket on the floor
    K.tube(spl([(.02,3.78,2.36),(.02,3.70,2.30),(.02,3.66,2.22)],10),.007,12,bl); mr=frame(nrm((-.30,-.92,-.10))); mp_=A((.02,3.64,2.14)); M.body(lambda P:(lambda q:smax(box(q,(0,.012,0),(.170,.016,.075),.014),-ext(rr2(q[:,0],q[:,2],.160,.066,.012),q[:,1],.002,.0005),.001))(L(P,mp_,mr)),mp_-(.19,.09,.09),mp_+(.19,.09,.09),.0028,'hard',None,.0001,.006,say='mirror'); M.pic(mp_,mr,.322,.134,(0,0,1,1),'mirror',off=-.0012,n=16,bow=.006)
    K.cyl((-1.0,3.90,2.318),(-.06,3.90,2.318),.020,20,m=al); K.box((-.53,3.918,2.245),(.92,.0015,.13),m=M.m('black')); K.cyl((-.99,3.918,2.182),(-.07,3.918,2.182),.006,12,m=al)
    c=A((-.32,2.655,.645)); K.lathe(c,(0,0,1),[(0,0),(0,.050),(.006,.055),(.30,.055),(.335,.040),(.350,.018),(.365,.018),(.365,0)],40,M.m('redplastic')); K.box(c+(0,.01,.39),(.022,.075,.030),bev=.004,m=bl); K.tube(spl([c+(0,.0,.375),c+(.05,.02,.36),c+(.066,.03,.26),c+(.062,.03,.12)],20),.009,12,bl); K.box(c+(0,-.0,.18),(.116,.112,.020),bev=.003,m=al)
    c=A((-1.03,3.10,.935)); K.lathe(c,(0,.083,1),[(0,0),(0,.036),(.004,.038),(.17,.038),(.180,.034),(.182,.037),(.235,.034),(.240,.030),(.240,0)],40,M.m('tin'),a=.25); M.pic((.33,-.35,.5030),A([[.93,-.36,0],[0,0,1],[.36,.93,0]]).T@np.diag([1,-1,1]),.056,.060,(1090/2048,30/2048,1500/2048,470/2048),'print_paper',off=.0006)
    for g in np.arange(-3.4,2.6,.80):
        for s in(-1,1): K.lathe((s*.88,g,2.4385),(0,0,-1),[(-.012,.040),(0,.040),(.005,.036),(.007,.026),(.003,.020),(.003,0)],32,bl); [K.box((s*.88+q*.011,g,2.4345),(.003,.044,.006),m=bl) for q in(-1,0,1)]
    for s in(-1,1):
        for y in(2.635,.93,-.77,-2.47): [screwhead(K,(s*(1.175-.066-.085*max((z-1.15)/1.6,0)**1.6+(.0)),y,z),(-s*1.,0,0),.0055,sc,a=z) for z in(1.17,1.75,2.40)] if not(s>0 and y>2) else None
    M.save()
def bend(P,r=.05,n=7):
    P=A(P,float); o=[P[0]]
    for i in range(1,len(P)-1): a,b=nrm(P[i-1]-P[i]),nrm(P[i+1]-P[i]); t=np.linspace(0,1,n)[:,None]; o+=list((1-t)**2*(P[i]+a*r)+2*t*(1-t)*P[i]+t*t*(P[i]+b*r))
    return np.array(o+[P[-1]])
def needles():
    from st_cars_coupe import needle; needle('car_bus_needle',.0450,.011,.0012,.0085,'needlew'); needle('car_bus_needle_small',.0175,.0045,.0008,.0040,'needlew')
def all_(): needles(); digits(); seat(); driver(); wheel(); pedals(); dials(); lamps(); car()
if __name__=='__main__': [globals()[n]() for n in sys.argv[1:]] if len(sys.argv)>1 else all_()
