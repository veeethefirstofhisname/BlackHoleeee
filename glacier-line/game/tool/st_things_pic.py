"""draws every picture of the package "things": the 24 letters and their envelopes, the old photographs, the certificate of the bells, the contract, the sign on the boats, paper bands, map, pay list.
python st_things_pic.py [letters envelopes docs photos night]   -> b3d/assets/tx/st_things_<name>.png   (R, further down, tells the models where each thing lies: x0,y0,x1,y1 of 0..1 from below, and its size in metres)"""
import sys,os,re,math,json,glob,random
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from st_things_ink import *
HERE=os.path.dirname(os.path.abspath(__file__)); OUT='/tmp/claude-0/s/952884577171/scratchpad/b3d/out/'
# ---- where everything lies
R={}                                                                                     # name -> (picture, (u0,v0,u1,v1), (width, height) in metres)
def reg(name,sheet,b,size,n=2048): x,y,w,h=b; R[name]=(sheet,(x/n,1-(y+h)/n,(x+w)/n,1-y/n),size); return b
def letters():
    """the story as it is written: id -> dict(to,from,text[])"""
    L={}; c=None
    for l in open(HERE+'/../story/letters.txt'):
        q=l.split(None,1)
        if not q or q[0][0]=='#': continue
        if q[0]=='letter': c=L.setdefault(q[1].split()[0],dict(text=[]))
        elif q[0]=='text': c['text'].append(q[1].strip())
        else: c[q[0]]=q[1].strip()
    return L
CELL=(682,1024)
#        writer     size mm     paper colour      lines   date                      name below
LET=dict(l02=('child11',(148,210),(.90,.89,.85),'square','12 February 1974','Lukas'),l03=('type',(148,210),(.89,.86,.78),'','12 February 1974',''),l04=('type',(148,210),(.90,.88,.82),'','11 February 1974',''),l05=('type',(148,210),(.92,.91,.88),'','13 February 1974',''),
 l06=('woman',(126,186),(.91,.87,.77),'','Wednesday night','Lucia'),l07=('type',(148,210),(.80,.73,.58),'','13 February 1974',''),l08=('worker',(135,196),(.90,.87,.78),'rule','Camp Three, 12 February','Heinrich Vogt'),l09=('worker',(135,196),(.90,.87,.78),'rule','Camp Three, 12 February','Heinrich Vogt'),
 l10=('round',(126,186),(.80,.84,.86),'','13 February 1974','Vreni Kunz'),l11=('ernst',(135,196),(.89,.85,.74),'square','12 February','Ernst'),l12=('old',(105,176),(.88,.87,.83),'','',''),l13=('quick',(148,210),(.90,.88,.81),'','12 February 1974','The Football Club of the Village'),
 l14=('father',(135,196),(.87,.82,.68),'rule','28 January 1974','Your father'),l15=('clock',(126,186),(.91,.89,.82),'','13 February 1974','Alfred Stucki, Clockmaker'),l16=('child9',(148,210),(.91,.90,.87),'rule','',''),l17=('sister',(135,196),(.90,.86,.75),'','Bergamo, 6 February','Your sister'),
 l18=('shy',(105,155),(.90,.88,.82),'','',"A passenger of the 17:12"),l19=('shy',(105,155),(.90,.88,.82),'','',"Passenger of the 17:12"),l20=('farmer',(126,186),(.88,.84,.72),'square','12 February',"Your friend from the next valley"),l21=('music',(135,196),(.90,.87,.78),'','12 February 1974',"The conductor"),
 l22=('type',(148,210),(.91,.90,.86),'','13 February 1974',''),l23=('mother',(126,186),(.90,.86,.76),'rule','Tuesday',"Mother"),l24=('rosm',(126,186),(.90,.86,.80),'','13 February 1974','Rosmarie'))
