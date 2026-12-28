"""the mail carriage from outside: body, roof, sliding door, platform with the handbrake, frame, buffers, brake pipe, bogie and wheels. Right is +x, uphill +y, zero on the rails"""
from st_lib import *; from st_mail_kit import *; from st_mail_kit import bend,rot,line as curve
HW,Y0,Y1,FY,FL,ZB,ZT=1.30,-6.50,5.60,6.50,1.05,.945,3.17                                   # half width, end walls, ends of the frame, floor, lower and upper edge of the sheets
WINS={1:(-5.17,-2.47,2.92,3.92),-1:(-5.17,3.92)}; WW,WH,WZ=.60,.50,2.50; DOOR=(-.05,1.45,1.05,3.05); BUF=6.83
LOW={1:(-4.72,-2.02,2.42,4.42),-1:(4.42,2.42,-.10,-2.02,-4.72)}; TAP=(-.55,6.56,.735)
NAMES=[]
def ix(n):
    if n not in NAMES: NAMES.append(n)
    return NAMES.index(n)
class _I:
    def __getattr__(s,n): return ix({'glass':'window_glass'}.get(n,'mail_'+n))
I=_I()
# ---- the roof: a wide arch with a small radius at the edges
def arch(R1=2.9,r2=.26,xe=1.335,ze=3.14,top=3.50,n=44):
    from scipy.optimize import fsolve
    f=lambda q:((R1-r2)*math.sin(q[0])+r2*math.sin(q[1])-xe,top-R1+(R1-r2)*math.cos(q[0])+r2*math.cos(q[1])-ze); a,b=fsolve(f,(.40,.9)); t=np.r_[np.linspace(0,a,n)[:-1],np.linspace(a,b,14)]; C=np.where((t<=a)[:,None],[[0,top-R1]],[[(R1-r2)*math.sin(a),top-R1+(R1-r2)*math.cos(a)]]); r=np.where(t<=a,R1,r2)[:,None]; N=np.stack([np.sin(t),np.cos(t)],1); P=C+N*r; P=np.concatenate([P[:0:-1]*[-1,1],P]); N=np.concatenate([N[:0:-1]*[-1,1],N]); return P,N
AP,AN=arch(); AS=np.r_[0,np.cumsum(np.linalg.norm(np.diff(AP,axis=0),axis=1))]; AS-=AS[-1]/2
def roofz(x,off=0.): p=AP+AN*off; return np.interp(x,p[:,0],p[:,1])
def onroof(s,y,off=0.):
    """a point of the roof: s metres from the crown along the arch"""
    p=np.stack([np.interp(s,AS,AP[:,i]) for i in(0,1)],-1); n=np.stack([np.interp(s,AS,AN[:,i]) for i in(0,1)],-1); n=unit(n); p=p+n*off; y=np.broadcast_to(y,np.shape(p)[:-1]); z=np.zeros_like(y); return np.stack([p[...,0],y,p[...,1]],-1),np.stack([n[...,0],z,n[...,1]],-1)
def sideF(s): return lambda U:(np.stack([np.full(len(U),s*HW),s*np.asarray(U)[:,0],np.asarray(U)[:,1]],1),np.array([[s,0,0.]]))
def wallR(s,y,z,o=0.): return np.array([[0,0,s],[s,0,0],[0,1,0]],float),np.array([s*(HW+o),y,z],float)      # local: x to the right for who looks at it, y up, z outwards
def endR(e,x,z,o=0.):
    """the same for the end walls: e=-1 behind, +1 in front"""
    return (np.array([[1,0,0],[0,0,-1],[0,1,0]],float),np.array([x,Y0-o,z],float)) if e<0 else (np.array([[-1,0,0],[0,0,1],[0,1,0]],float),np.array([x,Y1+o,z],float))
def rr(w,h,r,n=6): return rrect(-w/2,-h/2,w/2,h/2,r,n)
def wiped(v):
    """where hands were: around the handle and the edge of the door, over the letters MAIL (she dusted every year), along the rails"""
    v=np.asarray(v,float); g=lambda y,z,a,b,k=1.:k*np.exp(-(((v[:,1]-y)/a)**2+((v[:,2]-z)/b)**2)**1.6); r=v[:,0]>1.2; w=np.zeros(len(v)); w+=r*(g(-3.37,1.62,.86,.33,.92)+g(-.22,2.08,.20,.34,.9)+g(1.62,1.95,.17,.42,.85)+g(1.95,1.86,.30,.14,.8)); return np.clip(w,0,1)
RIV=rivet(.0062,.0034); RIVB=rivet(.012,.0075,10); BOLT=bolt(.0105,.008); BOLTS=bolt(.0075,.006); SCR=screw(.0045); DOMES=screw(.0052)
def row(a,b,pitch): a,b=np.asarray(a,float),np.asarray(b,float); n=max(int(round(np.linalg.norm(b-a)/pitch)),1); return a+(b-a)*(np.arange(n)+.5)[:,None]/n
def ringwall(K,Q,z0,z1,m,inward=True,**k):
    """the reveal of an opening: a band along a line, looking inwards"""
    q=np.asarray(Q,float); t=np.roll(q,-1,0)-np.roll(q,1,0); nn=unit(np.stack([t[:,1],-t[:,0]],1))*(-1 if inward else 1); i=np.arange(len(q)); j=(i+1)%len(q); a=len(q); f=np.stack([i,j,a+j,a+i],1); f=f[:,::-1] if inward==(z1>z0) else f; K.add(np.concatenate([np.c_[q,np.full(a,z0)],np.c_[q,np.full(a,z1)]]),f,np.tile(np.c_[nn,np.zeros(a)],(2,1)),None,m,**k)
def window(K,G,R,t,w=WW,h=WH,depth=.085,green=None,inner=True,bars=6):
    """a small window: pressed frame with screws, rubber, glass, bars, wooden frame inside"""
    g=I.green if green is None else green; K.push(R,t); a,b=w-.03,h-.03; K.plate(rr(w+.075,h+.075,.062),.0075,(0,0,.0004),holes=[rr(a,b,.036)],r=.0028,m=g,w=lambda v:wiped(v)); P=rr(w+.030,h+.030,.05,3); Q=np.concatenate([row((-w/2+.03,s*(h/2+.012)),(w/2-.03,s*(h/2+.012)),.115) for s in(1,-1)]+[row((s*(w/2+.012),-h/2+.03),(s*(w/2+.012),h/2-.03),.115) for s in(1,-1)]); K.many(np.c_[Q,np.full(len(Q),.0078)],(0,0,1),DOMES,m=I.black)
    K.tube(np.c_[rr(a-.004,b-.004,.034),np.full(24,.0045)],.0058,8,I.rubber,close=True); K.tube(np.c_[rr(a-.004,b-.004,.034),np.full(24,-.016)],.0055,8,I.rubber,close=True); ringwall(K,rr(a+.0006,b+.0006,.0363),.0034,-depth-.0195,I.black)
    G.push(R,t); q=rr(a-.002,b-.002,.034); G.add(np.c_[q,np.full(len(q),-.006)],ears(q),(0,0,1),q,ix('window_glass')); G.pop()
    for x in np.linspace(-a/2,a/2,bars+2)[1:-1]: K.rod((x,-b/2-.004,-.050),(x,b/2+.004,-.050),.0062,10,I.black,ends='flat')
    K.box((0,0,-.050),(a+.006,.022,.005),m=I.black,r=.0012)
    if inner: K.plate(rr(w+.13,h+.13,.012,2),.017,(0,0,-depth-.016),(-1,0,0),(0,1,0),holes=[rr(a-.0006,b-.0006,.036)],r=.0035,m=I.varnish); Q=np.array([(sx*(w/2+.035),sy*(h/2+.035)) for sx in(1,-1) for sy in(1,-1)]+[(0,sy*(h/2+.035)) for sy in(1,-1)]); K.many(np.c_[Q,np.full(len(Q),-depth-.0332)],(0,0,-1),SCR,m=I.brass)
    K.pop()
