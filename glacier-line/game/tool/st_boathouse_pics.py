"""the drawn pictures of the boathouse: dials and plates of the generator, enamel signs, papers (receipts, paper band, labels, calendar, the folded map) and spider webs. All drawn by program, nothing copied.
Outside of Blender: python st_boathouse_pics.py /folder/st_boathouse_   (writes plates.png, signs.png, papers.png, webs.png). PLACE says where everything lies: name -> x, y, width, height in pixels of 2048, from the upper left corner"""
import sys,math
N=2048
PLACE=dict(volt=(0,0,1024,1024),amp=(1024,0,1024,1024),engine=(0,1024,800,440),dynamo=(800,1024,600,380),choke=(1400,1024,648,216),fuel=(1400,1240,648,216),fuses=(0,1480,1000,80),oil=(1000,1480,420,160),service=(1430,1480,600,560),keep=(0,1580,980,430),
           private=(0,0,2048,900),danger=(0,910,640,900),phone=(660,910,700,900),smoke=(1380,910,660,440),boats=(1380,1360,660,440),
           rec0=(0,0,680,460),rec1=(690,0,680,460),rec2=(1380,0,668,460),rec3=(0,470,680,460),band=(690,470,1358,130),sheet=(690,610,680,900),calendar=(1380,610,668,900),numbers=(0,940,680,560),
           lab0=(0,1520,400,250),lab1=(410,1520,400,250),lab2=(820,1520,400,250),lab3=(1230,1520,400,250),lab4=(1640,1520,400,250),lab5=(0,1780,400,250),lab6=(410,1780,400,250),lab7=(820,1780,400,250),lab8=(1230,1780,400,250),lab9=(1640,1780,400,250),
           web0=(0,0,1024,1024),web1=(1024,0,1024,1024),web2=(0,1024,1024,1024),web3=(1024,1024,1024,1024))
