"""prints the hiking map the passengers unfold: real heights around Lake Brienz, drawn like a Swiss walking map; and its back"""
import numpy as np,rasterio,cv2,heapq
from PIL import Image,ImageDraw,ImageFont
R=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; L='/usr/share/fonts/truetype/liberation/Liberation'; font=lambda s,k='Sans-Regular':ImageFont.truetype(L+k+'.ttf',s); g=np.random.default_rng(4)
lon0,lon1=7.840,8.160; W,H=2400,1697; my=(lon1-lon0)*76350/W; lat1=46.808; lat0=lat1-H*my/111200; print('m per pixel',round(my,2),'south edge',round(lat0,3))
T=[]
for e in(7,8):
    with rasterio.open(R+f'geo/dem_N46_00_E00{e}.tif') as d: T.append(d.read(1).astype(np.float32))
Z=np.concatenate(T,1); ny,nx=Z.shape; X,Y=np.meshgrid(np.linspace(lon0,lon1,W),np.linspace(lat1,lat0,H)); z=cv2.remap(Z,((X-7)/2*nx).astype(np.float32),((47-Y)*ny).astype(np.float32),cv2.INTER_CUBIC); del Z,T
raw=z; z=cv2.GaussianBlur(z,(0,0),2.2); gx,gy=np.gradient(z,axis=1)/my,np.gradient(z,axis=0)/my; sl=np.hypot(gx,gy); n=np.stack([-gx,gy,np.ones_like(z)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); sh=np.clip(n@np.array([-.52,.52,.68]),0,1)
fl=cv2.morphologyEx((np.abs(raw-np.median(raw[(raw>560)&(raw<568)]))<1.2).astype(np.uint8),cv2.MORPH_OPEN,np.ones((9,9))); nl,lab,st,_=cv2.connectedComponentsWithStats(fl); lk=(lab==1+st[1:,4].argmax()).astype(np.uint8); lk=cv2.morphologyEx(lk,cv2.MORPH_CLOSE,np.ones((25,25))); lk=(cv2.GaussianBlur(lk.astype(np.float32),(0,0),4)>.5); print('lake share',lk.mean().round(3))
nz=sum(cv2.resize(g.normal(0,1,(H//k+2,W//k+2)).astype(np.float32),(W,H),interpolation=cv2.INTER_CUBIC)*a for k,a in((90,1.),(38,.6),(16,.4))); wood=((z<1820+nz*60)&(sl>.20)&(nz>-.55))|((z<1700)&(nz>1.05)); wood=cv2.GaussianBlur(wood.astype(np.float32),(0,0),2.2)>.5
rock=(sl>.95)&(z>1500); c=np.full((H,W,3),(252,250,241),np.float32); c[z>1900]=(247,246,240); c[wood]=(205,226,184); c=c*(1-.55*np.clip((.62-sh)/.62,0,1)[...,None]*[.72,.70,.52])+np.clip((sh-.75)/.25,0,1)[...,None]*[6,5,-14]
hat=((np.abs((X*0+np.arange(W)[None]*.0)+((np.arange(H)[:,None]+np.arange(W)[None]*.35+nz*9)%7)-3.5)<.9)&rock); c[hat]=c[hat]*.62+np.array([110,104,100])*.38
def lines(st_,w,col,a):
    q=z/st_; f=np.abs(q-np.round(q)); k=np.hypot(np.gradient(q,axis=1),np.gradient(q,axis=0)); m=np.clip(1.15-f/np.maximum(k,1e-4)/w,0,1)*a; m[lk]=0; global c; c=c*(1-m[...,None])+np.array(col)*m[...,None]
lines(50.,.62,(196,146,98),.62); lines(250.,1.05,(172,112,62),.85)
dl=cv2.distanceTransform(lk.astype(np.uint8),cv2.DIST_L2,5); w_=np.clip(dl/150,0,1)[...,None]; c=np.where(lk[...,None],np.array([176,216,238])*(1-w_)+np.array([134,190,224])*w_,c)
for q in(28,62,104): m=np.clip(1.3-np.abs(dl-q),0,1)[...,None]*.45*lk[...,None]; c=c*(1-m)+np.array([92,152,198])*m
im=Image.fromarray(np.uint8(np.clip(c,0,255))); d=ImageDraw.Draw(im); P=lambda la,lo:((lo-lon0)/(lon1-lon0)*W,(lat1-la)/(lat1-lat0)*H)
edge=cv2.findContours(lk.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]; d.line([tuple(p[0]) for p in max(edge,key=len)[::3]],fill=(52,116,170),width=4)
s_=4; zc=cv2.resize(z,(W//s_,H//s_),interpolation=cv2.INTER_AREA); lc=cv2.dilate(cv2.resize(lk.astype(np.uint8),(W//s_,H//s_),interpolation=cv2.INTER_NEAREST),np.ones((5,5))); hh,ww=zc.shape
gz=np.hypot(np.gradient(zc,axis=1),np.gradient(zc,axis=0))/(my*s_)
def way(a,b,steep,up=0.):
    """cheapest way over the ground from a to b"""
    from skimage.graph import route_through_array
    a,b=[tuple(int(np.clip(v/s_,0,m-1)) for v,m in zip(P(*p)[::-1],(hh,ww))) for p in(a,b)]; k=1+(gz*steep*.75)**2+(60.*(lc>0))+np.maximum(0,up*np.maximum(0,zc-600)/100); k=np.maximum(k+(np.maximum(0,2100-zc)/160 if up<0 else 0),.2); q=np.array(route_through_array(k,a,b,fully_connected=True,geometric=True)[0],float)[:,::-1]*s_; m=np.ones(7)/7; o=q.copy()
    for i in(0,1): o[:,i]=np.convolve(np.pad(q[:,i],3,mode='edge'),m,'valid')
    return [tuple(v) for v in o]
T=dict(Brienz=(46.7545,8.0385),Interlaken=(46.6865,7.8650),Iseltwald=(46.7105,7.9650),Oberried=(46.7375,7.9640),Niederried=(46.7195,7.9320),Ringgenberg=(46.7030,7.8960),Meiringen=(46.7275,8.1500),Axalp=(46.7190,8.0420),Schwanden=(46.7625,8.0580),Brienzwiler=(46.7510,8.1020),Bönigen=(46.6870,7.8940),Giessbach=(46.7345,8.0230))
def road(p,w,fill,case,cw=3): d.line(p,fill=case,width=w+cw*2,joint='curve'); d.line(p,fill=fill,width=w,joint='curve')
north=way(T['Interlaken'],T['Ringgenberg'],14)+way(T['Ringgenberg'],T['Niederried'],14)+way(T['Niederried'],T['Oberried'],14)+way(T['Oberried'],T['Brienz'],14); east=way(T['Brienz'],T['Brienzwiler'],14)+way(T['Brienzwiler'],T['Meiringen'],14); south=way(T['Interlaken'],T['Bönigen'],14)+way(T['Bönigen'],T['Iseltwald'],14)+way(T['Iseltwald'],T['Giessbach'],12); up=way(T['Brienz'],T['Axalp'],9)
road(up,5,(255,250,214),(96,92,88)); road(way(T['Brienz'],T['Schwanden'],9),5,(255,250,214),(96,92,88)); road(south,8,(250,214,92),(96,82,60)); road(north+east,9,(250,196,72),(96,76,50))
rail=[(x+9,y-15) for x,y in north+east]; d.line(rail,fill=(28,28,30),width=8,joint='curve'); 
for i in range(0,len(rail)-3,6): d.line(rail[i:i+3],fill=(255,255,255),width=4)
for a,b in(('Brienz',(46.7870,8.0465)),('Axalp',(46.6765,7.9990)),('Iseltwald',(46.6765,7.9990)),('Oberried',(46.7425,7.9285)),('Giessbach',(46.6860,8.0790)),('Schwanden',(46.7870,8.0465)),('Niederried',(46.7425,7.9285)),('Meiringen',(46.6860,8.0790)),('Bönigen',(46.6530,7.9050))):
    p=way(T[a],b,3.2)
    for i in range(0,len(p)-3,7): d.line(p[i:i+5],fill=(206,30,40),width=5)
p=way((46.7870,8.0465),(46.7425,7.9285),2.4,-.4)
for i in range(0,len(p)-3,7): d.line(p[i:i+5],fill=(206,30,40),width=5)
for k,(la,lo) in T.items():
    x,y=P(la,lo); big=k in('Brienz','Interlaken','Meiringen')
    for _ in range(90 if big else 34): a,b=g.normal(0,46 if big else 22),g.normal(0,20 if big else 11); X_,Y_=int(np.clip(x+a,0,W-1)),int(np.clip(y+b,0,H-1)); lk[Y_,X_] or d.rectangle((x+a-3,y+b-3,x+a+4,y+b+3),fill=(40,38,40))
    f=font(50 if big else 34,'Sans-Bold' if big else 'Sans-Regular'); d.text((x+14,y-(74 if big else 56)),k,font=f,fill=(18,18,20),stroke_width=4,stroke_fill=(252,250,241))
for k,la,lo,h in(('Brienzer Rothorn',46.7870,8.0465,2350),('Faulhorn',46.6765,7.9990,2681),('Schwarzhorn',46.6860,8.0790,2928),('Augstmatthorn',46.7425,7.9285,2137),('Tannhorn',46.7720,7.9930,2221),('Schynige Platte',46.6560,7.9090,2076),('Wandelhorn',46.6990,8.1330,2303)):
    x,y=P(la,lo); d.polygon([(x-10,y+8),(x+10,y+8),(x,y-11)],fill=(30,28,28)); d.text((x+16,y-24),k,font=font(31,'Sans-Italic'),fill=(24,22,22),stroke_width=3,stroke_fill=(252,250,241)); d.text((x+16,y+8),str(h),font=font(25),fill=(24,22,22),stroke_width=3,stroke_fill=(252,250,241))
t=Image.new('RGBA',(900,150),(0,0,0,0)); ImageDraw.Draw(t).text((10,10),'Brienzersee',font=font(98,'Serif-BoldItalic'),fill=(30,92,152,255)); t=t.rotate(31,expand=True,resample=Image.BICUBIC); x,y=P(46.7245,7.9640); im.paste(t,(int(x-t.width/2-30),int(y-t.height/2+30)),t)
for i in range(1,8): x=i*W/8; d.line((x,0,x,H),fill=(96,150,190),width=1)
for i in range(1,6): y=i*H/5.66; d.line((0,y,W,y),fill=(96,150,190),width=1)
im.save(R+'assets/map_hike.png')
# the back: cover panel, legend, text and a strip of pictures of the area
b=Image.new('RGB',(W,H),(247,245,238)); d=ImageDraw.Draw(b); pw=W/4
d.rectangle((0,0,pw,H),fill=(196,24,32)); d.rectangle((0,H*.36,pw,H*.86),fill=(255,255,255)); ph=im.crop((900,300,1500,1149)).resize((int(pw)-44,int(H*.5)-44),Image.LANCZOS); b.paste(ph,(22,int(H*.36)+22)); d.text((44,120),'Wander',font=font(120,'Sans-Bold'),fill=(255,255,255)); d.text((44,250),'karte',font=font(120,'Sans-Bold'),fill=(255,255,255)); d.text((48,420),'Brienzersee',font=font(66),fill=(255,240,236)); d.text((48,500),'1 : 25 000',font=font(54),fill=(255,240,236)); d.text((48,H*.90),'Glacier Line',font=font(62,'Sans-Bold'),fill=(255,255,255))
pc=Image.open(R+'assets/table_photo.jpg').convert('RGB')
for k in(1,2,3):
    x0=k*pw+50; x1=(k+1)*pw-50; y=70; d.text((x0,y),('Rundwege','Zeichen','Schiff und Bahn')[k-1],font=font(56,'Sans-Bold'),fill=(170,24,30)); y+=96
    if k!=2: q=pc.crop((0,0,pc.width,int(pc.width*.62))).resize((int(x1-x0),int((x1-x0)*.62)),Image.LANCZOS); q=q.transpose(Image.FLIP_LEFT_RIGHT) if k==3 else q; b.paste(q,(int(x0),int(y))); y+=q.height+34
    while y<H-90:
        if k==2 and y<H*.55: col=((250,196,72),(255,250,214),(206,30,40),(28,28,30),(134,190,224),(205,226,184))[int((y-160)/90)%6]; d.rectangle((x0,y+6,x0+110,y+40),fill=col,outline=(60,60,60),width=2); x=x0+140; e=x+g.uniform(150,300); y1=y; y+=62
        else: x=x0; e=x1 if g.random()<.85 else x0+(x1-x0)*g.uniform(.3,.8); y1=y; y+=4
        while x<e: l=g.uniform(18,80); d.rectangle((x,y1+14,min(x+l,e),y1+24),fill=(72,68,66)); x+=l+10
        y+=28
b.paste(im.crop((760,0,760+W//2,H)),(W//2,0)); d.line((W/2,0,W/2,H),fill=(214,210,200),width=3)
b.save(R+'assets/map_back.png'); print('map printed',im.size)
