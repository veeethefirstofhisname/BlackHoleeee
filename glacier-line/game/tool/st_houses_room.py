"""Ruedi's living room and the hall in front of it: panelling of old pine, stove of green tiles, chest with the drawer under the window, clock, signal lamps, railway photographs"""
from st_houses_kit import *
IS=lambda:Fr((0,SY0,0),(0,1,0)); IN=lambda:Fr((0,SY1,0),(0,-1,0)); IW=lambda:Fr((SX0,0,0),(1,0,0)); IE=lambda:Fr((SX1,0,0),(-1,0,0))        # walls seen from the room; u = x, -x, -y, y
R4=lambda a,b,c,d:np.array([(a,c),(b,c),(b,d),(a,d)],float)
def panelling(K,f,u0,u1,z0,z1,holes=(),pitch=.62,m='wallp',dado=.86,plain=False):
    """walls of frames and raised panels from the floor to the ceiling, cut out around doors and windows. holes: (u0,u1,z0,z1)"""
    ed=sorted({u0,u1,*[q for h in holes for q in h[:2]]}); us=[]
    for a,b in zip(ed[:-1],ed[1:]): n=max(int(round((b-a)/pitch)),1); us+=list(np.linspace(a,b,n+1)[:-1])
    us.append(u1); g=house.g; sheet(K,f,R4(u0,u1,z0,z1),[R4(*h) for h in holes],m,o=-.016,h=.8); sw=.078
    for u in us: 
        hh=[h for h in holes if h[0]+.01<u<h[1]-.01]; bx(K,f,(min(max(u,u0+sw/2),u1-sw/2),-.002,(z0+z1)/2),(sw,.028,z1-z0),.004,m) if not hh else None
    for a,b in zip(us[:-1],us[1:]):
        h=[h for h in holes if h[0]<(a+b)/2<h[1]]; L=[(z0,h[0][2]),(h[0][3],z1)] if h else [(z0,z0+dado),(z0+dado,z1)]
        for k,(p,q) in enumerate(L):
            if q-p<.10: 
                if q-p>.005: bx(K,f,((a+b)/2,-.003,(p+q)/2),(b-a-.002,.026,q-p),.003,m)
                continue
            lo=.150 if abs(p-z0)<1e-6 else .045; hi_=.110 if abs(q-z1)<1e-6 else .045
            for zc,w in((p+lo/2,lo),(q-hi_/2,hi_)): bx(K,f,((a+b)/2,-.004,zc),(b-a-sw+.004,.024,w),.004,m)
            r=R4(a+sw/2,b-sw/2,p+lo,q-hi_)
            if r[2,1]-r[0,1]>.12 and r[1,0]-r[0,0]>.10: fielded(K,f,grow(r,.004),-.013,-.001,min(.045,(r[2,1]-r[0,1])*.22),m)
    mold(K,f,[(u0,z0),(u1,z0)],[(.0,.010),(.006,.024),(.050,.026),(.062,.018),(.066,.008),(.0,.008)],m,closed=False); mold(K,f,[(u1,z1),(u0,z1)],[(.0,.0),(.0,.052),(.010,.052),(.030,.030),(.052,.012),(.060,.0)],m,closed=False)
    if not holes or 1: 
        for a,b in zip(us[:-1],us[1:]):
            if not [h for h in holes if h[0]<(a+b)/2<h[1]]: bx(K,f,((a+b)/2,.012,z0+dado),(b-a+.002,.020,.022),.005,m)
def casing(K,f,L,w=.085,m='wallp',closed=False,o=.012): mold(K,f,L,[(.004,o),(-.0,o+.014),(-.012,o+.020),(-w+.016,o+.016),(-w,o+.022),(-w,o)],m,closed=closed)
def shell(c):
    """floor, ceiling and walls of the living room and the hall"""
    g=seed(81); K=HK(); z0,z1=RF,RC
    # ---- floor boards of the room, worn, with small gaps; dark below
    K.box(((SX0+SX1)/2,(SY0+SY1)/2,RF-.045),(SX1-SX0+.4,SY1-SY0+.4,.02),None,0,'dark'); y=SY0
    while y<SY1-.02:
        w=min(g.uniform(.145,.205),SY1-y); w=SY1-y if SY1-y-w<.06 else w; x=SX0; cut=sorted([SX0+g.uniform(1.4,3.6)])+[SX1]
        for q in cut: K.box(((x+q)/2,y+w/2,RF-.015+g.normal(0,.0006)),(q-x-.0025,w-.003,.030),rot('u',g.normal(0,.002)),.0035,'floor'); [screw(K,(xx,y+s*w,RF+.0006),(0,0,1),.0035,'dark') for xx in(x+.03,q-.03) for s in(.25,.75)]; x=q
        y+=w
    # threshold and the floor of the hall: sandstone slabs, hollowed by feet
    K.box((SX1+.05,(SDY0+SDY1)/2,RF+.004),(.17,SDY1-SDY0,.03),None,.008,'oak'); K.box(((HX0+HX1)/2,(SY0+SY1)/2-.10,RF-.05),(HX1-HX0+.4,SY1-SY0+.6,.02),None,0,'dark')
    for i,x in enumerate(np.linspace(HX0,HX1,5)[:-1]):
        for j,yy in enumerate(np.linspace(-RY+RT-.12,SY1,12)[:-1]): dx=(HX1-HX0)/4; dy=(SY1+RY-RT+.12)/11; K.box((x+dx/2,yy+dy/2,RF-.02+g.normal(0,.0008)),(dx-.006,dy-.006,.040),rot('u',g.normal(0,.002)),.005,'dress')
    K.box(((HX0+HX1)/2,(SY0+SY1)/2-.10,RF-.012),(HX1-HX0,SY1-SY0+.2,.002),None,0,'mortar')
    # ---- the ceiling: a beam, coffers of boards
    K.box(((SX0+SX1)/2,(SY0+SY1)/2,RC+.028),(SX1-SX0+.5,SY1-SY0+.5,.02),None,0,'ceil'); nx,ny=6,5; X=np.linspace(SX0,SX1,nx+1); Y=np.linspace(SY0,SY1,ny+1); fc=Fr((0,0,RC),(0,0,-1.)); fc.R=np.array([[1.,0,0],[0,0,1.],[0,-1.,0]]).T; fc.ux,fc.un=np.array([1.,0,0]),np.array([0,0,-1.]); fc.R=np.stack([[1.,0,0],[0,0,-1.],[0,1.,0]],1)
    for x in X: K.box((min(max(x,SX0+.05),SX1-.05),(SY0+SY1)/2,RC+.004),(.10,SY1-SY0,.045),None,.006,'ceil')
    for y in Y[1:-1]:
        for a,b in zip(X[:-1],X[1:]): K.box(((a+b)/2,y,RC+.004),(b-a-.10,.10,.043),None,.006,'ceil')
    for a,b in zip(X[:-1],X[1:]):
        for p,q in zip(Y[:-1],Y[1:]):
            r=R4(a+.05,b-.05,p+(.05 if p>SY0 else 0),q-(.05 if q<SY1 else 0)); I=grow(r,.05); V=np.concatenate([np.c_[r,np.full(4,RC+.020)],np.c_[I,np.full(4,RC+.008)]]); i=np.arange(4); K.add(V,np.concatenate([np.stack([i,4+i,4+(i+1)%4,(i+1)%4],1),[[4,7,6,5]]]),'ceil',tc=V[:,[1,0,2]]+[g.uniform(0,60),g.uniform(0,60),0])
    K.box(((SX0+SX1)/2,-.92,RC-.055),(SX1-SX0,.17,.15),None,.012,'ceil'); K.box(((HX0+HX1)/2,(SY0+SY1)/2-.1,RC+.02),(HX1-HX0+.1,SY1-SY0+.4,.03),None,0,'panel')
    # ---- panelling
    win=lambda q:(q-WW/2-.004,q+WW/2+.004,WZ-.005,WZ+WH+.065); LIN=[]
    f=IS(); H=[win(q) for q in STUBE['S']]; panelling(K,f,SX0,SX1,z0,z1,H); L=[(f,h) for h in H]
    f=IW(); H=[win(-q) for q in STUBE['W']]; panelling(K,f,-SY1,-SY0,z0,z1,H); L+=[(f,h) for h in H]
    panelling(K,IN(),-SX1,-SX0,z0,z1); f=IE(); d=(SDY0,SDY1,z0,z0+SDH); panelling(K,f,SY0,SY1,z0,z1,[d])
    for f_,h in L: A_=arch(WW,WZ,WH,.06)[2:]+[(h[0]+h[1])/2,0]; plate(K,f_,np.vstack([[[h[1],A_[0][1]]],A_,[[h[0],A_[-1][1]],[h[0],h[3]],[h[1],h[3]]]]),-.012,0.,'wallp',.0005)      # the corners above the arch
    for f_,h in L: casing(K,f_,[(h[0],h[2]),(h[1],h[2]),(h[1],h[3]),(h[0],h[3])],closed=True); bx(K,f_,((h[0]+h[1])/2,.035,h[2]-.012),(h[1]-h[0]+.16,.115,.026),.007,'wallp')
    casing(K,f,[(SDY1,z0),(SDY1,z0+SDH),(SDY0,z0+SDH),(SDY0,z0)],w=.095)
    # lining of the door between the rooms, and the hall side of its frame
    fo=Fr((HX0,0,0),(1,0,0)); cheek(K,Fr((SX1,0,0),(-1,0,0)),R4(SDY0,SDY1,z0,z0+SDH),0.,-.10,'wallp',skip=(0,)); casing(K,fo,[(-SDY0,z0),(-SDY0,z0+SDH),(-SDY1,z0+SDH),(-SDY1,z0)],w=.095,m='door',o=.0)
    # ---- walls of the hall: painted boards up to the elbow, plaster above
    fs=Fr((0,-RY+RT,0),(0,1,0)); fe=Fr((HX1,0,0),(-1,0,0)); fn=Fr((0,SY1,0),(0,-1,0)); dk=(-2.35,-1.53); ds=(-(1.87+.40),-(1.87-.40)); zd=z0+1.98; fd=[(RDX-RDW/2,RDX+RDW/2,RF-.10,RF+RDH+.06)]
    sheet(K,fo,R4(-SY1,RY-RT,z0-.03,z1+.02),[R4(-SDY1,-SDY0,z0-.0,z0+SDH)],'panel',h=.7); sheet(K,fe,R4(-RY+RT,SY1,z0-.03,z1+.02),[R4(*dk,z0,zd)],'panel',h=.7); sheet(K,fn,R4(-HX1,-HX0,z0-.03,z1+.02),[R4(*ds,z0,zd)],'panel',h=.7); sheet(K,fs,R4(HX0,HX1,z0-.13,z1+.02),[np.array(arch(RDW,RF-.10,RDH+.10,.06))+[RDX,0]],'panel',h=.7)
    def wains(f,a,b,h=1.12):
        n=max(int(round((b-a)/.095)),1); w=(b-a)/n
        for i in range(n): bx(K,f,(a+(i+.5)*w,.007,z0+h/2+.02),(w-.002,.014,h-.02),.0035,'cream2')
        prism(K,f,[(0,z0+h),(.030,z0+h),(.036,z0+h+.012),(.030,z0+h+.026),(0,z0+h+.030)],'u',((a+b)/2,0,0),b-a,'cream2'); bx(K,f,((a+b)/2,.016,z0+.05),(b-a,.018,.10),.004,'cream2')
    for a,b in((-SY1,-SDY1-.095),(-SDY0+.095,RY-RT)): wains(fo,a,b)
    for a,b in((-RY+RT,dk[0]-.09),(dk[1]+.09,SY1)): wains(fe,a,b)
    for a,b in((-HX1,ds[0]-.09),(ds[1]+.09,-HX0)): wains(fn,a,b)
    for f_,(a,b) in((fe,dk),(fn,ds)):                                                   # closed doors: kitchen and stairs
        cheek(K,f_,R4(a,b,z0,zd),0.,-.09,'door',skip=(0,)); casing(K,f_,[(b,z0),(b,zd),(a,zd),(a,z0)],w=.09,m='door',o=.0); fl=Fr(f_.p(a+.006,-.018,z0+.008),f_.un); leaf(K,fl,b-a-.012,zd-z0-.014,.040,False,'door',.90); f2=f_.at((a+b)/2,z0); bx(K,f2,(0,-.075,.99),(b-a,.004,1.98),0,'dark')
    # ---- the door to the room stands open against the wall
    a=math.radians(3.5); ux=np.array([-math.sin(a),math.cos(a),0]); O=np.array([SX1-.075,SDY1+.012,RF+.010]); fl=Fr(O,np.cross([0,0,1.],ux)); leaf(K,fl,SDY1-SDY0-.016,SDH-.018,.040,False,'door',.90)
    fin(c,'shell',K); return c