def uv(name): x,y,w,h=PLACE[name]; return x/N,1-(y+h)/N,(x+w)/N,1-y/N
if __name__=='__main__':
    import numpy as np,cv2,os
    from PIL import Image,ImageDraw,ImageFont,ImageFilter
    OUT=sys.argv[1]; FD='/usr/share/fonts/truetype/liberation/Liberation'; font=lambda s,k='Sans-Bold':ImageFont.truetype(FD+k+'.ttf',int(s)); g=np.random.default_rng(1974); S=2
    def fbm(h,w,c,o=5,r=.55,seed=0):
        q=np.random.default_rng(seed+11); z=np.zeros((h,w),np.float32); a=1.; t=0
        for i in range(o): n=int(min(max(c*2**i,2),min(h,w))); z+=a*cv2.resize(q.random((max(int(n*h/w),2),n)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC); t+=a; a*=r
        return z/t
    class Sheet:
        def __init__(s): s.im=Image.new('RGB',(N,N),(120,110,95))
        def new(s,name,col): x,y,w,h=PLACE[name]; s.at=(x,y,w,h); s.p=Image.new('RGB',(w*S,h*S),col); s.d=ImageDraw.Draw(s.p); return s.d
        def text(s,x,y,t,size,kind='Sans-Bold',fill=(20,18,16),a='mm',sp=0):
            f=font(size*S,kind)
            if not sp: s.d.text((x*S,y*S),t,font=f,fill=fill,anchor=a); return
            w=sum(f.getlength(c)+sp*S for c in t)-sp*S; X=x*S-(w/2 if a[0]=='m' else 0)
            for c in t: s.d.text((X,y*S),c,font=f,fill=fill,anchor='l'+a[1]); X+=f.getlength(c)+sp*S
        def line(s,P,w=2,fill=(20,18,16)): s.d.line([(x*S,y*S) for x,y in P],fill=fill,width=max(int(w*S),1),joint='curve')
        def box(s,x0,y0,x1,y1,w=2,fill=(20,18,16),r=0): s.d.rounded_rectangle([x0*S,y0*S,x1*S,y1*S],r*S,outline=fill,width=max(int(w*S),1))
        def done(s,fn=None):
            x,y,w,h=s.at; p=np.asarray(s.p.resize((w,h),Image.LANCZOS)).astype(np.float32)/255.
            if fn: p=np.clip(fn(p,h,w),0,1)
            s.im.paste(Image.fromarray((p*255).astype(np.uint8)),(x,y))
        def save(s,name): s.im.save(OUT+name+'.png'); print('drawn',name,flush=True)
    def paper(seed,age=.5,fold=()):
        def f(p,h,w):
            n=fbm(h,w,3,6,.55,seed); m=fbm(h,w,90,3,.6,seed+1); y,x=np.mgrid[0:h,0:w]; e=np.minimum(np.minimum(x,w-1-x),np.minimum(y,h-1-y))/min(h,w); d=np.clip(1-e*9+(n-.5)*1.6,0,1)*age; p=p*(1-(n-.5)[...,None]*.30*age)*(1+(m-.5)[...,None]*.10); br=np.array([.62,.46,.28]); p=p*(1-d[...,None]*.55)+p*br*d[...,None]*.55
            st=np.clip((fbm(h,w,5,5,.6,seed+5)-.60)*9,0,1)*age; p=p*(1-st[...,None]*.35)+p*np.array([.70,.53,.33])*st[...,None]*.35
            for ax,q in fold: c=np.abs((x/w if ax=='x' else y/h)-q)*(w if ax=='x' else h); p=p*(1-.35*np.exp(-(c/2.2)**2))[...,None]; p=p+(.10*np.exp(-((c-5)/4)**2))[...,None]
            return p
        return f
    def enamel(seed,rust=.5):
        def f(p,h,w):
            n=fbm(h,w,7,6,.6,seed); y,x=np.mgrid[0:h,0:w]; e=np.minimum(np.minimum(x,w-1-x),np.minimum(y,h-1-y))/min(h,w); q=n+np.clip(.10-e,0,1)*2.6*rust-.24*(1-rust); chip=np.clip((q-.70)*40,0,1)[...,None]; halo=np.clip((q-.63)*9,0,1)[...,None]; ru=np.array([.27,.12,.055])*(.55+.9*fbm(h,w,60,4,.6,seed+3))[...,None]; p=p*(1-halo*.45)+p*np.array([.72,.45,.25])*halo*.45; run=np.zeros((h,w),np.float32); c=np.squeeze(chip); acc=np.zeros(w,np.float32)
            for j in range(h): acc=np.maximum(acc*.988,c[j]); run[j]=acc
            run=cv2.GaussianBlur(run,(0,0),2.2)*(.4+.9*fbm(h,w,24,3,.6,seed+9)); p=p*(1-.42*run[...,None])+p*np.array([.62,.36,.18])*.42*run[...,None]; p=p*(1-chip)+ru*chip; return p*(1-.12*(fbm(h,w,3,5,.6,seed+4)-.4))[...,None]
        return f
    def brass(seed):
        def f(p,h,w): n=fbm(h,w,6,6,.6,seed); br=fbm(h,w,220,2,.6,seed+1); p=p*(1+(br-.5)*.25)[...,None]; return p*(1-np.clip((n-.45)*2.2,0,.75)[...,None]*np.array([.45,.52,.60]))
        return f
    try:
        sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_mail_pic import hand
    except Exception as e: print('no handwriting:',e); hand=None
    def write(s,t,x,y,h,col=(38,44,92),seed=1,w=2.2):
        """ink: with the hand of st_mail_pic.py, otherwise in italics"""
        if hand is None: s.text(x,y,t,h*2.2,'Serif-Italic',col,'ls'); return
        a=np.zeros((s.p.size[1],s.p.size[0]),np.float32); hand(a,t,x*S,y*S,h*S,w*S,seed=seed); p=np.asarray(s.p).astype(np.float32); p=p*(1-a[...,None]*.92)+np.array(col,np.float32)*a[...,None]*.92; s.p=Image.fromarray(np.clip(p,0,255).astype(np.uint8)); s.d=ImageDraw.Draw(s.p)
    def stamp(s,x,y,t,col,ang,size,seed):
        q=Image.new('L',s.p.size,0); d=ImageDraw.Draw(q); f=font(size*S); W=f.getlength(t)/2+18*S; d.rounded_rectangle([x*S-W,(y-size*.72)*S,x*S+W,(y+size*.72)*S],8*S,outline=255,width=int(4*S)); d.text((x*S,y*S),t,font=f,fill=255,anchor='mm'); q=np.asarray(q.rotate(ang,center=(x*S,y*S),resample=Image.BICUBIC)).astype(np.float32)/255; n=fbm(q.shape[0],q.shape[1],60,4,.65,seed); q=q*np.clip((n-.36)*5,0,1)*.80; p=np.asarray(s.p).astype(np.float32); p=p*(1-q[...,None])+np.array(col,np.float32)*q[...,None]; s.p=Image.fromarray(p.astype(np.uint8)); s.d=ImageDraw.Draw(s.p)
    # ---- dials and plates
    A=Sheet()
    for k,(nm,mx,big,unit,red) in enumerate((('volt',150,30,'V',110),('amp',30,5,'A',None))):
        A.new(nm,(226,219,198)); px,py=512,634; pt=lambda v,r:(px+r*math.sin((v/mx-.5)*math.pi/2),py-r*math.cos((v/mx-.5)*math.pi/2)); A.line([pt(v,424) for v in np.linspace(0,mx,60)],3)
        for v in np.arange(0,mx+1e-6,mx/30.): b=abs(v/big-round(v/big))<1e-6; A.line([pt(v,424),pt(v,470 if b else 448)],7 if b else 3.2)
        for v in np.arange(0,mx+1,big): x,y=pt(v,512); A.text(x,y,'%d'%v,54)
        if red: A.line([pt(red,418),pt(red,474)],10,(170,24,16))
        A.text(512,760,unit,120,'Sans-Bold'); A.line([(486,836),(538,836)],5); A.line([(486,850),(500,850)],5); A.line([(505,850),(519,850)],5); A.line([(524,850),(538,850)],5); A.text(300,800,'1951',34,'Sans-Regular'); A.text(724,800,'No %d'%(31207+k*4),34,'Sans-Regular'); A.text(512,900,'SWITCH BOARD TYPE  CLASS 1.5',24,'Sans-Regular'); A.done(lambda p,h,w,k=k:p*(1-.20*(fbm(h,w,4,6,.6,31+k)-.35))[...,None])
    ink=(26,20,12); A.new('engine',(150,112,50)); A.box(16,16,784,424,4,ink,14); A.text(400,70,'STATIONARY  ENGINE',50,fill=ink,sp=3); A.line([(50,108),(750,108)],3,ink)
    for i,(a,b) in enumerate((('No','4417'),('H.P.','5'),('R.P.M.','650'),('FUEL','PETROL'),('YEAR','1951'))): y=148+i*50; A.text(70,y,a,32,'Sans-Regular',ink,'lm'); A.line([(250,y+20),(730,y+20)],1.6,ink); A.text(300,y,b,40,'Sans-Bold',ink,'lm')
    [A.d.ellipse([(x-9)*S,(y-9)*S,(x+9)*S,(y+9)*S],fill=(52,38,18)) for x in(36,764) for y in(36,404)]; A.done(brass(3))
    A.new('dynamo',(150,112,50)); A.box(12,12,588,368,4,ink,12); A.text(300,62,'DYNAMO',52,fill=ink,sp=6); A.line([(40,98),(560,98)],3,ink)
    for i,(a,b) in enumerate((('VOLT','110 ='),('AMP','18'),('R.P.M.','2600'),('No','2083 / 51'))): y=138+i*54; A.text(60,y,a,32,'Sans-Regular',ink,'lm'); A.line([(230,y+21),(545,y+21)],1.6,ink); A.text(270,y,b,40,'Sans-Bold',ink,'lm')
    A.done(brass(8)); wh=(214,208,190); bl=(22,21,20)
    A.new('choke',wh); A.box(12,12,636,204,6,bl,12); A.text(324,72,'CHOKE',72,fill=bl,sp=8); A.text(324,150,'COLD ENGINE:  PULL',40,fill=bl); A.done(enamel(21,.45))
    A.new('fuel',wh); A.box(12,12,636,204,6,bl,12); A.text(324,72,'FUEL',72,fill=bl,sp=10); A.text(324,150,'LEVER DOWN  =  OPEN',40,fill=bl); A.done(enamel(24,.4))
    A.new('fuses',(196,190,172)); [A.text(130+i*247,40,t,44,fill=bl) for i,t in enumerate(('ROOM','BENCH','SLIP','STAGE'))]; [A.line([(6+i*247,6),(6+i*247,74)],3,bl) for i in range(1,4)]; A.done(paper(6,.4))
    A.new('oil',(150,30,22)); A.text(210,60,'OIL',84,fill=(226,214,190)); A.text(210,124,'EVERY 50 HOURS',32,fill=(226,214,190)); A.done(enamel(29,.6))
    A.new('service',(206,190,152)); A.text(300,46,'GENERATOR',44,fill=(50,40,30)); A.line([(20,84),(580,84)],3,(90,70,50)); [A.line([(20,84+i*52),(580,84+i*52)],1.4,(130,110,84)) for i in range(1,9)]; A.line([(190,84),(190,540)],1.6,(130,110,84))
    for i,(a,b) in enumerate((('4. 6. 51','first start'),('2. 5. 53','new oil'),('9. 4. 56','plug, belt'),('1. 5. 59','new oil'),('8. 5. 63','magneto'),('3. 6. 67','new oil'),('9. 3. 74','runs'))): write(A,a,34,126+i*52,16,(50,46,60),40+i); write(A,b,214,126+i*52,16,(50,46,60),60+i)
    A.done(paper(13,.9)); A.new('keep',(196,148,34)); A.box(16,16,964,414,10,bl,16); A.text(490,140,'KEEP CLEAR',120,fill=bl,sp=4); A.text(490,290,'OF THE BELT',112,fill=bl,sp=4); A.done(enamel(37,.7)); A.save('plates')
    # ---- enamel signs
    B=Sheet(); B.new('private',(206,201,184)); B.box(34,34,2014,866,20,bl,40); B.text(1024,250,'PRIVATE',300,fill=bl,sp=26); B.text(1024,560,'NO  LANDING',224,fill=bl,sp=14); B.text(1024,770,'THE OWNER',78,fill=bl,sp=18); [B.d.ellipse([(x-20)*S,(y-20)*S,(x+20)*S,(y+20)*S],fill=(70,40,24)) for x in(92,1956) for y in(92,808)]; B.done(enamel(41,1.))
    B.new('danger',(206,201,184)); B.d.rectangle([0,0,640*S,250*S],fill=(158,26,18)); B.text(320,125,'DANGER',134,fill=(222,216,198),sp=4); P=[(352,290),(230,540),(312,540),(262,760),(436,476),(346,476),(420,290)]; B.d.polygon([(x*S,y*S) for x,y in P],fill=(158,26,18)); B.text(320,830,'110 VOLT',84,fill=bl); B.done(enamel(47,.8))
    B.new('phone',(206,201,184)); B.box(16,16,684,884,8,bl,18); B.text(350,90,'TELEPHONE',88,fill=bl,sp=3); B.line([(50,150),(650,150)],5,bl)
    for i,t in enumerate(('1  TURN THE HANDLE','2  LIFT THE RECEIVER','3  WAIT FOR THE EXCHANGE','4  SPEAK CLEARLY','5  HANG UP AND','    TURN ONCE MORE')): B.text(60,222+i*78,t,42,'Sans-Regular',bl,'lm')
    B.text(350,766,'LINE 9',110,fill=bl,sp=6); B.done(enamel(53,.55)); B.new('smoke',(150,30,22)); B.box(14,14,646,426,8,(222,214,196),16); B.text(330,150,'NO',150,fill=(222,214,196)); B.text(330,310,'SMOKING',116,fill=(222,214,196)); B.done(enamel(59,.8)); B.new('boats',(18,44,92)); B.box(14,14,646,426,8,(214,210,196),16); B.text(330,130,'BOATS',130,fill=(214,210,196),sp=6); B.text(330,270,'ONLY FOR MEMBERS',54,fill=(214,210,196)); B.text(330,350,'CLOSED 1961',44,'Sans-Regular',(214,210,196)); B.done(enamel(61,.9)); B.save('signs')
    # ---- papers
    C=Sheet(); cr=(218,206,172); br=(70,52,40)
    what=(('one rowing boat 4.30 m','380.-','118'),('one rowing boat 4.30 m','380.-','119'),('one rowing boat, used','240.-','120'),('one flat boat 6 m, tarred','620.-','121'))
    for i,(t,f,n) in enumerate(what):
        C.new('rec%d'%i,(cr[0]-4*i,cr[1]-3*i,cr[2]-5*(i%2))); C.text(40,54,'RECEIPT',52,'Serif-Bold',br,'lm',4); C.text(640,54,'No '+n,40,'Serif-Bold',(150,34,24),'rm'); C.text(40,104,'BOATYARD AT THE LAKE',22,'Sans-Regular',br,'lm',2)
        for j,(l,v) in enumerate((('Received from','a buyer who gave no name'),('for',t),('the sum of',f+' francs'),('Date','9 March 1974'))): y=170+j*58; C.text(40,y,l,24,'Serif-Italic',br,'ls'); C.line([(210,y+6),(640,y+6)],1.4,(130,104,80)); write(C,v,220,y,15,(30,38,96),90+i*7+j)
        write(C,'the yard',440,428,17,(30,38,96),120+i); C.line([(400,436),(640,436)],1.4,(130,104,80)); stamp(C,170,410,'PAID IN CASH',(150,30,40),7-4*i,30,70+i); C.done(paper(80+i,.75,(('x',.5),)))
    C.new('band',(196,160,112)); C.d.rectangle([0,0,1358*S,14*S],fill=(130,40,30)); C.d.rectangle([0,116*S,1358*S,130*S],fill=(130,40,30)); C.text(330,64,'13 FEBRUARY 1974',58,fill=(60,34,24),sp=4); C.text(900,46,'100 NOTES OF 50',34,fill=(60,34,24)); C.text(900,86,'COUNTED AND SEALED',24,'Sans-Regular',(60,34,24),'mm',2); C.text(1230,64,'7',90,'Serif-Bold',(130,40,30)); C.done(paper(91,.7))
    C.new('sheet',(214,200,160)); h,w=900,680; z=fbm(h*S,w*S,3,5,.48,5); yy,xx=np.mgrid[0:h*S,0:w*S]; z=z+.35*np.exp(-(((xx-w*S*.55)/(w*S*.38))**2+((yy-h*S*.42)/(h*S*.26))**2)).astype(np.float32); z=z.astype(np.float32); im=np.asarray(C.p).astype(np.float32); sh=cv2.GaussianBlur(cv2.Sobel(z,cv2.CV_32F,1,1,ksize=5),(0,0),3); im*=(1-np.clip(sh/np.abs(sh).max()*.8,-.12,.30))[...,None]
    for lv,wd,c in[(q,1.1,(150,96,56)) for q in np.arange(.2,1.1,.0135)]+[(q,2.4,(132,76,42)) for q in np.arange(.2,1.1,.0675)]: ln=np.abs(z-lv)/np.maximum(np.hypot(cv2.Sobel(z,cv2.CV_32F,1,0,ksize=3)/8,cv2.Sobel(z,cv2.CV_32F,0,1,ksize=3)/8),1e-6); m=np.clip(wd*S/2+.5-ln,0,1)[...,None]*.75; im=im*(1-m)+np.array(c,np.float32)*m
    lake=(z<.44)[...,None]; im=np.where(lake,im*np.array([.72,.88,1.02]),im); C.p=Image.fromarray(np.clip(im,0,255).astype(np.uint8)); C.d=ImageDraw.Draw(C.p); C.line([(80,880),(150,700),(260,610),(300,470),(420,380),(470,240),(640,150)],4,(40,34,30)); C.line([(80,880),(150,700),(260,610),(300,470),(420,380),(470,240),(640,150)],1.6,(214,200,160)); C.line([(300,470),(340,430),(352,372)],3,(168,30,24)); C.box(20,20,660,880,3,(70,56,44)); C.d.rectangle([436*S,40*S,640*S,140*S],fill=(214,200,160)); C.box(436,40,640,140,3,(70,56,44)); C.text(538,72,'SHEET',34,'Serif-Bold',(70,56,44),sp=4); C.text(538,114,'7',52,'Serif-Bold',(150,34,24)); C.done(paper(95,.8,(('x',.5),('y',.333),('y',.667))))
    C.new('calendar',(212,200,170)); C.d.rectangle([0,0,668*S,150*S],fill=(40,72,60)); C.text(334,58,'MARCH',84,'Serif-Bold',(222,214,190),sp=6); C.text(334,122,'1974',40,'Serif-Bold',(222,214,190),sp=8); cw=92
    for i,t in enumerate(('MO','TU','WE','TH','FR','SA','SU')): C.text(58+i*cw,192,t,30,fill=(150,34,24) if i==6 else (60,50,42))
    for d in range(1,32): i=(d+3)%7; j=(d+3)//7; C.text(58+i*cw,262+j*104,'%d'%d,54,'Serif-Bold',(150,34,24) if i==6 else (46,40,36))
    x,y=58+5*cw,262+1*104; C.line([(x+52*math.cos(t)*(1+.03*math.sin(3*t)),y+44*math.sin(t)-2) for t in np.linspace(.3,6.9,60)],4.2,(60,58,70)); C.text(334,866,'WE WISH YOU CALM WATER',26,'Serif-Italic',(60,50,42)); C.done(paper(99,.95,(('y',.5),)))
    C.new('numbers',(206,196,166)); C.text(340,44,'LINE 9',44,fill=(60,50,42)); C.line([(30,80),(650,80)],2.4,(100,80,60))
    for i,(a,b) in enumerate((('exchange','0'),('station','2'),('boatyard','5'),('ferry','7'),('hotel','11'),('doctor','14'))): write(C,a,50,140+i*66,19,(52,48,58),200+i); write(C,b,470,140+i*66,20,(52,48,58),220+i); C.line([(40,150+i*66),(640,150+i*66)],1.,(150,130,104))
    C.done(paper(103,.9)); T=(('BOAT PAINT','GREEN  5 KG',(40,84,56)),('VARNISH','FOR OUTSIDE',(132,88,30)),('TAR','FOR HULLS',(26,24,24)),('WHITE LEAD','IN OIL',(150,146,134)),('LINSEED OIL','BOILED',(150,112,40)),('TURPENTINE','KEEP FROM FIRE',(150,40,28)),('MACHINE OIL','S.A.E. 30',(24,52,96)),('PETROL','NO OPEN FIRE',(160,34,24)),('NAILS','60 MM',(92,70,50)),('GREASE','FOR AXLES',(70,62,54)))
    for i,(a,b,c) in enumerate(T): C.new('lab%d'%i,(208,198,170)); C.d.rectangle([0,0,400*S,70*S],fill=c); C.d.rectangle([0,214*S,400*S,250*S],fill=c); C.text(200,122,a,50 if len(a)<10 else 44,'Sans-Bold',c if sum(c)<330 else (60,56,50)); C.text(200,178,b,30,'Sans-Regular',(50,44,38)); C.text(200,36,('BOAT','BOAT','BOAT','BOAT','OIL','DANGER','ENGINE','DANGER','IRON','ENGINE')[i],36,fill=(216,206,180),sp=6); C.done(paper(140+i,.95))
    C.save('papers')
    # ---- webs: grey threads that carry dust, the older the thicker
    D=np.zeros((N,N),np.float32)
    def thread(L,P,w,k): P=np.asarray(P,np.float32); [cv2.line(L,tuple(int(v) for v in a*16),tuple(int(v) for v in b*16),float(k*g.uniform(.75,1.1)),max(int(round(w*g.uniform(.7,1.5))),1),cv2.LINE_AA,4) for a,b in zip(P[:-1],P[1:])]
    def sag(a,b,s,n=9): a,b=np.asarray(a,float),np.asarray(b,float); t=np.linspace(0,1,n)[:,None]; return a+(b-a)*t+np.array([0,1.])*s*4*t*(1-t)
    def knot(L,k,r0=.7,r1=1.9): ys,xs=np.nonzero(L>.45); [cv2.circle(L,(int(xs[i])*16,int(ys[i])*16),int(g.uniform(r0,r1)*16),float(g.uniform(.7,1.)),-1,cv2.LINE_AA,4) for i in g.integers(len(xs),size=k)]          # dust sits on the threads
    for q in range(4):
        L=np.zeros((1024,1024),np.float32)
        if q in(0,1):                                                               # a net in a corner: spokes from the upper left corner, threads that sag between them
            m=13 if q==0 else 9; an=np.sort(np.linspace(.02,1.55,m)+g.normal(0,.03,m)); R=[g.uniform(.80,1.0)*1000/max(math.cos(a-.785)**.5,.7)*.86 for a in an]; tip=[(R[i]*math.cos(an[i]),R[i]*math.sin(an[i])) for i in range(m)]; [thread(L,sag((0,0),t,g.uniform(2,16)),1.2,.95) for t in tip]; f=.10
            while f<.98:
                for i in range(m-1):
                    if g.random()<(.10+.35*f): continue
                    a=np.array(tip[i])*f*g.uniform(.985,1.015); b=np.array(tip[i+1])*f*g.uniform(.985,1.015); mid=-(a+b)*.5*.045; t=np.linspace(0,1,8)[:,None]; thread(L,a+(b-a)*t+mid*4*t*(1-t)*(1+.5*f),1. if g.random()<.9 else 1.9,.80)
                f+=g.uniform(.030,.052)
            for _ in range(16): x=g.uniform(60,800); y=g.uniform(40,600); thread(L,sag((x,y),(x+g.normal(0,60),y+g.uniform(40,240)),0)+g.normal(0,3,(9,2)),1.2,.85)
        elif q==2:                                                                  # hanging threads full of dust
            for i in range(38):
                a=(g.uniform(20,1000),4); b=(np.clip(a[0]+g.normal(0,260),10,1014),4+g.uniform(0,10)); s=g.uniform(60,640)*(abs(b[0]-a[0])/500+.35); thread(L,sag(a,b,min(s,900)*.9,24)+g.normal(0,1.2,(24,2)),g.choice([.8,1.,1.6]),g.uniform(.75,1.))
            for i in range(24): x=g.uniform(40,980); thread(L,np.stack([x+np.cumsum(g.normal(0,5,14)),np.linspace(4,g.uniform(120,760)*g.uniform(.4,1.),14)],1),g.choice([.8,1.2,2.]),g.uniform(.75,1.))
        else:                                                                       # an old sheet, torn
            for i in range(620): a=np.array([g.uniform(-60,1084),g.uniform(-60,1084)]); an=g.normal(.35,.55)+(1.4 if g.random()<.35 else 0); l=g.uniform(60,420); b=a+l*np.array([math.cos(an),math.sin(an)]); thread(L,sag(a,b,g.uniform(-.02,.07)*l,12),1.,g.uniform(.45,1.))
            for i in range(14): a=np.array([g.uniform(0,1024),g.uniform(0,1024)]); an=g.uniform(0,3.1); b=a+g.uniform(200,700)*np.array([math.cos(an),math.sin(an)]); thread(L,sag(a,b,g.uniform(0,40),18),1.8,1.)
            n=fbm(1024,1024,5,5,.6,77); L*=np.clip((n-.40)*9,0,1)
        knot(L,60 if q!=2 else 160); D[(q//2)*1024:(q//2)*1024+1024,(q%2)*1024:(q%2)*1024+1024]=np.clip(L,0,1)
    Image.fromarray((D*255).astype(np.uint8)).save(OUT+'webs.png'); print('drawn webs',flush=True)
    # ---- the flywheel at full speed: how much of every circle between hub and rim its six spokes cover, shared by two layers
    q=(np.arange(256)+.5)/256; q=np.clip((q-.01)/.98,0,1); r=.040+.216*q; f=q; b=.021-.006*f+.008*np.clip((f-.85)/.15,0,1)**2+.008*np.clip((.15-f)/.15,0,1)**2; c=np.clip(6*2*b/(2*math.pi*r),0,.96); Image.fromarray((np.repeat((1-np.sqrt(1-c))[None],16,0)*255).astype(np.uint8)).save(OUT+'blur.png'); print('drawn blur',flush=True)