def shell(K,G):
    """sheets, cover strips, rivets, windows"""
    zt=float(roofz(HW))-.004
    for s in(1,-1):
        o=[(s*Y0+(.05 if s>0 else -.05),ZB),(s*Y1-(.03 if s>0 else -.03),ZB),(s*Y1-(.03 if s>0 else -.03),zt),(s*Y0+(.05 if s>0 else -.05),zt)]; o=o if s>0 else [o[1],o[0],o[3],o[2]]; H=[rrect(s*y-WW/2,WZ-WH/2,s*y+WW/2,WZ+WH/2,.05,5) for y in WINS[s]]; H+=[np.array([(DOOR[0],1.046),(DOOR[1],1.046),(DOOR[1],DOOR[3]),(DOOR[0],DOOR[3])])] if s>0 else []
        K.skin(sideF(s),o,H,.055,I.green,w=wiped); K.box((s*(HW-.004),(Y0+Y1)/2,ZB-.004),(.022,Y1-Y0-.06,.011),m=I.green,r=.004)
        for y in WINS[s]: window(K,G,*wallR(s,y,WZ))
        seg=[(Y0+.05,DOOR[0]-.052),(DOOR[1]+.052,Y1-.03)] if s>0 else [(Y0+.05,Y1-.03)]
        for a,b in seg:
            for z,w,h in((2.075,.062,.0046),(3.075 if s<0 else 3.10,.052,.0040),(.985,.062,.0040)):
                if s>0 and z>3 and a<0: b2=-1.72
                else: b2=b
                K.between((s*HW,a,z-w/2),(s*(HW+h),b2,z+w/2),m=I.green,r=.0014,w=0.);
                for dz in((-w*.27,w*.27) if w>.055 else (0,)): p=row((s*(HW+h),a,z+dz),(s*(HW+h),b2,z+dz),.078); K.many(p,(s,0,0),RIV,m=I.green)
            K.between((s*(HW+.0046),a,2.066),(s*(HW+.0050),b,2.084),m=I.cream,r=.0001,w=.1)
        ups=sorted({round(y+d,3) for y in WINS[s] for d in(-.45,.45)}|({-1.10} if s>0 else {-3.8,-2.9,-2.02,-1.0,-.10,.75,1.55,2.42}))
        for ys,z0,z1 in((LOW[s],1.016,2.044),(ups,2.106,3.05)):
            for y in ys:
                if s>0 and z0<2 and y in(-.10,): continue
                K.between((s*HW,y-.026,z0),(s*(HW+.0036),y+.026,z1),m=I.green,r=.0012,w=wiped)
                for d in(-.014,.014): K.many(row((s*(HW+.0036),y+d,z0+.012),(s*(HW+.0036),y+d,z1-.012),.080),(s,0,0),RIV,m=I.green)
        if s>0:
            for y in(-.075,1.476): K.between((HW,y-.026,1.0),(HW+.0036,y+.026,3.06),m=I.green,r=.0012,w=wiped); [K.many(row((HW+.0036,y+d,1.02),(HW+.0036,y+d,3.05),.080),(1,0,0),RIV,m=I.green) for d in(-.014,.014)]
    # ends: behind a flat wall with two windows, in front the wall of the platform with one
    for e,xs in((-1,(-.52,.52)),(1,(0.,))):
        co=.05 if e<0 else .03; R,t=endR(e,0,0); sg=1 if e<0 else -1; x=np.linspace(-HW+co,HW-co,41); top=[(sg*q,float(roofz(q))-.003) for q in x]; top=top if sg>0 else top[::-1]; o=[(-HW+co,ZB),(HW-co,ZB)]+top[::-1]; F=lambda U,R=R,t=t:(np.c_[np.asarray(U),np.zeros(len(U))]@R.T+t,(R[:,2])[None]); K.skin(F,np.array(o),[rrect(sg*q-WW/2,WZ-WH/2,sg*q+WW/2,WZ+WH/2,.05,5) for q in xs],.06,I.green)
        for q in xs: window(K,G,*endR(e,q,WZ))
        y=Y0 if e<0 else Y1
        for z,w,h in((2.075,.062,.0046),(.985,.062,.0040)):
            K.between((-HW+co,y,z-w/2),(HW-co,y+e*h,z+w/2),m=I.green,r=.0014); [K.many(row((-HW+co,y+e*h,z+dz),(HW-co,y+e*h,z+dz),.078),(0,e,0),RIV,m=I.green) for dz in(-w*.27,w*.27)]
        K.between((-HW+co,y+e*.0046,2.066),(HW-co,y+e*.0050,2.084),m=I.cream,r=.0001)
        for q in((-.98,-.06,.06,.98) if e<0 else (-.80,.80)):
            for z0,z1 in((1.016,2.044),(2.106,float(roofz(q))-.05)): K.between((q-.026,y,z0),(q+.026,y+e*.0036,z1),m=I.green,r=.0012); [K.many(row((q+d,y+e*.0036,z0+.012),(q+d,y+e*.0036,z1-.012),.08),(0,e,0),RIV,m=I.green) for d in(-.014,.014)]
        for s in(1,-1):                                                                  # round corners
            r=.05 if e<0 else .03; a=np.linspace(0,np.pi/2,8); P=np.array([[(s*(HW-r+r*math.cos(q)),(Y0+r-r*math.sin(q)) if e<0 else (Y1-r+r*math.sin(q)),z) for q in a] for z in(ZB,1.6,2.3,zt+.02)]); N=np.array([[(s*math.cos(q),e*math.sin(q),0) for q in a] for z in range(4)]); K.grid(P,None,I.green,.5,.5,flip=(s*e<0),n=N.reshape(-1,3))
def roof(K):
    y0,y1=Y0-.055,FY+.02; ys=np.linspace(y0,y1,120); S=np.linspace(AS[0],AS[-1],70); SS,YY=np.meshgrid(S,ys); P,N=onroof(SS,YY,.0)
    sag=.004*np.sin(YY*3.1+SS*2)*np.sin(SS*3+1)+.003*np.sin(YY*7.3)*np.cos(SS*5); P=P+N*sag[...,None]; K.grid(P,np.stack([SS,YY],-1),I.roof,.5); K.grid(P-N*.004,None,I.post,.5,flip=True)
    for s in(1,-1): p,_=onroof(np.full(2,AS[-1]*s),np.array([y0,y1]),-.004); K.rod(p[0],p[1],.0075,10,I.roof); K.between((s*(HW-.002),Y0+.03,zt_()-.075),(s*(HW+.024),Y1,zt_()-.02),m=I.green,r=.004)
    for y in np.r_[np.linspace(y0+.02,y1-.02,8)]:                                        # joints of the sheets with a cover strip and rivets
        p,n=onroof(S,np.full(70,y)); K.sweep(rect(.052,.005,.0015),p+n*.0035,n,m=I.roof,cap=None); q,m=onroof(row((AS[0]+.03,0),(AS[-1]-.03,0),.085)[:,0],0.); [K.many(q+m*.0062+np.array([0,y+d,0]),m,RIV,m=I.roof) for d in(-.015,.015)]
    for e,y in((-1,y0),(1,y1)): p,n=onroof(S,np.full(70,y)); K.sweep(rect(.010,.045,.003),p-n*.016,n,m=I.green if e<0 else I.green,cap=.002)
    # ventilators like small torpedoes, soot and all
    for y in(-4.65,-1.55,.75,4.35):
        z=float(roofz(0)); K.lathe((0,y,z-.01),(0,0,1),[(0,.15),(.012,.15),(.020,.075),(.13,.068)],32,I.roof,.004); K.many([(.128*math.cos(a),y+.128*math.sin(a),z+.0025) for a in np.arange(8)*math.pi/4],(0,0,1),BOLTS,m=I.roof)
        K.lathe((0,y-.27,z+.185),(0,1,0),[(0,.0),(0,.045),(.10,.098),(.115,.098),(.125,.088),(.405,.088),(.415,.098),(.43,.098),(.53,.045),(.53,0)],40,I.roof,.004); [K.lathe((0,y+d,z+.185),(0,1,0),[(0,.0895),(0,.0935),(.012,.0935),(.012,.0895)],40,I.roof,.001) for d in(-.10,.09)]
    x,y=-.80,2.10; z=float(roofz(x)); n=np.interp(x,AP[:,0],AN[:,0]); K.lathe((x,y,z-.03),(n*.6,0,1),[(0,.165),(.02,.165),(.035,.150),(.07,.082),(.10,.080)],40,I.roof,.004); K.cyl((x,y,z-.05),(x,y,z+.36),.0575,36,m=I.iron); K.lathe((x,y,z+.27),(0,0,1),[(0,.0585),(.0,.066),(.03,.066),(.03,.0585)],36,I.iron,.002)
    K.lathe((x,y,z+.385),(0,0,1),[(0,.0),(0,.128),(.004,.130),(.055,.03),(.062,0)],40,I.iron,.003); [K.rod((x+.058*math.cos(a),y+.058*math.sin(a),z+.31),(x+.085*math.cos(a),y+.085*math.sin(a),z+.390),.004,8,I.iron) for a in(.4,2.5,4.6)]
    for s,a,b in((1,-.42,1.86),(-1,-6.3,-4.0)):                                            # rain strips over the door
        q=np.linspace(a,b,24); d=.12+.05*np.abs((q-(a+b)/2)/(b-a)*2)**2; p,n=onroof(s*(AS[-1]-d),q); K.sweep(fil([(-.002,-.002),(.002,-.002),(.002,.022),(-.002,.022)],.0008,2),p,n,m=I.roof)