def stove(c):
    """a stove of green tiles with a warm bench beside it, fired from the room; built when the house was built"""
    g=seed(17); K=HK(); x0,x1,y0,y1=-1.36,-.24,.12,SY1-.03; zf=RF; tw=.186
    K.box(((x0+x1)/2-.30,(y0+y1)/2-.02,zf+.055),(x1-x0+.66,y1-y0+.10,.11),None,.014,'gran')
    def tiled(a0,a1,b0,b1,z0,rows,th=.186):
        """a body of glazed tiles, each with a raised field; corner tiles go around"""
        for f,p,q in((Fr((0,b0,0),(0,-1,0)),-a1,-a0),(Fr((a0,0,0),(-1,0,0)),b0,b1),(Fr((a1,0,0),(1,0,0)),-b1,-b0)):
            n=max(int(round((q-p)/th)),1); w=(q-p)/n
            for r in range(rows):
                for i in range(n):
                    u=p+i*w; z=z0+r*th; a=g.random(); G_=.0022; L=R4(u+G_,u+w-G_,z+G_,z+th-G_); o=g.normal(0,.0008); R_=[(L,-.012,0),(L,-.002,0),(grow(L,.004),.003,0),(grow(L,.020),.0035,0),(grow(L,.028),.0105,0),(grow(L,.036),.0125,0)]; V=np.concatenate([np.c_[k[:,0],np.full(4,oo+o),k[:,1]] for k,oo,_ in R_]); m=len(R_); i_=np.arange((m-1)*4); rr,cc=divmod(i_,4); K.add(f.pts(V),np.concatenate([np.stack([rr*4+cc,rr*4+(cc+1)%4,(rr+1)*4+(cc+1)%4,(rr+1)*4+cc],1)[:,::-1],[[4*m-1,4*m-2,4*m-3,4*m-4]]]),'glaze',a)
        K.box(((a0+a1)/2,(b0+b1)/2,z0+rows*th/2),(a1-a0-.010,b1-b0-.010,rows*th),None,0,'mortar')
    def cornice(a0,a1,b0,b1,z,prof,m='glaze'):
        """a row of moulded tiles around the body"""
        P=[(a0,b1),(a0,b0),(a1,b0),(a1,b1)]; pr=np.array(prof,float); L=np.array(P,float); d=np.diff(L,axis=0); d/=np.linalg.norm(d,axis=1)[:,None]; n=np.stack([d[:,1],-d[:,0]],1)*-1; N=[n[0],n[0]+n[1],n[1]+n[2],n[2]]
        N=[np.array([-1.,0]),np.array([-1.,-1.]),np.array([1.,-1.]),np.array([1.,0])]
        for k in range(3):
            A,B_,na,nb=L[k],L[k+1],N[k],N[k+1]; l=np.linalg.norm(B_-A); m_=max(int(round(l/.186)),1)
            for i in range(m_):
                t0,t1=(i+.012)/m_,(i+1-.012)/m_; a=g.random(); V=[]
                for t in(t0,t1): p=A+(B_-A)*t; nn=na*(1-t)+nb*t; nn=np.array([nn[0] if abs(na[0])==abs(nb[0])==1 and na[0]==nb[0] else (na[0]*(1-t)+nb[0]*t),nn[1]]); V.append(np.array([[*(p+nn*o),z+h] for o,h in pr]))
                V=np.array(V); k_=len(pr); j=np.arange(k_-1); K.add(V.reshape(-1,3),np.stack([j,k_+j,k_+j+1,j+1],1),m,a)
    zb=zf+.11; tiled(x0,x1,y0,y1,zb,4); zt=zb+4*tw; cornice(x0,x1,y0,y1,zt,[(0,-.004),(.010,.0),(.022,.016),(.034,.030),(.034,.046),(.020,.058),(0,.060)]); K.box(((x0+x1)/2,(y0+y1)/2,zt+.040),(x1-x0+.03,y1-y0+.02,.040),None,.004,'glaze'); zt+=.060; ix=.075; tiled(x0+ix,x1-ix,y0+ix,y1,zt,4); z2=zt+4*tw
    cornice(x0+ix,x1-ix,y0+ix,y1,z2,[(0,-.004),(.012,.0),(.030,.022),(.052,.044),(.058,.060),(.058,.074),(.044,.080),(0,.082)]); K.box(((x0+x1)/2,(y0+y1+ix)/2,z2+.060),(x1-x0-.10,y1-y0-.06,.044),None,.004,'glaze'); K.cyl(((x0+x1)/2,y1-.24,z2+.08),((x0+x1)/2,y1-.24,RC+.03),.075,28,m='black'); K.lathe(((x0+x1)/2,y1-.24,RC-.001),(0,0,-1),[(0,.115),(.006,.115),(.010,.080),(.012,.076)],28,'black')
    # warm bench on the left, a cushion on it
    b0=x0-.60; tiled(b0,x0-.012,y0+.06,y1,zb,2); K.box(((b0+x0)/2-.012,(y0+y1)/2+.01,zb+2*tw+.024),(x0-b0+.05,y1-y0+.02,.050),None,.014,'gran')
    # fire door of cast iron with its frame, latch and air slide; tin sheet on the floor before it
    f=Fr(((x0+x1)/2+.02,y0,zb+.30),(0,-1,0)); w,h=.34,.30; mold(K,f,R4(-w/2,w/2,0,h),[(-.028,.012),(-.028,.026),(-.018,.034),(.004,.034),(.010,.026),(.010,.012)],'iron'); plate(K,f,R4(-w/2+.006,w/2-.006,.006,h-.006),.014,.028,'iron',.004); fielded(K,f,R4(-w/2+.035,w/2-.035,.035,h-.035),.028,.034,.022,'iron')
    n=14; a=np.linspace(0,2*np.pi,n+1)[:-1]
    for r_,rr in((.075,.010),(.040,.007)): K.tube(np.array([f.p(r_*math.cos(b),.036,h/2+r_*math.sin(b)) for b in np.linspace(0,2*np.pi,37)[:-1]]),rr*.6,8,m='iron',close=True)
    for b in a[::2]: K.tube(f.pts([(.040*math.cos(b),.036,h/2+.040*math.sin(b)),(.075*math.cos(b),.036,h/2+.075*math.sin(b))]),.0045,6,m='iron')
    for q in(.07,h-.07): K.cyl(f.p(w/2+.006,.034,q-.028),f.p(w/2+.006,.034,q+.028),.009,12,m='iron')
    K.tube(bend(f.pts([(-w/2+.028,.030,h/2),(-w/2+.028,.062,h/2),(-w/2-.020,.066,h/2),(-w/2-.040,.058,h/2-.004)]),.012,5),.0065,10,m='shine'); K.lathe(f.p(-w/2-.040,.058,h/2-.004),-f.ux,[(0,.006),(.006,.011),(.016,.013),(.024,.010),(.027,0)],16,'shine')
    f2=f.at(0,-.13); plate(K,f2,R4(-.13,.13,0,.075),.012,.022,'iron',.003); [bx(K,f2,(u,.024,.0375),(.012,.004,.046),.001,'dark') for u in np.linspace(-.095,.095,8)]; K.lathe(f2.p(.0,.022,.062),f.un,[(0,.006),(.012,.006),(.014,.010),(.022,.010),(.025,0)],14,'shine')
    K.box(((x0+x1)/2+.02,y0-.30,RF+.003),(.80,.52,.004),None,.0015,'tin2'); K.box(((x0+x1)/2+.02,y0-.30,RF+.0055),(.76,.48,.002),None,.0008,'tin2')
    # rail around the top where socks dry
    zr=zt+.50
    for x in(x0-.02,x1+.02): pass
    r0=[(x0+ix-.05,y1-.10,zr),(x0+ix-.05,y0+ix-.055,zr),(x1-ix+.05,y0+ix-.055,zr),(x1-ix+.05,y1-.10,zr)]; K.tube(bend(np.array(r0),.05,7),.008,12,m='shine'); [K.cyl((x,y,zr),(x+dx,y+dy,zr),.005,10,m='shine') for x,y,dx,dy in((x0+ix-.05,y1-.10,.06,0),(x1-ix+.05,y1-.10,-.06,0),(x0+ix+.10,y0+ix-.055,0,.05),(x1-ix-.10,y0+ix-.055,0,.05))]
    sock(K,x0+.36,y0+ix-.055,zr,.0,'seat'); sock(K,x0+.50,y0+ix-.055,zr,.08,'seat'); cushion(K,((b0+x0)/2-.01,.40,zb+2*tw+.050),(.44,.44),.055,'linen2',.05)
    fin(c,'stove',K); return c
