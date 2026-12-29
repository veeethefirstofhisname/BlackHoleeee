"""what lies on the tables of the terrace, and what stands and hangs at the wall of the café. Imported only inside of Blender"""
from st_terrace_shape import *; from st_terrace_art import SHEET
def uvbox(n,m=6): x,y,w,h=SHEET[n]; return (x+m)/2048,1-(y+h-m)/2048,(x+w-m)/2048,1-(y+m)/2048
def page(K,n,X,flip=False,mat='print',box_=None,**k):
    """a grid of points that carries a part of the printed sheet: rows from below to above, columns from left to right"""
    X=np.asarray(X,float); u0,v0,u1,v1=box_ or uvbox(n); r,c=X.shape[:2]; uv=np.stack(np.meshgrid(np.linspace(u0,u1,c),np.linspace(v0,v1,r)),-1); K.grid(X,uv,I.__getattr__(mat),.5,.5,flip=flip,**k)
def lathe(K,pr,m,n=48,at=(0,0,0),r=.0008,**k): K.lathe(at,Z_,pr,n,m,r=r,**k)
CUP=[(.0,0),(.0,.0225),(.0035,.0240),(.006,.0238),(.012,.0290),(.026,.0375),(.048,.0420),(.0605,.0432),(.0622,.0422),(.0605,.0408),(.047,.0392),(.026,.0346),(.013,.0255),(.0095,.0150),(.009,0)]
def cup(K,z,liquid,level=.050,turn=0.):
    lathe(K,CUP,I.china,64,(0,0,z),.0012); a=math.radians(turn); R=rt(Z_,turn); P=spl([(.0385,0,.052),(.050,0,.0555),(.062,0,.047),(.061,0,.033),(.049,0,.0215),(.034,0,.0185)],22); K.tube((P@R.T)+[0,0,z],np.interp(np.linspace(0,1,22),[0,.15,.85,1],[.0050,.0036,.0036,.0050]),12,I.china)
    if liquid: rr=float(np.interp(level,[.013,.026,.047,.0605],[.0255,.0346,.0392,.0408])); K.lathe((0,0,z+level),Z_,[(.0004,rr+.0003),(0,rr-.0018),(0,0)],48,liquid,a=0.) if 0 else K.grid(np.stack([np.stack([q*np.cos(t_),q*np.sin(t_),np.full(49,z+level+e)],1) for t_ in(np.linspace(0,2*np.pi,49),) for q,e in((0.0001,0),(rr*.5,0),(rr*.90,0),(rr*.97,.0002),(rr+.0002,.0012))]),m=liquid,a=np.repeat([.0,.0,.12,.65,.9],49) if liquid==I.coffee else .3,flip=True)
def saucer(K,z,n=64): lathe(K,[(0,0),(0,.034),(.0035,.0375),(.004,.0385),(.009,.056),(.0155,.0735),(.0172,.0742),(.0168,.0725),(.0105,.0560),(.0066,.0370),(.0058,.0270),(.0058,0)],I.china,n,(0,0,z),.0010)
def spoon(K,p,yaw,pitch=0.,L=.135,m=None):
    """lies along +y of its own, bowl in front, 1 mm of steel"""
    m=I.steel if m is None else m; K.push(rt(Z_,yaw)@rt(X_,pitch),p); u=np.linspace(-1,1,13); v=np.linspace(0,2*np.pi,25); t=np.linspace(0,1,9); B0=[np.stack([.0145*q*np.sin(v)*(1-.12*np.cos(v)),L-.022+.0215*q*np.cos(v),np.full(25,.0076+.0062*(q*q-1))],1) for q in t]; X=np.array(B0); K.grid(X,m=m,flip=True); K.grid(X[::-1]-[0,0,.0011],m=m,flip=True); K.grid(np.stack([X[-1],X[-1]-[0,0,.0011]]),m=m,flip=True)
    s=np.linspace(0,1,18); y=L-.042-s*(L-.042); w=np.interp(s,[0,.1,.5,.85,.97,1],[.0060,.0036,.0040,.0078,.0072,.003]); z=.0012+.0062*(1-s)**1.2+.0050*np.sin(np.clip(s*1.3,0,1)*np.pi)*(1-s); K.sweep(oval(1.,.32,12),np.stack([0*s,y,z],1),up=Z_,m=m,size=w*2 if 0 else w*1.9); K.pop()
def disc(K,z,r,m,**k): K.lathe((0,0,z),Z_,[(0,r),(0,0)],40,m,**k)
def flower(K,p,d,kind,s=1.):
    """alpine flowers: g bell of deep blue, e felted white star, d daisy, r small pink"""
    g=K.g; d=unit(d); R=frame(d); K.push(R,p); n,ln,w,m,cup_=dict(g=(5,.017,.0115,I.blue_petal,.7),e=(9,.017,.0058,I.white_petal,.12),d=(17,.014,.0036,I.white_petal,.10),r=(5,.0085,.0075,I.pink,.35))[kind]; ln*=s; w*=s
    for i in range(n):
        a=i*2*np.pi/n+g.normal(0,.05); l=ln*g.uniform(.86,1.1); t=np.linspace(0,1,7); wd=w*np.sin(np.pi*np.clip(t*.86+.10,0,1))**.7; h=l*(cup_*t**.8+.0-(.30 if kind!='g' else .5)*cup_*t**3)+g.normal(0,.0006); r=.0012+l*t*(1-.35*cup_); y=np.linspace(-1,1,5); X=np.stack([r[:,None]*np.ones(5),wd[:,None]/1.*y*.55,h[:,None]+.0011*y**2*(1 if kind!='e' else -1)],-1); X[...,2]+=.0004*np.sin(9*y+i); X=X@rt(Z_,math.degrees(a)).T; K.grid(X,m=m,a=float(g.random())); K.grid(X-[0,0,.00025],m=m,a=float(g.random()),flip=True)
    if kind in('d','e'): [ball(K,(.0030*math.cos(q)*(j>0),.0030*math.sin(q)*(j>0),.0016),(.0024,.0024,.0020),8,I.yellow) for j,q in enumerate(np.linspace(0,2*np.pi,7))]
    else: K.cyl((0,0,0),(0,0,.0055*s),.0011,8,m=I.yellow)
    K.lathe((0,0,-.007*s),Z_,[(0,.0008),(.003,.0024*s),(.007,.0026*s),(.0075,0)],10,I.stem); K.pop()
