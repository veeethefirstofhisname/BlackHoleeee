"""road vehicles: the yellow village bus, a farmer's 4x4 and a coupe. Own frame: y forward, x to the right, ground at z=0. Wheels are separate, so they can roll.
The coupe starts from Mike Pan's free demo car of the Blender project; the other two are built here."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from skin import *
reset(); SC=bpy.context.scene
def coll(n): c=bpy.data.collections.new(n); SC.collection.children.link(c); return c
class Ring:
    """body in plan: slightly bowed front and rear with round corners; u runs from the front centre over the left side to the rear"""
    def __init__(s,w,yf,yr,Rf,Rr,rf,rr):
        def half(F,R1,RC): al=np.arcsin((w-RC)/(R1-RC)); t=np.linspace(0,al,90)[:-1]; h=np.linspace(al,np.pi/2,70); return np.concatenate([np.stack([R1*np.sin(t),F-R1+R1*np.cos(t)],1),np.stack([w-RC+RC*np.sin(h),F-R1+(R1-RC)*np.cos(al)+RC*np.cos(h)],1)])
        a,b=half(yf,Rf,rf),half(-yr,Rr,rr); L=np.concatenate([a*[-1,1],b[::-1]*[-1,-1],b[1:]*[1,-1],a[::-1][:-1]*[1,1]]); L=np.concatenate([L,L[:1]]); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))]; k=np.r_[True,np.diff(d)>1e-9]; L,d=L[k],d[k]
        n=6000; s.UT=d[-1]; s.u=np.linspace(0,s.UT,n); P=np.stack([np.interp(s.u,d,L[:,i]) for i in(0,1)],1); T=np.gradient(P,axis=0); T[0]=T[-1]=(-1,0); T/=np.linalg.norm(T,axis=1,keepdims=True); s.x,s.y=P.T; s.nx,s.ny=T[:,1],-T[:,0]; s.w=w; s.sl=(s.x<-w+1e-4); s.sr=(s.x>w-1e-4)
    def __call__(s,u): q=np.mod(u,s.UT); return [np.interp(q,s.u,a) for a in(s.x,s.y,s.nx,s.ny)]
    def L(s,y): return float(np.interp(-y,-s.y[s.sl],s.u[s.sl]))
    def R(s,y): return float(np.interp(y,s.y[s.sr],s.u[s.sr]))-s.UT                      # right side: negative numbers, growing towards the front
def body_of(G,ins,ins_f,ins_r,yf=(2.7,4.0),yr=(-2.9,-4.1)):
    """ins: how far the walls lean in at height z; ins_f, ins_r: how far the whole front or rear leans back"""
    sm=lambda y,a,b:(lambda t:t*t*(3-2*t))(np.clip((y-a)/(b-a),0,1))
    def f(U): x,y,nx,ny=G(U[:,0]); z=U[:,1]; q=ins(z); return np.stack([x-nx*q,y-ny*q-ins_f(z)*sm(y,*yf)+ins_r(z)*sm(y,*yr),z],1)
    return f
def arch(u,r,zc,z0,n=26,sq=0.):
    """wheel opening, from the lower edge over the top and back down; sq makes it squarer"""
    a0=np.arcsin(np.clip((z0-zc)/r,-1,1)); t=np.linspace(np.pi-a0,a0,n); c,s_=np.cos(t),np.sin(t); k=1+sq*(np.abs(np.sin(2*t))); return np.stack([u+r*c*k,np.maximum(zc+r*s_*k,z0)],1)
def shell_loop(u0,u1,z0,z1,arches,n=2):
    """outer edge of a body side: bottom with the wheel openings cut in, then back along the top"""
    P=[(u0,z0)]
    for a in sorted(arches,key=lambda a:a[:,0].mean()): P+=[tuple(q) for q in a]
    return np.array(P+[(u1,z0),(u1,z1),(u0,z1)])
def tyre_mat(name='tyre_road'):
    m,t=material(name); P=OBJ(t); n=noise(t,P,9.,5.); c=t.mix(t.ramp(n,[(.35,0),(.75,1)]),(.016,.016,.016),(.052,.047,.041)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.82,'Specular IOR Level':.3,'Normal':t('Bump',{'Height':noise(t,P,60.,2.),'Strength':.15,'Distance':.004})})); return m
def cloth_mat(name,a,b):
    m,t=material(name); P=OBJ(t); v=t('TexVoronoi',{'Vector':P,'Scale':34.}); c=t.mix(t.ramp(t('SeparateColor',{0:v.outputs[1]}).outputs[0],[(.60,0),(.62,1)]),a,b); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.95,'Sheen Weight':.3})); return m
def lamp_red(name,col=(.62,.012,.010),e=.6): 
    m,t=material(name); t.surf(t('AddShader',{0:t('BsdfPrincipled',{'Base Color':(*col,1),'Roughness':.10,'Coat Weight':.9,'Normal':t('Bump',{'Height':t('TexVoronoi',{'Vector':OBJ(t),'Scale':60.}).outputs[0],'Strength':.25,'Distance':.004})}),1:t('Emission',{'Color':(*col,1),'Strength':e})})); return m
def led_mat(name,col=(1.,.42,.03)):
    """display board: rows of small lamps behind smoked glass; 'a'=1 where they burn"""
    m,t=material(name); a=ATT(t,'a'); t.surf(t('AddShader',{0:t('BsdfPrincipled',{'Base Color':(.006,.006,.006,1),'Roughness':.08,'Coat Weight':1.}),1:t('Emission',{'Color':(*col,1),'Strength':t.math('MULTIPLY',a,2.6)})})); return m
MN=['yellow','blackg','plastic','rubber','chrome','alloy','under','glass','clear','bulb','tailred','amber','white','inside','floor','seat','pole','red','ink','plate','tyre','led','disc','roof','green','cream','grass','steelp','reverse','wood','hay','wheelc','glassc','vinyl']
MT=[paint('bus_yellow',(.88,.50,.005),.24,.90,dirt=.24,z0=.25,z1=1.3,streak=.22,dust=(.23,.17,.11),chips=.10,wave=.003,fade=.06),plain('frit',(.006,.006,.0065),.07,spec=.6,coat=1.),plain('bumper',(.030,.031,.032),.62,var=.2),plain('rubber_v',(.012,.012,.012),.6),steel('chrome_v',(.72,.72,.71),.12),steel('alloy_v',(.50,.50,.49),.30),grime('under_v',(.020,.020,.021),(.14,.11,.08),amt=.5),pane('glass_v',(.42,.47,.46),1.25,film=.03),pane('lens_v',(.95,.95,.94),1.1,film=.02),glow('lamp_v',(1.,.93,.80),9.),lamp_red('tail_v'),lamp_red('amber_v',(.80,.25,.010),.25),plain('white_v',(.72,.72,.70),.35,coat=.4),plain('trim_v',(.20,.205,.21),.8),plain('floor_v',(.055,.057,.062),.9),cloth_mat('seat_v',(.060,.075,.16),(.42,.075,.045)),plain('pole_v',(.80,.42,.010),.35,coat=.5),plain('red_v',(.46,.010,.010),.32,coat=.6),plain('ink_v',(.012,.012,.013),.4),plain('plate_v',(.74,.74,.72),.35),tyre_mat(),led_mat('led_v'),steel('disc_v',(.34,.33,.32),.38),paint('bus_roof',(.62,.61,.57),.4,.4,dirt=.5,z0=2.6,z1=3.1,dust=(.20,.17,.13)),
    paint('farm_green',(.012,.052,.026),.30,.80,dirt=.62,z0=.35,z1=1.25,streak=.40,dust=(.20,.150,.095),chips=.35,wave=.004,fade=.30),paint('farm_cream',(.60,.54,.38),.38,.55,dirt=.35,z0=1.7,z1=2.1,dust=(.22,.18,.12)),plain('grille_v',(.012,.012,.012),.5),paint('steel_v',(.040,.041,.043),.5,.2,dirt=.6,z0=.3,z1=1.0,dust=(.18,.135,.09)),lamp_red('reverse_v',(.70,.70,.68),.1),plain('wood_v',(.23,.135,.07),.75,var=.35,scale=22.),plain('hay_v',(.42,.31,.12),.95,var=.35,bump=.8,scale=60.),paint('wheel_cream',(.56,.52,.40),.42,.3,dirt=.7,z0=0,z1=.9,dust=(.20,.15,.10)),pane('glass_c',(.76,.80,.78),1.,.02),plain('vinyl_v',(.060,.056,.052),.55,var=.15)]
mi={n:i for i,n in enumerate(MN)}.__getitem__
def finish(name,K,C,sharp=32): o=kitmesh(name,K.arrays(),MT,C,sharp=sharp); return o
FRONT=np.array([(-1,0,0),(0,1,0),(0,0,1)],float).T; REAR=np.array([(1,0,0),(0,-1,0),(0,0,1)],float).T
def wall(S,u,v): p,R=S.frame(u,v); return p,np.stack([R[:,0],R[:,1],-R[:,2]],1)
def flat(K,p,R,v,f,m,off=0.,a=None): v=np.asarray(v,float); K.add(np.asarray(p)+v[:,:1]*R[:,0]+v[:,1:2]*R[:,2]+R[:,1]*off,f,m,a)      # flat figures on a wall: R columns = along, outwards, up
def words(K,p,R,txt,cap,m,off=.002,mid=True,font=BOLD,sx=1.,a=None): v,f,w=text2d(txt,cap,font,sx=sx); v=v-[w/2 if mid else 0,0]; flat(K,p,R,v,f,m,off,a)
def plate(K,p,R,txt,w=.30,h=.08): K.box(np.asarray(p)+R[:,1]*.006,(w,.008,h),R,.002,mi('plate')); K.box(np.asarray(p)+R[:,1]*.002,(w+.03,.010,h+.03),R,.003,mi('plastic')); words(K,np.asarray(p)-R[:,2]*(h*.29),R,txt,h*.58,mi('ink'),.0115,sx=.86)
def wheel(name,r,w,rim,style,m='alloy',tread=26):
    """axle along x, outer face towards +x"""
    C=coll(name); K=Kit(); h=w/2; K.lathe((0,0,0),(1,0,0),[(-h*.86,rim),(-h*.96,rim+.012),(-h,r*.80),(-h*.92,r*.955),(-h*.70,r),(h*.70,r),(h*.92,r*.955),(h,r*.80),(h*.96,rim+.012),(h*.86,rim)],72,mi('tyre'))
    for q in(-.38,0,.38): K.lathe((q*w,0,0),(1,0,0),[(-.006,r+.001),(-.005,r-.008),(.005,r-.008),(.006,r+.001)],72,mi('rubber'))
    for i in range(tread*2): a=i*np.pi/tread; R=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]); K.box(R@np.array([(-1)**i*h*.74,0,r-.004]),(h*.36,.018,.018),R,m=mi('rubber'))
    b=mi(m); K.lathe((0,0,0),(1,0,0),[(-h*.84,rim-.004),(-h*.84,rim+.008),(-h*.74,rim+.004),(-h*.70,rim-.022),(h*.55,rim-.022),(h*.74,rim+.004),(h*.84,rim+.008),(h*.84,rim-.004)],64,b)
    if style=='bus':
        K.lathe((0,0,0),(1,0,0),[(h*.50,rim-.022),(h*.30,rim*.86),(-h*.10,rim*.60),(-h*.05,rim*.42),(h*.30,rim*.40),(h*.42,rim*.36),(h*.46,.0)],56,b)
        for i in range(8): a=(i+.5)*np.pi/4; c=np.array([0,np.cos(a),np.sin(a)]); K.lathe(c*rim*.73+[h*.10,0,0],(1,0,0),[(0,rim*.115),(.004,rim*.110),(.004,0)],16,mi('grass'))
        for i in range(10): a=i*np.pi/5; c=np.array([0,np.cos(a),np.sin(a)]); K.cyl(c*rim*.50+[h*-.06,0,0],c*rim*.50+[h*.10,0,0],.012,6,m=mi('steelp'))
    else:                                                                            # pressed steel with round holes
        K.lathe((0,0,0),(1,0,0),[(h*.50,rim-.022),(h*.10,rim*.92),(h*.26,rim*.70),(h*.34,rim*.52),(h*.10,rim*.40),(h*.10,rim*.30),(h*.55,rim*.28),(h*.60,rim*.20),(h*.60,0)],56,b)
        for i in range(10): a=(i+.5)*np.pi/5; c=np.array([0,np.cos(a),np.sin(a)]); K.lathe(c*rim*.80+[h*.205,0,0],(1,0,0),[(0,rim*.082),(.003,rim*.075),(.003,0)],14,mi('grass'))
        for i in range(5): a=i*2*np.pi/5; c=np.array([0,np.cos(a),np.sin(a)]); K.cyl(c*rim*.41+[h*.08,0,0],c*rim*.41+[h*.30,0,0],.011,6,m=mi('chrome'))
    K.lathe((0,0,0),(1,0,0),[(-h*.72,rim*.80),(-h*.60,rim*.80),(-h*.60,0)],32,mi('under')); return finish(name,K,C,28)
def lampround(K,p,n,r,m='bulb',bez='chrome',deep=.05):
    n=np.asarray(n,float); K.lathe(np.asarray(p),n,[(-deep,r*.35),(-deep*.55,r*.72),(0,r*.97)],28,mi('chrome')); K.lathe(np.asarray(p)-n*deep*.96,n,[(0,r*.34),(.002,0)],16,mi(m)); K.lathe(np.asarray(p),n,[(-.002,r),(.008,r*1.0),(.010,r*1.10),(-.006,r*1.16)],32,mi(bez)); K.lathe(np.asarray(p),n,[(.002,r*.98),(.010,r*.60),(.013,0)],28,mi('clear'))
def seatrow(K,x,y,z,w=.44,f=1.,m='seat'):
    K.box((x,y,z+.43),(w,.44,.11),bev=.035,m=mi(m)); K.box((x,y-f*.235,z+.78),(w,.10,.66),np.array([[1,0,0],[0,.985,f*.17],[0,-f*.17,.985]]),.035,mi(m)); K.box((x,y-f*.31,z+1.13),(w*.62,.07,.14),bev=.03,m=mi(m)); K.box((x,y,z+.19),(w*.35,.30,.38),m=mi('trim' if False else 'inside'))
def steering(K,c,r,tilt): a=np.linspace(0,2*np.pi,41)[:-1]; ca,sa=np.cos(tilt),np.sin(tilt); Q=np.stack([r*np.cos(a),-r*np.sin(a)*ca,r*np.sin(a)*sa],1)+c; K.tube(Q,.014,8,mi('ink'),close=True); K.cyl(c,np.asarray(c)+[0,.10*sa+.05,-.22],.022,10,m=mi('ink')); [K.box(np.asarray(c)+q*.5-np.asarray(c)*.5,(.03,.03,.012),m=mi('ink')) for q in Q[::20]]; K.box(c,(2*r*.92,.034,.016),np.array([[1,0,0],[0,ca,sa],[0,-sa,ca]]),.004,mi('ink'))
def wiper(K,S,u,z,L,ang,off=.03):
    p,R=wall(S,u,z); d=R[:,0]*np.sin(ang)+R[:,2]*np.cos(ang); a=p+R[:,1]*off; K.lathe(p,R[:,1],[(0,.022),(off+.012,.020),(off+.014,0)],14,mi('ink')); K.cyl(a,a+d*L*.62+R[:,1]*.004,.008,8,r1=.006,m=mi('ink')); q=a+d*L*.62; K.box(q-R[:,1]*(off*.55),(.016,.012,L*.86),np.stack([np.cross(R[:,1],d),R[:,1],d],1),.002,mi('ink'))
# ------------------------------------------------------------------------------------------------ the yellow bus
def bus():
    C=coll('bus_body'); K=Kit(); G=Ring(1.175,4.35,-4.35,4.6,15.,.34,.22); ZB,ZR=.29,2.66; cl=lambda z,a,b:np.clip((z-a)/(b-a),0,1)
    S=Skin(body_of(G,lambda z:.085*cl(z,1.15,2.75)**1.6+.10*np.clip(.50-z,0,1),lambda z:.34*cl(z,.98,2.75)**1.25+.20*np.clip(.46-z,0,1),lambda z:.10*cl(z,1.2,2.75)**1.5+.15*np.clip(.50-z,0,1)))
    YA,YB=1.92,-2.55; r=.52; A=[arch(G.L(YA),r,.41,ZB),arch(G.L(YB),r,.41,ZB),arch(G.R(YA)+G.UT,r,.41,ZB),arch(G.R(YB)+G.UT,r,.41,ZB)]; u0=G.R(2.55); u1=u0+G.UT; RR=lambda y:G.R(y) if y>2.55 else G.R(y)+G.UT
    def q(a,b): a,b=sorted((a,b)); return a,b
    def pan(ua,ub,z0,z1,rr=.06): a,b=q(ua,ub); return rrect(a,z0,b,z1,rr)
    wind=pan(-.985,.985,1.04,2.30,.10); mir=G.UT/2; back=pan(mir-.86,mir+.86,1.42,2.34,.09)
    left=[(3.70,2.72,.98),(2.55,.98,1.22),(.88,-.72,1.22),(-.82,-2.42,1.22),(-2.52,-3.88,1.22)]; right=[(2.38,.76,1.22),(-.98,-2.42,1.22),(-2.52,-3.88,1.22)]; doors=[(3.78,2.68),(.60,-.82)]
    panes=[wind,back]+[pan(G.L(a),G.L(b),z,2.36) for a,b,z in left]+[pan(RR(a),RR(b),z,2.36) for a,b,z in right]
    dl=[pan(RR(a),RR(b),.40,2.44,.05) for a,b in doors]
    dark=[pan(-1.10,1.10,.965,2.655,.05),pan(mir-.95,mir+.95,1.34,2.42,.08),pan(G.L(3.80),G.L(-4.02),1.13,2.45,.05),pan(G.L(3.80),G.L(2.62),.90,1.2,.03),pan(RR(2.50),RR(.70),1.13,2.45,.04),pan(RR(-.90),RR(-4.02),1.13,2.45,.05)]
    S.surface('shell',shell_loop(u0,u1,ZB,ZR,A),[MT[0],MT[1]],C,holes=panes+dl,regions=dark,h=.09)
    S.surface('lining',rrect(u0,.965,u1,ZR-.02),[MT[mi('inside')]],C,holes=[np.maximum(l,[-99,.97]) if l[:,1].min()<.97 else l for l in panes+dl],h=.12,off=-.055)
    for l in panes: S.rim(K,l,0,-.05,mi('rubber')); S.surface('pane',l,[MT[mi('glass')]],C,h=.16,off=-.003); S.gasket(K,l,[(-.003,-.004),(.004,-.004),(.004,.0012),(-.003,.0012)],mi('rubber'))
    for a in A: S.gasket(K,np.concatenate([a,a[::-1]+[0,.0001]]) if False else a,[(-.002,-.10),(.030,-.004),(.030,.014),(-.002,.014)],mi('plastic'),h=.05) if False else [K.tube(S.P(a)+S.N(a)*.004,.018,8,mi('plastic')) for _ in(0,)]
    # doors: two glass leaves in black frames
    for (a,b),l in zip(doors,dl):
        S.rim(K,l,.0,-.07,mi('rubber')); n=1 if a>2 else 2; w=(a-b)/n
        for i in range(n):
            f=pan(RR(a-i*w-.012),RR(a-(i+1)*w+.012),.415,2.425,.04); g=pan(RR(a-i*w-.075),RR(a-(i+1)*w+.075),.62,2.36,.05); S.surface('door',f,[MT[1]],C,holes=[g],h=.2,off=-.012); S.surface('pane',g,[MT[mi('glass')]],C,h=.2,off=-.014); S.rim(K,f,-.012,-.045,mi('ink'))
            y=a-i*w-w*.5; K.tube(bend([S.at(RR(y+w*.30),.80,-.05),S.at(RR(y+w*.30),.80,-.10),S.at(RR(y+w*.30),1.75,-.10),S.at(RR(y+w*.30),1.75,-.05)],.04),.014,8,mi('pole'))
        K.box(S.at(RR((a+b)/2),.375,-.02),(a-b,.10,.03),S.frame(RR((a+b)/2),.5)[1],.006,mi('alloy'))
    # joints of the panels, waist line, lettering
    seam=lambda P:[K.tube(S.P(dense(P,.08) if False else P)+0*S.N(P),.0032,5,mi('ink'))]
    for y in(.95,-.85): seam(np.stack([np.full(12,G.L(y)),np.linspace(ZB+.01,1.12,12)],1))
    for y in(.68,-.90): seam(np.stack([np.full(12,RR(y)),np.linspace(ZB+.01,1.12,12)],1))
    for lo,hi in((G.L(2.50),G.L(-4.0)),(RR(-4.0),RR(-.90)),(RR(.68),RR(2.44))): lo,hi=q(lo,hi); u=np.linspace(lo,hi,40); K.tube(S.P(np.stack([u,np.full(40,1.015)],1))+S.N(np.stack([u,np.full(40,1.015)],1))*.001,.016,6,mi('red'))
    for sd,yy in((1,.05),(-1,-1.65)): 
        uu=G.L(yy) if sd>0 else RR(-1.43); v,f,w=text2d('Glacier Line',.205 if sd>0 else .125,BOLD,sx=.94); S.decal(K,v-[w/2,0],f,(uu,.655),.0016,mi('ink'))
    for sd in(1,-1): uu=G.L(-3.45) if sd>0 else RR(-3.45); v,f,w=text2d('12',.20,BOLD); S.decal(K,v-[w/2,0],f,(uu,.660),.0016,mi('red'))
    # front: lamps, grille, board, wipers, mirrors
    for sg in(-1,1):
        S.surface('lampbay',rrect(sg*.86-.24,.60,sg*.86+.24,.84,.09),[MT[1]],C,h=.06,off=.003)
        for du,rr_ in((-.10,.078),(.10,.066)): p,R=S.frame(sg*.86+sg*du,.725); lampround(K,p+R[:,1]*.012,R[:,1],rr_)
        p,R=S.frame(sg*1.13,.72); K.box(p+R[:,1]*.004,(.09,.012,.17),R,.005,mi('amber')); p,R=S.frame(sg*.80,.42); lampround(K,p+R[:,1]*.012,R[:,1],.045,'white',bez='plastic'); wiper(K,S,sg*.80,1.0,.80,-sg*1.22)
        pm=S.at(sg*1.00,2.48,0); q_=pm+np.array([-sg*-.0+(-sg)*.26,.30,-.04]) ; K.tube(bend([pm,pm+np.array([-sg*.12,.26,.03]),q_,q_+np.array([0,.0,-.16])],.08),.017,8,mi('ink')); K.box(q_+np.array([0,.0,-.36]),(.20,.10,.40),bev=.035,m=mi('ink')); K.box(q_+np.array([0,-.052,-.36]),(.165,.004,.35),m=mi('chrome'))
    S.surface('grille',rrect(-.42,.535,.42,.625,.03),[MT[mi('grass')]],C,h=.2,off=.002); [K.box(S.at(0,z,.006),(.80,.010,.007),S.frame(0,z)[1],m=mi('chrome')) for z in(.555,.58,.605)]
    S.surface('skirt',pan(-1.02,1.02,ZB+.005,.50,.02),[MT[mi('plastic')]],C,h=.12,off=.006); S.rim(K,pan(-1.02,1.02,ZB+.005,.50,.02),.006,-.01,mi('plastic')); p,R=wall(S,0,.40); plate(K,p+R[:,1]*.012,R,'SEE 12')
    B=np.array([]); v,f,w=text2d('12  Seestrasse',.155,BOLD,sx=.92); p,R=wall(S,0,2.475); K.val=1.; S.decal(K,v-[w/2,.0775],f,(0,2.475),.003,mi('led')); K.val=0.
    v,f,w=text2d('Glacier Line',.105,BOLD); p,R=S.frame(0,.875); 
    # rear
    for sg in(-1,1):
        for z,m in((1.28,'tailred'),(1.12,'amber'),(.96,'tailred'),(.80,'reverse')): p,R=S.frame(mir+sg*1.02,z); K.lathe(p,R[:,1],[(0,.070),(.012,.070),(.016,.058),(.016,0)],24,mi('ink')); K.lathe(p+R[:,1]*.004,R[:,1],[(.010,.058),(.022,.045),(.026,0)],24,mi(m))
    l=pan(mir-.80,mir+.80,.55,1.27,.04); S.gasket(K,l,[(-.004,-.006),(.004,-.006),(.004,.001),(-.004,.001)],mi('ink')); [K.box(S.at(mir,z,.004),(1.05,.012,.012),S.frame(mir,z)[1],m=mi('grass')) for z in np.linspace(.62,.86,8)]; p,R=wall(S,mir,1.02); plate(K,p+R[:,1]*.004,R,'SEE 12',.30,.15)
    S.surface('skirt',pan(mir-1.05,mir+1.05,ZB+.005,.48,.02),[MT[mi('plastic')]],C,h=.12,off=.006); p,R=wall(S,mir-.55,2.50); words(K,p,R,'12',.13,mi('ink'),.003); wiper(K,S,mir+.1,1.40,.62,.95)
    # roof
    def roofskin(U): ph=U[:,1]*np.pi/2; k=1-np.cos(ph); b=S.P(np.stack([U[:,0],np.full(len(U),ZR)],1)); x,y,nx,ny=G(U[:,0]); i=.40*k; return np.stack([b[:,0]-nx*i,b[:,1]-ny*i,ZR+.27*np.sin(ph)],1)
    T=Skin(roofskin); nu,nw=320,12; U=np.stack(np.meshgrid(np.linspace(0,G.UT,nu),np.linspace(0,1,nw)),-1).reshape(-1,2); P=T.P(U); N=T.N(np.stack([U[:,0],np.clip(U[:,1],.004,.996)],1)); o=mesh('cove',P,grid=(nw,nu),mat=MT[0],coll=C); o.data.normals_split_custom_set_from_vertices(N); top=P[-nu:-1]; n=nu-1; i=np.arange(n); mesh('roof',np.concatenate([top,[[0,0,ZR+.285]]]),np.stack([i,(i+1)%n,np.full(n,n)],1),mat=MT[mi('roof')],coll=C)
    K.box((0,-.6,ZR+.36),(1.55,2.3,.20),bev=.07,m=mi('white')); [K.box((x,-.6+y,ZR+.465),(.52,.80,.012),bev=.004,m=mi('grass')) for x in(-.36,.36) for y in(-.55,.55)]; [K.box((0,y,ZR+.30),(.80,.75,.06),bev=.02,m=mi('white')) for y in(2.0,-2.9)]; K.cyl((.45,3.0,ZR+.26),(.45,2.85,ZR+.62),.008,6,r1=.003,m=mi('ink'))
    # inside
    F=.50; c_=.56                                                                                 # floor and frame leave the wheel wells free
    for a_,b_ in((-4.2,YB-c_),(YB-c_,YB+c_),(YB+c_,YA-c_),(YA-c_,YA+c_),(YA+c_,4.2)):
        w_=1.36 if abs((a_+b_)/2-YA)<.01 or abs((a_+b_)/2-YB)<.01 else 2.24; K.box((0,(a_+b_)/2,F-.03),(w_,b_-a_,.05),m=mi('floor')); K.box((0,(a_+b_)/2,.36),(min(w_,2.0),b_-a_,.16),m=mi('under'))
    K.box((0,-.25,2.60),(2.02,7.3,.02),m=mi('white')); [K.box((x,-.3,2.60),(.10,7.0,.015),m=mi('clear')) for x in(-.55,.55)]
    SE=[]
    for y in(.55,-.25,-1.05,-1.85,-2.65,-3.45): SE+=[(-.90,y),(-.44,y)]
    for y in(1.65,-1.55,-2.35,-3.45): SE+=[(.86,y)]
    for x,y in SE: seatrow(K,x,y,F)
    seatrow(K,-.55,3.05,F+.14,.50); steering(K,np.array([-.55,3.62,F+.95]),.235,.42); K.box((0,3.98,.95),(2.0,.42,.42),bev=.08,m=mi('ink')); K.box((-.02,2.55,1.05),(.05,.75,1.1),bev=.02,m=mi('inside')); K.box((-.55,2.60,1.15),(1.05,.04,1.3),bev=.01,m=mi('inside'))
    for x,y in((.25,2.3),(.55,.75),(.55,-.95),(-.20,.95),(-.20,-1.45),(.45,-2.0)): K.cyl((x,y,F),(x,y,2.6),.017,10,m=mi('pole'))
    for x in(-.25,.35): K.cyl((x,2.3,2.18),(x,-3.6,2.18),.015,8,m=mi('pole'))
    for y in(YA,YB): K.cyl((-1.0,y,.41),(1.0,y,.41),.06,12,m=mi('under')); [K.box((sd*.98,y,.66),(.34,1.0,.52),bev=.12,m=mi('under')) for sd in(-1,1)] if False else [K.lathe((sd*1.10,y,.41),(-sd,0,0),[(0,.50),(.40,.50),(.40,0)],36,mi('under')) for sd in(-1,1)]
    o=finish('bus_parts',K,C); wheel('bus_wheel',.405,.235,.265,'bus'); return dict(axles=[(YA,.985,.405,1),(YB,.965,.405,0)],size=(1.25,4.5,3.15),seats=SE,floor=F,driver=(-.55,3.05,F+.14))
# ------------------------------------------------------------------------------------------------ the farmer's 4x4
def jeep():
    C=coll('jeep_body'); K=Kit(); G=Ring(.845,.60,-2.05,30.,30.,.075,.085); H=Ring(.835,2.06,.40,30.,30.,.10,.05); ZB,ZW,ZR=.56,1.17,1.86; g=mi('green'); YA,YB=1.33,-1.12
    S=Skin(body_of(G,lambda z:.075*np.clip((z-ZW)/.7,0,1),lambda z:.24*np.clip((z-1.12)/.74,0,1.2),lambda z:.05*np.clip((z-ZW)/.7,0,1),yf=(.10,.50),yr=(-1.6,-1.98))); F=Skin(body_of(H,lambda z:.02*np.clip((z-1.0)/.1,0,1),lambda z:.015*np.clip((z-.95)/.1,0,1),lambda z:0*z)); mir=G.UT/2
    def pan(a,b,z0,z1,r=.05): a,b=sorted((a,b)); return rrect(a,z0,b,z1,r)
    ar=[arch(G.L(YB),.47,.38,ZB,sq=.05),arch(G.R(YB)+G.UT,.47,.38,ZB,sq=.05)]; RR=lambda y:G.R(y)+G.UT; u0,u1=0.,G.UT                       # the seam hides behind the bonnet
    u0=G.R(.52); u1=u0+G.UT; RR=lambda y:G.R(y) if y>.52 else G.R(y)+G.UT
    wind=pan(-.70,.70,1.245,1.795,.05); back=pan(mir-.50,mir+.50,1.25,1.72,.05); W_=[(.46,-.36),(-.50,-1.18),(-1.28,-1.94)]; side=[pan(G.L(a),G.L(b),1.225,1.745,.045) for a,b in W_]+[pan(RR(a),RR(b),1.225,1.745,.045) for a,b in W_]
    ho=[wind,back]+side; S.surface('cab',shell_loop(u0,u1,ZB,ZR,ar),[MT[g]],C,holes=ho,h=.07); S.surface('lining',rrect(u0,.90,u1,ZR-.02),[MT[mi('inside')]],C,holes=ho,h=.12,off=-.045)
    for i_,l in enumerate(ho): S.rim(K,l,0,-.04,mi('rubber')); S.gasket(K,l,seal(.026,.010,.002),mi('rubber')); S.surface('pane',l,[MT[mi('glassc')]],C,h=.16,off=-.010)      # clear glass all round, as these cars have it: the driver is seen through every window
    for a in ar: K.tube(S.P(a)+S.N(a)*.012,.020,8,mi('plastic'))
    ln=lambda P:K.tube(S.P(P),.0042,5,mi('ink'))
    for L_ in(G.L,RR):
        a,b=L_(.52),L_(-.44); 
        for P in(np.stack([np.full(20,b),np.linspace(.62,1.80,20)],1),np.stack([np.linspace(a,b,20),np.full(20,.62)],1),np.stack([np.linspace(a,b,20),np.full(20,1.185)],1)): ln(P)
        ln(np.stack([np.full(12,a+(b-a)*.012),np.linspace(.62,1.80,12)],1)); p,R=S.frame(L_(-.33),1.08); K.box(p+R[:,1]*.022,(.12,.018,.026),R,.007,mi('ink')); K.box(p+R[:,1]*.006,(.15,.014,.045),R,.006,mi('ink'))
        for z in(.78,1.08): p,R=S.frame(L_(.49),z); K.cyl(p-R[:,2]*.045+R[:,1]*.012,p+R[:,2]*.045+R[:,1]*.012,.013,10,m=mi('steelp')); K.box(p+R[:,1]*.005,(.13,.008,.05),R,.003,mi('steelp'))
        u=np.linspace(L_(.50),L_(-1.98),50); K.tube(S.P(np.stack([u,np.full(50,ZW)],1))+S.N(np.stack([u,np.full(50,ZW)],1))*.006,.010,6,g)
    # front wings, grille, lamps
    fa=[arch(H.L(YA),.46,.38,.50,sq=.05),arch(H.R(YA)+H.UT,.46,.38,.50,sq=.05)]; v0=H.UT/2-H.UT; v1=H.UT/2; fa=[arch(H.L(YA),.46,.38,.50,sq=.05),arch(H.R(YA),.46,.38,.50,sq=.05)]; F.surface('nose',shell_loop(v0,v1,.50,1.115,fa),[MT[g]],C,h=.07)
    for a in fa: K.tube(F.P(a)+F.N(a)*.012,.020,8,mi('plastic'))
    F.surface('grille',rrect(-.40,.64,.40,1.03,.03),[MT[mi('grass')]],C,h=.2,off=.004); [K.box(F.at(0,z,.014),(.78,.016,.016),F.frame(0,z)[1],.004,g) for z in np.linspace(.68,.99,7)]
    for sg in(-1,1): p,R=F.frame(sg*.60,.86); K.lathe(p,R[:,1],[(0,.125),(.018,.125),(.022,.112),(.004,.105)],32,g); lampround(K,p+R[:,1]*.016,R[:,1],.090); p,R=F.frame(sg*.60,1.045); K.lathe(p,R[:,1],[(0,.034),(.020,.032),(.024,0)],18,mi('amber')); p,R=F.frame(sg*.60,.665); K.lathe(p,R[:,1],[(0,.030),(.016,.028),(.020,0)],18,mi('reverse'))
    y=np.r_[np.linspace(.42,1.92,12),1.96,1.99,2.015,2.035,2.046,2.052]; X=np.linspace(-1,1,29); Z=np.array([[1.115+.085*(1-abs(q)**6)*np.clip((2.052-yy)/.13,0,1)**.5 for q in X] for yy in y]); K.grid(np.stack([np.broadcast_to(X*.815,Z.shape),np.broadcast_to(y[:,None],Z.shape),Z],-1),g); 
    for sg in(-1,1): K.box((sg*.33,1.28,1.203),(.05,1.42,.010),bev=.004,m=g); K.tube(np.stack([np.full(20,sg*.60),np.linspace(.50,2.03,20),np.full(20,1.196)],1),.004,5,mi('ink')); K.box((sg*.60,1.80,1.206),(.03,.09,.022),bev=.006,m=mi('ink'))
    K.box((0,2.17,.55),(1.68,.13,.15),bev=.018,m=mi('steelp')); [K.box((sg*.42,2.08,.55),(.08,.16,.10),bev=.01,m=mi('steelp')) for sg in(-1,1)]; plate(K,np.array([0,2.237,.555]),FRONT,'SEE 48'); wiper(K,S,-.12,1.215,.46,-.95); wiper(K,S,.52,1.215,.46,-.95)
    K.box((0,.56,1.195),(1.50,.10,.05),bev=.015,m=g); [K.box((x,.60,1.223),(.16,.05,.006),m=mi('grass')) for x in(-.42,0,.42)]
    for sg in(-1,1): p=np.array([sg*.86,.44,1.24]); K.tube(bend([p,p+[sg*.10,.04,.05],p+[sg*.12,.04,.10]],.03),.009,8,mi('ink')); K.box(p+[sg*.13,.04,.18],(.13,.05,.19),bev=.02,m=mi('ink')); K.box(p+[sg*.13,.013,.18],(.105,.004,.16),m=mi('chrome')); K.box((sg*.87,.25-.55,.40),(.10,1.15,.05),bev=.015,m=mi('steelp')); K.box((sg*.74,-1.66,.40),(.26,.02,.34),bev=.004,m=mi('rubber')); K.box((sg*.74,.80,.42),(.26,.02,.30),bev=.004,m=mi('rubber'))
    # roof with gutter, ribs and rack
    xr,yf,yb=.775,.30,-2.02; X=np.linspace(-1,1,33); Yv=np.linspace(0,1,29); Z=np.array([[ZR+.075*(1-abs(a)**5)*(1-abs(2*b-1)**9)+.006*(np.cos(a*7*np.pi)>.55)*(abs(a)<.75)*(.05<b<.95) for a in X] for b in Yv]); K.grid(np.stack([np.broadcast_to(X*xr,Z.shape),np.broadcast_to((yb+(yf-yb)*Yv)[:,None],Z.shape),Z],-1),mi('cream')); e=rrect(-xr-.012,yb-.012,xr+.012,yf+.012,.07); K.tube(np.concatenate([e,np.full((len(e),1),ZR+.004)],1),.014,8,mi('cream'),close=True)
    a=[(-.66,.12),(.66,.12),(.66,-1.70),(-.66,-1.70)]; zr=ZR+.17
    for z in(zr,zr+.10): K.tube(np.array([(x,y,z) for x,y in rrect(-.66,-1.70,.66,.12,.06)]),.012,8,mi('ink'),close=True)
    for y in np.linspace(-1.62,.04,8): K.cyl((-.66,y,zr),(.66,y,zr),.009,8,m=mi('ink'))
    for x in(-.66,.66):
        for y in(-1.6,-.8,.0): K.cyl((x,y,zr+.10),(x*1.13,y,ZR-.01),.010,8,m=mi('ink'))
    for x in(-.34,.0): K.box((x,-.80,zr+.055),(.035,2.5,.07),bev=.006,m=mi('wood'))
    for y in np.linspace(-1.95,.35,9): K.cyl((-.34,y,zr+.055),(0.,y,zr+.055),.014,8,m=mi('wood'))
    K.box((.36,-1.25,zr+.13),(.46,.62,.24),bev=.03,m=mi('plastic')); K.box((.36,-.45,zr+.09),(.40,.55,.16),bev=.05,m=mi('red'))
    # rear: spare wheel, lamps, plate, hitch
    for sg in(-1,1):
        for z,m in((.98,'tailred'),(.86,'amber'),(.74,'tailred')): p,R=S.frame(mir+sg*.72,z); K.lathe(p,R[:,1],[(0,.046),(.026,.044),(.032,0)],20,mi(m))
    plate(K,np.array([-.46,-2.182,.525]),REAR,'SEE 48',.28,.085); K.box((0,-2.13,.52),(1.60,.10,.12),bev=.015,m=mi('steelp')); K.cyl((0,-2.16,.52),(0,-2.30,.52),.022,10,m=mi('steelp')); K.lathe((0,-2.29,.52),(0,0,1),[(0,.018),(.05,.018),(.06,.027),(.085,.025),(.095,0)],16,mi('chrome'))
    for x in(-.62,.62): ln(np.stack([np.full(12,mir+x),np.linspace(.62,1.80,12)],1))
    for z in(.80,1.40): p,R=S.frame(mir+.60,z); K.box(p+R[:,1]*.008,(.14,.014,.05),R,.004,mi('steelp'))
    # below and inside
    K.box((0,0,.52),(1.10,4.0,.12),bev=.01,m=mi('under')); K.box((0,-.8,.60),(1.60,2.5,.05),m=mi('floor')); K.box((0,1.25,.80),(1.10,1.40,.40),m=mi('under'))
    for y in(YA,YB): K.cyl((-.66,y,.37),(.66,y,.37),.045,12,m=mi('under')); K.lathe((.12,y,.37),(1,0,0),[(-.13,.02),(-.11,.09),(0,.13),(.11,.09),(.13,.02)],18,mi('under')); [K.cyl((sd*.50,y+.10,.36),(sd*.46,y+.05,.80),.028,10,m=mi('under')) for sd in(-1,1)]; [K.lathe((sd*.80,y,.38),(-sd,0,0),[(0,.45),(.26,.45),(.26,0)],30,mi('under')) for sd in(-1,1)]
    for x in(-.38,.38): seatrow(K,x,-.18,.40,.46,m='vinyl')
    seatrow(K,0,-1.25,.42,1.15,m='vinyl'); steering(K,np.array([-.38,.275,1.10]),.19,.60); K.box((0,.44,1.10),(1.45,.22,.18),bev=.04,m=mi('ink'))
    finish('jeep_parts',K,C); wheel('jeep_wheel',.375,.225,.205,'steel','wheelc',22); o=bpy.data.objects.new('spare',bpy.data.objects['jeep_wheel'].data); o.rotation_euler=(0,0,-math.pi/2); o.location=(.12,-2.05-.115-.03,1.02); C.objects.link(o)
    return dict(axles=[(YA,.735,.375,1),(YB,.735,.375,0)],size=(.95,2.3,2.2),seats=[(.38,-.19)],floor=.52,driver=(-.38,-.19,.34),lean=2.)
# ------------------------------------------------------------------------------------------------ the coupe
def coupe(cols):
    f=ROOT+'dl/cars/bmw/bmw27_cpu.blend'
    with bpy.data.libraries.load(f,link=False) as (a,b): b.objects=[n for n in a.objects if n not in('Camera','Camera.001','Camera.002','Camera.003','Camera.004','Camera.005','Light','Floor','1M')]
    T=bpy.data.collections.new('tmp'); SC.collection.children.link(T); O={o.name:o for o in b.objects if o}; [T.objects.link(o) for o in O.values()]; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); s=.736; Xc=.565
    M=np.array([[0,s,0,0],[-s,0,0,Xc*s],[0,0,s,.02*s],[0,0,0,1.]]); MAP=dict(Glass='glassc',Interior='inside',MatteBlack='plastic',BlackPlastic='plastic',Chrome='chrome',ChromeMatte='alloy',TireRubber='tyre',HeadlightGlass='clear',HeadLightGlass='bulb',HeadLightAngelEye='white',HeadlightChrome='chrome',HeadlightMatte='plastic')
    def bake(o,X):
        e=o.evaluated_get(dg); me=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg); me.transform(Matrix(X.tolist())); 
        if np.linalg.det(X[:3,:3])<0: me.flip_normals()
        for i,m in enumerate(list(me.materials)): me.materials[i]=MT[mi(MAP[m.name.split('.')[0]])] if m and m.name.split('.')[0] in MAP else m
        me.shade_smooth(); return me
    B=coll('coupe_tmp'); own=lambda n:n.startswith(('Roundel','TireRoundel','plate','carRig','carController','Cube','Tire','Brake','brake'))
    from mathutils import Matrix
    out=[]
    for n,o in O.items():
        if o.type!='MESH' or own(n): continue
        me=bake(o,M@np.array(o.matrix_world)); me.name='coupe_'+n; out.append((n,me))
    C0=coll('coupe_wheel'); Wm=np.array([[0,s,0,0],[-s,0,0,0],[0,0,s,0],[0,0,0,1.]])
    c0=np.array([1.62,-.02,.45,0.]); Tm=np.eye(4); Tm[:3,3]=-c0[:3]
    for n in('TireRubber','TireRim','TireBolts'):                                    # the outer face looks to -Y in the file; here it has to look to +x
        X=np.array([[0,-s,0,0],[s,0,0,0],[0,0,s,0],[0,0,0,1.]])@Tm@np.array(O[n].matrix_world); me=bake(O[n],X); me.name='coupe_'+n; C0.objects.link(bpy.data.objects.new('coupe_'+n,me))
    K=Kit(); K.lathe((.085,0,0),(1,0,0),[(0,.030),(.012,.028),(.014,0)],20,mi('ink')); finish('coupe_cap',K,C0)
    K=Kit(); yr=-(3.385-Xc)*s; plate(K,np.array([0,yr-.012,1.09*s+.015]),REAR,'SEE 731',.30,.082); yf=-(-2.40-Xc)*s; plate(K,np.array([0,yf+.045,.60*s]),FRONT,'SEE 731',.30,.07); steering(K,np.array([-.42,.38,.72]),.18,.75); xt=finish('coupe_parts',K,B); B.objects.unlink(xt)
    for nm,p in cols.items():
        C=coll('coupe_'+nm); C.objects.link(bpy.data.objects.new('coupe_parts_'+nm,xt.data))
        for n,me in out:
            o=bpy.data.objects.new(f'{n}_{nm}',me); C.objects.link(o)
            for i,sl in enumerate(o.material_slots):
                if sl.material and sl.material.name.startswith('CarShell'): sl.link='OBJECT'; sl.material=p
    for o in O.values(): bpy.data.objects.remove(o)
    bpy.data.collections.remove(T); bpy.data.collections.remove(B)
    return dict(axles=[(-(-1.38-Xc)*s,1.04*s,.47*s,1),(-(2.24-Xc)*s,1.02*s,.47*s,0)],size=(1.0,2.25,1.5),seats=[(.42,-.05)],floor=.12,driver=(-.42,-.05,-.10),lean=8.)      # the car brings its own seats
if __name__=='__main__':
    import json; INFO={}; INFO['bus']=bus(); INFO['jeep']=jeep()
    INFO['coupe']=coupe(dict(silver=paint('coupe_silver',(.30,.31,.325),.26,.95,dirt=.16,z0=.1,z1=.9,dust=(.20,.17,.13),streak=.1),blue=paint('coupe_blue',(.010,.030,.095),.22,.98,dirt=.16,z0=.1,z1=.9,dust=(.18,.15,.12),streak=.1),red=paint('coupe_red',(.33,.010,.008),.22,.98,dirt=.16,z0=.1,z1=.9,dust=(.18,.13,.10),streak=.1),white=paint('coupe_white',(.66,.66,.64),.25,.95,dirt=.22,z0=.1,z1=.9,dust=(.24,.20,.15),streak=.2)))
    json.dump(INFO,open(ROOT+'geo/cars.json','w')); 
    for im in bpy.data.images:
        if im.packed_file is None and im.source=='FILE' and not os.path.exists(bpy.path.abspath(im.filepath)): print('no picture',im.name)
    bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/cars.blend',compress=True); print('CARS saved',{c.name:len(c.objects) for c in bpy.data.collections})
