"""the station house: walls, windows, doors, gables, roofs, the roof over the platform, hall, ticket office with signal box, goods shed. Everything in the frame of the station (st_station_base.py)"""
from st_station_kit import *
fr=lambda s:Fr(*SIDES[s])
def rnds(n,a=0.,b=1.): return house.g.uniform(a,b,n)
# ---- outside
def walls(c):
    seed(11); K=HK(); t=math.tan(PITCH)
    for s in 'SNEW':
        f=fr(s); H_=[np.maximum(grow(arch(KIND[k]['w'],KIND[k]['z'] if k=='win' else 0.,KIND[k]['h']+(0 if k=='win' else KIND[k]['z']),KIND[k]['rise'],12),-.013),[-9.,0.])+[U(s,q),0] for q,k in OPEN[s]]; up=AXES if s in 'SN' else GY; H_+=[np.array([(U(s,q)-UP['w']/2,UP['z']),(U(s,q)+UP['w']/2,UP['z']),(U(s,q)+UP['w']/2,UP['z']+UP['h']),(U(s,q)-UP['w']/2,UP['z']+UP['h'])]) for q in up]
        if s=='S': H_.append(np.array([(-BX1+.20,0.),(-BX0-.20,0.),(-BX0-.20,3.01),(-BX1+.20,3.01)])[[0,1,2,3]])
        a,b=sorted((U(s,X0 if s in 'SN' else Y0),U(s,X1 if s in 'SN' else Y1))); out=[(a,0),(b,0),(b,HE+.05)]+([] if s in 'SN' else [((a+b)/2,ZR+.05)])+[(a,HE+.05)]; H_=[np.where(np.abs(h-[0,0])<1e-9,h+[0,.002],h) if h[:,1].min()<=0 else h for h in H_]; sheet(K,f,out,H_,'plaster',h=.55)
        for q,k in OPEN[s]:
            o=KIND[k]; g_=f.at(U(s,q),0); L=arch(o['w'],o['z'],o['h'],o['rise']); cheek(K,g_,L,-.255,-T,'plwall',skip=(0,) if k!='win' else ()); cheek(K,g_,grow(L,-.013),-.001,-.262,'mortar',skip=(0,) if k!='win' else ())
            if k=='win': window2(K,g_,**o,transom=2.30); bx(K,g_,(0,-.345,o['z']+.012),(o['w']+.0,.262,.030),.006,'deckb')
        for q in up:
            g_=f.at(U(s,q),UP['z']); window(K,g_,UP['w'],UP['h'],sash=2,rows=3,casing=.12,shut='slat',case='sand',curt=house.g.choice(['drape','cafe','both']))
            for sg in(-1,1): bx(K,g_,(sg*(UP['w']/2-.012),-.12,UP['h']/2),(.024,.26,UP['h']),0,'plwall')
    # the flat band between the floors, all around
    P=np.array([(X0,Y0),(X1,Y0),(X1,Y1),(X0,Y1)],float); pr=np.array([(-.02,4.06),(.040,4.06),(.052,4.072),(.052,4.165),(.080,4.195),(.080,4.232),(-.02,4.262)]); n=np.array([(-1,-1),(1,-1),(1,1),(-1,1)],float); V=np.array([[(*(p+m*o),z) for o,z in pr] for p,m in zip(P,n)]); k=len(pr); i=np.arange(4*k); r,e=divmod(i,k); K.add(V.reshape(-1,3),np.stack([r*k+e,((r+1)%4)*k+e,((r+1)%4)*k+(e+1)%k,r*k+(e+1)%k],1),'sand',.45)
    # doors: frame, light above, leaves that stand open. Back door closed
    for s in 'SN':
        f=fr(s).at(U(s,AX),0); o=DOOR; L=arch(o['w'],o['z']-.02,o['h']+.02,o['rise']); pth=np.vstack([L[1:],L[:1]]); mold(K,f,pth,[(-.01,-.245),(.050,-.245),(.054,-.240),(.054,-.205),(.040,-.205),(.040,-.172),(.036,-.168),(-.01,-.168)],'door',closed=False); I=grow(L,.044); tr=2.46; bx(K,f,(0,-.207,tr),(o['w']-.08,.085,.085),.006,'door'); bx(K,f,(0,-.158,tr+.030),(o['w']-.08,.030,.024),.008,'door'); G=clip(I,1,tr+.042,1); mold(K,f,G,[(0,-.232),(.030,-.232),(.036,-.226),(.036,-.190),(.030,-.184),(0,-.184)],'door'); G=grow(G,.032)
        for u0,u1 in((-9,-.36),(-.36,0),(0,.36),(.36,9)): g_=G if u0<-8 else clip(G,0,u0,1); g_=g_ if u1>8 else clip(g_,0,u1,-1); fan(K,f,g_,-.208,'glass',tilt=.004)
        for u in(-.36,0,.36): z1=G[:,1].max()-(u*u)*.32-.004; bx(K,f,(u,-.208,(tr+.05+z1)/2),(.026,.030,z1-tr-.05),.005,'door')
        for sg in(-1,1):
            x=AX+sg*(o['w']/2-.056); yy=Y0+.225 if s=='S' else Y1-.225; dr=1 if s=='S' else -1; an=math.radians(house.g.uniform(-3,2))*sg; e=np.array([math.sin(an)*sg*0+math.sin(an),dr*math.cos(an),0.]); un=np.array([-e[1],e[0],0.]); O=np.array([x,yy,FLOOR+.012]); q=Fr(O+un*(.022),un); leaf(K,q,.695,2.255)
            K.box(O+e*.40-un*.0+[0,0,.07],(.012,.46,.12) if False else (.46,.0505,.12),np.stack([e,un,[0,0,1.]],1),.001,'shine')                            # brass plate against shoes
    f=fr('W').at(U('W',GY[1]),0); o=BACKDOOR; L=arch(o['w'],o['z'],o['h'],o['rise']); pth=np.vstack([L[1:],L[:1]]); mold(K,f,pth,[(-.01,-.245),(.050,-.245),(.054,-.240),(.054,-.205),(.040,-.205),(.040,-.172),(.036,-.168),(-.01,-.168)],'door',closed=False); q=f.at(-.445,o['z']+.012,-.175); leaf(K,q,.89,2.10,glass=False); fan(K,f,grow(arch(o['w'],o['z']-.02,o['h']+.02,o['rise']),.02),-.236,'door'); fan(K,f,grow(arch(o['w'],o['z']-.02,o['h']+.02,o['rise']),.02),-.239,'door',-1); bx(K,f,(0,.0,o['z']+.008),(.94,.30,.016),.004,'gran')
    # dark boards in the gables, with a pair of small windows
    for s in 'EW':
        f=fr(s); uc=U(s,YM); zt=lambda u:HE+((Y1-Y0)/2-abs(u-uc))*t-.03; zb=6.62; w=.148; n=int((Y1-Y0)/w); w=(Y1-Y0)/n; a,b=uc-.90,uc+.90; z0,z1=ATT_['z']-.10,ATT_['z']+ATT_['h']+.10
        for i in range(n):
            u0=uc-(Y1-Y0)/2+i*w; u1=u0+w; m_=(u0+u1)/2; tp=lambda u:zt(u)
            if min(tp(u0),tp(u1))<zb+.02: continue
            lowr=[(u0+.002,zb),(u0+.002+w*.25,zb-.030),(m_,zb-.045),(u1-.002-w*.25,zb-.030),(u1-.002,zb)]; j=house.g.normal(0,.0015)
            hit=m_>a and m_<b; tops=[(u1-.002,tp(u1)),(u0+.002,tp(u0))]
            if u0<uc<u1: tops=[(u1-.002,tp(u1)),(uc,tp(uc)),(u0+.002,tp(u0))]
            if not hit: plate(K,f,lowr+tops,.012+j,.036+j,'board',.003)
            else: plate(K,f,lowr+[(u1-.002,z0),(u0+.002,z0)],.012+j,.036+j,'board',.003); plate(K,f,[(u0+.002,z1),(u1-.002,z1)]+tops,.012+j,.036+j,'board',.003)
            if i and not(a<u0<b): z=tp(u0)-.02; bx(K,f,(u0,.044+j,(zb-.01+z)/2),(.042,.018,z-zb+.01),.004,'board')
            elif i:
                for p,q in((zb-.01,z0),(z1,tp(u0)-.02)): bx(K,f,(u0,.044+j,(p+q)/2),(.042,.018,q-p),.004,'board')
        prism(K,f,[(0,zb-.115),(.055,zb-.115),(.070,zb-.095),(.070,zb-.045),(.030,zb+.02),(0,zb+.02)],'u',(uc,0,0),Y1-Y0+.10,'beam')
        for d in(-.40,.40): window(K,f.at(uc+d,ATT_['z'],.036),ATT_['w'],ATT_['h'],sash=1,rows=2,casing=.085,case='trim',box=False,curt='cafe')
    fin(c,'station_walls',K); stones(c,'house')
