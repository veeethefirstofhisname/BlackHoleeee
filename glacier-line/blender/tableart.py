"""printed things on the tables of the coach: route map from the real elevation data, bottle label, lunch card, book pages"""
import numpy as np,rasterio,cv2
from PIL import Image,ImageDraw,ImageFont,ImageFilter
R=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; g=np.random.default_rng(5)
import glob
def font(size,bold=False): return ImageFont.truetype(FB if bold else FR,size)
F=[f for f in glob.glob('/usr/share/fonts/**/*.ttf',recursive=True)]; pick=lambda *k:next((f for w in k for f in F if w in f),F[0]); FR=pick('LiberationSans-Regular','DejaVuSans.ttf'); FB=pick('LiberationSans-Bold','DejaVuSans-Bold.ttf')
# relief of the Alps between Zermatt and Disentis
lon0,lon1,lat0,lat1=7.50,9.0,46.0,46.80; W,H=2048,1024; T=[]
for e in(7,8):
    with rasterio.open(R+f'geo/dem_N46_00_E00{e}.tif') as d: T.append(d.read(1).astype(np.float32))
Z=np.concatenate(T,1); ny,nx=Z.shape; X,Y=np.meshgrid(np.linspace(lon0,lon1,W),np.linspace(lat1,lat0,H)); Z=cv2.GaussianBlur(Z,(0,0),1.6); z=cv2.remap(Z,((X-7)/2*nx).astype(np.float32),((47-Y)*ny).astype(np.float32),cv2.INTER_LINEAR); del Z,T
mx,my=(lon1-lon0)*76500/W,(lat1-lat0)*111200/H; gx,gy=np.gradient(z,axis=1)/mx,np.gradient(z,axis=0)/my; n=np.stack([-gx,gy,np.ones_like(z)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); L=np.array([-.55,.55,.63]); sh=np.clip(n@L,0,1)
c=np.stack([np.interp(z,[300,900,1500,2100,2700,3200,4000],v) for v in([150,172,196,204,214,240,252],[186,198,206,194,206,244,253],[132,146,158,160,196,248,255])],-1); flat=cv2.erode((np.hypot(gx,gy)<.004).astype(np.uint8),np.ones((3,3)),iterations=2); flat=cv2.dilate(flat,np.ones((3,3)),iterations=2)
nl,lab,st,_=cv2.connectedComponentsWithStats(flat); keep=np.isin(lab,[i for i in range(1,nl) if st[i,4]>260]); c=np.clip(c*(.50+.72*sh[...,None]),0,255); c[keep]=(120,176,206)
im=Image.fromarray(c.astype(np.uint8)); d=ImageDraw.Draw(im); P=lambda la,lo:((lo-lon0)/(lon1-lon0)*W,(lat1-la)/(lat1-lat0)*H)
way=[(46.021,7.749),(46.09,7.776),(46.176,7.803),(46.233,7.872),(46.294,7.881),(46.319,7.988),(46.356,8.045),(46.401,8.135),(46.487,8.262),(46.534,8.349),(46.598,8.503),(46.620,8.570),(46.636,8.594),(46.659,8.671),(46.682,8.770),(46.704,8.853),(46.742,8.988),(46.760,9.03)]; q=[P(*w) for w in way]; d.line(q,fill=(255,255,255),width=13,joint='curve'); d.line(q,fill=(196,20,24),width=8,joint='curve')
for nme,(la,lo),dx,dy in(('Zermatt',way[0],18,-4),('Visp',way[4],-74,-10),('Brig',way[5],16,2),('Oberwald',way[9],16,2),('Andermatt',way[12],-40,-46),('Oberalp',way[13],10,14),('Disentis',way[15],-20,-48),('Fiesch',way[7],-90,-24)):
    x,y=P(la,lo); d.ellipse((x-8,y-8,x+8,y+8),fill=(255,255,255),outline=(60,20,20),width=3); d.text((x+dx,y+dy),nme,font=font(30,True),fill=(38,34,34),stroke_width=3,stroke_fill=(246,244,236))
d.rectangle((0,0,520,H),fill=(172,18,24)); d.text((46,64),'Glacier',font=font(104,True),fill=(255,255,255)); d.text((46,170),'Line',font=font(104,True),fill=(255,255,255)); d.line((50,310,470,310),fill=(255,255,255),width=5)
for i,s in enumerate(('Streckenkarte','Carte du trajet','Cartina del percorso','Route map')): d.text((50,336+i*46),s,font=font(35),fill=(255,236,232))
d.line((50,560,470,560),fill=(230,120,118),width=2)
for i in range(11): d.text((50,580+i*36),('Zermatt','Visp','Brig','Fiesch','Oberwald','Andermatt','Oberalppass','Sedrun','Disentis','Chur','St. Moritz')[i],font=font(27),fill=(255,232,228)); d.text((380,580+i*36),f'{8+(52+i*41)//60:02d}:{(52+i*41)%60:02d}',font=font(27),fill=(255,232,228))
im.save(R+'assets/table_map.png')
# label of the water bottle
b=Image.new('RGB',(1024,300),(232,240,242)); d=ImageDraw.Draw(b); d.rectangle((0,0,1024,54),fill=(24,92,132)); d.rectangle((0,262,1024,300),fill=(24,92,132))
for ox in(0,512):
    d.polygon([(ox+60,214),(ox+150,96),(ox+196,160),(ox+232,118),(ox+320,214)],fill=(122,168,192)); d.polygon([(ox+150,96),(ox+128,126),(ox+146,122),(ox+158,132),(ox+172,126)],fill=(255,255,255)); d.text((ox+206,78),'Mineral',font=font(66,True),fill=(20,70,104)); d.text((ox+330,152),'naturell',font=font(38),fill=(40,96,128)); d.text((ox+330,204),'50 cl',font=font(32),fill=(40,96,128))
b.save(R+'assets/table_label.png')
# card, two pages; and a page of a book
def page(w,h,head,dense,bg=(246,243,234)):
    m=Image.new('RGB',(w,h),bg); d=ImageDraw.Draw(m); y=int(h*.10)
    if head: d.text((w*.12,y),head,font=font(int(h*.055),True),fill=(150,24,28)); y+=int(h*.11)
    while y<h*.90:
        x=w*.12; e=w*(.88 if g.random()<.86 else g.uniform(.4,.8))
        while x<e: l=g.uniform(.02,.085)*w; d.rectangle((x,y,min(x+l,e),y+h*.0085*(1 if dense else 1.5)),fill=(70,66,64)); x+=l+w*.012
        y+=int(h*(.0215 if dense else .052))
    return m
m=Image.new('RGB',(1024,768),(255,255,255)); m.paste(page(512,768,'Mittagskarte',False),(0,0)); m.paste(page(512,768,'Getränke',False),(512,0)); m.save(R+'assets/table_card.png')
m=Image.new('RGB',(1024,768)); m.paste(page(512,768,None,True),(0,0)); m.paste(page(512,768,None,True),(512,0)); m.save(R+'assets/table_book.png'); print('printed')