def leafy(K,p,d,l,w,m=None):
    d=unit(d); s=unit(np.cross(d,[0.1,.2,1.])); n=np.cross(s,d); t=np.linspace(0,1,8); wd=w*np.sin(np.pi*np.clip(t*.93+.05,0,1)); y=np.linspace(-1,1,5); X=np.asarray(p)+d*(l*t)[:,None,None]+s*(wd[:,None]*y/2)[...,None]+n*((-.28*l*t**2)[:,None]+(np.abs(y)*w*.13)[None])[...,None]; m=I.leaf if m is None else m; a=float(K.g.uniform(.3,.8)); K.grid(X,m=m,a=a); K.grid(X-n*.0003,m=m,a=a,flip=True)
# ================================================================ on the tables
def m_cup(c): K=MK(200); saucer(K,0); cup(K,.0062,I.coffee,.050,-35); spoon(K,(-.028,-.062,.0135),20,-3.); fin(c,'cup',K,60)
def m_cup_drunk(c): K=MK(201); saucer(K,0); cup(K,.0062,I.coffee,.0145,120); spoon(K,(.040,-.055,.0135),-14,-3.); g=K.g; [ball(K,(.055*math.cos(a),.055*math.sin(a),.0112),(.0011,.0014,.0008),6,I.crumb) for a in g.uniform(0,6.28,9)]; fin(c,'cup',K,60)
def m_tea(c):
    K=MK(202); saucer(K,0); cup(K,.0062,I.tea,.049,60); spoon(K,(-.045,-.052,.0135),28,-3.); P=[(.012,.026,.052),(.018,.037,.0640),(.0195,.0425,.0695),(.0205,.0455,.0660),(.023,.050,.045),(.027,.057,.0195),(.034,.069,.0205)]; K.tube(spl(P,30),.00045,5,I.thread); o=unit((.45,.9,0)); s=np.cross(o,Z_); e=np.array(P[-1])
    X=np.array([[e+s*x+o*y+Z_*(.0004+.012*max(0,.012-y)-.30*max(y-.010,0)*.8) for x in(.0115,-.0115)] for y in np.linspace(.030,0,5)]); page(K,'tag',X); page(K,'tag',X-Z_*.0004,flip=True); K.box(e+[0,.001,.0008],(.005,.0025,.0010),None,.0003,I.steel); fin(c,'tea',K,60)
def m_glass(c):
    K=MK(203); lathe(K,[(0,0),(0,.0262),(.002,.0280),(.060,.0310),(.1055,.0335),(.1070,.0327),(.1055,.0319),(.060,.0294),(.012,.0262),(.0085,.0230),(.0080,0)],I.glass,64,r=.0008); fin(c,'glass',K,60)
    K=MK(204); K.lathe((0,0,.0084),Z_,[(0,0),(0,.0226),(.004,.0259),(.0516,.0291),(.0700,.0299),(.0692,.0285),(.0692,0)],64,I.glass,r=.0004); fin(c,'water',K,60)
    K=MK(233); K.push(rt(Z_,40)@rt(X_,63),(.002,.001,.062))                              # half a slice of lemon in the water
    for z,s in((.0016,1),(-.0016,-1)):
        t=np.linspace(0,np.pi,25); ring_=lambda q,e=0.:np.stack([q*np.cos(t),q*np.sin(t)-.007,np.full(25,z+e*s)],1); K.grid(np.stack([ring_(.0205),ring_(.0192)]),m=I.yellow,flip=s>0); K.grid(np.stack([ring_(.0192),ring_(.0178)]),m=I.sugar,flip=s>0)
        for j in range(4): a=np.linspace(j*np.pi/4+.045,(j+1)*np.pi/4-.045,8); K.grid(np.stack([np.stack([q*np.cos(a),q*np.sin(a)-.007+.0006,np.full(8,z+e*s)],1) for q,e in((.0178,0),(.0160,.0005),(.008,.0005),(.0022,0))]),m=I.yellow,flip=s>0,a=.9)
        K.grid(np.stack([ring_(.0178,-.0001),ring_(.0001,-.0001)]),m=I.sugar,flip=s>0)
    t=np.linspace(0,np.pi,25); K.grid(np.stack([np.stack([.0205*np.cos(t),.0205*np.sin(t)-.007,np.full(25,z)],1) for z in(.0016,-.0016)]),m=I.yellow); K.box((0,-.007,0),(.040,.0004,.0031),None,.0001,I.yellow); K.pop(); fin(c,'lemon',K,60)
def m_sugar(c):
    K=MK(205); lathe(K,[(0,0),(0,.030),(.004,.034),(.070,.034),(.084,.0285),(.096,.0275),(.096,.0255),(.084,.0262),(.069,.0315),(.007,.0315),(.006,0)],I.glass,64); lathe(K,[(.0068,0),(.0068,.0309),(.050,.0309),(.054,.024),(.058,.010),(.0585,0)],I.sugar,48,r=.002); lathe(K,[(.083,.0292),(.100,.0292),(.108,.027),(.118,.017),(.120,.006),(.142,.0052),(.1425,.0040),(.120,.004)],I.steel,48,r=.0015); lathe(K,[(.0835,.0296),(.0850,.0302),(.0865,.0296)],I.steel,48); fin(c,'sugar',K,60)
