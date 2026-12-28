"""pen, typewriter, stamps, postmarks, old paper and old photographs: everything that the pictures of the small things are drawn with (st_things_pic.py). All by program, nothing copied.
The letters of the alphabet G are the ones of st_mail_pic.py; every writer bends them in their own way (WRITER)"""
import sys,os,math,random,zlib,numpy as np
N=2048
TX='/tmp/claude-0/s/952884577171/scratchpad/b3d/assets/tx/st_things_'; FD='/usr/share/fonts/truetype/'
# ---- every letter as strokes of a pen, x-height 1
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
G['q']=(1.05,[[(0,.15),(.30,.62),(.62,.96),(.40,1.0),(.14,.72),(.10,.35),(.26,.05),(.50,.12),(.72,.52),(.80,.97)],[(.80,.97),(.74,.1),(.70,-.95)],[(.70,-.95),(.86,-.5),(1.05,.28)]])
G['!']=(.45,[[(.22,2.0),(.16,.55)],[(.12,.04),(.15,.07)]]); G['(']=(.5,[[(.42,2.1),(.12,1.0),(.36,-.3)]]); G[')']=(.5,[[(.10,2.1),(.40,1.0),(.08,-.3)]]); G['=']=(.8,[[(.05,.95),(.65,.98)],[(.05,.55),(.65,.58)]]); G['+']=(.8,[[(.05,.75),(.68,.78)],[(.36,1.1),(.34,.40)]])
# how somebody writes. h: height of a small letter in millimetres, w: width of the line, sl: slant, sx: how wide, asc: how tall the long ones, wild: how restless, own: how far from the alphabet of school, join: joined up, sp: gap between words
WRITER=dict(
 clerk=dict(h=1.9,w=.34,sl=.16,sx=.92,asc=.95,wild=.8,own=.02,sp=.62,ink=(.05,.06,.16)), child7=dict(h=3.7,w=.75,sl=.02,sx=1.02,asc=.86,wild=2.6,own=.05,join=False,sp=.95,ink=(.10,.10,.115),pencil=1), child11=dict(h=2.7,w=.46,sl=-.05,sx=1.0,asc=.88,wild=1.9,own=.05,sp=.80,ink=(.04,.09,.32)), child9=dict(h=2.6,w=.50,sl=.10,sx=.95,asc=.84,wild=1.7,own=.04,join=False,sp=.80,ink=(.05,.08,.30)),
 woman=dict(h=2.0,w=.33,sl=.24,sx=1.0,asc=1.10,wild=.8,own=.05,sp=.62,ink=(.035,.045,.17)), round=dict(h=2.2,w=.38,sl=.03,sx=1.10,asc=.82,wild=.9,own=.06,sp=.60,ink=(.09,.03,.14)), old=dict(h=2.1,w=.30,sl=.36,sx=.86,asc=1.30,wild=1.9,own=.07,sp=.70,ink=(.045,.04,.045)), worker=dict(h=2.6,w=.46,sl=.05,sx=1.0,asc=.92,wild=1.3,own=.045,join=False,sp=.72,ink=(.03,.05,.19)), clock=dict(h=1.55,w=.26,sl=.12,sx=.98,asc=1.22,wild=.35,own=.03,sp=.62,ink=(.04,.035,.03)),
 quick=dict(h=1.9,w=.42,sl=.42,sx=1.14,asc=1.05,wild=1.5,own=.10,sp=.66,ink=(.03,.04,.12)), music=dict(h=2.1,w=.55,sl=.20,sx=1.02,asc=1.05,wild=1.0,own=.07,sp=.60,ink=(.05,.04,.04)), farmer=dict(h=2.5,w=.44,sl=.0,sx=.90,asc=.95,wild=1.5,own=.08,sp=.72,ink=(.07,.07,.08),pencil=1), father=dict(h=2.2,w=.40,sl=.14,sx=1.06,asc=1.0,wild=1.3,own=.06,sp=.70,ink=(.03,.05,.13)), sister=dict(h=2.0,w=.38,sl=.30,sx=1.12,asc=.92,wild=1.2,own=.08,sp=.62,ink=(.10,.025,.045)), ernst=dict(h=2.4,w=.44,sl=.22,sx=.94,asc=1.12,wild=1.5,own=.10,sp=.70,ink=(.03,.04,.10)), mother=dict(h=2.4,w=.36,sl=.30,sx=.90,asc=1.18,wild=1.4,own=.08,sp=.72,ink=(.04,.05,.17)), rosm=dict(h=2.1,w=.32,sl=.12,sx=1.06,asc=1.04,wild=.7,own=.05,sp=.64,ink=(.05,.035,.12)), shy=dict(h=1.7,w=.30,sl=.08,sx=.84,asc=1.0,wild=.9,own=.05,sp=.70,ink=(.04,.05,.15)))