def hipcut(z): return np.maximum(np.asarray(z,float)-HIP,0)/math.tan(HP)
def roofx(c,name,x0,x1,yc,hw,he,p,ove,ovg,hip=None,chim=(),under=.15,snow=True,down=(),z0=0.,purl=(0,.5,1.),seed_=5,boards='board'):
    """a tiled roof with its ridge along x. hip: height from which the ends lean back"""
    seed(seed_); K=HK(); t,cs,sn=math.tan(p),math.cos(p),math.sin(p); zr=he+hw*t; A,B_=x0-ovg,x1+ovg; L=B_-A; S=(hw+ove)/cs; cut=(lambda z:np.maximum(np.asarray(z,float)-hip,0)/math.tan(HP)) if hip else (lambda z:0*np.asarray(z,float)); ze=he-ove*t
    for sg in(-1,1):
        eu=np.array([-sg*1.,0,0]); es=np.array([0,-sg*cs,sn]); en=np.array([0,sg*sn,cs]); E=np.array([B_ if sg>0 else A,yc+sg*(hw+ove),ze]); Rm=np.stack([eu,es,en],1); nr=int(L/.72); zs=lambda s:ze+np.asarray(s,float)*sn
        for u in np.linspace(.07,L-.07,nr+1):
            m=min(u,L-u); s1=S if not hip or m>cut(zr) else (hip-ze+m*math.tan(HP))/sn-.03; K.box(E+eu*u+es*(s1/2)+en*.075,(.105,s1-.02,.15),Rm,.007,'beam')
            q=E+eu*u+en*.075; K.box(q+es*-.010+en*.0,(.095,.03,.11),Rm,.01,'beam')
        nb=int(S/.168); bw_=S/nb
        for i in range(nb): d=float(cut(zs((i+1)*bw_))); K.box(E+eu*L/2+es*(i+.5)*bw_+en*.163,(L-2*d,bw_-.004,.024),Rm,.003,boards)
        q=lambda u,s:(u>cut(zs(s))+.02)&(u<L-cut(zs(s))-.02)
        if chim: 
            q0=q; q=lambda u,s,q0=q0:q0(u,s)&np.all([~((np.abs((E+eu*u[:,None]+es*s[:,None])[:,0]-cx)<cw/2+.03)&(np.abs((E+eu*u[:,None]+es*s[:,None]+es*.16)[:,1]-cy)<cw/2+.05)) for cx,cy,cw in chim],0)
        tiles(K,E+en*.212,eu,es,en,L,S,'tile',inside=q)
        if snow:
            for s0 in((.62,)+((S*.55,) if S>5 else ())):
                o_=E+es*s0+en*.262; d=float(cut(zs(s0)))
                for h_ in(.050,.128): K.tube(np.array([o_+eu*(.28+d)+en*h_,o_+eu*L/2+en*(h_-.004),o_+eu*(L-.28-d)+en*h_]),.0125,10,m='iron')
                for u in np.arange(.42+d,L-.3-d,.86): K.box(o_+eu*u+en*.060,(.030,.010,.180),Rm,.002,'iron'); K.box(o_+eu*u+es*.085+en*.052,(.024,.200,.007),Rm,0.,'iron')
        K.box(E+eu*L/2-es*.014+en*.085,(L,.026,.20),Rm,.005,'beam'); a=np.linspace(np.pi,2*np.pi,13); g_=E-es*.055+en*.110; pr=np.stack([.072*np.cos(a),.072*np.sin(a)],1); pr=np.vstack([pr,pr[::-1]*.94]); X=np.array([0,sg*1.,0])
        ord_=(0.,L) if sg<0 else (0.,L); fm=[(g_+eu*u+X*.055,X*(1 if sg<0 else 1),np.array([0,0,1.])) for u in(-.02,L+.02)]; K.sweep(pr[::-1],fm,m='zinc')
        for u in(-.018,L+.018): q_=g_+eu*u+X*.055; b_=np.linspace(np.pi,2*np.pi,13); V=np.array([q_+X*.070*math.cos(w)+np.array([0,0,.070*math.sin(w)]) for w in b_]+[q_]); i=np.arange(12); K.add(np.concatenate([V,V]),np.concatenate([np.stack([i,i+1,np.full(12,13),np.full(12,13)],1),np.stack([i+1,i,np.full(12,13),np.full(12,13)],1)+14*0+0]),'zinc')
        for w in a[:1]: K.tube(np.array([g_+eu*u+X*(.055-.076)+[0,0,.004] for u in(-.02,L+.02)]),.007,8,m='zinc'); K.tube(np.array([g_+eu*u+X*(.055+.076)+[0,0,.004] for u in(-.02,L+.02)]),.009,8,m='zinc')
        for u in np.arange(.36,L,.72): q_=g_+eu*u+X*.055; K.tube(np.array([q_+X*.083*math.cos(w)+np.array([0,0,.080*math.sin(w)]) for w in np.linspace(np.pi*.98,2.02*np.pi,11)]),.0045,6,m='zinc')
        for xd in down:                                                             # pipes from the gutter to the ground
            q_=np.array([xd,g_[1]+X[1]*.055,g_[2]-.062]); w=np.array([xd,yc+sg*(hw+.085),q_[2]-.62]); P=np.array([q_+[0,0,.02],q_+[0,0,-.10],w+[0,sg*.03,.16],w,[xd,w[1],z0+.12],[xd,w[1]+sg*.10,z0+.05]]); K.tube(bend(P,.10,8),.046,20,m='zinc'); [K.lathe([xd,w[1],z],[0,0,1],[(0,.046),(0,.054),(.022,.054),(.022,.046)],20,'zinc') for z in np.arange(z0+.9,w[2],1.9)]; [K.box([xd,w[1]-sg*.045,z+.011],(.030,.10,.018),None,.002,'iron') for z in np.arange(z0+.9,w[2],1.9)]; K.lathe(q_+[0,0,-.10],[0,0,1],[(0,.046),(.02,.050),(.09,.062),(.11,.062)],20,'zinc')
    def cap(P,m='tile'):                                                            # half round tiles along an edge
        P=np.asarray(P,float); L_=np.linalg.norm(P[1]-P[0]); d=(P[1]-P[0])/L_; w=np.cross(d,[0,0,1.]); w/=np.linalg.norm(w); u=np.cross(w,d); n=max(int(L_/.335),1); a=np.linspace(-.28,np.pi+.28,13)
        for i in range(n+1):
            if (i+.6)*L_/n>L_+.12: break
            r0,r1=.108,.098; o=house.g.normal(0,.003,3); X_=np.array([[P[0]+o+d*s+w*r*math.cos(b)+u*(.95*r*math.sin(b)-.028) for b in a] for s,r in((i*L_/n-.02,r0),(min(i*L_/n+.38,L_+.10),r1))]); V=np.concatenate([X_.reshape(-1,3),(X_-u*.014).reshape(-1,3)]); k=np.arange(12); K.add(V,np.concatenate([np.stack([k+1,k,13+k,14+k],1),np.stack([k,k+1,27+k,26+k],1),np.stack([k,k+1,27+k,26+k],1)*0+np.stack([k,26+k,27+k,k+1],1)]),m,tc=np.concatenate([X_.reshape(-1,3)]*2))
    zt=zr+.212/cs+.010; dx=float(cut(zr)) if hip else 0.; cap([(A+dx-.02 if not hip else A+dx+.0,yc,zt),(B_-dx+(.02 if not hip else 0),yc,zt)])
    if hip:
        hwh=(zr-hip)/t; Sh=(zr-hip)/math.sin(HP); ch,sh=math.cos(HP),math.sin(HP)
        for sg in(-1,1):
            es=np.array([-sg*ch,0,sh]); en=np.array([sg*sh,0,ch]); eu=np.array([0,sg*1.,0]); xe=B_ if sg>0 else A; E=np.array([xe,yc-sg*hwh,hip]); Rm=np.stack([eu,es,en],1); W=2*hwh; ov=.16; E2=E-es*ov
            nb=int((Sh+ov)/.16); bw_=(Sh+ov)/nb
            for i in range(nb): s=(i+1)*bw_-ov; w=W*(1-max(s,0)/Sh); w>.05 and K.box(E+eu*W/2+es*(s-bw_/2)+en*.163,(w+(.10 if s<=.02 else 0),bw_-.004,.024),Rm,.003,boards)
            tiles(K,E2+en*.212,eu,es,en,W,Sh+ov,'tile',inside=lambda u,s:np.abs(u-W/2)<np.minimum(hwh*(1-(s+.10-ov)/Sh),hwh)+.03); K.box(E2+eu*W/2+en*.085-es*.012,(W+.10,.026,.17),Rm,.005,'beam'); [K.box(E2+eu*u+es*.35+en*.075,(.09,.72,.13),Rm,.007,'beam') for u in(.12,W/2,W-.12)]
            for d in(-1,1): p0=np.array([xe+sg*ov*ch,yc+d*(hwh+ov*0),hip-ov*sh*.55]); cap([p0+np.array([0,0,.212/cs+.03]),np.array([xe-sg*dx,yc,zt])])
    # purlins that carry the overhang, on stepped consoles; carved boards at the gable edge
    for sg in(-1,1):
        xw=x1 if sg>0 else x0; f=Fr((xw,yc,0),(sg*1.,0,0))
        for q in purl:
            for d in((1,) if q==0 else(-1,1)):
                y=d*q*hw*(1. if q<1 else .985); zt_=he+(hw-abs(y))*t-(.0 if q else .06); hh=.24; u=y*f.ux[1]; e=(ovg-.16 if not(hip and q==0) else max(ovg-dx-.10,.15)); A_=lambda ex,r,zz,h_:[(-.6,zz-h_),(ex-r,zz-h_)]+[(ex-r+r*math.sin(b),zz-h_+r-r*math.cos(b)) for b in np.linspace(.2,np.pi/2,6)]+[(ex,zz),(-.6,zz)]
                prism(K,f,A_(e,.13,zt_-.01,hh),'u',(u,0,0),.20,'beam')
                if ovg>.9 and not(hip and q==0): z_=zt_-.01-hh; [prism(K,f,A_(ovg*l_,.12,z_-j*.17,.17),'u',(u,0,0),.18,'beam') for j,l_ in enumerate((.66,.38))]
        for d in(-1,1):
            es=np.array([0,-d*cs,sn]); en=np.array([0,d*sn,cs]); E=np.array([xw+sg*(ovg+.012),yc+d*(hw+ove),ze]); Sg=S if not hip else (hip-ze)/sn+.10; n=int(Sg/.02); s=np.linspace(0,Sg,n); wave=.028*np.abs(np.sin(np.pi*s/.155))
            for o_,lo,hi__,th in((0.,-.07,.235,.030),(.024,.10,.262,.022)):
                L_=[]
                for oo in(o_-th/2,o_+th/2):
                    for zz in((lo+(wave if o_==0 else 0*s)),np.full(n,hi__)): L_.append(E+es*s[:,None]+en*np.asarray(zz)[:,None]+f.un*oo)
                v=np.vstack(L_); i=np.arange(n-1); A1,B1,C1,D1=0,n,2*n,3*n; q=np.concatenate([np.stack([C1+i,C1+i+1,D1+i+1,D1+i],1),np.stack([A1+i+1,A1+i,B1+i,B1+i+1],1),np.stack([A1+i,A1+i+1,C1+i+1,C1+i],1),np.stack([B1+i+1,B1+i,D1+i,D1+i+1],1),[[A1,C1,D1,B1],[A1+n-1,B1+n-1,D1+n-1,C1+n-1]]]); hand_=np.dot(np.cross(es,en),f.un)>0; K.add(v,q if hand_ else q[:,::-1],'beam',tc=np.tile(np.stack([s,0*s,0*s],1),(4,1))+[*house.g.uniform(0,50,2),0])
    for cx,cy,cw in chim: chimney(K,cx,cy,he+(hw-abs(cy-yc))*t-.35,(zr-(he+(hw-abs(cy-yc))*t))+1.15,cw)
    return fin(c,name,K)