def m_vase(c,i,kinds):
    K=MK(206+i); g=K.g
    if i==0: lathe(K,[(0,0),(0,.024),(.004,.027),(.028,.033),(.052,.027),(.074,.0135),(.088,.0125),(.098,.0165),(.0995,.0150),(.0975,.0135),(.087,.0100),(.070,.0105),(.050,.024),(.050,0)],I.china,56,r=.003)
    else: lathe(K,[(0,0),(0,.0215),(.003,.0235),(.085,.0255),(.0865,.0247),(.085,.0238),(.012,.0218),(.009,.018),(.0085,0)],I.glass,56); K.lathe((0,0,.0088),Z_,[(0,0),(0,.0175),(.0035,.0215),(.044,.0225),(.0432,.0210),(.0432,0)],48,I.glass,r=.0004)
    z0=.090 if i==0 else .082; rn=.0085 if i==0 else .019
    for j,k in enumerate(kinds): a=j*2.4+g.normal(0,.2); l=g.uniform(.055,.105); o=np.array([math.cos(a),math.sin(a),0]); p0=-o*rn*.5+[0,0,.03 if i else .055]; p1=o*rn*.8+[0,0,z0]; p2=o*(rn+.2*l+g.uniform(0,.014))+[0,0,z0+l*.8]; p3=p2+o*.008+[0,0,.012]; S=spl([p0,p1,(p1+p2)/2+o*.002,p2,p3],20); K.tube(S,.0011,6,I.stem); flower(K,p3+unit(S[-1]-S[-2])*.006,unit(S[-1]-S[-2])*.7+Z_*.6+o*.25,k,g.uniform(.95,1.25)); [leafy(K,S[q],unit(np.r_[g.normal(0,1,2),.0]+o)*.9+Z_*.7,g.uniform(.020,.034),g.uniform(.006,.010)) for q in(9,12,15)]
    for j in range(7): a=g.uniform(0,6.28); o=np.array([math.cos(a),math.sin(a),0]); leafy(K,o*rn*.7+[0,0,z0-.004],o+Z_*g.uniform(.5,1.5),g.uniform(.03,.055),g.uniform(.008,.013))
    fin(c,'vase',K,60)
def m_menu(c):
    K=MK(212); K.box((0,0,.013),(.092,.036,.026),None,.003,I.dark_wood,seg=2); X=lambda y,b:np.array([[(x,y+b*(1-(x/.07)**2)-.10*(z-.02)**1.5,z) for x in np.linspace(-.066,.066,9)] for z in np.linspace(.020,.206,9)]); F=X(-.0005,-.003); page(K,'card',F); page(K,'card',F[:,::-1]+[0,.0007,0]); fin(c,'menu',K,60)
def m_ash(c):
    K=MK(213); lathe(K,[(0,0),(0,.044),(.004,.048),(.022,.052),(.0245,.050),(.0245,.0465),(.010,.0415),(.006,.036),(.0055,0)],I.china,64,r=.002); [K.push(rt(Z_,a),(0,0,0)) and (K.tube([(.044,0,.0262),(.0535,0,.0262)],.0045,10,I.china,ends='round'),K.pop()) for a in(10,18,130,138,250,258)]; g=K.g; [ball(K,(g.normal(0,.013),g.normal(0,.013),.0068),(.003*g.uniform(.4,1.3),.002,.0010),6,I.ashes) for _ in range(16)]; K.tube(spl([(.012,.008,.0085),(.022,.012,.009),(.027,.016,.0095)],6),.0036,10,I.sugar,ends='flat'); fin(c,'ashtray',K,60)
def m_number(c,n):
    K=MK(214+n); lathe(K,[(0,0),(0,.0185),(.003,.020),(.0055,.0175),(.0075,.005),(.030,.0032),(.031,0)],I.brass,40,r=.0008); R=rt(X_,90-8); K.push(R@np.eye(3),(0,0,.0475)); K.lathe((0,0,-.0009),Z_,[(0,0),(0,.0215),(.0018,.0215),(.0018,0)],56,I.brass,.0005); a=np.linspace(0,2*np.pi,49)[:-1]; [K.tube(np.stack([.0196*np.cos(a),.0196*np.sin(a),np.full(48,s*.0009)],1),.0006,6,I.brass,close=True) for s in(1,-1)]; v,f,w=text2d(str(n),.019); v=v-[w/2,.0095]
    for s in(1,-1): q=v*[s,1]; K.add(np.c_[q,np.full(len(q),s*.00105)],f if s>0 else f[:,::-1],(0,0,s),None,I.black,.5)
    K.pop(); fin(c,'number',K,50)
