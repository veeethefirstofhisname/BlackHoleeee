"""signal box of the old station master (glazed bay with its levers) and the ticket office behind it. Both are seen only through glass: from the platform, from the square and through the ticket window. In the frame of the station"""
from st_station_kit import *; from st_station_house import CTR,PRIV; from st_station_things import own,pic,quads2,ring,bar,side,screw,card,shade,case
RX0,RX1=HX1+PART,X1-T; SILL,HEAD=.945,2.90
def glazing(K,f,u0,u1,z0,z1,nu,nz,m='paint',o=0.):
    """a framed field of small panes, right from both sides"""
    L=np.array([(u0,z0),(u1,z0),(u1,z1),(u0,z1)]); mold(K,f,L,[(-.004,o-.030),(.034,o-.030),(.040,o-.024),(.046,o-.010),(.046,o+.010),(.040,o+.024),(.034,o+.030),(-.004,o+.030)],m); a,b,c,d=u0+.044,u1-.044,z0+.044,z1-.044
    for i in range(1,nu): bx(K,f,(a+(b-a)*i/nu,o,(c+d)/2),(.022,.036,d-c),.006,m)
    for j in range(1,nz): bx(K,f,((a+b)/2,o,c+(d-c)*j/nz),(b-a,.034,.022),.006,m)
    for i in range(nu):
        for j in range(nz): fan(K,f,[(a+(b-a)*i/nu,c+(d-c)*j/nz),(a+(b-a)*(i+1)/nu,c+(d-c)*j/nz),(a+(b-a)*(i+1)/nu,c+(d-c)*(j+1)/nz),(a+(b-a)*i/nu,c+(d-c)*(j+1)/nz)],o,'glass',tilt=.0035)
def bay(K):
    """the timber frame of the bay with its windows"""
    w=.105; xa,xb,ya=BX0-.035,BX1+.035,BY-.035; sx_=(BX0+.20,BX1-.20); F=dict(S=(Fr((0,ya,0),(0,-1.,0)),-xb,-xa),W=(Fr((xa,0,0),(-1.,0,0)),ya,Y0),E=(Fr((xb,0,0),(1.,0,0)),-Y0,-ya))
    for s,(f,u0,u1) in F.items():
        bx(K,f,((u0+u1)/2,-.050,SILL+.050),(u1-u0+(0 if s=='S' else 0),.130,.100),.008,'paint'); bx(K,f,((u0+u1)/2,.006,SILL+.012),(u1-u0+.05,.085,.030),.008,'paint'); bx(K,f,((u0+u1)/2,-.050,HEAD+.055),(u1-u0,.115,.130),.008,'paint'); bx(K,f,((u0+u1)/2,.016,HEAD+.112),(u1-u0+.07,.050,.045),.010,'paint'); n=3 if s=='S' else 2; us=np.linspace(u0+w/2,u1-w/2,n+1)
        for u in us[1:-1]: bx(K,f,(u,-.050,(SILL+HEAD)/2+.05),(.080,.105,HEAD-SILL-.08),.007,'paint'); bx(K,f,(u,.006,(SILL+HEAD)/2+.05),(.034,.020,HEAD-SILL-.10),.006,'paint')
        for i in range(n): a,b=us[i]+(.052 if i==0 else .040),us[i+1]-(.052 if i==n-1 else .040); glazing(K,f,a,b,SILL+.100,HEAD-.008,3 if s=='S' else 2,4,o=-.050)
    for x in(xa+.0525,xb-.0525): K.box((x,ya+.0525,(SILL+HEAD)/2+.05),(w,w,HEAD-SILL-.02),None,.010,'paint'); K.box((x,Y0-.045,(SILL+HEAD)/2+.05),(w,.09,HEAD-SILL-.02),None,.006,'paint')
    K.box(((xa+xb)/2,(ya+Y0)/2-.03,HEAD+.150),(xb-xa+.18,Y0-ya+.10,.030),None,.004,'zinc'); K.box(((xa+xb)/2,(ya+Y0)/2,HEAD+.120),(xb-xa-.02,Y0-ya-.02,.020),None,0,'deckb')
    for i in range(int((xb-xa)/.118)): K.box((xa+.06+(i+.5)*.1175,(ya+Y0)/2+.03,HEAD+.104),(.1165,Y0-ya-.06,.016),None,.003,'ceil')            # boards of the ceiling
    for s,(f,u0,u1) in F.items():                                                     # low boarding inside, a broad sill of oak
        fan(K,f,[(u0+.02,FLOOR-.01),(u1-.02,FLOOR-.01),(u1-.02,SILL),(u0+.02,SILL)],-.2805,'dark',0); e0,e1=(.1,.1) if s=='S' else (.1,-.03) if s=='W' else (-.03,.1); l=u1-u0-e0-e1; n=int(l/.09); [bx(K,f,(u0+e0+(i+.5)*l/n,-.290,(FLOOR+SILL)/2),(l/n-.0015,.016,SILL-FLOOR),.004,'panel') for i in range(n)]; bx(K,f,((u0+e0*.7+u1-e1*.7)/2,-.205,SILL-.012),(u1-u0-(e0+e1)*.7,.215,.034),.010,'oak')
    for x in(sx_[0]-.030,sx_[1]+.030): K.box((x,Y0-.004,(FLOOR+HEAD+.09)/2),(.100,.020,HEAD+.09-FLOOR),None,.004,'panel')                 # covers the joint between bay and wall
