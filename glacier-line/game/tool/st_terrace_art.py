"""the pictures of the terrace: check of the table cloths thread by thread, menu, newspaper of the valley, tag, black board with chalk. All drawn by program:   b3d/venv/bin/python -W ignore st_terrace_art.py"""
import sys,os,math; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np
TX='/tmp/claude-0/s/952884577171/scratchpad/b3d/assets/tx/st_terrace_'
try: import cv2,st_things_ink as I; I.TX=TX
except ImportError: pass                                                                  # inside of Blender only SHEET is needed
SHEET=dict(news=(0,0,860,1180),card=(870,0,560,800),menu=(1440,0,600,860),tag=(870,810,180,230),rest=(1060,870,980,1170),back=(0,1190,860,850))                                  # places in the sheet of 2048: x, y, width, height
def save(n,a): cv2.imwrite(TX+n+'.png',(np.clip(a[...,::-1],0,1)*255+.5).astype(np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,6]); print(n,a.shape,os.path.getsize(TX+n+'.png')//1024,'kB')
def gingham():
    """8 cm of cloth with checks of 1 cm; warp and weft go over and under each other, and are dyed or white by themselves"""
    N=1024; T=160; k=N/T; g=np.random.default_rng(4); x=(np.arange(N)+.5)/k; X,Y=np.meshgrid(x,x); i,j=np.floor(X).astype(int)%T,np.floor(Y).astype(int)%T; fx,fy=X%1-.5,Y%1-.5; over=((i+j)%2==0); red=lambda q:(q//20)%2==0; W=np.array((.80,.775,.71)); R=np.array((.46,.018,.022)); vx,vy=g.normal(1,.06,T),g.normal(1,.06,T); cw=np.where(red(i)[...,None],R,W)*vx[i][...,None]; ch=np.where(red(j)[...,None],R,W)*vy[j][...,None]
    hw=np.sqrt(np.clip(1-(fx/.5)**2,0,1))*np.where(over,1.,.45)+np.where(over,.25*np.cos(fy*math.pi),0); hh=np.sqrt(np.clip(1-(fy/.5)**2,0,1))*np.where(over,.45,1.)+np.where(over,0,.25*np.cos(fx*math.pi)); top=hw>hh; h=np.maximum(hw,hh); c=np.where(top[...,None],cw,ch)*(.62+.40*np.clip(h,0,1)[...,None]); c*=(1+g.normal(0,.045,(N,N,1))); save('gingham',np.clip(c,0,1)**(1/2.2)); s=1.2; gx=(np.roll(h,-1,1)-np.roll(h,1,1))*s; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*s; n=np.stack([-gx,gy,np.ones_like(h)*1.6],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); save('weave_nor',n*.5+.5)
def sheet():
    s=I.Sheet(2048,2048,(.80,.77,.70)); L,d=s.layer(); R2,dr=s.layer(); P=lambda n,c,sd,**k:s.paper(SHEET[n],c,sd,**k)
    P('news',(.72,.70,.64),1,age=.2,spots=.2); P('back',(.72,.70,.64),2,age=.2,spots=.2); P('card',(.88,.84,.73),3,age=.25,spots=.3); P('menu',(.90,.87,.78),4,age=.2,spots=.2); P('tag',(.90,.86,.70),5,age=.1,spots=.1); P('rest',(.80,.78,.72),6)
    F=lambda b,t,k,c,dd=d,**q:I.fit(dd,b,t,k,c,**q); g=np.random.default_rng(3); words='the of and a lake train line valley old last day station bridge water snow road people morning in to for with from was were they had been new council meeting boat summer engine said will be on at spring farmers cheese market school weather mountain'.split()
    def text(x,y,w,h,c,dd=d):
        yy=y; f=I.F('r',c)
        while yy<y+h-c: 
            l=''; 
            while dd.textlength(l,font=f)<w-c*5.: l+=words[g.integers(len(words))]+' '
            end=yy>y+h-2.2*c; l=l.strip()+('.' if end else ''); ws=l.split(); tw=sum(dd.textlength(q,font=f) for q in ws); sp=(w-tw)/max(len(ws)-1,1); xx=x
            for q in ws: dd.text((xx,yy),q,font=f,fill=215); xx+=dd.textlength(q,font=f)+(sp if not end else c*.28)
            yy+=int(c*1.18)
    F((30,24,800,74),'THE VALLEY POST','rb',72,sp=2); d.line((30,110,830,110),fill=230,width=4); F((30,114,800,24),'Saturday   -   News from the lake and the mountains   -   Fr. 1.80','r',19); d.line((30,142,830,142),fill=230,width=2); F((30,152,800,64),'LAST DAY OF THE OLD LINE','rb',56); F((30,216,800,34),'After 112 years the train goes over the great bridge for the last time','ri',27)
    x,y,w,h=30,262,520,350; n=I.noise((h,w),(5,7),9); X,Y=np.meshgrid(np.arange(w)/w,np.arange(h)/h); im=.78-.25*Y+.1*(n-.5); m1=.34+.16*np.abs(np.sin(X*5+.6))+.05*np.sin(X*23)+.03*np.sin(X*61); im=np.where(Y>m1,.52+.18*(n-.5),im); m2=.62+.05*np.sin(X*9+2); im=np.where(Y>m2,.30+.25*(n-.5),im)
    for k in range(6): cx=.12+k*.155; im=np.where((Y>.60)&(Y<.93)&(np.abs(X-cx)<.018+.012*(Y-.6)),.62,im)
    im=np.where((Y>.555)&(Y<.605),.66,im); [im.__setitem__(slice(None),np.where((Y>.49)&(Y<.553)&(X>.22+k*.13)&(X<.34+k*.13),.18,im)) for k in range(4)]; dots=.5+.5*np.sin(np.arange(w)[None]*1.9+np.arange(h)[:,None]*1.9)*np.sin(np.arange(w)[None]*1.9-np.arange(h)[:,None]*1.9); im=np.clip(im+.16*(dots-.5),0,1); s.a[y:y+h,x:x+w]=(.10+.62*im)[...,None]*np.array((1,.985,.94)); F((30,616,520,22),'The great bridge above the gorge, seen this week from the river.','ri',18,align='l')
    text(566,262,264,376,17); F((30,650,390,36),'Water of the lake is rising','rb',31,align='l'); F((440,650,390,36),'New tunnel opens on Monday','rb',31,align='l'); [text(30+k*203,694,188,440,16) for k in range(4)]; [d.line((30+k*203-8,694,30+k*203-8,1130),fill=120,width=1) for k in range(1,4)]
    F((30,1206,800,40),'MARKET - WEATHER - BOATS','rb',36); [text(30+k*203,1256,188,360,16) for k in range(4)]; F((30,1640,800,36),'For sale','rb',32); [text(30+k*270,1684,250,320,18) for k in range(3)]
    x,y,w,h=SHEET['card']; dr.rectangle((x+22,y+22,x+w-22,y+h-22),outline=230,width=4); dr.rectangle((x+31,y+31,x+w-31,y+h-31),outline=170,width=1); F((x+40,y+52,w-80,74),'CAFÉ','rb',72,dd=dr,sp=12); F((x+40,y+128,w-80,30),'at the lake','ri',30)
    yy=y+186
    for t,l in(('Warm',(('Coffee with cream','4.20'),('Espresso','4.00'),('Pot of tea','4.50'),('Hot chocolate','5.00'))),('Cold',(('Mineral water','4.00'),('Apple juice','4.50'),('Mountain herb soda','4.80'))),('Sweet',(('Croissant','2.20'),('Nut tart','5.50'),('Apple cake','6.00')))):
        F((x+60,yy,w-120,34),t,'rb',30,dd=dr); yy+=42
        for a,b in l: F((x+60,yy,330,28),a,'r',25,align='l'); F((x+60,yy,w-120,28),b,'r',25,align='r'); yy+=33
        yy+=16
    F((x+40,y+h-62,w-80,24),'All prices in Swiss francs','ri',20)
    x,y,w,h=SHEET['menu']; dr.rectangle((x+26,y+26,x+w-26,y+h-26),outline=230,width=5); F((x+40,y+56,w-80,60),'MENU','rb',60,dd=dr,sp=10); yy=y+150
    for a,b,p in(('Barley soup','with bread','9.50'),('Cheese slice','with egg and pickles','17.00'),('Roesti','with bacon and mountain cheese','19.50'),('Lake fish','in butter, boiled potatoes','28.00'),('Sausage salad','with onions and bread','16.50'),('Nut tart','from our own oven','5.50')): F((x+56,yy,380,40),a,'rb',34,align='l'); F((x+56,yy,w-112,40),p,'rb',32,align='r'); F((x+56,yy+38,w-112,30),b,'ri',25,align='l'); yy+=100
    F((x+40,y+h-88,w-80,30),'Open every day from 7 to 22','r',26)
    x,y,w,h=SHEET['tag']; dr.rectangle((x+10,y+10,x+w-10,y+h-10),outline=220,width=5); F((x+16,y+60,w-32,50),'HERB','rb',46,dd=dr); F((x+16,y+118,w-32,40),'TEA','rb',42,dd=dr)
    s.put(L,(.055,.05,.05),.92,worn=.12); s.put(R2,(.42,.045,.035),.92,worn=.12,seed=8); save('sheet',s.a)
def board():
    """black board, wiped many times, written with chalk: 1024 x 1536"""
    W,H=1024,1536; n=I.noise((H,W),(9,6),3); st=I.noise((H,W),(5,60),5,4); a=np.zeros((H,W,3),np.float32)+np.array((.040,.045,.043)); wipe=np.clip((n-.45)*2.2,0,1)*(.4+.6*st)*.085; a+=wipe[...,None]*np.array((1,1,.96)); k=np.zeros((H,W),np.float32); c2=np.zeros_like(k); I.WRITER['chalk']=dict(h=2.6,w=.62,sl=.10,sx=1.02,asc=.95,wild=1.1,own=.04,join=False,sp=.70,ink=(1,1,1),pencil=1)
    q=dict(who='chalk',ss=2); mid=lambda t,px,h,x0=0:(W-I.wide(t,h*px,I.WRITER['chalk'])*1.02)/2
    I.hand(c2,'Good morning!',mid('Good morning!',10,5.4),190,10,'chalk',1,5.4,ss=2); I.hand(k,'Today',mid('Today',10,5.),350,10,'chalk',2,5.,ss=2); cv2.line(k,(300,392),(730,386),.75,5,cv2.LINE_AA); y=500
    for i,(t,p) in enumerate((('Barley soup','9.50'),('Cheese slice','17.-'),('Lake fish','28.-'),('Apple cake','6.-'))): I.hand(k,t,84,y,10,'chalk',10+i,4.4,ss=2); I.hand(c2,p.replace('.-','.-'),770,y,10,'chalk',20+i,4.4,ss=2); y+=150
    I.hand(k,'The last train: 10.40',mid('The last train: 10.40',10,3.9),1190,10,'chalk',31,3.9,ss=2); I.hand(k,'coffee is on the house',mid('coffee is on the house',10,3.9),1300,10,'chalk',32,3.9,ss=2); cx,cy=512,1430
    for t in np.linspace(0,2*math.pi,7)[:-1]: cv2.ellipse(c2,(int(cx+30*math.cos(t)),int(cy+30*math.sin(t))),(22,11),math.degrees(t),0,360,.8,4,cv2.LINE_AA)
    gr=np.clip(np.random.default_rng(7).normal(.80,.30,(H,W)),0,1).astype(np.float32); gr=cv2.GaussianBlur(gr,(0,0),.7)
    for m,col in((k,(.80,.79,.75)),(c2,(.80,.60,.22))): sm=cv2.GaussianBlur(m,(0,0),9)*.10; f=np.clip(m*gr*1.1+sm,0,1)[...,None]; a=a*(1-f)+np.array(col)*f
    save('board',np.clip(a,0,1)**(1/1.6) if 0 else a)
if __name__=='__main__': gingham(); sheet(); board()
