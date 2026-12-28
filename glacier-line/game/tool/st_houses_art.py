"""the pictures of the houses: photographs of the valley on Ruedi's wall (made from our own pictures of it), the papers in his room, the cards of the bakery, the carpet, the dial of the clock
venv/bin/python st_houses_art.py   writes assets/tx/st_houses_*.png   (st_houses.py calls it when a picture is missing or older than this script)"""
import sys,os,math; sys.dont_write_bytecode=True; B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; import numpy as np,cv2; from PIL import Image,ImageDraw,ImageFont,ImageFilter
OUT=B+'assets/tx/st_houses_'; F='/usr/share/fonts/'; import glob
def font(n,px): p=glob.glob(F+'**/'+n,recursive=True); assert p,n; return ImageFont.truetype(p[0],int(px))
SER,SEB,SEI='LiberationSerif-Regular.ttf','LiberationSerif-Bold.ttf','LiberationSerif-Italic.ttf'; SAN,SAB='LiberationSans-Regular.ttf','LiberationSans-Bold.ttf'
r=np.random.default_rng(74)
def cloud(h,w,cell,o=4):
    a=np.zeros((h,w),np.float32); k=1.
    for _ in range(o): n=max(int(max(h,w)/cell),2)+3; a+=k*cv2.resize(r.normal(0,1,(n,n)).astype(np.float32),(max(h,w),)*2,interpolation=cv2.INTER_CUBIC)[:h,:w]; k*=.5; cell=max(cell/2,1.5)
    return a/1.4
def sheet(w,h,col,old=1.):
    """old paper: clouds, fibres, browner towards the edges"""
    a=cloud(h,w,min(w,h)/3)*.018*old+cloud(h,w,7,2)*.010; y,x=np.mgrid[:h,:w]; d=np.minimum(np.minimum(x,w-1-x),np.minimum(y,h-1-y))/min(w,h); e=(np.exp(-d/.02)*.12+np.exp(-d/.10)*.07)*old; im=np.array(col,np.float32)[None,None]*(1+a[...,None]); im*=1-e[...,None]*np.array([.6,1.,1.5],np.float32); return Image.fromarray(im.clip(0,255).astype(np.uint8))
def text(im,xy,t,f,px,col=(38,32,28),anchor='mm',gap=0): 
    d=ImageDraw.Draw(im)
    if not gap: d.text(xy,t,font=font(f,px),fill=col,anchor=anchor); return
    q=font(f,px); w=sum(q.getlength(c)+gap for c in t)-gap; x=xy[0]-w/2
    for c in t: d.text((x,xy[1]),c,font=q,fill=col,anchor='lm'); x+=q.getlength(c)+gap
