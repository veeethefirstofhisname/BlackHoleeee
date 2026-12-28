"""where everything of the houses stands, what one can stand on and walk into, what moves, which lamps burn, and the ways in (WAYS: points of the valley from the road to every place)"""
from st_lib import *
from st_houses_base import *
FR={n:at(x,y,z,-a) for n,(x,y,z,a) in PLOT.items()}
def E(n,x,y,z=0.,yaw=0.,pitch=0.,roll=0.,size=1.): return both(FR[n],at(x,y,z,yaw,pitch,roll,size))
def W(n,x,y,z): return times(FR[n],(x,y,z))
G=lambda n,x,y:float(ground(n,x,y))
SBX=(-3.06,1.16,.43,.86); CLOCK_=(.40,SY1,RF+1.66); TIME=(11,50)                        # as in st_houses_room.py: sideboard, clock; the clock of chapter 3
def body(S,P,axis,lo,hi,kind):
    """a prism: outline P in the plane across one axis ('x': (y,z), 'y': (x,z), 'z': (x,y)), convex"""
    P=np.asarray(P,float); n=len(P); a=(P[:,0]*np.roll(P[:,1],-1)-np.roll(P[:,0],-1)*P[:,1]).sum(); P=P if a>0 else P[::-1]; put_=dict(x=lambda t:np.c_[np.full(n,t),P[:,0],P[:,1]],y=lambda t:np.c_[P[:,0],np.full(n,t),P[:,1]],z=lambda t:np.c_[P[:,0],P[:,1],np.full(n,t)])[axis]
    v=np.vstack([put_(lo),put_(hi)]); i=np.arange(n); j=(i+1)%n; k=np.arange(1,n-1); f=np.concatenate([np.stack([0*k,k+1,k],1),np.stack([0*k+n,n+k,n+k+1],1),np.stack([i,j,n+j],1),np.stack([i,n+j,n+i],1)]); f=f if axis!='y' else f[:,::-1]; S.add(v,f,kind)
def fence_(S,n,P,h=.92,step=1.9,kind='wood'):
    for a,b in zip(P[:-1],P[1:]):
        a,b=np.array(a,float),np.array(b,float); L=np.linalg.norm(b-a); m=max(int(round(L/step)),1); u=(b-a)/L; nn=np.array([-u[1],u[0]])*.035
        for i in range(m): p,q=a+(b-a)*i/m,a+(b-a)*(i+1)/m; z=[G(n,*p),G(n,*q)]; body(S,[p-nn,q-nn,q+nn,p+nn],'z',min(z)-.2,max(z)+h,kind)
# ---------------------------------------------------------------- Ruedi
def ruedi_house():
    S=Solid(); t=math.tan(RP); X,Y=RX,RY; zt=RU; a,b=RDX-RDW/2,RDX+RDW/2; o=.05
    S.box((-X-o,-Y-o,-.55),(X+o,Y+o,RF-.03),'stone'); S.box((SX0,SY0,0),(SX1+.14,SY1,RF),'wood'); S.box((HX0,-Y,0),(HX1,SY1,RF),'stone')      # foot, floor of the room, floor of the hall
    S.box((-X,-Y,0),(a,-Y+RT,zt),'stone'); S.box((b,-Y,0),(X,-Y+RT,zt),'stone'); S.box((a,-Y,RF+RDH),(b,-Y+RT,zt),'stone')                      # front wall with the open door
    S.box((-X,-Y+RT,0),(SX0,SY1,zt),'stone'); S.box((-X,SY1,0),(X,Y,zt),'stone'); S.box((HX1,-Y+RT,0),(X,SY1,zt),'stone')                       # left wall; kitchen, stairs and the room on the right are closed
    S.box((SX1,SY0,0),(HX0,SDY0,zt),'wood'); S.box((SX1,SDY1,0),(HX0,SY1,zt),'wood'); S.box((SX1,SDY0,RF+SDH),(HX0,SDY1,zt),'wood')             # wall between hall and room with its door
    S.box((-X,-Y,RC),(X,Y,RHE),'wood'); body(S,[(-X-RVE,RHE-RVE*t),(X+RVE,RHE-RVE*t),(X+RVE,RHE-RVE*t+.16),(0,RZR+.20),(-X-RVE,RHE-RVE*t+.16)],'y',-Y-RVF,Y+RVB,'stone')     # above: closed, the roof
    S.box((RDX-.88,-Y-1.15,-.5),(RDX+.88,-Y,RF-.02),'stone'); S.box((RDX-.88,-Y-1.50,-.5),(RDX+.88,-Y-1.13,.158),'stone')                     # landing and step
    S.box((b-.055-.03,-Y+.24,RF),(b-.055+.12,-Y+.24+.88,RF+1.98),'wood'); S.box((SX1-.115,SDY1+.02,RF),(SX1-.02,SDY1+.90,RF+1.98),'wood')      # leaves of the doors, open
    z=G('ruedi',RDX,-5.72)+.02; r=RST
    for k in range(r['n']): S.box((r['x0'],r['y']-(k+1)*r['tread']-.03,z-1.7),(r['x1'],r['y']-k*r['tread'],z-k*r['rise']),'stone')
    for x0,x1 in((r['x0']-.30,r['x0']),(r['x1'],r['x1']+.30)):
        for k in range(4): y1=r['y']+.05-k*.52; S.box((x0,y1-.52,z-1.7),(x1,y1,z-(max(k-.15,0)*.52)/r['tread']*r['rise']+.06),'stone')
    S.box((RDX-.95,-Y-.98,2.50),(RDX+.95,-Y,3.05),'wood'); S.box((-2.55,-Y-.36,0),(-.72,-Y,.48),'wood'); S.box((X,-1.2,0),(X+.42,1.3,1.10),'wood')   # little roof, bench, wood pile
    return S
