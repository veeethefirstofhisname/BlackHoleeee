import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from layout import *; from noise import *; import cv2,time
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import map_coordinates
G=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/geo/'
Z10=np.load(G+'z10.npy'); EX=1.16; LAKE=565.5
def dem(x,y):
    """real height above the lake, with the snow range moved in behind the far end of the lake"""
    E,N=to_map(x,y); i=(5192000-N)/10-.5; j=(E-405000)/10-.5
    h=(map_coordinates(Z10,[i,j],order=1,mode='nearest')-LAKE)*EX
    return h
ALP=dict(E=422500.0,N=5156500.0,x=1500.0,y=27500.0,turn=np.radians(180-8),up=-60.0,ex=1.03,k=1.0)
def alp_map(x,y):
    u,v=(x-ALP['x'])/ALP['k'],(y-ALP['y'])/ALP['k']; a=ALP['turn']           # north side of the real range turned to the camera
    return ALP['E']+u*np.cos(a)-v*np.sin(a), ALP['N']+u*np.sin(a)+v*np.cos(a)
def alps(x,y):
    E,N=alp_map(x,y); i=(5192000-N)/10-.5; j=(E-405000)/10-.5
    return (map_coordinates(Z10,[i,j],order=1,mode='nearest')-LAKE)*ALP['ex']+ALP['up']
# control heights relative to the rails
P=[tuple(p) for p in AXIS]
P+=[(-14,51,-1),(-8.6,22,-1),(-4.6,12.7,-1),(3,0,-1),(12,-16,-1),(35,-50,0),(80,-120,2),(-30,50,11),(-45,40,26),(-70,30,50),(-110,20,85),(-180,0,130),(-320,-50,200),
 (-22,20,10),(-30,0,20),(-30,-40,28),(-60,-60,60),(0,-90,45),(60,-160,60),(-120,-160,120),
 (18,10,-13),(25,30,-26),(35,20,-30),(40,-20,-24),(60,-60,-28),(0,42,-9),(8,60,-26),(2,80,-38),(20,60,-42),
 (-26,75,2),(-40,95,2),(-55,92,16),(-30,115,-28),(-50,135,-18),(-75,150,6),(-95,160,18),(-40,180,-48),(-75,220,-30),(-130,230,12),(-180,300,26),(-60,300,-58),(-120,330,-34),(-70,420,-72),(-170,450,-30),(-260,430,18),
 (-120,600,-82),(-230,600,-50),(-330,600,-8),(-450,600,40),(-150,780,-92),(-210,760,-68),(-250,820,-66),(-330,850,-55),(-450,850,-10),(-700,800,60),(-200,1100,-135),(-380,1150,-105),(-600,1200,-40),(-250,1600,-196),(-600,1700,-140),(-300,2100,-248),(-700,2200,-225),(-350,2500,-282),(-900,2600,-285),
 (62,152,-1),(75,160,48),(72,140,22),(95,128,45),(118,92,42),(135,50,40),(150,0,30),(170,-60,40),(95,185,70),(110,200,78),(150,150,95),(200,100,130),(300,100,195),(420,200,250),(250,-100,120),
 (70,100,-32),(85,70,-30),(100,40,-28),(45,150,-45),(48,175,-40),(70,200,8),(60,230,-30),(100,240,18),(160,250,75),(60,330,-52),(120,340,0),(200,330,60),(320,350,150),(90,450,-55),(170,450,5),(280,480,80),(150,620,-60),(260,650,10),(420,650,110),(220,900,-70),(340,900,0),(560,900,130),(300,1200,-100),(480,1250,-20),(750,1300,110),(330,1700,-150),(600,1800,-60),(350,2200,-235),(700,2300,-160),(420,2600,-280),(800,2700,-262)]
P=np.array(P,float); RB=RBFInterpolator(P[:,:2],P[:,2],kernel='thin_plate_spline',smoothing=.4)
def custom(x,y):
    q=np.stack([np.ravel(x),np.ravel(y)],-1); h=np.concatenate([RB(q[i:i+200000]) for i in range(0,len(q),200000)]).reshape(np.shape(x))+RZ
    ex=np.maximum(np.abs(x)-1100,0); ey=np.maximum(np.maximum(-500-y,y-2500),0); return h-.35*ex-.45*ey-(ex/600)**2*60-(ey/500)**2*70