def arc(cx,cy,rx,ry,a,b,n=0): n=n or max(int(abs(b-a)/12),4); t=np.radians(np.linspace(a,b,n+1)); return [(cx+rx*math.cos(q),cy+ry*math.sin(q)) for q in t]
def _glyphs():
    """letters as a draughtsman draws them with one pen: strokes in units of a tenth of a capital, and the width"""
    o=lambda x,r=2.75:arc(x,3.3,r,3.3,90,450,24); G={'A':([[(0,0),(3.5,10),(7,0)],[(1.2,3.4),(5.8,3.4)]],7),'B':([[(0,0),(0,10),(3.6,10)]+arc(3.6,7.6,2.4,2.4,90,-90)+[(0,5.2)],[(0,5.2),(3.8,5.2)]+arc(3.8,2.6,2.7,2.6,90,-90)+[(0,0)]],6.5),'C':([arc(3.7,5,3.7,5,48,312,24)],6.4),'D':([[(0,0),(0,10),(2.4,10)]+arc(2.4,5,4.3,5,90,-90,20)+[(0,0)]],6.7),'E':([[(5.4,10),(0,10),(0,0),(5.4,0)],[(0,5.2),(4.5,5.2)]],5.4),'F':([[(5.4,10),(0,10),(0,0)],[(0,5.2),(4.5,5.2)]],5.2),'G':([arc(3.8,5,3.8,5,48,322,24)+[(7,4.6),(4.4,4.6)]],7),'H':([[(0,0),(0,10)],[(6.4,0),(6.4,10)],[(0,5.2),(6.4,5.2)]],6.4),'I':([[(0,0),(0,10)]],.2),'J':([[(4,10),(4,2.4)]+arc(2,2.4,2,2.4,0,-170)],4),'K':([[(0,0),(0,10)],[(6,10),(0,3.6)],[(2.2,5.9),(6.2,0)]],6.2),'L':([[(0,10),(0,0),(5.2,0)]],5.2),'M':([[(0,0),(0,10),(4,3),(8,10),(8,0)]],8),'N':([[(0,0),(0,10),(6.4,0),(6.4,10)]],6.4),'O':([arc(3.8,5,3.8,5,90,450,32)],7.6),'P':([[(0,0),(0,10),(3.4,10)]+arc(3.4,7.2,2.8,2.8,90,-90)+[(0,4.4)]],6.2),'Q':([arc(3.8,5,3.8,5,90,450,32),[(4.6,2.4),(7.4,-.4)]],7.6),'R':([[(0,0),(0,10),(3.4,10)]+arc(3.4,7.2,2.8,2.8,90,-90)+[(0,4.4)],[(3.2,4.4),(6.4,0)]],6.4),'S':([arc(3.1,7.5,2.9,2.5,35,270,18)+arc(3.1,2.5,3.1,2.5,90,-145,18)],6.2),'T':([[(0,10),(6.4,10)],[(3.2,10),(3.2,0)]],6.4),'U':([[(0,10),(0,3.2)]+arc(3.2,3.2,3.2,3.2,180,360)+[(6.4,10)]],6.4),'V':([[(0,10),(3.4,0),(6.8,10)]],6.8),'W':([[(0,10),(2.4,0),(5,8),(7.6,0),(10,10)]],10),'X':([[(0,0),(6.2,10)],[(0,10),(6.2,0)]],6.2),'Y':([[(0,10),(3.2,4.8),(6.4,10)],[(3.2,4.8),(3.2,0)]],6.4),'Z':([[(0,10),(6,10),(0,0),(6,0)]],6),
    'a':([o(2.7),[(5.4,6.6),(5.4,0)]],5.4),'b':([[(0,10),(0,0)],o(2.8)],5.6),'c':([arc(2.8,3.3,2.8,3.3,48,312,16)],4.8),'d':([o(2.7),[(5.5,10),(5.5,0)]],5.5),'e':([[(.05,3.5),(5.45,3.5)]+arc(2.75,3.3,2.75,3.3,6,318,20)],5.4),'f':([arc(3.4,8,1.8,2,75,180)+[(1.6,0)],[(0,6.4),(3.4,6.4)]],3.4),'g':([o(2.7),[(5.4,6.6),(5.4,-.8)]+arc(2.8,-.8,2.6,2.2,0,-150)],5.4),'h':([[(0,10),(0,0)],[(0,4)]+arc(2.5,4,2.5,2.6,180,0)+[(5,0)]],5),'i':([[(0,6.6),(0,0)],[(0,9.1),(0,9.3)]],.2),'j':([[(1.6,6.6),(1.6,-1)]+arc(0,-1,1.6,1.9,0,-100),[(1.6,9.1),(1.6,9.3)]],1.8),'k':([[(0,10),(0,0)],[(4.6,6.6),(0,2.4)],[(1.8,4),(4.9,0)]],4.9),'l':([[(0,10),(0,0)]],.2),'m':([[(0,6.6),(0,0)],[(0,4.4)]+arc(2.1,4.4,2.1,2.2,180,0)+[(4.2,0)],[(4.2,4.4)]+arc(6.3,4.4,2.1,2.2,180,0)+[(8.4,0)]],8.4),'n':([[(0,6.6),(0,0)],[(0,4.1)]+arc(2.5,4.1,2.5,2.5,180,0)+[(5,0)]],5),'o':([o(2.8)],5.6),'p':([[(0,6.6),(0,-3)],o(2.8)],5.6),'q':([o(2.7),[(5.5,6.6),(5.5,-3)]],5.5),'r':([[(0,6.6),(0,0)],[(0,3.9)]+arc(2.4,3.9,2.4,2.7,180,65)],3.2),'s':([arc(2.3,4.95,2.1,1.65,35,270,12)+arc(2.3,1.65,2.3,1.65,90,-145,12)],4.6),'t':([[(1.5,9),(1.5,1.6)]+arc(3.1,1.6,1.6,1.6,180,285),[(0,6.4),(3.6,6.4)]],3.6),'u':([[(0,6.6),(0,2.5)]+arc(2.5,2.5,2.5,2.5,180,360),[(5,6.6),(5,0)]],5),'v':([[(0,6.6),(2.6,0),(5.2,6.6)]],5.2),'w':([[(0,6.6),(1.9,0),(3.9,5.6),(5.9,0),(7.8,6.6)]],7.8),'x':([[(0,0),(4.8,6.6)],[(0,6.6),(4.8,0)]],4.8),'y':([[(0,6.6),(2.7,0)],[(5.2,6.6),(1.6,-3)]],5.2),'z':([[(0,6.6),(4.6,6.6),(0,0),(4.6,0)]],4.6),
    '0':([arc(3,5,3,5,90,450,32)],6),'1':([[(0,7.4),(2.4,10),(2.4,0)]],3.),'2':([arc(2.95,7.15,2.75,2.85,165,-32,16)+[(0,0),(6,0)]],6),'3':([arc(2.8,7.55,2.5,2.45,150,-90,16)+arc(2.8,2.6,3.,2.6,88,-150,18)],5.8),'4':([[(4.2,0),(4.2,10),(0,3),(6,3)]],6),'5':([[(5.4,10),(1,10),(.55,5.5)]+arc(2.75,3.2,3.05,3.2,130,-148,18)],5.9),'6':([[(4.9,10),(2.4,7.5),(.5,4.6)]+arc(3,3,2.95,3,155,515,28)],6),'7':([[(0,10),(6,10),(2,0)]],6),'8':([arc(3,7.55,2.4,2.45,270,630,24),arc(3,2.6,3,2.6,90,450,28)],6),'9':([[(1.1,0),(3.6,2.5),(5.5,5.4)]+arc(3,7,2.95,3,-25,335,28)],6),
    '.':([[(.1,0),(.1,.9)]],.6),',':([[(.3,.2),(-.3,-1.7)]],.5),':':([[(0,.6),(0,1.3)],[(0,5.2),(0,5.9)]],.3),'-':([[(0,4.2),(3.6,4.2)]],3.6),'/':([[(0,-1),(4.4,10.6)]],4.4),'!':([[(0,10),(0,3)],[(0,0),(0,.2)]],.3),'?':([arc(2.3,7.6,2.3,2.4,170,-60,14)+[(2.3,3.2)],[(2.3,0),(2.3,.2)]],4.6),"'":([[(0,10),(0,7.8)]],.3),'(':([arc(3,4.4,3,6.4,130,230)],1.6),')':([arc(-1.4,4.4,3,6.4,50,-50)],1.6),'+':([[(0,4.2),(4.6,4.2)],[(2.3,1.9),(2.3,6.5)]],4.6),' ':([],3.0)}
    return G
