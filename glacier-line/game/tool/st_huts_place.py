"""where the lonely houses stand, what one can walk against, which lamps burn; WAYS: from the nearest path to the one who lives there and into the hut (for st_walk.sh)"""
from st_lib import *
from st_huts_base import *
from st_huts_base import ground as ground_
from st_houses_place import body
FR={n:at(x,y,z,-a) for n,(x,y,z,a) in PLOT.items()}
def E(n,x,y,z=0.,yaw=0.,pitch=0.,roll=0.,size=1.): return both(FR[n],at(x,y,z,yaw,pitch,roll,size))
def W(n,x,y,z): return times(FR[n],(x,y,z))
G=lambda n,x,y:float(ground_(n,x,y))
def roof(S,axis,m,half,he,t,ov,lo,hi,th=.17,kind='wood'):
    """two slopes as two thin prisms, so that one can stand under the eaves"""
    zr=he+half*t; e=he-ov*t
    for s in(-1,1): body(S,[(m+s*(half+ov),e),(m,zr),(m,zr+th),(m+s*(half+ov),e+th)],axis,lo,hi,kind)
def fort_house():
    S=Solid(); a,b=FDY-FDW/2,FDY+FDW/2; t=math.tan(FP); XM,YM=(FX0+FX1)/2,(FY0+FY1)/2; hy=(FY1-FY0)/2; x0,x1,y0,y1=FX0+FT,FX1-FT,FY0+FT,FY1-FT
    S.box((FX0-.05,FY0-.05,-.4),(FX1+.05,FY1+.05,FF-.02),'stone'); S.box((x0,y0,0),(FX1+.02,y1,FF),'wood'); S.box((FX1-.02,FDY-.66,-.3),(FX1+.62,FDY+.66,.085),'stone')
    S.box((FX0,FY0,0),(x0,FY1,2.6),'wood'); S.box((FX0,FY0,0),(FX1,y0,2.6),'wood'); S.box((FX0,y1,0),(FX1,FY1,2.6),'wood'); S.box((x1,FY0,0),(FX1,a,2.6),'wood'); S.box((x1,b,0),(FX1,FY1,2.6),'wood'); S.box((x1,a,FF+FDH),(FX1,b,2.6),'wood'); S.box((FX0,FY0,2.36),(FX1,FY1,2.44),'wood')
    roof(S,'x',YM,hy,FE,t,.55,FX0-.55,FX1+1.15); S.box((FX1+.02,b+.02,.1),(FX1+.20,b+.98,2.1),'wood'); S.box((FX1,-1.18,0),(FX1+.46,.34,.48),'wood'); S.box((FX1,2.85,1.05),(FX1+.28,3.22,1.62),'wood'); return S
def fort_room():
    S=Solid(); z=FF; x0,x1,y0,y1=FX0+FT,FX1-FT,FY0+FT,FY1-FT; S.box((x0,y1-2.1,z),(x0+.92,y1,z+.52),'wood'); S.box((x0,y1-2.1,z),(x0+.92,y1-2.02,z+.74),'metal')
    S.box((-5.28-.33,-.60-.33,z),(-5.28+.33,-.60+.33,z+.90),'metal'); S.box((-4.90,y0,z),(-4.42,y0+.36,z+.55),'wood'); S.box((-3.35-.55,y0,z+.70),(-3.35+.55,y0+.67,z+.76),'wood'); [S.box((-3.35+s*.48-.04,y0+.05,z),(-3.35+s*.48+.04,y0+.62,z+.70),'wood') for s in(-1,1)]; S.box((-3.63,-.50,z),(-3.27,-.14,z+.45),'wood'); S.box((x1-.48,y1-.64,z),(x1,y1-.02,z+1.95),'metal'); S.box((x0,.72,z+1.58),(x0+.24,2.0,z+1.90),'wood'); return S
def fort_yard():
    S=Solid(); x,y=POLE; S.box((x-.21,y-.21,-.3),(x+.21,y+.21,.22),'stone'); S.box((x-.08,y-.08,.2),(x+.08,y+.08,7.),'metal'); S.box((-1.19,3.75,-.4),(2.30,4.62,1.45),'wood'); S.box((-1.45,-3.55,-.2),(-.95,-3.05,.5),'wood'); XM=(FX0+FX1)/2; S.box((XM-1.95,FY0-.42,-.2),(XM+1.20,FY0,.92),'wood'); return S
