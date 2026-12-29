"""pictures for the insides of the cars, all drawn here: scales, displays, signs of the switches, grain of moulded plastic. python st_cars_art.py -> assets/tx/st_cars_*.png"""
import sys,os,math; sys.dont_write_bytecode=True; import numpy as np; from PIL import Image,ImageDraw,ImageFont,ImageFilter
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; T=B+'assets/tx/'; I_='/usr/share/fonts/opentype/inter/Inter-%s.otf'; D_='/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf'
F=lambda px,w='Medium':ImageFont.truetype(I_%w if '-' not in w and w not in('',) else D_%w,int(px))
class Pic:
    """drawn twice as large: colour by day and light by night, on the same places. Millimetres, middle of the figure at 0"""
    def __init__(s,w,h,bg=(10,10,11)): s.w,s.h=w,h; s.c=Image.new('RGB',(w*2,h*2),bg); s.l=Image.new('RGB',(w*2,h*2),(0,0,0)); s.d=ImageDraw.Draw(s.c); s.e=ImageDraw.Draw(s.l); s.o=(0,0); s.k=1.
    def at(s,x,y,k): s.o=(x*2,y*2); s.k=k*2; return s
    def p(s,x,y): return(s.o[0]+x*s.k,s.o[1]-y*s.k)
    def each(s,col,lit): return[(s.d,col)]+([(s.e,lit)] if lit else [])
    def line(s,a,b,w,col,lit=None): [d.line([s.p(*a),s.p(*b)],fill=c,width=max(1,int(round(w*s.k)))) for d,c in s.each(col,lit)]
    def text(s,x,y,t,h,col,lit=None,font='Medium',anchor='mm'): f=F(h*s.k*1.38,font); [d.text(s.p(x,y),t,fill=c,font=f,anchor=anchor) for d,c in s.each(col,lit)]
    def ring(s,x,y,r,w,col,lit=None): [d.ellipse([s.p(x-r,y+r),s.p(x+r,y-r)],outline=c,width=max(1,int(w*s.k))) for d,c in s.each(col,lit)]
    def disc(s,x,y,r,col,lit=None): [d.ellipse([s.p(x-r,y+r),s.p(x+r,y-r)],fill=c) for d,c in s.each(col,lit)]
    def arc(s,x,y,r,a,b,w,col,lit=None): [d.arc([s.p(x-r,y+r),s.p(x+r,y-r)],a-90,b-90,fill=c,width=max(1,int(w*s.k))) for d,c in s.each(col,lit)]
    def rect(s,x0,y0,x1,y1,r,col=None,lit=None,out=None,w=.3): [d.rounded_rectangle([s.p(min(x0,x1),max(y0,y1)),s.p(max(x0,x1),min(y0,y1))],r*s.k,fill=c,outline=out,width=max(1,int(w*s.k))) for d,c in s.each(col,lit)]
    def poly(s,P,col,lit=None): [d.polygon([s.p(*q) for q in P],fill=c) for d,c in s.each(col,lit)]
    def save(s,name,grain=2.):
        c=s.c.resize((s.w,s.h),Image.LANCZOS); a=np.asarray(c).astype(float); g=np.random.RandomState(4).normal(0,grain,a.shape[:2]); a=np.clip(a+g[...,None]*(a.mean(2,keepdims=True)/255*.8+.25),0,255); Image.fromarray(a.astype(np.uint8)).save(T+name+'.png'); s.l.resize((s.w,s.h),Image.LANCZOS).save(T+name+'_lit.png')