def ruedi_room():
    S=Solid(); z=RF; d=.44; x,w,dp,h=SBX
    S.box((SX0,SY0,z),(-1.98,SY0+d+.02,z+.455),'wood'); S.box((SX0,SY0,z),(SX0+d+.02,-1.02,z+.455),'wood'); S.box((SX0,SY0,z+.455),(-1.98,SY0+.07,z+.95),'wood'); S.box((SX0,SY0,z+.455),(SX0+.07,-1.02,z+.95),'wood')       # corner bench
    S.box((-2.76-.62,-2.08-.41,z+.70),(-2.76+.62,-2.08+.41,z+.765),'wood'); [S.box((-2.76+a*.55-.04,-2.08+b*.35-.04,z),(-2.76+a*.55+.04,-2.08+b*.35+.04,z+.70),'wood') for a in(-1,1) for b in(-1,1)]
    S.box((-.50-.555,SY0,z),(-.50+.555,SY0+.50,z+.765),'wood'); S.box((x-w/2-.03,SY1-dp-.03,z),(x+w/2+.03,SY1,z+h),'wood')                    # chest with the drawer, sideboard
    S.box((-1.96,.06,z),(-1.33,SY1,z+.54),'stone'); S.box((-1.99,.05,z),(-.21,SY1,z+.11),'stone'); S.box((-1.40,.08,z),(-.20,SY1,z+1.80),'stone')     # stove with its bench
    M=at(.60,-2.26,z,24.); S.box((-.33,-.36,0),(.33,.30,.44),'wood',M); S.box((-.33,.20,.44),(.33,.32,.99),'wood',M); M=at(-2.62,-1.36,z,-172.); S.box((-.22,-.22,0),(.22,.22,.45),'wood',M); S.box((-.22,.16,.45),(.22,.24,.88),'wood',M); S.box((.18,.50,z),(.62,.94,z+.34),'wood')      # rocking chair, chair, basket
    S.box((SX0,-.78,z+1.68),(SX0+.24,.78,z+1.715),'wood'); S.box((HX1-.36,.24,z),(HX1-.04,.86,z+.30),'stone'); return S
def ruedi_garden():
    S=Solid(); y=FENCE_Y; x0,x1=RST['x0']-.16,RST['x1']+.16; fence_(S,'ruedi',[(-FENCE_X,3.4),(-FENCE_X,y),(x0,y)]); fence_(S,'ruedi',[(x1,y),(FENCE_X,y),(FENCE_X,3.4)])
    a=math.radians(14); u=np.array([math.cos(a),math.sin(a)]); O=np.array([x1-.06,y+.06]); L=x1-x0-.16; q=O+u*L; nn=np.array([-u[1],u[0]])*.035; z=G('ruedi',*O); body(S,[O-nn,q-nn,q+nn,O+nn],'z',z-.1,z+.93,'wood')
    S.box((x1+.42-.19,y-.32,-.6),(x1+.42+.19,y+.05,.96),'metal'); S.box((-6.57,-4.72,-.4),(-5.13,.62,.13),'mud'); return S