HEAD=dict(l03=('THE HEALTH FUND','OF THE RAILWAY WORKERS','Office for payments','Section 3'),l04=('SCHOOL OF VETERINARY MEDICINE','','The Secretary','Examinations'),l05=('THE HOSPITAL','','Department of the heart','X-ray room 2'),l07=('DEPARTMENT OF DEFENCE','SECTION MOUNTAINS','SECRET','File 7 F'),l22=('THE CANTONAL BANK','','The Director','By special messenger'))
ORDER=['l01','l01b','l02','l03','l04','l05', 'l06','l07','l08','l09','l10','l11', 'l12','l12b','l13','l14','l15','l16', 'l17','l18','l19','l20','l21','l21b', 'l22','l23','l24','notes','blank','blank2']
def cell(n): i=ORDER.index(n); return 'letters_%d'%(i//6+1),(i%3)*683,(i%6)//3*1024
def place_letters():
    b=reg('l01','letters_1',(4,4,1356,1000),(.300,.2212))
    for n in ORDER[2:]:
        s,x,y=cell(n); mm={'l12b':(105,176),'l21b':(148,210),'notes':(148,210),'blank':(148,210),'blank2':(148,210)}.get(n) or LET[n][1]; k=min(674/mm[0],1016/mm[1]); reg(n,s,(x+4,y+4,int(mm[0]*k),int(mm[1]*k)),(mm[0]/1000,mm[1]/1000))
place_letters()
def rows(s,b,px,kind,g):
    """printed lines or squares"""
    x,y,w,h=b; im,d=s.layer(); st=(4. if kind=='square' else 9.)*px; q=y+(6 if kind=='square' else 24)*px
    while q<y+h-3*px: d.line([(x+(2*px if kind=='rule' else 0),q),(x+w-(2*px if kind=='rule' else 0),q)],fill=255,width=1); q+=st
    if kind=='square':
        q=x+3*px
        while q<x+w-2: d.line([(q,y),(q,y+h)],fill=255,width=1); q+=st
    s.put(im,(.45,.55,.68),.42,.2,4)
def torn(s,b,side,seed):
    """the edge where the sheet came off its block: small bites"""
    x,y,w,h=b; g=np.random.default_rng(seed); n=w; bite=np.clip(np.cumsum(g.normal(0,.7,n)),-3,3)+4+g.normal(0,.6,n)
    for i in range(n): k=int(max(bite[i],0)); s.a[y:y+k,x+i]=s.a[y:y+k,x+i]*.0+np.array((.80,.77,.70))
def write(s,b,px,txts,who,seed,top,lead,left=13,right=9,h=None,k=1.,dry=False):
    """paragraphs by hand; gives the y of the last line"""
    x,y,w,_=b; o=WRITER[who]; hh=(h or o['h'])*px; g=np.random.default_rng(seed); yy=y+top*px; W=(w-(left+right)*px)
    for i,t in enumerate(txts):
        for l in split(t,W,lambda q:wide(q,hh,o)*1.03):
            if not dry: hand(s._ink,l,x+left*px+g.normal(0,1.2)*px*.6,yy+g.normal(0,.25)*px,px,who,seed+int(yy),h,k,rise=g.normal(.004,.004)*o['wild'])
            yy+=lead*px
        yy+=lead*px*.28
    return yy
def pen(s): s._ink=np.zeros((s.h,s.w),np.float32)
def dryink(s,who,b,seed):
    """the ink goes on the paper: thicker where the pen was slow"""
    x,y,w,h=b; col=WRITER[who]['ink']; a=s._ink[y:y+h,x:x+w]; n=noise((h,w),(h/60,w/60),seed,3); s.ink(a*(.80+.30*n),col,x,y,.97)
def letter(s,n,T,seed):
    who,mm,col,ruled,date,name=LET[n]; _,x0,y0=cell(n); w,h=R[n][2][0]*1000,R[n][2][1]*1000; px=min(674/w,1016/h); b=(x0+4,y0+4,int(w*px),int(h*px)); s.paper(b,col,seed,.34 if who!='type' else .28,.6); g=np.random.default_rng(seed)
    if ruled: rows(s,b,px,ruled,g)
    x,y,W,H=b; pen(s)
    if who=='type':
        a,b2,c,d_=HEAD[n]; im,d=s.layer(); X=x+14*px; f=F('rb' if n!='l07' else 'sb',int(5.0*px)); d.text((X,y+13*px),a,font=f,fill=255,anchor='ls'); 
        if b2: d.text((X,y+19.5*px),b2,font=f,fill=255,anchor='ls')
        yb=y+(23.5 if b2 else 17)*px; d.line([(X,yb),(x+W-12*px,yb)],fill=255,width=2); d.text((X,yb+4.6*px),c if n!='l07' else 'Post Seven, Siding F',font=F('r',int(3.4*px)),fill=255,anchor='ls'); d.text((x+W-12*px,yb+4.6*px),d_,font=F('r',int(3.4*px)),fill=255,anchor='rs')
        emblem(d,n,x+W-20*px,y+(11.5 if b2 else 9.6)*px,(6.4 if b2 else 5.2)*px); s.put(im,{'l03':(.10,.16,.10),'l04':(.09,.13,.24),'l05':(.30,.08,.07),'l07':(.06,.06,.06),'l22':(.05,.12,.19)}[n],.92,.2,seed)
        cols=int((W-26*px)/(2.2*px)); typed(s,(X,yb+14*px,W-27*px,0),[date],px,mm=2.1,seed=seed); ye=typed(s,(X,yb+30*px,W-27*px,0),T,px,mm=2.1,lead=5.6,seed=seed+1,gap=1.7)
        ex=['With kind regards,'] if n not in('l07','l22') else (['By order.'] if n=='l07' else ['The Cantonal Bank']); typed(s,(X+W*.40,ye+4*px,W,0),ex,px,mm=2.1,seed=seed+2); sq=np.zeros((s.h,s.w),np.float32); signature(sq,X+W*.42,ye+20*px,px,seed); s.ink(sq,(.03,.05,.20),k=.95)
        if n=='l07': mark(s,x+W*.30,y+H*.80,'SECRET',px,(.52,.05,.04),-11,seed)
        if n=='l22': mark(s,x+W*.33,y+H*.83,'PERSONAL',px,(.10,.10,.34),7,seed)
        if n=='l03': mark(s,x+W*.30,y+H*.84,'PAID IN FULL',px,(.08,.24,.42),-6,seed)
        folds=[('h',.345),('h',.67)]
    else:
        o=WRITER[who]; lead=9. if ruled!='square' else 8.; lead=max(lead,o['h']*3.6) if ruled!='rule' else 9.
        top=33-1.2 if ruled=='rule' else 30
        if n=='l18' or n=='l19': top=24
        if n=='l16': top=24-1.2+9
        if n=='l12': top=26
        if date: hh=o['h']*px*.95; hand(s._ink,date,x+W-9*px-wide(date,hh,o)*1.06,y+(14 if ruled!='rule' else 14)*px,px,who,seed+9,o['h']*.95)
        ye=write(s,b,px,T,who,seed,top,lead,right=8 if ruled!='rule' else 8)
        if name: hh=o['h']*px*1.12; ww=wide(name,hh,o); hand(s._ink,name,x+max(W-13*px-ww*1.05,10*px),ye+lead*.75*px,px,who,seed+3,o['h']*1.12,rise=.03)
        if n=='l06' or n=='l24': tear(s,b,x+W*.36,y+top*px+lead*px*3,px*4,seed)
        dryink(s,who,b,seed)
        if n=='l15': clockface(s,x+W*.22,y+H*.80,11*px)
        if n=='l16': frog(s,x+W*.50,y+H*.80,px)
        if n=='l17': stain(s,x+W*.70,y+H*.80,17*px,seed,(.55,.33,.10)); stain(s,x+W*.18,y+H*.62,5*px,seed+2,(.55,.33,.10))
        if n=='l23': stain(s,x+W*.30,y+H*.82,9*px,seed,(.50,.36,.20))
        if n=='l11': board(s,x+W*.10,y+H*.60,W*.42)
        folds=[('h',.5)]+([('v',.5)] if n not in('l18','l19','l12') else [])
        if n=='l12': folds=[('h',.33),('h',.66)]
    crease(s,b,folds,seed); shade(s,b,.05,seed)
def signature(a,x,y,px,seed):
    """nobody can read it"""
    import cv2; g=np.random.default_rng(seed*7+3); n=int(g.integers(7,11)); P=[(0,0)]
    for i in range(n): P.append((P[-1][0]+g.uniform(1.4,3.6),g.uniform(-2.6,4.4) if i%2 else g.uniform(-1.,2.)))
    P+=[(P[-1][0]+8,g.uniform(-1,1.6)),(P[-1][0]-6,-2.6),(P[-1][0]+15,-1.8)]; q=curve(np.array(P),220)
    for i in range(len(q)-1): cv2.line(a,(int((x+q[i,0]*px)*16),int((y-q[i,1]*px)*16)),(int((x+q[i+1,0]*px)*16),int((y-q[i+1,1]*px)*16)),1.,max(int(px*(.28+.18*math.sin(i*.09))),1),cv2.LINE_AA,4)
def mark(s,cx,cy,txt,px,col,turn,seed):
    """a rubber stamp"""
    from PIL import Image,ImageDraw; f=F('sb',int(5.6*px)); im=Image.new('L',(int(len(txt)*7*px+20*px),int(20*px)),0); d=ImageDraw.Draw(im); w=d.textlength(txt,font=f); c=(im.width/2,im.height/2); d.text(c,txt,font=f,fill=255,anchor='mm'); d.rounded_rectangle([c[0]-w/2-3*px,c[1]-5.6*px,c[0]+w/2+3*px,c[1]+5.6*px],1.4*px,outline=255,width=max(int(.7*px),1)); im=im.rotate(turn,resample=Image.BICUBIC); a=np.asarray(im,np.float32)/255; n=noise(a.shape,(a.shape[0]/7,a.shape[1]/7),seed,3); s.ink(a*np.clip(1.5-n*1.5,.1,.9),col,int(cx-im.width/2),int(cy-im.height/2))
def emblem(d,n,cx,cy,r):
    if n=='l03': d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=255,width=2); [d.line([(cx,cy),(cx+r*math.cos(q),cy+r*math.sin(q))],fill=255,width=2) for q in np.arange(8)*math.pi/4]; d.ellipse([cx-r*.25,cy-r*.25,cx+r*.25,cy+r*.25],fill=255); d.ellipse([cx-r*1.15,cy-r*1.15,cx+r*1.15,cy+r*1.15],outline=255,width=2)
    elif n=='l04': d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=255,width=2); d.line([(cx,cy-r*.8),(cx,cy+r*.8)],fill=255,width=3); q=[(cx+r*(.42-.10*t)*math.sin(t*2.2),cy-r*.62+t*r*.30) for t in np.linspace(0,4.4,50)]; d.line(q,fill=255,width=3); d.ellipse([cx-r*.10,cy-r*.95,cx+r*.10,cy-r*.75],fill=255); d.ellipse([q[0][0]-3,q[0][1]-3,q[0][0]+4,q[0][1]+3],fill=255)
    elif n=='l05': d.rounded_rectangle([cx-r,cy-r,cx+r,cy+r],r*.25,outline=255,width=2); d.line([(cx-r*.8,cy+r*.1),(cx-r*.3,cy+r*.1),(cx-r*.12,cy-r*.65),(cx+r*.12,cy+r*.6),(cx+r*.3,cy+r*.1),(cx+r*.8,cy+r*.1)],fill=255,width=3)
    elif n=='l07': d.polygon([(cx-r*1.2,cy+r*.8),(cx-r*.2,cy-r*.9),(cx+.2*r,cy-r*.2),(cx+r*.5,cy-r*.55),(cx+r*1.2,cy+r*.8)],fill=255); d.line([(cx-r*1.3,cy+r*1.05),(cx+r*1.3,cy+r*1.05)],fill=255,width=3)
    else: d.polygon([(cx-r*1.2,cy-r*.35),(cx,cy-r),(cx+r*1.2,cy-r*.35)],fill=255); [d.rectangle([cx+q*r-r*.12,cy-r*.25,cx+q*r+r*.12,cy+r*.65],fill=255) for q in(-.85,-.28,.28,.85)]; d.rectangle([cx-r*1.2,cy+r*.72,cx+r*1.2,cy+r*.92],fill=255)
def tear(s,b,cx,cy,r,seed):
    """where a drop fell on the ink"""
    import cv2; x0,y0,x1,y1=int(cx-r*2),int(cy-r*2),int(cx+r*2),int(cy+r*2); a=s._ink[y0:y1,x0:x1]; X,Y=np.meshgrid(np.arange(x1-x0),np.arange(y1-y0)); q=np.hypot(X-2*r,Y-2*r)/r; m=np.clip((1.05-q)*4,0,1); a[:]=a*(1-m)+cv2.GaussianBlur(a,(0,0),r*.22)*m*1.0+np.exp(-((q-1)/.05)**2)*.06
