"""the inside of the farm jeep: painted sheet metal, screws, rubber, dried mud: python st_cars_jeep.py [part ...] -> geo/cars_car_jeep*.npz"""
from st_cars_kit import *
AT=A((-.38,-.30,.585)); FL=.585; WC,WA,WR=A((-.38,.275,1.10)),A((0,-.788,.616)),.19; WM=frame(WA); JN=nrm((0,-math.cos(math.radians(7)),math.sin(math.radians(7)))); JR=frame(JN)
WIN=[(1,-.36,.46),(1,-1.18,-.50),(1,-1.94,-1.28)]
def edge(fn,P,n,e=.004): return np.clip(1+ev(fn,P-n*e)/e,0,1)
def used(fn,k=1.,s=22.,seed=5,e=.004): return lambda P,n:np.clip(1.5*edge(fn,P,n,e)*np.clip(.55+.8*rnd(P*s,seed),0,1)*k+np.clip(rnd(P*s*.6,seed+2)-.95,0,1)*2,0,1)
def inside(P):
    """how far inside of the outer sheet metal"""
    x,y,z=P.T; h=np.clip((z-1.17)/.7,0,1.2); a=.845-.075*h-np.abs(x); f=(.60-.075*h-.24*np.clip((z-1.12)/.74,0,1.2)-y)*.95; r=y+2.05-.125*h; X=np.clip(np.abs(x)/.775,0,1); b=np.clip(np.abs(2*(y+2.02)/2.32-1),0,1); t=1.86+.075*(1-X**5)*(1-b**9)-z; return smin(smin(a,smin(f,r,.05),.07),t,.03)
def panes(P):
    x,y,z=P.T; o=np.full(len(P),9.); s=np.abs(x)>.66
    for _,a,b in WIN: o=np.minimum(o,np.where(s,rr2(y-(a+b)/2,z-1.485,(b-a)/2,.26,.045),9))
    o=np.minimum(o,np.where(y<-1.75,rr2(x,z-1.485,.50,.235,.05),9)); return np.minimum(o,np.where(y>.2,rr2(x,z-1.52,.70,.275*1.05,.05),9))
def upper(P):
    s=inside(P); z=P[:,2]; d=np.maximum(s-.034,-(s-.006)); d=smax(d,-(panes(P)-.0045),.006); d=smax(d,1.1965-z,.004); return smax(d,z-1.862,.004)
def roof(P):
    x,y,z=P.T; s=inside(P); t=np.zeros(len(P))
    for c in(-1.62,-1.10,-.58,-.06): t=np.maximum(t,.022*np.clip((.034-np.abs(y-c))/.010,0,1))
    d=np.maximum(s-.0175-t-.0012*rnd(P*5,1),-(s-.0055)); return np.maximum(d,1.835-z)*.8
def lower(P):
    x,y,z=P.T; a=np.abs(x); s=inside(P); t=.016+.030*np.maximum(ss(z,1.115,1.135),1-ss(z,.655,.675)); dr=(y<.52)&(y>-.44); fr=np.maximum(ss(np.abs(y-.04),.425,.440),0); t=np.where(dr,np.maximum(t,.016+.030*fr),t)
    for c in(-.80,-1.20,-1.66): t=np.maximum(t,np.where(y<-.46,.016+.020*np.clip((.030-np.abs(y-c))/.008,0,1),0))
    t=t+.004*np.where(dr,np.clip((.10-np.abs(z-.90))/.01,0,1)*np.clip((.34-np.abs(y-.04))/.01,0,1),0); d=np.maximum(s-t-.0009*rnd(P*2.2,2),-(s-.005)); d=smax(d,-(np.maximum(np.hypot(y+1.12,z-.38)-.462,.50-a)),.003); d=smax(d,z-1.192,.004); d=np.maximum(d,.575-z); d=np.maximum(d,-(a-.70)*(y>-1.95)); 
    for g in(.520,-.440): d=groove(d,np.where(a>.6,y-g,1),.0045,.03,.003)
    return np.maximum(d,y-.57)*.85
def gate(P):
    x,y,z=P.T; s=y+2.05; t=.016+.026*np.maximum(np.maximum(ss(z,1.10,1.12),1-ss(z,.66,.68)),ss(np.abs(x),.60,.62))+.012*np.clip((.022-np.abs(np.abs(x)-.26))/.008,0,1); d=np.maximum(np.maximum(s-t,-(s-.005)),np.abs(x)-.805); d=np.maximum(np.maximum(d,z-1.192),.575-z); return groove(d,np.abs(x)-.655,.004,.03,.003)*.85
def tub(P):
    """floor, tunnel, toe board, fire wall, wheel boxes, one sheet behind the other"""
    x,y,z=P.T; a=np.abs(x); f=z-FL+.002; toe=(z-FL+.002-np.clip((y-.36)*.62,0,.2))*.85; f=np.maximum(f,-9)*1.; f=np.minimum(f,toe); h=.165+.02*ss(y,.1,.5); top=np.interp(y,[-.62,-.25,.05,.30,.56],[.60,.665,.700,.705,.80]); f=smin(f,smax((a-h)*.97,(z-top)*.95,.045),.02); w=smax(smax((.515-a),z-.857,.03),np.abs(y+1.12)-.485,.03); f=smin(f,np.maximum(w,a-.82),.008); f=np.minimum(f,-(y-.543)*1.); 
    r=.0045*np.clip(np.cos(x*TAU/.085)*3-1.4,0,1)*((y<-1.62)|((y<-.62)&(y>-.98)))*(a<.50); f=f-r-.0010*rnd(P*5,3); f=smax(f,-np.maximum(np.hypot(y+1.12,z-.38)-.456,.540-a),.003); return np.maximum(f*.93,-(z-.55))