def levers(K):
    """the frame with eight levers: four for signals (red), four for points (blue). One stands behind it and looks at the track"""
    y0=4.98; X=[6.30+.258*i for i in range(8)]; K.box((7.20,y0,FLOOR+.045),(2.16,.52,.090),None,.010,'grey'); K.box((7.20,y0,FLOOR+.240),(2.10,.30,.300),None,.012,'grey'); [K.lathe((7.20+x,y0+s*.215,FLOOR+.090),(0,0,1),[(0,.018),(.012,.018),(.016,.012),(.018,0)],6,'steel') for x in(-1.0,-.34,.34,1.0) for s in(-1,1)]; own('ink_',lambda:MAT['black'])
    for i,x in enumerate(X):
        q=[(y0+.235*math.cos(a),FLOOR+.345+.235*math.sin(a)) for a in np.linspace(.12,math.pi-.12,26)]
        for s in(-.040,.040): bar(K,side(x+s),q,.012,.030,'grey',b=.002); [K.box((x+s,y0+d,FLOOR+.36),(.012,.030,.10),None,.002,'grey') for d in(-.228,.228)]
        back=i in(2,6); an=math.radians(27 if back else -13); d=np.array([0,math.sin(an),math.cos(an)]); n=np.array([0,d[2],-d[1]]); R=np.stack([[1.,0,0],n,d],1); p=np.array([x,y0,FLOOR+.33]); m='red' if i in(0,1,6,7) else 'bluep'; K.box(p+d*.400,(.014,.052,.800),R,.004,m); K.box(p+d*.855,(.012,.040,.130),R,.004,'chrome'); K.lathe(p+d*.900,d,[(0,.0),(0,.0135),(.010,.0165),(.080,.0185),(.150,.0165),(.166,.0185),(.180,.0150),(.188,0)],20,'chrome')
        K.tube(np.array([p+d*.30+n*.034,p+d*.80+n*.036,p+d*.90+n*.044,p+d*1.02+n*.050]),[.0045,.0045,.0050,.0050],10,m='chrome'); [K.box(p+d*k+n*.030,(.020,.024,.020),R,.003,'grey') for k in(.32,.72)]; f=Fr(p+d*.60+n*.0275,n); f.R=np.stack([np.cross(n,d),n,d],1); a=np.arange(28)*2*np.pi/28; pl=np.c_[.0290*np.cos(a),.036*np.sin(a)]; plate(K,f,pl,0,.0022,'enamw',.0006); words(K,f,str(i+1),.034,0,-.017,.0026,'ink_')
    K.box((7.20,y0-.255,FLOOR+.46),(2.10,.030,.10),None,.004,'grey')