def stain(s,cx,cy,r,seed,col):
    x0,y0=int(cx-r*1.4),int(cy-r*1.4); n=int(r*2.8); X,Y=np.meshgrid(np.linspace(-1.4,1.4,n),np.linspace(-1.4,1.4,n)); q=np.hypot(X,Y)+(noise((n,n),(4,4),seed,3)-.5)*.55; m=np.clip((1-q)*9,0,1)*.16+np.exp(-((q-.97)/.035)**2)*.22; a=s.a[y0:y0+n,x0:x0+n]; m=m[:a.shape[0],:a.shape[1],None]; a[:]=a*(1-m)+np.array(col)*m
def clockface(s,cx,cy,r):
    im,d=s.layer(); d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=230,width=2); [d.line([(cx+r*.86*math.sin(q),cy-r*.86*math.cos(q)),(cx+r*.96*math.sin(q),cy-r*.96*math.cos(q))],fill=230,width=2) for q in np.arange(12)*math.pi/6]; d.line([(cx,cy),(cx+r*.5*math.sin(5.23),cy-r*.5*math.cos(5.23))],fill=230,width=3); d.line([(cx,cy),(cx+r*.8*math.sin(.42),cy-r*.8*math.cos(.42))],fill=230,width=2); d.arc([cx-r*1.2,cy-r*1.2,cx+r*1.2,cy+r*1.2],-90,-64,fill=230,width=2); s.put(im,(.05,.04,.03),.85,.2,3)
def frog(s,cx,cy,px):
    import cv2; g=np.random.default_rng(5); a=np.zeros((s.h,s.w),np.float32); q=lambda P,w=.9:[cv2.line(a,(int(p[0]),int(p[1])),(int(r_[0]),int(r_[1])),.9,max(int(w*px*.5),1),cv2.LINE_AA) for p,r_ in(lambda c:zip(c[:-1],c[1:]))(np.array([cx,cy])+curve(np.array(P)*px,40)*[1,-1])]
    q([(-12,-6),(-14,0),(-10,6),(-3,8),(4,8),(11,6),(14,0),(12,-6),(0,-8),(-12,-6)]); q([(-9,7),(-10,11),(-6,13),(-3,11),(-3,8)]); q([(3,8),(4,12),(8,13),(10,10),(9,7)]); q([(-7,10),(-6,10.6),(-6.4,9.8)],1.6); q([(6,10),(7,10.6),(6.6,9.8)],1.6); q([(-8,1),(-3,-2),(3,-2),(8,1)]); q([(-12,-5),(-18,-9),(-13,-11),(-20,-12)]); q([(12,-5),(18,-9),(13,-11),(20,-12)]); im=a; s.ink(cv2.GaussianBlur(im,(0,0),.6)*(.6+.5*g.random(im.shape)),(.13,.36,.14),k=.95)
def board(s,x,y,w):
    """the position on the board: where the knight took the pawn"""
    im,d=s.layer(); c=w/8; [d.rectangle([x+i*c,y+j*c,x+i*c+c,y+j*c+c],fill=95) for i in range(8) for j in range(8) if (i+j)%2]; d.rectangle([x,y,x+w,y+w],outline=235,width=2); f=F('rb',int(c*.8)); [d.text((x+(i+.5)*c,y+(7-j+.5)*c),t,font=f,fill=255,anchor='mm') for t,i,j in(('N',4,4),('K',4,7),('K',6,0),('R',0,0),('R',4,0),('P',5,6),('P',6,6),('Q',7,4),('P',5,1),('P',6,1),('P',7,1),('B',2,3),('P',0,6),('R',0,7))]; s.put(im,(.06,.05,.05),.8,.3,3)
def crayon(a,P,w,seed,k=.9):
    """a coloured pencil in the hand of a child: a along points in pixels"""
    import cv2; g=np.random.default_rng(seed); q=curve(np.array(P,float),max(len(P)*14,24)) if len(P)>2 else np.array(P,float)[0]+(np.array(P,float)[-1]-np.array(P,float)[0])*np.linspace(0,1,24)[:,None]; q=q+np.stack([np.convolve(g.normal(0,1.5,len(q)),np.ones(5)/5,'same')]*2,1)[:, ::1]*[1,-1]
    m=np.zeros_like(a); [cv2.line(m,(int(p[0]*8),int(p[1]*8)),(int(r_[0]*8),int(r_[1]*8)),1.,w,cv2.LINE_AA,3) for p,r_ in zip(q[:-1],q[1:])]; y0,y1=int(max(q[:,1].min()-w,0)),int(q[:,1].max()+w+1); x0,x1=int(max(q[:,0].min()-w,0)),int(q[:,0].max()+w+1); n=g.random((y1-y0,x1-x0)).astype(np.float32); n=cv2.GaussianBlur(n,(0,0),.8); sub=a[y0:y1,x0:x1]; n=n[:sub.shape[0],:sub.shape[1]]; sub[:]=np.maximum(sub,m[y0:y1,x0:x1]*np.clip((n-.40)*5+.45,0,1)*k)
def rub(a,box,seed,ang=60,gap=7,w=4,k=.75):
    """a field filled with strokes, a little over its edge"""
    x,y,W,H=box; g=np.random.default_rng(seed); t=math.tan(math.radians(90-ang)); q=x-H*t
    while q<x+W:
        x0=max(q,x)+g.normal(0,2.5); y0=y+H-(max(q,x)-q)/t if t else y+H; xe=q+H*t; x1=min(xe,x+W)+g.normal(0,2.5); y1=y+(xe-min(xe,x+W))/t if t else y
        crayon(a,[(x0,min(y0,y+H)+g.normal(0,2)),(x1,max(y1,y)+g.normal(0,2))],w,int(g.integers(1<<30)),k*g.uniform(.7,1.)); q+=gap*g.uniform(.7,1.35)