def curve(P,n):
    P=np.array(P,float)
    if len(P)<3: return P[0]+(P[-1]-P[0])*np.linspace(0,1,n)[:,None]
    from scipy.interpolate import CubicSpline; d=np.r_[0,np.cumsum(np.maximum(np.linalg.norm(np.diff(P,axis=0),axis=1),1e-6)**.62)]; return CubicSpline(d,P)(np.linspace(0,d[-1],n))
def glyph(ch,o,name):
    """a letter as this person writes it"""
    ad,S=G[ch]; g=np.random.default_rng(zlib.crc32((name+ch).encode())); k=o.get('own',0.); R=[]; asc=o.get('asc',1.); sx=o.get('sx',1.)
    for P in S:
        q=np.array(P,float); y=q[:,1]; y=np.where(y>1.,1+(y-1)*asc,np.where(y<0,y*(.5+.5*asc),y)); J=g.normal(0,k,(4,2)); t=np.linspace(0,1,len(q)); q=np.stack([q[:,0]*sx,y],1)+np.stack([np.interp(t,np.linspace(0,1,4),J[:,c]) for c in(0,1)],1); R.append(q)
    return ad*sx,R
def wide(txt,h,o): return sum(h*o.get('sp',.62) if c==' ' else (G[c][0]*o.get('sx',1.)+(.20 if c in 'bhklf' else 0))*h for c in txt)
def hand(im,txt,x,y,px,who,seed=1,h=None,k=1.,ss=3,rise=0.):
    """writes on the array im (0 paper, 1 full ink). x,y: start of the line in pixels, px: pixels in a millimetre, who: a name in WRITER, h: another height, rise: the line climbs (pixels per pixel). Gives the x where it ends"""
    import cv2; o=WRITER[who]; h=(h or o['h'])*px; w=max(o['w']*px*(h/(o['h']*px))**.5,.9); wild=o['wild']; join=o.get('join',True); g=np.random.default_rng(seed); X=x; last=None; pts=[]; wob=g.uniform(0,6.28,3); base=lambda q:h*.075*wild*(math.sin(q/h*.23+wob[0])+.6*math.sin(q/h*.61+wob[1]))+(q-x)*rise
    for ch in txt:
        if ch==' ': X+=h*o['sp']*g.uniform(.85,1.2); last=None; continue
        X+=h*.20 if ch in 'bhklf' and last is not None else 0.; ad,S=glyph(ch,o,who); q0=h*(1+g.normal(0,.03*wild)); dx=g.normal(0,.03*wild)*h; tilt=o['sl']+g.normal(0,.022*wild); J=g.normal(0,.022*wild,(4,2)); low=ch.islower() and join; mine=[]
        for i,P in enumerate(S):
            if i==0 and last is not None and low and len(P)>2: P=P[1:]
            q=curve(P,max(int(len(P)*9),10)); t=np.linspace(0,1,len(q)); q=q+np.stack([np.interp(t,np.linspace(0,1,4),J[:,c]) for c in(0,1)],1); u=X+dx+(q[:,0]+q[:,1]*tilt)*q0; v=y-base(X)-q[:,1]*q0; e=np.stack([u,v],1)
            if i==0 and last is not None and low: e=np.concatenate([last+(e[0]-last)*np.linspace(0,1,6)[1:-1,None],e])
            gy=np.gradient(e[:,1]); mine.append((e,.80+.20*np.sin(np.linspace(0,3.14,len(e)))+gy/max(np.abs(gy).max(),1e-6)*.17))
        pts+=mine; ex={'t':1,'i':1,'x':0,'j':1}.get(ch,len(S)-1); last=mine[ex][0][-1] if low else None; X+=ad*q0*(1+g.normal(0,.03*wild))
    grain=np.random.default_rng(seed+5); pen=o.get('pencil',0)
    for e,pr in pts:
        pad=int(w*2+3); x0,y0=np.floor(e.min(0)).astype(int)-pad; x1,y1=np.ceil(e.max(0)).astype(int)+pad; x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,im.shape[1]),min(y1,im.shape[0])
        if x1-x0<2 or y1-y0<2: continue
        one=np.zeros(((y1-y0)*ss,(x1-x0)*ss),np.float32); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(e,axis=0),axis=1))]; n=max(int(d[-1]*ss/1.2),2); s=np.linspace(0,d[-1],n); a,b,p=(np.interp(s,d,c) for c in(e[:,0],e[:,1],pr))
        for i in range(n): cv2.circle(one,(int((a[i]-x0)*ss*16),int((b[i]-y0)*ss*16)),max(int(w*.5*ss*16*(.75+.35*p[i])),8),float(.55+.45*p[i]),-1,cv2.LINE_AA,4)
        one=cv2.resize(one,(x1-x0,y1-y0),interpolation=cv2.INTER_AREA); one=one*np.clip(grain.normal(.72,.28,one.shape),0,1).astype(np.float32) if pen else one; im[y0:y1,x0:x1]=np.maximum(im[y0:y1,x0:x1],one*k)
    return X