GLYPH=_glyphs()
def lettering(t,px,face='pen',thick=0.,seed=0):
    """a line of text as a mask. px = height of a capital; gives the mask, the place of the baseline, where the text begins and how long it is"""
    if face in('sans','bold'):
        from PIL import Image,ImageDraw,ImageFont; F='/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf'%('Bold' if face=='bold' else 'Regular'); f=ImageFont.truetype(F,max(int(round(px/.729)),4)); w=int(f.getlength(t)); p=int(px)+6; im=Image.new('L',(w+2*p,int(px*1.6)+2*p),0); ImageDraw.Draw(im).text((p,p+int(px*1.2)),t,font=f,fill=255,anchor='ls'); return np.array(im),p+int(px*1.2),p,w
    k=px/10.; r=np.random.default_rng(seed+len(t)*13+sum(map(ord,t))); L=[]; x=0.; gap=2.3 if face=='pen' else 1.25
    for c in t:
        S,w=GLYPH.get(c,GLYPH['?']); dx,dy,an,sc=(0,0,0,1) if face=='pen' else (r.normal(0,.12),r.normal(0,.28),r.normal(0,.035),r.uniform(.92,1.07))
        for q in S:
            q=np.array(q,float)
            if face=='hand':
                n=len(q); d=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]; u=np.linspace(0,d[-1],max(int(d[-1]/.7),2)); q=np.stack([np.interp(u,d,q[:,0]),np.interp(u,d,q[:,1])],1); q=np.array([np.convolve(np.pad(q[:,i],2,'edge'),[.1,.2,.4,.2,.1],'valid') for i in(0,1)]).T; low=q[:,1]*np.where((q[:,1]>0)&(q[:,1]<6.7),.86,1.); q=np.stack([q[:,0]*.84,low],1)*sc; q+=np.stack([np.interp(u,np.linspace(0,max(u[-1],.1),4),r.normal(0,.20,4)) for _ in(0,1)],1); q=np.stack([q[:,0]*math.cos(an)-q[:,1]*math.sin(an)+q[:,1]*.30+dx,q[:,0]*math.sin(an)+q[:,1]*math.cos(an)+dy],1)
            L.append(q*k+[x*k,0])
        x+=(w*(.84 if face=='hand' else 1.)+gap*(1. if face=='pen' else r.uniform(.8,1.3))) if c!=' ' else 5.4 if face=='pen' else 4.2
    W=max((x-gap)*k,1); p=int(px*.5)+8; M=np.zeros((int(px*1.7)+2*p,int(W+px*.4)+2*p),np.uint8); b=p+int(px*1.2); tk=max(int(round(thick)),1); cv2.polylines(M,[np.round((q*[1,-1]+[p,b])*16).astype(np.int32) for q in L],False,255,tk,cv2.LINE_AA,4); return M,b,p,W
