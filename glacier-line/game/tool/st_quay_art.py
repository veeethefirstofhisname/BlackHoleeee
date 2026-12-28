"""the printed sheets of the quay: map of the village, times of the ship, small plates. venv/bin/python st_quay_art.py -> assets/tx/st_quay_*.png"""
from st_quay_base import *; from PIL import Image,ImageDraw,ImageFont,ImageFilter
import cv2; FD='/usr/share/fonts/truetype/'; import glob as gl_
def font(px,bold=False):
    F=[f for f in gl_.glob(FD+'**/*.ttf',recursive=True) if any(q in f for q in(('DejaVuSans-Bold.ttf','LiberationSans-Bold.ttf') if bold else ('DejaVuSans.ttf','LiberationSans-Regular.ttf')))]; F.sort(key=lambda f:'Liberation' not in f); return ImageFont.truetype(F[0],px)
def age(im,seed=1,sun=.10,spots=60):
    g=np.random.default_rng(seed); a=np.asarray(im.convert('RGB')).astype(float); h,w=a.shape[:2]; n=cv2.resize(g.random((9,12)).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC)[...,None]; a=a*(1-sun)+np.array([228,220,196])*sun; a*=1-.10*n; a+=g.normal(0,2.2,(h,w,1))
    im=Image.fromarray(a.clip(0,255).astype(np.uint8)); d=ImageDraw.Draw(im,'RGBA')
    for _ in range(spots): x,y,r=g.uniform(0,w),g.uniform(0,h),g.uniform(.6,3.2); d.ellipse((x-r,y-r,x+r,y+r),fill=(70,55,35,int(g.uniform(20,90))))
    return im.filter(ImageFilter.GaussianBlur(.5))
def plan():
    A=maps(); W,H_=1600,1100; x0,x1=-262.,-32.; s=W/(x1-x0); y1=2838.; y0=y1-H_/s; u,v=np.meshgrid(x0+(np.arange(W)+.5)/s,y1-(np.arange(H_)+.5)/s); z=gz(u,v); lane=pick(A['lane'],u,v); q=pick(A['quay'],u,v); im=np.ones((H_,W,3))*(214,224,186)
    r=cv2.GaussianBlur(np.nan_to_num(z).astype(np.float32),(0,0),6); hs=(np.gradient(r,axis=0)-np.gradient(r,axis=1))*s; im+=np.clip(hs*9,-26,16)[...,None]
    for lev in range(2,60,2): c=np.abs(r-lev)<np.hypot(np.gradient(r,axis=0),np.gradient(r,axis=1))*.7; im[c]=im[c]*.6+np.array((172,140,96))*.4
    im[z<0.]=(150,196,214); im[(z<0)&(r>-1.6)]=(176,212,224); im[q>.5]=(236,230,214); e=cv2.dilate((lane>.5).astype(np.uint8),np.ones((7,7))); im[e>0]=(120,116,110); im[lane>.5]=(252,250,243)
    P=Image.fromarray(im.clip(0,255).astype(np.uint8)); d=ImageDraw.Draw(P); X=lambda x,y:((x-x0)*s,(y1-y)*s)
    for n,M,(a,b,c,e_,_) in houses(): d.polygon([X(M[0,3]+M[0,0]*u_+M[0,1]*v_,M[1,3]+M[1,0]*u_+M[1,1]*v_) for u_,v_ in((a,c),(b,c),(b,e_),(a,e_))],fill=(150,60,48) if n=='church' else (198,128,96) if n[:4]!='barn' else (164,140,116),outline=(80,52,44))
    for x,y,k in trees_(): p=X(x,y); d.ellipse((p[0]-7,p[1]-7,p[0]+7,p[1]+7),fill=(126,164,96),outline=(86,124,66))
    a,b=X(-157.1,2747.4),X(-160.6,2774); d.line((*a,*b),fill=(120,92,64),width=12); f=font(30,True)
    for t,x,y,c in(('LAKE',-190,2800,(48,96,130)),('Church',-124,2697,(60,40,36)),('Jetty',-155,2768,(60,40,36)),('Café',-196,2745.5,(60,40,36)),('Bakery',-168,2671,(60,40,36)),('School',-207,2700,(60,40,36))): d.text(X(x,y),t,font=font(54,True) if t=='LAKE' else f,fill=c)
    p=X(-171.5,2745.5); d.ellipse((p[0]-15,p[1]-15,p[0]+15,p[1]+15),fill=(196,24,24),outline=(255,255,255),width=4); d.text((p[0]-150,p[1]-62),'You are here',font=f,fill=(176,16,16))
    F=Image.new('RGB',(W+80,H_+250),(243,238,222)); F.paste(P,(40,150)); d=ImageDraw.Draw(F); d.rectangle((40,150,W+40,H_+150),outline=(60,60,58),width=4); d.text((44,34),'THE VILLAGE BY THE LAKE',font=font(76,True),fill=(28,62,46)); d.text((44,H_+168),'Station 15 min on foot  ·  Bakery opens at 6  ·  Please keep the jetty clear',font=font(38),fill=(50,50,48)); d.polygon([(W-20,40),(W-46,124),(W-20,106),(W+6,124)],fill=(28,62,46)); F.resize((1536,int(1536*F.height/F.width)),Image.LANCZOS); age(F.resize((1536,int(1536*F.height/F.width)),Image.LANCZOS),3).save(B+'assets/tx/st_quay_plan.png')