def split(txt,W,width):
    """words into lines not wider than W"""
    L=[]; cur=''
    for z in txt.split():
        t=(cur+' '+z).strip()
        if cur and width(t)>W: L.append(cur); cur=z
        else: cur=t
    return L+([cur] if cur else [])
def typed(s,box,txts,px,col=(.07,.065,.075),mm=2.55,lead=4.9,seed=1,gap=1.6,ribbon=.35):
    """a typewriter: every letter struck a little differently. txts: paragraphs, mm: width of a letter. Gives the y below the last line (pixels)"""
    x,y,w,h=box; cw=mm*px; f=F('t',int(cw*1.67)); g=np.random.default_rng(seed); im,d=s.layer(); from PIL import Image,ImageDraw; yy=y; own={}
    for t in txts:
        for l in (split(t,w,lambda q:len(q)*cw) if t else ['']):
            for i,ch in enumerate(l):
                if ch==' ': continue
                if ch not in own: own[ch]=(g.normal(0,.035),g.normal(0,.05),g.uniform(.78,1.))
                a,b,c=own[ch]; d.text((x+(i+a)*cw+g.normal(0,.35),yy+(b*cw)+g.normal(0,.3)),ch,font=f,fill=int(255*c*g.uniform(.74,1.)))
            yy+=lead*px
        yy+=lead*px*(gap-1)
    s.put(im,col,.95,ribbon,seed+3,.45); return yy
def noise(shape,cells,seed,oct_=5,rough=.55):
    import cv2; g=np.random.default_rng(seed); o=np.zeros(shape,np.float32); a=1.; t=0
    for i in range(oct_): c=(max(int(cells[0]*2**i),2),max(int(cells[1]*2**i),2)); c=(min(c[0],shape[0]),min(c[1],shape[1])); o+=a*cv2.resize(g.random(c).astype(np.float32),shape[::-1],interpolation=cv2.INTER_CUBIC); t+=a; a*=rough
    return o/t
def F(kind,size):
    from PIL import ImageFont; f={'sb':'liberation/LiberationSans-Bold','s':'liberation/LiberationSans-Regular','rb':'liberation/LiberationSerif-Bold','r':'liberation/LiberationSerif-Regular','ri':'liberation/LiberationSerif-Italic','m':'liberation/LiberationMono-Regular','t':'freefont/FreeMonoBold','mb':'liberation/LiberationMono-Bold'}[kind]; return ImageFont.truetype(FD+f+'.ttf',size)