# ---------------------------------------------------------------- the Demirs
def demir_house():
    S=Solid(); t=math.tan(DP); o=.04; h=(DY1-DY0)/2; xa,xb_=-2.3-.48,-2.3+.48; S.box((DX0-o,DY0-o,-.7),(DX1+o,DY1+o,DF-.02),'stone'); S.box((DX0+.1,DY0,0),(KX1,DY1-.1,DF),'wood')         # foot, floor of the kitchen
    S.box((DX0,DY0,0),(KX0,DY1,DHE),'stone'); S.box((DX0,KY1,0),(KX1,DY1,DHE),'stone'); S.box((DX0,DY0,0),(xa,KY0,DHE),'stone'); S.box((xb_,DY0,0),(KX1,KY0,DHE),'stone'); S.box((xa,DY0,DF+2.04),(xb_,KY0,DHE),'stone')     # walls with the open door
    S.box((KX1,DY0,0),(DX1,DY1,DHE),'stone'); S.box((DX0,DY0,KC),(KX1,DY1,DHE),'wood'); S.box((-1.945,DY0+.16,DF),(-1.755,DY0+1.01,DF+2.0),'wood')                                                     # stairs and the other room are closed, ceiling, leaf of the door
    S.box((KX0,KY1-.625,DF),(-1.26,KY1,DF+.92),'wood'); S.box((KX1-.47,-1.27,DF),(KX1,.27,DF+.92),'wood'); S.box((KX1-.25,-1.25,DF+.92),(KX1,.25,DF+1.95),'wood')                                    # sink, range and cupboards, dresser
    S.box((KX0,-2.25,DF),(KX0+.435,.40,DF+.455),'wood'); S.box((KX0,-2.25,DF+.455),(KX0+.05,.40,DF+.90),'wood'); S.box((-4.72,-1.75,DF+.72),(-3.88,.05,DF+.762),'wood'); [S.box((-4.30+a*.355-.04,-.85+b*.815-.04,DF),(-4.30+a*.355+.04,-.85+b*.815+.04,DF+.72),'wood') for a in(-1,1) for b in(-1,1)]
    for x_,y_,q in((-3.58,-1.28,-84.),(-3.60,-.42,-97.)): M=at(x_,y_,DF,q); S.box((-.22,-.22,0),(.22,.22,.45),'wood',M); S.box((-.22,-.24,.45),(.22,-.16,.88),'wood',M)
    S.box((-1.76,.47,DF),(-1.30,.93,DF+.34),'wood')
    body(S,[(DY0-.62,DHE-.62*t),(DY1+.62,DHE-.62*t),(DY1+.62,DHE-.62*t+.16),(0,DHE+h*t+.20),(DY0-.62,DHE-.62*t+.16)],'x',DX0-.62,DX1+.62,'stone')
    S.box((-3.15,DY0-1.0,-.6),(-1.45,DY0,DF-.02),'stone'); S.box((-3.15,DY0-1.34,-.6),(-1.45,DY0-.98,.142),'stone'); S.box((-3.0,DY0-.9,2.45),(-1.6,DY0,2.62),'metal')
    xb=XB; S.box((xb-.80,DY0-.40,0),(xb+.80,DY0-.05,.52),'wood'); S.box((-.55,DY1,0),(.60,DY1+.42,1.10),'wood'); return S
XB=-(2.35)+(DX0+DX1)/2                                                                 # the bench on the front of the house
def demir_shed():
    S=Solid(); xs=np.linspace(NX0+.12,NX1-.12,3); ys=(NY0+.2,NY1-.2); hz=2.42; xm=(NX0+NX1)/2; w=NX1-NX0; t=math.tan(math.radians(27)); zr=hz+w/2*t
    for x in xs:
        for y in ys[int(x==xs[1]):]: S.box((x-.17,y-.17,-.3),(x+.17,y+.17,G('demir',x,y)+.16),'stone'); S.box((x-.07,y-.07,0),(x+.07,y+.07,hz),'wood')
    S.box((NX0,ys[1]+.05,-.2),(NX1,ys[1]+.11,hz+.1),'wood'); S.box((xs[2]+.045,NY0+.2,-.2),(xs[2]+.11,NY1,hz+.1),'wood'); S.box((2.85,ys[1]-.63,0),(5.85,ys[1]-.02,.89),'wood')       # two closed sides, the work bench
    body(S,[(NX0-.45,hz+.12-.45*t),(NX1+.45,hz+.12-.45*t),(NX1+.45,hz+.30-.45*t),(xm,zr+.25),(NX0-.45,hz+.30-.45*t)],'y',NY0-.2,NY1+.4,'wood')
    for x,y,a,h in((3.06,-1.1,.02,.38),(3.75,-1.35,.3,.19),(5.35,-2.3,-.03,.56)): S.box((-.31,-.21,0),(.31,.21,h),'wood',at(x,y,G('demir',x,y),-math.degrees(a)))
    return S