MX0,MX1,MY0,MY1,MD=-1750.,1750.,-900.,3150.,5.
def mid_raw():
    x=np.arange(MX0,MX1+1,MD); y=np.arange(MY0,MY1+1,MD); X,Y=np.meshgrid(x,y); h=custom(X,Y)
    r,_=rail_dist(X,Y,step=3.); k=ss(6,70,r); far=ss(150,900,np.hypot(X,Y))
    wx=fbm(X,Y,scale=260,oct=3,seed=31)*90; wy=fbm(X,Y,scale=260,oct=3,seed=32)*90
    h=h+k*(fbm(X+wx,Y+wy,scale=180,oct=6,seed=3)*(16+42*far)+(ridged(X+wx,Y+wy,scale=230,oct=6,seed=8)-.42)*(10+34*far))
    ax=resample(AXIS,6.); from scipy.spatial import cKDTree
    da,ia=cKDTree(ax[:,:2]).query(np.stack([X.ravel(),Y.ravel()],-1)); da=da.reshape(X.shape); fl=ax[ia,2].reshape(X.shape)+RZ
    lim=np.where(da<260,fl+da*.10,-1e3); h=np.maximum(h,np.where(lim>-900,lim,h))
    ys=2360+110*np.sin(X/310.)+60*np.sin(X/117.+1)+fbm(X,Y,scale=300,oct=4,seed=77)*160       # lake shore at the mouth of the valley
    L=(ys-Y)*.075; L=np.where(L<0,L*3.2,L)+ss(260,760,np.abs(X-60))*210*ss(3000,1900,Y); h=np.where(Y>1300,smin(h,L,14.),h)
    h=h*ss(3,26,da)+(fl)*(1-ss(3,26,da))
    return x,y,h
def build_mid():
    x,y,h=mid_raw(); X,Y=np.meshgrid(x,y); base=h.copy(); t=time.time(); H=erode(h.astype(np.float64),420000,MD,5); d=H-base; d=np.clip(d,-14,7); r,_=rail_dist(X,Y,step=3.); H=base+d*ss(8,60,r)
    np.savez(G+'mid.npz',x=x,y=y,H=H.astype(np.float32)); print('eroded',round(time.time()-t,1),'s',d.min(),d.max()); return H
_M=None
def mid(x,y):
    global _M
    if _M is None: q=np.load(G+'mid.npz'); _M=q['H']
    return map_coordinates(_M,[(np.asarray(y)-MY0)/MD,(np.asarray(x)-MX0)/MD],order=3,mode='nearest',prefilter=True)
PU=np.array([-60,-40,-27,-18,-11,-6,-2.2,-.4,.6,2.2,4.5,8,13,22,40,70,110]); PH=np.array([-70,-58,-50,-43,-32,-17,-5.5,-1.2,5,15,25,33.5,39,45,56,74,96])
def rockwall(x,y,h):
    """steep limestone face beside the gorge with the tunnel in it"""
    near=(x>-10)&(x<190)&(y>-70)&(y<260)
    if not near.any(): return h
    X,Y,H=x[near],y[near],h[near]; u,t=face_uv(X,Y)
    b=fbm(t,np.zeros_like(t),scale=34,oct=3,seed=201); uu=u+(b*5.5+fbm(X,Y,scale=12,oct=3,seed=202)*2.4)*ss(5,16,np.abs(t))                      # buttresses and recesses, none at the portal
    p=np.interp(uu,PU,PH); p=np.where(p>0,p*(.92+.5*fbm(t+500,np.zeros_like(t),scale=60,oct=3,seed=203)),p)
    lg=p/7.5+fbm(X,Y,scale=30,oct=3,seed=204)*1.2; p=p+(np.abs((lg%1)-.5)-.25)*5.5*ss(3,9,np.abs(p))*ss(4,10,np.abs(t))                       # bedding ledges
    e=ss(-24,-9,t)*ss(170,125,t)*ss(-60,-28,u); top=RZ-1.2-.80*np.maximum(-u,0)-.012*np.maximum(-u,0)**2
    d_,s_=rail_dist(X,Y,step=1.); keep=ss(3.5,9,d_)                                                          # leave the ground under the piers and the track alone
    H=np.where(u<0,np.minimum(H,np.where(-u<34,top+(1-ss(20,34,-u))*0+ss(20,34,-u)*60,1e4)),H); w=smax(H,RZ+p,2.5); h=h.copy(); h[near]=H*(1-e)+w*e
    return h