def bunker():
    S=Solid(); a,b,y=BKX0,BKX1,BKY
    for P in([(a-.05,y+.12),(b+.05,y+.12),(b+.05,y-.45),(a-.05,y-.45)],): body(S,P,'z',-.6,2.35,'stone')
    for s,x in((-1,a),(1,b)): body(S,[(x-s*.10,y),(x+s*.42-s*.10,y+1.46),(x+s*.76,y+1.36),(x+s*.40,y-.1)],'z',-.6,1.15,'stone'); body(S,[(x-s*.10,y),(x+s*.12,y+.7),(x+s*.60,y+.6),(x+s*.40,y-.1)],'z',.9,1.9,'stone')
    for x,yy,s in((a-.95,y+1.75,.36),(b+.95,y+1.70,.40)): z=G('fort',x,yy); S.box((x-s,yy-s,z-.3),(x+s,yy+s,z+s*.7),'stone')
    n=11; X,Y=np.meshgrid(np.linspace(-3.2,9.1,14),np.linspace(-10.8,y-.3,11)); Z=np.maximum(mound(X,Y)-.05,ground_('fort',X,Y)-.02)                      # the mound can be climbed
    v=np.stack([X,Y,Z],-1).reshape(-1,3); r,q=np.meshgrid(np.arange(10),np.arange(13),indexing='ij'); k=(r*14+q).ravel(); f=np.concatenate([np.stack([k,k+1,k+15],1),np.stack([k,k+15,k+14],1)]); S.add(v,f,'grass'); return S
def chapel():
    S=Solid(); ym=(CY0+CY1)/2; hy=(CY1-CY0)/2; t=math.tan(CP); S.box((CX0-.06,CY0-.06,-1.6),(CX1+.06,CY1,.14),'stone'); S.box((CX0,CY0,0),(CX1,CY1,CE+.1),'stone'); body(S,[(CY0,CE),(CY1,CE),(ym,CE+hy*t)],'x',CX0,CX1,'stone'); roof(S,'x',ym,hy,CE,t,.34,CX0-.28,CX1+.42); S.box((CX1-1.3,ym-.44,4.5),(CX1-.42,ym+.44,7.2),'wood'); S.box((CX1,CDY-.72,-.3),(CX1+.62,CDY+.72,.085),'stone'); return S
def cottage():
    S=Solid(); xm=(CH0+CH1)/2; hx=(CH1-CH0)/2; t=math.tan(CHP); S.box((CH0-.06,CY1,-1.6),(CH1+.06,CH2+.06,.14),'stone'); S.box((CH0,CY1,0),(CH1,CH2,CHE+.1),'stone'); body(S,[(CH0,CHE),(CH1,CHE),(xm,CHE+hx*t)],'y',CY1,CH2,'stone'); roof(S,'y',xm,hx,CHE,t,.52,CY1+.02,CH2+.62); S.box((CH1,CHD-.62,-.3),(CH1+.55,CHD+.62,.095),'stone'); return S
def garden():
    S=Solid(); S.box((CX1-.30,CWY-.26,-1.6),(6.40,CWY+.22,.44),'stone'); S.box((1.82,-3.80,-.1),(3.68,-3.30,.48),'wood'); S.box((1.82,-3.36,.4),(3.68,-3.18,1.0),'wood'); [S.box((CH1,y-.45,.75),(CH1+.27,y+.45,1.0),'wood') for y in(2.18,3.62)]; S.box((-6.2,CH2,-.3),(-4.7,CH2+.46,1.4),'wood'); S.box((CH1,-.86,0),(CH1+.50,-.14,.42),'stone'); S.box((CH1,1.72,0),(CH1+.42,2.0,.4),'stone'); S.box((CH1+.26,CH2-.30,0),(CH1+.64,CH2+.10,.5),'wood'); return S
def bee_house():
    S=Solid(); ym=(BY0+BY1)/2; hy=(BY1-BY0)/2; t=math.tan(BP); S.box((BX0,BY0,-.2),(BX1,BY1,BE+.1),'wood'); body(S,[(BY0,BE),(BY1,BE),(ym,BE+hy*t)],'x',BX0,BX1,'wood'); roof(S,'x',ym,hy,BE,t,.64,BX0-.42,BX1+.42); S.box((BX0+.2,BY0-.18,.45),(BX1-.2,BY0,1.90),'wood'); S.box((BX1,ym-.48,-.1),(BX1+.65,ym+.48,.215),'wood'); return S