class Sheet:
    """a picture that is built up in layers: paper, print, ink, age"""
    def __init__(s,w=N,h=N,col=(1,1,1)): s.w,s.h=w,h; s.a=np.ones((h,w,3),np.float32)*np.array(col,np.float32)
    def paper(s,b,col,seed,age=.35,spots=1.):
        x,y,w,h=b; n=noise((h,w),(h/90+1,w/90+1),seed); f=noise((h,w),(h/5,w/5),seed+1,2); X,Y=np.meshgrid(np.arange(w),np.arange(h)); e=np.minimum(np.minimum(X,w-1-X),np.minimum(Y,h-1-Y))/max(min(w,h),1); e=np.exp(-e/.045)*age*(.5+n); c=np.array(col,np.float32)*(1+(f[...,None]-.5)*.05+(n[...,None]-.5)*.10*age*2); br=np.array((.62,.47,.28),np.float32); c=c*(1-e[...,None]*.55)+br*e[...,None]*.55; q_=np.random.default_rng(seed+2); import cv2; sp=np.zeros((h,w),np.float32); [cv2.circle(sp,(int(q_.integers(0,w)),int(q_.integers(0,h))),int(q_.integers(1,4)),float(q_.uniform(.2,.9)),-1) for _ in range(int(w*h/5200*spots*q_.uniform(.3,1.6)))]; sp=cv2.GaussianBlur(sp,(0,0),1.3)*.55+np.clip((cv2.GaussianBlur(noise((h,w),(h/70+1,w/70+1),seed+3,3),(0,0),6)-.60)*2.2,0,.22)*spots; c=c*(1-sp[...,None]*.4)+np.array((.55,.40,.22),np.float32)*sp[...,None]*.4; s.a[y:y+h,x:x+w]=np.clip(c,0,1)
    def ink(s,mask,col,x=0,y=0,k=1.): mask=mask[max(-y,0):s.h-y,max(-x,0):s.w-x]; x,y=max(x,0),max(y,0); h,w=mask.shape; a=s.a[y:y+h,x:x+w]; m=np.clip(mask[...,None]*k,0,1); a[:]=a*(1-m)+np.array(col,np.float32)*m
    def layer(s):
        from PIL import Image,ImageDraw; im=Image.new('L',(s.w,s.h),0); return im,ImageDraw.Draw(im)
    def put(s,im,col,k=1.,worn=0.,seed=5,blur=0.):
        import cv2; m=np.asarray(im,np.float32)/255.; m=cv2.GaussianBlur(m,(0,0),blur) if blur else m; m=m*(1-worn*np.clip((noise(m.shape,(m.shape[0]/14,m.shape[1]/14),seed,3)-.42)*4,0,1)) if worn else m; s.ink(m,col,k=k)
    def save(s,name):
        from PIL import Image; Image.fromarray((np.clip(s.a,0,1)*255+.5).astype(np.uint8)).save(TX+name+'.png',compress_level=5)
def fit(d,box,txt,kind,cap,fill=255,align='c',sp=0,maxw=None):
    """a line of print into a box; cap: size of the type"""
    f=F(kind,int(cap)); w=d.textlength(txt,font=f)+sp*(len(txt)-1); mw=maxw or box[2]-8
    while w>mw and cap>6: cap*=.95; f=F(kind,int(cap)); sp*=.95; w=d.textlength(txt,font=f)+sp*(len(txt)-1)
    x=box[0]+(box[2]-w)/2 if align=='c' else box[0]+box[2]-w if align=='r' else box[0]; y=box[1]+box[3]/2
    if not sp: d.text((x,y),txt,font=f,fill=fill,anchor='lm'); return w
    for ch in txt: d.text((x,y),ch,font=f,fill=fill,anchor='lm'); x+=d.textlength(ch,font=f)+sp
    return w