def matf(P):
    x,y,z=P.T; a=np.abs(x); u=np.abs(a-.40)-.185; b=np.maximum(tub(P)-.0125-.0035*np.clip(np.cos(a*TAU/.026)*3+.4,0,1)*(u<-.03),-(tub(P)-.001)); e=smax(u,np.maximum(y-.515,-(y+.02)),.03); return smax(b,e,.004)
def mud(P):
    x,y,z=P.T; a=np.abs(x); n=rnd(P*[7,7,0]+[3,1,0],7); f_=ss(a,.185,.25)*(1-ss(a,.565,.60))*ss(y,.02,.09); m=rnd(P*[31,31,8],8); k=.0125*np.clip(.55+.75*n+.35*m-1.6*np.clip(((a-.40)/.16)**2+((y-.22)/.22)**2-.5,0,2),0,1)*f_+.0022*m*f_-.004*(1-f_); return smax((tub(P)-.0148-k),-(k-.0025),.002)*.75
PROF=[(.566,1.226),(.456,1.223),(.441,1.211),(.4225,1.060),(.431,1.044),(.566,1.044)]
def dash(P):
    x,y,z=P.T; d=ext(poly(y,z,PROF)-.0007*rnd(P*9,2),x,.782,.004); d=smax(d,-ext(rr2(x-.46,z-1.128,.235,.050,.012),y-.42,.022,.003),.006); d=smax(d,-(inside(P)-.012),.004); [d:=soft(d,np.where(y<.5,np.hypot(x-c,z-1.128)-.0,1),.012,.0010) for c in(.195,.715)]; return smin(d,ext(poly(y,z,[(.431,1.048),(.425,1.030),(.436,1.026),(.45,1.044)]),x,.775,.003),.006)
def plate(P): q=L(P,(-.21,.4285+.0,1.1305),JR); return ext(rr2(q[:,0],q[:,2],.238,.0665,.012),q[:,1]-.003,.0062,.0022)
def cush(P):
    x,y,z=P.T; u=np.clip(np.abs(x)/.225,0,1); t=.190+.012*np.cos(u*math.pi/2)+.012*ss(y,.05,.24)-.010*np.exp(-((x/.12)**2+((y+.03)/.12)**2)); d=smax(np.maximum(z-t,.098-z),rr2(x,y,.232,.235,.045),.026); p=(z>.16)&(np.abs(y)<.19); [d:=soft(d,np.where(p,x-g,1),.0030,.0070) for g in(-.135,-.08,-.027,.027,.08,.135)]; d=soft(d,np.where(z>.15,np.abs(y)-.192,1),.0028,.005); d=d-.0016*rnd(P*9,4)-.0006*rnd(P*31,5); k=np.hypot((x-.15)/2.2,(y-.125)+.25*(x-.15)); return smax(d,-(k-.0075-.003*rnd(P*60,2)),.003)
def foam(P): x,y,z=P.T; return smax(z-.186-.0012*rnd(P*130,2),np.maximum(np.abs(x-.15)-.05,np.abs(y-.125)-.03),.004)*.8
def backr(P):
    q=L(P,(0,-.205,.425),A([[1,0,0],[0,.985,.17],[0,-.17,.985]]).T); x,y,z=q.T; f=y-.030-.012*np.cos(np.clip(x/.21,-1,1)*math.pi/2)+.012*np.exp(-((x/.12)**2+(z/.12)**2)); d=smax(np.maximum(f,-(y+.030)),rr2(x,z,.222,.185,.05),.024); p=(y>0)&(np.abs(z)<.15); [d:=soft(d,np.where(p,x-g,1),.0030,.0065) for g in(-.135,-.08,-.027,.027,.08,.135)]; d=soft(d,np.where(y>0,np.abs(z)-.152,1),.0028,.005); return d-.0015*rnd(P*9,6)-.0006*rnd(P*31,7)