def drawing(s,T):
    """what Lena drew for her father: engine and three wagons, the third one on paper that was glued on"""
    x,y,w,h=4,4,1356,1000; px=1356/300.; cut=930; s.paper((x,y,cut,h),(.91,.90,.86),61,.30,.5); s.paper((x+cut-26,y+38,w-cut+26,h-60),(.87,.84,.74),67,.30,.4); s.a[y:y+38,x+cut:x+w]=(.80,.77,.70); s.a[y+h-22:y+h,x+cut:x+w]=(.80,.77,.70)
    g=np.random.default_rng(3); rows(s,(x+cut-26,y+38,w-cut+26,h-60),px,'square',g); import cv2                       # the piece from an exercise book
    n=noise((h-60,60),(9,2),5,3); a=s.a[y+38:y+h-22,x+cut-40:x+cut+20]; a[:]*=1-(.10*np.exp(-((np.arange(60)-14)/3.)**2)[None,:,None]); a[:]=a*(1-.20*np.clip((n-.35)*3,0,1)[...,None])+np.array((.62,.50,.28))*.20*np.clip((n-.35)*3,0,1)[...,None]
    LAY={k:np.zeros((s.h,s.w),np.float32) for k in('red','black','blue','green','yellow','brown','grey')}; C=dict(red=(.66,.06,.05),black=(.08,.08,.09),blue=(.13,.33,.62),green=(.16,.44,.16),yellow=(.90,.70,.08),brown=(.38,.21,.10),grey=(.45,.46,.50)); c=lambda k,P,w=5,q=.9:crayon(LAY[k],P,w,int(g.integers(1<<30)),q); r=lambda k,b,ang=60,gap=7,w=4,q=.75:rub(LAY[k],b,int(g.integers(1<<30)),ang,gap,w,q)
    base=y+520; c('black',[(x+20,base+34),(x+300,base+30),(x+640,base+37),(x+cut-40,base+33)],5); c('black',[(x+cut-10,base+30),(x+cut+200,base+37),(x+w-14,base+31)],5); [c('brown',[(x+i,base+38),(x+i+g.normal(0,3),base+56)],7) for i in np.arange(30,1340,34)]
    def body(bx,bw,bh,col,wins,by=None):
        by=base-22; r(col,(bx,by-bh,bw,bh),62,8,6,.85); c(col,[(bx,by),(bx+2,by-bh),(bx+bw,by-bh+4),(bx+bw-2,by),(bx,by+1)][0:1]+[(bx+1,by-bh)],7); c(col,[(bx,by-bh),(bx+bw,by-bh+3)],7); c(col,[(bx+bw,by-bh+3),(bx+bw-2,by)],7); c(col,[(bx+bw,by),(bx,by+2)],7)
        for i in range(wins): q=bx+bw*(i+.5)/wins-15; LAY[col][int(by-bh*.78):int(by-bh*.40),int(q):int(q+32)]*=.12; c('black',[(q,by-bh*.78),(q+32,by-bh*.79)],3); c('black',[(q+32,by-bh*.79),(q+31,by-bh*.40)],3); c('black',[(q+31,by-bh*.40),(q,by-bh*.41)],3); c('black',[(q,by-bh*.41),(q,by-bh*.78)],3)
        for q in((.16,.30,.70,.84) if bw>200 else (.2,.8)):
            t=np.linspace(0,6.6,14); rr=17+g.normal(0,1.2); c('black',[(bx+bw*q+rr*math.cos(v)+g.normal(0,.7),base+10+rr*math.sin(v)+g.normal(0,.7)) for v in t],5)
    body(x+52,268,118,'red',4); body(x+356,236,104,'red',4); body(x+632,236,104,'green',4); body(x+cut+22,250,106,'blue',2)
    for a_,b_ in((x+322,x+354),(x+594,x+630),(x+870,x+950)): c('black',[(a_,base-26),(b_,base-25)],5)
    im,d=s.layer(); [c('black',P,4) for P in([(x+120,base-142),(x+150,base-176),(x+180,base-142)],[(x+116,base-177),(x+186,base-178)],[(x+30,base-184),(x+320,base-179)],[(x+320,base-179),(x+620,base-184),(x+cut-34,base-180)],[(x+cut-6,base-184),(x+w-30,base-178)])]
    for i,ch in enumerate('614'): hand(LAY['yellow'],ch,x+150+i*34,base-34,px,'child7',5+i,5.4,1.)
    hand(LAY['yellow'],'MAIL',x+cut+76,base-34,px,'child7',8,5.6,1.)
    # father looks out of the window, a circle and two lines; the sun; the mountains; a flower; smoke is not there: it is an electric engine
    t=np.linspace(0,6.5,12); c('brown',[(x+82+13*math.cos(v),base-96+14*math.sin(v)) for v in t],4); c('black',[(x+70,base-108),(x+82,base-120),(x+95,base-108)],6); c('brown',[(x+66,base-84),(x+38,base-104)],5); [c('brown',[(x+38,base-104),(x+38+q,base-117)],3) for q in(-8,0,8)]
    c('grey',[(x+10,y+260),(x+150,y+84),(x+250,y+200),(x+400,y+52),(x+560,y+230),(x+700,y+120),(x+cut-40,y+250)],5) if False else None
    for P in([(x+14,y+255),(x+150,y+92)],[(x+150,y+92),(x+262,y+230)],[(x+225,y+190),(x+390,y+58)],[(x+390,y+58),(x+590,y+262)],[(x+520,y+196),(x+660,y+112)],[(x+660,y+112),(x+cut-50,y+262)]): c('grey',P,6)
    for a_,b_ in((150,92),(390,58),(660,112)): c('blue',[(x+a_-34,y+b_+44),(x+a_-15,y+b_+30),(x+a_,y+b_+46),(x+a_+16,y+b_+30),(x+a_+36,y+b_+48)],4)
    t=np.linspace(0,6.6,16); c('yellow',[(x+w-120+40*math.cos(v),y+130+40*math.sin(v)) for v in t],6); r('yellow',(x+w-148,y+104,56,54),45,7,5,.8); [c('yellow',[(x+w-120+52*math.cos(v),y+130+52*math.sin(v)),(x+w-120+82*math.cos(v),y+130+82*math.sin(v))],5) for v in np.arange(0,6.2,.7)]
    for i in range(46): q=x+20+i*29+g.normal(0,6); c('green',[(q,base+92),(q+g.normal(0,5),base+66)],4)
    for q in(230,560,1010,1240): c('green',[(x+q,base+92),(x+q+2,base+50)],4); [c('red' if q%4 else 'yellow',[(x+q+2,base+48),(x+q+2+11*math.cos(v),base+46+11*math.sin(v))],6) for v in np.arange(0,6.2,1.05)]
    for k in LAY: s.ink(LAY[k],C[k],k=.92)
    pen(s); o=WRITER['child7']; yy=y+696
    for i,t in enumerate(T):
        for l in split(t,cut-90,lambda q:wide(q,o['h']*px,o)*1.05): hand(s._ink,l,x+40,yy,px,'child7',yy,rise=g.normal(0,.008)); yy+=50
    hand(s._ink,'Lena',x+cut+120,y+870,px,'child7',77,6.); LAY2=np.zeros_like(s._ink); q=np.linspace(0,math.pi*2,30); s.ink(s._ink,(.10,.13,.30),k=.95)
    heart=[(x+cut+330+16*math.sin(v)**3*1.6,y+850-(13*math.cos(v)-5*math.cos(2*v)-2*math.cos(3*v)-math.cos(4*v))*1.6) for v in q]; L2=np.zeros((s.h,s.w),np.float32); crayon(L2,heart,5,9); s.ink(L2,C['red'],k=.9)
    crease(s,(x,y,w,h),[('h',.5),('v',.42)],9,.12); shade(s,(x,y,w,h),.05,4)
def notes_sheet(s):
    """the march Six One Four, the part of the tuba, copied by hand"""
    _,x0,y0=cell('l21b'); px=674/148.; b=(x0+4,y0+4,674,int(210*px)); s.paper(b,(.90,.87,.77),81,.36,.6); im,d=s.layer(); x,y,w,h=b; g=np.random.default_rng(4); sp=1.75*px; import cv2; a=np.zeros((s.h,s.w),np.float32); pen(s)
    hand(s._ink,'Six One Four',x+36*px,y+17*px,px,'music',3,4.2); hand(s._ink,'March for the opening of the dam',x+34*px,y+25*px,px,'music',5,2.0); hand(s._ink,'Tuba',x+10*px,y+25*px,px,'music',6,2.6)
    for r_ in range(9):
        yy=y+(36+r_*18.4)*px; [d.line([(x+9*px,yy+i*sp),(x+w-9*px,yy+i*sp)],fill=215,width=1) for i in range(5)]; c=np.array([(1.5,-1.3),(3.2,-.9),(4.2,-1.9),(3.6,-3.4),(1.9,-3.9),(1.2,-2.6),(1.9,-2.1)])*[sp,sp]*.95+[x+9*px,yy+4.6*sp]; c=np.array([(.6,1.1),(1.0,.7),(1.8,.4),(2.5,.9),(2.6,1.9),(2.0,3.0),(.7,3.9)])*sp+[x+9*px,yy]; Q=curve(c,40); [cv2.line(a,tuple(int(v) for v in p),tuple(int(v) for v in q_),1.,2,cv2.LINE_AA) for p,q_ in zip(Q[:-1],Q[1:])]; [cv2.circle(a,(int(x+9*px+3.2*sp),int(yy+sp*v)),2,1.,-1,cv2.LINE_AA) for v in(.55,1.45)]; cv2.circle(a,(int(x+9*px+.8*sp),int(yy+1.05*sp)),3,1.,-1,cv2.LINE_AA)
        if r_ in(4,5):                                                                   # the tunnel
            for bar in range(5): d.line([(x+(9+26*bar+(0 if bar else 8)*0+26)*px,yy),(x+(35+26*bar)*px,yy+4*sp)],fill=225,width=1); cx,cy=x+(24+26*bar)*px,yy+2.5*sp; cv2.ellipse(a,(int(cx),int(cy)),(int(sp*.78),int(sp*.48)),-12,0,360,1.,2,cv2.LINE_AA)
            c=curve(np.array([(x+(22)*px,yy+5.2*sp),(x+w*.5,yy+6.6*sp),(x+w-11*px,yy+5.3*sp)]),40); [cv2.line(a,tuple(int(v) for v in p),tuple(int(v) for v in q_),1.,1,cv2.LINE_AA) for p,q_ in zip(c[:-1],c[1:])]
            hand(s._ink,'the tunnel. do not breathe!' if r_==4 else 'still the tunnel',x+44*px,yy-.8*sp,px,'music',8+r_,2.1); continue
        X=x+19*px; bar=0
        while X<x+w-13*px:
            for beat in range(2):
                p=int(g.choice([0,1,2,3,4,5,6])); cy=yy+(4-p*.5+(-.0))*sp; up=p<4; cv2.ellipse(a,(int(X),int(cy)),(int(sp*.62),int(sp*.44)),-20,0,360,1.,-1,cv2.LINE_AA); sx=X+(sp*.55 if up else -sp*.55); e=cy-(3.2*sp if up else -3.2*sp); cv2.line(a,(int(sx),int(cy)),(int(sx),int(e)),1.,1,cv2.LINE_AA)
                if g.random()<.45: q2=X+4.2*px; p2=int(np.clip(p+g.integers(-2,3),0,6)); c2=yy+(4-p2*.5)*sp; cv2.ellipse(a,(int(q2),int(c2)),(int(sp*.62),int(sp*.44)),-20,0,360,1.,-1,cv2.LINE_AA); s2=q2+(sp*.55 if up else -sp*.55); cv2.line(a,(int(s2),int(c2)),(int(s2),int(e)),1.,1,cv2.LINE_AA); cv2.line(a,(int(sx),int(e)),(int(s2),int(e)),1.,3,cv2.LINE_AA)
                X+=8.6*px
            d.line([(X-3.4*px,yy),(X-3.4*px,yy+4*sp)],fill=225,width=1); X+=1.5*px
        d.line([(x+w-9*px,yy),(x+w-9*px,yy+4*sp)],fill=225,width=1)
    s.put(im,(.12,.11,.11),.7); s.ink(np.maximum(a,s._ink),WRITER['music']['ink'],k=.93); crease(s,b,[('h',.5),('v',.5)],5); shade(s,b,.05,7)
