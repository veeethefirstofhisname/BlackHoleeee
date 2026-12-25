"""scene layout, metres. +Y = view direction of the main picture, z=0 = lake level"""
import numpy as np
AZ=57.0; EC,NC=414500.0,5170300.0; RZ=290.0          # bearing of +Y, map position of the origin, rail height
s,c=np.sin(np.radians(AZ)),np.cos(np.radians(AZ))
def to_map(x,y): return EC+x*c+y*s, NC-x*s+y*c
CC=np.array([86.0,55.0]); R=100.0                     # centre and radius of the curve
TH_P,TH_A=104.0,182.0                                 # tunnel portal, left abutment (degrees)
SPANS=6
def arc(th,r=R,z=0.):
    t=np.radians(np.asarray(th,float)); return np.stack([CC[0]+r*np.cos(t),CC[1]+r*np.sin(t),np.full(t.shape,RZ+z)],-1)
# rail line by distance d: d=0 at the portal, growing towards the camera
L_ARC=np.radians(TH_A-TH_P)*R
D_OUT=np.radians(214-TH_P)*R                          # curve ends behind the camera, then straight
def rail(d):
    d=np.atleast_1d(np.asarray(d,float)); p=np.zeros((len(d),2)); t=np.zeros((len(d),2))
    a=np.radians(TH_P)+np.clip(d,-1e9,D_OUT)/R; ins=d<-0.0
    p[:,0]=CC[0]+R*np.cos(a); p[:,1]=CC[1]+R*np.sin(a); t[:,0]=-np.sin(a); t[:,1]=np.cos(a)
    over=d>D_OUT
    if over.any(): p[over]+=t[over]*(d[over]-D_OUT)[:,None]
    n=np.stack([t[:,1],-t[:,0]],-1)                   # right hand side when looking along growing d
    return p,t,n
def rail_dist(x,y,d0=-400,d1=700,step=1.0):
    """distance to the track centre line and position along it"""
    from scipy.spatial import cKDTree
    d=np.arange(d0,d1,step); p,_,_=rail(d); q=np.stack([np.ravel(x),np.ravel(y)],-1); r,i=cKDTree(p).query(q); return r.reshape(np.shape(x)),d[i].reshape(np.shape(x))
CAM=dict(eye=(3.0,7.0,RZ+9.2),yaw=-4.0,pitch=-12.6,fov=70.0)
AXIS=np.array([(150,-160,-22),(112,-60,-31),(86,0,-38),(62,45,-44),(36,88,-51),(14,120,-57),(-4,165,-64),(-10,220,-71),(0,300,-82),(25,420,-95),(60,600,-115),(90,850,-140),(110,1150,-170),(130,1500,-205),(140,1900,-240),(150,2300,-270),(150,2650,-291),(150,2900,-300)],float)
def resample(P,step):
    P=np.asarray(P,float); from scipy.interpolate import CubicSpline
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P[:,:2],axis=0),axis=1))]; cs=CubicSpline(L,P); return cs(np.arange(0,L[-1],step))

# right hand cliff: line of the rock face at rail height, from behind the portal towards the camera side
FACE=np.array([(150,204),(120,198),(94,190),(77,180),(66,168),(61.4,159.5),(61.8,152),(63.6,145.5),(68.5,140.5),(76,136),(86,131),(97,124),(107,113),(114,98),(119,80),(125,60),(134,38),(150,14)],float)
_F=None
def face_uv(x,y):
    """u = distance into the rock (negative: over the gorge), t = metres along the face, portal at t=0"""
    global _F
    from scipy.spatial import cKDTree
    if _F is None:
        q=resample(np.c_[FACE,np.zeros(len(FACE))],.5)[:,:2]; i0=np.argmin(np.hypot(q[:,0]-61.8,q[:,1]-152)); tg=np.gradient(q,axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True); _F=(q,tg,(np.arange(len(q))-i0)*.5,cKDTree(q))
    q,tg,t,T=_F; p=np.stack([np.ravel(x),np.ravel(y)],-1); d,i=T.query(p); w=p-q[i]; sg=tg[i,0]*w[:,1]-tg[i,1]*w[:,0]; return (np.where(sg>0,1.,-1.)*d).reshape(np.shape(x)),t[i].reshape(np.shape(x))