def seat():
    M=Model('car_jeep_seat'); K=M.K; st,bl=M.m('bare'),M.m('bakelite'); w=lambda P,n:np.clip(.7*np.exp(-(P[:,0]/.13)**2)+.5*np.exp(-((P[:,1]-.21)/.03)**2)+.3*rnd(P*13,2)-.15,0,1); M.body(cush,(-.24,-.245,.09),(.24,.245,.24),.0024,'vinyl',w,.00015,.01,say='cushion'); M.body(foam,(.09,.09,.16),(.21,.16,.19),.0018,'foam',None,.0001,say='foam'); M.body(backr,(-.23,-.30,.22),(.23,-.11,.64),.0024,'vinyl',w,.00015,.01,say='back')
    M.body(lambda P:np.maximum(box(P,(0,.0,.05),(.224,.226,.049),.006),-box(P,(0,-.0,.03),(.215,.217,.05),.003)),(-.23,-.235,0),(.23,.235,.10),.003,'farm',lambda P,n:used(lambda Q:box(Q,(0,0,.05),(.224,.226,.049),.006))(P,n),.0002,say='box')
    for s in(-1,1): K.tube(bend_([(s*.205,-.20,.085),(s*.205,-.225,.16),(s*.205,-.255,.40),(s*.205,-.275,.585),(s*.17,-.279,.605),(0,-.281,.608)]),.0105,14,st); [K.lathe((s*.2155,-.262+.0*q,q),(s,0,0),[(0,.009),(.004,.009),(.006,.006),(.006,0)],6,M.m('steel')) for q in(.30,.48)]
    # piping along the edge, patch of tape
    t=np.linspace(0,TAU,121)[:-1]; e=lambda a,b,r:np.stack([np.sign(np.cos(t))*np.abs(np.cos(t))**.28*a,np.sign(np.sin(t))*np.abs(np.sin(t))**.28*b],1); q=e(.2305,.2335,0); K.tube(np.c_[q,np.full(120,.165)],.0034,8,M.m('vinyl'),close=True); K.tube(np.c_[q,np.full(120,.108)],.0030,8,M.m('vinyl'),close=True)
    M.body(lambda P:np.maximum(np.maximum(cush(P)-.0008,-(cush(P)+.0004)),rr2((P[:,0]+.12)*.97+.2*(P[:,1]-.1),P[:,1]-.10-.2*(P[:,0]+.12),.058,.024,.003)+.0012*np.sin(P[:,0]*900)),(-.21,.05,.15),(-.03,.16,.24),.0011,'tape',lambda P,n:np.clip(.5+rnd(P*40,2),0,1)*.6,.00006,.003,say='tape'); M.save()
def bend_(P,n=8): return spl(P,40)
def wheel():
    M=Model('car_jeep_wheel'); an=lambda P:np.arctan2(P[:,0],P[:,2]); r=np.random.RandomState(6); cr=r.uniform(-3,3,7)
    def rim(P):
        a=an(P); e=np.hypot(np.hypot(P[:,0],P[:,2])-WR,P[:,1])-.0102-.0011*np.cos(a*46)*np.clip(P[:,1]/.008,0,1); d=e
        for c in cr: d=smax(d,-(np.hypot((a-c-.004*np.sin(P[:,1]*700))*WR,np.maximum(-e,0)*.35)-.00035),.0004)
        return d*.9
    M.body(rim,(-.205,-.013,-.205),(.205,.013,.205),.0017,'bakelite',lambda P,n:np.clip(.9*np.exp(-((an(P)+.9)/.5)**2)+.5*np.exp(-((an(P)-1.1)/.4)**2)+.3*rnd(P*30,3),0,1),.00007,.004,say='rim'); K=M.K; bl,st,ch=M.m('bakelite'),M.m('bare'),M.m('chrome')
    for a in(-1.571,1.571,math.pi):
        e=A((math.sin(a),0,math.cos(a))); p=spl([e*.020+(0,.050,0),e*.075+(0,.034,0),e*.135+(0,.012,0),e*.184],16); f=np.cross([0,1.,0],e)
        for k in(-1,1): K.tube(p+f*k*np.linspace(.013,.008,16)[:,None],.0042,10,st)
        M.body(lambda P:(lambda u:smin(caps(P,e*.168+(0,.004,0),e*.186,.0125,.0108),1+0*u,.001))(0),e*.178-.03,e*.178+.03,.0016,'bakelite',None,.0001,say='socket')
    K.lathe((0,.075,0),(0,-1,0),[(0,.040),(.016,.043),(.030,.041),(.036,.034),(.036,0)],56,bl); K.lathe((0,.0405,0),(0,-1,0),[(0,.0300),(.0035,.0300),(.0045,.0288),(.0045,.0265)],56,ch); K.lathe((0,.0400,0),(0,-1,0),[(0,.0260),(.008,.0258),(.0125,.022),(.0142,.012),(.0145,0)],48,bl); M.save()
def pedals():
    for n in('clutch','brake','gas'):
        M=Model('car_jeep_'+n); K=M.K; w,h=(.033,.029) if n!='gas' else (.024,.047); c=A((0,.013,-.258)); R=frame(nrm((0,-.90,.43))); K.cyl((-.028,0,0),(.028,0,0),.012,20,m=M.m('steel')); a=spl([(0,0,0),(0,.026,-.12),(0,.020,-.20),c+(0,.006,.0)],16); st=M.m('steel')
        for i in range(15): d=a[i+1]-a[i]; e=nrm(d); K.box((a[i]+a[i+1])/2,(.009,.022,np.linalg.norm(d)*1.12),np.stack([[1,0,0],np.cross(e,[1,0,0]),e],1),bev=.001,m=st)
        def f(P):
            q=L(P,c,R); e=rr2(q[:,0],q[:,2],w,h,.006); g=(np.abs(q[:,0])<w-.006)&(np.abs(q[:,2])<h-.005); r=.0016*np.maximum(np.clip(np.cos((q[:,0]+q[:,2])*TAU/.0125)*4-2.6,0,1),np.clip(np.cos((q[:,0]-q[:,2])*TAU/.0125)*4-2.6,0,1))*g; return ext(e,q[:,1]+r/2,.0030+r/2,.0014)*.8
        M.body(f,c-.07,c+.07,.0012,'steel',lambda P,n_:np.clip(np.exp(-(((P[:,0])/(w*.8))**2+((P[:,2]-c[2])/(h*.8))**2))*1.1,0,1),.00007,.003,say='pad'); M.save()