def shopping(s):
    """the front of the letter of Walter: a list from this week"""
    _,x0,y0=cell('l12b'); mm=(105,176); px=min(674/105,1016/176); b=(x0+4,y0+4,int(105*px),int(176*px)); s.paper(b,(.91,.905,.88),91,.05,.1); rows(s,b,px,'square',None); pen(s); x,y=b[:2]
    for i,t in enumerate(['Bread','Milk, two','Cheese, the old one','Coffee','Matches','Lamp oil','Cat food','A stamp']): hand(s._ink,t,x+14*px,y+(20+i*14)*px,px,'old',30+i,3.4)
    dryink(s,'old',b,3); crease(s,b,[('h',.34),('h',.67)],3,.08); shade(s,b,.04,2)
def banknote(s,b,seed,val='100',worn=.3,col=(.13,.26,.40)):
    """one hundred francs of a bank that does not exist: guilloches, a mountain, the engine; no head of anybody"""
    x,y,w,h=b; import cv2; s.paper(b,(.88,.86,.78),seed,.16,.2); X,Y=np.meshgrid(np.linspace(0,1,w),np.linspace(0,1,h)); asp=w/h; m=np.zeros((h,w),np.float32); n=noise((h,w),(6,12),seed,4)
    under=.5+.5*np.sin((X*asp*26+np.sin(Y*19)*.9+np.sin(X*17)*1.2)*3.); s.ink(np.clip(under-.45,0,1)*.42*((X>.03)&(X<.97)&(Y>.06)&(Y<.94)),(.62,.50,.28),x,y); 
    for k in range(7): yy=.5+.40*np.sin(X*9.4+k*.45)*np.sin(X*3.14)**.5; m=np.maximum(m,np.exp(-((Y-yy)*h/1.0)**2)*.55)
    for cx,cy,r in((.84,.40,.27),(.13,.62,.20)):
        q=np.hypot((X-cx)*asp,Y-cy); an=np.arctan2(Y-cy,(X-cx)*asp); 
        for j in range(5): rr=r*(.98-.11*j)*(1+.07*np.sin(an*(12+j*3)+j)); m=np.maximum(m,np.exp(-((q-rr)*h/.9)**2)*.9)
    ed=np.minimum(np.minimum(X*w,(1-X)*w),np.minimum(Y*h,(1-Y)*h)); m=np.maximum(m,((np.abs(ed-h*.045)<1.2)|(np.abs(ed-h*.075)<.8)).astype(np.float32)); m=np.maximum(m,(((ed>h*.045)&(ed<h*.075))&(np.sin((X*asp+Y)*h*.5)>0))*.6)
    r=.66-.42*np.exp(-((X-.42)/.10)**2)-.24*np.exp(-((X-.60)/.08)**2)-.14*np.exp(-((X-.27)/.06)**2)+(n-.5)*.10; inside=(X>.24)&(X<.70)&(Y>.20)&(Y<.80); tone=np.where(Y>r,.35+.5*(n>.5)*((X-.42)>0)+.25,.0); sn=(Y>r)&(Y<r+.10+.05*np.sin(X*90)); tone=np.where(sn,.10,tone); tone=np.where((Y>.70)&inside,.7,tone); lines=np.abs(((Y*h+X*w*.35)/3.2)%1*2-1); m=np.where(inside,np.maximum(m*.0,np.clip((tone-lines*.85)*4,0,1)*.9),m)
    s.ink(m,col,x,y,.9); im,d=s.layer(); q=lambda t,u,v,c,k='rb',al='mm':d.text((x+w*u,y+h*v),t,font=F(k,max(int(h*c),6)),fill=255,anchor=al); q(val,.84,.40,.27); q(val,.13,.62,.17); q('CANTONAL BANK',.46,.135,.095); q('ONE HUNDRED FRANCS',.46,.87,.085); q('B 074614',.80,.80,.075,'sb'); q('B 074614',.14,.27,.075,'sb'); s.put(im,(.10,.16,.27),.95)
def cash(s):
    """three hundred francs of Heinrich, saved in the camp: lying over each other on a sheet; the models cut them out"""
    _,x0,y0=cell('notes')
    for i in range(3): b=(x0+4,y0+4+i*300,560,290); banknote(s,b,120+i,col=(.13,.26,.40)); crease(s,b,[('v',.5),('h',.5)],i+3,.13); reg('note%d'%(i+1),'letters_5',b,(.170,.088))
for i in range(3): reg('note%d'%(i+1),'letters_5',(cell('notes')[1]+4,cell('notes')[2]+4+i*300,560,290),(.170,.088))
def do_letters():
    L=letters(); [print('!! no hand can write',k,set(''.join(v['text']))-set(G)-{' '}) for k,v in L.items() if LET.get(k,('type',))[0]!='type' and set(''.join(v['text']))-set(G)-{' '}]; sh={}
    for i,n in enumerate(ORDER):
        k=i//6+1
        if ONLY and k not in ONLY: continue
        s=sh.setdefault(k,Sheet(N,N,(.80,.77,.70))); print(n,end=' ',flush=True)
        if n=='l01': drawing(s,L['l01']['text'])
        elif n=='l12b': shopping(s)
        elif n=='l21b': notes_sheet(s)
        elif n=='notes': cash(s)
        elif n=='l01b': pass
        elif n.startswith('blank'): b=(cell(n)[1]+4,cell(n)[2]+4,674,956); s.paper(b,(.90,.87,.78) if n=='blank' else (.80,.73,.58),300+i,.34,.5); crease(s,b,[('h',.5)] if n=='blank' else [('h',.345),('h',.67)],8); shade(s,b,.05,3)
        else: letter(s,n,L[n]['text'],40+i*11)
    [s.save('letters_%d'%k) for k,s in sh.items()]; print()