def zt_(): return float(roofz(HW))
def text(K,txt,cap,R,t,m=None,font=None,sx=1.,sp=1.,off=.0007,al='c',w=0.):
    """lettering like on the other vehicles, painted on"""
    v,f,wd=text2d(txt,cap,font or BOLD,sx,sp); v=v-[wd*{'l':0,'c':.5,'r':1.}[al],0]; K.push(R,t); K.add(np.c_[v,np.full(len(v),off)],f,(0,0,1),v,I.cream if m is None else m,0.,.5,w); K.pop(); return wd
def lettering(K):
    for s,yc in((1,-3.37),(-1,-3.37)):
        text(K,'MAIL',.300,*wallR(s,yc,1.50),sp=1.12,w=.9 if s>0 else 0.); text(K,'GLACIER LINE',.098,*wallR(s,yc,1.265),sp=1.08,w=.35 if s>0 else 0.)
        y=1.98 if s>0 else 1.15; z=1.38; text(K,'Z 55',.105,*wallR(s,3.42 if s>0 else 1.15,1.44)); [text(K,t_,.040,*wallR(s,3.42 if s>0 else 1.15,1.335-.062*i),font=REG) for i,t_ in enumerate(('Mail and pay carriage','Load 4.0 t'))]
        K.push(*wallR(s,5.02 if s>0 else -5.62,1.17)); K.pop()
        for y,t_ in(((3.05,'Tare 11.2 t'),(3.80,'Brake 9 t'),(4.60,'REV 3.9.73')) if s>0 else ((.55,'Tare 11.2 t'),(-.20,'Brake 9 t'),(-1.05,'REV 3.9.73'))): R,t=wallR(s,y,.822,-.046); text(K,t_,.044,R,t,font=REG)
        R,t=wallR(s,-2.62 if s>0 else 2.62,.822,-.046); text(K,'13.0 m',.044,R,t,font=REG); K.push(R,t+np.array([0,0,0])); [K.add([(sg*.115,.022,.0008),(sg*.30,.018,.0008),(sg*.30,.026,.0008)] if sg>0 else [(-.115,.022,.0008),(-.30,.026,.0008),(-.30,.018,.0008)],[[0,1,2,2]],(0,0,1),None,I.cream) for sg in(1,-1)]; K.pop()
    text(K,'Z 55',.085,*endR(-1,0,1.72)); text(K,'MAIL',.085,*endR(-1,0,1.55))
    # the plate with the name of the train hangs on two hooks under the windows; a slot for letters beside the door
    for s,y in((1,3.42),(-1,1.15)):
        R,t=wallR(s,y,1.905,.0052); K.push(R,t); K.plate(rr(.80,.150,.014,4),.0022,(0,0,.010),r=.0010,m=I.enamel,seg=4); [K.box((sx*.29,.070,.010),(.022,.050,.016),r=.002,m=I.black) for sx in(1,-1)]; [K.box((sx*.29,-.070,.008),(.022,.030,.014),r=.002,m=I.black) for sx in(1,-1)]; K.pop(); text(K,'NIGHT TRAIN',.062,R,t-np.array([0,0,.031]),I.enamelb,sp=1.05,off=.0126); K.push(R,t); q=rr(.776,.126,.010,4); ringline(K,q,.0024,.0126,I.enamelb); K.pop()
    R,t=wallR(1,1.95,1.80,.0); K.push(R,t); K.plate(rr(.285,.125,.010,4),.004,r=.0014,m=I.brass,w=.8); K.many([(sx*.128,sy*.048,.0041) for sx in(1,-1) for sy in(1,-1)],(0,0,1),SCR,m=I.brass); K.plate(rr(.215,.046,.006,3),.0032,(0,-.012,.0062),r=.0012,m=I.brass,w=.9); K.rod((-.108,.012,.0085),(.108,.012,.0085),.0038,10,I.brass); K.box((0,.020,.013),(.235,.004,.024),m=I.brass,r=.0012); K.pop(); text(K,'LETTERS',.021,R,t+np.array([0,0,.033]),I.black,off=.0044,sp=1.1)
def ringline(K,q,w,z,m):
    n=len(q); t=np.roll(q,-1,0)-np.roll(q,1,0); nn=unit(np.stack([t[:,1],-t[:,0]],1)); a=q-nn*w/2; b=q+nn*w/2; i=np.arange(n); j=(i+1)%n; K.add(np.c_[np.concatenate([a,b]),np.full(2*n,z)],np.stack([i,n+i,n+j,j],1),(0,0,1),None,m,0.)
def leaf(K,G):
    """the sliding door: open, it hangs outside on its rail"""
    y0,y1,z0,z1=-1.685,-.075,1.036,3.066; x=HW+.036; th=.034; K.push(*wallR(1,(y0+y1)/2,0,.036)); w=y1-y0; W=lambda v:wiped(v); wz=2.50; hole=rr(.44,.38,.04)+[0,wz]
    K.plate([(-w/2,z0),(w/2,z0),(w/2,z1),(-w/2,z1)],.026,(0,0,0),holes=[hole],r=.002,m=I.green,h=.07,w=W)
    fr=lambda a,b,c,d:K.between((a,b,.026),(c,d,th),m=I.green,r=.0022,w=W); e=.085; fr(-w/2,z0,-w/2+e,z1); fr(w/2-e,z0,w/2,z1); fr(-w/2+e,z0,w/2-e,z0+.11); fr(-w/2+e,z1-.09,w/2-e,z1); fr(-w/2+e,2.03,w/2-e,2.12)
    P=np.concatenate([row((s*(w/2-.022),z0+.03),(s*(w/2-.022),z1-.03),.082) for s in(1,-1)]+[row((s*(w/2-.063),z0+.13),(s*(w/2-.063),z1-.11),.082) for s in(1,-1)]+[row((-w/2+.10,z),(w/2-.10,z),.082) for z in(z0+.025,z0+.088,z1-.024,z1-.070,2.045,2.106)]); K.many(np.c_[P,np.full(len(P),th)],(0,0,1),RIV,m=I.green)
    K.between((-w/2+.001,2.066,th),(w/2-.001,2.084,th+.0004),m=I.cream,r=.0001,w=W)
    K.bar(fil([(-.018,0),(.018,0),(.018,.010),(-.018,.010)],.002,2),(-w/2+.10,1.17,.026),(w/2-.10,2.00,.026),(0,0,1),m=I.green)
    q=rr(.52,.46,.05)+[0,wz]; K.plate(q,.007,(0,0,.026),holes=[rr(.415,.355,.035)+[0,wz]],r=.0025,m=I.green); K.many([(sx*.236,wz+sy*.2,.0332) for sx in(1,0,-1) for sy in(1,-1)]+[(sx*.236,wz,.0332) for sx in(1,-1)],(0,0,1),DOMES,m=I.black); K.tube(np.c_[rr(.408,.348,.033)+[0,wz],np.full(24,.030)],.0055,8,I.rubber,close=True); ringwall(K,hole,.026,0,I.black)
    for a in np.linspace(-.21,.21,6)[1:-1]: K.rod((a,wz-.19,.010),(a,wz+.19,.010),.006,10,I.black,ends='flat')
    G.push(*wallR(1,(y0+y1)/2,0,.036)); q=rr(.41,.35,.03)+[0,wz]; G.add(np.c_[q,np.full(len(q),.020)],ears(q),(0,0,1),q,ix('window_glass')); G.pop()
    # handle, latch, hasp and an open padlock at the leading edge
    hx=w/2-.042; [K.lathe((hx,z,th),(0,0,1),[(0,.021),(.004,.021),(.006,.012),(.030,.0105)],24,I.black,.0015) for z in(1.83,2.27)]; K.rod((hx,1.80,th+.036),(hx,2.30,th+.036),.0115,18,I.worn,w=.9,c=.8)
    K.box((hx-.010,1.60,th+.004),(.092,.150,.008),m=I.black,r=.002,w=.7); K.many([(hx-.010+a,1.60+b,th+.008) for a in(-.034,.034) for b in(-.062,.062)],(0,0,1),BOLTS,m=I.black); K.lathe((hx-.010,1.625,th+.007),(0,0,1),[(0,.020),(.012,.018),(.014,.011),(.030,.011)],24,I.worn,.002); K.sweep(rect(.018,.0085,.003),np.array([(hx-.010,1.625,th+.034),(hx-.055,1.622,th+.036),(hx-.130,1.612,th+.034),(hx-.150,1.610,th+.030)]),(0,0,1),m=I.worn,size=[1.1,1.,.95,1.1],w=.9)
    K.plate([(-.020,-.045),(.020,-.045),(.020,.045),(-.020,.045)],.004,(w/2-.030,1.375,th),r=.0012,cr=.006,m=I.worn); K.tube(bend([(w/2-.030,1.360,th),(w/2-.030,1.360,th+.030),(w/2-.030,1.390,th+.030),(w/2-.030,1.390,th)],.011,6),.0036,10,I.worn); padlock(K,(w/2-.030,1.3605,th+.030)); K.pop()
    # rail, rollers, guide below, stops
    K.between((HW+.006,-1.86,3.088),(HW+.016,1.62,3.128),m=I.black,r=.0015)
    for y in np.arange(-1.78,1.6,.42): K.box((HW+.004,y,3.112),(.012,.05,.060),m=I.black,r=.002); K.many([(HW+.0163,y,3.108)],(1,0,0),BOLTS,m=I.black)
    for y in(-1.42,-.34):
        K.lathe((HW+.004,y,3.146),(1,0,0),[(0,.0),(0,.024),(.003,.028),(.006,.0205),(.016,.0205),(.019,.028),(.022,.024),(.022,0)],32,I.worn,.001); K.box((HW+.034,y,3.105),(.006,.050,.125),m=I.black,r=.0018); K.many([(HW+.037,y,3.146),(HW+.037,y-.012,3.052),(HW+.037,y+.012,3.052)],(1,0,0),BOLTS,m=I.black)
    K.sweep(fil([(-.016,0),(.016,0),(.016,.016),(.0125,.016),(.0125,.004),(-.0125,.004),(-.0125,.016),(-.016,.016)],.0012,2),[(HW+.048,-1.80,.999),(HW+.048,1.53,.999)],m=I.black); [K.box((HW+.024,y,.992),(.060,.040,.012),m=I.black,r=.002) for y in np.arange(-1.7,1.55,.40)]; [K.box((HW+.053,y,1.026),(.016,.07,.026),m=I.black,r=.002) for y in(-1.45,-.30)]
    [K.cyl((HW+.004,y,1.55),(HW+.034,y,1.55),.022,24,m=I.rubber,e=.004) for y in(-1.735,)]