def valley(x,y,h):
    """the hillside below the line falls away steeply, so the first arches stand free and tall trees fit below the deck"""
    m=(x>-60)&(x<95)&(y>-75)&(y<150)
    if not m.any(): return h
    X,Y,H=x[m],y[m],h[m]; r,d=rail_dist(X,Y,step=1.); n=side(X,Y,d)
    b=np.interp(d,[80,88,96,104,112,120,128,136,146,160,190,215,245],[-52,-45,-39.5,-33.5,-27,-20.5,-14.5,-9.6,-8.6,-8.,-7.,-5.5,-3.]); sl=np.interp(d,[80,96,112,136,160,190,240],[.30,.42,.72,.98,.98,.86,.66])
    q=np.maximum(n,0); run=np.where(q<24,q,24+(q-24)*.35); c=RZ+b-sl*run+1.05*np.maximum(-n-2.6,0)+fbm(X,Y,scale=14,oct=4,seed=221)*np.clip(q*.16,0,2.4)
    e=ss(80,90,d)*ss(245,205,d)*ss(62,40,q)*np.where(d<138,1.,ss(-.4,.9,n)); L=smin(H,c,2.); h=h.copy(); h[m]=H*(1-e)+np.minimum(L,H)*e
    return h
AE=np.array(CAM['eye'])
def polar(x,y): dx,dy=np.asarray(x)-AE[0],np.asarray(y)-AE[1]; return np.hypot(dx,dy),np.degrees(np.arctan2(dx,dy))
def alpmask(x,y):
    """the alp with the chalets, left of the lake in the main picture"""
    r,a=polar(x,y); w=fbm(x,y,scale=70,oct=4,seed=231); return ss(330,368,r+w*55)*ss(618,574,r+w*50)*ss(-29.5,-26.8,a+w*3.2)*ss(-12.6,-15.2,a+w*3.)
def alp(x,y,h):
    r,a=polar(x,y); m=(r>45)&(r<2350)&(a>-31)&(a<-8)
    if not m.any(): return h
    X,Y,H,r,a=x[m],y[m],h[m],r[m],a[m]; n=fbm(X,Y,scale=120,oct=4,seed=232)
    e=np.interp(r,[45,300,345,585,640,760,1100,2350],[-10.2,-9.3,-8.4,-3.05,-4.6,-6.3,-6.5,-6.9]); cap=AE[2]+r*np.tan(np.radians(e-.10*np.maximum(a+16,0)))+n*3.*ss(80,300,r); w=ss(45,80,r)*np.where(r<600,ss(-26.8,-22.6,a),ss(-24.5,-20.5,a))*ss(-8.6,-12.5,a); L=smin(H,cap,2.5); H=H*(1-w)+np.minimum(L,H)*w
    k=alpmask(X,Y); lat=np.radians(-20.5-a)*r; lr=np.maximum(-lat,0); z=np.interp(r,[300,345,420,500,585,640],[243.,247.,251.5,259.,266.8,259.])+np.maximum(lat,0)*.10-(.10*lr+.0085*lr**2)+n*2.2+fbm(X,Y,scale=22,oct=3,seed=233)*.7; H=H*(1-k)+z*k
    h=h.copy(); h[m]=H; return h
# track that winds over the alp past the chalets and down into the trees
ROAD=np.array([(-250,372,0),(-226,392,0),(-206,412,0),(-190,431,0),(-181,449,0),(-181,468,0),(-183,486,0),(-182,503,0),(-186,519,0),(-196,533,0),(-205,546,0),(-201,560,0),(-183,570,0),(-160,575,0),(-130,588,0),(-100,612,0)],float)
def height(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float); d=dem(x,y); ins=(x>MX0+5)&(x<MX1-5)&(y>MY0+5)&(y<MY1-5)
    h=np.full(x.shape,-1e4); 
    if ins.any(): h[ins]=mid(x[ins],y[ins])
    return valley(x,y,rockwall(x,y,alp(x,y,np.where(ins,smax(h,d,18.),d))))
_B=None
def bed():
    """the stream as it really lies in the finished ground: x, y, height, always falling"""
    global _B
    if _B is None:
        from scipy.ndimage import gaussian_filter1d
        a=resample(AXIS,.5); h=gaussian_filter1d(height(a[:,0],a[:,1]),14); h=np.minimum.accumulate(h-.012*np.arange(len(a))*.5)+.012*np.arange(len(a))*.5*0; h=np.minimum.accumulate(gaussian_filter1d(h,10)); _B=np.c_[a[:,:2],h]
    return _B
if __name__=='__main__': build_mid()