def hand(im,xy,t,px,col=(36,40,78),th=2,seed=1):
    """handwriting with a pen; xy = left end of the baseline + a third of a letter"""
    M,b,p,W=lettering(t,px*2.,'hand',th*2.,seed); m=cv2.resize(M,None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA); im.paste(Image.new('RGB',(m.shape[1],m.shape[0]),col),(int(xy[0]-p/2),int(xy[1]-b/2)),Image.fromarray(m))
def photo(src,box,size,mode,fade=.5,grain=7.):
    """a crop of one of our own pictures of the valley as an old print with a white border"""
    i=cv2.imread(B+'out/'+src+'.jpg')[box[1]:box[3],box[0]:box[2]]; w,h=size; b=int(min(w,h)*.045); i=cv2.resize(i,(w-2*b,h-2*b),interpolation=cv2.INTER_AREA).astype(np.float32); i=cv2.GaussianBlur(i,(0,0),1.1)
    if mode=='sepia': g=cv2.cvtColor(i.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)/255; g=np.clip((g-.06)*1.15,0,1)**.92; i=(np.stack([.10+.66*g,.135+.735*g,.18+.755*g],-1)*255)
    else: g=i.mean(-1,keepdims=True); i=g+(i-g)*(1-fade*.45); i=i/255; i=.09+.83*i; i=i*np.array([.88,.97,1.06],np.float32)*255
    h2,w2=i.shape[:2]; y,x=np.mgrid[:h2,:w2]; v=1-.20*(((x/w2-.5)**2+(y/h2-.5)**2)*2); i=i*v[...,None]*(1+.03*cloud(h2,w2,w2/2)[...,None])+cv2.GaussianBlur(r.normal(0,1,(h2,w2)).astype(np.float32),(0,0),.8)[...,None]*grain; p=np.array(sheet(w,h,(236,229,210),1.2))[...,::-1].copy(); p[b:b+h2,b:b+w2]=i.clip(0,255); return Image.fromarray(p[...,::-1])