STAMPS=[((.36,.07,.06),'bridge','20'),((.05,.15,.33),'peak','30'),((.07,.24,.12),'flower','10'),((.42,.23,.04),'horn','40'),((.22,.09,.27),'engine','20'),((.03,.27,.30),'boat','50')]
def stamp(s,x,y,w,h,kind,seed=0,turn=0.):
    """a stamp of our own drawing, engraved in fine lines, with real teeth: bridge, peak, flower, horn, engine, boat. x,y: its upper left corner"""
    from PIL import Image,ImageDraw; import cv2; k=6; W,H=int(w*k),int(h*k); col,what,val=STAMPS[kind%6]; im=Image.new('L',(W,H),0); d=ImageDraw.Draw(im); a0,b0,a1,b1=W*.10,H*.085,W*.90,H*.915; X=lambda u:a0+(a1-a0)*u; Y=lambda v:b0+(b1-b0)*v; lw=lambda q:max(int(W*q),1)
    d.rectangle([a0,b0,a1,b1],outline=255,width=lw(.012)); u0,v0,u1,v1=.05,.05,.95,.79; yy,xx=np.mgrid[0:H,0:W].astype(np.float32); U=(xx-X(0))/(X(1)-X(0)); V=(yy-Y(0))/(Y(1)-Y(0)); tone=np.zeros((H,W),np.float32); n=noise((H,W),(5,5),90+kind,4)
    sky=.10+.34*np.clip(1-V/.5,0,1); tone[:]=sky
    ridge=lambda c,a,b,s=0:c-sum(q*np.exp(-((U-p)/z)**2) for p,q,z in a)+(n-.5)*b
    if what=='bridge':
        r=ridge(.46,[(.30,.26,.16),(.72,.20,.13)],.16); tone=np.where(V>r,.30+.30*n+.25*(np.sin((U*3+V*2)*30)>.3),tone); dk=(V>.44)&(V<.485); arch=((U*4.2)%1-.5); op=(V>.485)&(V<.74)&(np.abs(arch)<np.where(V<.55,np.sqrt(np.clip(1-((.55-V)/.055)**2,0,1))*.36,.36)); tone=np.where((V>.485)&(V<.76)&~op,.92,tone); tone=np.where(op,.12+.2*n,tone); tone=np.where(dk,1.,tone); tone=np.where((V>.40)&(V<.438)&(U>.12)&(U<.62)&((U*9)%1>.10),.95,tone)
    elif what=='peak':
        r=ridge(.62,[(.42,.44,.17),(.70,.25,.12),(.12,.14,.13)],.12); sn=(V>r)&(V<r+.16+.10*np.sin(U*40)); tone=np.where(V>r,.55+.35*(np.sin((U-V*.6)*70)>0)*(n>.42),tone); tone=np.where(sn,.12+.35*((U-.42+.1*(n-.5))>0),tone); tone=np.where(V>.70+.02*np.sin(U*26),.85,tone)
    elif what=='flower':
        tone[:]=.16+.10*(np.sin(V*160)>0); cx,cy=.5,.36; R=np.hypot((U-cx)*.80,V-cy); A=np.arctan2(V-cy,(U-cx)*.8); pet=R<.19*(.62+.38*np.abs(np.cos(A*2.5+.4)))*1.15; tone=np.where(pet,.75-.55*np.abs(np.sin(A*2.5+.4+R*3))*(np.sin(R*260)>-.2),tone); tone=np.where(R<.045,.08+.9*(np.sin(A*9)>0),tone); st=np.abs(U-.5-.06*np.sin(V*6))<.016; tone=np.where(st&(V>.52),.95,tone); lf=((U-.38)/.15)**2+((V-.68+.5*(U-.38))/.045)**2<1; l2=((U-.63)/.14)**2+((V-.64-.5*(U-.63))/.045)**2<1; tone=np.where(lf|l2,.70+.25*(np.sin((U+V)*120)>0),tone)
    elif what=='horn':
        tone[:]=.18+.10*(np.sin((U+V)*110)>0); R=np.hypot((U-.42)*.8,V-.42); tone=np.where(np.abs(R-.145)<.030,.70+.3*(np.sin(R*500)>0),tone); bell=(U>.42)&(np.abs(V-.275)<.026+np.clip(U-.62,0,1)**1.6*.52)&(U<.90); tone=np.where(bell,.92-.5*(np.abs(V-.262)<.008),tone); mp=(U>.12)&(U<.42)&(np.abs(V-.565)<.016+.0*(U)); tone=np.where(mp,.9,tone); c=((U-.55)**2*.6+(V-.60)**2)<.0; q=np.abs(np.hypot((U-.60)*.8,V-.66)-.06)<.012; tone=np.where(q&(V<.70),.8,tone)
    elif what=='engine':
        r=ridge(.40,[(.25,.18,.15),(.75,.24,.17)],.12); tone=np.where(V>r,.30+.25*n,tone); b=(U>.16)&(U<.92)&(V>.34)&(V<.62); tone=np.where(b,.88,tone)
        for a,b_ in((.20,.31),(.35,.44),(.52,.61),(.68,.77)): tone=np.where((U>a)&(U<b_)&(V>.385)&(V<.475),.12,tone)
        tone=np.where((U>.12)&(U<.94)&(np.abs(V-.535)<.007),.1,tone); tone=np.where((U>.10)&(U<.95)&(V>.62)&(V<.665),1.,tone)
        for c in(.26,.40,.66,.80): tone=np.where(np.hypot((U-c)*.8,V-.675)<.045,np.where(np.hypot((U-c)*.8,V-.675)<.022,.25,1.),tone)
        tone=np.where(np.abs(V-.725)<.009,1.,tone); tone=np.where((np.abs(V-.30-np.abs(U-.40)*.35)<.007)&(np.abs(U-.40)<.12),.9,tone); tone=np.where(np.abs(V-.215)<.004,.9,tone)
    else:
        r=ridge(.44,[(.2,.20,.2),(.8,.26,.2)],.10); tone=np.where(V>r,.45+.25*n,tone); wv=V>.52; tone=np.where(wv,.25+.55*(np.sin(V*190+3*np.sin(U*14))>.1),tone); hull=(V>.56)&(V<.665)&(U>.22+(V-.56)*1.1)&(U<.82-(V-.56)*.8); sail=(U>.50)&(U<.50+.24*(V-.12)/.40)&(V>.12)&(V<.525); s2=(U<.475)&(U>.475-.17*(V-.18)/.34)&(V>.18)&(V<.525); tone=np.where(sail|s2,.05+.1*(np.sin(V*90)>.7),tone); tone=np.where(hull,.96,tone); tone=np.where((np.abs(U-.487)<.008)&(V>.10)&(V<.56),1.,tone)
    box=(U>u0)&(U<u1)&(V>v0)&(V<v1); lines=(yy/(H/92.))%1.; fine=np.clip((tone-np.abs(lines*2-1)*.80)*5+.05,0,1); m=np.asarray(im,np.float32)/255.; m=np.where(box,np.where(tone>.9,1.,fine),m); edge=(np.abs(U-u0)<.008)|(np.abs(U-u1)<.008)|(np.abs(V-v0)<.006)|(np.abs(V-v1)<.006); m=np.where(edge&(U>u0-.008)&(U<u1+.008)&(V>v0-.006)&(V<v1+.006),1.,m)
    t=Image.fromarray((m*255).astype(np.uint8)); d=ImageDraw.Draw(t); d.text((X(.06),Y(.895)),val,font=F('sb',int(H*.115)),fill=255,anchor='lm'); d.text((X(.95),Y(.868)),'GLACIER',font=F('sb',int(H*.050)),fill=255,anchor='rm'); d.text((X(.95),Y(.930)),'LINE',font=F('sb',int(H*.050)),fill=255,anchor='rm'); m=np.asarray(t,np.float32)/255.
    al=np.ones((H,W),np.float32); r=W*.026; st=W/13.; q=Image.new('L',(W,H),255); d=ImageDraw.Draw(q)
    for i in range(14): [d.ellipse([i*st-r,c-r,i*st+r,c+r],fill=0) for c in(0,H)]
    for i in range(int(H/st)+2): [d.ellipse([c-r,i*st-r,c+r,i*st+r],fill=0) for c in(0,W)]
    al=np.asarray(q,np.float32)/255.; c=np.array((.90,.88,.81),np.float32)*(1-m[...,None])+np.array(col,np.float32)*m[...,None]
    M=cv2.getRotationMatrix2D((W/2,H/2),turn,1.); c=cv2.warpAffine(c,M,(W,H),flags=cv2.INTER_LINEAR,borderValue=(.88,.85,.78)); al=cv2.warpAffine(al,M,(W,H)); c=cv2.resize(c,(int(w),int(h)),interpolation=cv2.INTER_AREA); al=cv2.resize(al,(int(w),int(h)),interpolation=cv2.INTER_AREA); x,y=int(x),int(y); p=s.a[y:y+int(h),x:x+int(w)]; sh=cv2.GaussianBlur(al,(0,0),1.6); p[:]=p*(1-sh[...,None]*.35)*(1-al[...,None])+p*al[...,None]*0+c*al[...,None]