def demir_bridge():
    S=Solid(); x,y0,y1,w=BR['x'],BR['y0'],BR['y1'],BR['w']; z0,z1=G('demir',x,y0)+.05,G('demir',x,y1)+.05; L=math.hypot(y1-y0,z1-z0); d=np.array([0,(y1-y0)/L,(z1-z0)/L]); r=np.array([-1.,0,0]); M=np.c_[np.stack([r,d,np.cross(r,d)],1),[x,y0,z0]]
    S.box((-w/2,0,-.24),(w/2,L,0),'wood',M); [S.box((s*(w/2-.03)-.045,0,0),(s*(w/2-.03)+.045,L,1.00),'wood',M) for s in(-1,1)]; S.box((x+1.05-.20,y1-.50,-1.2),(x+1.05+.20,y1-.18,G('demir',x+1.05,y1-.35)+1.32),'metal')
    fence_(S,'demir',[(-6.0,-5.9),(x-.95,-5.9)],.82); fence_(S,'demir',[(x+.95,-5.9),(6.2,-5.9)],.82); [S.box((tx-.28,-5.63,-.3),(tx+.28,-5.07,G('demir',tx,-5.35)+.36),'wood') for tx in(x-1.35,x+1.35)]; return S
BOAT=(-7.75,.35,4.)                                                                   # the boat on trestles beside the house
# ---------------------------------------------------------------- the hotel
OCY=(OY0+OY1)/2; OT=OG+ON*OH; YB=-2.2; FL=OF
def hotel():
    S=Solid(); X=OX; H=OG-.30; b=.93; S.box((-X,OY0,-.7),(X,OY1,FL),'stone'); S.box((-X,OY0,H),(X,OY1,OT+.30),'stone'); S.box((-X-.05,OY1,H),(X+.05,OY1+1.6,H+.31),'stone')          # floor of the hall, all storeys above, balconies
    S.box((-X,OY0,0),(-b,OY0+.26,H),'stone'); S.box((b,OY0,0),(X,OY0+.26,H),'stone'); S.box((-b,OY0,2.50),(b,OY0+.26,H),'stone'); [S.box((s*b,OY0+.10,0),(s*1.9,OY0+.30,2.5),'metal') for s in(-1,1)]       # land side with the open door
    S.box((-X,OY1-.26,0),(1.86,OY1,H),'metal'); S.box((3.52,OY1-.26,0),(X,OY1,H),'metal'); S.box((-X,OY0,0),(-X+.26,OY1,H),'stone'); S.box((X-.26,OY0,0),(X,OY1,H),'stone')                        # lake side: glass, one part of it open
    S.box((-X,OY0,0),(-6.13,YB+.10,H),'stone'); S.box((6.13,OY0,0),(X,YB+.10,H),'stone')                                                         # kitchen, stairs and offices are closed
    [S.box((x-.17,OY1-1.02,0),(x+.17,OY1-.68,H),'stone') for x in np.linspace(-X,X,11)[1:-1]]
    S.box((4.48,-5.98,0),(5.20,-2.62,1.23),'wood'); S.box((6.02,-5.95,0),(6.13,-2.65,H),'wood'); S.box((-16.25,-1.30,0),(-15.56,3.30,1.25),'wood'); S.box((-17.6,-1.05,0),(-17.28,3.05,2.4),'wood')      # reception, bar, bottles
    [S.box((-15.05-.18,1.+u-.18,0),(-15.05+.18,1.+u+.18,.9),'metal') for u in np.linspace(-1.8,1.8,5)]; S.box((7.25,YB+.10,0),(8.55,YB+.62,1.9),'metal')
    for x,s in((-3.6,-1),(-1.6,1)): S.box((x-.41,.30,FL),(x+.41,2.10,FL+.42),'wood'); S.box((x+s*.41-s*.16,.30,FL),(x+s*.41,2.10,FL+.72),'wood')
    S.box((-2.9,.6,FL),(-2.3,1.8,FL+.42),'wood'); [S.box((1.5-.42,y-.42,FL),(1.5+.42,y+.42,FL+.44),'wood') for y in(.6,2.1)]; [S.box((x-.3,y-.3,FL),(x+.3,y+.3,FL+1.6),'wood') for x,y in((-5.4,-1.2),(5.5,4.6))]
    S.box((-2.3,OY0-1.95,-.4),(2.3,OY0-.05,.065),'stone'); S.box((-3.2,OY0-3.2,2.93),(3.2,OY0,3.08),'metal'); [S.box((s*2.70-.05,OY0-2.75,-.2),(s*2.70+.05,OY0-2.55,2.95),'metal') for s in(-1,1)]
    S.box((-14.4,OY0+1.9,OT),(12.6,OY1-2.2,OT+3.1),'metal'); return S