def lever():
    M=Model('car_jeep_lever'); K=M.K; p=spl([(0,0,-.01),(.004,-.005,.12),(-.008,-.045,.25),(-.030,-.120,.355),(-.040,-.175,.425)],40); K.tube(p,np.linspace(.0085,.0068,40),18,M.m('bare')); K.lathe(p[-1]-(p[-1]-p[-2])*2.5,p[-1]-p[-2],[(0,.0095),(.006,.0125),(.016,.0205),(.027,.0235),(.038,.0205),(.045,.0125),(.047,0)],40,M.m('bakelite')); K.lathe((0,0,-.004),(0,-.04,1),[(0,.052),(.004,.052),(.006,.045),(.016,.043),(.020,.034),(.026,.038),(.032,.028),(.038,.032),(.044,.022),(.050,.025),(.058,.0125),(.064,.0085)],40,M.m('rubber')); K.box((0,0,-.003),(.135,.125,.003),bev=.001,m=M.m('farm')); [K.lathe((s*.058,t*.053,-.0015),(0,0,1),[(0,.006),(.003,.006),(.004,.004),(.004,0)],6,M.m('steel')) for s in(-1,1) for t in(-1,1)]; M.save()
    M=Model('car_jeep_transfer'); K=M.K; p=spl([(0,0,-.012),(0,.004,.07),(0,-.018,.155),(0,-.028,.195)],20); K.tube(p,.0062,14,M.m('bare')); K.lathe(p[-1]-(p[-1]-p[-2])*1.5,p[-1]-p[-2],[(0,.007),(.004,.011),(.012,.0165),(.021,.0165),(.029,.010),(.031,0)],32,M.m('redplastic')); K.lathe((0,0,-.006),(0,0,1),[(0,.026),(.004,.026),(.008,.018),(.014,.019),(.020,.012),(.028,.0065)],28,M.m('rubber')); M.save()