def telephone(K,f):
    """wall telephone: oak box, two bells, mouthpiece, receiver on its hook, crank"""
    bx(K,f,(0,.010,0),(.230,.020,.560),.006,'oak'); bx(K,f,(0,.085,.020),(.190,.135,.250),.006,'oak'); bx(K,f,(0,.155,.020),(.205,.012,.265),.005,'oak'); bx(K,f,(0,.080,-.165),(.210,.150,.022),.006,'oak'); [K.lathe(f.p(d,.022,.205),f.un,[(0,.008),(.014,.008),(.016,.036),(.026,.034),(.036,.022),(.040,.0)],28,'shine') for d in(-.044,.044)]; K.lathe(f.p(0,.022,.170),f.un,[(0,.004),(.028,.004),(.030,.007),(.036,0)],12,'shine'); q=f.p(0,.160,.060); K.lathe(q,f.un,[(0,.030),(.010,.028),(.020,.016),(.055,.013),(.064,.022),(.095,.036),(.098,.034),(.070,.016),(.068,0)],28,'black')
    K.tube(np.array([f.p(.100,.085,.090),f.p(.135,.085,.092),f.p(.150,.085,.105)]),.005,10,m='shine'); K.lathe(f.p(.146,.085,.110),(0,0,-1),[(-.012,.0),(-.010,.012),(.010,.0145),(.060,.0135),(.110,.016),(.140,.030),(.150,.031),(.152,.026),(.146,0)],24,'black'); K.tube(spl(np.array([f.p(.146,.085,.098-.150+.150),f.p(.150,.09,-.10),f.p(.110,.12,-.25),f.p(.03,.10,-.22),f.p(.0,.08,-.176)]),30),.0038,8,m='rope'); K.tube(np.array([f.p(-.096,.085,.02),f.p(-.130,.085,.02),f.p(-.132,.085,-.030)]),.005,10,m='shine'); K.lathe(f.p(-.132,.085,-.028),-f.ux,[(0,.007),(.030,.009),(.034,0)],14,'oak')