def m_news(c):
    """the valley's paper, folded once and once again, a little puffed"""
    K=MK(222); W,H=.27,.37; g=K.g; n=22; x=np.linspace(-W/2,W/2,n); y=np.linspace(-H/2,H/2,28); X,Y=np.meshgrid(x,y); base=.0026*np.sin(X*17+1.2)*np.sin(Y*11)+.0030*np.sin(Y*7+.5); lift=.011*np.clip((X-.05)/.085,0,1)**2*np.clip((Y+.02)/.20,0,1); L=9
    for i in range(L): z=.0008+(i+1)*.0011+base*np.clip(i/4,0,1)*.6+.0022*(i/L)*np.exp(-((X+W/2)/.03)**2)+(lift*(i/(L-1))**2); jx=g.normal(0,.0010); Q=np.stack([X+jx+.0008*i*0,Y+g.normal(0,.0012),z],-1); page(K,'news' if i==L-1 else 'back',Q); page(K,'back',Q[:,::-1]*[1,1,1]-[0,0,.0004]) if i in(0,L-1) else None
    for k in range(L//2): t=np.linspace(-np.pi/2,np.pi/2,6); z0=.0022+k*.0022; F=np.array([[(-W/2-.0022*math.cos(q)*(1+k*.2)*.8+.0004,yy,z0+.0012*math.sin(q)+.0013*k/4) for q in t] for yy in y]); K.grid(F,np.stack(np.meshgrid(np.linspace(.0,.004,6)+.72,np.linspace(.2,.5,28)),-1),I.print,flip=True)
    fin(c,'newspaper',K,60)
def m_basket(c):
    """braided basket with a checked napkin and croissants"""
    K=MK(223); g=K.g; a_,b_=.125,.088; S=lambda t,u:np.stack([(a_*(.74+.26*u**.7))*np.cos(t),(b_*(.74+.26*u**.7))*np.sin(t),.004+.062*u+.008*np.cos(2*t)*u],-1); ns=30
    for i in range(ns): t=i*2*np.pi/ns; P=np.array([S(t,u) for u in np.linspace(0,1.0,9)]); K.tube(P,.0017,8,I.wicker)
    t=np.linspace(0,2*np.pi,ns*6+1)[:-1]
    for r in range(13): u=.02+r*.075; P=S(t,np.full(len(t),u)); o=unit(np.stack([np.cos(t)/a_,np.sin(t)/b_,0*t],1)); K.tube(P+o*(.0030*np.cos(t*ns/2*1.+(r%2)*np.pi))[:,None],.0024*g.uniform(.9,1.1),6,I.wicker,close=True)
    for q in range(3): P=S(t,np.full(len(t),1.03)); o=unit(np.stack([np.cos(t)/a_,np.sin(t)/b_,0*t],1)); f=t*24+q*2*np.pi/3; K.tube(P+o*(.0040*np.cos(f))[:,None]+Z_*(.0034*np.sin(f))[:,None],.0027,8,I.wicker,close=True)
    K.lathe((0,0,.003),Z_,[(0,0),(0,.066),(.003,.066),(.003,0)],48,I.wicker)
    for sg in(-1,1): u=np.linspace(0,1,24); [K.tube(np.stack([sg*(a_+.004+.022*np.sin(u*np.pi))+0*u,(-.034+.068*u)+.0022*np.cos(u*40+q*2.1),.066+.030*np.sin(u*np.pi)+.0022*np.sin(u*40+q*2.1)],1),.0023,8,I.wicker) for q in range(3)]
    fin(c,'basket',K,70)
    K=MK(224); n=61; u=np.linspace(-1,1,n); U,V=np.meshgrid(u,u); X=U*.150*np.cos(.2)-V*.150*np.sin(.2); Y=U*.150*np.sin(.2)+V*.150*np.cos(.2); k=np.hypot(X/(a_*.96),Y/(b_*.96)); in_=.016+.050*np.clip(k,0,1)**3; out=np.clip(k-1.03,0,None); zz=np.where(k<1.03,in_,.0745-.62*out*a_*np.clip(out*5,0,1)); th=np.arctan2(Y/b_,X/a_); zz=np.where((k>.93)&(k<1.12),np.maximum(zz,.0745-((k-1.03)/.1)**2*.006),zz); rip=.004*np.sin(th*11+1)*np.clip(k-.3,0,1); sc=np.where(k>1.06,1.06/np.maximum(k,1e-6)*(1+.16*np.clip(k-1.06,0,1)),1.); Q=np.stack([X*sc*(1+rip*3),Y*sc*(1+rip*3),zz+rip*.7*(k<1.0)],-1); N=normals(Q); N=N if N[30,30,2]>0 else -N; K.grid(Q,np.stack([U,V],-1)*.15+.2,I.check,n=N.reshape(-1,3),flip=not looks(Q,N)); fin(c,'napkin',K,120)
    for p,t_ in(((-.050,.006,.030),20),((.042,-.018,.031),-50),((.012,.030,.052),75)): scan(c,'croissant',p,turn=t_,size=float(os.environ.get('CROI','1')))
def m_crumbs(c):
    K=MK(225); g=K.g
    for _ in range(46): r=abs(g.normal(0,.045)); a=g.uniform(0,6.28); s=g.uniform(.0006,.0022); ball(K,(r*math.cos(a),r*math.sin(a),s*.4),(s,s*g.uniform(.5,1),s*.5),6,I.crumb)
    fin(c,'crumbs',K)
def m_case(c):
    """case for glasses, closed"""
    K=MK(226); n=25; t=np.linspace(-1,1,33); h=[]; a=np.linspace(0,2*np.pi,n)
    for u in t: k=max(1-abs(u)**5,0)**.42; h.append(np.stack([np.full(n,u*.079),.031*k*np.sign(np.cos(a))*np.abs(np.cos(a))**.75,.0165+.0162*k*np.sign(np.sin(a))*np.abs(np.sin(a))**.80],1))
    h=np.array(h); K.grid(h,m=I.case,flip=not looks(h,h-[0,0,.0165])); e=[np.array([u*.0792,s*(.0315*max(1-abs(u)**5,0)**.42+.0004),.0165]) for s,q in((1,t),(-1,t[::-1])) for u in q[:-1]]; K.tube(np.array(e),.0011,6,I.case,close=True,c=.9); [K.lathe((x,.0300,.0165),X_,[(0,0),(0,.0024),(.012,.0024),(.012,0)],12,I.brass) for x in(-.045,.033)]; K.box((0,-.0312,.0165),(.012,.0025,.009),None,.001,I.brass); fin(c,'case',K,60)
def m_napkins(c):
    """folded napkins and forks and knives in a wooden box"""
    K=MK(227); [K.box(p,s,None,.002,I.ash) for p,s in(((0,0,.006),(.26,.19,.008)),((0,-.091,.040),(.26,.008,.076)),((0,.091,.040),(.26,.008,.076)),((-.126,0,.040),(.008,.174,.076)),((.126,0,.040),(.008,.174,.076)),((.022,0,.038),(.006,.174,.068)))]; g=K.g
    for i in range(13): K.push(rt(X_,90)@rt(Z_,g.normal(0,1.2)),(-.052,-.066+i*.0100,.056)); K.box((0,0,0),(.120,.088,.0080),None,.0030,I.linen if i%4 else I.check); K.pop()
    for i in range(9): x,y=.045+.030*(i%3),-.055+.05*(i//3); K.push(rt(X_,g.normal(0,5))@rt(Y_,g.normal(0,5)),(x,y,.012)); z=np.linspace(0,1,14); K.sweep(oval(1.,.30,12),np.stack([0*z,0*z,.075+.075*z],1),up=Y_,m=I.steel,size=np.interp(z,[0,.5,.95,1],[.007,.010,.016,.010])); K.pop()
    fin(c,'box',K,50)
def m_tray(c,full):
    K=MK(228+full); R=.17; lathe(K,[(.0015,0),(.0015,R-.006),(.004,R),(.020,R+.006),(.0215,R+.0045),(.0055,R-.0035),(.0030,R-.008),(.0030,0)],I.steel,96,r=.0012); g=K.g
    if full:
        for j in range(5): a=j*2*np.pi/5; [K.push(None,(.092*math.cos(a),.092*math.sin(a),.0032+q*.0085)) and (saucer(K,0,32),K.pop()) for q in range(4 if j<3 else 0)]
        for x,y in((-.055,.0),(.0,.012),(-.02,-.06)): K.push(rt(X_,180),(x,y,.066)); lathe(K,CUP,I.china,36,r=.0012); K.pop()
    fin(c,'tray',K,60)
def m_jug(c):
    K=MK(231); lathe(K,[(0,0),(0,.046),(.004,.050),(.060,.060),(.110,.052),(.150,.040),(.175,.043),(.177,.041),(.150,.0372),(.110,.049),(.060,.057),(.008,.047),(.007,0)],I.ivory,64,r=.004); K.tube(spl([(0,-.040,.158),(0,-.075,.160),(0,-.092,.115),(0,-.080,.068),(0,-.058,.052)],22),.0056,12,I.ivory); ball(K,(0,.044,.170),(.013,.014,.007),14,I.ivory); fin(c,'jug',K,60)
def m_bag(c):
    """Nelly's handbag of brown leather, standing"""
    K=MK(232); W,D,H=.255,.095,.185; n=48; a=np.linspace(0,2*np.pi,n+1); X=[]
    for u in np.linspace(0,1,18): k=1-.10*u; d=D/2*(1.05-.42*u**1.5)*(1+.05*math.sin(u*5)); w=W/2*(1.02-.07*u); X.append(np.stack([w*np.sign(np.cos(a))*np.abs(np.cos(a))**.42,d*np.sign(np.sin(a))*np.abs(np.sin(a))**.55+.004*math.sin(u*3.1)*np.sin(3*a),np.full(n+1,.006+H*u)-.012*u*np.cos(a)**2*0-.010*u**3*(1-np.abs(np.cos(a)))],1))
    X=np.array(X); X[0]*=[.97,.92,1]; K.grid(X,m=I.leather,flip=not looks(X,X*[1,1,0])); K.grid(np.stack([X[0],X[0]*[.01,.01,1]]),m=I.leather); K.grid(np.stack([X[-1]*[.98,.90,1],X[-1]*[.9,.05,1]-[0,0,.012]]),m=I.leather)
    F=[]                                                                                 # the flap over the front
    for x in np.linspace(-1,1,25): e=.095+.018*math.cos(x*1.45); F.append(spl([(x*.116,.036,H+.0035),(x*.121,.0,H+.0075),(x*.123,-.030,H+.002),(x*.124,-.0405,H-.025),(x*.121*(1-.02),-.0500,H-e)],22))
    F=np.array(F).transpose(1,0,2); N=normals(F); N=N if (N*[0,-1,1]).sum()>0 else -N; K.grid(F+N*.0011,m=I.leather,a=.62,c=.55,flip=not looks(F,N)); K.grid(F-N*.0011,m=I.leather,a=.4,flip=looks(F,N)); e=np.concatenate([F[:,0],F[-1,1:],F[-2::-1,-1]]); K.tube(e,.0016,6,I.leather,c=.9); en=np.concatenate([N[:,0],N[-1,1:],N[-2::-1,-1]]); stitches(K,e*[.965,1,1]+en*.0016+[0,.0,.004],en,I.thread,.006,.0038,.0008,.0004)
    p=F[-1,12]; K.box(p+[0,-.003,.012],(.030,.005,.022),None,.002,I.brass); K.cyl(p+[0,-.0055,.012],p+[0,-.0095,.012],.0055,16,m=I.brass)
    for s in(-1,1): K.tube(np.c_[np.full(24,s*.118)+0*np.arange(24),.013*np.cos(np.linspace(0,2*np.pi,25)[:-1]),H-.004+.013*np.sin(np.linspace(0,2*np.pi,25)[:-1])],.0018,8,I.brass,close=True)
    S=spl([(-.118,0,H+.007),(-.112,.012,H+.050),(-.060,.030,H+.098),(.010,.034,H+.106),(.075,.026,H+.080),(.114,.010,H+.040),(.118,0,H+.007)],44); K.sweep(rect(.017,.0042,.0015),S,up=np.array([unit(np.cross(t,[0,1.,.15])) for t in np.gradient(S,axis=0)]),m=I.leather,a=.7); fin(c,'bag',K,60)
# ================================================================ at the wall. y: away from the wall, zero = the plaster
def solidtext(K,txt,cap,depth,m,font=None,at=(0,0,0),r=.0012):
    """letters cut out of a plate: they look to +y, x runs to the left of who stands in the wall, so it is mirrored for who reads"""
    v,f,w=text2d(txt,cap,**({'font':font} if font else {})); v=v-[w/2,0]; T=lambda q,d:np.c_[-q[:,0]+at[0],np.full(len(q),at[1]+d),q[:,1]+at[2]]; K.add(T(v,depth),f,Y_,v,m,.5,.5); u,ix=np.unique(np.round(v,5),axis=0,return_inverse=True); ix=ix.ravel(); E=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); k=ix[E]; key=k[:,0]*len(u)+k[:,1]; back=k[:,1]*len(u)+k[:,0]; e=E[~np.isin(key,back)]; e=e[ix[e[:,0]]!=ix[e[:,1]]]
    a,b=v[e[:,0]],v[e[:,1]]; t=unit(b-a); n=np.stack([t[:,1],-t[:,0]],1); n3=np.c_[-n[:,0],np.zeros(len(n)),n[:,1]]; V=np.stack([T(a,0),T(b,0),T(b,depth),T(a,depth)],1); K.add(V.reshape(-1,3),np.arange(len(e)*4).reshape(-1,4),np.repeat(n3,4,0),None,m,.5,np.tile([.4,.4,.75,.75],len(e))); return w
def m_sign(c,cap=.34):
    K=MK(240); f=FD.replace('Sans','Serif')+'Bold.ttf'; w=solidtext(K,'CAFÉ',cap,.012,I.brass,f,(0,.034,0)); v,fc,_=text2d('CAFÉ',cap,font=f); v=v[:,:2]-[w/2,0]; A,B1,C1=v[fc[:,0]],v[fc[:,1]],v[fc[:,2]]; cr=lambda p,q,o:(q[:,0]-p[:,0])*(o[1]-p[:,1])-(q[:,1]-p[:,1])*(o[0]-p[:,0])
    def inside(o): a,b_,c_=cr(A,B1,o),cr(B1,C1,o),cr(C1,A,o); return bool((((a>=0)&(b_>=0)&(c_>=0))|((a<=0)&(b_<=0)&(c_<=0))).any())
    for z in(cap*.16,cap*.80):                                                               # pins carry the letters, only where there is brass in front of them
        last=-9.
        for x in np.linspace(-w/2,w/2,150):
            if x-last>.11 and all(inside((x+dx,z+dz)) for dx,dz in((0,0),(.008,0),(-.008,0),(0,.008),(0,-.008))): K.cyl((-x,-.002,z),(-x,.0345,z),.005,10,m=I.black); last=x
    print('sign',w); fin(c,'letters',K,30)
def m_swan(c):
    """lamp on a bent arm over the sign; the glass of its bulb is a model of its own"""
    K=MK(241); K.lathe((0,0,0),Y_,[(0,0),(0,.046),(.006,.046),(.014,.030),(.018,.012),(.018,0)],40,I.iron,.002); P=spl([(0,.015,0),(0,.10,.055),(0,.24,.085),(0,.345,.035),(0,.365,-.045)],30); K.tube(P,.0085,14,I.iron); K.push(rt(X_,6),(0,.366,-.05)); lathe(K,[(.004,0),(.004,.017),(-.040,.021),(-.052,.030),(-.075,.085),(-.105,.118),(-.110,.1205),(-.1115,.1185),(-.077,.0825),(-.055,.028),(-.055,0)][::-1],I.iron,64,r=.003); K.pop(); fin(c,'arm',K,50); K=MK(242); K.push(rt(X_,6),(0,.366,-.05)); lathe(K,[(-.0785,.081),(-.056,.0285),(-.056,0)],I.enamel_in,64); K.lathe((0,0,-.056),-Z_,[(0,.013),(.022,.014)],24,I.brass); ball(K,(0,0,-.097),(.026,.026,.029),24,I.opal); K.pop(); fin(c,'bulb',K,50)
def m_lantern(c):
    """wall lantern with four panes"""
    K=MK(243); K.box((0,.006,.02),(.070,.012,.170),None,.004,I.iron); K.tube(spl([(0,.012,-.03),(0,.07,-.045),(0,.125,.0),(0,.135,.045),(0,.150,.085),(0,.175,.075),(0,.175,.052)],36),.0070,12,I.iron); ball(K,(0,.175,.045),.010,14,I.iron); y=.175; L=[]
    for z0,z1,a0,a1 in((-.250,-.050,.052,.078),):
        q=lambda a,z:[np.array([sx*a,y+sy*a,z]) for sx,sy in((1,1),(-1,1),(-1,-1),(1,-1))]; lo,hi_=q(a0,z0),q(a1,z1)
        for i in range(4): j=(i+1)%4; K.sweep(rect(.009,.009,.0015),[lo[i],hi_[i]],up=unit((lo[i]+hi_[i])/2*[1,1,0]-[0,y,0]),m=I.iron); K.sweep(rect(.010,.008,.0015),[lo[i],lo[j]],up=Z_,m=I.iron); K.sweep(rect(.012,.010,.002),[hi_[i],hi_[j]],up=Z_,m=I.iron); L.append((lo[i],lo[j],hi_[j],hi_[i]))
        K.box((0,y,z0-.004),(2*a0+.012,2*a0+.012,.006),None,.002,I.iron); K.lathe((0,y,z0-.010),-Z_,[(0,.018),(.010,.012),(.020,.006),(.026,.008),(.034,.0)],20,I.iron,.002); a=[(z1,a1+.018),(z1+.012,a1+.014),(z1+.060,.030),(z1+.066,.030),(z1+.084,.020),(z1+.095,0)]; ring_=[np.array([(sx*r_,y+sy*r_,z) for sx,sy in((1,1),(-1,1),(-1,-1),(1,-1),(1,1))]) for z,r_ in a]; K.grid(np.array(ring_),m=I.iron,c=.6); K.grid(np.array([ring_[0],ring_[0]*[0,0,1]+[0,y,0]]),m=I.iron,flip=True)
        K.lathe((0,y,z0),Z_,[(0,.022),(.004,.022),(.006,.011),(.055,.010),(.055,0)],24,I.ivory,.002)
    fin(c,'iron',K,38); K=MK(244)
    for a,b,d,e in L: m=(a+b+d+e)/4; n=unit((m-[0,y,m[2]])*[1,1,0]); [K.add([p-n*s for p in(a,b,d,e)],[[0,1,2,3]] if s==0 else [[3,2,1,0]],n if s==0 else -n,None,I.pane) for s in(0,.003)]
    fin(c,'panes',K); K=MK(245); ball(K,(0,y,-.165),(.021,.021,.032),24,I.opal); fin(c,'bulb',K)
def m_menubox(c):
    K=MK(246); W,H=.34,.47; [K.box(p,s,None,.0035,I.dark_wood,seg=2) for p,s in(((0,.022,H/2-.018),(W,.044,.036)),((0,.022,-H/2+.018),(W,.044,.036)),((-W/2+.018,.0215,0),(.036,.043,H-.072)),((W/2-.018,.0215,0),(.036,.043,H-.072)))]; K.box((0,.006,0),(W-.06,.010,H-.06),None,.001,I.tape); K.box((0,.036,H/2+.007),(W+.05,.082,.012),rt(X_,-7),.003,I.dark_wood,seg=2); K.box((0,.036,H/2+.0145),(W+.054,.086,.0016),rt(X_,-7),.0006,I.grey)
    X=np.array([[(-x,.0125+.002*math.sin(z*9+1)*(x/.12),z) for x in np.linspace(-.125,.125,7)] for z in np.linspace(-.182,.182,9)]); page(K,'menu',X); [K.many([(sx*.116,.0145,sz*.174)],[Y_],ball_pin()) for sx in(-1,1) for sz in(-1,1)]; [K.lathe((W/2-.002,.045,z-.02),Z_,[(0,0),(0,.0045),(.04,.0045),(.04,0)],14,I.brass) for z in(-.14,.14)]; K.lathe((-W/2+.018,.044,0),Y_,[(0,.009),(.0015,.009),(.002,.003),(.0022,0)],20,I.brass); fin(c,'box',K); K=MK(247); [K.add([(-.137,y,-.202),(.137,y,-.202),(.137,y,.202),(-.137,y,.202)],[[3,2,1,0]] if s>0 else [[0,1,2,3]],(0,s,0),None,I.pane) for y,s in((.0325,1),(.0295,-1))]; fin(c,'pane',K)
def ball_pin(): k=MK(9); k.lathe((0,0,0),(0,0,1),[(0,.0042),(.0012,.0042),(.0030,.0025),(.0034,0)],14,I.brass,.0005); return k
def m_board(c):
    """black board on a folding stand, 1.05 m high; it is written on both sides"""
    K=MK(248); W,H=.60,1.04; al=9.
    for s in(1,-1):
        K.push(rt(Z_,0 if s>0 else 180)@rt(X_,-al),(0,0,0)); K.push(None,(0,-(-H*math.sin(math.radians(al))*0),0)); y0=.165; 
        K.pop(); K.pop(); R=(np.diag([1.,1,1]) if s>0 else np.diag([-1.,-1,1]))@rt(X_,al); base=np.array([0,-s*.0,0]); O=np.array([0,s*(H*math.sin(math.radians(al))+.014),0]); K.push(R,O); f=lambda x0,z0,x1,z1:K.box(((x0+x1)/2,0,(z0+z1)/2),(x1-x0,.024,z1-z0),None,.0035,I.honey2,seg=2); f(-W/2,0,-W/2+.050,H); f(W/2-.050,0,W/2,H); f(-W/2+.050,H-.055,W/2-.050,H-.004); f(-W/2+.050,.13,W/2-.050,.185); K.box((0,-.002,(.185+H-.055)/2),(W-.09,.010,H-.23),None,.001,I.black); w,h=(W-.10)/2,(H-.055-.185); X=np.array([[(-x,.0045,z) for x in np.linspace(-w,w,5)] for z in np.linspace(.185,.185+h,7)]); page(K,'',X,mat='board',box_=(.01,.04,.99,.985)); K.box((0,.030,.180),(W-.12,.040,.010),None,.0025,I.honey2)
        if s>0: [K.tube([(x,.032,.1895),(x+.045,.036,.1895)],.0045,10,I.chalk,ends='flat') for x in(-.10,.08)]; K.box((.17,.030,.197),(.085,.032,.022),None,.004,I.cushion)
        for x in(-W/2+.025,W/2-.025): K.lathe((x,0,-.004),Z_,[(0,0),(0,.012),(.006,.014),(.006,0)],16,I.rubber)
        K.pop()
    for x in(-.2,.2): K.box((x,0,H*math.cos(math.radians(al))-.004),(.050,.046,.003),None,.001,I.brass); K.cyl((x-.026,0,H*math.cos(math.radians(al))+.001),(x+.026,0,H*math.cos(math.radians(al))+.001),.0042,12,m=I.brass)
    yb=(H-.33)*math.sin(math.radians(al)); [K.tube(np.stack([np.full(24,x),np.linspace(-yb,yb,24),.33+.0-.045*(1-(np.linspace(-1,1,24))**2)],1),.0016,6,I.steel) for x in(-W/2+.056,W/2-.056)]; fin(c,'board',K,45)
def m_mat(c):
    K=MK(249); W,D=.74,.46; g=K.g; n=46; u=np.linspace(-W/2,W/2,75); v=np.linspace(-D/2,D/2,47); X,Y=np.meshgrid(u,v); e=np.minimum(W/2-np.abs(X),D/2-np.abs(Y)); Z=np.where(e<.0005,.001,.016+g.normal(0,.0012,X.shape)-.004*np.exp(-((X/.22)**2+(Y/.13)**2))); K.grid(np.stack([X,Y,Z],-1),np.stack([X,Y],-1),I.coir,.5,.5); 
    N=9000; p=np.stack([g.uniform(-W/2,W/2,N),g.uniform(-D/2,D/2,N)],1); a=g.uniform(0,6.28,N); h=g.uniform(.004,.0095,N); d=np.stack([np.cos(a),np.sin(a)],1); B0=np.c_[p-d*.0011,np.full(N,.0135)]; B1=np.c_[p+d*.0011,np.full(N,.0135)]; T0=np.c_[p+g.normal(0,.0035,(N,2)),.0145+h]; V=np.stack([B0,B1,T0],1).reshape(-1,3); q=np.arange(N)[:,None]*3+np.array([[0,1,2,2]]); K.add(V,q,None,None,I.coir,np.repeat(g.random(N),3),.55); K.add(V,q[:,[1,0,2,2]],None,None,I.coir,np.repeat(g.random(N),3),.55); fin(c,'mat',K,180)
def m_side(c):
    """small serving table on two wheels: frame of ivory steel tube, two shelves of ash"""
    K=MK(250); W,D=.36,.225; r=.0095
    for s in(-1,1): P=bend([(s*W,-D,.03),(s*W,-D,.86),(s*W,D,.86),(s*W,D,.03)],.055,8); K.tube(P,r,16,I.ivory)
    for z in(.30,.775):
        for y in(-D,D): K.cyl((-W,y,z),(W,y,z),.0070,14,m=I.ivory)
        for j in range(5): K.box((0,-D+.045+j*.090,z+.0165),(2*W-.024,.084,.016),None,.003,I.ash,seg=2)
        for y in(-D-.0,D+.0): K.cyl((-W,y,z+.062),(W,y,z+.062),.0045,12,m=I.ivory)
    for s in(-1,1): K.lathe((s*W,-D,.0),Z_,[(0,0),(0,.013),(.022,.014),(.034,.0105),(.034,0)],20,I.rubber,.002) ; K.lathe((s*(W+.012),D,.052),(s,0,0),[(0,0),(0,.030),(.004,.044),(.004,.051),(.010,.053),(.016,.051),(.016,.044),(.020,.030),(.022,.010),(.022,0)],48,I.rubber,.0015); K.lathe((s*(W+.012),D,.052),(s,0,0),[(.0215,0),(.0215,.024),(.0235,.022),(.0245,0)],32,I.steel); K.cyl((s*W,D,.052),(s*(W+.013),D,.052),.0045,12,m=I.steel)
    fin(c,'trolley',K,45)
def geranium(K,x0,y0,z0,rx,ry,h,nl,nf):
    """a bush of geraniums: round lobed leaves on their stalks, balls of small flowers"""
    g=K.g; k=17; a=np.linspace(-2.75,2.75,k); lob=1+.10*np.cos(a*4.6)
    for i in range(nl):
        t=g.uniform(0,6.28); e=math.asin(g.uniform(-.12,1.)); q=g.uniform(.62,1.04); d=np.array([math.cos(t)*math.cos(e),math.sin(t)*math.cos(e),math.sin(e)]); p=np.array([x0,y0,z0])+d*[rx*q,ry*q,h*q]; n=unit(d*.6+Z_*.55+g.normal(0,.28,3)); o=unit(np.cross(n,np.cross(d+g.normal(0,.3,3),n))); s=np.cross(n,o); R=g.uniform(.020,.041); rr=np.array([.28,.66,1.])[:,None]*lob*R; X=p+o*(rr*np.cos(a))[...,None]+s*(rr*np.sin(a))[...,None]+n*(R*(.16*(rr/R)**2+.07*np.cos(a*4.6)*(rr/R)))[...,None]; X=np.concatenate([np.broadcast_to(p,(1,k,3)),X]); al=float(np.clip(.30+.45*q*max(math.sin(e),0)+g.normal(0,.12),0,1)); K.grid(X,m=I.leaf,a=al,c=.5,flip=True); K.tube([p,p-d*[rx,ry,h]*.35*q-[0,0,.02]],.0013,5,I.stem) if i%3==0 else None
    for i in range(nf):
        t=g.uniform(0,6.28); e=math.asin(g.uniform(.10,1.)); d=np.array([math.cos(t)*math.cos(e),math.sin(t)*math.cos(e),math.sin(e)]); c=np.array([x0,y0,z0])+d*[rx*1.08,ry*1.08,h*1.10]+[0,0,.03]; K.tube(spl([np.array([x0,y0,z0])+d*[rx*.5,ry*.5,h*.5],c-d*.03-[0,0,.012],c],8),.0017,6,I.stem); m=I.petal if K.pink==0 else I.pink; f=int(g.integers(14,24))
        for j in range(f):
            q=unit(g.normal(0,1,3)+d*.5+Z_*.5); p=c+q*g.uniform(.022,.031); u=unit(np.cross(q,g.normal(0,1,3))); w=np.cross(q,u); al=float(np.clip(g.normal(.5,.2),0,1))
            for b in range(5): t_=b*1.2566; o=u*math.cos(t_)+w*math.sin(t_); s=np.cross(q,o); l=.0115*g.uniform(.85,1.1); K.add([p,p+o*l*.55+s*l*.36+q*.0012,p+o*l+s*l*.24+q*.0008,p+o*l-s*l*.24+q*.0004,p+o*l*.55-s*l*.36+q*.0012],[[0,2,1,1],[0,3,2,2],[0,4,3,3]],None,None,m,al)
def m_planter(c,i):
    """a long planter of larch boards on feet, .86 m, with geraniums; one of them holds the post for the string of lamps"""
    K=MK(260+i); K.pink=i; W,D,H=.86,.36,.40; wd=I.grey_wood if i else I.honey2; g=K.g
    for j in range(4):
        z=.055+.0875*j+.0415; [K.box((0,s*(D/2-.011),z),(W-.046,.022,.0835),None,.003,wd,seg=2) for s in(-1,1)]; [K.box((s*(W/2-.034),0,z),(.022,D-.046,.0835),None,.003,wd,seg=2) for s in(-1,1)]
    for sx in(-1,1):
        for sy in(-1,1): K.box((sx*(W/2-.0225),sy*(D/2-.0225),.203),(.045,.045,.406),None,.004,wd,seg=2); [K.many([(sx*(W/2-.022),sy*D/2,.055+.0875*j+.0415)],[(0,sy,0)],screw(.0040,I.grey)) for j in range(4)]
    [K.box((0,s*(D/2-.017),.418),(W+.03,.062,.022),None,.004,wd,seg=2) for s in(-1,1)]; [K.box((s*(W/2-.016),0,.4175),(.062,D-.10,.021),None,.004,wd,seg=2) for s in(-1,1)]; u=np.linspace(-W/2+.045,W/2-.045,30); v=np.linspace(-D/2+.03,D/2-.03,14); X,Y=np.meshgrid(u,v); K.grid(np.stack([X,Y,.375+g.normal(0,.004,X.shape)+.02*np.cos(X*5)],-1),m=I.bark); fin(c,'box',K); K=MK(262+i); K.pink=i
    for x in((-.27,.0,.27) if i==0 else (-.29,-.03,.25)): geranium(K,x+g.normal(0,.02),g.normal(0,.015),.37,g.uniform(.17,.21),g.uniform(.17,.20),g.uniform(.22,.30),150,int(g.integers(9,14)))
    fin(c,'plants',K,180)
def m_post(c):
    K=MK(270); lathe(K,[(.08,0),(.08,.0285),(3.985,.024),(3.987,0)],I.iron,28,r=.001); lathe(K,[(3.983,.026),(3.989,.032),(3.997,.032),(4.005,.017),(4.021,.024),(4.037,.019),(4.047,0)],I.iron,28,r=.003); [K.lathe((0,0,z),Z_,[(0,.032),(.030,.032),(.030,.022),(0,.022)],28,I.iron,.002) for z in(.42,3.885)]; a=np.linspace(0,2*np.pi,25)[:-1]; K.tube(np.stack([0*a,.044+.013*np.cos(a),3.90+.013*np.sin(a)],1),.0028,8,I.steel,close=True); K.tube(np.stack([0*a,-.044+.013*np.cos(a),3.90+.013*np.sin(a)],1),.0028,8,I.steel,close=True); fin(c,'post',K)
def m_hook(c): K=MK(271); K.box((0,.003,0),(.040,.006,.075),None,.002,I.black); K.tube(bend([(0,.004,0),(0,.070,0),(0,.082,.020)],.012,6),.0045,12,I.black); [K.many([(0,.006,z)],[Y_],screw(.0045,I.steel)) for z in(-.026,.026)]; fin(c,'hook',K)
def strings(c,spans,step=.62):
    """spans: (from, to, sag) in the axes of the model. Cable with sockets and small bulbs"""
    K=MK(272); L=MK(273); g=K.g
    for a,b,s in spans:
        a,b=np.asarray(a,float),np.asarray(b,float); t=np.linspace(0,1,90); P=a+(b-a)*t[:,None]; P[:,2]-=4*s*t*(1-t); K.tube(P,.0030,8,I.rubber); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; o=unit((b-a)*[1,1,0]); w=np.cross(Z_,o); K.tube(P+w*(.0028*np.sin(d*55))[:,None]+Z_*(.0028*np.cos(d*55)+.004)[:,None],.0011,5,I.grey)
        for q in np.arange(.45,d[-1]-.3,step): p=np.array([np.interp(q,d,P[:,i]) for i in range(3)]); R=rt(o,g.normal(0,5))@rt(w,g.normal(0,4)); K.push(R,p); K.lathe((0,0,.006),-Z_,[(0,0),(0,.0070),(.006,.0125),(.034,.0135),(.040,.0125),(.040,0)],14,I.rubber,.0015); K.pop(); L.push(R,p); L.lathe((0,0,-.033),-Z_,[(0,.0105),(.008,.0125),(.022,.0205),(.034,.0215),(.046,.0165),(.0525,.007),(.0535,0)],16,I.bulb,.006); L.pop()
    fin(c,'cable',K); fin(c,'bulbs',L,120)