def side(x,y,d):
    """signed distance from the track, positive to the inside of the curve"""
    p,t,_=rail(np.ravel(d)); w=np.stack([np.ravel(x),np.ravel(y)],-1)-p; c=np.where((np.ravel(d)<=D_OUT)[:,None],CC-p,np.stack([-t[:,1],t[:,0]],-1)); c/=np.linalg.norm(c,axis=1,keepdims=True); return (w*c).sum(1).reshape(np.shape(x))
WALL_END=190.0                                        # retaining wall on the valley side runs from the abutment to here
# footpath on the left bank, winding down to the water and under the arches
PATH=np.array([(95,5,0),(72,16,0),(52,28,0),(35,38,0),(20,50,0),(12,62,0),(7,74,0),(3.4,86,0),(1.2,94.5,0),(-.7,100,0),(-3.2,106,0),(-6.6,113,0),(-9,122,0),(-11,133,0),(-15,146,0),(-15,160,0),(-22,175,0),(-21,192,0),(-25,210,0),(-24,232,0),(-20,255,0),(-20,280,0),(-14,302,0),(-9,325,0),(-6,350,0),(-2,385,0),(3,415,0),(5,460,0)],float)
# little brook from the foot of the fall to the stream
BROOK=np.array([(50.5,123.0,0),(48,119,0),(44.5,116,0),(40.5,114.3,0),(36,112.6,0),(31,110.8,0),(27,110.8,0),(22.5,111.8,0),(18.5,114.5,0),(15.6,117.5,0)],float)
def railcam(d,n,z):
    """point beside the line: d along the rails, n metres to the inside of the curve, z above the rail"""
    p,t,_=rail([d]); w=CC-p[0] if d<=D_OUT else np.array([-t[0][1],t[0][0]]); w=w/np.linalg.norm(w); return np.array([*(p[0]+w*n),RZ+z])
def aim(eye,at): v=np.asarray(at)-np.asarray(eye); return float(np.degrees(np.arctan2(v[0],v[1]))),float(np.degrees(np.arctan2(v[2],np.hypot(v[0],v[1]))))
HIKE=[('s00',1.25,94.4,18),('s03',.15,97.3,22),('s01',-2.1,103.0,112),('s05',-9.6,322.5,190),('s07',-8.7,326.2,186),('s02',-181.6,470,120),('s04',-180.6,471.2,250)]      # who, x, y, turn
LENS=[(1.95,8.35,298.62,5,.62,.4),(1.05,9.6,298.75,5,.70,2.1),(-1.05,9.75,314.6,3,.80,2.6)]      # x, y, height of the tip, tree, scale, turn
# camera, look-at, field of view, focus distance, f-stop, train position
def incoach(dc,x,y,z,h=6.5):
    """point inside the coach whose middle stands at rail distance dc: x to the right, y forward, z above the rail"""
    a,b=rail([dc+h])[0][0][:2],rail([dc-h])[0][0][:2]; f=(a-b)/np.linalg.norm(a-b); c=(a+b)/2; return np.array([*(c+np.array([f[1],-f[0]])*x+f*y),RZ+z])
CREEK=[('s01',53.3,42.4,208),('s02',51.9,41.4,198),('s03',38.4,36.6,120),('s05',37.0,37.6,118),('s00',19.6,50.9,150),('s07',12.4,61.8,335)]
STROLL=[('s03',-206.1,2094.6,190),('s05',-205.2,2096.8,184),('s00',-206.5,2144.0,25),('s04',-206.6,2198.0,70),('s02',-207.3,2199.1,250),('s06',-199.6,2163.6,18),('s07',-198.7,2166.2,14),('s01',-203.,2240.2,180),('s03',-214.,2241.5,95),('s05',-190.,2243.5,265),('s04',-176.,2247.5,150),('s06',-226.,2241.,200),('s02',-154.8,2224.,30),('s00',-240.,2241.5,100),('s07',-122.8,2238.6,220),('s01',-196.,2262.,170),('s05',-260.8,2193.6,12),('s04',-267.6,2203.6,140),('s06',-213.0,2148.4,95),('s02',-214.0,2147.6,92),('s05',-206.4,2224.6,185),('s03',-205.4,2226.0,190)]
def lococam(d,loc,turn,h=3.10):
    """camera given in the engine's own frame (x to its right, y forward, z above the rail); turn: degrees from straight at it, solved from the photo (solvecam.py)"""
    a,b=rail([d+h])[0][0][:2],rail([d-h])[0][0][:2]; y=(a-b)/np.linalg.norm(a-b); x=np.array([y[1],-y[0]]); e=(a+b)/2+x*loc[0]+y*loc[1]; w=np.radians(turn); v=x*np.sin(w)-y*np.cos(w); return dict(eye=np.array([*e,RZ+loc[2]]),yaw=float(np.degrees(np.arctan2(v[0],v[1]))))