def sock(K,x,y,z,t,m):
    """a knitted sock hanging over the rail"""
    n=22; s=np.linspace(0,1,n); path=[]; L_=.34
    for q in s: path.append((0,-.012+(.024 if q<.0 else 0)-.004,-q*L_))
    P=np.array(path); P[:,1]+=-.012*np.sin(s*3); P[-7:,0]+=np.linspace(0,.085,7)**1.; P[-7:,2]+=np.linspace(0,.055,7); w=np.interp(s,[0,.1,.6,.75,.92,1],[.043,.040,.036,.042,.036,.018]); th=np.interp(s,[0,.6,1],[.010,.011,.008]); a=np.linspace(0,2*np.pi,17)[:-1]; X=np.array([[x+p[0]+w_*np.cos(b)*(1 if k<n-7 else .75),y+p[1]+q_*np.sin(b)+.002*math.sin(9*b+k),z+p[2]+(w_*np.cos(b)*-.7 if k>=n-6 else 0)] for k,(p,w_,q_) in enumerate(zip(P,w,th)) for b in a]).reshape(n,16,3); X=np.concatenate([X,X[:,:1]],1); gr(K,X,m,.4,True)
    b=np.linspace(-np.pi/2,np.pi/2,7); Y=np.array([[[x+u,y-.012*0+.011*math.sin(q)-.004,z+.010*math.cos(q)+.0] for u in np.linspace(-.043,.043,7)] for q in b]); gr(K,Y,m,.4)
def cushion(K,c_,s,h,m,sag=.0,tilt=None,a=.5):
    """a stuffed cushion with a seam around it and a hollow where one sits"""
    n=17; t=np.linspace(-1,1,n); U,V=np.meshgrid(t,t); e=(1-np.abs(U)**5)*(1-np.abs(V)**5); p=np.clip(e,0,1)**.42; w=1-.035*(1-np.abs(V)**2)*0; g=house.g; ph=g.uniform(0,6,3); dz=h*p*(1-sag*4*np.exp(-(U**2+V**2)/.25))+.004*np.sin(U*5+ph[0])*np.cos(V*4+ph[1])*p; pin=1-.045*np.abs(U*V)*0-.03*(1-np.abs(V))*np.abs(U)**3
    T=np.eye(3) if tilt is None else np.asarray(tilt,float)
    for sg in(1,-1): X=np.stack([U*s[0]/2*pin,V*s[1]/2*(1-.03*(1-np.abs(U))*np.abs(V)**3),h/2+sg*dz/2],-1)@T.T+np.asarray(c_,float); gr(K,X,m,a,sg<0)
    r=[]
    for k in range(4*(n-1)): i,q=divmod(k,n-1); u,v=[(t[q],-1),(1,t[q]),(-t[q],1),(-1,-t[q])][i]; pu=1-.03*(1-abs(v))*abs(u)**3; r.append(np.array([u*s[0]/2*pu,v*s[1]/2*(1-.03*(1-abs(u))*abs(v)**3),h/2])@T.T+np.asarray(c_,float))
    K.tube(np.array(r),.0045,6,m=m,close=True)
