"""the bench at the lookout: one thick plank, worn hollow where two people sit, a railing of round wood, a plate with the line of the mountains"""
from st_huts_kit import *
def look_(c):
    g=house.g; K=HK(); G_=lambda x,y:G('look',x,y); un=(math.cos(LBA),math.sin(LBA),0); f=Fr((LBX,LBY,-.03),un); L,D,h=1.72,.40,.455
    u=np.linspace(-L/2,L/2,90); v=np.linspace(-D/2,D/2,22); U,V=np.meshgrid(u,v); w=np.exp(-((U-.40)/.20)**2-((V+.0)/.13)**2)+np.exp(-((U+.36)/.21)**2-((V+.0)/.13)**2); e=np.minimum(L/2-abs(U),D/2-abs(V)); z=h-.016*w-.022*np.clip(1-e/.03,0,1)**2-.003*np.abs(np.sin(V*37+np.sin(U*3)*.5))**8; P=np.array([f.pts([(a,b,q) for a,b,q in zip(*r)]) for r in zip(U,V,z)]); gr(K,P,'paleo',.5); n,m=P.shape[:2]
    for q in(P[0],P[-1],P[:,0],P[:,-1]): 
        lo=q.copy(); lo[:,2]=h-.115; X=np.stack([q,lo],1); gr(K,X,'oldwood',.4); gr(K,X[:,::-1],'oldwood',.4)
    bx(K,f,(0,0,h-.105),(L-.01,D-.01,.02),.003,'oldwood')
    for s in(-1,1): boulder(K,f.p(s*.58,0,.17),(.20,.20,.27),g,'mossy',n=34,rough=.06,squash=.80); bx(K,f,(s*.58,-.17,.60),(.085,.070,.75),.012,'oldwood',tilt=rot('u',.16))
    [bx(K,f,(0,-.235-.045*i,.70+.17*i),(L-.06,.036,.135),.014,'paleo' if i else 'oldwood',tilt=rot('u',.16)) for i in range(2)]; [K.lathe(f.p(s*.58+t,-.212-.045*i,.70+.17*i),f.un,[(0,.012),(.004,.010),(.006,0)],10,'iron') for s in(-1,1) for i in range(2) for t in(-.02,.02)]
    R=[np.array([x,y,G_(x,y)]) for x,y in LR]; [K.cyl(p-[0,0,.5],p+[g.normal(0,.015),g.normal(0,.015),1.02],.055,14,r1=.050,m='bark') for p in R]; [K.lathe(p+[0,0,1.015],(0,0,1),[(0,.051),(.018,.036),(.022,0)],14,'log') for p in R]
    for a,b in zip(R[:-1],R[1:]):
        d=(b-a)/np.linalg.norm(b-a); nn=np.cross(d,[0,0,1.]); nn/=np.linalg.norm(nn); 
        for z,r in((.92,.040),(.48,.034)): t=np.linspace(-.03,1.03,9); K.tube(np.stack([a+(b-a)*q-nn*.0+[0,0,z-.015*math.sin(q*3.14)] for q in t])-nn*.075,r,12,m='oldwood'); [K.cyl(p-nn*.13+[0,0,z],p+nn*.02+[0,0,z],.008,8,m='iron') for p in(a+d*.0,b)]
    x,y=LPL; zg=G_(x,y); d=np.array([.245,-.97,0]); r=np.array([d[1],-d[0],0]); a=math.radians(32); up=d*math.cos(a)+np.array([0,0,math.sin(a)]); no=np.cross(r,up); c0=np.array([x,y,zg+1.16]); w,hh=.62,.62*560/1800; K.cyl((x,y,zg-.4),(x,y,zg+1.10),.060,16,r1=.055,m='bark'); M=np.stack([r,up,no],1); K.box(c0-no*.028,(w+.09,hh+.09,.045),M,.008,'oldwood'); K.box(c0-no*.003,(w+.03,hh+.03,.005),M,.001,'enamw'); [K.lathe(c0+r*s*(w/2+.006)+up*t*(hh/2+.006),no,[(0,.006),(.002,.005),(.003,0)],10,'shine') for s in(-1,1) for t in(-1,1)]
    fin(c,'bench',K,40); picc(c,'peaks','peaks',tuple(c0-r*w/2-up*hh/2+no*.0006),tuple(r*w),tuple(up*hh),n=(2,2)); stones(c,'look')
JOBS=dict(hut_look=look_)