def office(c):
    seed(131); K=HK(); inn=dict(S=(Fr((0,HY0,0),(0,1.,0)),RX0,RX1),N=(Fr((0,HY1,0),(0,-1.,0)),-RX1,-RX0),W=(Fr((RX0,0,0),(1.,0,0)),-HY1,-HY0),E=(Fr((RX1,0,0),(-1.,0,0)),HY0,HY1)); sx=(BX0+.20,BX1-.20)
    H_=dict(S=[np.array([(sx[0],FLOOR+.002),(sx[1],FLOOR+.002),(sx[1],3.02),(sx[0],3.02)])],N=[arch(WIN['w'],WIN['z'],WIN['h'],WIN['rise'])+[-AXES[4],0]],W=[np.array([(-CTR[1],FLOOR+.002),(-CTR[0],FLOOR+.002),(-CTR[0],2.72),(-CTR[1],2.72)]),np.array([(-PRIV-.43,FLOOR+.002),(-PRIV+.43,FLOOR+.002),(-PRIV+.43,2.26),(-PRIV-.43,2.26)])],E=[arch(WIN['w'],WIN['z'],WIN['h'],WIN['rise'])+[q,0] for q in GY])
    for s,(f,a,b) in inn.items():
        sheet(K,f,[(a,FLOOR),(b,FLOOR),(b,CEIL),(a,CEIL)],H_[s],'plwall',h=.9); x=a; busy=sorted((h[:,0].min(),h[:,0].max()) for h in H_[s] if h[:,1].min()<.5)
        for u0,u1 in busy+[(b,b)]:
            if u0-x>.05: bx(K,f,((x+u0)/2,.010,FLOOR+.070),(u0-x,.020,.140),.005,'oak')
            x=u1
    bx(K,inn['W'][0],(-PRIV,-PART/2,FLOOR-.006),(.872,PART+.050,.030),.006,'oak'); K.box(((HX1+RX0)/2+.012,(CTR[0]+CTR[1])/2,FLOOR-.020),(PART+.03,CTR[1]-CTR[0]+.02,.043),None,.002,'board')           # threshold of the door, floor under the counter
    for x,sg in((sx[0],1.),(sx[1],-1.)): K.box((x-sg*.010,(Y0+HY0)/2,(FLOOR+3.02)/2),(.020,HY0-Y0+.02,3.02-FLOOR),None,0,'plwall',.5)
    K.box(((sx[0]+sx[1])/2,(Y0+HY0)/2,3.022),(sx[1]-sx[0]+.04,HY0-Y0+.04,.032),None,0,'plwall',.5); n=int((RX1-RX0)/.135); w=(RX1-RX0)/n
    for i in range(n): x=RX0+(i+.5)*w; y0=4.40 if BX0-.0<x<BX1 else HY0; K.box((x,(y0+HY1)/2,FLOOR-.012),(w-.0015,HY1-y0,.024),None,.002,'grey_w' if False else 'board')
    K.box(((RX0+RX1)/2,(HY0+HY1)/2,CEIL+.01),(RX1-RX0,HY1-HY0,.02),None,0,'ceil',.5); bay(K); levers(K); telephone(K,Fr((sx[1]-.001,6.225,1.72),(-1.,0,0)))
    # the desk of the ticket clerk under the window, rack with small card tickets, stamp, papers
    ct=FLOOR+1.0; K.box((RX0+.52,(CTR[0]+CTR[1])/2,ct-.020),(.50,CTR[1]-CTR[0]-.10,.036),None,.008,'oak'); [K.box((RX0+.72,y,(FLOOR+ct)/2-.02),(.06,.06,ct-FLOOR-.04),None,.005,'oak') for y in(CTR[0]+.12,CTR[1]-.12)]; [K.box((RX0+.52,y,(FLOOR+ct)/2),(.44,.40,ct-FLOOR-.05),None,.005,'oak') for y in(CTR[0]+.42,CTR[1]-.42)]
    x0=RX0+.44; ym=(CTR[0]+CTR[1])/2; own('tick_',lambda:plain('st_ticket',(.56,.36,.17),.8,var=.4,scale=22.)); W_,Hh=.50,.52; z0=ct; f=Fr((x0+.16,ym,z0),(1.,0,0)); bx(K,f,(0,-.075,Hh/2),(W_,.012,Hh),.002,'oak'); [bx(K,f,(u,-.02,Hh/2),(.012,.110,Hh),.002,'oak') for u in np.linspace(-W_/2,W_/2,9)]; [bx(K,f,(0,-.02,z),(W_,.110,.010),.002,'oak') for z in np.linspace(.005,Hh,6)]; r=house.g
    for i in range(8):
        for j in range(5): h=r.uniform(.02,.075); bx(K,f,(-W_/2+(i+.5)*W_/8,-.022,.012+j*(Hh-.005)/5+h/2),(.032,.058,h),0,'tick_')
    p=np.array([RX0+.50,CTR[0]+.52,ct]); K.box(p+[0,0,.02],(.11,.17,.04),None,.008,'black'); K.box(p+[0,-.03,.09],(.05,.07,.11),None,.010,'black'); K.lathe(p+[0,-.03,.14],(0,0,1),[(0,.014),(.05,.012),(.055,.022),(.075,.026),(.095,.018),(.100,0)],22,'oak')                                        # stamp for the date
    [K.box((RX0+.50+r.normal(0,.01),CTR[1]-.60+r.normal(0,.01),ct+.002+i*.0028),(.21,.297,.0024),rot('z',r.normal(.12,.05)),0,'paper') for i in range(14)]
    f=Fr((RX1,(GY[0]+GY[1])/2,2.02),(-1.,0,0)); bx(K,f,(0,.012,0),(1.60,.024,.60),.004,'oak'); card(c,'track_board',f.p(.75,.0255,-.25),-f.ux*1.50,(0,0,.50),pic('board'),seed_=1); mold(K,f,np.array([(-.80,-.30),(.80,-.30),(.80,.30),(-.80,.30)]),[(0,.0),(0,.040),(.010,.046),(.040,.042),(.050,.030),(.050,.022)],'oak')
    sg=Fr((RX1-.40,7.02,FLOOR),(-1.,0,0)); bx(K,sg,(0,0,.52),(.62,.60,.98),.010,'green'); bx(K,sg,(0,.305,.52),(.52,.016,.86),.005,'green'); K.lathe(sg.p(.13,.313,.55),sg.un,[(0,.030),(.008,.028),(.012,.012),(.030,.012),(.034,0)],24,'shine'); [K.cyl(sg.p(.13,.335,.55),sg.p(.13+.07*math.cos(a),.335,.55+.07*math.sin(a)),.006,10,m='shine') for a in(.5,2.6,4.7)]; [K.cyl(sg.p(-.275,.30,z-.06),sg.p(-.275,.30,z+.06),.014,14,m='green') for z in(.2,.84)]
    for p in((7.20,5.36,HEAD+.095),(7.25,10.1,CEIL)): l=.02 if p[1]<6 else .75; K.lathe(p,(0,0,-1),[(0,0),(0,.052),(.010,.052),(.018,.040),(.026,.016),(.030,.0085),(l+.03,.0085)],24,'black'); shade(K,(p[0],p[1],p[2]-l-.045),.20)
    fin(c,'office',K); scan(c,'metal_office_desk',(8.52,10.10,FLOOR),turn=90.); scan(c,'vintage_cabinet_01',(5.80,12.62,FLOOR),turn=90.); scan(c,'SchoolChair_01',(7.66,9.92,FLOOR),turn=107.)