def bee_yard():
    S=Solid(); S.box((BTX-.63,BTY-.33,-.1),(BTX+.63,BTY+.33,.765),'wood'); S.box((BTX+.95-.2,BTY+.10-.2,0),(BTX+.95+.2,BTY+.10+.2,.45),'wood'); S.box((-4.05,2.60,-.1),(-3.45,3.10,1.08),'wood'); S.box((-4.12,1.86,-.1),(-3.48,2.42,.26),'wood'); S.box((-4.05,3.42,-.1),(-3.45,3.92,.5),'wood'); S.box((-2.5,-3.6,-.2),(-1.9,-3.0,.17),'stone'); S.box((3.0,2.35,0),(3.75,2.95,.4),'wood'); S.box((-3.75,1.25,0),(-3.35,1.65,.45),'wood'); return S
def farm_house():
    S=Solid(); xm=(AX0+AX1)/2; hx=(AX1-AX0)/2; t=math.tan(AP); S.box((AX0-.05,AY0-.05,-.6),(AX1+.05,AY1+.05,AE+.1),'wood'); body(S,[(AX0,AE),(AX1,AE),(xm,AE+hx*t)],'y',AY0,AY1,'wood'); roof(S,'y',xm,hx,AE,t,1.15,AY0-1.55,AY1+.5,.22); S.box((ADX-.75,AY0-.62,-.3),(ADX+.75,AY0,.13),'stone'); S.box((AX1,3.9,-.2),(AX1+.68,6.3,1.7),'wood'); return S
def farm_barn():
    S=Solid(); ym=(SY0+SY1)/2; hy=(SY1-SY0)/2; t=math.tan(SP); S.box((SX0-.05,SY0-.05,-.6),(SX1+.05,SY1+.05,SE+.1),'wood'); body(S,[(SY0,SE),(SY1,SE),(ym,SE+hy*t)],'x',SX0,SX1,'wood'); roof(S,'x',ym,hy,SE,t,.95,SX0-.55,SX1+.75,.2); S.box((STX-.62,SY0-.45,-.3),(STX+.62,SY0,.07),'stone'); S.box((3.45,SY0-.45,0),(4.35,SY0,1.8),'wood'); return S
def farm_yard():
    S=Solid(); S.box((ABX-.88,AY0-.60,-.1),(ABX+.88,AY0,.48),'wood'); S.box((ABX-.88,AY0-.17,.4),(ABX+.88,AY0,1.0),'wood'); S.box((ACX-.37,ACY-.32,.66),(ACX+.37,ACY+.32,.76),'wood'); S.box((ACX-.10,ACY-.10,0),(ACX+.10,ACY+.10,.7),'wood'); S.box((-6.08,-4.84,-.2),(-3.52,-4.16,.60),'wood'); S.box((-4.70,-4.08,-.2),(-4.50,-3.88,1.2),'wood'); S.box((6.72,-1.80,-.2),(10.08,.98,.80),'mud'); S.box((4.85,2.25,0),(5.55,2.90,1.2),'metal'); S.box((3.15,2.42,0),(3.55,2.80,.4),'wood')
    x0,x1,y0,y1=-11.4,-7.4,-3.0,1.6; [S.box(a,b,'metal') for a,b in(((x0-.03,y0-.03,-.2),(x1+.03,y0+.03,1.3)),((x0-.03,y1-.03,-.2),(x1+.03,y1+.03,1.3)),((x0-.03,y0,-.2),(x0+.03,y1,1.3)),((x1-.03,y0,-.2),(x1+.03,y0+1.3,1.3)),((x1-.03,y0+2.2,-.2),(x1+.03,y1,1.3)))]; S.box((-10.95,.05,-.2),(-9.65,1.15,1.55),'wood'); return S
def yard_shed():
    S=Solid(); xm=(YX0+YX1)/2; hx=(YX1-YX0)/2; t=math.tan(YP); S.box((YX0,YY0-.04,.3),(YX1,YY0+.06,YE),'wood'); S.box((YX0-.05,YY0,.2),(YX0+.06,YY1,YE),'wood'); [S.box((x-.1,y-.1,0),(x+.1,y+.1,YE),'wood') for x in(YX0+.1,YX1-.1) for y in(YY0+.1,-.4,YY1-.1)]; S.box((-5.1,YY0+.1,.6),(-2.65,YY0+.80,1.80),'wood'); roof(S,'y',xm,hx,YE,t,.55,YY0-.45,YY1+.75,.2); return S