def scale(q,r,a0,a1,lo,hi,big,small,W,LT,num=None,every=1,tb=4.6,ts=2.6,nr=None,nh=4.4,red=None,font='Medium',wb=.62,ws=.32,fmt='%d'):
    """a round scale from the angle a0 (value lo) to a1 (hi), degrees from straight up, clockwise"""
    an=lambda v:math.radians(a0+(a1-a0)*(v-lo)/(hi-lo)); n=int(round((hi-lo)/small))
    for i in range(n+1):
        v=lo+i*small; b=abs(v/big-round(v/big))<1e-6; a=an(v); e=(math.sin(a),math.cos(a)); t=tb if b else ts; R_=red is not None and v>=red-1e-6; c,l=((205,40,28),(255,40,20)) if R_ else (W,LT); q.line((e[0]*r,e[1]*r),(e[0]*(r-t),e[1]*(r-t)),wb if b else ws,c,l)
        if b and num is not None and int(round((v-lo)/big))%every==0: m=nr or r-t-nh*1.15; q.text(e[0]*m,e[1]*m,fmt%(v*num),nh,W,LT,font)
def icons(q,x,y,k,n,col,lit):
    """signs of switches and lamps, about 2 units large"""
    X=lambda P:[(x+a*k,y+b*k) for a,b in P]; ln=lambda P,w=.17:[q.line(a,b,w*k,col,lit) for a,b in zip(X(P)[:-1],X(P)[1:])]; ds=lambda a,b,r:q.disc(x+a*k,y+b*k,r*k,col,lit); rg=lambda a,b,r,w=.17:q.ring(x+a*k,y+b*k,r*k,w*k,col,lit)
    if n in('beam','low','fog'): q.poly(X([(-.1,.7),(-.1,-.7),(-.6,-.6),(-.95,-.25),(-.95,.25),(-.6,.6)]),col,lit); [ln([(.15,b),(1.,b-(.25 if n!='beam' else 0))]) for b in(-.55,-.18,.18,.55)]
    elif n=='left': q.poly(X([(-1,0),(-.1,.75),(-.1,.32),(.9,.32),(.9,-.32),(-.1,-.32),(-.1,-.75)]),col,lit)
    elif n=='right': q.poly(X([(1,0),(.1,.75),(.1,.32),(-.9,.32),(-.9,-.32),(.1,-.32),(.1,-.75)]),col,lit)
    elif n=='oil': ln([(-.95,.25),(-.6,.25),(-.6,-.35),(.35,-.35),(.95,.35)]); ln([(-.6,.1),(.1,.1),(.45,.0),(.9,.4)]); ds(1.02,-.05,.13)
    elif n=='battery': ln([(-.85,.4),(.85,.4),(.85,-.55),(-.85,-.55),(-.85,.4)]); ln([(-.55,.4),(-.55,.62),(-.25,.62)]); ln([(.55,.4),(.55,.62),(.25,.62)]); ln([(-.6,0),(-.2,0)]); ln([(.2,0),(.6,0)]); ln([(.4,.2),(.4,-.2)])
    elif n=='brake': rg(0,0,.62); q.text(x,y,'!',.75*k,col,lit,'Bold'); q.arc(x,y,.92*k,50,130,.16*k,col,lit); q.arc(x,y,.92*k,230,310,.16*k,col,lit)
    elif n=='engine': ln([(-.9,.2),(-.9,-.35),(-.55,-.35),(-.4,-.55),(.45,-.55),(.6,-.3),(.9,-.3),(.9,.35),(.6,.35),(.45,.5),(-.35,.5),(-.55,.2),(-.9,.2)]); ln([(-.25,.75),(.35,.75)]); ln([(.05,.5),(.05,.75)])
    elif n=='belt': ds(.05,.62,.26); ln([(-.35,-.8),(-.3,.0),(.4,.0),(.45,-.8)],.2); ln([(.45,.3),(-.45,-.6)],.14)
    elif n=='temp': ln([(0,.85),(0,-.2)],.2); ds(0,-.35,.28); ln([(0,.6),(.35,.6)]); ln([(0,.25),(.35,.25)]); ln([(-.95,-.75),(-.6,-.6),(-.3,-.78),(0,-.65),(.3,-.78),(.6,-.6),(.95,-.75)],.13)
    elif n=='fuel': ln([(-.6,-.8),(-.6,.75),(.25,.75),(.25,-.8),(-.75,-.8)]); ln([(-.4,.45),(.05,.45)],.3); ln([(.25,.1),(.55,.1),(.55,-.45),(.8,-.45),(.8,.3),(.5,.65)],.14)
    elif n=='hazard': ln([(0,.85),(-.95,-.7),(.95,-.7),(0,.85)],.2); ln([(0,.35),(-.48,-.42),(.48,-.42),(0,.35)],.14)
    elif n in('heat','front'): w=.9; ln([(-w,.5),(-.6,.75),(.6,.75),(w,.5),(.7,-.7),(-.7,-.7),(-w,.5)]) if n=='front' else ln([(-.9,.7),(.9,.7),(.9,-.7),(-.9,-.7),(-.9,.7)]); [ln([(a,-.45),(a+.12,-.15),(a-.12,.15),(a,.45)],.13) for a in(-.4,0,.4)]
    elif n=='fan': [ln([(0,0),(.55*math.cos(a)-.2*math.sin(a),.55*math.sin(a)+.2*math.cos(a)),(.85*math.cos(a+.5),.85*math.sin(a+.5)),(.7*math.cos(a),.7*math.sin(a)),(0,0)],.2) for a in(.5,2.07,3.64,5.21)]
    elif n=='snow': [ln([(-.85*math.cos(a),-.85*math.sin(a)),(.85*math.cos(a),.85*math.sin(a))],.13) for a in(math.pi/6,math.pi/2,5*math.pi/6)]; [ln([(.6*math.cos(a+.3),.6*math.sin(a+.3)),(.42*math.cos(a),.42*math.sin(a)),(.6*math.cos(a-.3),.6*math.sin(a-.3))],.1) for a in np.arange(6)*math.pi/3+math.pi/6]
    elif n=='wiper': ln([(-.95,.1),(-.6,.55),(0,.72),(.6,.55),(.95,.1)],.13); ln([(0,-.8),(-.45,.45)],.18); ln([(-.35,-.8),(.35,-.8)],.18)
    elif n=='horn': q.poly(X([(-.8,.18),(-.2,.18),(.6,.6),(.6,-.6),(-.2,-.18),(-.8,-.18)]),col,lit); q.arc(x-.2*k,y,1.1*k,60,120,.12*k,col,lit)
    elif n=='seat': ln([(-.4,.8),(-.2,-.3),(.6,-.3)],.34); ln([(-.1,-.65),(.6,-.65)],.12)
    elif n=='door': ln([(-.7,-.8),(-.7,.8),(.7,.8),(.7,-.8),(-.7,-.8)]); ln([(0,.8),(0,-.8)]); ln([(-.25,.1),(-.25,-.1)],.2); ln([(.25,.1),(.25,-.1)],.2)
    elif n=='kneel': ln([(-.9,.5),(.9,.5),(.9,-.2),(-.9,-.2),(-.9,.5)]); ds(-.5,-.4,.2); ds(.5,-.4,.2); ln([(-.9,-.8),(.9,-.8)],.12)
    elif n=='lock': ln([(-.55,.0),(.55,.0),(.55,-.75),(-.55,-.75),(-.55,.0)],.2); q.arc(x,y+.1*k,.42*k,-90,90,.16*k,col,lit)
    elif n=='lamp': ds(0,.1,.32); [ln([(.5*math.cos(a),.1+.5*math.sin(a)),(.8*math.cos(a),.1+.8*math.sin(a))],.12) for a in np.arange(8)*math.pi/4]