SXT=(9.6,12.8)
def hotel_terrace():
    S=Solid(); z=OF-.02; y0,y1,X=OY1,TE_Y,TE_X; S.box((-X,y0,-3.2),(X,y1+.05,z),'stone'); h=z+1.08
    S.box((-X,y1-.14,z),(SXT[0],y1-.05,h),'metal'); S.box((SXT[1],y1-.14,z),(X,y1-.05,h),'metal'); [S.box((s*(X-.14),y0+2.6,z),(s*(X-.05),y1,h),'metal') for s in(-1,1)]; k=0; zz=z; xm=sum(SXT)/2
    while zz-G('hotel',xm,y1+.33*(k+1))>.10 and k<18: k+=1; zz-=.165; S.box((SXT[0],y1+.33*(k-1),zz-1.2),(SXT[1],y1+.33*k+.02,zz),'stone')
    [S.box((x+s*.06-.06,y1,zz-.6),(x+s*.06+.06,y1+k*.33,z-.165*k/2+.0),'stone') for s,x in((-1,SXT[0]),(1,SXT[1]))]; [S.box((x-1.2,12.32,z),(x+1.2,12.78,z+.52),'metal') for x in(-15.5,-6.2,3.1,17.3)]; return S
def hotel_forecourt():
    S=Solid(); g=lambda x,y:G('hotel',x,y); [S.box((x-.40,OY0-2.0,-.3),(x+.40,OY0-1.2,g(x,OY0-1.6)+1.45),'metal') for x in(-3.6,3.6)]; [S.box((x-.065,y-.065,-.6),(x+.065,y+.065,g(x,y)+.83),'metal') for x,y in((-9.,-8.3),(-14.,-8.3),(9.,-8.3),(14.,-8.3),(19.,-8.4))]
    [S.box((x-.16,-9.76,-.5),(x+.16,-9.44,g(x,-9.6)+.05),'metal') or S.box((x-.05,-9.65,-.5),(x+.05,-9.55,g(x,-9.6)+7.7),'metal') for x in(-17.5,-16.2,-14.9)]; S.box((19.6,-10.30,-1.2),(21.0,-10.10,g(20.3,-10.2)+1.9),'metal'); [S.box((6.2+i*.75-.03,-8.17,-.4),(6.2+i*.75+.03,-7.53,g(6.2+i*.75,-7.9)+.82),'metal') for i in range(5)]; return S
SETS=[(-13.2,9.6,10.,1),(-9.4,11.0,-20.,1),(-5.0,9.4,35.,1),(-1.2,10.9,5.,0),(5.6,9.8,-12.,1),(8.4,11.2,40.,0),(14.8,9.7,20.,1),(17.0,11.4,-8.,0)]     # tables on the terrace: place, turn, parasol open
DINING=[(8.6,.5,10.),(11.6,.2,40.),(14.8,.6,-15.),(9.6,3.3,70.),(12.7,3.1,25.),(15.6,3.4,-40.),(-9.0,.3,20.),(-11.9,2.2,-30.)]          # tables in the hall
# ---------------------------------------------------------------- bakery and graves
def bakery():
    S=Solid(); S.box((-3.21-1.26,-5.75,.50),(-3.21+1.26,-5.20,2.80),'wood'); return S
def bakery_out(): S=Solid(); S.box((-4.14,-6.16,.40),(-3.58,-5.78,.66),'wood'); S.box((-3.20,-6.17,.40),(-2.64,-5.79,.66),'wood'); S.box((-4.90,-6.36,-.1),(-4.32,-5.44,.38),'wood'); S.box((-1.28,-7.40,-.2),(-.68,-6.70,.92),'wood'); return S
def graves():
    S=Solid(); g=lambda x,y:G('grave',x,y)
    for a,b in(((-2.75,2.05),(5.35,2.05)),((5.35,2.05),(5.35,-2.2))):
        a,b=np.array(a),np.array(b); L=np.linalg.norm(b-a); m=int(round(L/.9)); u=(b-a)/L; nn=np.array([-u[1],u[0]])*.20
        for i in range(m): p,q=a+(b-a)*i/m,a+(b-a)*(i+1)/m; z=(g(*p)+g(*q))/2; body(S,[p-nn,q-nn,q+nn,p+nn],'z',z-.5,z+.62,'stone')
    for (x,w),bx in zip(GR,(((.25,.25,.42),(.30,.05,1.42)),((.36,.18,1.08),),((.36,.20,.12),(.27,.10,1.08)),((.31,.27,.24),(.21,.18,1.32)),((.06,.06,1.36),(.30,.06,1.0)))): [S.box((x-a,.27-b_,g(x,.27)-.3),(x+a,.27+b_,g(x,.27)+h),'stone') for a,b_,h in bx]
    return S