def seats(rows):
    """row number from the camera end, side (1 lake, -1 gorge), 'w' window or 'a' aisle seat, 'b' back to the camera or 'f' facing it, who"""
    o=[]
    for i,sx,pl,f,who in rows: y0=5.6-1.6*i; o.append((who,(sx*(1.005 if pl=='w' else .52),y0+(.545 if f=='b' else -.545),1.02),0. if f=='b' else np.pi))
    return o
SEATS=seats([(0,1,'w','f','p09'),(1,1,'w','b','p00'),(1,1,'w','f','p11'),(1,1,'a','f','p04'),(2,1,'w','b','p12'),(2,1,'w','f','p13'),(2,1,'a','f','p08'),(3,1,'w','b','p07'),(3,1,'a','b','p14'),(3,1,'w','f','p01'),(4,1,'w','b','p02'),(4,1,'w','f','p09'),(4,1,'a','f','p06'),(5,1,'w','f','p15'),(6,1,'w','b','p10'),(6,1,'w','f','p04'),
 (0,-1,'w','f','p05'),(1,-1,'a','b','p16'),(1,-1,'w','f','p10'),(1,-1,'a','f','p02'),(2,-1,'w','b','p15'),(2,-1,'w','f','p17'),(3,-1,'w','f','p12'),(3,-1,'a','f','p07'),(4,-1,'w','b','p08'),(4,-1,'w','f','p00'),(5,-1,'w','f','p14'),(6,-1,'a','f','p10')])
BESIDE=seats([(2,-1,'w','f','p01'),(3,-1,'w','b','p11'),(3,-1,'w','f','p00'),(3,-1,'a','f','p12'),(4,-1,'w','b','p09'),(4,-1,'w','f','p02'),(4,-1,'a','f','p10'),(5,-1,'w','b','p08'),(5,-1,'w','f','p05'),(5,-1,'a','f','p14'),(6,-1,'w','b','p13'),(6,-1,'w','f','p07'),(7,-1,'w','b','p15'),(7,-1,'w','f','p17'),
 (2,1,'w','b','p12'),(3,1,'w','f','p04'),(4,1,'w','b','p06'),(4,1,'a','f','p16'),(5,1,'w','f','p13'),(6,1,'w','b','p02'),(6,1,'w','f','p15'),(7,1,'w','f','p08')])