def yard_boat():
    S=Solid(); z=max(G('yard',YBX,YBY-1.4),G('yard',YBX,YBY+1.4)); P=[(YBX-.74,YBY-2.3),(YBX+.74,YBY-2.3),(YBX+.78,YBY+.4),(YBX+.45,YBY+1.8),(YBX,YBY+2.5),(YBX-.45,YBY+1.8),(YBX-.78,YBY+.4)]; body(S,P,'z',z+.55,z+1.4,'wood'); [S.box((YBX-.68,YBY+q-.3,.3),(YBX+.68,YBY+q+.3,z+.56),'wood') for q in(-1.35,1.25)]; S.box((YBX+.80,YBY+.2,.3),(YBX+1.24,YBY+.52,z+.28),'wood'); return S
def yard_slip():
    S=Solid(); y=[-2.1,2,4,6,8,9.4]
    for a,b in zip(y[:-1],y[1:]):
        for s in(-1,1): z0,z1=G('yard',YR,a)+.15,G('yard',YR,b)+.15; body(S,[(a,z0-.3),(b,z1-.3),(b,z1),(a,z0)],'x',YR+s*YG-.05,YR+s*YG+.05,'metal')
    S.box((YR-.68,.60,.3),(YR+.68,2.10,G('yard',YR,1.35)+.62),'wood'); z=G('yard',YR,-2.45); S.box((YR-.5,-2.85,z-.2),(YR+.62,-2.05,z+.85),'metal'); z=G('yard',YPX,YPY); S.box((YPX-2.2,YPY-.55,z-.3),(YPX+2.2,YPY+.55,z+.72),'wood'); z=G('yard',YX1+.35,-2.6); S.box((YX1+.15,-2.8,z),(YX1+.55,-2.4,z+.5),'wood'); return S
def look():
    S=Solid(); S.box((LP[0],LP[2],-.8),(LP[1],LP[3],-.025),'stone'); f=np.array([math.cos(LBA),math.sin(LBA)]); r=np.array([-f[1],f[0]]); c=np.array([LBX,LBY]); q=lambda a,b:c+r*a+f*b; body(S,[q(-.86,-.20),q(.86,-.20),q(.86,.20),q(-.86,.20)],'z',-.05,.43,'wood'); body(S,[q(-.86,-.32),q(.86,-.32),q(.86,-.18),q(-.86,-.18)],'z',-.05,.94,'wood')
    for a,b in zip(LR[:-1],LR[1:]): a,b=np.array(a),np.array(b); u=(b-a)/np.linalg.norm(b-a); n=np.array([-u[1],u[0]])*.06; z=[G('look',*a),G('look',*b)]; body(S,[a-n,b-n,b+n,a+n],'z',min(z)-.3,max(z)+1.0,'wood')
    x,y=LPL; z=G('look',x,y); S.box((x-.07,y-.07,z-.3),(x+.07,y+.07,z+1.1),'wood'); body(S,[(x-.36,y-.10),(x+.32,y-.28),(x+.38,y-.02),(x-.30,y+.14)],'z',z+1.0,z+1.35,'wood'); return S
UMB=(CH1+.175,.07,.096,0.,-9.5)                                                       # yellow umbrella: tip, turn, how far it leans to the wall
WAYS=dict(fort=[(11.2,3.4),(7.9,3.2),(3.2,1.7),(0,.1),(-.6,1.42),(-1.9,1.42),(-2.9,1.35),(-3.2,.9)],chapel=[(9.8,7.),(7.2,5.5),(4.2,3.2),(.7,.7),(-.4,-2.0)],bee=[(-2.3,-9.9),(-1.6,-8.),(-.2,-2.),(.2,.1),(2.,.2)],farm=[(6.6,-10.4),(5.5,-8.6),(4.6,-4.),(0,0),(-3.1,.2)],yard=[(1.4,-5.2),(.3,-3.2),(0,0),(.2,3.5),(-3.7,3.2)],look=[(1.2,6.8),(.0,2.6),(0,.4),(-.3,-1.),(-1.0,.5)])
def way(n):
    P=np.array(WAYS[n],float); o=[]
    for x,y in P: x0,x1,y0,y1=AREA[n]; inn=x0<x<x1 and y0<y<y1; z=G(n,x,y); X=W(n,x,y,z); o.append((X[0],X[1],X[2]+(.2 if n=='fort' and x<-1.9 else 0)))
    return o