# ---- envelopes
KIND={'l03':'brown','l04':'brown','l05':'white','l07':'brown','l22':'white','l08':'blue','l13':'big','l21':'big','l14':'air','l17':'air'}
SIZE=dict(mail=(162,114),brown=(220,110),white=(220,110),blue=(229,162),big=(229,162),air=(176,125))
WHO={'l01':'child7','l03':'type','l04':'type','l05':'type','l07':'type','l22':'type'}
def place_envelopes():
    for i in range(1,25):
        n='l%02d'%i; k='mail' if n not in KIND else KIND[n]; m=SIZE[k] if n!='l12' else (105,60); z=min(674/m[0],504/m[1]); j=(i-1)%12; reg('e%02d'%i,'envelopes_%d'%((i-1)//12+1),((j%3)*683+4,(j//3)*512+4,int(m[0]*z),int(m[1]*z)),(m[0]/1000,m[1]/1000))
place_envelopes()
def envelope(s,i,L):
    n='l%02d'%i; T=L[n]; kind=KIND.get(n,'mail'); j=(i-1)%12; w_,h_=R['e%02d'%i][2]; px=min(674/(w_*1000),504/(h_*1000)); b=((j%3)*683+4,(j//3)*512+4,int(w_*1000*px),int(h_*1000*px)); x,y,w,h=b; g=np.random.default_rng(500+i); who=WHO.get(n) or LET[n][0]
    col={'mail':[(.90,.87,.78),(.92,.90,.85),(.86,.85,.74),(.80,.84,.86),(.90,.84,.78)][i%5],'brown':(.66,.53,.36),'white':(.90,.89,.85),'blue':(.55,.66,.74),'big':(.72,.60,.42),'air':(.90,.90,.88)}[kind]
    if n=='l12': col=LET['l12'][2]
    s.paper(b,col,700+i*7,.42,.8); pen(s); to=T['to'].split(' (')[0]; fr=T['from']; fr=fr[0].lower()+fr[1:] if fr.split()[0] in('His','Her','A','The','Passenger') else fr
    f=noise((h,w),(h/2.2,w/2.2),i,1); s.a[y:y+h,x:x+w]*=(1+(f[...,None]-.5)*(.10 if kind in('brown','big') else .03))
    if n=='l12': rows(s,b,px,'square',g); hand(s._ink,'Ernst',x+w*.30,y+h*.62,px,'old',4,5.); dryink(s,'old',b,2); shade(s,b,.05,2); return
    if kind=='air':                                                                      # red and blue around the edge
        X,Y=np.meshgrid(np.arange(w),np.arange(h)); e=np.minimum(np.minimum(X,w-1-X),np.minimum(Y,h-1-Y)); q=((X+Y)/(7*px))%2; m=(e<3.6*px)*1.; s.ink(m*(q<.75)*.85,(.60,.13,.11),x,y); s.ink(m*((q>1)&(q<1.75))*.85,(.12,.20,.42),x,y)
    lines=[t.strip() for t in to.split(',')]; lines=[' '.join(lines[:2])] if 0 else lines
    if n=='l13': lines=['The Football Club of the Dam','Mr Ferri or Mr Demir']
    if n=='l18': lines=['The girl with the','yellow umbrella','Platform, Lake Station']
    if n=='l04': lines=['Josef Imhof','at the farm','above the village']
    lines+=['Night Train'] if n in('l02',) and 0 else []
    if who=='type':
        X=x+w*.42; typed(s,(X,y+h*.50,w,0),['Personal'] if n=='l22' else ['Mr'] if n in('l03','l04') else ['To'],px,mm=2.6,seed=i); q=y+h*.50+5.6*px
        for t in lines:
            if n=='l22' and t=='Personal': continue
            q=typed(s,(X,q,w,0),[t],px,mm=2.6,lead=5.4,seed=i+3,gap=1.)
        im,d=s.layer(); a,b2,c,_=HEAD[n]; d.text((x+9*px,y+13*px),a,font=F('rb' if n!='l07' else 'sb',int(4.2*px)),fill=255,anchor='ls'); d.text((x+9*px,y+18*px),b2 or c,font=F('r' if not b2 else 'rb',int((4.2 if b2 else 3.4)*px)),fill=255,anchor='ls'); s.put(im,{'l03':(.08,.13,.08),'l04':(.07,.10,.20),'l05':(.34,.08,.07),'l07':(.05,.05,.05),'l22':(.05,.12,.19)}[n],.9,.25,i)
        if n in('l07',): mark(s,x+w*.22,y+h*.72,'SECRET',px,(.50,.05,.04),-8,i)
        if n=='l22': mark(s,x+w*.20,y+h*.76,'BY MESSENGER',px,(.40,.06,.05),5,i)
    else:
        o=WRITER[who]; hh=(o['h']*1.18+.2)*(1.15 if kind in('big','blue') else 1.); W=max(wide(t,hh*px,o) for t in lines); X=x+w*.94-max(W*1.04,w*.46); X=max(X,x+w*.12); hh=min(hh,hh*(x+w*.95-X)/max(W*1.04,1)); q=y+h*(.58 if len(lines)<4 else .50)
        for t in lines: hand(s._ink,t,X+g.normal(0,1.)*px,q,px,who,i*9+int(q),hh,rise=g.normal(.0,.006)*o['wild']); q+=(hh*3.4)*px
        t=split(fr.replace(' years old',' years old'),w*.42,lambda q:wide(q,o['h']*.86*px,o)); [hand(s._ink,('From ' if k==0 else '')+v,x+7*px,y+(11+k*(o['h']*2.9))*px,px,who,i+k,o['h']*.84,.95) for k,v in enumerate(t)]
        dryink(s,who,b,i)
    sw,sh=(26*px,31*px); k=[0,1,2,3,4,5][(i*5+i//6)%6]; sx,sy=x+w-sw-6*px,y+5.5*px; stamp(s,sx,sy,sw,sh,k,i,float(g.normal(0,1.8 if who not in('child7','child11','child9') else 5)))
    if kind in('big','air','blue'): stamp(s,sx-sw-2*px,sy+g.uniform(-.6,.6)*px,sw,sh,(k+2)%6,i+1,float(g.normal(0,2.)))
    postmark(s,sx-(1. if kind=='mail' else -9.)*px+g.uniform(-3,3)*px-(6*px if kind!='mail' else 0),sy+(17+g.uniform(-3,3))*px,13*px,i,'14.2.74',waves=kind in('mail','brown','white'))
    if i in(3,9,15,20): mark(s,x+w*.24,y+h*.86,{3:'RAILWAY MAIL',9:'NIGHT TRAIN',15:'NIGHT TRAIN',20:'LIVE BEES'}[i],px*.9,(.28,.06,.22) if i!=20 else (.52,.06,.04),-5,i)
    crease(s,b,[('v',g.uniform(.3,.7))] if i%4==0 else [],i,.04); shade(s,b,.06,i)
    e=np.minimum(np.minimum(*np.meshgrid(np.minimum(np.arange(w),np.arange(w)[::-1]),np.minimum(np.arange(h),np.arange(h)[::-1]))),99); a=s.a[y:y+h,x:x+w]; nn=noise((h,w),(h/20,w/20),i+4,3); a*=1-(np.exp(-e/3.)*np.clip(nn*2-.6,0,1)*.22)[...,None]
def do_envelopes():
    L=letters()
    for k in(1,2):
        if ONLY and k not in ONLY: continue
        s=Sheet(N,N,(.70,.62,.50)); [envelope(s,i,L) for i in range(k*12-11,k*12+1)]; s.save('envelopes_%d'%k)
# ---- certificate, contract, sign, bands, labels
BANDS=dict(bell=4429,deed=4452,barn=4486,loose=4417,house=4471,book=4463)                # all of them stand in the pay list (4417 to 4512)
for i,k in enumerate(BANDS): reg('band_'+k,'docs',(940,930+i*132,1100,124),(.264,.030))
reg('bell','docs',(4,4,760,1014),(.300,.400)); reg('deed','docs',(780,4,628,888),(.210,.297)); reg('deed2','docs',(1416,4,628,888),(.210,.297)); reg('sign','docs',(4,1040,900,643),(.420,.300)); reg('bellnote','docs',(4,1700,520,270),(.170,.088)); reg('plate_tel','docs',(540,1700,380,270),(.210,.149)); reg('plate_sig','docs',(940,1730,300,240),(.150,.120)); reg('motor','docs',(1260,1730,420,150),(.140,.050)); reg('tape','docs',(1260,1890,420,80),(.21,.04)); reg('cardboard','docs',(1700,1730,340,150),(.17,.075)); reg('pages','docs',(1700,1890,340,140),(.170,.0118))
def band(s,k,old):
    from PIL import ImageDraw
    b=(940,930+list(BANDS).index(k)*132,1100,124); x,y,w,h=b; s.paper(b,(.74,.62,.44) if old else (.80,.69,.50),900+BANDS[k],.5 if old else .3,1.4 if old else .4); im,d=s.layer(); d.rectangle([x,y+9,x+w,y+16],fill=255); d.rectangle([x,y+h-17,x+w,y+h-10],fill=255); s.put(im,(.55,.10,.08),.85,.45 if old else .2,BANDS[k])
    im,d=s.layer(); d.text((x+w*.27,y+h*.36),'CANTONAL BANK',font=F('rb',34),fill=255,anchor='mm'); d.text((x+w*.27,y+h*.66),'One hundred notes of one hundred francs',font=F('r',23),fill=255,anchor='mm'); d.text((x+w*.92,y+h*.50),'No %d'%BANDS[k],font=F('rb',31),fill=255,anchor='mm'); s.put(im,(.09,.08,.08),.93,.45 if old else .15,3)
    im,d=s.layer(); d.rounded_rectangle([x+w*.545,y+30,x+w*.83,y+h-31],5,outline=255,width=2); d.text((x+w*.6875,y+h*.5),'13 FEBRUARY 1974',font=F('sb',26),fill=255,anchor='mm'); s.put(im,(.17,.13,.42),.85,.55,BANDS[k]); a=np.zeros((s.h,s.w),np.float32); signature(a,x+w*.44,y+h*.80,3.0,BANDS[k]%7); s.ink(a,(.04,.06,.22),k=.9)
    crease(s,b,[('v',.215),('v',.875)] if old else [('v',.40)],BANDS[k],.12); shade(s,b,.06 if not old else .12,5)
def do_docs():
    from PIL import ImageDraw; s=Sheet(N,N,(.72,.66,.55)); [band(s,k,k in('barn','bell','deed')) for k in BANDS]
    b=(4,4,760,1014); x,y,w,h=b; s.paper(b,(.90,.86,.74),55,.38,.5); im,d=s.layer(); d.rectangle([x+34,y+34,x+w-34,y+h-34],outline=255,width=3); d.rectangle([x+44,y+44,x+w-44,y+h-44],outline=255,width=1)
    for cx,cy in((x+39,y+39),(x+w-39,y+39),(x+39,y+h-39),(x+w-39,y+h-39)): d.ellipse([cx-17,cy-17,cx+17,cy+17],fill=0,outline=255,width=2); d.ellipse([cx-8,cy-8,cx+8,cy+8],outline=255,width=2)
    cx=x+w/2; bell=lambda q,z,k:(d.polygon([(q-30*k,z+38*k),(q-23*k,z+26*k),(q-17*k,z-8*k),(q-10*k,z-24*k),(q+10*k,z-24*k),(q+17*k,z-8*k),(q+23*k,z+26*k),(q+30*k,z+38*k)],fill=255),d.ellipse([q-7*k,z+34*k,q+7*k,z+48*k],fill=255),d.ellipse([q-7*k,z-36*k,q+7*k,z-22*k],outline=255,width=max(int(4*k),2)),[d.line([(q-(19 if v<0 else 24)*k,z+v*k),(q+(19 if v<0 else 24)*k,z+v*k)],fill=0,width=2) for v in(-4,24)])
    bell(cx,y+122,1.25); bell(cx-105,y+134,.92); bell(cx+100,y+136,.78); d.line([(cx-170,y+74),(cx+170,y+74)],fill=255,width=5); d.text((cx,y+262),'The new bells',font=F('rb',72),fill=255,anchor='mm'); d.text((cx,y+346),'A gift of',font=F('ri',38),fill=255,anchor='mm'); d.text((cx,y+405),'Viktor Grauholz',font=F('rb',56),fill=255,anchor='mm'); d.text((cx,y+478),'Easter 1974',font=F('ri',46),fill=255,anchor='mm'); d.line([(cx-150,y+520),(cx+150,y+520)],fill=255,width=2); d.polygon([(cx-9,y+520),(cx,y+511),(cx+9,y+520),(cx,y+529)],fill=255); d.text((cx,y+h-88),'The first banknote, for luck',font=F('ri',34),fill=255,anchor='mm'); s.put(im,(.16,.10,.07),.94,.12,4); shade(s,b,.05,2)
    nb=(4,1700,520,270); banknote(s,nb,131,col=(.13,.24,.36)); shade(s,nb,.05,8)
    for k,b in((0,(780,4,628,888)),(1,(1416,4,628,888))):
        x,y,w,h=b; px=628/210.; s.paper(b,(.88,.84,.72),75+k,.40,.6); im,d=s.layer()
        if k==0:
            d.text((x+w/2,y+74),'CONTRACT',font=F('rb',54),fill=255,anchor='mm'); d.text((x+w/2,y+116),'for the sale of a house in the village',font=F('ri',27),fill=255,anchor='mm'); d.line([(x+60,y+138),(x+w-60,y+138)],fill=255,width=2); s.put(im,(.08,.07,.07),.92,.15,3); q=typed(s,(x+62,y+176,w-116,0),['House on the lake road, with the kitchen, the cellar, three rooms and the café on the ground floor.'],px,mm=2.95,lead=7.2,seed=3); q=typed(s,(x+62,q+8,w-116,0),['Bought by Viktor Grauholz, 4 March 1974.'],px*1.0,mm=3.8,lead=9.6,seed=4); q=typed(s,(x+62,q+4,w-116,0),['Paid in cash.'],px*1.0,mm=3.8,lead=9.6,seed=5); im,d=s.layer(); d.line([(x+62,q),(x+62+13*2.75*px*1.12,q-13)],fill=0); q=typed(s,(x+62,q+14,w-116,0),['The family Brunner may stay and pays the rent on the first day of every month.'],px,mm=2.95,lead=7.2,seed=6)
            im,d=s.layer(); d.line([(x+60,y+740),(x+280,y+740)],fill=255,width=2); d.line([(x+345,y+740),(x+565,y+740)],fill=255,width=2); d.text((x+60,y+762),'The buyer',font=F('ri',21),fill=255,anchor='lm'); d.text((x+345,y+762),'The seller',font=F('ri',21),fill=255,anchor='lm'); s.put(im,(.08,.07,.07),.9); pen(s); hand(s._ink,'V. Grauholz',x+74,y+732,px,'quick',3,3.6); hand(s._ink,'H. Brunner',x+360,y+733,px,'worker',4,3.); s.ink(s._ink,(.04,.06,.22),k=.95); mark(s,x+w*.72,y+h*.73,'PAID',px*1.1,(.40,.07,.06),-9,4)
        else: typed(s,(x+62,y+90,w-116,0),['Page 2','The roof was looked at and is sound.','The oven stays in the house.','The pear tree belongs to both sides.'],px,mm=2.6,seed=9)
        crease(s,b,[('h',.34),('h',.67)],7+k); shade(s,b,.06,k)
    b=(4,1040,900,643); x,y,w,h=b; s.a[y:y+h,x:x+w]=np.array((.90,.905,.90))*(1+(noise((h,w),(h/3,w/3),3,2)[...,None]-.5)*.03); im,d=s.layer(); d.rectangle([x,y,x+w,y+150],fill=255); s.put(im,(.62,.055,.045)); im,d=s.layer(); d.text((x+w/2,y+76),'ALL BOATS CLOSED',font=F('sb',78),fill=255,anchor='mm'); s.put(im,(.93,.93,.92)); im,d=s.layer(); d.text((x+w/2,y+262),'By order of the harbour office',font=F('s',50),fill=255,anchor='mm'); d.line([(x+110,y+322),(x+w-110,y+322)],fill=255,width=3); d.text((x+w/2,y+392),'M. Grauholz',font=F('sb',72),fill=255,anchor='mm'); d.text((x+w/2,y+545),'Anybody who opens this chain pays for it.',font=F('s',37),fill=255,anchor='mm'); s.put(im,(.06,.06,.07))
    b=(540,1700,380,270); x,y,w,h=b; s.a[y:y+h,x:x+w]=(.88,.87,.80); im,d=s.layer(); d.text((x+w/2,y+44),'TELEPHONE',font=F('sb',42),fill=255,anchor='mm'); [d.text((x+w/2,y+104+i*37),t,font=F('s',25),fill=255,anchor='mm') for i,t in enumerate(('Lift the receiver.','Turn the handle once.','Wait for the signal box.','Say your train first.'))]; d.rectangle([x+8,y+8,x+w-8,y+h-8],outline=255,width=4); s.put(im,(.05,.07,.16),.95,.3,5); s.a[y:y+h,x:x+w]*=(1-.35*np.clip(noise((h,w),(5,7),4,4)-.55,0,1)*2)[...,None]
    b=(940,1730,300,240); x,y,w,h=b; s.a[y:y+h,x:x+w]=(.90,.90,.86); im,d=s.layer(); d.rectangle([x+7,y+7,x+w-7,y+h-7],outline=255,width=6); d.text((x+w/2,y+h/2),'A 2',font=F('sb',120),fill=255,anchor='mm'); s.put(im,(.05,.05,.05),.96,.25,6)
    b=(1260,1730,420,150); x,y,w,h=b; s.a[y:y+h,x:x+w]=(.10,.16,.24); im,d=s.layer(); d.text((x+w/2,y+58),'FORELLE',font=F('sb',62),fill=255,anchor='mm',); d.text((x+w/2,y+116),'8 horsepower',font=F('s',28),fill=255,anchor='mm'); d.rectangle([x+6,y+6,x+w-6,y+h-6],outline=255,width=3); s.put(im,(.80,.78,.70),.95,.35,7)
    s.a[1890:1970,1260:1680]=(.72,.64,.42); s.paper((1700,1730,340,150),(.55,.42,.27),5,.2,.4); g=np.random.default_rng(4); s.a[1890:2030,1700:2040]=np.array((.80,.78,.70))*(np.repeat(np.repeat(g.uniform(.55,1.05,70),2)[:,None],340,1)*(1+.05*g.normal(0,1,(140,340))))[...,None]; s.save('docs')
# ---- old photographs. The motives come from our own pictures of the valley (b3d/out) and from st_things_photo.py, which renders the rest from our own models
PH=['bridge','arches','engine','church','houses','dam','tunnel','camp','carriage','mountain']; ALBUM=(.180,.135)
CAPTION=dict(bridge='The great bridge in its first summer',arches='Under the bridge, before the path was built',engine='Engine 614. Driver: Jakob Steiner',church='The church, with the old bells',houses='The village on a Sunday morning',dam='The dam, autumn 1973',tunnel='The first men through the gallery, 1961',camp='Camp Two in the snow, January 1974',carriage='The mail carriage, freshly painted',mountain='The mountain, seen from the train',night='The night train before departure, 14 February 1974')
for i,n in enumerate(PH): reg(n,'photos',((i%4)*512+4,(i//4)*386+4,504,378),ALBUM); reg('cap_'+n,'photos',((i%4)*512+4,1162+(i//4)*70,500,65),(.188,.0245))
reg('cap_night','photos',(4,1376,800,79),(.328,.0325)); reg('title','photos',(820,1376,1200,150),(.88,.11)); reg('empty','photos',(4,1540,700,494),(.340,.240)); reg('map_back','photos',(712,1540,640,452),(.594,.420)); reg('night','night',(0,0,2048,1446),(.340,.240)); reg('night_wall','night',(24,24,2000,1398),(.340,.240)); reg('night_back','night',(0,1450,844,596),(.340,.240))
#            picture, part of it (x0,y0,x1,y1), tone, more
SRC=dict(bridge=('film/F_0000.jpg',(.06,.10,.985,.98),'sepia',dict(fade=.14,vig=.5,scratch=10,soft=1.7)),arches=('S5K.jpg',(.315,.36,.84,1.),'sepia',dict(fade=.16,vig=.5,scratch=9,soft=1.6)),engine=('L4K.jpg',(.085,.0,.70,.90),'grey',dict(fade=.06,vig=.3,scratch=5,soft=1.2)),church=('V4M.jpg',(.56,.06,.98,.49),'warm',dict(fade=.10,vig=.35,soft=1.5)),houses=('V4M.jpg',(.0,.24,.455,.80),'warm',dict(fade=.12,vig=.4,soft=1.4)),mountain=('H4.jpg',(.14,.0,.71,.30),'grey',dict(fade=.10,vig=.3,soft=1.7)),
 dam=('st_things_ph_dam.exr',(0,0,1,1),'grey',dict(fade=.09,vig=.3,soft=1.4,ev=.95)),tunnel=('st_things_ph_tunnel.exr',(0,0,1,1),'grey',dict(fade=.05,vig=.5,soft=1.6,grain=.08,ev=.55)),camp=('st_things_ph_camp.exr',(0,0,1,1),'grey',dict(fade=.10,vig=.3,soft=1.5,ev=.95)),carriage=('st_things_ph_carriage.exr',(0,0,1,1),'warm',dict(fade=.08,vig=.3,soft=1.2,ev=1.05)),night=('st_things_ph_night_done.exr',(0,0,1,1),'warm',dict(fade=.035,vig=.28,soft=.9,grain=.05,scratch=7,contrast=1.08,ev=.80,halo=1)))
def develop(p,ev,halo=0):
    """light becomes a picture as on film, with a soft shoulder. ev: how bright what is not dark any more becomes"""
    import OpenEXR; c=OpenEXR.File(p).channels(); a=np.maximum((c['RGB'] if 'RGB' in c else c['RGBA']).pixels[...,:3].astype(np.float32),0); a=a*ev/max(np.percentile(a.mean(-1),85),1e-6)
    if halo:                                                                             # the light of lamps spreads in the film
        import cv2; h=np.clip(a-1.2,0,400.); a=a+sum(w*cv2.GaussianBlur(h,(0,0),q*a.shape[1]) for q,w in((.0035,.07),(.012,.03),(.045,.010)))
    return (1-np.exp(-a))**(1/2.2)
def motive(n,w,h):
    """the part of the picture that is wanted, without the marks of real railways"""
    import cv2; f,(x0,y0,x1,y1),tone,k=SRC[n]; k=dict(k); ev,halo=k.pop('ev',0),k.pop('halo',0)
    if not os.path.exists(OUT+f): print('!! no picture yet for',n); f,(x0,y0,x1,y1)='H4.jpg',(.60,.0,1.,.6)
    a=develop(OUT+f,ev,halo) if f.endswith('.exr') else cv2.imread(OUT+f)[...,::-1].astype(np.float32)/255.
    if f=='L4K.jpg':                                                                     # shield and letters on the engine: painted over with the red beside them
        H,W=a.shape[:2]; m=np.zeros((H,W),np.uint8)
        for bx in((.183,.425,.240,.555),(.450,.480,.566,.550),(.594,.320,.642,.395)): m[int(bx[1]*H):int(bx[3]*H),int(bx[0]*W):int(bx[2]*W)]=255
        sm=cv2.resize((a*255).astype(np.uint8),(W//4,H//4),interpolation=cv2.INTER_AREA); ms=cv2.resize(m,(W//4,H//4),interpolation=cv2.INTER_NEAREST); fx=cv2.inpaint(sm,ms,7,cv2.INPAINT_TELEA).astype(np.float32)/255; fx=cv2.resize(fx,(W,H),interpolation=cv2.INTER_CUBIC); e=cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),3)[...,None]; a=a*(1-e)+fx*e
    H,W=a.shape[:2]; X0,Y0,X1,Y1=x0*W,y0*H,x1*W,y1*H; r=w/h; cw,ch=X1-X0,Y1-Y0
    if cw/ch>r: d=cw-ch*r; X0+=d/2; X1-=d/2
    else: d=ch-cw/r; Y0+=d/2; Y1-=d/2
    a=a[int(Y0):int(Y1),int(X0):int(X1)]; return cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA),tone,k
def prints(s,b,n,seed,edge):
    """the print with its white edge"""
    x,y,w,h=b; im,tone,k=motive(n,w-2*edge,h-2*edge); p=oldphoto(im,seed,tone,**k); s.paper(b,(.90,.86,.76) if tone!='grey' else (.90,.89,.84),seed,.30,.4); s.a[y+edge:y+h-edge,x+edge:x+w-edge]=p; shade(s,b,.03,seed)
def card(s,n,txt,size,col=(.90,.87,.78)):
    b=[int(round(v)) for v in(R[n][1][0]*2048,(1-R[n][1][3])*2048,(R[n][1][2]-R[n][1][0])*2048,(R[n][1][3]-R[n][1][1])*2048)]; x,y,w,h=b; s.paper(b,col,len(txt)*7,.22,.3); im,d=s.layer(); f=F('t',size)
    while d.textlength(txt,font=f)>w-26: size-=1; f=F('t',size)
    d.text((x+w/2,y+h/2),txt,font=f,fill=255,anchor='mm'); s.put(im,(.07,.06,.07),.95,.25,len(txt))
def do_photos():
    s=Sheet(N,N,(.74,.70,.62)); [prints(s,((i%4)*512+4,(i//4)*386+4,504,378),n,30+i*7,15 if i%3 else 11) for i,n in enumerate(PH)]; [card(s,'cap_'+n,CAPTION[n],24) for n in PH]; card(s,'cap_night',CAPTION['night'],34)
    b=(820,1376,1200,150); s.paper(b,(.90,.87,.78),3,.25,.3); im,d=s.layer(); d.text((1420,1428),'THE OLD LINE IN PICTURES',font=F('rb',66),fill=255,anchor='mm'); d.text((1420,1490),'Shown for the last day. Please do not touch the frames.',font=F('ri',33),fill=255,anchor='mm'); s.put(im,(.16,.05,.04),.95,.1,2)
    b=(4,1540,700,494); x,y,w,h=b; s.paper(b,(.52,.40,.26),8,.2,.5); s.a[y+26:y+h-26,x+26:x+w-26]*=1.18; s.paper((712,1540,640,452),(.86,.82,.70),9,.36,.6); crease(s,(712,1540,640,452),[('h',.5),('v',.25),('v',.5),('v',.75)],4); s.save('photos')
def do_night():
    s=Sheet(N,N,(.74,.70,.62)); prints(s,(0,0,2048,1446),'night',614,40); crease(s,(0,0,2048,1446),[],2); b=(0,1450,844,596); s.paper(b,(.86,.82,.70),14,.35,.7); pen(s); hand(s._ink,'14 February 1974',150,1700,3.3,'clock',3,5.); hand(s._ink,'20 past 5, platform',150,1760,3.3,'clock',4,4.); s.ink(s._ink,(.22,.22,.25),k=.8); shade(s,b,.05,3); s.save('night')
ONLY=[]
if __name__=='__main__':
    a=sys.argv[1:] or ['letters','envelopes','docs','photos','night']; ONLY=[int(x) for x in a if x.isdigit()]
    for x in a:
        if not x.isdigit(): globals()['do_'+x]()