# ---------------------------------------------------------------- the ways in: from the road to every place, in the frame of its house; heights are found by st_houses_place.way()
WAYS=dict(
 ruedi=('ruedi',[(1.87,-10.2),(1.87,-8.0),(1.87,-5.6),(1.87,-4.3),(1.80,-2.9),(1.80,-1.0),(.55,-1.0),(-.45,-1.75)]),
 ruedi_table=('ruedi',[(-.45,-1.75),(-1.45,-1.30)]),
 demir=('demir',[(-1.6,-14.5),(-1.6,-12.2),(-1.6,-6.8),(-1.9,-5.0),(-2.35,-3.9),(-2.38,-2.6),(-2.55,-1.1)]),
 demir_shed=('demir',[(-1.9,-5.0),(2.9,-4.6),(4.6,-3.8),(4.55,-1.3),(4.5,-.2)]),
 hotel=('hotel',[(38.,-17.1),(28.,-12.4),(20.6,-8.9),(6.,-9.6),(0.,-9.2),(0.,-6.9),(0.,-4.4),(2.9,-1.0)]),
 hotel_terrace=('hotel',[(2.9,-1.0),(2.7,4.2),(2.7,6.8),(11.2,8.6),(11.2,13.0),(11.2,17.0)]),
 bakery=('bakery',[(-2.2,-10.5),(-2.6,-7.6)]),grave=('grave',[(0.,-5.0),(0.,-1.9)]))
def floor_(n,x,y):
    """height one stands at"""
    z=G(n,x,y)
    if n=='ruedi':
        if -RY<y<SY1 and -RX<x<RX: return RF
        if -RY-1.15<=y<=-RY and abs(x-RDX)<.88: return RF-.02
        if y<RST['y'] and y>RST['y']-RST['n']*RST['tread']: return G(n,RDX,-5.72)+.02-int((RST['y']-y)/RST['tread'])*RST['rise']
    if n=='demir':
        if DY0-1.0<=y<=DY0 and -3.15<x<-1.45: return DF-.02
        if DY0<y<KY1 and DX0<x<KX1: return DF
        if BR['y1']<=y<=BR['y0'] and abs(x-BR['x'])<.7: t=(y-BR['y0'])/(BR['y1']-BR['y0']); return (G(n,BR['x'],BR['y0'])*(1-t)+G(n,BR['x'],BR['y1'])*t)+.05
    if n=='hotel' and abs(x)<TE_X and OY0-.1<y<TE_Y: return OF
    return z