def tufts(b):
    """tall grass, weeds and flowers around the houses, only a few steps wide: the meadow of the valley does the rest"""
    r=np.random.default_rng(1943); L={k:[] for k in('hut_tuft_0','hut_tuft_1','hut_tuft_2','hut_flower_0','hut_flower_1','hut_flower_2')}
    def put(n,x,y,k,s): 
        if any(q[0]+.12<x<q[1]-.12 and q[2]+.12<y<q[3]-.12 for q in KEEP[n]): return
        L[k].append(E(n,x,y,G(n,x,y)-.015,r.uniform(0,360),0,0,s))
    def line(n,P,step,w,ks,s=(.8,1.3)):
        for a,c in zip(P[:-1],P[1:]):
            a,c=np.array(a,float),np.array(c,float); m=max(int(np.linalg.norm(c-a)/step),1)
            for i in range(m): q=a+(c-a)*(i+r.random())/m+r.normal(0,w,2); put(n,*q,ks[int(r.integers(0,len(ks)))],r.uniform(*s))
    t=['hut_tuft_0','hut_tuft_1','hut_tuft_2']; f=['hut_flower_0','hut_flower_1','hut_flower_2']
    line('fort',[(-6.4,3.9),(-6.5,-1.9),(-4.2,-2.0),(-2.0,-4.4)],.42,.14,t); line('fort',[(6.8,-3.),(6.75,3.2)],.6,.12,t); line('fort',[(-1.8,4.9),(6.3,4.3)],.6,.14,t)
    for _ in range(46):
        x,y=r.uniform(-3.0,8.8),r.uniform(-10.,-4.9); z=max(float(mound(x,y)),G('fort',x,y)); 
        if y>-5.6 and BKX0-1.<x<BKX1+1.: z-=.10
        L[t[int(r.integers(0,3))]].append(E('fort',x,y,z-.12,r.uniform(0,360),0,0,r.uniform(.7,1.1)))
    line('chapel',[(-6.9,4.9),(-6.9,-5.1),(-2.4,-5.4),(6.3,-5.5)],.55,.10,t); line('chapel',[(-1.7,5.0),(1.,4.4),(5.6,5.9)],.6,.18,t+f); line('chapel',[(4.7,-4.0),(6.4,-.6),(6.9,2.6)],.6,.3,f+t[:1])
    for _ in range(190): x,y=r.uniform(-7.5,8.),r.uniform(-7.2,1.6); put('bee',x,y,f[int(r.integers(0,3))] if r.random()<.72 else t[0],r.uniform(.8,1.25))
    line('bee',[(-2.9,2.35),(2.9,2.35)],.5,.05,t); line('bee',[(2.95,4.9),(-3.,4.9),(-4.4,3.6)],.5,.1,t)
    line('farm',[(-9.9,2.1),(-5.6,2.1)],.6,.07,t); line('farm',[(10.4,1.3),(10.4,-2.4),(6.4,-2.5)],.5,.12,t[1:]); line('farm',[(-11.7,-3.3),(-7.1,-3.3),(-7.1,-1.9)],.6,.1,t); line('farm',[(-6.4,-5.1),(-3.3,-5.2)],.5,.12,t); line('farm',[(6.4,2.75),(9.8,2.75)],.7,.05,t[1:])
    line('yard',[(-8.6,3.),(-8.6,-3.7),(-2.2,-3.75)],.5,.10,t); line('yard',[(1.7,-3.4),(6.6,-3.3),(6.5,-1.8)],.6,.10,t); line('look',[(-2.7,1.8),(-2.75,-.9)],.4,.1,t); line('look',[(1.35,2.8),(1.55,1.2),(1.4,-.1),(1.2,-1.4),(.9,-2.8)],.5,.07,t+f[:1])
    [b.model(k,'thing',v) for k,v in L.items() if v]; print('tufts',{k:len(v) for k,v in L.items()})