def furniture(c):
    """corner bench with its table, chest of drawers under the window, shelf of the signal lamps, clock case, frames"""
    g=seed(5); K=HK(); Z=RF
    # ---- corner bench: seat boards, panelled front, back rail with a cap
    d=.44; sh=.455; x_end,y_end=-1.98,-1.02
    def seat(P0,P1,inn,cap=(0,0)):
        """a bench along a wall from P0 to P1; inn: direction into the room"""
        P0,P1,inn=np.asarray(P0,float),np.asarray(P1,float),np.asarray(inn,float); l=np.linalg.norm(P1-P0); u=(P1-P0)/l; f=Fr((*((P0+P1)/2),Z),(*inn,0)); s=1 if f.ux[:2]@u>0 else -1; bx(K,f,(0,d/2+.012,sh-.016),(l,d+.01,.032),.008,'wallp'); bx(K,f,(0,d-.05,sh-.075),(l-.02,.022,.086),.004,'wallp'); n=max(int(round(l/.62)),1)
        for i in range(n+1): bx(K,f,(-l/2+.03+(l-.06)*i/n,d-.055,(sh-.032)/2),(.062,.030,sh-.032),.004,'wallp')
        for i in range(n): a,b=-l/2+.03+(l-.06)*i/n+.03,-l/2+.03+(l-.06)*(i+1)/n-.03; fielded(K,f.at(0,0,d-.056),R4(a,b,.075,sh-.12),.0,.010,.03,'wallp'); bx(K,f,((a+b)/2,d-.055,.037),(b-a,.028,.075),.003,'wallp')
        for z_,h_,o_ in((.60,.075,.030),(.86,.090,.022)): bx(K,f,(0,o_,z_),(l-.0,.022,h_),.005,'wallp')
    seat((SX0,SY0),(x_end,SY0),(0,1)); seat((SX0,SY0+d),(SX0,y_end),(1,0))
    for f,u in((Fr((x_end,SY0,Z),(0,1,0)),0),(Fr((SX0,y_end,Z),(1,0,0)),0)):              # cheeks at the free ends, cut in a curve
        q=np.linspace(0,1,14); P=[(.0,0),(d+.02,0),(d+.02,sh-.02),(d+.03,sh+.02)]+[(d+.03-(d-.13)*math.sin(t*np.pi/2),sh+.02+.44*(1-math.cos(t*np.pi/2))) for t in q[1:]]+[(.05,.98),(0,.98)]; prism(K,f,P,'u',(0,0,0),.034,'wallp')
    cushion(K,(-2.62,SY0+.25,Z+sh),(1.20,.40),.045,'linen2',.02); cushion(K,(SX0+.24,-1.92,Z+sh),(.40,1.30),.045,'linen2',.02); cushion(K,(SX0+.115,-2.98,Z+sh+.075),(.40,.38),.13,'linen3',.0,tilt=rot('u',.0)@rot('z',.75)@rot('u',1.20))
    # ---- table: thick top of maple on splayed legs with a rail for the feet
    tx,ty,tl,tw_,th=-2.76,-2.08,1.24,.82,.765; nb=5
    for i in range(nb): K.box((tx,ty-tw_/2+(i+.5)*tw_/nb,Z+th-.019+g.normal(0,.0004)),(tl,tw_/nb-.0008,.038),None,.0025 if 0<i<nb-1 else .006,'oak')
    for sx in(-1,1):
        for sy in(-1,1): turned(K,(tx+sx*(tl/2-.13),ty+sy*(tw_/2-.12),Z+th-.04),(tx+sx*(tl/2-.05),ty+sy*(tw_/2-.05),Z+.0),[(0,.034),(.10,.034),(.12,.040),(.14,.034),(.40,.031),(.70,.026),(.97,.021),(1.,.019)],20,'oak')
    for sx in(-1,1): K.box((tx+sx*(tl/2-.125),ty,Z+th-.085),(.030,tw_-.26,.09),None,.004,'oak')
    for sy in(-1,1): K.box((tx,ty+sy*(tw_/2-.115),Z+th-.085),(tl-.28,.026,.09),None,.004,'oak')
    # ---- chest under the window: three drawers, the upper one is a model of its own
    cx,cy0,cd,cw,ch=RDCX,SY0+.012,.47,1.06,.765; y1=cy0+cd; fz=Fr((cx,y1,Z),(0,1,0))
    K.box((cx,(cy0+y1)/2+.008,Z+ch-.013),(cw+.05,cd+.035,.026),None,.008,'oak')
    for s in(-1,1): K.box((cx+s*(cw/2-.012),(cy0+y1)/2,Z+(ch-.026)/2+.03),(.024,cd,ch-.086),None,.003,'oak'); [turned(K,(cx+s*(cw/2-.055),y,Z+.075),(cx+s*(cw/2-.055),y,Z),[(0,.030),(.15,.036),(.45,.034),(.8,.022),(1.,.018)],20,'oak') for y in(cy0+.05,y1-.05)]
    zz=[.075,.115,.325,.345,.555,.575,.720,.740]; K.box((cx,(cy0+y1)/2,Z+.095),(cw-.02,cd-.01,.04),None,.003,'oak'); [K.box((cx,(cy0+y1)/2-.0,Z+q),(cw-.05,cd-.016,.018),None,.002,'oak') for q in(.335,.565,.728)]; K.box((cx,cy0+.006,Z+ch/2),(cw-.04,.010,ch-.12),None,0,'oak')
    for a,b in((.108,.324),(.346,.554)): drawer_front(K,fz,cw-.052,a,b)
    # ---- shelf for the signal lamps on the left wall, on forged brackets
    f=Fr((SX0,0,0),(1,0,0)); sz=Z+1.70; bx(K,f,(0.02,.125,sz),(1.52,.23,.026),.006,'oak')
    for u in(-.58,.62): K.tube(spl(f.pts([(u,.02,sz-.20),(u,.05,sz-.14),(u,.13,sz-.06),(u,.205,sz-.018)]),16),.0065,8,m='iron'); bx(K,f,(u,.010,sz-.12),(.022,.006,.24),.001,'iron'); bx(K,f,(u,.110,sz-.016),(.022,.20,.005),.001,'iron')
    # ---- case of the wall clock on the back wall
    f=Fr((CLOCK[0],SY1,0),(0,-1,0)); zc=CLOCK[2]; w,h=.36,.86; za=zc-.60; bx(K,f,(0,.012,za+h/2),(w,.022,h),.003,'oak')
    for s in(-1,1): bx(K,f,(s*(w/2-.014),.075,za+h/2),(.028,.13,h),.004,'oak'); turned(K,f.p(s*(w/2-.032),.140,za+.05),f.p(s*(w/2-.032),.140,za+h-.05),[(0,.016),(.04,.018),(.06,.011),(.12,.013),(.5,.0155),(.88,.013),(.94,.011),(.96,.018),(1.,.016)],16,'oak')
    for q,dd,ww_,hh in((za-.010,.17,w+.05,.030),(za-.032,.13,w-.02,.020),(za+h+.010,.17,w+.05,.026),(za+h+.034,.19,w+.09,.022)): bx(K,f,(0,dd/2,q),(ww_,dd,hh),.007,'oak')
    a=np.linspace(np.pi,0,15); prism(K,f,[(w/2+.02,za+h+.045),(-w/2-.02,za+h+.045)]+[(-(w/2+.0)*math.cos(math.pi-q)*-1*.8,za+h+.048+.10*math.sin(q)) for q in a],'o',(0,.10,0),.030,'oak'); K.lathe(f.p(0,.10,za+h+.145),(0,0,1),[(0,.020),(.012,.026),(.030,.024),(.045,.012),(.055,.016),(.066,.010),(.078,0)],18,'oak')
    K.lathe(f.p(0,-za*0-.055,za-.042)+f.un*.10,(0,0,-1),[(0,.040),(.016,.046),(.036,.030),(.052,.012),(.066,.016),(.078,0)],20,'oak')
    r=.128; K.tube(np.array([f.p((r+.006)*math.cos(q),.064,zc+(r+.006)*math.sin(q)) for q in np.linspace(0,2*np.pi,65)[:-1]]),.010,12,m='shine',close=True); K.lathe(f.p(0,.050,zc),f.un,[(-.0,r+.002),(.006,r+.002),(.0062,0)],64,'pale')
    # pendulum, weights
    K.cyl(f.p(.012,.062,zc-.10),f.p(.020,.062,za+.14),.0028,8,m='shine'); K.lathe(f.p(.021,.056,za+.125),f.un,[(0,0),(.001,.030),(.004,.044),(.007,.044),(.011,.030),(.013,0)],36,'shine'); [K.lathe(f.p(s*.075,.066,za+.36-(.09 if s>0 else 0)),(0,0,-1),[(0,0),(.002,.018),(.010,.020),(.105,.020),(.113,.018),(.115,0)],24,'shine') or K.cyl(f.p(s*.075,.066,za+.36-(.09 if s>0 else 0)),f.p(s*.075,.066,zc-.10),.0012,6,m='shine') for s in(-1,1)]
    mold(K,f,R4(-w/2+.028,w/2-.028,za+.012,za+h-.012),[(0,.118),(.018,.118),(.022,.128),(.018,.136),(0,.136)],'oak'); fan(K,f,R4(-w/2+.044,w/2-.044,za+.028,za+h-.028),.126,'glass')
    # ---- sideboard below the photographs: two doors, a long drawer, a top that has seen many hot pots
    x,w,d,h=SB; y0=SY1-.012-d; f=Fr((x,y0,Z),(0,-1,0)); K.box((x,SY1-.012-d/2-.010,Z+h-.014),(w+.06,d+.04,.028),None,.009,'oak'); [K.box((x+s*(w/2-.013),SY1-.012-d/2+.004,Z+(h-.028)/2+.045),(.026,d-.010,h-.118),None,.003,'oak') for s in(-1,1)]
    K.box((x,SY1-.018,Z+h/2),(w-.04,.010,h-.14),None,0,'oak'); [K.box((x,SY1-.012-d/2,Z+q),(w-.05,d-.02,.020),None,.002,'oak') for q in(.100,h-.215,h-.040)]; bx(K,f,(0,-.012,.112),(w-.052,.024,.044),.003,'oak'); bx(K,f,(0,-.012,h-.205),(w-.052,.024,.020),.002,'oak'); [turned(K,(x+s*(w/2-.05),yy,Z+.095),(x+s*(w/2-.05),yy,Z),[(0,.030),(.15,.036),(.5,.033),(.85,.022),(1.,.018)],20,'oak') for s in(-1,1) for yy in(y0+.05,SY1-.07)]
    drawer_front(K,f,w-.060,h-.190,h-.045)
    for s in(-1,1):
        a,b=sorted((s*.003,s*(w/2-.031))); q=R4(a,b,.138,h-.220); plate(K,f,q,-.020,.0,'oak',.003); [bx(K,f,((a+b)/2,.003,zc),(b-a,.008,.060),.003,'oak') for zc in(.168,h-.250)]; [bx(K,f,(u,.003,(h-.082)/2),(.056,.008,h-.418),.003,'oak') for u in(a+.028,b-.028)]; fielded(K,f,R4(a+.058,b-.058,.200,h-.282),-.001,.006,.035,'oak')
        K.lathe(f.p(s*.040,.007,.47),f.un,[(0,.012),(.004,.008),(.014,.007),(.020,.013),(.028,.014),(.033,.008),(.034,0)],18,'shine'); [K.cyl(f.p(s*(w/2-.030),.004,q_-.025),f.p(s*(w/2-.030),.004,q_+.025),.0055,10,m='shine') for q_ in(.21,h-.30)]
    fin(c,'furniture',K); return c