def parcels(c):
    """room for luggage and parcels at the other end of the house: one only looks into it through its windows"""
    seed(133); K=HK(); r=house.g; ax,bx_=X0+T,HX0-PART; own('wrap_',lambda:plain('st_wrap',(.215,.130,.062),.82,var=.30,scale=3.5,bump=.25)); own('blind_',lambda:plain('st_blind',(.50,.44,.30),.9,var=.12,scale=5.))
    inn=dict(S=(Fr((0,HY0,0),(0,1.,0)),ax,bx_),N=(Fr((0,HY1,0),(0,-1.,0)),-bx_,-ax),W=(Fr((ax,0,0),(1.,0,0)),-HY1,-HY0),E=(Fr((bx_,0,0),(-1.,0,0)),HY0,HY1)); wi=lambda u:arch(WIN['w'],WIN['z'],WIN['h'],WIN['rise'])+[u,0]; H_=dict(S=[wi(AXES[0])],N=[wi(-AXES[0])],W=[wi(-GY[0]),arch(BACKDOOR['w'],BACKDOOR['z']+.002,BACKDOOR['h'],BACKDOOR['rise'])+[-GY[1],0]],E=[])
    for s,(f,a,b) in inn.items():
        sheet(K,f,[(a,FLOOR),(b,FLOOR),(b,CEIL),(a,CEIL)],H_[s],'plwall',h=.9); cut=[(-GY[1]-.50,-GY[1]+.50)] if s=='W' else []; x=a
        for u0,u1 in cut+[(b,b)]: bx(K,f,((x+u0)/2,.010,FLOOR+.070),(u0-x,.020,.140),.005,'panel'); x=u1
        for h in H_[s]:
            u=h[:,0].mean()
            if h[:,1].min()<.5: continue
            d=r.uniform(.42,.75); n=9; t=np.linspace(0,1,n); X=np.array([[f.p(u+.56*k,-.035+.0025*math.sin(q*5+k),3.02-q*d) for q in t] for k in(-1.,0,1.)]); gr(K,X+f.un*.0008,'blind_',.5,flip=True); gr(K,X-f.un*.0008,'blind_',.5); K.cyl(f.p(u-.56,-.035,3.02-d),f.p(u+.56,-.035,3.02-d),.009,12,m='oak'); K.cyl(f.p(u-.57,-.035,3.03),f.p(u+.57,-.035,3.03),.021,16,m='oak'); K.tube(np.array([f.p(u,-.035,3.02-d),f.p(u+.004,-.033,2.86-d)]),.0016,6,m='rope'); K.lathe(f.p(u+.004,-.033,2.86-d),(0,0,-1),[(0,0),(.004,.007),(.018,.009),(.024,0)],12,'oak')          # blinds, half way down
    n=int((bx_-ax)/.135); w=(bx_-ax)/n; [K.box((ax+(i+.5)*w,(HY0+HY1)/2,FLOOR-.012),(w-.0015,HY1-HY0,.024),None,.002,'board') for i in range(n)]; K.box(((ax+bx_)/2,(HY0+HY1)/2,CEIL+.01),(bx_-ax,HY1-HY0,.02),None,0,'ceil',.5)
    y0,y1,dp=7.05,12.95,.52; ys=np.linspace(y0,y1,5); [K.box((bx_-d,y,FLOOR+1.12),(.055,.055,2.24),None,.004,'grey_w') for y in ys for d in(.035,dp-.03)]; zs=[.22,.78,1.32,1.84]
    for z in zs:
        [K.box((bx_-.05-(k+.5)*.155,(y0+y1)/2,FLOOR+z+r.normal(0,.0015)),(.150,y1-y0+.05,.026),None,.003,'grey_w') for k in range(3)]; [K.box((bx_-dp/2,y,FLOOR+z-.035),(dp-.02,.04,.045),None,.003,'grey_w') for y in ys]
        for a,b in zip(ys[:-1],ys[1:]):                                               # parcels in brown paper with string, a few boxes
            y=a+.06
            while y<b-.24:
                sz=np.array([r.uniform(.22,.42),r.uniform(.18,.46),r.uniform(.12,.36)]); sz[1]=min(sz[1],b-.05-y)
                if r.random()<.80:
                    p=np.array([bx_-.05-sz[0]/2-r.uniform(0,.08),y+sz[1]/2,FLOOR+z+.014+sz[2]/2]); R=rot('z',r.normal(0,.07)); K.box(p,sz,R,.006,'wrap_')
                    for k,o in((0,1),(1,0)): q=sz[o]*r.uniform(-.12,.12); e=np.array([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5],[-.5,-.5]])*[sz[k]+.004,sz[2]+.004]; P=np.zeros((5,3)); P[:,k]=e[:,0]; P[:,o]=q; P[:,2]=e[:,1]; K.tube(P@R.T+p,.0016,5,m='rope')
                y+=sz[1]+r.uniform(.02,.10)
    K.box((ax+.62,10.05,FLOOR+.745),(.80,1.50,.040),None,.005,'oak'); [K.box((ax+.62+a*.34,10.05+b*.68,FLOOR+.36),(.06,.06,.73),None,.005,'oak') for a in(-1,1) for b in(-1,1)]; [K.box((ax+.62+a*.34,10.05,FLOOR+.67),(.024,1.30,.10),None,.003,'oak') for a in(-1,1)]
    fin(c,'parcels',K); d=FLOOR+.766; scan(c,'vintage_suitcase',(ax+.62,10.40,d+.125),axis=rot('z',.25)@FLAT,only='_02_'); scan(c,'cardboard_box_01',(-4.55,7.15,FLOOR),turn=12.); scan(c,'wooden_crate_01',(-4.9,12.9,FLOOR),turn=5.)
JOBS=dict(office=(office,'station_office'),parcels=(parcels,'station_parcels'))
