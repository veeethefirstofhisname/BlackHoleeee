"""the drawn sheet of the bus stops: timetable (left), notice of the railway (right), plan of the valley (below). st_signs_art.py draws it: assets/tx/st_signs_table.png, 2048 x 2048"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np; from PIL import Image,ImageDraw,ImageFont,ImageFilter
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; OUT=B+'assets/tx/st_signs_table.png'; FD='/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf'
F=lambda s,b=False:ImageFont.truetype(FD%('Bold' if b else 'Regular'),s)
def old(im,seed,yellow=(246,240,222),fade=.86):
    """paper that has hung in the light: yellow at the rim, a fold, spots of damp, ink that has faded"""
    g=np.random.default_rng(seed); a=np.asarray(im,float)/255; h,w=a.shape[:2]; n=lambda s:np.asarray(Image.fromarray((g.random((h//s+2,w//s+2))*255).astype(np.uint8)).resize((w,h),Image.BICUBIC),float)/255; y,x=np.mgrid[0:h,0:w]; e=np.minimum.reduce([x,w-x,y,h-y])/w; P=np.array(yellow)/255; a=1-(1-a)*fade*(.93+.14*n(40))[...,None]; r=np.clip(1-e/.09,0,1)*(.4+n(90))*.30+np.clip(n(170)-.66,0,1)*.45; a=a*P*(1-r[...,None]*np.array([.18,.30,.52])); d=np.exp(-((y-h*.5-3*np.sin(x/90))/1.6)**2)*.16+np.exp(-((y-h*.5-3)/9)**2)*.05; a=a*(1-d[...,None])*(1-.05*n(5)*n(3))[...,None]; return Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8))
def timetable():
    W,H=1016,1416; S=Image.new('RGB',(W,H),(255,)*3); d=ImageDraw.Draw(S); K=(20,20,24); Y=(222,160,20)
    d.rectangle((0,0,W,190),fill=Y); d.text((50,34),'LAKE BUS',font=F(74,True),fill=K); d.text((52,122),'Hotel  -  Village  -  Lake road  -  Fishing houses',font=F(34),fill=K); d.text((W-50,60),'12',font=F(110,True),fill=K,anchor='ra')
    st=[('Grauholz Hotel',0),('Village, quay',2),('Canyon turning',6),('Fishing houses',13),('Old signal house',21),('End of the road',33)]; T=[(6,12),(7,12),(9,12),(11,42),(13,12),(16,12),(17,12),(19,42)]
    def table(y,title,stops,off):
        d.text((50,y),title,font=F(36,True),fill=K); y+=58; cw=(W-100-330)/len(T)
        for i,(n,m) in enumerate(stops):
            if i%2==0: d.rectangle((50,y,W-50,y+49),fill=(238,234,222))
            d.text((60,y+9),n,font=F(27,i in(0,len(stops)-1)),fill=K)
            for j,(h,q) in enumerate(T): t=h*60+q+m+off; d.text((380+cw*(j+.5)+4,y+12),'%d.%02d'%(t//60,t%60),font=F(23),fill=K,anchor='ma')
            y+=49
        d.line((50,y,W-50,y),fill=K,width=3); return y
    y=table(240,'Hotel to the end of the road',st,-2); back=[(n,33-m) for n,m in st[::-1]]; y=table(y+60,'Back to the hotel',back,36)
    d.text((50,y+50),'On Sundays the first two buses do not run.',font=F(27),fill=K); d.text((50,y+92),'In snow the bus turns at the fishing houses.',font=F(27),fill=K); d.text((50,y+134),'Please raise your hand. The driver stops where he can.',font=F(27),fill=K); d.rectangle((50,y+200,W-50,y+300),outline=K,width=3); d.text((W/2,y+250),'Tickets from the driver. Have small coins ready.',font=F(30,True),fill=K,anchor='mm'); d.text((50,H-52),'Valid all year',font=F(22),fill=(90,90,90)); return S
def notice():
    W,H=1016,1416; S=Image.new('RGB',(W,H),(255,)*3); d=ImageDraw.Draw(S); K=(24,20,18); R=(150,28,20); d.rectangle((36,36,W-36,H-36),outline=K,width=6); d.rectangle((50,50,W-50,H-50),outline=K,width=2); m=W/2
    d.text((m,130),'GLACIER LINE',font=F(82,True),fill=R,anchor='mm'); d.line((180,200,W-180,200),fill=K,width=4); d.text((m,290),'LAST DAY',font=F(120,True),fill=K,anchor='mm'); d.text((m,392),'OF THE OLD LINE',font=F(68,True),fill=K,anchor='mm')
    y=500; n=np.arange(0,1.001,.02); P=[(110+800*t,760-130*np.sin(t*2.6)-60*t) for t in n]                          # the bridge, drawn with a few lines
    for i in range(7):
        x=170+i*112; top=690-34*np.sin(i/6*np.pi)*0; d.rectangle((x-13,640,x+13,860-40*abs(i-3)),fill=(70,64,58)); i<6 and d.pieslice((x+13,640,x+99,770),180,360,fill=(70,64,58)); i<6 and d.pieslice((x+22,656,x+90,770),180,360,fill=(255,)*3)
    d.rectangle((120,606,W-120,644),fill=(70,64,58)); d.rectangle((300,560,430,606),fill=R); [d.rectangle((444+k*128,566,560+k*128,606),fill=R) for k in range(3)]; [d.rectangle((458+k*128+q*26,574,476+k*128+q*26,590),fill=(255,)*3) for k in range(3) for q in range(4)]
    for i,t in enumerate(('The last train over the great bridge','runs today.','','From tomorrow all trains','go through the new tunnel.','','The lake bus runs as before.')): d.text((m,930+i*52),t,font=F(40,i==1),fill=K,anchor='mm')
    d.text((m,1310),'Thank you for travelling with us.',font=F(34),fill=K,anchor='mm'); return S
def plan():
    """the valley from above, north to the right, drawn from the data of the game"""
    from lines import read; k=2; W,H=2032*k,600*k; X=lambda p:np.c_[(p[:,1]+700)/5200*W,(p[:,0]+760)/(5200*H/W)*H]
    q=np.load(B+'game/valley/lakes2.npz')['big']; yy,xx=np.mgrid[0:H,0:W]; gx=((xx/W*5200-700+2600)/2).astype(int); gy=((yy/H*(5200*H/W)-760+3600)/2).astype(int); w=q[np.clip(gx,0,q.shape[0]-1),np.clip(gy,0,q.shape[1]-1)]
    S=np.where(w[...,None],(150,190,205),(214,221,196)).astype(np.uint8); S=Image.fromarray(S).filter(ImageFilter.GaussianBlur(3)); d=ImageDraw.Draw(S)
    for n,c,b in(('road_forest',(236,226,200),6),('road_gorge',(252,250,242),12),('road_east',(252,250,242),12),('lane_water',(252,250,242),12),('road_corner',(252,250,242),12),('road_west',(252,250,242),12),('road_hill',(252,250,242),9),('path_view',(150,60,40),5),('path_trail',(150,60,40),5)): p=[tuple(a) for a in X(read(n)[1][::5])]; d.line(p,fill=(96,92,84),width=b+6,joint='curve'); d.line(p,fill=c,width=b,joint='curve')
    p=[tuple(a) for a in X(read('rail')[1][::5])]; d.line(p,fill=(30,30,34),width=11,joint='curve'); a=read('rail')[1][::60]; a=[(X(a[i:i+1])[0],X(a[i+1:i+2])[0]) for i in range(len(a)-1)]; [d.line((*(b+np.array([-(c-b)[1],(c-b)[0]])/max(np.hypot(*(c-b)),1)*13),*(b-np.array([-(c-b)[1],(c-b)[0]])/max(np.hypot(*(c-b)),1)*13)),fill=(30,30,34),width=5) for b,c in a]
    for t,p in(('Lake',(300,3600)),('Village',(-150,2620)),('Station',(-420,2330)),('Great bridge',(190,60)),('Farm',(-330,520))): c=X(np.array([p],float))[0]; d.text(tuple(c),t,font=F(74,True),fill=(30,40,60),anchor='mm',stroke_width=6,stroke_fill=(226,230,210))
    d.rectangle((0,0,W-1,H-1),outline=(30,30,30),width=12); return S.resize((W//k,H//k),Image.LANCZOS)
def draw():
    S=Image.new('RGB',(2048,2048),(235,228,206)); S.paste(old(timetable(),3),(4,4)); S.paste(old(notice(),5,(240,226,190),.90),(1028,4)); S.paste(old(plan(),7,(248,244,228),.80),(8,1440)); S.filter(ImageFilter.GaussianBlur(.5)).save(OUT); return S
UV=dict(table=(4,4,1020,1420),notice=(1028,4,2044,1420),plan=(8,1440,2040,2040))
def uv(n): a,b,c,d=UV[n]; return a/2048,1-d/2048,c/2048,1-b/2048                       # u0 v0 u1 v1, v upwards
if __name__=='__main__': draw()