def photos():
    A=Image.new('RGB',(1536,1024),(200,190,170)); L=[('glacier-line-bridge-4k',(300,250,3500,2100),'col'),('glacier-line-stream-4k',(860,150,2660,1210),'sepia'),('glacier-line-village-4k',(2150,60,3840,1000),'sepia'),('glacier-line-bridge-4k',(2560,480,3560,1100),'sepia'),('glacier-line-village-4k',(0,60,1500,960),'col'),('glacier-line-stream-4k',(1500,1100,3000,2040),'col')]
    for i,(s,b,m) in enumerate(L): A.paste(photo(s,b,(512,512) if 0 else (512,360),m),((i%3)*512,(i//3)*512)); t=[None,None,None,None,None,None][i]
    # the lower strips: 512 x 152 of mount with a line in pencil
    for i,t in enumerate(['The bridge, June 1986','From the stream','The church, 1958','Above the gorge','From the station road','Low water, 1991']): c=sheet(512,152,(214,203,176),1.); hand(c,(120,88),t,27,(92,88,84),1.6,seed=i); A.paste(c,((i%3)*512,(i//3)*512+360))
    A.save(OUT+'photos.png')
def dial():
    n=512; k=4; N=n*k; im=Image.new('RGB',(N,N),(238,231,212)); d=ImageDraw.Draw(im); c=N/2; P=lambda a,q:(c+q*N/2*math.sin(a),c-q*N/2*math.cos(a)); ink=(26,24,24)
    for q,w in((.965,5),(.885,5)): d.ellipse([c-q*c,c-q*c,c+q*c,c+q*c],outline=ink,width=w)
    for i in range(60): a=i*math.pi/30; d.line([P(a,.885),P(a,.965)],fill=ink,width=26 if i%5==0 else 9)
    for i,t in enumerate('XII I II III IIII V VI VII VIII IX X XI'.split()):
        a=i*math.pi/6; f=font(SEB,N*.125); w=int(f.getlength(t))+20; m=Image.new('L',(w,int(N*.15)),0); ImageDraw.Draw(m).text((w/2,N*.075),t,font=f,fill=255,anchor='mm'); m=m.resize((int(w*.78),m.size[1])).rotate(-math.degrees(a),expand=True,resample=Image.BICUBIC); x,y=P(a,.735); im.paste(Image.new('RGB',m.size,ink),(int(x-m.size[0]/2),int(y-m.size[1]/2)),m)
    f=np.array(im.resize((n,n),Image.LANCZOS),np.float32); f*=1+.03*cloud(n,n,170)[...,None]; y,x=np.mgrid[:n,:n]; q=np.hypot(x-n/2,y-n/2)/(n/2); f*=(1-.12*np.clip(q-.6,0,1)[...,None]*np.array([.6,1,1.6])); Image.fromarray(f.clip(0,255).astype(np.uint8)).save(OUT+'dial.png')
CARDS={}
def papers():
    A=Image.new('RGB',(2048,2048),(222,212,188)); at=lambda n,im,x,y:(A.paste(im,(x,y)),CARDS.__setitem__(n,(x/2048,1-(y+im.size[1])/2048,(x+im.size[0])/2048,1-y/2048)))
    # envelope: front, never opened, and its back with the flap
    e=sheet(700,350,(232,221,194),1.5); d=ImageDraw.Draw(e); hand(e,(232,196),'Ruedi',74,(34,36,66),3.4,seed=9); q=np.array(e,np.float32); q*=1-.10*np.clip(cloud(350,700,120),0,1)[...,None]*np.array([.5,1,1.6]); at('envelope',Image.fromarray(q.clip(0,255).astype(np.uint8)),0,0)
    e=sheet(700,350,(229,218,190),1.5); s=Image.new('L',(700,350),0); ImageDraw.Draw(s).polygon([(0,0),(700,0),(372,196),(328,196)],fill=255); q=np.array(e,np.float32); m=np.array(s.filter(ImageFilter.GaussianBlur(3)),np.float32)/255; sh=np.roll(m,5,0)-m; q*=1-.55*np.clip(sh,0,1)[...,None]; q*=(1+.02*m[...,None]); at('envelope_back',Image.fromarray(q.clip(0,255).astype(np.uint8)),0,360)
    # framed paper of the railway
    c=sheet(620,800,(226,214,184),1.3); d=ImageDraw.Draw(c); d.rectangle([34,34,586,766],outline=(96,62,40),width=5); d.rectangle([46,46,574,754],outline=(96,62,40),width=2)
    for x in(46,574):
        for y in(46,754): d.ellipse([x-13,y-13,x+13,y+13],fill=(226,214,184),outline=(96,62,40),width=3)
    text(c,(310,120),'THE GLACIER LINE',SEB,39,(70,30,24),gap=5); d.line([210,152,410,152],fill=(96,62,40),width=2); text(c,(310,212),'thanks',SEI,32); hand(c,(178,300),'Ruedi Zaugg',50,(30,30,50),2.6,seed=4); d.line([110,318,510,318],fill=(120,100,80),width=1)
    for i,t in enumerate(['signalman at the lake','for forty years of service','without one signal','passed at danger']): text(c,(310,380+i*42),t,SER,32)
    # a small signal, drawn
    d.line([310,690,310,566],fill=(50,44,40),width=7); d.polygon([(310,574),(400,548),(404,566),(312,594)],fill=(150,44,34)); d.ellipse([296,560,324,588],fill=(60,52,46)); d.rectangle([288,690,332,698],fill=(50,44,40)); at('paper40',c,710,0)
    # calendar of the health fund: a sheet of one month, days crossed out
    c=sheet(480,640,(236,230,214),.8); d=ImageDraw.Draw(c); d.rectangle([0,0,480,190],fill=(66,92,84)); 
    for i in range(3): d.polygon([(i*170-60,190),(i*170+70,60+20*i),(i*170+210,190)],fill=(120+18*i,140+12*i,134+10*i)); d.polygon([(i*170+36,96+16*i),(i*170+70,60+20*i),(i*170+106,96+16*i),(i*170+72,86+16*i)],fill=(232,232,228))
    text(c,(240,226),'JUNE',SAB,40,(150,40,32),gap=8)
    for i,t in enumerate('MTWTFSS'): text(c,(54+i*62,274),t,SAB,22,(90,84,78) if i<5 else (150,40,32))
    for k in range(30):
        i,j=(k+2)%7,(k+2)//7; x,y=54+i*62,322+j*62; text(c,(x,y),str(k+1),SAN,27,(44,42,40) if i<6 else (150,40,32))
        if k<13: a=r.normal(0,2,4); d.line([x-19+a[0],y+15+a[1],x+19+a[2],y-15+a[3]],fill=(40,52,110),width=3)
        if (k+2)%7==3: d.ellipse([x-24,y-23,x+24,y+23],outline=(40,52,110),width=2)
    at('calendar',c,1340,0)
    # the drawer: old wallpaper as lining, with the pale place where the envelope has lain for fifty years
    c=sheet(1000,520,(150,122,84),1.4); d=ImageDraw.Draw(c)
    for x in range(0,1000,50):
        d.line([x,0,x,520],fill=(133,104,70),width=3)
        for y in range(0,540,60): yy=y+(x//50%2)*30; d.ellipse([x+18,yy-7,x+32,yy+7],fill=(150,92,72)); d.line([x+25,yy+7,x+25,yy+24],fill=(110,112,72),width=3)
    q=np.array(c,np.float32); m=np.zeros((520,1000),np.float32); cv2.fillPoly(m,[np.array([[300,150],[668,132],[678,318],[310,336]])],1.); m=cv2.GaussianBlur(m,(0,0),3.5)[...,None]; q=q*(1-m)+(q*.66+np.array([204,182,140])*.34)*m; at('lining',Image.fromarray(q.clip(0,255).astype(np.uint8)),0,820)
    # plates and cards: letter boxes, bakery
    for i,(n,t) in enumerate((('box_ruedi','R. Zaugg'),('box_demir','H. Demir'),('box_hotel','Hotel Grauholz'))): c=sheet(300,90,(224,216,192),1.); text(c,(150,46),t,SAB if i==2 else SER,38 if i<2 else 34); at(n,c,1020+(i%3)*310,820)
    for i,(t,p) in enumerate((('Mountain loaf','6.40'),('Rye bread','5.80'),('Plait','7.20'),('Croissant','1.90'),('Nut cake','4.50'),('Rolls','1.20'))): c=sheet(300,190,(240,234,218),.6); hand(c,(24,82),t,36,(48,34,30),2.6,seed=20+i); text(c,(272,146),p,SAB,42,(120,32,26),anchor='rm'); at('card%d'%i,c,1020+(i%3)*310,920+(i//3)*200)
    # board on the pavement: chalk
    c=Image.fromarray((np.array([44,48,46])*(1+.10*cloud(700,460,150)[...,None]+.05*cloud(700,460,30)[...,None])+np.clip(cloud(700,460,90),0,2)[...,None]*7).clip(0,255).astype(np.uint8)); W_=(232,230,220)
    hand(c,(70,122),'Fresh',76,W_,4.,seed=2); hand(c,(70,214),'today',76,W_,4.,seed=3); d=ImageDraw.Draw(c); d.line([60,246,400,240],fill=(214,190,120),width=5)
    for i,t in enumerate(('warm bread','apple cake','nut rolls','soup at noon')): hand(c,(58,322+i*74),t,46,(226,222,206) if i%2 else (236,206,140),3.,seed=30+i)
    q=np.array(c,np.float32); q*=(.86+.20*np.clip(cloud(700,460,16),-1,1)*.6+.14)[...,None]; at('board',Image.fromarray(q.clip(0,255).astype(np.uint8)),0,1348)
    # opening hours, menu of the hotel, crossword of the paper
    c=sheet(420,560,(238,232,216),.7); text(c,(210,70),'BAKERY',SEB,54,(96,36,26),gap=6); text(c,(210,130),'G. Ferri',SEI,40)
    for i,(a,b) in enumerate((('Tuesday to Friday','6 - 12'),('and','14 - 18'),('Saturday','6 - 15'),('Sunday','7 - 11'),('Monday','closed'))): text(c,(38,220+i*58),a,SER,32,anchor='lm'); text(c,(384,220+i*58),b,SEB,32,anchor='rm')
    text(c,(210,520),'Ring twice if I am at the oven',SEI,27); at('hours',c,470,1348)
    c=sheet(420,600,(236,232,222),.4); text(c,(210,66),'GRAUHOLZ',SAB,42,(52,48,44),gap=8); d=ImageDraw.Draw(c); d.line([60,102,360,102],fill=(150,120,70),width=2)
    for i,(a,b) in enumerate((('Barley soup','14'),('Lake trout, butter, almonds','38'),('Venison, red cabbage','42'),('Cheese from the alp','18'),('Plum cake, warm','12'),('Wine of the slope, glass','9'))): text(c,(40,160+i*64),a,SER,27,anchor='lm'); text(c,(384,160+i*64),b,SER,27,anchor='rm')
    text(c,(210,560),'Terrace open until ten',SEI,26); at('menu',c,900,1348)
    c=sheet(560,680,(214,206,186),1.); d=ImageDraw.Draw(c); text(c,(280,44),'THE LAKE POST',SEB,46,gap=3); d.line([20,76,540,76],fill=(60,54,48),width=3)
    for k in range(3):
        x=22+k*176
        for j in range(60 if k<2 else 24): 
            if j%15==0: d.rectangle([x,92+j*9,x+int(r.integers(90,160)),100+j*9],fill=(58,52,48))
            else: d.line([x,96+j*9.4,x+int(r.integers(120,164)) if r.random()<.2 else x+164,96+j*9.4],fill=(128,120,108),width=3)
    for i in range(9):
        for j in range(9): d.rectangle([374+i*18,340+j*18,392+i*18,358+j*18],fill=(40,36,34) if r.random()<.22 else (228,222,206),outline=(70,64,58))
    im=photo('glacier-line-village-4k',(0,60,1500,960),(168,120),'sepia').convert('L').convert('RGB'); c.paste(im,(198,100)); at('news',c,1330,1348)
    A.save(OUT+'papers.png'); import json; json.dump(CARDS,open(B+'geo/st_houses_cards.json','w'))
def rug():
    """a hand-knotted carpet in red and blue, worn pale in the middle, and below it the woven table cloth"""
    w,h=768,1152; im=Image.new('RGB',(w,h),(112,26,22)); d=ImageDraw.Draw(im); bl,cr,go,gr=(26,34,58),(196,176,136),(158,104,44),(46,64,50)
    for a,c in((0,bl),(26,cr),(32,(112,26,22)),(52,cr),(56,bl),(128,cr),(133,(96,20,20))): d.rectangle([a,a,w-1-a,h-1-a],fill=c)
    def star(x,y,q,c1,c2): d.polygon([(x,y-q),(x+q*.32,y-q*.32),(x+q,y),(x+q*.32,y+q*.32),(x,y+q),(x-q*.32,y+q*.32),(x-q,y),(x-q*.32,y-q*.32)],fill=c1); d.rectangle([x-q*.3,y-q*.3,x+q*.3,y+q*.3],fill=c2)
    L=[(x,92) for x in np.linspace(92,w-92,8)]+[(x,h-92) for x in np.linspace(92,w-92,8)]+[(92,y) for y in np.linspace(92,h-92,13)[1:-1]]+[(w-92,y) for y in np.linspace(92,h-92,13)[1:-1]]
    for i,(x,y) in enumerate(L): star(x,y,30,cr if i%2 else go,(112,26,22))
    for q,c in((300,cr),(292,bl),(236,cr),(230,(112,26,22)),(150,go),(144,bl),(70,cr),(62,(112,26,22))): d.polygon([(w/2,h/2-q*1.35),(w/2+q*.8,h/2),(w/2,h/2+q*1.35),(w/2-q*.8,h/2)],fill=c)
    for sx in(-1,1):
        for sy in(-1,1): 
            star(w/2+sx*190,h/2+sy*330,54,bl,go); star(w/2+sx*120,h/2+sy*390,24,cr,bl); star(w/2+sx*205,h/2+sy*205,24,go,gr)
    for y in np.arange(h/2-230,h/2+231,115): star(w/2,y,30,cr,gr)
    q=np.array(im.resize((w//4,h//4),Image.BOX).resize((w,h),Image.NEAREST),np.float32); q=q*.75+np.array(im,np.float32)*.25; y,x=np.mgrid[:h,:w]; row=1+.10*np.sin(y*math.pi/2)[...,None]*1.+.05*r.normal(0,1,(h,1,1)); q*=row*(1+.10*r.normal(0,1,(h//2+1,w//2+1)).repeat(2,0).repeat(2,1)[:h,:w,None]); wear=np.exp(-(((x-w*.55)/w)**2*7+((y-h*.45)/h)**2*7))*np.clip(.5+.5*cloud(h,w,200),0,1); q=q*(1-.30*wear[...,None])+np.array([150,128,104])*.30*wear[...,None]; q*=1+.06*cloud(h,w,260)[...,None]
    Image.fromarray(q.clip(0,255).astype(np.uint8)).save(OUT+'rug.png')
if __name__=='__main__': photos(); dial(); papers(); rug(); print('pictures of the houses written')