VIEWS=dict(
 village=dict(eye=(-205.2,2080.0,31.7),yaw=1.5,pitch=-8.4,fov=58.,d=0,sun=160.,ground='vil',libs='vil,village',extra="village_life(); village_props(); cafe_guests(); folk(STROLL,e,ground='vil')"),
 hero=dict(eye=CAM['eye'],yaw=CAM['yaw'],pitch=CAM['pitch'],fov=CAM['fov'],d=150.6,sun=148.,el=36.,sky=17.,fstop=1.7,focus=46.,libs='via,cliff,water,train,alp',extra="[leantree(*q) for q in LENS]; folk(HIKE,e); from bank import wallfoot; wallfoot()"),
 coach=dict(eye=incoach(67.15,-.36,6.50,2.52),at=incoach(67.15,2.05,-.55,2.34),fov=76.,d=120.85,sun=160.,ev=1.3,near=14.,fstop=4.5,focus=2.7,plan={2:SEATS},libs='via,cliff,water,train,alp',extra="quiet_glass(.42,.35,roof=.16)"),
 window=dict(eye=incoach(66.,-4.4,2.2,2.55),yaw=4.,pitch=-3.,fov=62.,d=119.7,sun=150.,el=36.,sky=17.,near=12.,fstop=5.6,focus=4.2,libs='via,cliff,water,train,alp',plan={2:BESIDE}),
 stream=dict(eye=(61.9,33.4,253.6),yaw=-21.,pitch=8.,fov=76.,d=133.,sun=160.,extra="folk(CREEK,e); from brook import closeup; closeup(e,V['yaw'],stand=[p[1:3] for p in CREEK])"),
 loco=dict(**lococam(67.,(-6.97,15.07,1.74),25.0),pitch=.8,fov=43.6,d=67.,sun=166.,sky=20.,fstop=13.,focus=14.5,libs='via,cliff,water,train,vil',extra="bank(e,V['yaw'],V['pitch'],V['fov']); open_sky_mirror(); mirror_wood(3.2,111.,-140.,-78.,37.,62.,84,RZ-.4,wide=1.45); mirror_wood(3.2,108.,46.,78.,17.,30.,11,RZ-5.5,seed=8); cab_windows(1.9,(.56,.72,.66),(.50,.84,.78))"),
)
STAND=[p for p in STROLL if p[0] not in('s03','s05','s07') and p[1:3]!=(-199.6,2163.6)]                          # those who do not walk stay in the still part of the film
VIEWS['vfilm']=dict(VIEWS['village'],extra="village_life(sail='sail' in kv); village_props(); cafe_guests(); folk(STAND,e,ground='vil')")
VIEWS['vil_s1']=dict(eye=(-209.5,2142.6,12.18),yaw=21.,pitch=1.2,fov=64.,d=0,sun=160.,ground='vil',libs='vil,village',extra="village_life(sail='sail' in kv); village_props(); cafe_guests(); folk(STAND1,e,ground='vil')")          # in the street, where the lanes meet
VIEWS['vil_s2']=dict(eye=(-199.8,2206.5,5.75),yaw=-20.,pitch=1.5,fov=62.,d=0,sun=160.,ground='vil',libs='vil,village',extra="village_life(sail='sail' in kv); village_props(); cafe_guests(); folk(STAND2,e,ground='vil'); __import__('footway').ground()")          # further down, with the lake in front
STAND1=[p for p in STAND if np.hypot(p[1]+209.5,p[2]-2142.6)>6.5 and p[1:3] not in((-213.0,2148.4),(-214.0,2147.6))]; STAND2=[p for p in STAND if np.hypot(p[1]+199.8,p[2]-2206.5)>6.5]
VIEWS['fly']=dict(eye=(26.7,124.7,292.5),yaw=12.,pitch=-1.,fov=66.,d=34.,sun=148.,el=36.,sky=17.,near=34.,ev=.66,libs='via,cliff,water,train,alp',land="folk(HIKE,e); from bank import wallfoot; wallfoot()")          # placeholder: ridecam('fly',f) knows the way
for _v in VIEWS.values():
    if 'at' in _v: _v['yaw'],_v['pitch']=aim(_v['eye'],_v['at'])
# ---------------------------------------------------------------- the camera rides along with the train
RIDES=dict(coach=dict(k=2,dc=67.15,eye=(-.36,6.50,2.52),at=(2.05,-.55,2.34),v=.36,still=60,n=200),window=dict(k=2,dc=66.,eye=(-4.4,2.2,2.55),v=.36,still=60,n=200),
 fly=dict(k=-1,dc=34.,v=.45,still=0,n=170,way=[(0,12.,8.5,2.5,-2.5,0.,2.3),(60,19.,13.,4.2,-4.,0.,2.0),(120,28.,20.,8.5,-9.,0.,.6),(169,36.,27.,14.,-15.,0.,-1.5)]))
# fly: beside the train over the viaduct. way: picture, metres ahead of the locomotive, metres inside the curve, height above the rail; the point looked at: ahead, inside, height
def ridecam(name,f):
    """where the riding camera stands and looks in picture f (yaw and pitch in degrees), and where the middle of its coach is"""
    q=RIDES[name]; dc=q['dc']+q['v']*(f-q['still'])
    if 'way' in q:
        from scipy.interpolate import CubicSpline
        K=np.array(q['way'],float); w=CubicSpline(K[:,0],K[:,1:],bc_type='natural')(f); at_=lambda d,i_,z:np.array([CC[0]+(R-i_)*np.cos(np.radians(TH_P)+d/R),CC[1]+(R-i_)*np.sin(np.radians(TH_P)+d/R),RZ+z]); e=at_(dc+w[0],w[1],w[2]); y,p=aim(e,at_(dc+w[3],w[4],w[5])); return e,y,p,float(dc)
    e=incoach(dc,*q['eye'])
    if 'at' in q: y,p=aim(e,incoach(dc,*q['at']))
    else:                                                                              # as in the still, turned with the coach
        V=VIEWS[name]; w=lambda d:(lambda a,b:np.degrees(np.arctan2(*(a-b))))(rail([d+6.5])[0][0],rail([d-6.5])[0][0]); y,p=V['yaw']+(w(dc)-w(q['dc'])+180)%360-180,V['pitch']
    return e,float(y),float(p),float(dc)
