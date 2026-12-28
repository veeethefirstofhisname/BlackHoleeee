"""the drawn pictures of the mail carriage, all by hand and by program, nothing copied: labels, envelopes, calendar, newspaper, pay list, pass, stencils and the pencil on the wall.
R[name]=(u0,v0,u1,v1) says where each one lies on its sheet (v grows upwards). python st_mail_pic.py draws them all"""
import sys,os,math,random,numpy as np
TX='/tmp/claude-0/s/952884577171/scratchpad/b3d/assets/tx/st_mail_'; N=2048; FD='/usr/share/fonts/truetype/'
R={}
def reg(name,x,y,w,h,H=N): R[name]=(x/N,1-(y+h)/H,(x+w)/N,1-y/H); return x,y,w,h
# ---- where everything lies
LABELS=['CAMP ONE','CAMP TWO','CAMP THREE','KITCHEN','SITE OFFICE','DAM WALL','CABLEWAY','CONCRETE PLANT','DOCTOR','GEOLOGIST','ELECTRICIANS','DRILLERS','CARPENTERS','DRIVERS','POWER HOUSE','PAY OFFICE','STATION','VILLAGE','LAKE ROAD','OTHER SHORE','FARMS','HOTEL','CAFE','BAKERY','SCHOOL','CHURCH','BOATYARD','FORESTER','SAWMILL','SIGNAL BOX','ENGINE SHED','MOUNTAIN HUT','EXPRESS','REGISTERED','TELEGRAMS','PARCELS','NEWSPAPERS','CARDS','POSTAGE DUE','ADDRESS UNKNOWN','RETURN TO SENDER','NIGHT TRAIN','TOMORROW','STAMPS','FORMS','KEYS','LOST','','','']
LP=[(reg('label%d'%i,(i%5)*409,(i//5)*80,400,74)) for i in range(50)]
EP=[(reg('letter%d'%i,(i%5)*409,804+(i//5)*300,400,282)) for i in range(20)]
CAL=reg('calendar',0,0,640,900); PAY=reg('paylist',0,910,724,1024); NEWS=reg('news',734,0,812,1254); PASS=reg('pass',1556,0,488,344); RULES=reg('rules',1556,354,488,690); TAG=reg('tag',1556,1052,300,140); BAND=reg('band',1556,1200,488,54); BACK=reg('newsback',734,1264,640,776); BOOK=reg('ledger',1384,1264,660,776)
SACK=[reg('sack%d'%i,20+i*510,20,490,660) for i in range(4)]; CRATE=[reg('crate%d'%i,20+(i%3)*680,720+(i//3)*440,660,420) for i in range(6)]
PENCIL=(.470,.354)                                                                        # metres of wall that the pencil picture covers: 3 boards of .118
WALL=['14 February. I am alive.','The door does not open from here.  A. R.','15 February. Grauholz came himself.','He says that I can choose.','My brother is eleven.','What is there to choose.']
# ---- a woman's hand: every letter as strokes of a pencil, x-height 1
G={'a':(1.12,[[(0,.15),(.30,.62),(.62,.96),(.40,1.0),(.14,.72),(.10,.35),(.26,.05),(.50,.10),(.72,.50),(.80,.97)],[(.80,.97),(.74,.45),(.80,.10),(.95,.04),(1.12,.28)]]),
'b':(1.02,[[(0,.15),(.28,.8),(.46,1.6),(.40,2.05),(.26,1.95),(.18,1.3),(.15,.35),(.30,.03),(.55,.05),(.74,.38),(.68,.82),(.60,.93),(.76,.80),(1.02,.86)]]),
'c':(.88,[[(0,.15),(.32,.70),(.64,.93),(.68,.80)],[(.68,.80),(.55,1.0),(.24,.85),(.10,.42),(.25,.06),(.52,.02),(.88,.30)]]),
'd':(1.14,[[(0,.15),(.30,.62),(.62,.96),(.40,1.0),(.14,.72),(.10,.35),(.26,.05),(.50,.10),(.72,.55),(.84,1.3),(.90,2.05)],[(.90,2.05),(.82,1.2),(.78,.3),(.90,.04),(1.14,.28)]]),
'e':(.82,[[(0,.12),(.35,.38),(.60,.70),(.50,.99),(.26,.92),(.11,.55),(.19,.12),(.46,.01),(.82,.30)]]),
'f':(.90,[[(0,.15),(.32,.8),(.58,1.7),(.52,2.08),(.38,1.9),(.33,1.0),(.27,-.2),(.20,-.85),(.32,-.98),(.46,-.5),(.40,.08),(.56,.12),(.90,.32)]]),
'g':(1.08,[[(0,.15),(.30,.62),(.62,.96),(.40,1.0),(.14,.72),(.10,.35),(.26,.05),(.50,.12),(.72,.52),(.80,.97)],[(.80,.97),(.74,.1),(.64,-.65),(.40,-.95),(.20,-.72),(.45,-.25),(1.08,.28)]]),
'h':(1.10,[[(0,.15),(.28,.8),(.46,1.6),(.40,2.05),(.26,1.95),(.18,1.0),(.14,0)],[(.14,.02),(.24,.6),(.50,.96),(.70,.80),(.69,.35),(.76,.05),(.90,.05),(1.10,.28)]]),
'i':(.70,[[(0,.15),(.20,.55),(.34,.97)],[(.34,.97),(.28,.38),(.36,.05),(.50,.05),(.70,.28)],[(.44,1.48),(.47,1.52)]]),
'j':(.70,[[(0,.15),(.20,.55),(.34,.97)],[(.34,.97),(.28,.0),(.16,-.70),(-.06,-.92),(-.22,-.70),(.05,-.25),(.70,.28)],[(.44,1.48),(.47,1.52)]]),
'k':(1.00,[[(0,.15),(.28,.8),(.46,1.6),(.40,2.05),(.26,1.95),(.18,1.0),(.14,0)],[(.14,.30),(.40,.82),(.64,.93),(.60,.64),(.30,.50)],[(.30,.50),(.52,.22),(.74,.03),(1.0,.28)]]),
'l':(.72,[[(0,.15),(.28,.8),(.48,1.6),(.42,2.05),(.28,1.95),(.20,1.2),(.19,.3),(.32,.03),(.50,.05),(.72,.28)]]),
'm':(1.50,[[(0,.15),(.13,.6),(.24,.96)],[(.24,.96),(.19,0)],[(.19,.02),(.28,.6),(.50,.96),(.64,.80),(.63,0)],[(.63,.02),(.72,.6),(.94,.96),(1.09,.80),(1.08,.30),(1.17,.04),(1.32,.06),(1.50,.28)]]),
'n':(1.08,[[(0,.15),(.13,.6),(.24,.96)],[(.24,.96),(.19,0)],[(.19,.02),(.30,.6),(.54,.96),(.70,.80),(.69,.30),(.78,.04),(.92,.06),(1.08,.28)]]),
'o':(.96,[[(0,.15),(.25,.6),(.55,.97),(.32,.96),(.12,.65),(.12,.28),(.32,.02),(.58,.12),(.70,.50),(.58,.90),(.46,.95),(.66,.82),(.96,.86)]]),
'p':(1.00,[[(0,.15),(.13,.6),(.24,.96)],[(.24,.96),(.17,.0),(.10,-.95)],[(.13,-.2),(.26,.55),(.48,.97),(.72,.80),(.70,.30),(.48,.03),(.24,.14)],[(.24,.14),(.54,.04),(1.0,.28)]]),
'r':(.88,[[(0,.15),(.18,.6),(.27,1.04),(.36,.90),(.54,.90),(.60,.80),(.52,.35),(.58,.05),(.70,.05),(.88,.28)]]),
's':(.80,[[(0,.15),(.25,.6),(.42,1.04)],[(.42,1.04),(.46,.74),(.58,.40),(.48,.06),(.22,.04),(.12,.18)],[(.12,.18),(.42,.03),(.80,.28)]]),
't':(.76,[[(0,.15),(.24,.8),(.38,1.60)],[(.38,1.60),(.31,.4),(.40,.05),(.55,.05),(.76,.28)],[(.08,1.10),(.66,1.16)]]),
'u':(1.14,[[(0,.15),(.16,.55),(.28,.96)],[(.28,.96),(.23,.35),(.34,.04),(.54,.08),(.72,.5),(.82,.96)],[(.82,.96),(.76,.35),(.84,.04),(.98,.06),(1.14,.28)]]),
'v':(1.02,[[(0,.15),(.14,.65),(.26,.95),(.33,.60),(.40,.04)],[(.40,.04),(.60,.5),(.70,.94),(.80,.84),(1.02,.88)]]),
'w':(1.38,[[(0,.15),(.16,.55),(.28,.96),(.25,.4),(.36,.04),(.54,.1),(.68,.6),(.71,.88)],[(.71,.88),(.70,.35),(.80,.04),(.98,.10),(1.10,.6),(1.10,.94),(1.20,.84),(1.38,.88)]]),
'x':(.95,[[(0,.15),(.2,.8),(.35,.95),(.52,.4),(.70,.03),(.95,.28)],[(.78,.95),(.10,.02)]]),
'y':(1.08,[[(0,.15),(.16,.55),(.28,.96)],[(.28,.96),(.23,.35),(.36,.04),(.56,.10),(.72,.5),(.82,.96)],[(.82,.96),(.76,.1),(.66,-.65),(.42,-.95),(.22,-.72),(.47,-.25),(1.08,.28)]]),
'z':(.98,[[(0,.15),(.10,.78),(.34,.96),(.82,.92)],[(.82,.92),(.06,.02)],[(.06,.02),(.5,.07),(.98,.24)]]),
'A':(1.25,[[(0,0),(.35,1.05),(.62,2.0)],[(.62,2.0),(.82,1.0),(1.04,.0)],[(.16,.70),(.94,.76)]]),'B':(1.15,[[(.15,2.0),(.10,0)],[(.0,1.9),(.55,2.02),(.80,1.62),(.55,1.15),(.2,1.08)],[(.25,1.08),(.75,1.0),(.92,.5),(.65,.05),(.05,.0)]]),
'C':(1.15,[[(1.0,1.7),(.75,2.0),(.35,1.75),(.10,1.0),(.25,.25),(.65,.0),(1.05,.3)]]),'D':(1.28,[[(.15,2.0),(.12,0)],[(-.02,1.95),(.6,1.95),(1.05,1.3),(.95,.5),(.5,.02),(.05,.0)]]),'E':(1.02,[[(.15,2.0),(.10,.02),(.85,.04)],[(.12,1.95),(.88,2.0)],[(.13,1.05),(.70,1.08)]]),
'F':(1.02,[[(.2,2.0),(.12,0)],[(.03,1.96),(.5,1.98),(1.02,2.05)],[(.15,1.08),(.75,1.13)]]),'G':(1.28,[[(1.02,1.65),(.75,2.0),(.32,1.75),(.10,1.0),(.28,.2),(.68,.02),(.98,.35),(1.0,.92)],[(.62,.92),(1.20,.93)]]),'H':(1.18,[[(.15,2.0),(.10,0)],[(.95,2.0),(.90,0)],[(.12,1.02),(.92,1.06)]]),
'I':(.62,[[(.30,2.0),(.22,0)],[(.05,1.97),(.54,2.02)],[(-.02,.02),(.46,-.01)]]),'J':(.90,[[(.65,2.0),(.62,.5),(.35,.0),(.02,.3)],[(.3,1.97),(.95,2.02)]]),'K':(1.12,[[(.15,2.0),(.10,0)],[(.95,1.95),(.18,.92)],[(.35,1.12),(1.0,.0)]]),'L':(.98,[[(.18,2.0),(.10,.04),(.9,.02)]]),
'M':(1.42,[[(.03,0),(.20,2.0)],[(.20,2.0),(.65,.55)],[(.65,.55),(1.15,2.0)],[(1.15,2.0),(1.24,0)]]),'N':(1.18,[[(.08,0),(.15,2.0)],[(.15,2.0),(.9,.02)],[(.9,.02),(.98,2.0)]]),'O':(1.28,[[(.6,2.0),(.2,1.7),(.08,1.0),(.25,.2),(.6,.0),(1.0,.35),(1.12,1.0),(.95,1.75),(.62,2.02)]]),'P':(1.02,[[(.15,2.0),(.10,0)],[(-.02,1.9),(.55,2.02),(.88,1.6),(.6,1.05),(.15,.98)]]),
'Q':(1.28,[[(.6,2.0),(.2,1.7),(.08,1.0),(.25,.2),(.6,.0),(1.0,.35),(1.12,1.0),(.95,1.75),(.62,2.02)],[(.7,.45),(1.2,-.15)]]),'R':(1.12,[[(.15,2.0),(.10,0)],[(-.02,1.9),(.55,2.02),(.85,1.6),(.55,1.1),(.15,1.02)],[(.4,1.04),(.7,.5),(1.02,.0)]]),'S':(.98,[[(.85,1.75),(.6,2.02),(.25,1.8),(.28,1.35),(.65,1.0),(.82,.5),(.55,.02),(.05,.2)]]),
'T':(1.05,[[(.55,1.98),(.48,0)],[(0,1.9),(.5,1.98),(1.1,2.0)]]),'U':(1.18,[[(.12,2.0),(.10,.7),(.35,.02),(.75,.1),(.95,.8),(.98,2.0)]]),'V':(1.10,[[(0,2.0),(.45,0)],[(.45,0),(1.05,2.02)]]),'W':(1.45,[[(0,2.0),(.3,0)],[(.3,0),(.65,1.5)],[(.65,1.5),(.95,0)],[(.95,0),(1.40,2.0)]]),'X':(1.1,[[(0,2.0),(1.0,0)],[(1.0,2.0),(0,0)]]),'Y':(1.08,[[(0,2.0),(.5,1.0)],[(1.02,2.0),(.38,0)]]),'Z':(1.05,[[(.05,1.95),(.95,2.0)],[(.95,2.0),(.03,.03)],[(.03,.03),(1.0,.05)]]),
'0':(.92,[[(.42,1.95),(.12,1.4),(.12,.5),(.40,0),(.72,.5),(.72,1.5),(.42,1.95)]]),'1':(.62,[[(.02,1.40),(.36,1.96)],[(.36,1.96),(.29,0)]]),'2':(.96,[[(.08,1.5),(.35,1.95),(.72,1.7),(.6,1.1),(.1,.08)],[(.1,.08),(.45,.05),(.86,.10)]]),'3':(.90,[[(.1,1.8),(.45,1.98),(.70,1.6),(.35,1.1)],[(.35,1.1),(.75,.8),(.65,.15),(.05,.1)]]),
'4':(.98,[[(.45,1.95),(.25,1.2),(.05,.65)],[(.05,.65),(.88,.70)],[(.64,1.30),(.56,-.12)]]),'5':(.95,[[(.25,1.92),(.16,1.12)],[(.16,1.12),(.55,1.22),(.80,.75),(.6,.1),(.08,.1)],[(.25,1.92),(.84,2.0)]]),'6':(.90,[[(.65,1.95),(.25,1.3),(.10,.5),(.35,.0),(.72,.3),(.6,.85),(.15,.60)]]),'7':(.92,[[(.05,1.82),(.4,1.95),(.82,1.95)],[(.82,1.95),(.5,1.0),(.30,0)],[(.22,1.0),(.76,1.08)]]),
'8':(.88,[[(.62,1.6),(.32,1.95),(.15,1.5),(.55,1.0),(.70,.45),(.40,.0),(.10,.4),(.35,1.0),(.66,1.58)]]),'9':(.88,[[(.70,1.6),(.4,1.95),(.1,1.5),(.35,1.05),(.68,1.45)],[(.70,1.6),(.66,.8),(.48,0)]]),
'.':(.40,[[(.12,.04),(.15,.07)]]),',':(.36,[[(.16,.10),(.05,-.30)]]),'-':(.70,[[(.08,.62),(.60,.66)]]),"'":(.3,[[(.16,2.0),(.10,1.6)]]),':':(.4,[[(.12,.05),(.15,.08)],[(.14,.85),(.17,.88)]]),'?':(.8,[[(.05,1.6),(.35,2.0),(.68,1.65),(.35,1.0),(.32,.55)],[(.30,.04),(.33,.07)]]),'/':(.7,[[(.6,2.0),(.05,-.1)]])}
def curve(P,n):
    P=np.array(P,float)
    if len(P)<3: return P[0]+(P[-1]-P[0])*np.linspace(0,1,n)[:,None]
    from scipy.interpolate import CubicSpline; d=np.r_[0,np.cumsum(np.maximum(np.linalg.norm(np.diff(P,axis=0),axis=1),1e-6)**.62)]; return CubicSpline(d,P)(np.linspace(0,d[-1],n))
def hand(im,txt,x,y,h,w=1.6,slant=.16,seed=1,ink=1.,space=.62,wild=1.,join=True,ss=4):
    """writes on the array im (0 paper, 1 full pencil), x,y: start of the line in pixels, h: height of a small letter, w: thickness; gives the x where it ends"""
    import cv2; g=np.random.default_rng(seed); X=x; last=None; pts=[]; wob=g.uniform(0,6.28,3); base=lambda q:h*.10*wild*(math.sin(q/h*.23+wob[0])+.6*math.sin(q/h*.61+wob[1]))
    for ch in txt:
        if ch==' ': X+=h*space*g.uniform(.85,1.2); last=None; continue
        X+=h*.20 if ch in 'bhklf' and last is not None else 0.; ad,S=G[ch]; k=h*(1+g.normal(0,.035*wild)); dx=g.normal(0,.03*wild)*h; tilt=slant+g.normal(0,.025*wild); J=g.normal(0,.026*wild,(4,2))
        for i,P in enumerate(S):
            P=[list(p) for p in P]; low=ch.islower() and join
            if i==0 and last is not None and low: P=P[1:] if len(P)>2 else P
            q=curve(P,max(int(len(P)*9),10)); t=np.linspace(0,1,len(q)); q=q+np.stack([np.interp(t,np.linspace(0,1,4),J[:,c]) for c in(0,1)],1); u=X+dx+(q[:,0]+q[:,1]*tilt)*k; v=y-base(X)-q[:,1]*k; e=np.stack([u,v],1)
            if i==0 and last is not None and low: e=np.concatenate([last+(e[0]-last)*np.linspace(0,1,6)[1:-1,None],e])
            pr=.80+.20*np.sin(np.linspace(0,3.14,len(e)))+np.gradient(e[:,1])/max(np.abs(np.gradient(e[:,1])).max(),1e-6)*.17; pts.append((e,pr));
        exits={'t':1,'i':1,'x':0,'j':1}.get(ch,len(S)-1); en=pts[len(pts)-len(S)+exits][0][-1]; last=en if low else None; X+=ad*k*(1+g.normal(0,.03*wild))
    pad=int(w*3+4); al=np.concatenate([p for p,_ in pts]); x0,y0=np.floor(al.min(0)).astype(int)-pad; x1,y1=np.ceil(al.max(0)).astype(int)+pad; x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,im.shape[1]),min(y1,im.shape[0]); W,H=x1-x0,y1-y0; L=np.zeros((H*ss,W*ss),np.float32)
    for e,pr in pts:
        d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(e,axis=0),axis=1))]; n=max(int(d[-1]*ss/1.2),2); s=np.linspace(0,d[-1],n); ex,ey,pp=(np.interp(s,d,c) for c in(e[:,0],e[:,1],pr)); one=np.zeros_like(L)
        for a,b,p in zip(ex,ey,pp): cv2.circle(one,(int((a-x0)*ss*16),int((b-y0)*ss*16)),max(int(w*.5*ss*16*(.75+.35*p)),8),float(.55+.45*p),-1,cv2.LINE_AA,4)
        L=np.maximum(L,one)
    L=cv2.resize(L,(W,H),interpolation=cv2.INTER_AREA); im[y0:y1,x0:x1]=np.maximum(im[y0:y1,x0:x1],L*ink); return X
def width(txt,h,space=.62): return sum(h*space if c==' ' else G[c][0]*h for c in txt)
def noise(shape,cells,seed,oct_=5,rough=.55):
    import cv2; g=np.random.default_rng(seed); o=np.zeros(shape,np.float32); a=1.; t=0
    for i in range(oct_): c=(max(int(cells[0]*2**i),2),max(int(cells[1]*2**i),2)); c=(min(c[0],shape[0]),min(c[1],shape[1])); o+=a*cv2.resize(g.random(c).astype(np.float32),shape[::-1],interpolation=cv2.INTER_CUBIC); t+=a; a*=rough
    return o/t
def F(kind,size):
    from PIL import ImageFont; f={'sb':'liberation/LiberationSans-Bold','s':'liberation/LiberationSans-Regular','rb':'liberation/LiberationSerif-Bold','r':'liberation/LiberationSerif-Regular','ri':'liberation/LiberationSerif-Italic','m':'liberation/LiberationMono-Regular','mb':'liberation/LiberationMono-Bold'}[kind]; return ImageFont.truetype(FD+f+'.ttf',size)
class Sheet:
    """a picture that is built up in layers: paper, print, ink, age"""
    def __init__(s,w=N,h=N,col=(1,1,1)): s.w,s.h=w,h; s.a=np.ones((h,w,3),np.float32)*np.array(col,np.float32)
    def paper(s,b,col,seed,age=.35,spots=1.):
        x,y,w,h=b; n=noise((h,w),(h/90+1,w/90+1),seed); f=noise((h,w),(h/5,w/5),seed+1,2); X,Y=np.meshgrid(np.arange(w),np.arange(h)); e=np.minimum(np.minimum(X,w-1-X),np.minimum(Y,h-1-Y))/max(min(w,h),1); e=np.exp(-e/.045)*age*(.5+n); c=np.array(col,np.float32)*(1+(f[...,None]-.5)*.05+(n[...,None]-.5)*.10*age*2); br=np.array((.62,.47,.28),np.float32); c=c*(1-e[...,None]*.55)+br*e[...,None]*.55; q_=np.random.default_rng(seed+2); import cv2; sp=np.zeros((h,w),np.float32); [cv2.circle(sp,(int(q_.integers(0,w)),int(q_.integers(0,h))),int(q_.integers(1,4)),float(q_.uniform(.2,.9)),-1) for _ in range(int(w*h/5200*spots*q_.uniform(.3,1.6)))]; sp=cv2.GaussianBlur(sp,(0,0),1.3)*.55+np.clip((cv2.GaussianBlur(noise((h,w),(h/70+1,w/70+1),seed+3,3),(0,0),6)-.60)*2.2,0,.22)*spots; c=c*(1-sp[...,None]*.4)+np.array((.55,.40,.22),np.float32)*sp[...,None]*.4; s.a[y:y+h,x:x+w]=np.clip(c,0,1)
    def ink(s,mask,col,x=0,y=0,k=1.): h,w=mask.shape; a=s.a[y:y+h,x:x+w]; m=np.clip(mask[...,None]*k,0,1); a[:]=a*(1-m)+np.array(col,np.float32)*m
    def layer(s):
        from PIL import Image,ImageDraw; im=Image.new('L',(s.w,s.h),0); return im,ImageDraw.Draw(im)
    def put(s,im,col,k=1.,worn=0.,seed=5,blur=0.):
        import cv2; m=np.asarray(im,np.float32)/255.; m=cv2.GaussianBlur(m,(0,0),blur) if blur else m; m=m*(1-worn*np.clip((noise(m.shape,(m.shape[0]/14,m.shape[1]/14),seed,3)-.42)*4,0,1)) if worn else m; s.ink(m,col,k=k)
    def save(s,name):
        from PIL import Image; Image.fromarray((np.clip(s.a,0,1)*255+.5).astype(np.uint8)).save(TX+name+'.png',optimize=True)
def fit(d,box,txt,kind,cap,fill=255,align='c',sp=0,maxw=None):
    """a line of print into a box; cap: size of the type"""
    f=F(kind,int(cap)); w=d.textlength(txt,font=f)+sp*(len(txt)-1); mw=maxw or box[2]-8
    while w>mw and cap>6: cap*=.95; f=F(kind,int(cap)); sp*=.95; w=d.textlength(txt,font=f)+sp*(len(txt)-1)
    x=box[0]+(box[2]-w)/2 if align=='c' else box[0]+box[2]-w if align=='r' else box[0]; y=box[1]+box[3]/2
    if not sp: d.text((x,y),txt,font=f,fill=fill,anchor='lm'); return w
    for ch in txt: d.text((x,y),ch,font=f,fill=fill,anchor='lm'); x+=d.textlength(ch,font=f)+sp
    return w
def flat():
    from PIL import Image; Image.new('RGB',(8,8),(128,128,255)).save(TX+'flat.png')
def pencil():
    from PIL import Image; W,H=N,int(N*PENCIL[1]/PENCIL[0]); im=np.zeros((H,W),np.float32); px=N/PENCIL[0]; h=.0088*px; b=.118*px
    for i,t in enumerate(WALL):
        k=i//2; y=b*k+(.047 if i%2==0 else .091)*px; x=(.030+(.0 if i%2==0 else .016)+.012*(k==1))*px; hand(im,t,x,y,h*(1+.05*(k==0)-.02*(k==2)),.00098*px,.17,40+i,(.92,.80,.88)[k],.75,1.25)
    g=noise((H,W),(H/3.,W/3.),7,2); f=noise((H,W),(H/9.,W/90.),9,3); l=noise((H,W),(5,24),13,3); im*=.80*np.clip((.50+1.10*g*(.55+.9*f))*(.66+.66*l),0,1); import cv2; sm=cv2.GaussianBlur(noise((H,W),(7,10),11,3),(0,0),26); im=np.clip(im+np.clip((sm-.54)*.55,0,.05),0,1)
    e=np.minimum(np.minimum(np.arange(W),W-1-np.arange(W))[None],np.minimum(np.arange(H),H-1-np.arange(H))[:,None]); im*=np.clip((e-6)/40.,0,1)
    Image.fromarray(((1-im)*255).astype(np.uint8)).convert('RGB').save(TX+'pencil.png',optimize=True)
def stencil():
    from PIL import Image,ImageDraw; im=Image.new('L',(N,N),0); d=ImageDraw.Draw(im)
    for i,(b,big,sm,no) in enumerate(zip(SACK,('MAIL','MAIL','MAIL','MAIL'),('GLACIER LINE','GLACIER LINE','NIGHT TRAIN','DAM WORKS'),('17','42','8','31'))):
        x,y,w,h=b
        for q in(0,1): d.rectangle([x+w*(.09+.05*q),y+6,x+w*(.105+.05*q),y+h-6],fill=210); d.rectangle([x+w*(.86+.05*q),y+6,x+w*(.875+.05*q),y+h-6],fill=210)
        fit(d,(x+w*.2,y+h*.18,w*.6,h*.2),big,'sb',160,235); fit(d,(x+w*.2,y+h*.36,w*.6,h*.08),sm,'sb',48,225,sp=2); fit(d,(x+w*.2,y+h*.52,w*.6,h*.2),no,'sb',130,235)
    C=[(('KITCHEN','CAMP TWO'),'48 kg','up'),(('FRAGILE',),'LAMP GLASS','glass'),(('DAM WORKS','SPARE PARTS'),'61 kg',''),(('BOOTS','40 PAIRS'),'CAMP ONE',''),(('BREAD','NIGHT TRAIN'),'DAILY','up'),(('TOOLS','DRILLERS'),'No 114','')]
    for b,(t,s_,sg) in zip(CRATE,C):
        x,y,w,h=b; m=w*.80 if not sg else w*.66
        for i,l in enumerate(t): fit(d,(x+8,y+h*(.10+.27*i),m,h*.26),l,'sb',100,240,'l',3,m)
        fit(d,(x+8,y+h*.70,m,h*.18),s_,'sb',62,235,'l',2,m)
        if sg=='up':
            for q in(0,1): u=x+w*(.76+.12*q); d.rectangle([u+w*.024,y+h*.30,u+w*.046,y+h*.62],fill=240); d.polygon([(u,y+h*.32),(u+w*.07,y+h*.32),(u+w*.035,y+h*.14)],fill=240)
            d.rectangle([x+w*.76,y+h*.68,x+w*.95,y+h*.71],fill=240)
        if sg=='glass': u=x+w*.78; d.polygon([(u,y+h*.18),(u+w*.13,y+h*.18),(u+w*.10,y+h*.44),(u+w*.075,y+h*.50),(u+w*.055,y+h*.50),(u+w*.03,y+h*.44)],fill=240); d.rectangle([u+w*.058,y+h*.5,u+w*.072,y+h*.66],fill=240); d.rectangle([u+w*.025,y+h*.66,u+w*.105,y+h*.69],fill=240)
    import cv2; a=np.asarray(im,np.float32)/255; a=cv2.GaussianBlur(a,(0,0),1.6); g=noise((N,N),(N/6,N/6),3,3); f=noise((N,N),(24,24),4,4); a=np.clip(a*(1.25-np.clip((g-.40)*2.6,0,1)*.75)*(.35+1.1*f),0,1); Image.fromarray(((1-a)*255).astype(np.uint8)).convert('RGB').save(TX+'stencil.png',optimize=True)
ADR=[(('Miss Rosa Lindt','Kitchen','Camp Two','Dam'),(.055,.075,.20)),(('Mr Paul Amsler','Driller','Camp One, Room 14','Dam'),(.05,.05,.06)),(('To the cook','of Camp Three'),(.10,.035,.03)),(('Mr E. Brunner','Site Office','Dam'),(.04,.05,.12)),(('Mr Carlo Neri','Camp Two','Dam'),(.03,.07,.17)),(('The Doctor','Camp One','Dam'),(.05,.05,.06)),(('Mr Hans Moser','Cableway','Dam'),(.055,.075,.20)),(('Miss Vera Kunz','Pay Office','Camp One'),(.12,.03,.05)),(('Mr Josef Huber','Camp Three','Dam'),(.04,.04,.05)),(('Father of Lena','Camp Two, Room 9'),(.05,.08,.22)),(('Mr A. Frei','Electrician','Power House'),(.05,.05,.07)),(('Mr Luca Ferri','Camp One','Dam'),(.03,.05,.14)),(('The boys of Room 6','Camp Three','Dam'),(.07,.04,.03)),(('Mr T. Egger','Concrete Plant','Dam'),(.05,.05,.06))]
def stamp(s,x,y,w,h,kind,seed):
    """a stamp of our own drawing: bridge, mountain, flower, horn"""
    from PIL import Image,ImageDraw; k=6; col=[((.36,.10,.09),(.92,.88,.80)),((.07,.17,.33),(.90,.90,.86)),((.09,.26,.14),(.92,.90,.80)),((.40,.24,.05),(.93,.89,.78))][kind%4]; im=Image.new('L',(w*k,h*k),0); d=ImageDraw.Draw(im); W,H=w*k,h*k; d.rectangle([W*.09,H*.08,W*.91,H*.92],fill=255); d.rectangle([W*.13,H*.115,W*.87,H*.885],fill=40)
    if kind%4==0:
        d.rectangle([W*.13,H*.44,W*.87,H*.50],fill=255)
        for i in range(4): u=W*(.16+.18*i); d.rectangle([u-W*.02,H*.5,u+W*.025,H*.80],fill=235); d.arc([u,H*.50,u+W*.18,H*.66],180,360,fill=235,width=int(W*.03))
        d.polygon([(W*.13,H*.40),(W*.36,H*.18),(W*.52,H*.33),(W*.68,H*.22),(W*.87,H*.40)],fill=120)
    elif kind%4==1: d.polygon([(W*.13,H*.80),(W*.42,H*.24),(W*.56,H*.46),(W*.64,H*.36),(W*.87,H*.80)],fill=225); d.polygon([(W*.42,H*.24),(W*.34,H*.40),(W*.42,H*.37),(W*.47,H*.43),(W*.50,H*.37)],fill=60)
    elif kind%4==2:
        for i in range(8): a=i*math.pi/4; c=(W*(.5+.15*math.cos(a)),H*(.42+.13*math.sin(a))); d.ellipse([c[0]-W*.085,c[1]-H*.075,c[0]+W*.085,c[1]+H*.075],fill=225)
        d.ellipse([W*.43,H*.36,W*.57,H*.48],fill=90); d.line([(W*.5,H*.55),(W*.46,H*.82)],fill=220,width=int(W*.03))
    else: d.arc([W*.24,H*.30,W*.66,H*.66],0,360,fill=230,width=int(W*.07)); d.polygon([(W*.62,H*.44),(W*.84,H*.32),(W*.84,H*.64),(W*.62,H*.52)],fill=230)
    d.text((W*.17,H*.80),('20','30','40','10')[kind%4],font=F('sb',int(H*.13)),fill=255,anchor='lm'); a=np.asarray(im.resize((w,h),Image.LANCZOS),np.float32)/255; p=s.a[y:y+h,x:x+w]; edge=np.ones((h,w),np.float32); X,Y=np.meshgrid(np.arange(w),np.arange(h)); q=np.minimum(np.minimum(X,w-1-X),np.minimum(Y,h-1-Y)); per=(np.sin(X*1.25)*.5+np.sin(Y*1.25)*.5); edge=((q>1.6)|(per>-.25)).astype(np.float32)[...,None]; c=np.array(col[1],np.float32)*(1-a[...,None])+np.array(col[0],np.float32)*a[...,None]; p[:]=p*(1-edge)+c*edge
def postmark(s,cx,cy,r,seed,txt='14.2.74'):
    from PIL import Image,ImageDraw; k=4; D=int(r*2+8); im=Image.new('L',((D+int(r*2.6))*k,D*k),0); d=ImageDraw.Draw(im); c=(D/2*k,D/2*k); R_=r*k; d.ellipse([c[0]-R_,c[1]-R_,c[0]+R_,c[1]+R_],outline=255,width=int(k*1.5)); d.ellipse([c[0]-R_*.62,c[1]-R_*.62,c[0]+R_*.62,c[1]+R_*.62],outline=255,width=int(k*1.1)); d.rectangle([c[0]-R_*.98,c[1]-R_*.22,c[0]+R_*.98,c[1]+R_*.22],fill=0,outline=255,width=int(k*1.1)); d.text(c,txt,font=F('sb',int(R_*.40)),fill=255,anchor='mm')
    for t,a0,sg in(('NIGHT TRAIN',-90,1),('GLACIER LINE',90,-1)):
        f=F('sb',int(R_*.27)); n=len(t)
        for i,ch in enumerate(t): a=math.radians(a0+sg*(i-(n-1)/2)*(150/n)); g=Image.new('L',(int(R_*.5),)*2,0); ImageDraw.Draw(g).text((R_*.25,R_*.25),ch,font=f,fill=255,anchor='mm'); g=g.rotate(-math.degrees(a)-90 if sg>0 else -math.degrees(a)+90,resample=Image.BICUBIC); p=(int(c[0]+R_*.80*math.cos(a)-R_*.25),int(c[1]+R_*.80*math.sin(a)-R_*.25)); im.paste(255,p,g)
    for i in range(5):
        y=D/2*k+(i-2)*R_*.34; P=[(c[0]+R_+3*k+x,y+math.sin(x/R_*4)*R_*.08) for x in np.linspace(0,r*2.5*k,30)]; d.line(P,fill=235,width=int(k*1.4))
    g=np.random.default_rng(seed); im=im.rotate(float(g.uniform(-9,9)),resample=Image.BICUBIC,center=c).resize((im.width//k,im.height//k),Image.LANCZOS); a=np.asarray(im,np.float32)/255; n=noise(a.shape,(a.shape[0]/5,a.shape[1]/5),seed,3); a=a*np.clip(1.5-n*1.5,.15,1)*.9; x,y=int(cx-D/2),int(cy-D/2); x1,y1=min(x+a.shape[1],s.w),min(y+a.shape[0],s.h); s.ink(a[:y1-y,:x1-x],(.06,.06,.075),x,y)
def papers():
    s=Sheet(col=(.80,.74,.62)); g=np.random.default_rng(74); im,d=s.layer(); red,dr=s.layer(); H=np.zeros((N,N),np.float32)
    for i,b in enumerate(LP):
        x,y,w,h=b; s.paper((x,y,w,h),[(.86,.81,.68),(.90,.86,.75),(.83,.77,.62)][i%3],100+i,.55); t=LABELS[i]; own=i%7==3 or i in(33,45)
        if not t: continue
        if own: k=min(20.,(w-60)/max(width(t,1.,.7),1)); hand(H,t,x+(w-width(t,k,.7))/2,y+h*.70,k,2.4,.10,300+i,.95,.7,.9,False)
        else: dr.rectangle([x+7,y+7,x+w-8,y+h-8],outline=200,width=2); fit(d,(x+16,y+1,w-32,h),t,'sb' if i%2 else 'rb',42,245,sp=2)
    s.put(red,(.50,.10,.07),.75,.3); s.put(im,(.07,.06,.055),.95,.12,6,.4); s.ink(H,(.04,.05,.13),k=.95); H[:]=0; im,d=s.layer()
    for i,b in enumerate(EP):
        x,y,w,h=b; col=[(.87,.83,.73),(.80,.84,.85),(.72,.60,.42),(.90,.88,.81),(.84,.79,.66)][i%5]; s.paper(b,col,200+i,.40)
        if i<14:
            L,inkc=ADR[i]; k=[12.,11.,14.,11.5][i%4]; HH=np.zeros((N,N),np.float32); sl=[.18,.02,.30,-.05,.22][i%5]
            for j,t in enumerate(L): hand(HH,t,x+w*(.28 if len(L)>3 else .30)+j*w*.028*(i%3),y+h*(.46+.135*j),k,1.7+.5*(i%3==1),sl,500+i*10+j,.92,.72,1.+.4*(i%4))
            s.ink(HH,inkc); n=1+(i%4==1)
            for j in range(n): stamp(s,x+w-58-j*50,y+12,46,56,i+j*2,i)
            postmark(s,x+w-88-46*(n-1),y+44,30,700+i)
            if i%5==0: hand(H,'From: V. K., Village',x+14,y+24,6.2,1.1,.15,900+i,.85,.7)
            if i==5: ex,de=s.layer(); de.rectangle([x+14,y+h-54,x+126,y+h-16],outline=255,width=3); fit(de,(x+14,y+h-54,112,38),'EXPRESS','sb',24); s.put(ex,(.55,.06,.05),.85,.4,8)
        elif i<17:                                                                       # the back with its flap
            sh=np.zeros((N,N),np.float32); import cv2
            for a,c in(((x+4,y+3),(x+w//2,y+int(h*.58))),((x+w-4,y+3),(x+w//2,y+int(h*.58))),((x+4,y+h-3),(x+int(w*.42),y+int(h*.50))),((x+w-4,y+h-3),(x+int(w*.58),y+int(h*.50)))): cv2.line(sh,a,c,1.,1,cv2.LINE_AA)
            s.ink(cv2.GaussianBlur(sh,(0,0),1.8),(.42,.35,.25),k=1.0); s.ink(sh,(.50,.44,.33),k=.35); hand(H,['V. K., Village','Mother','Lena, Lake Road'][i-14],x+60,y+58,8,1.3,.2,930+i,.9,.7)
        elif i<19:                                                                       # picture cards: lake and mountains, painted
            X,Y=np.meshgrid(np.linspace(0,1,w-20),np.linspace(0,1,h-20)); m=noise((h-20,w-20),(3,4),i,5); r1=.40-.24*np.exp(-((X-.32-.2*(i==18))/.20)**2)-.14*np.exp(-((X-.78)/.13)**2)+(m-.5)*.16; c=np.where((Y<r1)[...,None],np.stack([.55+.3*Y,.68+.2*Y,.80+.05*Y],-1),np.where((Y<.60)[...,None],np.stack([.30+.35*m,.36+.30*m,.42+.25*m],-1)*np.where(Y[...,None]<r1[...,None]+.10,1.6,1.),np.stack([.22+.20*m,.42+.18*m,.46+.18*m],-1)*(1.15-.4*(Y[...,None]-.6)))); s.a[y+10:y+h-10,x+10:x+w-10]=np.clip(c*.92+.04,0,1)
        else: s.paper(b,(.70,.60,.44),260,.3); fit(d,(x+20,y+20,w-40,60),'GLACIER LINE','rb',40,240); fit(d,(x+20,y+90,w-40,50),'MAIL SERVICE','rb',34,230); fit(d,(x+20,y+180,w-40,40),'24 letters   DAM','m',28,220); fit(d,(x+20,y+225,w-40,36),'14 FEB 1974','m',28,220)
    s.ink(H,(.05,.06,.15),k=.9); s.put(im,(.08,.07,.06),.95,.25,9); s.save('papers')
# ---- the newspaper
WORDS=dict(TUNNEL='A road for trains, always dark',BRIDGE='It carries the train over the river',GLACIER='River of ice',SNOW='White guest of winter',LAKE='The boats live here',MAIL='It is stamped and carried',WATCH='It goes, but stays on the wrist',BREAD='The baker makes it at night',COFFEE='Black in the morning',DAM='A wall for water',SPRING='It follows the winter',STATION='Where the train waits',ENGINE='It pulls the train',WHISTLE='The train says good day',BELL='It hangs in the tower',GOAT='It climbs better than you',CHEESE='Milk with patience',FERRY='A bridge that swims',ROPE='The climber trusts it',LAMP='It helps in the tunnel',RAIL='Two of them never meet',STONE='The mason moves it',ICE='Hard water',PINE='Green all winter',LETTER='Paper that travels',HORN='The postman blew it',TICKET='Show it to the conductor',CLOCK='It hangs in the station',FOG='Cloud on the ground',HUT='Shelter on the mountain',OAR='The rower holds it',MAP='The country, folded',KEY='It opens and it locks',MINER='He works below',BOOTS='They walk with you',WIND='It bends the pines',NIGHT='Between two days',MILK='From the cow',STOVE='Warm friend in winter',AXE='The forester swings it',ECHO='The mountain answers',SKI='It likes snow')
def crossword(n=13,seed=5):
    """words that really cross each other"""
    best=None
    for t in range(60):
        r=random.Random(seed*100+t); W=sorted(WORDS,key=lambda w:(-len(w)+r.random()*3)); C={}; P=[]
        def ok(w,x,y,dx,dy):
            if x<0 or y<0 or x+dx*(len(w)-1)>=n or y+dy*(len(w)-1)>=n: return -1
            if (x-dx,y-dy) in C or (x+dx*len(w),y+dy*len(w)) in C: return -1
            hit=0
            for i,ch in enumerate(w):
                p=(x+dx*i,y+dy*i)
                if p in C:
                    if C[p]!=ch: return -1
                    hit+=1
                elif (p[0]+dy,p[1]+dx) in C or (p[0]-dy,p[1]-dx) in C: return -1
            return hit
        def lay(w,x,y,dx,dy): P.append((w,x,y,dx)); [C.__setitem__((x+dx*i,y+dy*i),ch) for i,ch in enumerate(w)]
        lay(W[0],2,5,1,0)
        for rnd in range(3):
            for w in W[1:]:
                if any(q[0]==w for q in P): continue
                o=[(h,r.random(),x,y,dx) for x in range(n) for y in range(n) for dx in(0,1) for h in[ok(w,x,y,dx,1-dx)] if h>0]
                if o: _,_,x,y,dx=max(o); lay(w,x,y,dx,1-dx)
        if best is None or len(C)>len(best[0]): best=(C,P)
    return best
STORY=['SNOW ON THE HIGH LINE. The snow plough was out until four in the morning. The night train to the dam will run as usual, the station master says, and will stop for nobody.','THE WALL GROWS. The concrete of the dam has reached the height of the old chapel. Six hundred men work on it by day and by night, and on Sundays they play football on the frozen lake.','LOST AND FOUND. One glove, brown. One umbrella, yellow. One set of teeth. Ask for them at the ticket window of the station between eight and noon.','The village band will play on Sunday at two o clock if the trumpets have thawed.','SCHOOL. The stove of the school is repaired. The children are asked to come back.','FOR SALE. A good boat with two oars, dry, blue. A bed for a child. Eleven hens, or ten and a cock.','THE BAKER THANKS all who came to her window in the snow. From Monday the loaves are thirty rappen dearer, and she is sorry for it.','WEATHER. Cold and clear in the morning, clouds from the west towards evening, snow above the bridge. The road over the ridge stays closed.','The cable railway of the dam stands still on Thursday for repairs. Workers walk.','CHURCH. The bells are too old to be rung in the frost. A collection is made for new ones.','DANCE at the hotel on Saturday. Men with boots stay outside, or take them off.','A deer has crossed the great bridge on foot, from one end to the other, and looked neither to the left nor to the right.','THE FERRY rests until the first of March. Whoever has to cross goes round the lake or waits.','THE DOCTOR asks all who have a cough to stay at home with it.','NEW TELEPHONES. Fourteen houses can now be called from the town. Mrs Kunz has already been called nineteen times.','A MAN OF THE CABLEWAY has found a gold watch in the snow. It is running. Nobody has asked for it yet.','THE FOREST. Two hundred spruces fell in the storm of January. The wood is sold standing and lying.','THANKS. To the four men who pushed my car out of the ditch at the lake road. I was not asleep.','COURSE. How to mend nets, every Tuesday at the boathouse, stove and coffee are there.','PAY DAY. The shops of the village stay open until eight o clock on Friday, when the men of the dam come down.','FIRE. The chimney of the sawmill burned on Monday for an hour. The fire brigade had coffee afterwards.','CHESS. The engine driver has beaten the priest, for the first time in eleven years.','THE MILK of the high farms comes with the noon train as long as the road is closed.','MARRIED. Lena and Josef, at the lake, in the snow, with both families and one goat.','THE MOUNTAIN GUIDE warns of the slopes above the gallery. They are waiting.']
POOL=[]
def column(d,x,y,w,h,f,lead,seed,head=None):
    r=random.Random(seed); y0=y; words=[]
    while y<y0+h-lead:
        if not words:
            POOL[:]=POOL or r.sample(STORY,len(STORY)); t=POOL.pop(); hd,_,bd=t.partition('. '); c_=int(f.size*1.35)
            while d.textlength(hd,font=F('rb',c_))>w and c_>9: c_-=1
            if hd.isupper(): d.text((x,y+lead*.25),hd,font=F('rb',c_),fill=235); y+=lead*1.55; words=bd.split()
            else: words=t.split()
        l=[];
        while words and d.textlength(' '.join(l+[words[0]]),font=f)<=w: l.append(words.pop(0))
        if not l: l=[words.pop(0)]
        tw=sum(d.textlength(q,font=f) for q in l); gap=(w-tw)/max(len(l)-1,1) if words else d.textlength(' ',font=f); u=x
        for q in l: d.text((u,y),q,font=f,fill=225); u+=d.textlength(q,font=f)+gap
        y+=lead
        if not words: y+=lead*.45
def sheets():
    s=Sheet(col=(.78,.72,.60)); H=np.zeros((N,N),np.float32); P=np.zeros((N,N),np.float32)
    # calendar: 1 February 1974 was a Friday
    x,y,w,h=CAL; s.paper(CAL,(.88,.84,.73),1,.55); im,d=s.layer(); rd,r_=s.layer(); X,Y=np.meshgrid(np.linspace(0,1,w-60),np.linspace(0,1,300)); m=noise((300,w-60),(4,7),3,6); r1=.46-.36*np.exp(-((X-.36)/.17)**2)-.22*np.exp(-((X-.80)/.14)**2)+(m-.5)*.22; sky=np.stack([.62+.16*Y,.70+.10*Y,.74+.04*Y],-1); mt=np.stack([.40+.30*m]*3,-1)*np.array((.86,.92,1.)); snow=np.clip((r1+.20-Y)*7,0,1)[...,None]; mt=mt*(1-snow)+np.array((.90,.90,.88))*snow*(.75+.4*m[...,None]); low=np.stack([.14+.12*m,.20+.12*m,.15+.08*m],-1); c=np.where((Y<r1)[...,None],sky,np.where((Y<.66+.12*np.sin(X*9+m*3))[...,None],mt,low)); br=(np.abs(Y-.72)<.012)|((Y>.72)&(Y<.94)&(np.abs((X*7)%1-.5)<.07)); c=np.where(br[...,None],np.array((.62,.58,.50)),c); s.a[y+30:y+330,x+30:x+w-30]=np.clip(c,0,1)
    fit(r_,(x+30,y+340,w-60,84),'FEBRUARY 1974','sb',72,250,sp=2)
    cw,ch=(w-60)/7,71; y0=y+436
    for i,t in enumerate(('Mo','Tu','We','Th','Fr','Sa','Su')): fit(r_ if i==6 else d,(x+30+i*cw,y0,cw,36),t,'s',28,235)
    for k in range(1,29):
        q=k+3; i,j=q%7,q//7; b=(x+30+i*cw,y0+42+j*ch,cw,ch); fit(r_ if i==6 else d,b,str(k),'sb',46,245); d.rectangle([b[0],b[1],b[0]+cw,b[1]+ch],outline=70,width=1)
        if k<14: hand(P,'/',b[0]+cw*.30,b[1]+ch*.80,24,3.,.2,60+k,.85,.6,1.6,False)
    b=(x+30+3*cw,y0+42+(17//7)*ch); import cv2; el=np.zeros((N,N),np.float32); cv2.ellipse(el,(int((b[0]+cw/2)*16),int((b[1]+ch/2)*16)),(int(cw*.47*16),int(ch*.48*16)),8,20,395,1.,3,cv2.LINE_AA,4); P=np.maximum(P,el*.9); fit(d,(x+30,y+h-34,w-60,24),'Glacier Line','r',19,190); s.put(rd,(.52,.05,.04),.92,.08,3); s.put(im,(.07,.065,.06),.94,.08,4)
    # newspaper with the crossword of 13 February
    x,y,w,h=NEWS; s.paper(NEWS,(.80,.75,.63),5,.6,.6); im,d=s.layer(); fit(d,(x+20,y+16,w-40,92),'THE VALLEY PAPER','rb',84,245); d.line([(x+20,y+112),(x+w-20,y+112)],fill=230,width=3); fit(d,(x+22,y+114,w-44,28),'Wednesday, 13 February 1974','r',22,230,'l'); fit(d,(x+22,y+114,w-44,28),'30 rappen','r',22,230,'r'); d.line([(x+20,y+143),(x+w-20,y+143)],fill=220,width=1)
    C,W=crossword(); n=13; q=36; gx,gy=x+24,y+202; fit(d,(x+24,y+150,n*q,46),'CROSSWORD','rb',36,240,'l'); d.rectangle([gx-2,gy-2,gx+n*q+2,gy+n*q+2],outline=250,width=3); num={};
    for a,(wd,u,v,dx) in enumerate(sorted(W,key=lambda t:(t[2],t[1]))): num.setdefault((u,v),len(num)+1)
    for v in range(n):
        for u in range(n):
            b=[gx+u*q,gy+v*q,gx+(u+1)*q,gy+(v+1)*q]
            if (u,v) not in C: d.rectangle(b,fill=215)
            else:
                d.rectangle(b,outline=235,width=1)
                if (u,v) in num: d.text((b[0]+3,b[1]+1),str(num[u,v]),font=F('s',10),fill=230)
    miss=set()                                                                            # the last word was never found
    for wd,u,v,dx in W[-2:]: miss|={(u+dx*i,v+(1-dx)*i) for i in range(len(wd))}
    for wd,u,v,dx in W[:-2]: miss-={(u+dx*i,v+(1-dx)*i) for i in range(len(wd))}
    for (u,v),c in C.items():
        if (u,v) not in miss: hand(P,c,gx+u*q+q*.32,gy+v*q+q*.84,10.2,2.1,.04,2000+u*31+v,.95,.6,1.5,False)
    f=F('r',15); yy=gy
    for ti,k in(('ACROSS',1),('DOWN',0)):
        d.text((gx+n*q+22,yy),ti,font=F('rb',19),fill=240); yy+=24
        for a,wd in sorted((num[u,v],wd) for wd,u,v,dx in W if dx==k):
            l='%d  %s (%d)'%(a,WORDS[wd],len(wd)); cur=''
            for z in l.split(' '):
                if d.textlength(cur+' '+z,font=f)>w-n*q-66: d.text((gx+n*q+22,yy),cur,font=f,fill=228); yy+=16; cur='     '+z
                else: cur=(cur+' '+z) if cur else z
            d.text((gx+n*q+22,yy),cur,font=f,fill=228); yy+=17
        yy+=8
    top=max(gy+n*q+24,yy+6); cw=(w-40-2*18)/3; f=F('r',15); [column(d,x+20+i*(cw+18),top,cw,y+h-18-top,f,17,30+i) for i in range(3)]; [d.line([(x+20+i*(cw+18)-9,top),(x+20+i*(cw+18)-9,y+h-20)],fill=120,width=1) for i in(1,2)]
    x,y,w,h=BACK; s.paper(BACK,(.80,.75,.63),6,.6,.6); cw=(w-40-2*16)/3; [column(d,x+20+i*(cw+16),y+18,cw,h-36,f,17,60+i) for i in range(3)]; s.put(im,(.09,.085,.08),.90,.07,7,.35)
    # the pay list: 96 bundles of 100 notes of 100 francs, every bundle has its number
    x,y,w,h=PAY; s.paper(PAY,(.86,.83,.74),8,.45); im,d=s.layer(); rd,r_=s.layer(); fit(d,(x+40,y+26,w-80,44),'PAY LIST','mb',42,245,'l'); fit(d,(x+40,y+34,w-80,34),'Sheet 1 of 1','m',20,225,'r'); L=['Dam, camps one, two and three. 600 men.','February 1974. By the night train of 14 February.','Cantonal Bank, 13 February 1974: 96 bundles,','each of 100 notes of 100 francs.']; [d.text((x+40,y+82+i*25),t,font=F('m',20),fill=230) for i,t in enumerate(L)]; d.line([(x+40,y+192),(x+w-40,y+192)],fill=220,width=2); fit(d,(x+40,y+196,w-80,28),'Numbers of the bundles','mb',20,235,'l'); f=F('m',19); k0=4417
    for i in range(96):
        c,r=i//24,i%24; u,v=x+44+c*164,y+234+r*26; d.text((u,v),'%d'%(k0+i),font=f,fill=228); d.text((u+66,v),'10 000',font=f,fill=215)
        if (i*7919)%11 not in(3,): hand(P,'/',u+50,v+17,6.5,1.7,.45,3000+i,.7,.6,1.6,False)
    d.line([(x+40,y+866),(x+w-40,y+866)],fill=220,width=2); fit(d,(x+40,y+874,w-80,34),'Total francs   960 000','mb',26,240,'r'); d.line([(x+60,y+985),(x+300,y+985)],fill=190,width=1); d.line([(x+w-300,y+985),(x+w-60,y+985)],fill=190,width=1); fit(d,(x+60,y+988,240,24),'Cantonal Bank','m',16,205); fit(d,(x+w-300,y+988,240,24),'Pay Office','m',16,205); hand(H,'E. Vogt',x+92,y+972,13,2.,.3,71,.95,.6,1.5); hand(H,'V. Grauholz',x+w-286,y+974,13,2.4,.36,72,.98,.6,1.8); c=(x+w-178,y+936); r_.ellipse([c[0]-58,c[1]-58,c[0]+58,c[1]+58],outline=230,width=4); r_.ellipse([c[0]-46,c[1]-46,c[0]+46,c[1]+46],outline=200,width=2); fit(r_,(c[0]-44,c[1]-22,88,22),'DAM WORKS','sb',14,230); fit(r_,(c[0]-44,c[1],88,20),'PAY OFFICE','sb',13,230); s.put(rd,(.36,.06,.20),.75,.45,9,.5); s.put(im,(.07,.07,.09),.92,.14,10,.35)
    [s.a.__setitem__((slice(y+v-1,y+v+2),slice(x,x+w)),s.a[y+v-1:y+v+2,x:x+w]*np.array([.90,1.03,.93])[:,None,None]) for v in(h//3,2*h//3)]
    # railway pass
    x,y,w,h=PASS; s.paper(PASS,(.55,.62,.55),12,.5); im,d=s.layer(); d.rectangle([x+8,y+8,x+w-9,y+h-9],outline=170,width=2); d.line([(x+w//2,y+4),(x+w//2,y+h-4)],fill=150,width=2); fit(d,(x+w//2+14,y+16,w//2-28,34),'GLACIER LINE','rb',26,240); fit(d,(x+w//2+14,y+50,w//2-28,26),'Railway pass','r',22,235); fit(d,(x+w//2+14,y+78,w//2-28,22),'No 0731','m',18,230)
    for i,t in enumerate(('Name','Service','Age','Year')): d.text((x+w//2+18,y+112+i*46),t,font=F('r',13),fill=205); d.line([(x+w//2+18,y+154+i*46),(x+w-22,y+154+i*46)],fill=150,width=1)
    for i,t in enumerate(('Anna Rieder','Mail, night train','23','1974')): hand(H,t,x+w//2+(82 if i>1 else 70 if i else 60),y+150+i*46,8.6 if i!=1 else 7.4,1.7,.16,80+i,.97,.6)
    bx=(x+34,y+36,176,222); X,Y=np.meshgrid(np.linspace(-1,1,bx[2]),np.linspace(-1.26,1.26,bx[3])); n_=noise((bx[3],bx[2]),(6,5),14,5); bg=.66+.10*Y*-.4+(n_-.5)*.10; E=lambda cx,cy,a,b:np.clip((1-np.sqrt(((X-cx)/a)**2+((Y-cy)/b)**2))*6,0,1); hair=np.maximum(E(0,-.28,.50,.60),np.maximum(E(-.30,.10,.24,.52),E(.30,.10,.24,.52))); face=E(0,-.16,.335,.45); neck=np.clip((.17-np.abs(X))*14,0,1)*((Y>.1)&(Y<.7)); sh=np.clip(1-np.abs(X/.86)**2.6-np.clip((.86-Y)/.42,0,9)**2,0,1); sh=np.clip(sh*7,0,1); c=bg; c=c*(1-sh)+.20*sh; c=c*(1-hair)+(.15+.05*n_)*hair; c=c*(1-neck)+.50*neck; c=c*(1-face)+(.62-.12*np.abs(X)-.06*(Y+.2))*face; fr=np.clip((-.42-Y+.06*np.sin(X*9))*9,0,1)*face; c=c*(1-fr)+.17*fr; c=cv2.GaussianBlur(c.astype(np.float32),(0,0),3.2); s.a[bx[1]:bx[1]+bx[3],bx[0]:bx[0]+bx[2]]=np.clip(c[...,None]*np.array((1.04,.98,.86))+.03,0,1); d.rectangle([bx[0]-6,bx[1]-6,bx[0]+bx[2]+5,bx[1]+bx[3]+5],outline=0); rd,r_=s.layer(); r_.ellipse([bx[0]+100,bx[1]+146,bx[0]+212,bx[1]+258],outline=235,width=4); fit(r_,(bx[0]+106,bx[1]+190,100,24),'MAIL SERVICE','sb',12,235); s.put(im,(.06,.09,.07),.92,.2,15); s.put(rd,(.10,.09,.28),.7,.5,16,.5); fit_=None
    # what a mail clerk has to know
    x,y,w,h=RULES; s.paper(RULES,(.87,.83,.71),18,.6); im,d=s.layer(); d.rectangle([x+14,y+14,x+w-15,y+h-15],outline=220,width=3); fit(d,(x+26,y+30,w-52,44),'NIGHT TRAIN','rb',42,245); fit(d,(x+26,y+76,w-52,34),'Rules for the mail carriage','ri',25,235); T=['1. The sliding door is locked from outside before the train leaves.','2. Registered letters and money lie in the iron box. The box is locked.','3. The stove is not left alone in the tunnel.','4. Nobody travels in this carriage but the clerk.','5. Every bag is sealed before it is given out.','6. Letters for the camps are sorted before the bridge.','7. A light is not a toy.','8. Whoever finds something writes it down.']; yy=y+126; f=F('r',19)
    for t in T:
        cur=''
        for z in t.split():
            if d.textlength(cur+' '+z,font=f)>w-76: d.text((x+34,yy),cur,font=f,fill=232); yy+=23; cur='    '+z
            else: cur=(cur+' '+z) if cur else z
        d.text((x+34,yy),cur,font=f,fill=232); yy+=34
    fit(d,(x+26,y+h-62,w-60,30),'The Management','ri',20,225,'r'); s.put(im,(.08,.07,.06),.92,.08,19)
    x,y,w,h=TAG; s.paper(TAG,(.74,.62,.42),21,.4); im,d=s.layer(); d.rectangle([x+8,y+8,x+w-9,y+h-9],outline=190,width=2); fit(d,(x+30,y+16,w-50,40),'DAM','sb',42,240,sp=4); fit(d,(x+30,y+60,w-50,30),'NIGHT TRAIN','m',24,230); s.put(im,(.08,.07,.06),.9,.3,22); hand(H,'14 Feb. 24 letters',x+48,y+118,9.5,1.6,.15,95,.95,.6)
    x,y,w,h=BAND; s.paper(BAND,(.84,.80,.66),24,.4); im,d=s.layer(); d.line([(x,y+6),(x+w,y+6)],fill=170,width=3); d.line([(x,y+h-8),(x+w,y+h-8)],fill=170,width=3); fit(d,(x+8,y+3,w*.60,h-6),'CANTONAL BANK   100 x 100 francs','sb',19,240); fit(d,(x+w*.62,y+3,w*.37,h-6),'13 FEB 1974','mb',21,240); s.put(im,(.10,.10,.24),.9,.3,25)
    # the book of registered letters
    x,y,w,h=BOOK; s.paper(BOOK,(.86,.83,.73),28,.4); im,d=s.layer(); fit(d,(x+20,y+10,w-40,36),'REGISTERED LETTERS','rb',26,230); cols=[0,.12,.52,.80,1.]
    for j in range(24): d.line([(x+16,y+84+j*28),(x+w-16,y+84+j*28)],fill=95,width=1)
    [d.line([(x+16+c*(w-32),y+54),(x+16+c*(w-32),y+h-20)],fill=130,width=1) for c in cols]; [fit(d,(x+16+cols[i]*(w-32),y+54,(cols[i+1]-cols[i])*(w-32),28),t,'r',17,220) for i,t in enumerate(('No','To','Place','Weight'))]; s.put(im,(.14,.18,.30),.8,.2,29)
    for j in range(15):
        a=ADR[j%len(ADR)][0]; yy=y+106+j*28; hand(H,str(281+j),x+24,yy,7,1.3,.1,400+j,.9,.6); hand(H,a[0],x+100,yy,7.2,1.3,.17,420+j,.93,.6); hand(H,next((q.split(',')[0] for q in a[1:] if q[:4] in('Camp','Site','Powe')),'Dam'),x+w*.54,yy,6.8,1.3,.17,440+j,.9,.6); hand(H,'%d g'%(18+j*13%70),x+w*.83,yy,7,1.3,.17,460+j,.9,.6)
    s.ink(H,(.035,.05,.15),k=.92); g=noise((N,N),(N/3.,N/3.),41,2); s.ink(P*np.clip(.45+g,0,1),(.20,.20,.22),k=.95); s.save('sheets')
def kraft():
    """brown wrapping paper that goes on without a seam"""
    from PIL import Image; n=1024; g=np.random.default_rng(6); fx=np.fft.fftfreq(n)*n; k=np.hypot(fx[:,None],fx[None]); L=lambda a,sx=1.,sy=1.:(lambda q:(q-q.mean())/q.std())(np.fft.ifft2(np.fft.fft2(g.normal(0,1,(n,n)))*np.where(np.hypot(fx[:,None]*sy,fx[None]*sx)>0,np.maximum(np.hypot(fx[:,None]*sy,fx[None]*sx),1.)**-a,0)).real)
    cl,fi,sp=L(1.6),L(.9,.25,1.6),L(.45); c=np.array((.545,.400,.235))*(1+.045*cl[...,None]+.040*fi[...,None]+.020*sp[...,None]); d=np.clip(L(.7)-2.6,0,1)[...,None]; c=c*(1-d*.5); Image.fromarray((np.clip(c,0,1)*255).astype(np.uint8)).save(TX+'kraft.png')
def tick():
    """ticking: the striped, tightly woven cloth of straw sacks. 1024 pictures points are .28 m, it goes on without a seam"""
    from PIL import Image; n=1024; g=np.random.default_rng(9); y=np.arange(n)/n*.28; p=(y%.07)/.07; band=lambda a,b,s=.0035:np.clip((p-a)/s,0,1)*np.clip((b-p)/s,0,1); blue=np.maximum.reduce([band(.10,.30),band(.355,.375),band(.40,.42),band(.70,.72),band(.745,.765),band(.80,.86)])
    fx=np.fft.fftfreq(n)*n; L=lambda sx,sy,a:(lambda q:(q-q.mean())/q.std())(np.fft.ifft2(np.fft.fft2(g.normal(0,1,(n,n)))*np.maximum(np.hypot(fx[:,None]*sy,fx[None]*sx),1.)**-a).real); warp=L(.03,1.,.55); weft=L(1.,.05,.55); cl=L(1.,1.,1.5); X,Y=np.meshgrid(np.arange(n),np.arange(n)); tw=((X*1+Y)//2)%4                     # twill: fine diagonal
    k=np.clip(blue[:,None]*(.90+.08*warp)+.0,0,1); base=np.array((.720,.655,.530)); ink=np.array((.165,.225,.350)); c=base*(1-k[...,None])+ink*k[...,None]; c=c*(1+.050*warp+.035*weft+.05*cl)[...,None]*np.where(tw==0,.88,1.03)[...,None]; Image.fromarray((np.clip(c,0,1)*255).astype(np.uint8)).save(TX+'tick.png')
def draw(): os.makedirs(os.path.dirname(TX),exist_ok=True); [f() for f in(flat,kraft,tick,pencil,stencil,papers,sheets)]; print('drawn',flush=True)
if __name__=='__main__': draw()