def padlock(K,p,a=14.):
    """an old padlock hangs open in the staple"""
    K.push(rot((0,0,1),a),p); c=(0,-.052); q=[(-.026,-.020),(.026,-.020),(.026,.016),(.018,.024),(-.018,.024),(-.026,.016)]; K.plate(q,.017,(c[0],c[1],-.0085),r=.0035,cr=.007,m=I.brass,w=.6); K.tube([(c[0]+.0155*math.cos(t),c[1]+.030+.022*math.sin(t) if t>=0 else c[1]+.030,0) for t in np.linspace(0,math.pi,14)]+[(-.0155,c[1]+.020,0)],.0036,10,I.steel); K.rod((.0155,c[1]+.030,0),(.0155,c[1]+.034,0),.0036,10,I.steel); K.box((0,c[1]-.004,.0088),(.004,.010,.001),m=I.black,r=.0003); K.pop()
def rails(K):
    """what one holds on to, and the steps"""
    def grab(p,q,n,r=.0125,o=.055): p,q,n=(np.asarray(z,float) for z in(p,q,n)); K.tube(bend([p,p+n*o,q+n*o,q],.028,7),r,14,I.worn,w=.85,c=.7); [K.lathe(z,n,[(0,.027),(.006,.027),(.008,.0165),(.016,.014)],24,I.black,.0015) for z in(p,q)]
    grab((HW+.004,1.575,1.30),(HW+.004,1.575,2.42),(1,0,0)); [grab((s*(HW+.004),5.52,1.22),(s*(HW+.004),5.52,2.28),(s,0,0)) for s in(1,-1)]
    def ladder(y0,y1,s,xs=((1.10,1.36,.750),(1.13,1.40,.440),(1.16,1.43,.130)),top=.90,wood=True):
        for y in(y0+.012,y1-.012):
            K.sweep(rect(.050,.009,.002),[(s*(xs[0][0]+.02),y,top),(s*(xs[0][0]+.03),y,.60),(s*(xs[2][0]+.05),y,xs[2][2]-.02)],(s,0,0),m=I.black); K.many([(s*(xs[0][0]+.02),y+(.0055 if y>y0+.1 else -.0055),top-.03)],(0,1 if y>y0+.1 else -1,0),BOLTS,m=I.black)
            for a,b,z in xs: K.sweep(rect(.030,.007,.0015),[(s*(a+.035),y,z-.13),(s*(b-.02),y,z-.032)],(0,1,0),m=I.black)
        for a,b,z in xs:
            if wood:
                n=2; d=(b-a-.012)/n
                for i in range(n): K.box((s*(a+.006+d*(i+.5)),(y0+y1)/2,z-.016),(d-.007,y1-y0-.030,.032),r=.006,m=I.floor,ins=.012,w=lambda v,yc=(y0+y1)/2,h=(y1-y0)/2:.9*np.exp(-np.abs((v[:,1]-yc)/h/.62)**4),v0=PLANK[(i*3+int(z*10))%13])
            K.sweep(fil([(0,0),(.034,0),(.034,.004),(.004,.004),(.004,.030),(0,.030)],.001,2),[(s*(b+.001),y0 if s>0 else y1,z-.036),(s*(b+.001),y1 if s>0 else y0,z-.036)],m=I.black); K.many([(s*(b+.0015),q,z-.018) for q in np.linspace(y0+.06,y1-.06,4)],(s,0,0),BOLTS,m=I.black)
    ladder(.10,1.30,1); [ladder(5.72,6.30,s,((1.02,1.28,.750),(1.04,1.30,.440),(1.06,1.32,.130))) for s in(1,-1)]
