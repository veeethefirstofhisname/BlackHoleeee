"""what lies in the boats: oars, the can of petrol with its hose, bailer, ropes, anchor, vests, the box with the net, sponge, cloth, lantern. Metres, +y to the bow. What has a fixed place in the boat has the zero of the boat; oar, bailer have a zero of their own"""
from st_boat_hull import *
from st_boat_motor import loft,egg
from st_things_shape import chain,sag
def strand(K,P,r,m,step=.010,turns=9.,n=6,seed=1):
    """a laid rope: three strands wound around each other. turns: metres of rope for one turn = r*turns"""
    P=np.asarray(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; k=max(int(d[-1]/step),4); s=np.linspace(0,d[-1],k); Q=np.stack([np.interp(s,d,P[:,i]) for i in range(3)],1); T=unit(np.gradient(Q,axis=0)); u=unit(np.cross(T[0],[.13,.21,1.])); A=[]
    for t in T: u=unit(u-t*(u@t)); A.append(u)
    A=np.array(A); B=np.cross(T,A); [K.tube(Q+(A*np.cos(s/(r*turns)*2*np.pi+j*2.094)[:,None]+B*np.sin(s/(r*turns)*2*np.pi+j*2.094)[:,None])*r*.50,r*.56,n,m,c=.6) for j in range(3)]
IN,OUT_=.62,1.93                                                                          # metres of the oar inside and outside of the rowlock
def oar():
    """zero: where the oar lies in the rowlock; blade to +x, its flat side looks along y"""
    K=MK(71); m=I; k=28; t=np.linspace(0,2*np.pi,k+1)[:-1]; c,s=np.cos(t),np.sin(t)
    def ring_(x):
        r=float(np.interp(x,[-IN,-.485,-.470,-.42,-.1,.35,.9,1.22,1.36],[.0165,.0170,.0205,.0225,.0232,.0230,.0205,.0178,.0165])); q=float(ss(x,1.22,1.52)); w=float(np.interp(x,[1.22,1.32,1.42,1.55,1.75,1.90,OUT_],[.0178,.026,.046,.063,.070,.0705,.069])); th=float(np.interp(x,[1.22,1.42,1.62,OUT_],[.0178,.0135,.0082,.0048])); rid=float(np.interp(x,[1.30,1.45,1.70,1.88],[0,.0105,.0065,0])); hol=.011*q*(1-0*x)
        y=r*s*(1-q)+q*(th*np.sign(s)*np.abs(s)**.75+rid*np.exp(-(c*w/.011)**2)*np.where(s>0,.35,1.)*np.sign(s)-hol*(1-c*c)); z=(r*(1-q)+w*q)*np.sign(c)*np.abs(c)**(1-.30*q); return np.stack([np.full(k,x),y,z],1)
    X1=np.array([ring_(x) for x in np.r_[-IN+.0,-.612,-.59,-.55,-.50,-.485,-.478,-.470,-.44,np.linspace(-.40,1.20,26),1.25,1.30,1.345]]); X1[0]=X1[0]*[1,.72,.72]; cv=np.full(X1.shape[:2],.5); cv[1]=.9; cv[6:8]=.9; wv=np.zeros(X1.shape[:2]); wv[:5]=.30; loft(K,X1,m.loom,.2,cv,wv,(True,False))
    X2=np.array([ring_(x) for x in np.r_[1.345,1.38,1.41,1.44,1.47,1.50,1.54,1.58,1.63,1.68,1.74,1.80,1.86,1.90,1.925,OUT_]]); X2[-1]=X2[-1]*[1,.5,.985]; cv=np.full(X2.shape[:2],.5); cv[:,np.abs(c)>.985]=.95; cv[-2:]=.95; wv=np.zeros(X2.shape[:2]); wv[-4:]=np.array([.1,.2,.35,.4])[:,None]; loft(K,X2,m.blade,.6,cv,wv,(False,True)); q=ring_(1.345); K.tube(q,.0007,5,m.blade,close=True)
    B=np.array([ring_(x)*[1,1,1.0]+0 for x in(1.845,1.849,1.872,1.876)]); cen=B.mean(1,keepdims=True); n=unit(B-cen); n[:,:,1]=np.sign(n[:,:,1])*np.maximum(np.abs(n[:,:,1]),.0); g=np.gradient(B,axis=1); nn=np.stack([0*g[...,0],g[...,2],-g[...,1]],-1); nn=unit(nn); nn*=np.sign((nn*n).sum(-1).mean()); B=B+nn*np.array([.0001,.0011,.0011,.0001])[:,None,None]; loft(K,B,m.copper,.4,.6,0.,(False,False)); K.many([(1.861,yy,z) for z in(-.045,0,.045) for yy in(.0112,)],(0,1,0),rivet_head(m.copper),size=.5)
    # leather around the loom, sewn and tacked, with a thick ring that stays inside of the rowlock
    K.lathe((-.115,0,0),(1,0,0),[(0,.0232),(.001,.0262),(.299,.0262),(.300,.0232)],28,m.leather,.001,c=[.8,.5,.5,.5,.8]); K.lathe((-.062,0,0),(1,0,0),[(0,.0262),(.002,.0335),(.016,.0350),(.026,.0335),(.028,.0262)],28,m.leather,.003,c=[.7,.7]); hd=rivet_head(m.copper); a=np.linspace(0,2*np.pi,13)[:-1]; K.many([(x,.0262*math.cos(q),.0262*math.sin(q)) for x in(-.107,.177) for q in a],[(0,math.cos(q),math.sin(q)) for _ in(0,1) for q in a],hd,size=.62)
    x=np.linspace(-.10,.17,36); [K.tube([(q-.003,.0262*math.cos(1.2)-.002*g,.0265*math.sin(1.2)+.003*g),(q,.0270*math.cos(1.2),.0270*math.sin(1.2)),(q+.003,.0262*math.cos(1.2)+.002*g,.0265*math.sin(1.2)-.003*g)],.0007,5,m.strap) for q in x for g in(1,)]
    return K
def bailer():
    """a plastic can for milk with its bottom cut off: zero at the middle of its handle, the open end to +y, the handle above"""
    K=MK(72); m=I; k=56; g=np.random.default_rng(4); z0=-.098
    def ring_(y,f=1.,d=0.): w=float(np.interp(y,[-.125,-.112,-.095,-.055,0,.13],[.021,.022,.040,.060,.064,.063]))*f-d; n=float(np.interp(y,[-.125,-.10,-.05],[2.,2.2,4.5])); q=egg(0,0,0,w,w*.94,n,k); return np.stack([q[:,0],np.full(k,y)+0*q[:,0],z0+q[:,1]],1)
    Y=np.r_[-.128,-.120,-.112,-.108,-.100,-.090,-.078,-.062,-.045,-.028,-.010,.010,.03,.05,.07,.09,.105,.118]
    def shell(d):
        X=np.array([ring_(y,1,d) for y in Y]); t=(X[...,2]-z0)/.064; s=ss(X[...,1],-.02,.118); X[...,1]+=s*(-.040*t+.004*np.sin(X[...,0]*60)); X[...,0]+=.0035*np.sin(X[...,1]*46+1)*np.sign(X[...,0])*ss(X[...,1],-.06,.02); return X
    A,B=shell(0.),shell(.0016); cv=np.full(A.shape[:2],.5); cv[-1]=1.; cv[-2]=.8; loft(K,A,m.milk,.4,cv,0.,(False,False)); loft(K,B,m.milk,.4,cv*0+.25,0.,(False,False)); i=np.arange(k); j=(i+1)%k; K.add(np.concatenate([A[-1],B[-1]]),np.stack([i,j,k+j,k+i],1),(0,1,0),None,m.milk,.4,1.)
    K.lathe((0,-.110,z0),(0,-1,0),[(0,.0215),(0,.0245),(.003,.0255),(.016,.0250),(.018,.0235),(.018,0)],28,m.black,.001); [K.box((.0253*math.cos(t),-.1175,z0+.0253*math.sin(t)),(.002,.012,.002),rot((0,1,0),-math.degrees(t)),r=.0007,m=m.black) for t in np.linspace(0,2*np.pi,25)[:-1]]
    P=line([(0,-.092,z0+.020),(0,-.090,z0+.055),(0,-.072,z0+.086),(0,-.035,-.0035),(0,.020,.0),(0,.052,-.012),(0,.066,z0+.062),(0,.066,z0+.046)],34); K.tube(P,.0105+.0035*np.abs(np.linspace(-1,1,34))**3,14,m.milk,c=.55); return K
def fuel():
    """red can for petrol, behind the thwart on the right; a black hose with a rubber bulb to the motor"""
    K=MK(73); m=I; cx,cy,z=.315,-2.075,.1605; k=72; R=[]; hx,hy=.105,.155; C=[]
    for q,f in((0,.86),(.006,.95),(.014,.985),(.022,1.),(.060,1.),(.066,1.012),(.078,1.012),(.084,1.),(.120,1.),(.126,1.012),(.138,1.012),(.144,1.),(.176,1.),(.186,.985),(.194,.95),(.199,.88),(.200,.70)): x=egg(cx,cy,z+q,hx*f,hy*f,6. if f>.9 else 5.,k); x[:,2]-=.0035*np.exp(-((x[:,0]-cx+.02)/.03)**2-((x[:,1]-cy-.05)/.05)**2) if q>.18 else 0; R.append(x); C.append(np.full(k,.80 if f in(.95,.985) else .70 if f==1.012 else .15 if q in(.060,.084,.120,.144) else .5))
    loft(K,R,m.can,.5,np.array(C),0.); t=z+.200; K.lathe((cx+.03,cy-.085,t-.004),(0,0,1),[(0,.030),(.010,.030),(.012,.028),(.012,.034),(.030,.0335),(.033,.030),(.033,0)],30,m.black,.0015); [K.box((cx+.03+.0337*math.cos(a),cy-.085+.0337*math.sin(a),t+.016),(.003,.0035,.014),rot((0,0,1),math.degrees(a)),r=.001,m=m.black) for a in np.linspace(0,2*np.pi,19)[:-1]]; K.lathe((cx+.03,cy-.085,t+.029),(0,0,1),[(0,.007),(.008,.0065),(.010,0)],14,m.steel,.001)
    K.tube(bend([(cx-.0,cy-.045,t-.004),(cx-.0,cy-.040,t+.034),(cx-.0,cy+.075,t+.034),(cx-.0,cy+.080,t-.004)],.022,7),.0068,12,m.can,c=.72); f=np.array([cx-.055,cy+.10,t]); K.lathe(f-[0,0,.003],(0,0,1),[(0,.015),(.006,.015),(.007,.010),(.020,.0095),(.022,.007),(.034,.007),(.034,0)],20,m.alu,.001)
    e=np.array([-.150,-2.270,.640]); P=line([f+[0,0,.028],f+[-.004,.0,.055],f+[-.05,.012,.075],(.10,-2.02,.30),(.05,-2.06,.200),(-.02,-2.14,.176),(-.10,-2.24,.178),(-.165,-2.300,.215),(-.185,-2.325,.32),(-.180,-2.325,.47),(-.170,-2.300,.60),e],90); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; K.tube(P,.0052,9,m.rubber); i=int(np.argmin(np.abs(P[:,1]+2.045)+(np.arange(90)<20)*1.)); T=unit(P[i+1]-P[i-1]); K.lathe(P[i]-T*.048,T,[(0,.0055),(.002,.0085),(.012,.0095),(.020,.0165),(.036,.0205),(.060,.0205),(.076,.0165),(.084,.0095),(.094,.0085),(.096,.0055)],20,m.black,.004); K.lathe(e-[0,0,.012],(0.1,.3,1),[(0,.0055),(0,.0085),(.016,.0085),(.018,.0055)],14,m.alu,.001)
    from st_things_shape import label
    label(K,'PETROL',.021,(cx-hx*1.0135,cy,z+.1015),(0,-1,0),(0,0,1),m.letterw,.0006); label(K,'2-STROKE 1:25',.0085,(cx-hx*1.0015,cy,z+.052),(0,-1,0),(0,0,1),m.letterw,.0006); return K
def coil():
    """the rope of the bow, coiled on the small deck, its end around the cleat"""
    K=MK(74); m=I; H=Hull(4.80,1.55,.55); z=float(H.sheer(1.87))-.030+.022; g=np.random.default_rng(2); P=[]; n=26; c=np.array([.06,1.865]); 
    for j in range(5): t=np.arange(n)*2*np.pi/n+.3*j; r=.092+.012*math.sin(j*2.1)+.006*np.sin(3*t+j); P+=[(c[0]+a*1.12*math.cos(q)+.006*math.sin(j*1.7),c[1]+a*.92*math.sin(q),z+.0115*(j%3)+.004*math.sin(2*q+j)) for q,a in zip(t,r)]
    P+=[(c[0]+.06,c[1]+.075,z+.03),(.045,1.955,z+.018),(.030,1.985,z+.024),(-.022,2.000,z+.030),(-.026,2.045,z+.030),(.024,2.060,z+.032),(.026,2.000,z+.036),(-.024,1.985,z+.040),(-.030,2.05,z+.041),(.0,2.10,z+.046),(.050,2.135,z+.050)]; strand(K,line(P,900),.0068,m.rope,.013,n=5); return K
def anchor():
    """a folding anchor with its chain and a line, under the bench at the bow"""
    K=MK(75); m=I; z=.2005; a=np.array([.10,1.15,z+.040]); b=np.array([.02,.84,z+.052]); d=unit(b-a); K.tube([a,b],.0085,14,m.zinc); K.lathe(a-d*.006,d,[(0,0),(0,.020),(.026,.022),(.034,.012),(.034,0)],20,m.zinc,.002); K.lathe(a+d*.062,d,[(0,.009),(0,.0150),(.040,.0150),(.040,.009)],18,m.zinc,.0015); u=unit(np.cross(d,[0,0,1.])); v=np.cross(d,u)
    for i in range(4):
        q=math.radians(45+90*i); o=u*math.cos(q)+v*math.sin(q); P=line([a+o*.015+d*.010,a+o*.040+d*.030,a+o*.062+d*.075,a+o*.064+d*.115],12); P[:,2]=np.maximum(P[:,2],z+.0055); K.tube(P,np.linspace(.0072,.0050,12),10,m.zinc); K.plate([(-.017,-.030),(.017,-.030),(.013,.012),(0,.034),(-.013,.012)],.0045,P[8]-o*.002,np.cross(o,d),d,r=.0015,cr=.004,m=m.zinc)
    r=b+d*.010; K.tube([r+(d*math.cos(t)+[0,0,math.sin(t)*1.])*.018 for t in np.linspace(0,2*np.pi,25)[:-1]],.0036,8,m.zinc,close=True); g=np.random.default_rng(9); q=[r+d*.018]; c=np.array([-.13,.90])
    for j in range(46): t=j*.42; q.append((c[0]+(.055+.018*math.sin(j*.9))*math.cos(t),c[1]+(.060+.014*math.sin(j*1.3))*math.sin(t),z+.008+.0065*(j//15)+g.uniform(0,.003)))
    chain(K,line(q,400),.0185,m=m.zinc,L=.0270,w=.0165,d=.0040,n=6,k=8); e=np.array(q[-1]); P=[e,e+[-.03,.05,0]]; c=np.array([-.22,1.10])
    for j in range(5):
        for t in np.linspace(0,2*np.pi,19)[:-1]: P.append((c[0]+(.075+.008*math.sin(j*3+t*2))*math.cos(t+2.),c[1]+(.085+.008*math.sin(j*2+t*3))*math.sin(t+2.),z+.006+.0085*(j%3)+.002*math.sin(5*t+j)))
    strand(K,line(P,420),.0050,m.line,.013,n=5); return K
def vests():
    """two old vests of canvas filled with kapok, thrown on the floor behind the middle bench"""
    K=MK(76); m=I
    def vest(z,seed,sx=1.):
        g=np.random.default_rng(seed); P=line([(-.150,-.235,0),(-.155,-.10,0),(-.150,.06,0),(-.115,.165,.012),(0,.215,.022),(.115,.165,.012),(.150,.06,0),(.150,-.10,0),(.140,-.235,0)],62); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; T=unit(np.gradient(P,axis=0)); k=28; t=np.linspace(0,2*np.pi,k+1)[:-1]; R=[]; C=[]
        for i,(p,q) in enumerate(zip(P,T)):
            s=d[i]; e=min(s,d[-1]-s); f=math.sqrt(min(e/.035,1.)*(2-min(e/.035,1.))) if e<.035 else 1.; w=(.078 if .28<s<d[-1]-.28 else .105)*(.55+.45*f); w=w if not .22<s<.34 and not .22<d[-1]-s<.34 else np.interp(min(s,d[-1]-s),[.22,.34],[.105,.078]); qu=abs(math.sin(math.pi*s/.088)); h=.036*(.18+.82*f)*(.34+.66*qu**.5); u=unit(np.cross(q,[0,0,1.])); wr=.0032*np.sin(17*np.cos(t)+s*90+seed)*(1-qu)**.6+.0018*np.sin(t*5+s*37); c_,s_=np.cos(t),np.sin(t); R.append(p+u*(w*np.sign(c_)*np.abs(c_)**.75)[:,None]+np.array([0,0,1.])*(h*np.sign(s_)*np.abs(s_)**.8*np.where(s_>0,1.,.75)+wr*(s_>0))[:,None]+[0,0,.028]); C.append(np.where(np.abs(c_)>.97,.9,.5)*1. if qu>.35 else np.full(k,.12))
        X=np.array(R); X[...,2]=np.maximum(X[...,2],.0015); K.push(rot((0,0,1),0),(0,0,z)); loft(K,X,m.vest,.3+.2*seed%1,np.array(C),0.); f=lambda x,y:(lambda D:X[np.unravel_index(np.argmin(D),D.shape)][2])((X[...,0]-x)**2+(X[...,1]-y)**2-X[...,2]*.02)
        for y in(-.150,.005): Q=[(x,y+.006*math.sin(x*20+seed),f(x,y)+.0022) for x in np.linspace(-.225,.225,40)]; Q=np.array(Q); Q[:,2]=np.where(np.abs(Q[:,0])<.052,np.interp(Q[:,0],[-.052,.052],[Q[13,2]-.004,Q[26,2]-.004]),Q[:,2]); K.sweep(rect(.026,.0016,.0006),Q,(0,0,1),m.strap,cap=None); K.box((0,y,float(np.interp(0,Q[:,0],Q[:,2]))+.002),(.034,.040,.007),r=.002,m=m.black)
        K.sweep(rect(.024,.0016,.0006),line([(.02,-.150,.045),(.05,-.215,.052),(.03,-.300,.012),(-.02,-.345,.003)],20),(0,0,1),m.strap,cap=None); K.pop()
    K.push(rot((0,0,1),96),(-.01,-.34,.1605)); vest(0,1); K.pop(); K.push(rot((0,0,1),81)@rot((1,0,0),3)@rot((0,1,0),-3),(.035,-.32,.212)); vest(0,2); K.pop(); return K
def fishbox():
    """a box of boards for the fish with a net, its corks and a ball of foam"""
    K=MK(77); m=I; c=np.array([.275,-1.70,.1605]); hx,hy,h=.135,.205,.155; g=np.random.default_rng(12)
    for s in(1,-1):
        for j in range(2): K.box(c+[s*hx,0,.041+j*.078],(.011,2*hy,.072),r=.002,m=m.pine,g=1); K.box(c+[0,s*(hy-.0),.041+j*.078+.001],(2*hx-.011,.012,.071),r=.002,m=m.pine,g=0)
        for q in(1,-1): K.box(c+[s*(hx-.015),q*(hy-.016),.074],(.019,.019,.140),r=.002,m=m.pine,g=2); K.many([c+[s*(hx+.0056),q*(hy-.016),z] for z in(.022,.058,.100,.136)],(s,0,0),rivet_head(m.zinc),size=.6)
    [K.box(c+[x,0,.006],(.078,2*hy-.014,.009),r=.002,m=m.pine,g=1) for x in(-.085,0,.085)]
    n=46; X,Y=np.meshgrid(np.linspace(-1,1,n),np.linspace(-1,1,n)); w=np.zeros((n,n)); [w.__iadd__(a*np.sin(X*fx+Y*fy+p)) for a,fx,fy,p in zip(g.uniform(.004,.010,12),g.uniform(-9,9,12),g.uniform(-9,9,12),g.uniform(0,6,12))]; Z=.135+.042*(1-X**2)*(1-Y**2)+w*.8; Z=np.where((np.abs(X)>.96)|(np.abs(Y)>.96),.09,Z); Gd=np.stack([X*(hx-.008),Y*(hy-.008),Z],-1)+c; K.grid(Gd,None,m.net,.5,np.clip(.5+w*18,.05,.95)); top=lambda x,y:float(Z[int(np.clip((y/(hy-.008)+1)/2*(n-1),0,n-1)),int(np.clip((x/(hx-.008)+1)/2*(n-1),0,n-1))])
    for j in range(80):                                                                    # threads of the net lie over it in every direction
        a=g.uniform(0,np.pi); o=g.uniform(-.13,.13); t=np.linspace(-.16,.16,16); x=np.cos(a)*t-np.sin(a)*o+.012*np.sin(t*40+j); y=np.sin(a)*t+np.cos(a)*o+.012*np.cos(t*33+j); q=(np.abs(x)<hx-.014)&(np.abs(y)<hy-.014)
        if q.sum()<6: continue
        x,y=x[q],y[q]; K.tube(np.stack([x+c[0],y+c[1],[c[2]+top(u,v)+.0012+.0012*math.sin(i*1.9) for i,(u,v) in enumerate(zip(x,y))]],1),.0011,3,m.net)
    P=line([(-.10,-.15,0),(.0,-.17,0),(.09,-.10,0),(.04,.0,0),(-.07,.02,0),(-.09,.10,0),(.02,.15,0),(.10,.12,0),(.14,.20,0)],90); P=np.array([(x+c[0],y+c[1],c[2]+top(x,y)+.006 if abs(x)<hx-.01 and abs(y)<hy-.01 else c[2]+.165) for x,y,_ in P]); P[-3:,2]-=[.0,.01,.03]; K.tube(P,.0030,8,m.rope)
    for i in range(6,84,11): t=unit(P[i+1]-P[i-1]); K.lathe(P[i]-t*.021+[0,0,.013],t,[(0,.0045),(.001,.0165),(.008,.0205),(.034,.0205),(.041,.0165),(.042,.0045)],18,m.cork,.003,c=[.6,.9,.6,.5,.5,.9])
    return K
def rags():
    """sponge and an oily cloth on the right half of the bench at the stern"""
    K=MK(78); m=I; g=np.random.default_rng(5); z=.4602; n=34; t=np.linspace(-1,1,n); X,Y=np.meshgrid(t,t); w=sum(a*np.sin(X*fx+Y*fy+p) for a,fx,fy,p in zip(g.uniform(.10,.30,9),g.uniform(-7,7,9),g.uniform(-7,7,9),g.uniform(0,6,9))); f=np.clip(1-np.maximum(np.abs(X),np.abs(Y)),0,1)
    Z=.0018+np.abs(w)*.019*ss(f,.0,.30)+.004*np.abs(np.sin(X*9+Y*4))*ss(f,0,.2); G=np.stack([.115*X*(1-.10*Y*Y)+.018*w*(1-f*.5)+.44,.082*Y*(1+.12*X)-.014*np.sin(X*4)-1.640,z+Z],-1); K.grid(G,None,m.rag,.4,np.clip(.35+Z*22,.08,.9)); K.grid(G-[0,0,.0010],None,m.rag,.4,.4,flip=True)
    k=48; R=[]; 
    for q,f_ in((0,.93),(.004,.985),(.010,1.),(.026,1.),(.034,.985),(.038,.93),(.039,.6),(.0392,.25)): x=egg(0,0,0,.062*f_,.040*f_,5.,k); a=np.arange(k)*2*np.pi/k; x[:,:2]*=(1+.020*np.sin(a*5+1)+.012*np.sin(a*9))[:,None]; x[:,2]=q+(.003*np.sin(x[:,0]*70)+.002*np.sin(x[:,1]*110+2))*(q>.03); R.append(x)
    K.push(rot((0,0,1),24),(.225,-1.625,z)); loft(K,R,m.sponge,.5,.5,0.,(True,True)); pt=[]; nn=[]
    for _ in range(150): a=g.uniform(0,2*np.pi); r=math.sqrt(g.uniform(0,.8)); pt.append((.058*r*math.cos(a),.036*r*math.sin(a),.0392+.003*math.sin(.058*r*math.cos(a)*70)+.002*math.sin(.036*r*math.sin(a)*110+2)+.0002)); nn.append((0,0,1))
    pore=MK(1); pore.add(np.c_[ring(7,1.),0*np.arange(7)],[[0,i,i+1,i+1] for i in range(1,6)],(0,0,1),None,m.oil,None,.1); K.pop(); return K
def lantern():
    """a storm lantern on the floor behind the thwart, left"""
    K=MK(79); m=I; p=np.array([-.355,-2.02,.1605]); K.push(rot((0,0,1),30),p); K.lathe((0,0,0),(0,0,1),[(0,0),(.002,.070),(.008,.074),(.030,.074),(.040,.070),(.048,.045),(.052,.034),(.066,.033),(.070,.030),(.070,0)],36,m.zinc,.003); K.lathe((.050,0,.040),(.25,0,1),[(0,.012),(.012,.012),(.013,0)],16,m.zinc,.001); K.lathe((0,0,.070),(0,0,1),[(0,.036),(.004,.037),(.010,.034),(.016,.022),(.022,.012),(.026,.008)],30,m.steel,.001)
    zz=np.array([.082,.092,.110,.130,.150,.170,.186,.196]); r=np.array([.032,.040,.048,.050,.047,.040,.033,.031])
    K.lathe((0,0,0),(0,0,1),[(a,b) for a,b in zip(zz,r)],36,m.glass); K.lathe((0,0,.196),(0,0,1),[(0,.033),(.004,.036),(.012,.036),(.016,.030),(.034,.029),(.038,.044),(.046,.042),(.060,.024),(.072,.022),(.076,.012),(.076,0)],32,m.zinc,.002); [K.box((.0295*math.cos(t),.0295*math.sin(t),.220),(.002,.004,.010),rot((0,0,1),math.degrees(t)),r=.0006,m=m.black) for t in np.linspace(0,2*np.pi,13)[:-1]]
    for s in(1,-1): K.tube(bend([(s*.060,0,.040),(s*.074,0,.075),(s*.074,0,.200),(s*.050,0,.246),(s*.026,0,.250)],.03,7),.0058,12,m.zinc)
    for t in(.7,2.4,3.9,5.5): K.tube(line([(.034*math.cos(t),.034*math.sin(t),.078),(.054*math.cos(t),.054*math.sin(t),.130),(.034*math.cos(t),.034*math.sin(t),.200)],14),.0011,6,m.steel)
    K.tube([(.076*math.cos(t),.030*math.sin(t)+.066*abs(math.sin(t)),.200+.012+.045*math.sin(t)) for t in np.linspace(0,np.pi,24)],.0018,7,m.steel); K.pop(); return K
def side_oar():
    """how the two spare oars lie in the motor boat; the numbers are used by the rules too"""
    return [(.600,-.55,.50),(-.600,-.55,.50)]
MODELS=dict(boat_oar=oar,boat_bailer=bailer,boat_fuel=fuel,boat_coil=coil,boat_anchor=anchor,boat_vests=vests,boat_box=fishbox,boat_rags=rags,boat_lantern=lantern)