def roof(c): roofx(c,'station_tiles',X0,X1,YM,(Y1-Y0)/2,HE,PITCH,OVE,OVG,hip=HIP,chim=((5.17,12.42,.60),(-1.9,8.75,.55)),down=(X0+.32,X1-.32),z0=.02)
# ---- the roof over the platform
def shelter(c):
    seed(21); K=HK(); W=CX1-CX0; m=(CX0+CX1)/2; th=math.atan2(CZ1-CZ0,CY1-CY0); cs,sn=math.cos(th),math.sin(th); eu=np.array([1.,0,0]); es=np.array([0,cs,sn]); en=np.array([0,-sn,cs]); Rm=np.stack([eu,es,en],1); E=np.array([CX0,CY0,CZ0]); S=(CY1-CY0)/cs; f=Fr((0,Y0,0),(0,-1,0))
    # purlins, rafters, boards, metal sheet with standing seams
    for y,h_,w_ in((CY0+.20,.20,.16),(CY0+1.42,.18,.14),(CY1-.08,.18,.14)): K.box((m,y,float(canopy(y))-.115-h_/2),(W-.30,w_,h_),None,.010,'beam')
    for x in np.linspace(CX0+.08,CX1-.08,int(W/.70)+1): K.box(E+eu*(x-CX0)+es*(S/2)-en*.052,(.085,S,.115),Rm,.006,'beam'); q=E+eu*(x-CX0)-en*.052; K.box(q-es*.02,(.075,.05,.08),Rm,.012,'beam')
    nb=int(S/.118); bw_=S/nb
    for i in range(nb): K.box(E+eu*W/2+es*(i+.5)*bw_+en*.017,(W,bw_-.003,.022),Rm,.003,'deckb')
    n=int(W/.52); r=house.g
    for i in range(n): X=np.zeros((9,5,3)); s,u=np.meshgrid(np.linspace(-.03,S-.01,9),np.linspace(i*W/n,(i+1)*W/n,5),indexing='ij'); X=E+eu*u[...,None]+es*s[...,None]+en*(.034+.0022*np.sin(s*2.1+i*1.7)*np.sin((u-i*W/n)/(W/n)*np.pi)+.0012*np.sin(s*7+i))[...,None]; K.grid(X,'zinc')
    for i in range(n+1): K.box(E+eu*(i*W/n)+es*(S/2-.02)+en*.048,(.008,S-.0,.030),Rm,.002,'zinc')
    K.box(E+eu*W/2-es*.020+en*.0275,(W+.004,.030,.012),Rm,.002,'zinc')
    K.box((m,CY1-.012,CZ1+.075),(W,.010,.12),None,.002,'zinc'); K.box((m,CY1-.05,CZ1+.028),(W,.10,.010),Rm,.002,'zinc')
    # valance with a carved lower edge, gutter, two pipes
    u=np.linspace(W/2,-W/2,int(W/.0125)); lo=.045*np.abs(np.sin(np.pi*u/.15))**.8; K_=Fr((m,CY0-.030,CZ0),(0,-1,0)); strip(K,K_,u,-.245+lo,.055,0.,.022,'deckb'); strip(K,K_,[W/2,-W/2],-.02,.050,.020,.020,'deckb'); strip(K,K_,[W/2,-W/2],-.135,-.105,.016,.012,'deckb')
    for x,sg in((CX0,-1),(CX1,1)):
        g_=Fr((x+sg*.016,0,0),(sg*1.,0,0)); yy=np.linspace(CY0,CY1,int((CY1-CY0)/.0125)); lo=.045*np.abs(np.sin(np.pi*(yy-CY0)/.15))**.8; z=canopy(yy); uu=yy*g_.ux[1]; o=np.argsort(-uu); strip(K,g_,uu[o],(z-.245+lo)[o],(z+.045)[o],0.,.022,'deckb')
    a=np.linspace(np.pi,2*np.pi,13); pr=np.stack([.066*np.cos(a),.066*np.sin(a)],1); pr=np.vstack([pr,pr[::-1]*.94]); q=np.array([CX0,CY0-.115,CZ0+.045]); X=np.array([0,-1.,0]); K.sweep(pr,[(q+eu*u,X,np.array([0,0,1.])) for u in(W+.03,-.03)],m='zinc'); [K.tube(np.array([q+eu*u+X*d for u in(-.03,W+.03)]),.0075,8,m='zinc') for d in(-.070,.070)]; [K.tube(np.array([q+eu*x+X*.075*math.cos(w)+np.array([0,0,.073*math.sin(w)]) for w in np.linspace(np.pi,2*np.pi,9)]),.004,6,m='zinc') for x in np.arange(.35,W,.70)]
    for x in(CX0+.10,CX1-.10): p=np.array([x,CY0-.115,CZ0-.02]); xw=X0+.10 if x<0 else X1-.10; P=np.array([p,p-[0,0,.10],[x,CY0+.25,CZ0-.42],[xw,Y0-.14,3.10],[xw,Y0-.14,.35],[xw,Y0-.22,.10]]); K.tube(bend(P,.14,8),.038,18,m='zinc'); [K.box((xw,Y0-.08,z),(.026,.12,.016),None,.002,'iron') for z in(.95,2.4)]
    # the brackets: post on the wall over a stone, tie beam, bent brace
    for k,x in enumerate(BR):
        z=lambda y:float(canopy(y))-.115-.18; bay=k>=4; ye=CY0+.05; g_=Fr((x,0,0),(1.,0,0))                                # u of g_ runs to -y
        P=[(-(Y0-.0),z(Y0)-.02),(-(Y0-.0),z(Y0)-.19),(-ye-.02,z(ye)-.21),(-ye,z(ye)-.17),(-ye,z(ye)-.03)]; P=[(-Y0,z(Y0)-.19),(-ye-.04,z(ye)-.20),(-ye,z(ye)-.15),(-ye,z(ye)-.01),(-Y0,z(Y0)-.01)]; plate(K,g_,P,-.065,.065,'beam',.008)
        if bay: continue
        K.box((x,Y0-.075,(1.98+z(Y0)-.19)/2),(.150,.150,z(Y0)-.19-1.98),None,.010,'beam'); t=np.linspace(0,1,15); c0,c1,c2=np.array([Y0-.15,2.16]),np.array([Y0-.42,3.02]),np.array([CY0+.72,z(CY0+.72)-.18]); q=(1-t)[:,None]**2*c0+2*(t*(1-t))[:,None]*c1+t[:,None]**2*c2; d=np.gradient(q,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True); nn=np.stack([-d[:,1],d[:,0]],1); w=.066-.010*np.sin(np.pi*t); A_,B2=q+nn*w[:,None],q-nn*w[:,None]; A_[0],B2[0]=c0+[.02,-.10],c0+[.02,.08]
        lp=np.concatenate([A_,B2[::-1]]); lp=np.c_[-lp[:,0],lp[:,1]]; ar=(lp[:,0]*np.roll(lp[:,1],-1)-np.roll(lp[:,0],-1)*lp[:,1]).sum(); plate(K,g_,lp if ar>0 else lp[::-1],-.050,.050,'beam',.008); [K.cyl((x-.0755,Y0-.075,zz),(x+.0755,Y0-.075,zz),.014,12,m='iron') for zz in(2.25,3.25)]
        for j,(l,h0,h1) in enumerate(((.235,1.84,1.98),(.190,1.74,1.84),(.120,1.66,1.74))): K.box((x,Y0-l/2+.02,(h0+h1)/2),(.215-.03*j,l+.04,h1-h0-.004),None,.012,'dress',.4)
    fin(c,'station_shelter',K)