PLANK=[.1587,.3130,.4678,.6211,.7744,.9292,1.086,1.2368,1.387,1.5445,1.70,1.8535,2.0054]           # where the boards lie in the picture wood_floor_worn
def U(h,b,t=.008,f=.011): return fil([(0,0),(b,0),(b,f),(t,f),(t,h-f),(b,h-f),(b,h),(0,h)],[.001,.003,.006,.010,.010,.006,.003,.001],3)          # rolled channel: back at 0, flanges to +
def Lp(a,t=.007): return fil([(0,0),(a,0),(a,t),(t,t),(t,a),(0,a)],[.001,.003,.003,.007,.003,.003],3)
def under(K):
    """frame, trusses, tank, battery box, brake gear"""
    m=I.black; z0,h=.735,.215
    for s in(1,-1):
        pr=U(h,.075) if s<0 else tuple(np.stack([q[:,0]*-1,q[:,1]],1)[::-1] if k<2 else q[::-1] for k,q in enumerate(U(h,.075))); K.sweep(pr,[(s*1.254,-FY+.05,z0),(s*1.254,FY-.05,z0)],m=m); K.many(np.concatenate([row((s*1.2545,-6.3,z),(s*1.2545,6.3,z),.42) for z in(.775,.915)]),(s,0,0),RIVB,m=m)
        pr=U(.18,.06) if s<0 else tuple(np.stack([q[:,0]*-1,q[:,1]],1)[::-1] if k<2 else q[::-1] for k,q in enumerate(U(.18,.06))); K.sweep(pr,[(s*.36,-FY+.05,.765),(s*.36,FY-.05,.765)],m=m)
        # truss: a rod under tension over two posts
        P=bend([(s*.98,-3.05,.745),(s*.98,-1.05,.365),(s*.98,1.05,.365),(s*.98,3.05,.745)],.05,5); K.tube(P,.0145,12,m); K.lathe((s*.98,-.10,.365),(0,1,0),[(0,.016),(0,.026),(.2,.026),(.2,.016)],6,I.rusty,.002)
        for y in(-1.05,1.05): K.sweep(rect(.055,.055,.004),[(s*.98,y,.38),(s*.98,y,.735)],(0,1,0),m=m); K.box((s*.98,y,.374),(.07,.11,.016),m=m,r=.003); K.box((s*.98,y,.728),(.13,.16,.014),m=m,r=.003)
        for y in(-3.10,3.10): K.box((s*.98,y+.04*np.sign(y),.735),(.055,.20,.05),m=m,r=.006)
    for y in(-5.3,-4.1,-2.7,-1.6,-.5,.6,1.7,2.8,4.1,5.3): K.sweep(U(.14,.055),[(-1.18,y,.80),(1.18,y,.80)],m=m)
    K.between((-1.245,-6.44,.955),(1.245,6.44,1.012),m=m,r=.002)                            # the floor from below
    for y,e in((-FY,-1),(FY,1)):                                                         # head beams with everything that hangs there
        K.box((0,y-e*.030,.900),(2.52,.060,.250),m=m,r=.006); K.plate([(-.30,.485),(.30,.485),(.36,.62),(.36,1.0),(-.36,1.0),(-.36,.62)],.016,(0,y,0),(-e,0,0) if e>0 else (1,0,0),(0,0,1),cr=.02,r=.003,m=m)
        K.many([(x,y+e*.0165,z) for x in(-.30,-.10,.10,.30) for z in(.93,)]+[(x,y+e*.0165,z) for x in(-.24,.24) for z in(.53,.80)],(0,e,0),BOLT,m=m); K.many(row((-1.2,y+e*.0005,.985),(1.2,y+e*.0005,.985),.13),(0,e,0),RIVB,m=m)
        # central buffer of the same height as on the engine
        K.lathe((0,y+e*.016,.715),(0,e,0),[(0,.0),(0,.142),(.016,.142),(.020,.112),(.155,.104),(.168,.078),(.29,.076)],64,m,.005); K.many([(.124*math.cos(a),y+e*.032,.715+.124*math.sin(a)) for a in np.arange(8)*math.pi/4+.39],(0,e,0),BOLTS,m=m); K.lathe((0,y+e*.172,.715),(0,e,0),[(0,.0785),(0,.094),(.022,.094),(.022,.0785)],48,I.worn,.003)
        nx=33; X=np.linspace(-.29,.29,nx); q,nn,_=fil(rr(.58,.40,.06,2),.0,1); q=rr(.58,.40,.075,8); yy=lambda x:BUF*e-e*.36*x**2; V=[];
        pts,tri=fill(q,h=.035); F=np.c_[pts[:,0]*-e,yy(pts[:,0]),pts[:,1]+.715]; NN=unit(np.c_[np.sign(e)*0+.72*pts[:,0]*-e*1.,np.full(len(pts),e*1.),np.zeros(len(pts))]); K.add(F,tri,NN,pts,I.grease,.5,.5); K.add(F-[0,e*.030,0],tri[:,::-1],-NN,pts,m,.5,.5); i=np.arange(len(q)); j=(i+1)%len(q); t=np.roll(q,-1,0)-np.roll(q,1,0); n2=unit(np.stack([t[:,1],-t[:,0]],1)); A=np.c_[q[:,0]*-e,yy(q[:,0]),q[:,1]+.715]; K.add(np.concatenate([A-[0,e*.030,0],A]),np.stack([i,j,len(q)+j,len(q)+i],1),np.tile(np.c_[n2[:,0]*-e,np.zeros(len(q)),n2[:,1]],(2,1)),None,m,.5,.9)
        for s in(1,-1): hook(K,s*.42,y+e*.016,.735,e,s*e>0)
        brakepipe(K,e);
        # socket of the heating cable
        x=.62*e; K.box((x,y+e*.030,.850),(.11,.060,.13),m=m,r=.010); K.lathe((x,y+e*.055,.845),(0,e*.8,-.6),[(0,.036),(.05,.036),(.055,.030),(.055,0)],24,m,.003); K.tube(curve([(x,y+e*.035,.79),(x,y+e*.07,.66),(x+.05,y+e*.10,.52),(x+.16,y+e*.09,.47),(x+.26,y+e*.05,.56),(x+.29,y+e*.02,.68)],30),.0125,12,I.rubber); K.box((x+.29,y+e*.018,.72),(.06,.036,.08),m=m,r=.006)
    # brake cylinder, tank, levers
    K.lathe((.05,-1.02,.60),(0,1,0),[(0,0),(0,.115),(.03,.155),(.05,.165),(.07,.165),(.075,.150),(.34,.150),(.345,.165),(.365,.165),(.38,.140),(.40,.05),(.46,.045)],48,m,.004); K.many([(.05+.157*math.cos(a),-.655,.60+.157*math.sin(a)) for a in np.arange(12)*math.pi/6],(0,1,0),BOLTS,m=m); K.tube([(.05,-.57,.60),(.05,-.20,.60)],.02,14,I.worn); K.sweep(rect(.05,.018,.003),[(.05-.26,-.21,.60),(.05+.26,-.21,.60)],(0,0,1),m=m)
    for x,y0,y1 in((.78,-2.55,-1.35),): K.lathe((x,y0,.590),(0,1,0),[(0,0),(.02,.09),(.06,.145),(.09,.155),(1.11,.155),(1.14,.145),(1.18,.09),(1.20,0)],56,m,.004); [K.tube(np.array([(x+.160*math.cos(a),y,.590+.160*math.sin(a)) for a in np.linspace(0,2*np.pi,49)[:-1]]),.006,6,m,close=True) for y in(-2.28,-1.62)]; [K.sweep(rect(.04,.008,.002),[(x+sx*.158,y,.60),(x+sx*.158,y,.80)],(0,1,0),m=m) for sx in(1,-1) for y in(-2.28,-1.62)]; K.lathe((x,-1.95,.44),(0,0,-1),[(0,.016),(.03,.016),(.035,.010),(.06,.010),(.06,0)],16,I.brass,.001)
    for a,b in(((.31,-.21,.60),(.31,-2.9,.50)),((-.21,-.21,.60),(-.21,2.9,.50))): K.tube([a,b],.0135,12,I.rusty); K.sweep(rect(.05,.02,.003),[np.array(a)-[0,.07*np.sign(b[1]),0],np.array(a)+[0,.02*np.sign(b[1]),0]],m=m)
    # battery box and tool box on the left, both with doors
    for y0,y1,x0,x1,zz0,zz1 in((-1.45,-.45,-1.16,-.70,.375,.800),(.30,1.20,-1.16,-.80,.42,.800)):
        K.between((x0,y0,zz0),(x1,y1,zz1),m=m,r=.008); K.between((x0-.010,y0+.025,zz0+.022),(x0,y1-.025,zz1-.022),m=m,r=.004); [K.box((x0-.012,y,zz0+.018),(.018,.09,.030),m=m,r=.004) for y in(y0+.2,y1-.2)]; [K.lathe((x0-.010,y,(zz0+zz1)/2+.08),(-1,0,0),[(0,.017),(.006,.017),(.010,.010),(.018,.010),(.018,0)],20,I.worn,.0015) for y in(y0+.12,y1-.12)]; K.many([(x0-.0102,y,zz) for y in np.linspace(y0+.05,y1-.05,8) for zz in(zz0+.04,zz1-.04)],(-1,0,0),RIV,m=m); [K.sweep(rect(.05,.008,.002),[((x0+x1)/2,y,zz1-.01),((x0+x1)/2,y,zz1+.10)],(1,0,0),m=m) for y in(y0+.1,y1-.1)]
    # pipes and cables along the frame
    for x,z,r in((-.55,.735,.021),(-.60,.80,.0125),(.55,.80,.0125),(.60,.80,.0095)): y0=5.95 if r>.02 else 5.6; K.tube([(x,-y0,z),(x,-2,z+.004),(x,1,z-.004),(x,y0,z)],r,14,m); [K.box((x,y,z+r+.008),(.05,.03,.02),m=m,r=.003) for y in np.arange(-5.4,5.6,1.2)]