def coupe():
    """2048 x 2048. Upper part: the instruments, 330 x 116 mm at 6.2 dots per mm; below it radio, climate, switches"""
    q=Pic(2048,2048); k=6.2; W,LT=(228,230,232),(255,214,170); G=(120,122,126); q.at(1024,360,k); q.rect(-165,58,165,-58,2,(9,9,10))
    for sx,(lo,hi,big,small,num,un,red) in((-1,(0,240,20,5,1,'km/h',None)),(1,(0,7,1,.25,1,'x1000/min',6.5))):
        q.at(1024+sx*88*k,360,k); q.disc(0,0,53,(15,15,16)); q.ring(0,0,53,.9,(58,59,62)); q.disc(0,0,31,(11,11,12)); q.ring(0,0,31,.35,(44,45,48)); scale(q,50,-125,125,lo,hi,big,small,W,LT,num,1,5.2,3.,nr=38.6 if sx<0 else 38.,nh=4.5 if sx<0 else 6.2,red=red,font='SemiBold'); q.text(0,16,un,2.7,(170,172,176),(190,160,128))
        if red: q.arc(0,0,48.6,125*(6.5*2/7-1),125,2.,(150,26,20),(150,14,8))
        q.at(1024+sx*88*k,360+30*k,k)                                                   # the small scale below: fuel, temperature. Its needle turns about the point 30 mm below the middle
        q.disc(0,2,14.5,(13,13,14)); [q.line((13*math.sin(a),13*math.cos(a)),((9.6 if j%2==0 else 11)*math.sin(a),(9.6 if j%2==0 else 11)*math.cos(a)),.55 if j%2==0 else .3,(205,40,28) if (j==0 and sx<0) or (j==4 and sx>0) else W,(255,40,20) if (j==0 and sx<0) or (j==4 and sx>0) else LT) for j,a in enumerate(np.radians(np.linspace(-60,60,5)))]; [q.text(x_,y_,t,2.9,W,LT,'SemiBold') for x_,y_,t in((-14.6,3.4,'0' if sx<0 else 'C'),(14.6,3.4,'1' if sx<0 else 'H'))]; icons(q,0,-6.4,2.3,'fuel' if sx<0 else 'temp',G,(150,126,100))
    q.at(1024,360,k); D=(255,170,92); q.rect(-24,20,24,-34,2.,(6,6,7),(5,3,2)); q.line((-20,4),(20,4),.25,(90,60,36),(120,74,36)); q.text(-20,-2,'D',3.4,(200,136,76),D,'Bold','lm'); q.text(20,-2,'+16.5 °C',3.4,(200,136,76),D,'Medium','rm'); q.text(-20,-10,'Trip',3.,(150,104,60),(170,106,54),'Medium','lm'); q.text(20,-10,'212.4 km',3.4,(200,136,76),D,'Medium','rm'); q.text(-20,-17,'Total',3.,(150,104,60),(170,106,54),'Medium','lm'); q.text(20,-17,'118 046 km',3.4,(200,136,76),D,'Medium','rm'); q.text(-20,-26,'Range',3.,(150,104,60),(170,106,54),'Medium','lm'); q.text(20,-26,'340 km',3.4,(200,136,76),D,'Medium','rm')
    icons(q,-34,49,3.1,'left',(30,58,36),None); icons(q,34,49,3.1,'right',(30,58,36),None)
    for i,(n,c) in enumerate((('beam',(30,44,80)),('oil',(74,22,18)),('battery',(74,22,18)),('brake',(74,22,18)),('engine',(84,56,14)),('belt',(74,22,18)),('fog',(30,58,36)))): icons(q,-21+i*7,31 if i%2 else 41,2.3,n,c,None)
    # radio 180 x 66 mm at y 800..1210
    q.at(600,1010,k); q.rect(-90,33,90,-33,2.5,(12,12,13)); q.rect(-52,28,52,-14,1.4,(6,7,9),(8,12,18)); Bl=(150,196,232); BL=(150,205,255); q.text(-47,20,'FM 2',4.4,Bl,BL,'SemiBold','lm'); q.text(0,7,'98.4 MHz',9.,Bl,BL,'SemiBold'); q.text(0,-6,'Valley Radio',4.6,(120,158,190),(110,150,190),'Medium'); [q.line((-46+i*2.4,-11.5),(-46+i*2.4,-11.5+(1+i*.35 if i<8 else .5)),1.2,(120,158,190),(110,150,190)) for i in range(12)]
    for i,t in enumerate('123456'): x=-45+i*18; q.rect(x-7.6,-18.5,x+7.6,-28,1.,(20,20,21),None,(38,38,40)); q.text(x,-23.2,t,4.2,(196,198,200),(210,176,140),'SemiBold')
    for i,(x,y,t) in enumerate(((-68,-24,'CD'),(68,-24,'AUX'))): q.text(x,y,t,3.4,(196,198,200),(210,176,140),'SemiBold')
    # climate 180 x 58 mm
    q.at(600,1460,k); q.rect(-90,29,90,-29,2.5,(14,14,15)); S=(200,202,205); SL=(215,180,142)
    for x in(-58,0,58):
        for j in range(15 if x else 7): a=math.radians(-130+260*j/(14 if x else 6)); f=j/(14 if x else 6); c=S if x==0 or x>0 else (int(60+170*f),70,int(210-160*f)); q.line((x+22*math.sin(a),22*math.cos(a)),(x+(24.6)*math.sin(a),24.6*math.cos(a)),.8,c,SL if x>=0 else (int(60+195*f),60,int(255-215*f)))
    [q.text(24*math.sin(a)*1.12,24*math.cos(a)*1.1,str(j),3.,S,SL) for j,a in enumerate(np.radians(-130+260*np.arange(7)/6)) if 0<j<6]; icons(q,-29,-19,3.4,'front',S,SL); icons(q,29,-19,3.4,'snow',S,SL); icons(q,82,18,3.,'fan',S,SL); icons(q,-82,18,3.,'heat',S,SL)
    # signs of switches: every one in a field of 160 dots
    for i,n in enumerate(('hazard','lock','front','heat','fog','low','lamp','seat','wiper','horn','fan','snow')): q.at(1330+(i%4)*180,860+(i//4)*180,60); icons(q,0,0,1.,n,(205,46,34) if n=='hazard' else S,(255,50,30) if n=='hazard' else SL)
    q.at(1400,1420,k); q.text(0,0,'R  1  3  5',4.,S,SL); 
    for j,(x,y,t) in enumerate(((-12,7,'1'),(0,7,'3'),(12,7,'5'),(-12,-7,'2'),(0,-7,'4'),(12,-7,'6'),(-24,7,'R'))): q.at(1500,1620,10); q.text(x,y,t,4.4,(225,226,228),(200,170,130),'Bold'); q.line((x,2.6 if y>0 else -2.6),(x,0),.7,(225,226,228),(200,170,130))
    q.line((-24,0),(12,0),.7,(225,226,228),(200,170,130)); q.line((-24,2.6),(-24,0),.7,(225,226,228),(200,170,130)); q.at(300,1850,8); q.text(0,0,'AIRBAG',4.6,(150,152,155),None,'SemiBold'); q.at(800,1850,8); q.text(0,0,'A  I  R    B  A  G',3.,(70,71,73),None,'Medium'); q.save('st_cars_coupe')
def jeep():
    """2048 x 1024: the large dial (0 to 120 km/h, 100 mm), three small ones (52 mm), signs. Cream print on black enamel, a little yellowed"""
    q=Pic(2048,1024,(12,12,12)); W,LT=(214,204,172),(214,226,120); k=9.4; q.at(490,500,k); q.disc(0,0,50,(16,16,16)); scale(q,47,-130,130,0,120,20,5,W,LT,1,1,6.2,3.6,nr=33,nh=6.4,font='-Bold',wb=1.,ws=.5); q.text(0,15,'km/h',4.,W,LT,'-Bold'); q.rect(-14.5,-13,14.5,-20.5,.6,(28,26,22),None,(70,66,54)); [q.text(-11.6+i*5.8,-16.9,c,5.2,(222,214,186) if i<4 else (30,28,24),None,'-Bold') if i<4 else (q.rect(-11.6+i*5.8-2.7,-13.5,-11.6+i*5.8+2.7,-20,.2,(210,204,180)),q.text(-11.6+i*5.8,-16.9,c,5.2,(30,28,24),None,'-Bold')) for i,c in enumerate('83174')]; q.disc(0,-33,2.6,(40,56,92)); q.disc(-10,-31,2.2,(40,80,46)); q.disc(10,-31,2.2,(100,30,22))
    for j,(t,a,b,c,ic) in enumerate((('FUEL','E','1/2','F','fuel'),('TEMP','40','80','120','temp'),('OIL','0','3','6','oil'))):
        q.at(1210+(j%2)*560,260+(j//2)*500,9.4); q.disc(0,0,26,(16,16,16)); scale(q,23.5,-60,60,0,4,2,1,W,LT,None,tb=4.6,ts=2.8,wb=1.1,ws=.6); [q.text(14.4*math.sin(u)*1.0,14.4*math.cos(u)+(0 if v!='1/2' else .5),v,3.8,W,LT,'-Bold') for u,v in zip(np.radians((-60,0,60)),(a,b,c))]; q.text(0,-12.5,t,3.8,W,LT,'-Bold'); (q.arc(0,0,22.6,38,60,1.8,(150,34,24),(130,20,10)) if t=='TEMP' else q.arc(0,0,22.6,-60,-44,1.8,(150,34,24),(130,20,10)))
    for i,n in enumerate(('low','wiper','heat','horn','lamp','fan')): q.at(1560+(i%3)*160,680+(i//3)*170,52); icons(q,0,0,1.,n,W,None)
    q.save('st_cars_jeep',5.)
def paper():
    """2048 x 2048: things to read: newspaper of the valley, delivery slip, map of the line for the bus, notices"""
    q=Pic(2048,2048,(196,190,174)); K=(44,42,40); q.at(0,0,1.); r=np.random.RandomState(7)
    def col(x,y,w,n,h=13,c=(74,71,66)):
        for i in range(n):
            u=x
            while u<x+w*(1 if (i+1)%7 else .55): l=r.uniform(10,44); l=min(l,x+w-u); q.line((u,-(y+i*h)),(u+l,-(y+i*h)),h*.42,(c[0]+r.randint(-14,14),)*3); u+=l+5
    q.text(512,-70,'THE VALLEY NEWS',64,K,None,'ExtraBold'); q.line((30,-125),(994,-125),4,K); q.text(512,-148,'Saturday     No. 41     2.40',17,K); q.line((30,-170),(994,-170),2,K); q.text(40,-222,'Who remembers',50,K,None,'Bold','lm'); q.text(40,-282,'the mail carriage?',50,K,None,'Bold','lm'); col(40,335,290,46); col(360,335,290,20); q.rect(360,-610,985,-930,1,(120,116,108)); [q.poly([(360+a,-930),(360+a+r.uniform(70,160),-700-r.uniform(0,80)),(360+a+r.uniform(170,300),-930)],(int(70+r.uniform(0,50)),)*3) for a in np.linspace(0,330,7)]; q.line((360,-905),(985,-880),5,(38,38,38)); [q.rect(520+i*88,-862,602+i*88,-892,3,(52,52,52)) for i in range(4)]; col(690,335,290,20); q.text(690,-225,'Milk prices',28,K,None,'Bold','lm'); q.text(690,-262,'rise again',28,K,None,'Bold','lm')
    q.at(1080,0,1.); q.rect(0,-20,930,-640,2,(226,222,206)); q.text(40,-70,'DELIVERY',40,(40,48,90),None,'Bold','lm'); q.text(890,-70,'No. 0417',30,(150,40,34),None,'SemiBold','rm'); [q.line((40,-y),(890,-y),2,(120,130,170)) for y in range(130,600,58)]; [q.text(50,-y,t,26,(40,44,70),None,'MediumItalic','lm') for y,t in((160,'12  bread, large'),(218,'40  rolls'),(276,' 6  apple cake'),(334,' 4  milk, 5 l'),(450,'for: Sunday, the station'))]; q.text(880,-160,'x',26,(40,44,70),None,'MediumItalic','rm')
    q.at(0,1060,1.); q.rect(20,-10,2028,-500,6,(236,236,230)); q.text(60,-60,'Line 12',54,(30,30,32),None,'Bold','lm'); X=np.linspace(130,1560,6); q.line((130,-270),(1560,-270),16,(214,150,10)); [(q.disc(x,-270,20,(30,30,32)),q.disc(x,-270,12,(240,240,236)),) for x in X]
    for x,t in zip(X,('Grauholz Hotel','Village, quay','Canyon turning','Fishing houses','Old signal house','End of the road')): i=Image.new('L',(620,90),0); ImageDraw.Draw(i).text((4,45),t,fill=255,font=F(56,'Medium'),anchor='lm'); i=i.rotate(42,expand=True,resample=Image.BICUBIC); q.c.paste((34,34,36),(int(x*2)+4,2*(1060+240)-i.height),i)
    q.text(60,-440,'Trains and boats: change at Village, quay',30,(70,70,74),None,'Medium','lm')
    q.at(0,1600,1.); q.rect(20,-10,640,-420,6,(214,40,30)); q.text(330,-150,'STOP',120,(250,248,240),None,'ExtraBold'); q.text(330,-320,'press to get off',50,(250,248,240)); q.at(680,1600,1.); q.rect(10,-10,640,-420,6,(238,238,232)); q.text(40,-70,'Please',44,K,None,'Bold','lm'); [q.text(40,-y,t,34,K,None,'Medium','lm') for y,t in((140,'hold on while the bus moves'),(195,'keep the door free'),(250,'do not speak to the driver'),(305,'while driving'))]; q.at(1360,1600,1.); q.rect(10,-10,640,-420,6,(20,60,120)); q.text(330,-90,'Seats for those',44,(245,245,240),None,'SemiBold'); q.text(330,-150,'who need them',44,(245,245,240),None,'SemiBold'); icons(q,330,-290,80,'seat',(245,245,240),None); q.save('st_cars_paper',5.)
def bus():
    """2048 x 1536: the desk of the bus"""
    q=Pic(2048,1536); W,LT=(232,232,230),(180,226,255); k=7.2
    for j,(x,lo,hi,big,small,num,un,red) in enumerate(((-66,0,100,10,5,1,'km/h',None),(66,0,30,5,1,1,'x100/min',22))):
        q.at(1024+x*9,430,k); q.disc(0,0,56,(14,14,15)); q.ring(0,0,56,1.2,(70,71,74)); scale(q,52,-125,125,lo,hi,big,small,W,LT,num,1,5.6,3.2,nr=39.5,nh=5.2,red=red,font='SemiBold'); q.text(0,17,un,3.2,(180,182,186),(120,160,190)); q.rect(-16,-14,16,-23,1,(8,12,10),(6,12,10)); q.text(0,-18.4,'284 619' if j==0 else '11 208 h',4.2,(130,190,160),(120,230,180),'Medium')
    for j,(y,a,b,ic) in enumerate(((-1,'0','1','fuel'),(1,'0','10','brake'))): q.at(1024,430+y*29*k,k); q.disc(0,0,25,(14,14,15)); q.ring(0,0,25,.8,(70,71,74)); scale(q,22,-60,60,0,4,2,1,W,LT,None,tb=4.,ts=2.6); q.text(-12,2,a,3.4,W,LT,'SemiBold'); q.text(12,2,b,3.4,W,LT,'SemiBold'); icons(q,0,-9,3.2,ic,(150,152,156),(100,130,150))
    for i,n in enumerate(('door','door','kneel','hazard','lamp','lamp','heat','fan','front','wiper','horn','fog','low','beam','lock','seat')): q.at(120+(i%8)*240,980+(i//8)*180,58); icons(q,0,0,1.,n,(214,60,40) if n=='hazard' else W,(255,60,30) if n=='hazard' else LT)
    q.at(1240,1370,5.); q.rect(-90,30,90,-30,2,(226,226,220)); q.text(0,16,'Tickets',12,(24,60,120),None,'Bold'); [q.text(-80,-y,t,6.4,(40,40,44),None,'Medium','lm') for y,t in((2,'1 zone'),(12,'2 zones'),(22,'whole line'))]; [q.text(80,-y,t,6.4,(40,40,44),None,'Medium','rm') for y,t in((2,'3.20'),(12,'4.60'),(22,'7.80'))]; q.save('st_cars_bus')
STOPS=('Grauholz Hotel','Village, quay','Canyon turning','Old signal house','Fishing houses','End of the road','Not in service')            # the order of Routes::stop_names in core/gl_traffic.h
HI=74                                                                                   # dots from the foot to the head of a digit; a cell is 63 x 100 dots, that of the colon 28 x 100
def cell(row,i): return(50+i*86+(1010 if row==1 else 0),(752,752,862)[row])                 # middle of a glyph: row 0 orange (instruments), 1 blue (radio), 2 green (bus); i 0 to 9, 10 the colon
def stop_at(i): return(510+(i%2)*1026,470+(i//2)*62) if i<6 else(1500,862)
def show():
    """2048 x 1024: what changes while one drives. Above the display of the bus (620 x 130 mm at 3.2 dots per mm), below it the names of the stops (500 x 28 mm at 2 dots per mm), then the digits of the clocks"""
    q=Pic(2048,1024,(0,0,0)); G0,G1,Cg,CL=(20,34,30),(16,40,34),(150,226,196),(130,255,210); q.at(1024,214,3.2); q.rect(-313,66.5,313,-66.5,1,G0,G1)
    q.text(-296,0,'12',62,Cg,CL,'Bold','lm'); q.line((-196,46),(-196,-46),1.6,(70,110,96),(56,110,92)); q.text(-178,38,'Next stop',17,Cg,CL,'Medium','lm'); q.text(-178,-46,'Lake road, village and hotel',12,(110,170,148),(90,180,150),'Medium','lm')
    for i,n in enumerate(STOPS): x,y=stop_at(i); q.at(x,y,2.); q.rect(-254,15,254,-15,0,G0,G1); q.text(-250,0,n,21,Cg,CL,'Bold','lm')
    for row,(a,b,c,d) in enumerate((((6,6,7),(5,3,2),(200,136,76),(255,170,92)),((6,7,9),(8,12,18),(150,196,232),(150,205,255)),(G0,G1,Cg,CL))):
        for i in range(11): x,y=cell(row,i); q.at(x,y,1.); w=36 if i<10 else 18; q.rect(-w,54,w,-54,0,a,b); q.text(0,0,str(i) if i<10 else ':',HI,c,d,'Bold' if row==2 else 'SemiBold')
    q.save('st_cars_show')
def grain():
    """moulded grain of dashboards: closed cells of .8 to 2 mm with fine valleys. 2048 dots for 256 mm, repeats"""
    from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter as gf; r=np.random.RandomState(3); n=2048; S=256.; N=21000; p=r.uniform(0,S,(N,2)); y,x=np.mgrid[0:n,0:n]*(S/n); w=lambda s,k:gf(r.normal(size=(n,n)),k,mode='wrap')*s*k*3.5; X=np.stack([(x+w(.55,14)+w(.25,5)),(y+w(.55,14)+w(.25,5))],-1).reshape(-1,2)%S; h=0
    for f,(m,a) in enumerate(((N,1.),(N*3,.35))):
        p=r.uniform(0,S,(m,2)); t=cKDTree(p,boxsize=S); d,_=t.query(X,k=2); e=d[:,1]-d[:,0]; h=h+a*np.clip(e/.34,0,1)**.7
    h=gf(h.reshape(n,n),1.1,mode='wrap'); h=(h-h.min())/np.ptp(h); Image.fromarray((h*255).astype(np.uint8)).save(T+'st_cars_grain.png')
    c=np.zeros((512,512)); g=np.arange(512)%32; u,v=np.meshgrid(g,g); 
    for ox,oy in((8,8),(24,24)): c=np.maximum(c,np.clip((6.2-np.hypot(u-ox,v-oy))/1.6,0,1))
    Image.fromarray(((1-c)*255).astype(np.uint8)).save(T+'st_cars_holes.png')
if __name__=='__main__':
    os.makedirs(T,exist_ok=True); [f() for f in(coupe,jeep,bus,show,paper,grain)]; print('pictures',[(f,os.path.getsize(T+f)//1000) for f in sorted(os.listdir(T)) if f.startswith('st_cars_')])