SB=(-3.06,1.16,.43,.86)                                                              # sideboard: middle, width, depth, height
RDCX=STUBE['S'][1]; CLOCK=(.40,SY1,RF+1.66)
def drawer_front(K,f,w,z0,z1,o=.0):
    """front of a drawer with a raised field, brass pulls and a lock"""
    plate(K,f,R4(-w/2,w/2,z0,z1),o-.020,o,'oak',.003); fielded(K,f,grow(R4(-w/2,w/2,z0,z1),.022),o,o+.005,.016,'oak'); zc=(z0+z1)/2
    for u in(-w*.29,w*.29):
        q=f.p(u,o+.005,zc+.012); plate(K,f,[(u-.050,zc+.000),(u-.032,zc-.010),(u+.032,zc-.010),(u+.050,zc),(u+.040,zc+.026),(u,zc+.034),(u-.040,zc+.026)],o+.004,o+.0068,'shine',.0008); [K.lathe(f.p(u+s*.034,o+.006,zc+.012),f.un,[(0,.0062),(.006,.0055),(.010,.0062),(.0125,0)],14,'shine') for s in(-1,1)]
        K.tube(spl(f.pts([(u-.034,o+.013,zc+.012),(u-.033,o+.017,zc-.006),(u-.018,o+.0185,zc-.016),(u,o+.019,zc-.0185),(u+.018,o+.0185,zc-.016),(u+.033,o+.017,zc-.006),(u+.034,o+.013,zc+.012)]),26),.0032,10,m='shine')
    K.lathe(f.p(0,o+.0045,zc+.02),f.un,[(0,.0135),(.0016,.0135),(.002,.012),(.0021,0)],24,'shine'); bx(K,f,(0,o+.0072,zc+.016),(.0028,.0008,.012),0,'dark')
def drawer(c):
    """the drawer itself. Zero point: middle of its front, lower edge; it comes out along +y"""
    K=HK(); w,h,d=1.06-.052,.142,.405; f=Fr((0,0,0),(0,1,0)); drawer_front(K,f,w,0,h); t=.013
    for s in(-1,1): K.box((s*(w/2-.016),-.020-d/2,.066),(t,d,.108),None,.002,'wallp')
    K.box((0,-.020-d+t/2,.062),(w-.032,t,.098),None,.002,'wallp'); K.box((0,-.020-d/2,.014),(w-.03,d,.008),None,.001,'wallp'); fin(c,'drawer',K); u=cards()['lining']; card(c,'lining',(w/2-.024,-.026,.0186),(-(w-.048),0,0),(0,-(d-.022),0),MAT['pic'],wave=.0006,seed_=2,uv=u)
    # what else lies in it: string, old tickets, pencils, a box of nibs
    K=HK(); a=np.linspace(0,2*np.pi*5,150); K.tube(np.stack([-.34+(.030+.004*np.sin(a*.37))*np.cos(a),-.30+(.026+.004*np.cos(a*.53))*np.sin(a),.0225+.0016*(a/6.28)+.002*np.sin(a*1.7)],1),.0014,6,m='rope')
    for x,y,b,m in((-.36,-.13,.3,'redp'),(-.33,-.15,.42,'cream')): q=np.array([math.cos(b),math.sin(b),0]); p=np.array([x,y,.0225]); K.cyl(p,p+q*.155,.0036,6,m=m); K.cyl(p+q*.155,p+q*.172,.0036,6,r1=.0006,m='pale')
    K.box((.40,-.09,.030),(.075,.050,.020),rot('z',.2),.003,'tin'); K.box((.38,-.32,.026),(.11,.075,.011),rot('z',-.15),.002,'leath'); [K.box((.27+.006*i,-.33+.004*i,.0202+.0011*i),(.058,.031,.0009),rot('z',.5+.09*i),0,'paper') for i in range(5)]; fin(c,'oddments',K)
def envelope(c):
    """the envelope with the money, never opened. Zero point: its middle, it lies flat; about 1 cm thick"""
    n,m=41,23; w,h=.220,.110; s,t=np.meshgrid(np.linspace(-1,1,n),np.linspace(-1,1,m)); e=np.clip(1-np.abs(s)**8,0,1)*np.clip(1-np.abs(t)**8,0,1); note=1/(1+np.exp((np.abs(s)-.74)*30))/(1+np.exp((np.abs(t)-.66)*22)); r=np.random.default_rng(2); z=.0012+.0062*note*e+.0007*np.sin(s*7+1)*np.cos(t*5)*e; u=cards()['envelope']; ub=cards()['envelope_back']
    for sg,k,zz in((1,u,.0012+z),(-1,ub,.0012-.0012*e*0+0*z)):
        X=np.stack([s*w/2,t*h/2,zz if sg>0 else np.full(s.shape,.0004)],-1).reshape(-1,3); i=np.arange((m-1)*(n-1)); a,b=divmod(i,n-1); q=np.stack([a*n+b,a*n+b+1,(a+1)*n+b+1,(a+1)*n+b],1); q=q if sg>0 else q[:,::-1]; U=(s+1)/2 if sg>0 else (1-s)/2; mesh('envelope%d'%sg,X,q,mat=MAT['pic'],uv=np.stack([k[0]+U*(k[2]-k[0]),k[1]+(t+1)/2*(k[3]-k[1])],-1).reshape(-1,2),coll=c)
    K=HK(); L=[(s*w/2,t*h/2) for s,t in((-1,-1),(1,-1),(1,1),(-1,1))]; V=np.array([[x,y,q] for q in(.0004,.0024) for x,y in L]); K.add(V,[[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]],'paper'); fin(c,'edge',K)
def hand_(long):
    """a hand of the clock, blued steel; it points up, its zero point is the axle, it lies in the plane x z and looks to -y"""
    def fn(c):
        K=HK(); f=Fr((0,0,0),(0,-1,0)); l=.108 if long else .074; w=.0034 if long else .0046; P=[(-w*.8,-.020),(w*.8,-.020),(w,0),(w*.62,l*.62),(w*(1.5 if long else 2.2),l*.70),(w*(1.3 if long else 1.9),l*.78),(0,l),(-w*(1.3 if long else 1.9),l*.78),(-w*(1.5 if long else 2.2),l*.70),(-w*.62,l*.62),(-w,0)]; plate(K,f,P,0.,.0012,'black',.0003); K.lathe((0,0,0),(0,-1,0),[(0,.0070),(.0016,.0070),(.0022,.0055),(.0024,0)],20,'black' if not long else 'shine'); fin(c,'hand',K)
    return fn