def hook(K,x,y,z,e,screwed):
    """draw hook with its screw coupling hung up"""
    R=np.array([[1,0,0],[0,e,0],[0,0,1]],float); K.push(R,(x,y,z)); K.box((0,.008,0),(.13,.016,.17),m=I.black,r=.005); K.many([(a,.0165,b) for a in(-.045,.045) for b in(-.062,.062)],(0,1,0),BOLTS,m=I.black)
    c=[(0,.0),(.085,.0),(.105,.012),(.112,.040),(.100,.062),(.082,.060),(.088,.040),(.080,.028),(.060,.026),(.036,.034),(.0,.040)]; K.push(np.array([[0,0,1],[1,0,0],[0,1,0]],float),(0,.014,-.030)); K.plate([(a*1.15,b*1.2) for a,b in c],.034,(0,0,-.017),r=.006,cr=.008,m=I.rusty); K.pop(); K.cyl((-.028,.058,-.012),(.028,.058,-.012),.013,20,m=I.worn)
    if screwed:                                                                          # link, screw with its handle, bow: hangs down
        for q in(-.027,.027): K.sweep(rect(.024,.010,.003),[(q,.058,-.012),(q*1.1,.066,-.135)],(0,1,0),m=I.rusty)
        K.cyl((-.048,.066,-.135),(.048,.066,-.135),.016,20,m=I.rusty); K.lathe((0,.066,-.112),(0,.02,-1),[(0,.010),(.0,.014),(.20,.014),(.205,.0)],18,I.grease,.002); K.rod((0,.070,-.215),(.115,.072,-.245),.007,10,I.rusty); K.lathe((.112,.072,-.244),(1,.02,-.26),[(0,0),(.0,.014),(.028,.014),(.030,0)],16,I.rusty,.005); K.cyl((-.052,.070,-.262),(.052,.070,-.262),.016,20,m=I.rusty); K.tube(bend([(-.043,.070,-.262),(-.045,.074,-.375),(0,.076,-.425),(.045,.074,-.375),(.043,.070,-.262)],.05,8),.0125,12,I.rusty)
    K.pop()
def brakepipe(K,e):
    """the brake pipe comes out under the head beam: tap, hose, coupling head. In front (uphill) the tap was turned closed by hand"""
    x,y,z=TAP; x=x*e; y=FY*e; R=np.array([[1,0,0],[0,e,0],[0,0,1]],float); K.push(R,(x,y,z)); m=I.rusty
    K.tube([(0,-.55,0),(0,-.05,0)],.021,18,I.black); K.box((0,-.085,.045),(.07,.022,.10),m=I.black,r=.004); K.tube(bend([(-.026,-.085,.03),(-.028,-.085,-.018),(0,-.085,-.030),(.028,-.085,-.018),(.026,-.085,.03)],.02,5),.0045,8,I.worn)
    # the tap: cast body, plug with a square, lever across the pipe
    K.lathe((0,-.052,0),(0,1,0),[(0,.0),(0,.029),(.006,.031),(.022,.031),(.026,.024),(.034,.024)],6,m,.003); K.lathe((0,-.024,0),(0,1,0),[(0,.024),(.010,.026),(.030,.034),(.058,.036),(.086,.034),(.104,.026),(.112,.0235)],32,m,.004); K.lathe((0,.034,-.044),(0,0,1),[(0,0),(.0,.017),(.004,.021),(.012,.029),(.070,.032),(.078,.030),(.080,.024),(.084,.022),(.084,0)],32,m,.003); K.lathe((0,.034,-.062),(0,0,1),[(0,0),(0,.011),(.016,.011),(.018,.018),(.020,.018)],6,m,.0015)
    K.box((0,.034,.047),(.015,.015,.018),m=I.worn,r=.002); a=np.array([(0,.034,.052),(-.030,.034,.056),(-.075,.035,.060),(-.118,.036,.050),(-.132,.036,.046)]); K.sweep(rect(.021,.0085,.003),a,(0,0,1),m=I.red,size=[1.25,1.05,.92,1.05,1.0],w=.35); K.lathe((0,.034,.0565),(0,0,1),[(0,0),(0,.0165),(.006,.0165),(.009,.011),(.009,0)],6,I.worn,.001); K.rod((0,.034,.050),(0,.034,.072),.005,10,I.worn)
    # elbow, sleeve, hose, clip, head
    d=unit((0,.62,-.78)); p=np.array([0,.086,-.003]); K.lathe(p,d,[(0,.026),(.012,.030),(.020,.030),(.024,.024),(.036,.0225),(.040,.0265),(.060,.0265)],30,m,.003); h=p+d*.045; H=curve([h,h+d*.075,h+np.array([0,.118,-.185]),h+np.array([.010,.112,-.330]),h+np.array([.022,.070,-.440])],46); K.tube(H,.0235,20,I.rubber);
    for i in range(3,43,2): t=unit(H[i+1]-H[i-1]); K.tube(ringat(H[i],t,.0236),.0012,5,I.rubber,close=True,c=.8)
    for i,q in((2,H[1]),(-3,H[-3])): t=unit(H[i+1]-H[i-1]); K.tube(ringat(q,t,.0252),.0035,8,I.worn,close=True); s=np.cross(t,[1,0,0]); K.box(q+s*.031,(.020,.016,.012),frame(t,(1,0,0)),r=.002,m=I.worn)
    t=unit(H[-1]-H[-2]); q=H[-1]; K.lathe(q-t*.01,t,[(0,.024),(.03,.0255),(.036,.030),(.050,.030),(.055,.024),(.075,.026)],28,m,.003); c=q+t*.092; n=np.cross(t,[1,0,0]); K.lathe(c-np.array([.017,0,0]),(1,0,0),[(0,0),(0,.030),(.004,.034),(.026,.034),(.030,.030),(.034,.030),(.036,.019),(.030,.017),(.030,0)],36,m,.002); K.tube(ringat(c+np.array([.0185,0,0]),(1,0,0),.0215),.0036,8,I.rubber,close=True); K.box(c+t*.030+n*.022,(.030,.022,.052),frame(t,(1,0,0)),r=.005,m=m); K.tube(bend([c+t*.028-n*.020+[-.016,0,0],c+t*.062-n*.030+[-.016,0,0],c+t*.066+n*.020+[-.016,0,0]],.02,5),.007,8,m)
    K.pop()