# ---- the hall
def tilefloor(K,x0,x1,y0,y1,z,p=.155):
    """eight-cornered tiles with small dark squares between them, every one laid by hand"""
    r=house.g; nx,ny=int(round((x1-x0)/p)),int(round((y1-y0)/p)); px,py=(x1-x0)/nx,(y1-y0)/ny; K.add([(x0,y0,z-.0022),(x1,y0,z-.0022),(x1,y1,z-.0022),(x0,y1,z-.0022)],[[0,1,2,3]],'joint',.5); X,Y=np.meshgrid(x0+(np.arange(nx)+.5)*px,y0+(np.arange(ny)+.5)*py); X,Y=X.ravel(),Y.ravel(); I,J=np.meshgrid(np.arange(nx),np.arange(ny)); edge=((I==0)|(J==0)|(I==nx-1)|(J==ny-1)).ravel()
    def lay(C,ring,a,b=.0022):
        n=len(C); k=len(ring); tl=r.normal(0,.0022,(n,2)); h=r.normal(0,.00035,n); s=1+r.normal(0,.0015,n); o=[]
        for sc,dz in((1.-b*1.3/np.abs(ring).max(),0.),(1.-b*1.3/np.abs(ring).max(),0.),(1.,-b*.5),(1.,-.007)):          # the top has corners of its own, so it stays flat in the light
            q=ring[None]*(s[:,None,None]*sc); o.append(np.concatenate([C[:,None]+q,(z+h[:,None]+dz+(q*tl[:,None]).sum(2))[...,None]],2))
        v=np.concatenate(o,1).reshape(-1,3); base=np.arange(n)[:,None,None]*4*k; i=np.arange(k); top=np.array([[0,j,j+1,j+1] for j in range(1,k-1)]); q=np.concatenate([top,np.stack([2*k+i,2*k+(i+1)%k,k+(i+1)%k,k+i],1),np.stack([3*k+i,3*k+(i+1)%k,2*k+(i+1)%k,2*k+i],1)]); K.add(v,(base+q[None]).reshape(-1,4),'floor',np.repeat(a,4*k))
    c=.036; hx,hy=px/2-.0012,py/2-.0012; ring=np.array([(-hx+c,-hy),(hx-c,-hy),(hx,-hy+c),(hx,hy-c),(hx-c,hy),(-hx+c,hy),(-hx,hy-c),(-hx,-hy+c)]); C=np.c_[X,Y]; lay(C[~edge],ring,r.uniform(0,.46,(~edge).sum())); sq=np.array([(-hx,-hy),(hx,-hy),(hx,hy),(-hx,hy)]); lay(C[edge],sq,r.uniform(.55,1,edge.sum())); X,Y=np.meshgrid(x0+np.arange(1,nx)*px,y0+np.arange(1,ny)*py); inn=((X>x0+px*1.5)&(X<x1-px*1.5)&(Y>y0+py*1.5)&(Y<y1-py*1.5)).ravel(); d=c-.0018; lay(np.c_[X.ravel(),Y.ravel()][inn],np.array([(-d,0),(0,-d),(d,0),(0,d)]),r.uniform(.55,1,inn.sum()))
    e=.0016; ex,ey=(x1-x0)-px,(y1-y0)-py; m_=np.arange(2,nx-1)*px+x0; n_=np.arange(2,ny-1)*py+y0; T_=np.array([(-d,e),(d,e),(0,d)]); Q=np.array([(e,e),(d-e,e),(e,d-e)])          # halves and quarters of the dark squares where the field meets the border
    for a_,P_ in((0,np.c_[m_,np.full(len(m_),y0+py)]),(1,np.c_[np.full(len(n_),x0+ex),n_]),(2,np.c_[m_,np.full(len(m_),y0+ey)]),(3,np.c_[np.full(len(n_),x0+px),n_])):
        R_=np.array(((1,0),(0,1)) if a_==0 else ((0,-1),(1,0)) if a_==1 else ((-1,0),(0,-1)) if a_==2 else ((0,1),(-1,0)),float); t_=T_@R_.T; g_=t_.mean(0); lay(P_+g_,t_-g_,r.uniform(.55,1,len(P_)),.0014)
        c_=np.array([(x0+px,y0+py),(x0+ex,y0+py),(x0+ex,y0+ey),(x0+px,y0+ey)][a_]); t_=Q@R_.T; g_=t_.mean(0); lay((c_+g_)[None],t_-g_,r.uniform(.55,1,1),.0014)