def way(name): n,P=WAYS[name]; return [np.round(W(n,x,y,floor_(n,x,y)+.05),2).tolist() for x,y in P]
def place(b):
    R=[FR['ruedi']]; D=[FR['demir']]; O=[FR['hotel']]; q=lambda n:b.model(n,'thing',R)
    # ---- Ruedi
    b.model('ruedi_house','house',R,shape=ruedi_house()); b.model('ruedi_room','thing',R,shape=ruedi_room()); b.model('ruedi_garden','thing',R,shape=ruedi_garden()); [q('ruedi_'+n) for n in('stove','furniture','pictures','curtains','little','scans')]
    s=Solid(); s.box((-.09,-.09,-.4),(.09,.09,3.4),'wood'); b.model('ruedi_signal','thing',[E('ruedi',5.7,-4.3,-.2)],shape=s); b.model('ruedi_rug','thing',[E('ruedi',-.78,-1.18,RF+.001,90.)]); b.model('ruedi_lamp','thing',[E('ruedi',-2.76,-2.08,RC),E('demir',-4.30,-.85,KC,40.)]); top=RF+SBX[3]+.0005
    b.model('ruedi_radio','thing',[E('ruedi',-3.16,SY1-.24,top,2.)]); b.model('ruedi_cap','thing',[E('ruedi',-2.64,SY1-.22,top,24.)]); sh=RF+1.7135; [b.model('ruedi_signal_lamp%d'%k,'thing',[E('ruedi',SX0+.135,y,sh,-90.+t)]) for k,(y,t) in enumerate(((.60,6.),(.24,-5.),(-.10,3.),(-.68,-8.)))]
    zf=RF+.575; fr=(-.50,SY0+.012+.47); b.thing('ruedi_drawer','ruedi_drawer',E('ruedi',*fr,zf),slide=(0.,.27,0.,1.4),when='used ruedi_drawer'); Me=E('ruedi',fr[0]+.02,fr[1]-.200,zf+.0198,188.); go=np.asarray(Me)[:3,:3].T@(np.asarray(E('ruedi',*fr,zf))[:3,:3]@np.array([0.,.27,0.])); b.thing('ruedi_envelope','ruedi_envelope',Me,slide=(*[float(round(q,5)) for q in go],1.4),when='used ruedi_drawer',gone='used jetty_chain')
    for n,a in(('h',(TIME[0]%12)*30.+TIME[1]/2.),('m',TIME[1]*6.)): b.thing('clock_%s_ruedi'%dict(h='hour',m='minute')[n],'ruedi_clock_'+n,E('ruedi',CLOCK_[0],SY1-.0578-(.0028 if n=='m' else 0.),CLOCK_[2],0.,0.,a))
    [b.model(n,'thing') for n in('ruedi_drawer','ruedi_envelope','ruedi_clock_h','ruedi_clock_m')]
    # ---- the Demirs
    b.model('demir_house','house',D,shape=demir_house()); [b.model('demir_'+n,'thing',D) for n in('room','kitchen','table')]; b.model('demir_shed','house',D,shape=demir_shed()); b.model('demir_nets','thing',D); b.model('demir_bridge','thing',D,shape=demir_bridge()); s=Solid(); s.box((-.78,-2.2,0),(.78,2.2,.98),'wood'); x,y,t=BOAT; b.model('demir_boat','thing',[E('demir',x,y,G('demir',x,y),t)],shape=s)
    # ---- the hotel
    b.model('hotel_ground','house',O,shape=hotel()); b.model('hotel_terrace','thing',O,shape=hotel_terrace()); b.model('hotel_forecourt','thing',O,shape=hotel_forecourt()); [b.model('hotel_'+n,'house',O) for n in('top','sign')]; b.model('hotel_drive','road',O); b.model('hotel_end','house',[E('hotel',OX,OCY,0.,-90.),E('hotel',-OX,OCY,0.,90.)])
    r=np.random.default_rng(36); L={k:[] for k in('lake_a','lake_b','lake_c','land_a','land_b')}; n=int(round(2*OX/OB))
    for i in range(ON):
        for j in range(n): x=-OX+OB*(j+.5); z=OG+i*OH; L['lake_'+r.choice(list('abc'),p=[.42,.33,.25])].append(E('hotel',x,OY1,z,180.)); L['land_'+r.choice(list('ab'),p=[.55,.45])].append(E('hotel',x,OY0,z))
    [b.model('hotel_'+k,'house',v) for k,v in L.items()]; z=OF-.02; s=Solid(); s.box((-.36,-.36,.70),(.36,.36,.75),'metal'); s.box((-.05,-.05,0),(.05,.05,.70),'metal'); [s.box((.82*math.sin(a)-.25,.82*math.cos(a)*-1-.25,0),(.82*math.sin(a)+.25,-.82*math.cos(a)+.25,.45),'metal') for a in(.1,1.65,3.2,4.75)]; b.model('hotel_set','thing',[E('hotel',x,y,z,t) for x,y,t,_ in SETS],shape=s)
    s=Solid(); s.box((-.44,-.44,.70),(.44,.44,.756),'wood'); s.box((-.05,-.05,0),(.05,.05,.70),'metal'); [s.box((.80*math.sin(a)-.25,-.80*math.cos(a)-.25,0),(.80*math.sin(a)+.25,-.80*math.cos(a)+.25,.45),'wood') for a in(.8,2.35,3.95,5.5)]; b.model('hotel_dining','thing',[E('hotel',x,y,OF,t) for x,y,t in DINING],shape=s)
    s=Solid(); s.box((-.21,-.21,0),(.21,.21,.22),'stone'); s.box((-.03,-.03,.2),(.03,.03,2.6),'wood'); [b.model(m,'thing',[E('hotel',x+1.25*math.cos(t*.017),y+1.25*math.sin(t*.017)*.6,z,t*2.) for x,y,t,o in SETS if o==k],shape=s) for m,k in(('hotel_parasol',1),('hotel_parasol_shut',0))]
    # ---- bakery and graves
    b.model('bakery_shop','house',[FR['bakery']],shape=bakery()); b.model('bakery_before','thing',[FR['bakery']],shape=bakery_out()); b.model('graves','thing',[FR['grave']],shape=graves())
    b.model('houses_flowers_0','thing',[E('ruedi',-2.90,-RY-.115,WZ+.074,180.,0,0,.95),E('demir',-4.45,DY0-.115,1.12+.068,180.,0,0,.87)]); b.model('houses_flowers_1','thing',[E('ruedi',-.50,-RY-.115,WZ+.074,180.,0,0,.95),E('ruedi',3.45,-RY-.115,WZ+.062,180.,0,0,.79)])
    # ---- lamps
    w=(1.,.70,.42); b.lamp(W('ruedi',-2.76,-2.08,RC-.80),colour=w,lumen=800,reach=7.,cone=(72.,88.),size=.03); b.lamp(W('ruedi',RDX,-RY-.50,2.62),colour=w,lumen=400,reach=5.,cone=(70.,88.),size=.03,dark=1)
    c=(1.,.80,.58); [b.lamp(W('hotel',x,1.9,OG-.40),colour=c,lumen=2600,reach=10.,cone=(74.,89.),size=.12) for x in(-13.8,-2.6,9.0)]; b.lamp(W('hotel',4.80,-4.3,1.88),colour=c,lumen=900,reach=6.,cone=(0,0),size=.08); [b.lamp(W('hotel',x,OY0-1.6,2.90),colour=c,lumen=700,reach=7.,cone=(66.,86.),size=.05,dark=1) for x in(-1.8,1.8)]
    b.lamp(W('demir',-4.30,-.85,KC-.80),colour=w,lumen=800,reach=7.,cone=(72.,88.),size=.03); b.lamp(W('demir',-1.50,DY0-.25,2.10),colour=w,lumen=350,reach=5.,cone=(0,0),size=.04,dark=1)
    # ---- what the game has to know about the materials
    have=set()
    for f in glob.glob(PK+'story/*.glm'):
        with open(f,'rb') as q_: q_.read(4); h=json.loads(q_.read(int.from_bytes(q_.read(4),'little')))
        if h['lib']=='st_houses': have|={s for s,_,_ in h['parts']}
    ok=lambda *n:[x for x in n if x in have]
    b.slots(dry=ok(*DRY),both=ok(*BOTH),lamp=ok('ho_bulb','ho_opal_day','ho_opal')); b.J['pictures'].update(st_houses_photos='six photographs of the railway without people, drawn for the game, with captions in pencil',st_houses_dial='dial of the clock, drawn for the game',st_houses_papers='envelope, paper of thanks, calendar, labels of the letter boxes, price cards, board and hours of the bakery, menu, newspaper, drawn for the game',st_houses_rug='pattern of the carpet, drawn for the game')
    p=lambda n,x,y,z:'%.2f,%.2f,%.2f'%tuple(W(n,x,y,z))
    for t in('ruedi_house         spot     %s                12    the house of Ruedi Zaugg                                                   new'%p('ruedi',RDX,-4.6,.25),'ruedi_room          spot     %s                1.8   the living room of Ruedi Zaugg                                             new'%p('ruedi',-.6,-1.3,RF),
        'ruedi_drawer        thing    %s                1.2   the drawer under the window | Open the drawer                              new'%p('ruedi',fr[0],fr[1]+.30,zf+.12),'demir_house         spot     %s                12    the house of the Demir family                                              new'%p('demir',-2.3,-4.2,.1),'demir_kitchen       spot     %s                2.2   the kitchen of the Demir family                                            new'%p('demir',-2.6,-1.1,DF),
        'grauholz_hotel      spot     %s                14    the hotel by the lake                                                      new'%p('hotel',0.,OY0-1.5,.1),'hotel_hall          spot     %s                4     the hall of the hotel                                                      new'%p('hotel',1.,-3.5,OF),
        'bakery              spot     %s                4     the bakery                                                                 new'%p('bakery',-2.4,-7.2,.1),'grave_jakob         spot     %s                2.4   the grave of Jakob Steiner beside the church                               new'%p('grave',0.,-1.9,G('grave',0,-1.9))): b.spot(t)
    for n in WAYS: b.spot('# way %-14s %s'%(n,' '.join('%.2f,%.2f,%.2f'%tuple(q) for q in way(n))))
DRY='ho_pine ho_pine_ceiling ho_floor ho_hall_wall ho_glaze ho_paper ho_cream_boards ho_floor_tin ho_cushion ho_cushion2 ho_curtain ho_gilt ho_navy ho_loden ho_patent ho_crumb ho_bread ho_photos ho_rug ho_dial ho_papers napkin china coffee cutlery p_leather'.split()
BOTH='ho_crumb ho_bread lace gleaf petal petal_pink ho_daisy ho_curtain ho_net ho_seat ho_loden galvanised logend ho_flag p_fab_mustard ho_hedge'.split()