def ringat(c,t,r,n=26): F=frame(t); a=np.arange(n)*2*np.pi/n; return np.asarray(c)+(np.cos(a)[:,None]*F[:,0]+np.sin(a)[:,None]*F[:,1])*r
def platform(K,G):
    """the open platform uphill: here one stands, bends down and turns the tap"""
    for i,x in enumerate(np.linspace(-1.09,1.09,11)): K.box((x,6.01,FL-.017),(.2115,.86,.034),g=1,r=.004,ins=.014,m=I.floor,v0=PLANK[(i*5)%13]) if abs(x)<9 and False else None
    n=13; w=2.44/n
    for i in range(n): K.box((-1.22+w*(i+.5),6.030,FL-.017),(w*.985-.002,.845,.034),g=1,r=.004,ins=.014,m=I.floor,v0=PLANK[(i*5)%13],w=lambda v:.75*np.exp(-((v[:,0]/1.05)**4)))
    K.sweep(fil([(0,0),(.05,0),(.05,.005),(.005,.005),(.005,.045),(0,.045)],.0012,2),[(-1.235,6.452,FL-.040),(1.235,6.452,FL-.040)],m=I.black)
    for s in(1,-1):
        K.sweep(Lp(.052,.006),[(s*1.262,6.468,1.00),(s*1.262,6.468,float(roofz(1.262))-.012)],(-s,0,0) if s>0 else (0,-1,0),m=I.green); K.many([(s*1.24,6.4685,z) for z in(1.03,1.09)],(0,1,0),BOLTS,m=I.green)
        K.sweep(rect(.035,.008,.002),[(s*1.250,6.44,FL+.93),(s*1.250,5.61,FL+.93)],(0,0,1),m=I.worn); c=np.array([(s*1.262,6.40+(5.64-6.40)*t,FL+.52-.10*math.sin(math.pi*t)) for t in np.linspace(0,1,30)]) if s<0 else curve([(1.262,5.640,FL+.515),(1.256,5.642,FL+.40),(1.238,5.648,FL+.16),(1.214,5.660,FL+.035),(1.175,5.690,FL+.008),(1.110,5.735,FL+.007),(1.050,5.725,FL+.007),(1.035,5.670,FL+.007),(1.085,5.645,FL+.008),(1.130,5.672,FL+.016)],60); chain(K,c)                      # on the right somebody unhooked it and never hooked it in again
    # the dash: sheet with a rail, painted like the sides
    y=6.452; F=lambda U:(np.c_[-np.asarray(U)[:,0],np.full(len(U),y+.0),np.asarray(U)[:,1]],np.array([[0,1.,0]])); o=rrect(-1.225,FL+.04,1.225,FL+.90,.02,4); K.skin(F,o,(),.08,I.green); K.skin(lambda U:(np.c_[np.asarray(U)[:,0],np.full(len(U),y-.003),np.asarray(U)[:,1]],np.array([[0,-1.,0]])),o,(),.12,I.green)
    K.sweep(fil([(-.024,-.004),(.024,-.004),(.026,.004),(.018,.012),(-.018,.012),(-.026,.004)],.004,3),[(-1.24,y,FL+.912),(1.24,y,FL+.912)],m=I.worn,w=.8); [K.between((x-.02,y-.012,FL),(x+.02,y-.003,FL+.905),m=I.green,r=.002) for x in(-.80,0,.80)]
    for z in(FL+.075,FL+.86): K.between((-1.225,y,z-.022),(1.225,y+.0036,z+.022),m=I.green,r=.0012); K.many(row((-1.2,y+.0036,z),(1.2,y+.0036,z),.082),(0,1,0),RIV,m=I.green)
    K.between((-1.2,y+.0002,FL+.70),(1.2,y+.0006,FL+.718),m=I.cream,r=.0001); text(K,'Z 55',.085,np.array([[-1,0,0],[0,0,1],[0,1,0]],float),np.array([0,y+.0002,FL+.42]))
    # handbrake: column, spindle, wheel with a handle
    x,yy=.62,6.27; K.lathe((x,yy,FL),(0,0,1),[(0,.0),(0,.075),(.012,.075),(.018,.045),(.05,.034),(.80,.030),(.82,.042),(.865,.042),(.87,.030)],32,I.green,.004); K.many([(x+.058*math.cos(a),yy+.058*math.sin(a),FL+.012) for a in(.78,2.36,3.93,5.5)],(0,0,1),BOLTS,m=I.green); K.cyl((x,yy,FL+.86),(x,yy,FL+1.02),.015,20,m=I.worn); c=np.array([x,yy,FL+.985]); K.tube(ringat(c,(0,0,1),.185,64),.0135,14,I.worn,close=True,w=.8,c=.75); K.lathe(c-[0,0,.03],(0,0,1),[(0,.016),(0,.034),(.05,.034),(.056,.026),(.060,.0)],28,I.black,.004)
    for a in np.arange(5)*2*np.pi/5+.3: d=np.array([math.cos(a),math.sin(a),0]); K.tube(curve([c+d*.028,c+d*.10+[0,0,-.012],c+d*.176],9),.0085,10,I.black)
    d=np.array([math.cos(.95),math.sin(.95),0]); K.lathe(c+d*.185+[0,0,.010],(0,0,1),[(0,.007),(.012,.007),(.014,.013),(.050,.0165),(.095,.014),(.102,.006),(.102,0)],24,I.pine,.003,w=.8); K.sweep(rect(.03,.006,.0015),[(x,yy+.02,FL+.60),(x,y-.012,FL+.60)],(0,0,1),m=I.black)
    K.plate(rr(.13,.10,.006,3),.002,(x,yy-.0315,FL+.70),(1,0,0),(0,0,1),r=.0008,m=I.brass); text(K,'BRAKE',.016,np.array([[1,0,0],[0,0,-1],[0,1,0]],float),np.array([x,yy-.0336,FL+.715]),I.black); text(K,'ON  >',.012,np.array([[1,0,0],[0,0,-1],[0,1,0]],float),np.array([x,yy-.0336,FL+.685]),I.black)
    K.cyl((x,yy,FL-.33),(x,yy,FL-.03),.014,14,m=I.rusty)
    # under the roof: boards, a bow, a hook for the lantern
    for i in range(18):
        a,b=(-1.225+2.45*i/18,-1.225+2.45*(i+1)/18); q=[(a+.0015,5.605),(b-.0015,5.605),(b-.0015,6.46),(a+.0015,6.46)]; zz=[float(roofz(t,-.030)) for t in(a,b,b,a)]; K.add([(u,v,z) for (u,v),z in zip(q,zz)],[[0,3,2,1]],(0,0,-1),[(0,0),(.13,0),(.13,.85),(0,.85)],I.post,None,.5)
    S=np.linspace(-1.27,1.27,60); K.sweep(rect(.055,.075,.006),np.array([(t,6.47,float(roofz(t,-.045))) for t in S]),(0,0,1),m=I.green); K.tube(bend([(-.35,6.10,3.45),(-.35,6.10,3.30),(-.32,6.10,3.26),(-.29,6.10,3.29)],.02,5),.0045,8,I.worn)
def chain(K,P,r=.0035,L=.034,m=None):
    """links along a line"""
    m=I.rusty if m is None else m; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; n=max(int(d[-1]/(L*.72)),2); s=np.linspace(0,d[-1],n); Q=np.stack([np.interp(s,d,P[:,i]) for i in range(3)],1); a=np.linspace(0,2*np.pi,15)[:-1]; o=np.stack([np.clip(np.cos(a)*L*.62,-L*.36,L*.36)+np.cos(a)*L*.10,np.sin(a)*L*.30,0*a],1)
    for i,q in enumerate(Q): t=unit(Q[min(i+1,n-1)]-Q[max(i-1,0)]); f=frame(t,(0,0,1) if abs(t[2])<.9 else (1,0,0)); X=f[:,2]; Y=f[:,i%2]; K.tube(q+o[:,:1]*X+o[:,1:2]*Y,r,6,m,close=True)
def back(K):
    """what hangs on the wall downhill: tail lamps, rungs, rails, hose holder"""
    y=Y0
    for s in(1,-1):
        x=s*1.02; z=1.62; K.box((x,y-.022,z-.115),(.075,.044,.010),m=I.black,r=.002); K.box((x,y-.004,z-.08),(.06,.008,.12),m=I.black,r=.002); K.push(None,(x,y-.095,z)); K.between((-.062,-.062,-.105),(.062,.062,.075),m=I.black,r=.008); K.lathe((0,-.060,-.012),(0,-1,0),[(0,.0),(0,.062),(.016,.062),(.020,.056),(.020,.050)],40,I.black,.002); K.lathe((0,-.060,-.012),(0,-1,0),[(.006,.050),(.016,.046),(.026,.030),(.030,.0)],40,I.red,.004,w=.4); K.lathe((0,0,.075),(0,0,1),[(0,.045),(.02,.045),(.034,.020),(.050,.020),(.050,0)],28,I.black,.003); K.tube(bend([(-.055,0,.05),(-.060,0,.135),(.060,0,.135),(.055,0,.05)],.035,7),.0045,10,I.black); K.box((0,.075,-.02),(.05,.030,.06),m=I.black,r=.004); K.pop()
        for z0,z1,xx in((1.18,2.30,s*1.235),): K.tube(bend([(xx,y-.002,z0),(xx,y-.058,z0),(xx,y-.058,z1),(xx,y-.002,z1)],.028,7),.0125,14,I.worn,c=.7)
    for z in np.arange(1.32,3.1,.31): K.tube(bend([(.72,y-.002,z),(.72,y-.062,z),(.94,y-.062,z),(.94,y-.002,z)],.02,5),.0095,12,I.worn,c=.7); [K.box((x,y-.004,z),(.036,.006,.05),m=I.black,r=.0015) for x in(.72,.94)]