def wains(K,f,u0,u1,z0=FLOOR,h=1.30,m='panel'):
    n=max(int(round((u1-u0)/.094)),1); w=(u1-u0)/n
    for i in range(n): bx(K,f,(u0+(i+.5)*w,.008+house.g.normal(0,.0004),z0+h/2),(w-.0012,.016,h),.0045,m)
    bx(K,f,((u0+u1)/2,.018,z0+.065),(u1-u0,.024,.130),.006,m); bx(K,f,((u0+u1)/2,.022,z0+h+.006),(u1-u0,.050,.030),.009,m); bx(K,f,((u0+u1)/2,.018,z0+h-.030),(u1-u0,.022,.040),.010,m)
INNER=dict(S=((0,HY0,0),(0,1,0)),N=((0,HY1,0),(0,-1,0)),W=((HX0,0,0),(1,0,0)),E=((HX1,0,0),(-1,0,0)))
def inner(s): return Fr(*INNER[s])
def IU(s,q): return -q if s in 'NW' else q                                             # x or y of the station -> u of the inner frame
CTR=(8.80,11.40); PRIV=7.52; BREAST=(12.05,12.80)                                                           # the ticket counter in the east wall, the door to the office
def hall(c):
    seed(31); K=HK(); tilefloor(K,HX0,HX1,HY0,HY1,FLOOR)
    for s in 'SNWE':
        f=inner(s); a,b=sorted((IU(s,HX0 if s in 'SN' else HY0),IU(s,HX1 if s in 'SN' else HY1))); H_=[]; busy=[]
        for q,k in(OPEN[s] if s in 'SN' else []):
            o=KIND[k]
            if not HX0<q<HX1: continue
            u=IU(s,q); L=arch(o['w'],o['z'] if k=='win' else FLOOR+.002,o['h'],o['rise'])+[u,0]; H_.append(L); mold(K,f,L if k=='win' else np.vstack([L[1:],L[:1]]),[(-.085,0),(-.085,.012),(-.075,.022),(-.030,.024),(-.018,.016),(-.004,.014),(.0015,.008),(.0015,-.01)][::-1],'panel',closed=k=='win'); w=o['w']/2+(.02 if k=='win' else .09); busy.append((u-w,u+w,k))
            if k=='win': bx(K,f,(u,.045,o['z']-.012),(o['w']+.22,.13,.030),.010,'panel')
        if s=='E': H_+=[np.array([(CTR[0],FLOOR+.002),(CTR[1],FLOOR+.002),(CTR[1],2.72),(CTR[0],2.72)]),np.array([(PRIV-.43,FLOOR+.002),(PRIV+.43,FLOOR+.002),(PRIV+.43,2.26),(PRIV-.43,2.26)])]; busy+=[(CTR[0]-.02,CTR[1]+.02,'door'),(PRIV-.51,PRIV+.51,'door')]
        sheet(K,f,[(a,FLOOR),(b,FLOOR),(b,CEIL),(a,CEIL)],H_,'plwall',h=.8); x=a; [cheek(K,f,h,0,-PART,'plwall',skip=(0,)) for h in(H_ if s=='E' else [])]
        for u0,u1,k in sorted(busy):
            if k=='door': wains(K,f,x,u0); x=u1
            else: wains(K,f,x,u0); wains(K,f,u0,u1,h=.85); x=u1
        wains(K,f,x,b)
    n=int((HX1-HX0)/.122); w=(HX1-HX0)/n
    for i in range(n): K.box((HX0+(i+.5)*w,(HY0+HY1)/2,CEIL+.010),(w-.001,HY1-HY0,.020),None,.0035,'ceil')
    K.add([(HX0,HY0,CEIL+.0195),(HX0,HY1,CEIL+.0195),(HX1,HY1,CEIL+.0195),(HX1,HY0,CEIL+.0195)],[[0,1,2,3]],'ceil',.5)
    for x in(AX-2.05,AX+2.05): K.box((x,(HY0+HY1)/2,CEIL-.085),(.16,HY1-HY0,.17),None,.010,'ceil'); [K.box((x,y,CEIL-.215),(.13,.24,.10),None,.02,'ceil') for y in(HY0+.12,HY1-.12)]
    F=Fr((0,0,0),(0,1.,0)); P=np.array([(HX0,HY0),(HX1,HY0),(HX1,HY1),(HX0,HY1)]); pr=np.array([(0,CEIL-.135),(.012,CEIL-.135),(.020,CEIL-.110),(.040,CEIL-.085),(.050,CEIL-.050),(.078,CEIL-.030),(.080,CEIL),(0,CEIL)]); n_=np.array([(1,1),(-1,1),(-1,-1),(1,-1)]); V=np.array([[(*(p+m*o),z) for o,z in pr] for p,m in zip(P,n_)]); k=len(pr); i=np.arange(4*k); r,e=divmod(i,k); K.add(V.reshape(-1,3),np.stack([r*k+e,r*k+(e+1)%k,((r+1)%4)*k+(e+1)%k,((r+1)%4)*k+e],1),'ceil',.5)
    # chimney breast behind the stove, skirting and cornice run round it
    a,b=BREAST; xb=HX1-.22; K.box(((xb+HX1)/2,(a+b)/2,(FLOOR+CEIL)/2),(HX1-xb,b-a,CEIL-FLOOR),None,.006,'plwall',.5); W_=np.array([(HX1,a),(xb,a),(xb,b),(HX1,b)]); o_=np.array([(0,-1),(-1,-1),(-1,1),(0,1)],float)
    for q_,m in((pr,'ceil'),(np.array([(0,FLOOR),(.018,FLOOR),(.018,FLOOR+.112),(.010,FLOOR+.128),(0,FLOOR+.130)]),'panel')): V=np.array([[(*(p+w*o),z) for o,z in q_] for p,w in zip(W_,o_)]); k=len(q_); [K.add(V[j:j+2].reshape(-1,3),[[e,(e+1)%k,k+(e+1)%k,k+e] for e in range(k)],m,.5) for j in range(3)]
    # the counter: panels, broad top, frame with two windows, brass bars
    f=inner('E'); a,b=CTR; ct=FLOOR+1.02; bx(K,f,((a+b)/2,.10,FLOOR+.06),(b-a+.04,.36,.12),.006,'oak'); bx(K,f,((a+b)/2,.075,(FLOOR+ct)/2),(b-a,.27,ct-FLOOR-.02),.004,'oak'); n=5; w=(b-a)/n
    for i in range(n):
        u0,u1=a+i*w,a+(i+1)*w; q=np.array([(u0+.075,FLOOR+.21),(u1-.075,FLOOR+.21),(u1-.075,ct-.13),(u0+.075,ct-.13)]); g_=f.at(0,0,.212)
        for (p0,p1,z0,z1) in((u0,u0+.075,FLOOR+.12,ct-.04),(u1-.075,u1,FLOOR+.12,ct-.04),(u0+.075,u1-.075,ct-.13,ct-.04),(u0+.075,u1-.075,FLOOR+.12,FLOOR+.21)): bx(K,f,((p0+p1)/2,.222,(z0+z1)/2),(p1-p0,.024,z1-z0),.0025,'oak')
        mold(K,g_,q,[(-.001,0),(.020,0),(.016,.012),(.006,.020),(-.010,.028),(-.010,.022)],'oak'); fielded(K,g_,grow(q,.022),-.001,.012,.030,'oak')
    bx(K,f,((a+b)/2,.055,ct-.004),(b-a+.10,.64,.046),.014,'oak'); bx(K,f,((a+b)/2,.330,ct-.050),(b-a+.04,.03,.045),.010,'oak'); xo=-.055; top=2.42; mid=(a+b)/2
    for u in(a+.045,mid,b-.045): bx(K,f,(u,xo,(ct+top)/2),(.090,.095,top-ct),.008,'oak'); bx(K,f,(u,xo+.052,top-.06),(.110,.014,.10),.006,'oak'); bx(K,f,(u,xo+.052,ct+.08),(.110,.014,.12),.006,'oak')
    bx(K,f,(mid,xo,top+.075),(b-a,.110,.150),.006,'oak'); bx(K,f,(mid,xo+.010,top+.165),(b-a+.02,.180,.030),.010,'oak'); bx(K,f,(mid,xo+.03,top+.192),(b-a+.03,.230,.026),.010,'oak'); bx(K,f,(mid,xo,top+.255),(b-a,.12,.10),.004,'oak'); words(K,f,'TICKETS',.082,mid,top+.034,xo+.0565,'shine',space=1.25)
    for u0,u1 in((a+.09,mid-.045),(mid+.045,b-.09)):
        w=u1-u0; m_=(u0+u1)/2; zb,zt=ct+.02,top; r=w/2; zs=zt-.30; n=16; t=np.linspace(0,np.pi,n+1); A=np.array([(u0,zt),(u0,zs-.02)]+[(m_-r*math.cos(x),zs-.02+.26*math.sin(x)) for x in t]+[(u1,zs-.02),(u1,zt)])      # carved spandrel above the glass
        v=[(m_-r*math.cos(x),zs-.02+.26*math.sin(x)) for x in t]; V=np.concatenate([np.c_[np.array(v)[:,0],np.full(n+1,o),np.array(v)[:,1]] for o in(xo+.018,xo-.018)]+[np.c_[np.array(v)[:,0],np.full(n+1,o),np.full(n+1,zt+.01)] for o in(xo+.018,xo-.018)]); i=np.arange(n); N=n+1; K.add(f.pts(V),np.concatenate([np.stack([2*N+i,2*N+i+1,i+1,i],1),np.stack([N+i,N+i+1,3*N+i+1,3*N+i],1),np.stack([i,i+1,N+i+1,N+i],1)]),'oak',tc=np.c_[V[:,0],V[:,2],V[:,1]])
        zg=ct+.62; gl=np.array([(u0,zg),(u1,zg)]+v[::-1]); fan(K,f,gl,xo,'glass',tilt=.002); K.tube(np.array([f.p(u0,xo,zg),f.p(u1,xo,zg)]),.011,14,m='shine'); K.tube(np.array([f.p(u0,xo,ct+.040),f.p(u1,xo,ct+.040)]),.008,12,m='shine'); hw,hh=.19,.235
        for u in np.linspace(u0+.045,u1-.045,int(w/.064)): z0=ct+.04 if abs(u-m_)>hw else ct+.04+hh+math.sqrt(max(hw*hw-(u-m_)**2,0))*.55; K.cyl(f.p(u,xo,z0),f.p(u,xo,zg),.0052,12,m='shine')
        q=np.array([f.p(m_-hw,xo,ct+.04),f.p(m_-hw,xo,ct+.04+hh)]+[f.p(m_-hw*math.cos(x),xo,ct+.04+hh+hw*.55*math.sin(x)) for x in np.linspace(0,np.pi,13)[1:-1]]+[f.p(m_+hw,xo,ct+.04+hh),f.p(m_+hw,xo,ct+.04)]); K.tube(q,.0085,14,m='shine'); K.lathe(f.p(m_,xo+.17,ct+.0185),[0,0,1],[(0,0),(0,.105),(.004,.108),(.005,.10),(.002,.085),(.0015,0)],40,'shine')
    # the door to the office, closed
    L=np.array([(PRIV-.43,FLOOR),(PRIV+.43,FLOOR),(PRIV+.43,2.26),(PRIV-.43,2.26)]); mold(K,f,np.vstack([L[1:],L[:1]]),[(-.085,0),(-.085,.012),(-.075,.022),(-.030,.024),(-.018,.016),(-.004,.014),(.0015,.008),(.0015,-.08),(.03,-.08),(.03,-.10),(-.02,-.10)][::-1],'panel',closed=False); q=f.at(PRIV-.40,FLOOR+.008,-.030); leaf(K,q,.80,2.06,glass=False,m='panel')
    bx(K,f,(PRIV,-.022,FLOOR+1.62),(.300,.004,.085),.0015,'enamb'); words(K,f,'PRIVATE',.040,PRIV,FLOOR+1.600,-.0193,'enamw',space=1.1); [screw(K,f.p(PRIV+d,-.0195,FLOOR+1.62),f.un,.0045) for d in(-.137,.137)]
    for s in 'SN': g_=inner(s); bx(K,Fr((AX,Y0+.10 if s=='S' else Y1-.10,0),SIDES[s][1]),(0,-.12,FLOOR-.008),(1.48,.62,.020),.004,'gran')
    fin(c,'station_inside',K)