def dials():
    M=Model('car_jeep_dials'); p='print_jeep'; y=lambda z:.4290+(z-1.130)*.1228; k=9.4
    M.disc((-.38,y(1.130)-.0040,1.1305),JR,.0500,(490/2048,500/1024),(50*k/2048,50*k/1024),p,off=.0002,n=96)
    for i,x in enumerate((-.19,-.115,-.04)): M.disc((x,y(1.160)-.0040,1.1605),JR,.0260,((1210+(i%2)*560)/2048,(260+(i//2)*500)/1024),(26*k/2048,26*k/1024),p,off=.0002)
    for i,x in enumerate((-.205,-.160,-.115,-.070,-.025)): j=(0,1,2,5,4)[i]; u,v=1560+(j%3)*160,680+(j//3)*170; M.pic((x,y(1.108)-.0042,1.108),JR,.0125,.0125,((u-62)/2048,(v-62)/1024,(u+62)/2048,(v+62)/1024),p,off=.0002)
    M.save(); a=dict(np.load(B+'geo/cars_car_jeep_dials.npz')); a['mats']=np.array(['print_jeep_lit']); np.savez(B+'geo/cars_car_jeep_dials_lit.npz',**a)
def bolt(K,p,n,r,m): n=nrm(n); K.lathe(A(p)-n*.0004,n,[(0,r*1.5),(r*.25,r*1.5),(r*.3,r*1.3)],20,m); K.lathe(A(p)+n*r*.25,n,[(0,r),(r*.75,r),(r*.9,r*.8),(r*.9,0)],6,m)
def car():
    M=Model('car_jeep'); K=M.K; st,bl,ch,gr,sc,ru=[M.m(q) for q in('bare','bakelite','chrome','farm','steel','rubber')]; full=((-.86,-2.07,.55),(.86,.62,1.96))
    M.body(tub,(-.82,-2.04,.56),(.82,.56,1.06),.0042,'farmfloor',lambda P,n:np.clip(used(tub,1.,14.)(P,n)+.9*np.clip(n[:,2],0,1)*(P[:,1]<-.6)*np.clip(rnd(P*7,4)+.3,0,1)*(P[:,2]<.75)+.8*np.clip(n[:,2],0,1)*(P[:,1]>-.6)*np.clip(rnd(P*9,8)+.1,0,1),0,1),.0004,.02,say='tub'); M.body(lower,(-.85,-2.03,.57),(.85,.58,1.20),.0038,'farm',used(lower,1.1,12.),.00045,.014,keep=lambda c:inside(c)>.0075,say='sides'); M.body(gate,(-.81,-2.05,.57),(.81,-1.99,1.20),.0034,'farm',used(gate,1.1,12.),.0002,.014,keep=lambda c:inside(c)>.0075,say='gate')
    M.body(upper,(-.86,-2.06,1.19),(.86,.60,1.875),.0040,'farm_cream',lambda P,n:np.clip(used(upper,.7,12.)(P,n),0,1),.00022,.014,keep=lambda c:inside(c)>.012,say='frames'); M.body(roof,(-.80,-2.04,1.83),(.80,.34,1.95),.0044,'farm_cream',None,.0002,.02,keep=lambda c:inside(c)>.0080,say='roof')
    M.body(matf,(-.60,-.03,.575),(.60,.525,.72),.0024,'mudmat',lambda P,n:np.clip(.9*np.exp(-(((np.abs(P[:,0])-.40)/.10)**2+((P[:,1]-.33)/.12)**2))+.3*rnd(P*17,4),0,1),.00016,.007,say='mats'); M.body(mud,(-.60,.0,.57),(.60,.50,.72),.0030,'mud',None,.00035,.006,say='mud')
    M.body(dash,(-.80,.41,1.02),(.80,.58,1.235),.0028,'farm',used(dash,1.2,18.),.00014,.008,say='dash'); M.body(plate,(-.455,.41,1.06),(.035,.445,1.20),.0016,'bakelite',used(plate,1.,30.,e=.0018),.00008,.004,say='plate')
    y=lambda z:.4290+(z-1.130)*.1228; q=lambda x,z,u=0.:A((x,y(z),z))+JN*u
    for x,z,r in((-.38,1.130,.0505),(-.19,1.160,.0265),(-.115,1.160,.0265),(-.04,1.160,.0265)): K.lathe(q(x,z,-.004),JN,[(0,r+.0045),(.0060,r+.0045),(.0092,r+.0030),(.0100,r+.0010),(.0086,r-.0006),(.0030,r-.0012)],96,ch)
    for x in(-.440,.020):
        for z in(1.073,1.188): screwhead(K,q(x,z,.0040),JN,.0042,sc,a=x*9+z*7)
    for i,x in enumerate((-.205,-.160,-.115,-.070,-.025)):                                 # tumbler switches
        c=q(x,1.0835,.004); K.lathe(c,JN,[(0,.0078),(.0025,.0078),(.0032,.0068),(.0032,0)],6,ch); K.lathe(c+JN*.003,JN,[(0,.0052),(.004,.0050),(.005,.004)],20,ch); d=nrm(JN+A((0,0,.42 if i in(1,3) else -.42))); K.lathe(c+JN*.005,d,[(0,.0021),(.010,.0027),(.0155,.0036),(.0185,.0034),(.0205,.0018),(.021,0)],18,sc)
    c=q(.075,1.150,-.0005); K.lathe(c,JN,[(0,.0150),(.004,.0150),(.006,.0132),(.010,.0125),(.011,.011),(.011,0)],40,ch); K.box(c+JN*.018,(.0022,.026,.0080),np.stack([JR[:,0],JN,JR[:,2]],1)@np.eye(3),bev=.0004,m=sc); K.lathe(c+JN*.034-JR[:,0]*.0014,JR[:,0],[(0,.0125),(.0028,.0125),(.0028,0)],32,M.m('brass')); K.lathe(c+JN*.034-JR[:,0]*.0014,-JR[:,0],[(0,.0125),(.0002,0)],32,M.m('brass')); h=c+JN*.0425; K.tube([h+A((math.sin(t)*.010,0,-.009+.010*math.cos(t))) for t in np.linspace(0,TAU,29)[:-1]],.0009,6,sc,close=True); K.box(h+A((.001,-.001,-.045)),(.026,.0026,.052),A([[.97,-.24,0],[.24,.97,0],[0,0,1]]).T,bev=.0009,m=M.m('tag')); K.lathe(h+A((.001,-.0035,-.0245)),(0,-1,0),[(0,.0040),(.0012,.0036),(.0010,.0022)],20,M.m('brass'))
    knob(K,q(.150,1.150,.0),JN,.0125,.016,bl,18); knob(K,q(.150,1.090,.0),JN,.0125,.016,bl,18); K.tube([q(.075,1.088,0),q(.075,1.088,.030)],.0035,12,sc); K.lathe(q(.075,1.088,.028),JN,[(0,.006),(.004,.011),(.012,.0115),(.016,.008),(.017,0)],28,bl)
    for x in np.r_[-.74,-.60,.205,.715]: screwhead(K,q(x,1.128,-.002),JN,.0048,sc,a=x*13)
    [screwhead(K,(x,.500,1.2252),(0,0,1),.0045,sc,a=x*11) for x in np.linspace(-.72,.72,9)]
    K.tube(spl([(.27,.428,1.128),(.27,.392,1.128),(.285,.372,1.128),(.46,.368,1.128),(.635,.372,1.128),(.65,.392,1.128),(.65,.428,1.128)],60),.0088,18,ru); [K.lathe((x,.4315,1.128),(0,-1,.12),[(0,.019),(.004,.019),(.006,.012),(.006,0)],28,sc) for x in(.27,.65)]
    # vent flaps and rod, column, stalk, horn wire
    ax=-WA; o=WC; K.cyl(o+ax*.055,o+ax*.345,.0205,40,m=gr); K.cyl(o+ax*.050,o+ax*.105,.0265,40,m=bl); K.box((-.38,.418,1.022),(.085,.050,.026),bev=.004,m=gr); K.tube(spl([o+ax*.085+(-.02,0,0),o+ax*.080+(-.07,-.002,.006),o+ax*.074+(-.125,-.006,.018)],14),.0036,10,ch); K.lathe(o+ax*.074+(-.118,-.0055,.0165),(-.92,-.06,.25),[(0,.0045),(.004,.0072),(.014,.0078),(.020,.005),(.021,0)],20,bl); K.tube(spl([o+ax*.10+(.02,0,-.02),o+ax*.16+(.045,0,-.05),(-.33,.45,.93),(-.30,.535,.90)],30),.0028,8,ru)
    # wires below the dashboard, fuse box, bonnet lever
    r=np.random.RandomState(3)
    for i in range(9): x0=r.uniform(-.44,.0); x1=x0+r.uniform(-.2,.25); K.tube(spl([(x0,.47,1.05),(x0+.02,.46+r.uniform(-.01,.03),1.01-r.uniform(0,.03)),((x0+x1)/2,.49,.995-r.uniform(0,.04)),(x1,.535,1.0+r.uniform(-.05,.03))],24),.0016,6,[ru,M.m('redplastic'),M.m('brass'),bl][i%4])
    K.tube(np.stack([np.linspace(-.70,.62,60),.500+.006*np.sin(np.linspace(0,18,60)),1.030+.005*np.sin(np.linspace(0,11,60))],1),.0075,12,M.m('tape')); K.box((-.12,.520,.935),(.115,.040,.070),bev=.003,m=bl); [screwhead(K,(-.12+s*.045,.4995,.935),(0,-1,0),.004,sc) for s in(-1,1)]
    # tray below the dashboard, on the passenger's side
    M.body(lambda P:np.maximum(np.abs(ext(poly(P[:,1],P[:,2],[(.60,.955),(.355,.945),(.345,.985),(.345,1.2),(.60,1.2)]),P[:,0]-.475,.285,.008))-.0010,P[:,2]-.984),(.18,.33,.93),(.78,.55,.99),.0024,'farm',lambda P,n:np.clip(np.clip((P[:,2]-.972)/.01,0,1)*(.6+rnd(P*20,1))+.6*np.clip(rnd(P*16,2),0,1)*np.clip(n[:,2],0,1),0,1),.00016,.008,say='tray')
    # waist: handles, winders, latches, straps
    for s in(-1,1):
        X=.802; n=A((-s*1.,0,0)); p=lambda yy,z,u=0.:A((s*(X-u),yy,z)); bolt(K,p(-.33,1.158,-.0),n,.005,sc)
        K.tube(spl([p(-.40,1.045,-.02),p(-.40,1.045,.022),p(-.385,1.045,.034),p(-.29,1.045,.034),p(-.275,1.045,.022),p(-.275,1.045,-.02)],40),.0062,14,ch); K.lathe(p(.20,.985,-.030),n,[(0,.030),(.024,.028),(.030,.020),(.034,.012),(.044,.011),(.046,0)],36,ch); K.box(p(.165,1.000,.016),(.007,.095,.014),A([[1,0,0],[0,.92,-.39],[0,.39,.92]]).T,bev=.0025,m=ch); K.lathe(p(.123,1.018,.018),n,[(0,.0075),(.004,.0085),(.020,.0100),(.026,.007),(.027,0)],24,bl); K.box(p(-.335,1.095,.006),(.010,.075,.034),bev=.003,m=st); K.box(p(-.32,1.095,.016),(.007,.070,.012),bev=.003,m=ch)
        belt_(M,[p(.36,.90,-.028),p(.33,.885,-.010),p(.22,.872,.004),p(.10,.885,-.010),p(.07,.90,-.028)],.012,n); [bolt(K,p(yy,.900,-.030),n,.0045,sc) for yy in(.365,.065)]
        for yy in np.linspace(-.40,.48,6): screwhead(K,p(yy,.632,-.001),n,.0035,sc,a=yy*9)
        for yy in(-.62,-1.0,-1.45,-1.85): bolt(K,p(yy,1.16,-.001),n,.0045,sc)
        K.box((s*.42,.232,1.8175),(.30,.012,.105),A([[1,0,0],[0,.86,.5],[0,-.5,.86]]),bev=.005,m=M.m('vinyl')); [K.lathe((s*(.42+d),.262,1.838),(0,-.6,-.8),[(0,.011),(.010,.010),(.014,.006),(.014,0)],20,sc) for d in(-.13,.13)]
    K.box((.18,.270,1.795),(.115,.045,.062),A([[1,0,0],[0,.95,.31],[0,-.31,.95]]),bev=.006,m=bl); K.tube(spl([(.24,.262,1.80),(.40,.255,1.812),(.62,.245,1.812),(.71,.25,1.77),(.735,.335,1.60),(.765,.47,1.30)],50),.0030,8,ru)
    K.lathe((0,-.32,1.934),(0,0,-1),[(0,.048),(.006,.048),(.010,.042)],48,sc); K.lathe((0,-.32,1.925),(0,0,-1),[(0,.041),(.012,.038),(.020,.026),(.022,0)],48,M.m('lens')); K.lathe((0,.258,1.795),(0,.25,-.97),[(0,.016),(.004,.016),(.006,.006),(.080,.0055)],20,sc)
    # rear bench
    def bn(P): x,yy,z=P.T; t=.892+.008*np.cos(np.clip(x/.6,-1,1)*math.pi/2)-.008*np.exp(-(((np.abs(x)-.36)/.12)**2+((yy+1.27)/.13)**2)); d=smax(np.maximum(z-t,.862-.10*(np.abs(x)<.50)-z),rr2(x,yy+1.225,.590,.235,.04),.022); p=(z>.86)&(np.abs(yy+1.225)<.19); [d:=soft(d,np.where(p,x-g,1),.0030,.006) for g in np.arange(-9,10)*.058]; return soft(d,np.where(z>.86,np.abs(yy+1.225)-.193,1),.0028,.005)-.0015*rnd(P*8,4)
    def bb(P): q_=L(P,(0,-1.475,1.155),A([[1,0,0],[0,.988,.155],[0,-.155,.988]]).T); x,yy,z=q_.T; d=smax(np.maximum(yy-.030-.008*np.cos(np.clip(x/.58,-1,1)*math.pi/2),-(yy+.028)),rr2(x,z,.585,.200,.05),.022); p=(yy>0)&(np.abs(z)<.165); [d:=soft(d,np.where(p,x-g,1),.0030,.006) for g in np.arange(-9,10)*.058]; return soft(d,np.where(yy>0,np.abs(z)-.168,1),.0028,.005)-.0015*rnd(P*8,5)
    w=lambda P,n:np.clip(.5*np.exp(-((np.abs(P[:,0])-.36)/.15)**2)+.3*rnd(P*12,3)-.1,0,1); M.body(bn,(-.60,-1.47,.75),(.60,-.98,.92),.0032,'vinyl',w,.0002,.01,say='bench'); M.body(bb,(-.60,-1.56,.94),(.60,-1.40,1.37),.0032,'vinyl',w,.0002,.01,say='bench back')
    for x in(-.44,.44): K.box((x,-1.225,.668),(.030,.40,.030),bev=.003,m=gr); [K.box((x,yy,.72),(.028,.028,.28),bev=.003,m=gr) for yy in(-1.05,-1.41)]; K.tube(spl([(x,-1.44,.80),(x,-1.485,.92),(x,-1.535,1.30)],14),.011,12,st)
    # hand brake between the seats, seat belts
    K.tube(spl([(0,-.27,.70),(0,-.17,.765),(0,-.05,.835)],14),.0085,14,st); K.tube([(0,-.105,.803),(0,.005,.866)],.0140,20,ru); K.cyl((0,.003,.865),(0,.016,.8725),.0055,14,m=ch); K.box((0,-.24,.690),(.040,.16,.030),bev=.004,m=gr)
    for s in(-1,1): bolt(K,(s*.790,-.52,1.52),(-s*1.,0,0),.007,sc); belt_(M,[(s*.785,-.52,1.52),(s*.780,-.51,1.30),(s*.775,-.50,.95),(s*.768,-.48,.66)],.0235,(-s*1.,.3,0),'belt'); K.box((s*.772,-.50,1.06),(.007,.052,.046),bev=.0015,m=ch)
    M.save()
def belt_(M,P,w,n,mat='strap'):
    from st_cars_coupe import belt; belt(M,P,w,[n,n],'leather' if mat=='strap' else mat,.0012)
def things():
    """what tells of Sepp: straw, bale twine, a tin of screws, gloves, the newspaper of the valley"""
    M=Model('car_jeep_things'); K=M.K; r=np.random.RandomState(11); sw=M.m('straw')
    def drop(x,y,z0,z1): z=np.linspace(z0,z1,200); d=tub(np.stack([np.full(200,x),np.full(200,y),z],1)); return z[np.argmax(d<0)]
    for i in range(430):
        back=i<300; x,y=(r.uniform(-.48,.48),r.uniform(-1.97,-1.58)) if back else (r.choice([-.40,.40])+r.normal(0,.09),r.uniform(.02,.42)) if i<350 else (r.uniform(-.5,.5),r.uniform(-.96,-.66)); z=drop(x,y,1.0,.56)+(.0035 if not 300<=i<350 else .0185)+(r.uniform(0,.03) if back else 0); l=r.uniform(.03,.16) if back else r.uniform(.015,.06); a=r.uniform(0,TAU); d=A((math.cos(a),math.sin(a),r.normal(0,.07)))*l/2; p=A((x,y,z)); K.tube([p-d,p+A((0,0,r.uniform(0,.004))),p+d],r.uniform(.0009,.0019),5,sw,a=r.uniform(0,1))
    c=A((.27,-1.72,.655)); t=np.linspace(0,46*TAU,2300); u=t/t[-1]*7.3*TAU; R_=.062+.003*np.sin(t*3.1); n=np.stack([np.cos(t),np.sin(t),np.zeros_like(t)],1); a1=.9*np.sin(u); q=np.stack([n[:,0]*np.cos(a1),n[:,1],n[:,0]*np.sin(a1)],1); q=np.stack([q[:,0]*np.cos(u)-q[:,1]*np.sin(u),q[:,0]*np.sin(u)+q[:,1]*np.cos(u),q[:,2]],1)*R_[:,None]*[1,1,.92]; tail=spl([q[-1]*1.0,q[-1]*1.15+A((.02,.02,-.03)),(.10,.06,-.066),(.17,.02,-.068),(.24,.08,-.069),(.30,.03,-.069)],160); K.tube(np.concatenate([q,tail])+c,.0019,5,M.m('twine'))
    # the tin: open, half full of screws
    tn=A((.255,.455,.9545)); K.lathe(tn,(0,0,1),[(.0012,0),(.0012,.0365),(.0,.0372),(.002,.0382),(.052,.0382),(.054,.0392),(.056,.0382),(.0545,.0372),(.003,.0372),(.003,0)],72,M.m('tin'))
    for i in range(70):
        a,b=r.uniform(0,TAU),r.uniform(0,1)**.5*.027; p=tn+A((b*math.cos(a),b*math.sin(a),.012+r.uniform(0,.022))); d=nrm(r.normal(size=3)*[1,1,.45]); l=r.uniform(.010,.026); rr=r.uniform(.0014,.0024); m=M.m(['steel','brass','bare'][r.randint(3)]); K.lathe(p-d*l/2,d,[(0,0),(0,rr*2.1),(rr*.5,rr*2.1),(rr*1.4,rr),(l*.8,rr),(l,0)],12,m)
    # gloves on the dashboard: palm, fingers, cuff
    def glove(P,c,a,m):
        q=L(P,c,A([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]])); x,y,z=q[:,0],q[:,1]*m,q[:,2]; z=z-.006*np.sin(x*22+1); Q=np.stack([x,y,z*1.25],1); d=box(Q,(0,0,0),(.045,.040,.0095),.009)
        for i,(yy,l,b) in enumerate(((-.030,.060,-.10),(-.010,.072,.02),(.011,.068,.10),(.030,.052,.22))): e=A((.040+l*math.cos(b),yy+l*math.sin(b)*.5,.004*(-1)**i)); d=smin(d,caps(Q,(.030,yy,0),e,.0092,.0078),.0032)
        d=smin(d,caps(Q,(-.020,-.034,.0),(.020,-.066,.006),.0105,.0085),.006); d=smin(d,box(Q,(-.075,0,.001),(.036,.044,.0105),.010),.008); d=soft(d,np.where((x>-.03)&(x<.03)&(z>0),y+.010,1),.0012,.0020); d=soft(d,np.where((x>-.03)&(x<.03)&(z>0),y-.012,1),.0012,.0020); d=soft(d,np.where(np.abs(z)<9,x+.040,1),.004,.003); return (d-.0013*rnd(P*38,4)-.0016*rnd(P*17,9))*.75
    for c,a,m in(((.10,.502,1.238),.10,1),((.17,.490,1.256),-.42,-1)): M.body(lambda P:glove(P,c,a,m),A(c)-(.13,.10,.03),A(c)+(.13,.10,.035),.0020,'glove',lambda P,n:np.clip(.6*np.clip(rnd(P*25,2),0,1)+.4*np.clip(P[:,0]-c[0],0,.1)*8,0,1),.00013,.006,say='glove')
    # the newspaper, folded twice, on the tray
    o=A((.53,.440,.9685)); a=.13; R=A([[math.cos(a),math.sin(a),0],[-math.sin(a),math.cos(a),0],[0,0,1]]).T; g=np.linspace(-1,1,25); G=np.stack(np.meshgrid(g,g),-1).reshape(-1,2); f=lambda k:o+np.stack([G[:,0]*(.150-.0008*k),G[:,1]*(.098-.0006*k),.0011*k+.0035*np.sin(G[:,0]*3+1)*(.3+.1*k)+.0050*np.clip(-G[:,1]-.4,0,1)**2*(k/8)],1)@R.T; i=np.arange(576); r_,c_=divmod(i,24); s=r_*25+c_; Q=np.stack([s,s+1,s+26,s+25],1); m=M.m('print_paper'); W=lambda:np.stack([(20+(G[:,0]+1)/2*990)/2048,1-(1000-(G[:,1]+1)/2*660-0)/2048+.17*0],1)
    top=W(); top[:,1]=1-(660-(G[:,1]+1)/2*650)/2048
    for k in range(9): M.flat.append((f(k),Q,top if k==8 else top*[.9,.1]+[0,.72],m)); M.flat.append((f(k)-(0,0,.0004),Q[:,::-1],top*[.9,.1]+[0,.72],m))
    P=[]; 
    M.save()
def all_():
    from st_cars_coupe import needle; car(); seat(); wheel(); needle('car_jeep_needle',.0415,.011,.0011,.0068,'needlew'); needle('car_jeep_needle_small',.0195,.005,.0008,.0038,'needlew'); pedals(); lever(); dials(); things()
if __name__=='__main__':
    from st_cars_coupe import needle
    if len(sys.argv)>1: [globals()[n]() for n in sys.argv[1:]]
    else: all_()