def trees_(): z=np.load(PL+'forest.npz'); N=[str(n) for n in z['names']]; k=np.array([n.startswith('broad') for n in N])[z['kind']]&(z['x']>X0)&(z['x']<X1)&(z['y']>2650)&(z['y']<Y1); return np.c_[z['x'],z['y'],z['s']][k].astype(float)
def ship():
    W,H_=900,1300; F=Image.new('RGB',(W,H_),(246,243,232)); d=ImageDraw.Draw(F); d.rectangle((0,0,W,190),fill=(22,58,104)); d.text((44,30),'LAKE SHIP',font=font(84,True),fill=(250,248,240)); d.text((46,132),'Summer, daily until 30 September',font=font(38),fill=(214,226,240)); y=226
    for t,x in(('Boat',50),('Leaves',250),('Other shore',440),('Back here',690)): d.text((x,y),t,font=font(34,True),fill=(22,58,104))
    y+=56
    for i,r in enumerate((('1','7.35','7.55','8.20'),('3','9.10','9.30','9.55'),('5','10.40','11.00','11.25'),('7','12.15','12.35','13.00'),('9','14.05','14.25','14.50'),('11','15.45','16.05','16.30'),('13','17.20','17.40','18.05'),('15 *','19.00','19.20','19.45'))):
        d.rectangle((40,y-6,W-40,y+62),fill=(233,232,222) if i%2 else (246,243,232)); [d.text((x,y),t,font=font(42,j==1),fill=(30,30,32)) for j,(t,x) in enumerate(zip(r,(50,250,440,690)))]; y+=70
    d.line((40,y+8,W-40,y+8),fill=(22,58,104),width=5); [d.text((50,y+30+i*48),t,font=font(35),fill=(40,40,42)) for i,t in enumerate(('* Not on Sundays','No ship in fog or strong wind.','Tickets on board. Dogs half price.','Please wait behind the white stone.'))]; y+=250
    d.rectangle((40,y,W-40,y+150),fill=(196,28,24)); d.text((62,y+18),'NO SHIP TODAY',font=font(66,True),fill=(255,252,244)); d.text((64,y+98),'Landing stage closed until further notice',font=font(32),fill=(255,236,226)); age(F,5).resize((760,1098),Image.LANCZOS).save(B+'assets/tx/st_quay_ship.png')
def signs():
    """one sheet 4 x 2: hydrant plate, letter boxes, post box times, fish for sale, names"""
    F=Image.new('RGB',(1024,512),(240,238,230)); d=ImageDraw.Draw(F); C=lambda i,j,c:d.rectangle((i*256,j*256,i*256+255,j*256+255),fill=c); T=lambda i,j,t,y,px,c,b=True:d.text((i*256+128,j*256+y),t,font=font(px,b),fill=c,anchor='mm')
    C(0,0,(196,28,24)); T(0,0,'H',74,96,(255,255,255)); T(0,0,'100',160,64,(255,255,255)); T(0,0,'2.4',222,42,(255,255,255)); C(1,0,(248,246,238)); T(1,0,'NEXT',44,40,(20,20,20)); T(1,0,'COLLECTION',86,34,(20,20,20)); T(1,0,'17.30',152,72,(20,20,20)); T(1,0,'Mon to Fri',212,32,(60,60,60),False)
    C(2,0,(38,40,42)); T(2,0,'FRESH FISH',60,38,(236,234,224)); T(2,0,'perch, whitefish',112,27,(236,234,224),False); T(2,0,'from 6 o\'clock',150,27,(236,234,224),False); T(2,0,'at the crane',206,36,(240,206,110)); C(3,0,(226,226,220)); T(3,0,'WET PAINT',128,40,(170,24,20))
    for i,n in enumerate(('Abt','Ferri','Kunz','No ads, please')): C(i,1,(214,212,200)); T(i,1,n,128,58 if i<3 else 30,(30,30,32),i<3)
    age(F,8,.04,30).save(B+'assets/tx/st_quay_signs.png')
if __name__=='__main__': plan(); ship(); signs(); print('sheets drawn')