def postmark(s,cx,cy,r,seed,txt='14.2.74',a='NIGHT TRAIN',b='GLACIER LINE',waves=True,col=(.06,.06,.075)):
    from PIL import Image,ImageDraw; k=4; D=int(r*2+8); im=Image.new('L',((D+int(r*2.6))*k,D*k),0); d=ImageDraw.Draw(im); c=(D/2*k,D/2*k); R_=r*k; d.ellipse([c[0]-R_,c[1]-R_,c[0]+R_,c[1]+R_],outline=255,width=int(k*2)); d.ellipse([c[0]-R_*.62,c[1]-R_*.62,c[0]+R_*.62,c[1]+R_*.62],outline=255,width=int(k*1.4)); d.rectangle([c[0]-R_*.98,c[1]-R_*.24,c[0]+R_*.98,c[1]+R_*.24],fill=0,outline=255,width=int(k*1.4)); d.text(c,txt,font=F('sb',int(R_*.42)),fill=255,anchor='mm'); d.text((c[0],c[1]-R_*.42),'18',font=F('sb',int(R_*.24)),fill=255,anchor='mm')
    for t,a0,sg in((a,-90,1),(b,90,-1)):
        f=F('sb',int(R_*.27)); n=len(t)
        for i,ch in enumerate(t):
            an=math.radians(a0+sg*(i-(n-1)/2)*(150/n)); g=Image.new('L',(int(R_*.5),)*2,0); ImageDraw.Draw(g).text((R_*.25,R_*.25),ch,font=f,fill=255,anchor='mm'); g=g.rotate(-math.degrees(an)-90 if sg>0 else -math.degrees(an)+90,resample=Image.BICUBIC); p=(int(c[0]+R_*.80*math.cos(an)-R_*.25),int(c[1]+R_*.80*math.sin(an)-R_*.25)); im.paste(255,p,g)
    for i in range(5 if waves else 0): y=D/2*k+(i-2)*R_*.34; d.line([(c[0]+R_+3*k+x,y+math.sin(x/R_*4)*R_*.08) for x in np.linspace(0,r*2.5*k,40)],fill=235,width=int(k*1.9))
    g=np.random.default_rng(seed); im=im.rotate(float(g.uniform(-9,9)),resample=Image.BICUBIC,center=c).resize((im.width//k,im.height//k),Image.LANCZOS); a_=np.asarray(im,np.float32)/255; n=noise(a_.shape,(a_.shape[0]/9,a_.shape[1]/9),seed,3); a_=a_*np.clip(1.5-n*1.4,.15,1)*.92; x,y=int(cx-D/2),int(cy-D/2); x1,y1=min(x+a_.shape[1],s.w),min(y+a_.shape[0],s.h); s.ink(a_[:y1-y,:x1-x],col,x,y)
def crease(s,b,lines,seed=1,deep=.10):
    """where a sheet was folded: a light line beside a dark one, the ink rubbed off. lines: ('h' or 'v', place 0..1)"""
    x,y,w,h=b; g=np.random.default_rng(seed); import cv2
    for k,(d,p) in enumerate(lines):
        n=w if d=='h' else h; m=h if d=='h' else w; c=p*m+cv2.GaussianBlur(np.cumsum(g.normal(0,.08,n)).astype(np.float32)[:,None],(1,31),0)[:,0]*.4; q=np.arange(m)[:,None]-c[None]; sh=np.exp(-(q/1.0)**2)*1.1*(.5+.5*g.random(n)[None])-np.exp(-((q-2.2)/2.6)**2)*.9-.35*np.exp(-(np.abs(q)/12.)); sh=sh if d=='h' else sh.T; a=s.a[y:y+h,x:x+w]; a[:]=np.clip(a*(1+deep*sh[...,None]),0,1)
def rag(s,b,seed,col=(0,0,0),k=1.6):
    """the edge of a sheet is not a ruler: takes a pixel here and there"""
    pass
def shade(s,b,k=.06,seed=2):
    """a sheet that is not flat: soft light and dark"""
    x,y,w,h=b; n=noise((h,w),(3,3),seed,2); s.a[y:y+h,x:x+w]*=(1+(n[...,None]-.5)*2*k)
# ---- old photographs
def oldphoto(im,seed,tone='sepia',grain=.055,soft=1.,contrast=1.12,fade=.10,vig=.35,scratch=6,gamma=1.):
    """im: height x width x 3, 0..1: how it would look as a print from 1940 to 1974. tone: sepia, warm or grey"""
    import cv2; h,w=im.shape[:2]; g=np.random.default_rng(seed); a=im.astype(np.float32)**2.2; l=a@np.array((.16,.50,.34),np.float32); l=l**(1/2.2); l=cv2.GaussianBlur(l,(0,0),max(soft*w/900,.3)); hal=cv2.GaussianBlur(np.clip(l-.72,0,1),(0,0),w/90.); l=l+hal*.35; lo,hi=np.percentile(l,(1,99)); l=np.clip((l-lo)/max(hi-lo,1e-3),0,1)**gamma; l=l*l*(3-2*l)*(contrast-1)*2.+l*(1-(contrast-1)*2.)
    X,Y=np.meshgrid(np.linspace(-1,1,w),np.linspace(-1,1,h)); l=l*(1-vig*np.clip((X**2+Y**2)/2,0,1)**1.4); gr=cv2.GaussianBlur(g.normal(0,1,(h,w)).astype(np.float32),(0,0),.75*max(w/900,.8)); gr/=gr.std(); l=l+gr*grain*(.35+1.3*np.sqrt(np.clip(l*(1-l),0,1))); cl=noise((h,w),(3,4),seed+1,4)-.5; l=l+cl*.06; l=fade+l*(1-fade*1.6)
    for _ in range(scratch): x0,y0=g.uniform(0,w),g.uniform(0,h); an=g.normal(1.57,.25) if g.random()<.7 else g.uniform(0,3.1); L=g.uniform(.05,.5)*h; p=[(int(x0+math.cos(an)*t*L+g.normal(0,.4)),int(y0+math.sin(an)*t*L)) for t in np.linspace(0,1,9)]; m=np.zeros((h,w),np.float32); cv2.polylines(m,[np.array(p)],False,1.,1,cv2.LINE_AA); l=l+m*g.uniform(.05,.28)*(1 if g.random()<.75 else -1)
    for _ in range(int(w*h/42000)): m=(int(g.uniform(0,w)),int(g.uniform(0,h))); cv2.circle(l,m,int(g.integers(0,2)),float(g.uniform(.65,.95)),-1,cv2.LINE_AA)
    l=np.clip(l,0,1)[...,None]; T=dict(sepia=((.115,.070,.040),(.52,.40,.27),(.93,.86,.72)),warm=((.070,.058,.048),(.47,.43,.375),(.93,.90,.82)),grey=((.050,.050,.052),(.45,.45,.445),(.92,.915,.89)))[tone]; A,B,C=(np.array(q,np.float32) for q in T); c=np.where(l<.5,A+(B-A)*l*2,B+(C-B)*(l*2-1)); q=np.minimum(np.minimum(X+1,1-X)*w,np.minimum(Y+1,1-Y)*h)/2; e=np.exp(-q/(w*.035))*(.4+.9*noise((h,w),(6,6),seed+4,3)); return np.clip(c*(1-e[...,None]*.18)+np.array((.80,.74,.60))*e[...,None]*.18,0,1)