def frame(K,f,u,z,w,h,m='oak',b=.022): mold(K,f.at(u,z),R4(-w/2,w/2,-h/2,h/2),[(.004,.003),(.0,.014),(-b*.35,.021),(-b*.7,.017),(-b,.019),(-b,.0),(.004,.0)],m); fan(K,f.at(u,z),R4(-w/2,w/2,-h/2,h/2),.0125,'glass',tilt=.001); bx(K,f.at(u,z),(0,.0015,0),(w+b,.003,h+b),0,'paper')
def pictures(c):
    """railway photographs, the paper of thanks, the calendar, the newspaper on the table, the dial"""
    g=seed(12); K=HK(); f=Fr((0,SY1,0),(0,-1,0)); C=cards(); Z=RF
    def pic(f,u,z,w,h,uv,mat,m='oak',b=.022): t=g.normal(0,.006); f=f.at(u,z,.001); f.R=f.R@rot('o',t); frame(K,f,0,0,w,h,m,b); card(c,'photo',f.p(w/2,.006,-h/2),-f.R[:,0]*w,f.R[:,2]*h,mat,uv=uv,n=(2,2))
    ph=lambda i:((i%3)/3,1-(i//3+1)*.5,(i%3+1)/3,1-(i//3)*.5)
    # u grows to the left when one looks at this wall from the room, so pictures are hung with u reversed
    for i,(x,z,w) in enumerate(((-3.52,1.86,.30),(-3.10,1.90,.38),(-2.62,1.84,.28),(-3.46,1.47,.28),(-2.66,1.47,.32),(-3.06,1.46,.24))):
        a=ph(i); pic(f,-x,Z+z-.10,w,w,a,MAT['photo'],'oak' if i%3 else 'black',.020 if i%2 else .026)
    pic(Fr((SX1,0,0),(-1,0,0)),-2.62,Z+1.50,.31,.40,C['paper40'],MAT['pic'],'shine2',.030)
    fw=Fr((SX0,0,0),(1,0,0)); q=fw.at(.0,0,.0)
    # calendar on a nail between the windows, with its tear-off edge
    fs=Fr((0,SY0,0),(0,1,0)); x,z=-1.70,Z+1.30; card(c,'calendar',fs.p(x+.12,.020,z),-fs.ux*.24,(0,0,.32),MAT['pic'],wave=.0015,curl=.010,seed_=4,uv=C['calendar']); bx(K,fs,(x,.020,z+.322),(.246,.006,.012),.002,'tin'); screw(K,fs.p(x,.022,z+.335),fs.un,.004,'shine')
    # newspaper, folded, at the end of the table
    card(c,'news',(-2.50,-1.92,Z+.7665),(-.02,-.27,0),(.33,-.02,0),MAT['pic'],wave=.0012,n=(11,11),seed_=6,uv=C['news']); K.box((-2.345,-2.066,Z+.7655),(.325,.266,.0016),rot('z',-.066),.0005,'paper')
    fd=Fr((CLOCK[0],SY1,0),(0,-1,0)); r=.128; n=48; a=np.linspace(0,2*np.pi,n+1)[:-1]; V=np.array([fd.p(r*math.cos(q),.0565,CLOCK[2]+r*math.sin(q)) for q in a]+[fd.p(0,.0565,CLOCK[2])]); uv=np.array([[.5+.5*math.cos(q),.5+.5*math.sin(q)] for q in a]+[[.5,.5]]); uv[:,0]=uv[:,0]; i=np.arange(n); F=np.stack([i,(i+1)%n,np.full(n,n)],1); nn=np.cross(V[F[0,1]]-V[F[0,0]],V[F[0,2]]-V[F[0,0]]); F=F if nn@fd.un>0 else F[:,::-1]; mesh('dial',V,F,mat=MAT['dialp'],uv=uv if fd.ux[0]>0 else uv*[1,1],coll=c)
    fin(c,'frames',K); return c
def rug(c):
    """the carpet before the stove: 1.35 x 2.05 m, 9 mm thick, a corner that does not lie flat, fringes at both ends"""
    g=seed(9); w,h=1.30,1.95; n,m=40,60; s,t=np.meshgrid(np.linspace(0,1,n),np.linspace(0,1,m)); X,Y=(s-.5)*w,(t-.5)*h; Z=.009+.0016*np.sin(X*3.1+1)*np.cos(Y*2.3)+.0010*np.sin(Y*7); Z+=.014*np.exp(-(((s-1)/.10)**2+((t-0)/.06)**2)); X=X+.006*np.sin(Y*2.2); e=(s==0)|(s==1)|(t==0)|(t==1); Z=np.where(e,.001,Z); V=np.stack([X,Y,Z],-1).reshape(-1,3); i=np.arange((m-1)*(n-1)); a,b=divmod(i,n-1); mesh('rug',V,np.stack([a*n+b,a*n+b+1,(a+1)*n+b+1,(a+1)*n+b],1),mat=MAT['rugp'],uv=np.stack([s,t],-1).reshape(-1,2),coll=c); K=HK()
    for sg in(-1,1):
        for x in np.linspace(-w/2+.01,w/2-.01,118): d=g.normal(0,.012); l=g.uniform(.055,.075); y=sg*h/2; K.tube(np.array([[x,y-sg*.004,.006],[x+d*.4,y+sg*l*.5,.004],[x+d,y+sg*l,.0025]]),np.array([.0016,.0018,.0010]),5,m='pale')
    fin(c,'fringe',K)
def lampshade(c):
    """the lamp above the table: enamelled shade, green outside and white inside, that can be pulled down on its cord. Zero point: the ceiling"""
    K=HK(); z=-.86; K.lathe((0,0,0),(0,0,-1),[(0,.046),(.012,.046),(.030,.030),(.040,.012),(.041,0)],24,'shine'); K.cyl((0,0,-.03),(0,0,z+.17),.0028,8,m='dark'); K.lathe((0,0,z+.175),(0,0,-1),[(0,0),(.004,.014),(.030,.020),(.060,.021),(.066,.034),(.070,.034)],24,'shine')
    o=[(.070,.032),(.078,.060),(.096,.105),(.125,.155),(.160,.186),(.172,.190),(.176,.188)]; K.lathe((0,0,z+.175),(0,0,-1),o,56,'green'); i_=[(q+.0022,r-.0022) for q,r in o[:-1]]+[(.176,.188)]; K.lathe((0,0,z+.175),(0,0,-1),i_[::-1],56,'enamw'); K.lathe((0,0,z+.105),(0,0,-1),[(0,.013),(.018,.014),(.034,.022),(.056,.030),(.076,.028),(.090,.016),(.095,0)],24,'glow'); fin(c,'lampshade',K)
def signal_lamp(k):
    """hand lamps of the railway: body of sheet iron, chimney with a cap, lens in a brass ring, wire handle; glass white, red or green"""
    def fn(c):
        g=seed(70+k); K=HK(); col=('cream','black','redp','black')[k]; gl=('glass','redg','greeng','redg')[k]; w,d,h=((.112,.100,.165),(.105,.095,.150),(.120,.105,.180),(.10,.10,.150))[k]
        K.box((0,0,.012),(w+.016,d+.016,.024),None,.004,col); K.box((0,0,.024+h/2),(w,d,h),None,.007,col); z=.024+h; K.lathe((0,0,z),(0,0,1),[(0,w*.46),(.010,w*.44),(.022,w*.34),(.024,w*.28),(.046,w*.28),(.048,w*.36),(.054,w*.36),(.066,w*.20),(.078,w*.10),(.082,0)],28,col); [K.box((w*.285*math.cos(a),w*.285*math.sin(a),z+.036),(.004,.012,.012),rot('z',a),0,'dark') for a in np.arange(8)*np.pi/4]
        f=Fr((0,-d/2,.024+h*.50),(0,-1,0)); r=w*.36; K.lathe(f.O,f.un,[(-.002,r+.010),(.014,r+.010),(.018,r+.006),(.018,r),(.006,r-.001)],36,'shine'); K.lathe(f.O+f.un*.004,f.un,[(0,r),(.004,r*.94),(.010,r*.72),(.014,r*.38),(.0152,0)],36,gl); K.lathe(f.O+f.un*.001,f.un,[(0,r),(.0005,0)],24,'tin')
        for s in(-1,1): f2=Fr((s*w/2,0,.024+h*.50),(s,0,0)); K.lathe(f2.O,f2.un,[(0,r*.62),(.006,r*.62),(.008,r*.5)],24,'shine'); K.lathe(f2.O+f2.un*.001,f2.un,[(.004,r*.5),(.0062,0)],24,gl if k!=0 else 'redg')
        bx(K,Fr((0,d/2,.02),(0,1,0)),(0,.003,h*.5),(w*.7,.006,h*.84),.002,col); K.cyl((w*.28,d/2+.004,.05),(w*.28,d/2+.004,.09),.004,8,m=col); zt=z+.050; a=np.linspace(0,np.pi,21); q=math.radians(28 if k%2 else 8); P=np.stack([w*.54*np.cos(a),.0*a-np.sin(a)*.10*math.sin(q),z-.012+np.sin(a)*.135*math.cos(q)],1); K.tube(np.vstack([[P[0]-[0,0,.03]],P,[P[-1]-[0,0,.03]]]),.0028,8,m='steel'); K.lathe((0,-.135*math.sin(q)*.74-.012,z-.012+.135*math.cos(q)),(1,0,0),[(-.036,.0),(-.035,.007),(-.02,.0095),(.02,.0095),(.035,.007),(.036,0)],14,'oak')
        fin(c,'lamp',K)
    return fn
def radio(c):
    """an old valve radio: walnut case with a round shoulder, cloth, dial, ivory knobs"""
    K=HK(); f=Fr((0,-.115,0),(0,-1,0)); w,h,d=.46,.29,.22; r=.05; a=np.linspace(0,np.pi/2,8); P=[(-w/2,.012),(w/2,.012)]+[(w/2-r+r*math.cos(q),h-r+r*math.sin(q)) for q in a]+[(-w/2+r-r*math.sin(q),h-r+r*math.cos(q)) for q in a]; plate(K,f,P,-d,0,'oak',.006); q=grow(np.array(P),.020); plate(K,f,q,-.004,.003,'seat',.001); mold(K,f,q,[(0,.000),(.0,.009),(-.008,.010),(-.012,.006),(-.012,0)],'shine'); bx(K,f,(0,.006,.062),(w-.06,.012,.070),.003,'oak'); fan(K,f,R4(-.12,.12,.038,.088),.0126,'dark'); [bx(K,f,(u,.0132,.063+dz),(.0012,.0004,.010),0,'pale') for u in np.linspace(-.108,.108,28) for dz in(.012,-.010)]; bx(K,f,(.035,.0136,.063),(.0014,.0006,.044),0,'redp'); fan(K,f,R4(-.121,.121,.037,.089),.0145,'glass'); [K.lathe(f.p(s*.168,.012,.063),f.un,[(0,.021),(.004,.022),(.018,.020),(.021,.016),(.022,0)],28,'pale') for s in(-1,1)]; [bx(K,f,(u,.0055,.19),(.010,.012,.155),.003,'oak') for u in(-.10,0.,.10)]; [K.lathe((s*.18,y,.012),(0,0,-1),[(0,.013),(.010,.012),(.012,0)],12,'dark') for s in(-1,1) for y in(-.09,.07)]; fin(c,'radio',K)
def cap(c):
    """the cap of a signalman: dark blue cloth, gold band, black peak. Zero point: the middle, below"""
    K=HK(); a=np.linspace(0,2*np.pi,49)[:-1]; ov=lambda r,q:(r*math.cos(q)*.92,r*math.sin(q)*1.08)
    def rings(L,m): X=np.array([[(*ov(r+wr*math.sin(q*9)*.4,q),z+ti*math.sin(q)) for q in np.r_[a,a[0]]] for r,z,ti,wr in L]); gr(K,X,m)
    rings([(.094,0,0,0),(.096,.004,0,0),(.097,.044,0,0),(.096,.048,0,0)],'navy'); rings([(.0985,.012,0,0),(.0992,.014,0,0),(.0992,.034,0,0),(.0985,.036,0,0)],'gold'); rings([(.097,.046,0,0),(.104,.060,-.004,.001),(.122,.078,-.010,.001),(.131,.086,-.014,.001),(.130,.090,-.014,.001),(.118,.094,-.012,.002),(.080,.096,-.010,.003),(.040,.097,-.008,.002),(.001,.097,-.006,0)],'navy'); rings([(.0925,.047,0,0),(.0925,.002,0,0),(.094,0,0,0)],'dark')
    q=np.linspace(-np.pi*.90,-np.pi*.10,29); t=np.linspace(0,1,7); X=np.array([[(math.cos(b)*(.094*.92+.004+s*.062*(math.sin(-b)**.8)*.35),math.sin(b)*(.094*1.08+.002+s*.062*(math.sin(-b)**.7)),.010-s*.026*(math.sin(-b)**.7)+.006*(1-abs(math.cos(b)))*0) for b in q] for s in t]); gr(K,X,'patent'); gr(K,X-[0,0,.0018],'patent',.5,True); K.lathe((0,-.1075,.030),(0,-1,.05),[(0,.0),(.0005,.013),(.003,.014),(.005,.009),(.007,.007),(.008,0)],20,'gold'); K.tube(np.array([(math.cos(b)*.0915,math.sin(b)*.1075,.012) for b in np.linspace(-np.pi*.93,-np.pi*.07,30)]),.003,8,m='gold'); fin(c,'cap',K)
def little(c):
    """small things of every day: tea on the table, spectacles, tobacco tin, flowers, hooks and what hangs in the hall"""
    g=seed(41); K=HK(); Z=RF; T_=Z+.765
    # cup and plate, knife, bread left from breakfast ("one eats beside it")
    def rev(x,y,z,p,m,n=40): K.lathe((x,y,z),(0,0,1),p,n,m)
    x,y=-2.86,-2.30; rev(x,y,T_,[(0,0),(.0,.045),(.003,.047),(.006,.078),(.013,.103),(.0155,.104),(.0145,.100),(.0080,.078),(.0060,.045),(.0060,0)],'china',56); rev(x-.24,y+.13,T_,[(0,0),(0,.030),(.003,.031),(.005,.052),(.011,.072),(.013,.0725),(.012,.069),(.0065,.050),(.0055,0)],'china',48); q=[(.007,0),(.007,.020),(.010,.022),(.030,.036),(.060,.0405),(.075,.0415),(.0762,.0405),(.074,.0390),(.055,.0375),(.030,.032),(.013,.018),(.012,0)]; rev(x-.24,y+.13,T_,q,'china',48); rev(x-.24,y+.13,T_+.050,[(0,0.0345),(.0004,0)],'coffee',40); h=np.linspace(-1.1,1.1,13); K.tube(np.array([[x-.24+(.038+.024*math.cos(b))*math.cos(.6),y+.13+(.038+.024*math.cos(b))*math.sin(.6),T_+.044+.019*math.sin(b)] for b in h]),np.interp(h,[-1.1,0,1.1],[.0042,.0030,.0040]),10,m='china')
    loafslice(K,x+.01,y+.005,T_+.0085,.3); K.box((x+.075,y-.012,T_+.0185),(.012,.115,.0016),rot('z',.25),.0005,'chrome'); turned(K,(x+.055,y-.090,T_+.0195),(x+.032,y-.180,T_+.014),[(0,.0055),(.05,.0075),(.5,.0085),(.95,.007),(1.,.0)],12,'dark')
    # spectacles on the newspaper
    s0=np.array([-2.40,-2.10,T_+.0035]); R=rot('z',1.9); 
    for s in(-1,1): K.tube(np.array([s0+R@np.array([s*.032+.0215*math.cos(b),0.+.004*0,.0195+.0185*math.sin(b)]) for b in np.linspace(0,2*np.pi,33)[:-1]]),.0011,8,m='shine',close=True); K.tube(np.array([s0+R@np.array(p) for p in((s*.0535,0,.026),(s*.057,.004,.026),(s*.058,.05,.020),(s*.057,.095,.008),(s*.054,.125,.001))]),.0010,8,m='shine')
    K.tube(np.array([s0+R@np.array(p) for p in((-.0105,0,.024),(-.004,-.001,.028),(.004,-.001,.028),(.0105,0,.024))]),.0011,8,m='shine')
    # pipe tin, matches and a glass of meadow flowers on the chest
    cz=Z+.765; cx=RDCX; K.lathe((cx+.41,SY0+.17,cz),(0,0,1),[(0,0),(0,.041),(.001,.042),(.052,.042),(.0525,.0435),(.066,.0435),(.0675,.042),(.068,0)],40,'redp'); K.box((cx+.30,SY0+.30,cz+.008),(.054,.036,.015),rot('z',.4),.001,'pale')
    vx,vy=cx-.40,SY0+.17; K.lathe((vx,vy,cz),(0,0,1),[(0,0),(0,.034),(.002,.036),(.010,.036),(.060,.029),(.100,.032),(.118,.039),(.1185,.0375),(.100,.0305),(.060,.0275),(.012,.034),(.008,0)],40,'glass'); K.lathe((vx,vy,cz+.009),(0,0,1),[(0,.033),(.052,.0272),(.0525,0)],32,'water')
    for i in range(17):
        b=g.uniform(0,6.28); q=g.uniform(.03,.12); top=np.array([vx+q*math.cos(b),vy+q*math.sin(b)*.8+.02,cz+g.uniform(.21,.33)]); p=spl(np.array([[vx-.012*math.cos(b),vy-.012*math.sin(b),cz+.012],[vx+.016*math.cos(b),vy+.016*math.sin(b),cz+.115],(top+[vx,vy,cz+.15])/2+[0,0,.03],top]),12); K.tube(p,.0011,5,m='stem'); d=p[-1]-p[-2]; d/=np.linalg.norm(d); blossom(K,top,d,('petal','petal2','daisy','daisy')[i%4],g)
        if i%2: u=np.cross(d,[0,0,1.]); u/=np.linalg.norm(u)+1e-9; q=p[7]; V=[q,q+u*.010+d*.022,q+u*.004+d*.055,q-u*.006+d*.020]; K.add(V,[[0,1,2,3],[3,2,1,0]] if 0 else [[0,1,2,3]],'leaf',.6)
    # ---- hall: rail with hooks, coat, scarf, umbrella, boots
    f=Fr((HX1,0,0),(-1,0,0)); zh=Z+1.72; u0=-.15; bx(K,f,(u0,.012,zh),(1.10,.022,.095),.006,'oak')
    for i in range(5): u=u0-.44+i*.22; K.tube(bend(f.pts([(u,.024,zh+.020),(u,.075,zh+.024),(u,.095,zh+.062)]),.02,5),.0055,10,m='shine'); K.lathe(f.p(u,.095,zh+.062),(0,.0,1),[(0,.0055),(.005,.0095),(.012,.0095),(.018,0)],14,'shine'); K.tube(bend(f.pts([(u,.024,zh-.010),(u,.060,zh-.022),(u,.068,zh+.004)]),.016,5),.0050,10,m='shine'); K.lathe(f.p(u,.022,zh+.004),f.un,[(0,.015),(.004,.014),(.005,0)],16,'shine')
    coat(K,f,u0+.22,zh+.012); K.box((HX1-.20,.55,Z+.02),(.30,.62,.012),None,.004,'dark')
    K.tube(np.array([f.p(u0-.44,.085+.0,zh-.004),f.p(u0-.44,.080,zh-.16),f.p(u0-.445,.060,zh-.80),f.p(u0-.446,.055,zh-.92)]),np.array([.008,.012,.028,.006]),18,m='dark'); K.tube(bend(f.pts([(u0-.44,.082,zh-.02),(u0-.44,.085,zh+.03),(u0-.44,.120,zh+.03),(u0-.44,.120,zh-.02)]),.018,6),.0085,12,m='oak')
    fin(c,'little',K); scan(c,'rubber_boots',(HX1-.20,.55,Z+.026),turn=80.); return c
def blossom(K,p,d,m,g):
    d=np.asarray(d,float); u=np.cross(d,[.3,.2,1.]); u/=np.linalg.norm(u); w=np.cross(d,u); n=14 if m=='daisy' else 6; r=g.uniform(.013,.019); 
    for i in range(n): a=i*2*np.pi/n+g.normal(0,.05); e=math.cos(a)*u+math.sin(a)*w; t=np.cross(d,e); k=r*(.20 if n>8 else .55); K.add([p+e*.002,p+e*r*.6+t*k+d*.003,p+e*r+d*g.uniform(-.002,.004),p+e*r*.6-t*k+d*.003],[[0,1,2,3]],'pale' if m=='daisy' else m,float(g.random()))
    K.lathe(p-d*.001,d,[(0,.004),(.003,.0045),(.005,.002),(.0055,0)],8,'wickr' if m=='daisy' else 'dark')
def loafslice(K,x,y,z,t):
    """a slice of dark bread, lying"""
    a=np.linspace(0,2*np.pi,29)[:-1]; R=rot('z',t); P=np.stack([.052*np.cos(a)*(1+.05*np.cos(2*a)),.040*np.sin(a)*(1+.10*np.sin(a))],1); h=.013
    for m,s,z0,z1 in(('bread',1.,0,h),('crumb',.90,-.0,h+.0006)): L=[np.c_[P*k,np.full(28,q)] for k,q in((s*.95,z0),(s,z0+.003),(s,z1-.003),(s*.95,z1))]; V=np.concatenate(L+[[[0,0,z0]],[[0,0,z1]]])@R.T+[x,y,z]; i=np.arange(3*28); r,c_=divmod(i,28); j=np.arange(28); K.add(V,np.concatenate([np.stack([r*28+c_,r*28+(c_+1)%28,(r+1)*28+(c_+1)%28,(r+1)*28+c_],1),np.stack([84+j,84+(j+1)%28,np.full(28,113),np.full(28,113)],1),np.stack([(j+1)%28,j,np.full(28,112),np.full(28,112)],1)]),m,.7)
def coat(K,f,u,z):
    """a heavy coat of loden hanging from a hook: shoulders fallen in, folds that grow downwards, sleeves"""
    n=65; rows=[(0.,.030,.022),(.035,.075,.034),(.09,.165,.050),(.17,.200,.062),(.34,.205,.068),(.55,.225,.076),(.80,.245,.086),(1.02,.262,.092)]; a=np.linspace(0,2*np.pi,n); X=[]; zz=np.linspace(0,1.02,34); wd=np.interp(zz,[r[0] for r in rows],[r[1] for r in rows]); dp=np.interp(zz,[r[0] for r in rows],[r[2] for r in rows])
    for q,w,d in zip(zz,wd,dp): k=np.clip(q/.5,0,1)*.17; X.append([f.p(u+w*math.cos(b)*(1+k*.25*math.sin(5*b+q*2)),.016+d*.62*(1+math.sin(b)*(1+k*math.sin(9*b+1.3+q*1.5)+.10*math.sin(17*b))),z-q-.018*abs(math.cos(b))) for b in a])
    gr(K,np.array(X),'loden',.5,True)
    for s in(-1,1):
        t=np.linspace(0,1,24); P=np.stack([u+s*(.108+.112*np.sin(np.minimum(t*2.6,1.35))),.066+.030*t,z-.060-.64*t],1); r=np.interp(t,[0,.04,.10,.22,.6,1],[.001,.026,.042,.058,.054,.050]); b=np.linspace(0,2*np.pi,25); Y=np.array([[f.p(p[0]+q*math.cos(c)*(1+.10*math.sin(3*c+t_*14)),max(p[1]+q*.78*math.sin(c),.012),p[2]+.004*math.sin(c*2+t_*30)) for c in b] for p,q,t_ in zip(P,r,t)]); gr(K,Y,'loden',.5,True)
    [K.lathe(f.p(u+.02,.016+np.interp(q,zz,dp)*1.27,z-q),f.un,[(0,.011),(.003,.012),(.006,.009),(.007,0)],16,'leath') for q in(.24,.40,.56,.72)]
def curtains(c):
    """curtains of the living room: heavy linen drawn back with a band, a short lace across the lower half"""
    g=seed(66); K=HK()
    for f,q in[(IS(),x) for x in STUBE['S']]+[(IW(),-y) for y in STUBE['W']]:
        zt=WZ+WH+.135; K.tube(f.pts([(q-.72,.085,zt),(q+.72,.085,zt)]),.009,14,m='oak'); [K.lathe(f.p(q+s*.72,.085,zt),f.ux*s,[(0,.009),(.006,.016),(.018,.019),(.030,.013),(.036,0)],18,'oak') for s in(-1,1)]; [K.tube(f.pts([(q+s*.66,.014,zt-.02),(q+s*.66,.06,zt-.02),(q+s*.66,.085,zt-.010)]),.005,8,m='shine') for s in(-1,1)]
        for s in(-1,1):
            L=1.36; n,m=97,26; t=np.linspace(0,1,n); X=np.zeros((m,n,3)); ph=g.uniform(0,6)
            for i,v in enumerate(np.linspace(0,1,m)):
                tie=math.exp(-((v-.60)/.16)**2); w=.30-.13*tie+.02*v; wave=.022*(1-.35*tie); X[i,:,0]=q+s*(.70-w*(1-t)*1.0) if False else q+s*(.70-w*t); X[i,:,1]=.085+wave*np.sin(2*np.pi*7*t+ph+.35*np.sin(4*t+3*v))*(.65+.35*np.sin(5*t+ph))+.012*tie; X[i,:,2]=zt+.012-L*v
            gr(K,f.pts(X.reshape(-1,3)).reshape(m,n,3),'curt',.5,s>0); zz=zt-.60*L; K.tube(spl(f.pts([(q+s*.705,.060,zz+.03),(q+s*.70,.125,zz+.015),(q+s*.60,.135,zz-.005),(q+s*.522,.105,zz-.012),(q+s*.515,.06,zz-.008)]),24),.0065,8,m='curt')
            for i in range(7): K.tube(np.array([f.p(q+s*(.415+.047*i),.085+.0135*math.cos(b),zt+.0135*math.sin(b)) for b in np.linspace(0,2*np.pi,15)[:-1]]),.0014,6,m='shine',close=True)
        fl=f.at(0,0,-.20*0-.10); z1=WZ+.56; n,m=121,5; t=np.linspace(0,1,n); X=np.zeros((m,n,3))
        for i,v in enumerate(np.linspace(0,1,m)): X[i,:,0]=q+(t-.5)*(WW-.03); X[i,:,1]=-.085+.011*np.sin(2*np.pi*13*t+.5*np.sin(7*t))*(1-.2*v); X[i,:,2]=z1-(.50+.008*np.abs(np.sin(2*np.pi*13*t)))*v
        v_=f.pts(X.reshape(-1,3)); i=np.arange((m-1)*(n-1)); r,c_=divmod(i,n-1); K.add(v_,np.stack([r*n+c_,r*n+c_+1,(r+1)*n+c_+1,(r+1)*n+c_],1),'lace',tc=X.reshape(-1,3)[:,[0,2,1]]); K.cyl(f.p(q-WW/2,-.085,z1),f.p(q+WW/2,-.085,z1),.0045,10,m='shine')
    fin(c,'curtains',K)
def scans(c):
    """scanned furniture and things: arm chair at the window, sideboard, lamps, books, basket for the wood"""
    Z=RF; scan(c,'Rockingchair_01',(CHAIR[0],CHAIR[1],Z),turn=CHAIR[2]); scan(c,'painted_wooden_chair_01',(-2.62,-1.36,Z),turn=-8.)
    scan(c,'wicker_basket_01',(.40,.72,Z),turn=15.,size=1.15); scan(c,'Lantern_01',(SX0+.13,-.42,Z+1.715),turn=80.); scan(c,'vintage_oil_lamp',(SB[0]-.44,SY1-.22,Z+SB[3]),turn=20.,size=.62)
    return c
CHAIR=(.60,-2.26,-24.)
JOBS=dict(ruedi_room=shell,ruedi_stove=stove,ruedi_furniture=furniture,ruedi_pictures=pictures,ruedi_curtains=curtains,ruedi_little=little,ruedi_scans=scans,ruedi_rug=rug,ruedi_lamp=lampshade,ruedi_drawer=drawer,ruedi_envelope=envelope,ruedi_clock_h=hand_(False),ruedi_clock_m=hand_(True),ruedi_radio=radio,ruedi_cap=cap,**{'ruedi_signal_lamp%d'%k:signal_lamp(k) for k in range(4)})