KEEP=dict(fort=[(-6.1,-1.6,-1.7,3.7),(-1.9,6.6,-4.6,4.0),(-1.4,2.5,3.6,4.7)],chapel=[(-6.6,-1.9,-4.9,4.7),(-2.2,3.3,-1.8,3.2),(2.4,7.4,1.4,5.2),(-2.4,6.5,-5.25,-4.8),(1.5,4.1,-4.4,-2.6)],bee=[(BX0,BX1,BY0,BY1),(-4.2,-3.3,1.1,4.1),(2.2,4.5,-.1,1.2),(-1.7,2.4,-1.6,1.9),(-1.6,.6,-8,-1.),(-2.7,-1.7,-3.8,-2.8),(2.85,3.9,2.2,4.2)],farm=[(AX0,AX1,AY0,AY1),(SX0,SX1,SY0,SY1),(-6.1,3.4,-3.4,2.2),(3.5,6.3,-9.2,3.2),(6.7,10.1,-1.9,1.),(-6.15,-3.4,-4.9,-4.1)],yard=[(YX0,YX1,YY0,9.),(1.9,6.3,-3.1,-2.),(-1.8,1.8,-1.8,1.8)],look=[(-2.45,1.,-1.6,1.5)])
def place(b):
    q=lambda n,M,k='thing',S=None:b.model(n,k,[FR[M]],**({} if S is None else dict(shape=S)))
    q('hut_fort_house','fort','house',fort_house()); q('hut_fort_room','fort','thing',fort_room()); q('hut_fort_yard','fort','thing',fort_yard()); q('hut_fort_bunker','fort','house',bunker())
    q('hut_chapel','chapel','house',chapel()); q('hut_chapel_cottage','chapel','house',cottage()); q('hut_chapel_garden','chapel','thing',garden()); b.model('hut_umbrella','thing')
    q('hut_bee_house','bee','house',bee_house()); q('hut_bee_yard','bee','thing',bee_yard())
    q('hut_farm_house','farm','house',farm_house()); q('hut_farm_barn','farm','house',farm_barn()); q('hut_farm_yard','farm','thing',farm_yard())
    q('hut_yard_shed','yard','house',yard_shed()); q('hut_yard_boat','yard','thing',yard_boat()); q('hut_yard_slip','yard','thing',yard_slip()); q('hut_look','look','thing',look()); tufts(b)
    w=(1.,.66,.36); b.lamp(W('fort',(FX0+FX1)/2,(FY0+FY1)/2-.45,1.37),colour=w,lumen=800,reach=5.,cone=(0,0),size=.05); c=(1.,.74,.46); b.lamp(W('chapel',CH1+.30,CHD+.74,1.98),colour=c,lumen=320,reach=5.,cone=(0,0),size=.05,dark=1); b.lamp(W('farm',ADX-.78,AY0-.30,1.62),colour=c,lumen=320,reach=5.,cone=(0,0),size=.05,dark=1)
    have=set()
    for f in glob.glob(PK+'story/hut_*.glm'):
        with open(f,'rb') as q_: q_.read(4); h=json.loads(q_.read(int.from_bytes(q_.read(4),'little')))
        have|={s for s,_,_ in h['parts']}
    ok=lambda *n:[x for x in n if x in have]; b.slots(dry=ok(*DRY),both=ok(*BOTH),lamp=ok('ho_bulb','ho_opal_day','ho_opal')); b.J['pictures'].update(st_huts_papers='chalk board, watch book, orders, outline of mountains without names, label for honey, name of the cottage, board of the boat yard: drawn for the game')
    for n in WAYS: print('WAY %-7s %s'%(n,' '.join('%.2f,%.2f,%s'%(p[0],p[1],'%.2f'%(p[2]+.05)) for p in way(n))))
    M=np.asarray(E('chapel',*UMB[:3],UMB[3],0.,UMB[4]),float); A=(*M[:3,3],-PLOT['chapel'][3]+UMB[3],0.,UMB[4]); assert abs(np.asarray(at(*A),float)[:3]-M[:3]).max()<1e-6; print('UMBRELLA at %.4f %.4f %.4f %.4f %.4f %.4f'%A)
DRY='hu_blanket hu_linen hu_canvas hu_pic hu_scrubbed ho_loden ho_floor_tin ho_cushion ho_patent china coffee cutlery'.split()
BOTH='gleaf petal petal_pink ho_daisy galvanised logend hu_yellow lace hu_straw'.split()