def bogie(K):
    """frame of riveted plates, leaf springs over the axle boxes, bolster on coil springs, blocks on every wheel"""
    m=I.black; A=.90
    for s in(1,-1):
        X=s*.700; hole=lambda c:[(c-.150,.30),(c+.150,.30),(c+.150,.545),(c-.150,.545)]; o=[(-1.26,.560),(-1.20,.50),(-1.085,.47),(-1.085,.33),(-1.050,.30),(-1.050,.545),(-.750,.545),(-.750,.30),(-.715,.33),(-.70,.44),(-.52,.485),(-.36,.40),(.36,.40),(.52,.485),(.70,.44),(.715,.33),(.750,.30),(.750,.545),(1.050,.545),(1.050,.30),(1.085,.33),(1.085,.47),(1.20,.50),(1.26,.560),(1.26,.665),(1.16,.705),(.62,.725),(-.62,.725),(-1.16,.705),(-1.26,.665)]
        K.plate(o,.016,(X-s*.008 if s>0 else X+.008,0,0),(0,s,0),(0,0,1),holes=[[(q-.09,.555),(q+.09,.555),(q+.075,.645),(q-.075,.645)] for q in(-.36,.36)],cr=.018,hr=.03,r=.002,m=m); K.sweep(Lp(.055,.007),[(X+s*.008,-1.24 if s>0 else 1.24,.668),(X+s*.008,1.24 if s>0 else -1.24,.668)] ,(0,0,1),m=m); K.many(row((X+s*.0155,-1.2,.692),(X+s*.0155,1.2,.692),.105),(s,0,0),RIVB,m=m)
        for a in(-A,A):
            for q in(-.158,.158):                                                        # horn guides
                K.box((X+s*.035,a+q,.43),(.075,.020,.255),m=m,r=.004); K.many([(X+s*.0085+s*.012,a+q*1.17,z) for z in(.36,.43,.50)],(s,0,0),RIVB,m=m)
            K.box((X+s*.025,a,.293),(.055,.36,.018),m=m,r=.004); K.many([(X+s*.025,a+q,.284) for q in(-.158,.158)],(0,0,-1),BOLT,m=m)
            K.push(None,(X+s*.085,a,.375)); K.box((0,0,0),(.17,.286,.200),m=I.grease,r=.022,seg=2); K.box((s*.092,0,-.012),(.030,.205,.165),m=I.grease,r=.012,seg=2); K.plate(rr(.170,.130,.028,5),.012,(s*.107,0,-.010),(0,s,0),(0,0,1),r=.004,m=m); K.many([(s*.119,q,-.010) for q in(-.066,.066)],(s,0,0),BOLT,m=I.rusty); K.lathe((s*.106,0,.066),(s*.8,0,.6),[(0,.020),(.012,.020),(.016,.012),(.016,0)],20,m,.002); K.box((0,0,.110),(.11,.12,.030),m=m,r=.006); K.pop()
            leafspring(K,(X+s*.085,a,.560),.43,s)
            for q in(-.43,.43): K.sweep(rect(.026,.010,.003),[(X+s*.085-.036,a+q,.560),(X+s*.085-.036,a+q*.985,.655)],(0,1,0),m=m); K.sweep(rect(.026,.010,.003),[(X+s*.085+.036,a+q,.560),(X+s*.085+.036,a+q*.985,.655)],(0,1,0),m=m); K.cyl((X+s*.085-.048,a+q,.560),(X+s*.085+.048,a+q,.560),.0115,14,m=I.rusty); K.cyl((X,a+q*.985,.655),(X+s*.135,a+q*.985,.655),.0135,14,m=I.rusty); K.box((X+s*.030,a+q*.985,.665),(.060,.075,.075),m=m,r=.008)
            # brake blocks before and behind each wheel, hangers, beam
            for q in(-1,1):
                xw=s*.522; r=.387; an=np.radians(np.linspace(-26,26,9))+math.radians(-7); p=lambda rr_,t:(a+q*rr_*math.cos(t),.375+rr_*math.sin(t)); In=[p(r,t) for t in an]; Ou=[p(r+.042,t) for t in an[::-1]]; P=In+Ou if q<0 else (In+Ou)[::-1]; P=np.array(P); P=P if area(P)>0 else P[::-1]; K.plate(P,.080,(xw-.040,0,0),(0,1,0),(0,0,1),r=.004,cr=.004,m=I.rusty); b=p(r+.055,math.radians(-7)); K.sweep(rect(.032,.014,.003),[(xw,b[0],b[1]-.02),(xw,b[0]+q*.015,b[1]+.12),(xw,a+q*.420,.668)],(0,1,0),m=m); K.cyl((xw-.05,b[0],b[1]),(xw+.05,b[0],b[1]),.012,12,m=I.rusty)
    for a in(-A,A):
        for q in(-1,1): y=a+q*(.387+.062); K.tube([(-.60,y,.325),(.60,y,.325)],.0185,14,m); K.sweep(rect(.034,.012,.003),[(0,y,.325),(0,y+q*.0,.50)],(0,1,0),m=m)
    K.tube([(0,-1.35,.505),(0,1.35,.505)],.0125,10,I.rusty)
    for y in(-1.235,1.235): K.sweep(U(.13,.06),[(-.69,y,.545),(.69,y,.545)] if y<0 else [(.69,y,.545),(-.69,y,.545)],m=m)
    for y in(-.30,.30): K.sweep(U(.16,.065),[(-.69,y,.535),(.69,y,.535)] if y>0 else [(.69,y,.535),(-.69,y,.535)],m=m)
    K.between((-1.02,-.155,.590),(1.02,.155,.715),m=m,r=.010); K.lathe((0,0,.715),(0,0,1),[(0,.0),(0,.19),(.012,.19),(.016,.14),(.040,.14),(.040,.0)],48,I.grease,.004)
    for s in(1,-1):
        K.between((s*.76,-.21,.285),(s*1.02,.21,.315),m=m,r=.006); [K.tube(coil((s*.89,y),.318,.588,.062,.0125,4.2,26)[0],.0125,10,m) for y in(-.095,.095)]; [K.sweep(rect(.04,.016,.004),[(s*q,y,.30),(s*q,y*.96,.67)],(0,1,0),m=m) for q in(.785,.995) for y in(-.235,.235)]; [K.cyl((s*.74,y,.30),(s*1.04,y,.30),.014,14,m=I.rusty) for y in(-.235,.235)]; K.box((s*.87,0,.735),(.14,.16,.030),m=I.grease,r=.006)
def leafspring(K,c,L,s,n=7,t=.0095,w=.075):
    """a pack of leaves, the longest with rolled eyes below, held by a buckle"""
    c=np.asarray(c,float); sag=.060; f=lambda y,off:c+np.array([0,y,-sag+0*sag+sag*(1-(y/L)**2)*0+(-.0)+off])
    arc_=lambda y:.062*(1-(y/L)**2)
    for i in range(n):
        l=L*(1-.115*i) if i else L; ys=np.linspace(-l,l,21); P=np.array([c+[0,y,arc_(y)-.004+i*(t+.0008)] for y in ys]); K.sweep(rect(w,t,.002),P,(0,0,1),m=I.black,cap=.002)
    for q in(-L,L): K.lathe(c+[-w/2,q,-.002],(1,0,0),[(0,.0125),(0,.0215),(w,.0215),(w,.0125)],22,I.black,.002)
    z=.062+n*t/2; K.box(c+[0,0,z-.004],(w+.028,.085,n*t+.034),m=I.black,r=.005); K.many([c+[0,0,z+n*t/2+.013]],(0,0,1),BOLT,m=I.rusty)
def wheels(K):
    """one axle: tyres run bright once, rust since"""
    K.lathe((-.93,0,0),(1,0,0),[(0,0),(0,.048),(.004,.052),(.20,.052),(.215,.066),(.345,.066),(.36,.073),(.52,.073),(.54,.064),(1.32,.064),(1.34,.073),(1.50,.073),(1.515,.066),(1.645,.066),(1.66,.052),(1.856,.052),(1.86,.048),(1.86,0)],48,I.rusty,.004)
    for s in(1,-1):
        # hub, dished disc, rim with the joint of the tyre, flange, tread; from the inner side outwards
        K.lathe((s*.47,0,0),(s,0,0),[(-.012,.072),(-.012,.112),(0,.118),(.018,.122),(.026,.150),(.040,.262),(.036,.290),(.012,.312),(.008,.325)],96,I.grease,.006); K.lathe((s*.47,0,0),(s,0,0),[(.008,.3245),(.0,.329),(0,.398),(.006,.4045),(.016,.4055),(.026,.398),(.034,.3815),(.046,.3765),(.070,.3750)],120,I.rusty,.004); K.lathe((s*.47,0,0),(s,0,0),[(.070,.3750),(.118,.3705),(.124,.3700),(.130,.364),(.132,.356),(.132,.326)],120,I.rusty,.003); K.lathe((s*.47,0,0),(s,0,0),[(.132,.3265),(.122,.322),(.112,.312),(.078,.292),(.066,.262),(.058,.150),(.082,.122),(.128,.112),(.134,.106),(.134,.072)],96,I.grease,.006)
        for a in np.arange(2)*np.pi+.4: K.lathe((s*(.47+.058),.205*math.cos(a),.205*math.sin(a)),(s,0,0),[(.001,.020),(.007,.024),(.0085,.021),(.0045,.018),(-.004,.016)],24,I.black,.001)
