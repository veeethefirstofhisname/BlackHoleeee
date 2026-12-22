"""where the houses stand: type, x, y, turn (degrees; 0 = front to -Y, 90 = front to +X), and the lake village"""
from terrain import *
from scipy.spatial import cKDTree
ALPH=[('chalet_a',-196,461,30),('chalet_c',-198,499,26),('chalet_b',-168,466,42),('chalet_a',-166,510,14),('barn_a',-155,489,52),('barn_b',-210,520,64),('chalet_b',-214,482,50),('barn_a',-181,540,38),('chalet_b',-172,545,20),('barn_a',-143,512,33)]
SIZE=dict(chalet_a=(10.4,10.2),chalet_b=(9.,9.4),chalet_c=(12.6,11.4),barn_a=(6.6,7.4),barn_b=(8.4,9.6),town_a=(9.2,10.5),town_b=(11.4,11.8),church=(11.,26.),boathouse=(5.2,8.))
def stand(lst,hf=height):
    """ground level for every house: a little above the lowest corner, so the foot always meets the slope"""
    out=[]
    for t,x,y,a in lst:
        w,d=SIZE[t]; r=np.radians(a); P=np.array([(i*w/2,j*d/2) for i in(-1,0,1) for j in(-1,0,1)]); q=np.stack([x+P[:,0]*np.cos(r)-P[:,1]*np.sin(r),y+P[:,0]*np.sin(r)+P[:,1]*np.cos(r)],1); z=hf(q[:,0],q[:,1]); out.append((t,float(x),float(y),float(np.percentile(z,35)+.12),float(r)))
    return out
# ------------------------------------------------------------------ village on the bay
VC=np.array([-205.,2083.])                                                        # where the picture is taken from
def pol(az,r): a=np.radians(az); return VC[0]+r*np.sin(a),VC[1]+r*np.cos(a)
SHORE=np.array([(-520,2520),(-455,2440),(-395,2380),(-345,2335),(-305,2296),(-268,2262),(-236,2249),(-200,2247),(-168,2256),(-138,2280),(-106,2309),(-66,2332),(-20,2362),(24,2408),(60,2450),(110,2490),(180,2520)],float)
QUAY=(5,9)                                                                         # walled part of the shore, between these shore points
_S=None
def shore_line(): 
    global _S
    if _S is None: a=resample(np.c_[SHORE,np.zeros(len(SHORE))],1.)[:,:2]; t=np.gradient(a,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(SHORE,axis=0),axis=1))]; _S=(a,t,cKDTree(a),L)
    return _S
def shore(X,Y):
    """distance from the water's edge (land positive) and metres along the shore"""
    a,t,T,L=shore_line(); p=np.stack([np.ravel(X),np.ravel(Y)],-1); d,i=T.query(p); w=p-a[i]; sg=t[i,0]*w[:,1]-t[i,1]*w[:,0]; return (np.where(sg<0,1.,-1.)*d).reshape(np.shape(X)),i.astype(float).reshape(np.shape(X))
LANES=dict(main=(2.35,[(-150,2050),(-158,2076),(-172,2098),(-186,2121),(-201,2136),(-205,2154),(-197,2172),(-196,2192),(-204,2210),(-206,2226),(-204,2236)]),
 water=(2.0,[(-292,2262),(-262,2242),(-236,2236),(-204,2236),(-170,2243),(-146,2262),(-116,2288),(-78,2314),(-34,2340),(4,2374)]),
 left=(1.7,[(-204,2145),(-222,2150),(-243,2158),(-258,2172),(-262,2192),(-256,2212),(-240,2222),(-232,2236)]),
 right=(1.7,[(-197,2178),(-180,2170),(-160,2176),(-142,2188),(-126,2206),(-112,2226),(-100,2250),(-92,2275),(-84,2309)]),
 up=(1.7,[(-142,2188),(-118,2178),(-92,2170),(-60,2176),(-30,2200),(-8,2240)]),
 cam=(.75,[(-214,2070),(-209,2082),(-206.5,2090),(-203.5,2098),(-199,2107),(-193,2114),(-189,2119)]))
HV=lambda t,a,r,k:(t,*pol(a,r),k)
VILH=[HV('chalet_a',17.5,34,14),HV('chalet_c',-19.5,48,26),('chalet_b',-228,2140,20),HV('town_b',11.5,82,6),HV('chalet_a',25,70,26),('barn_a',-247,2146,52),('chalet_a',-232,2172,16),('town_a',-214,2181,4),
 ('church',-172,2200,14),('chalet_c',-150,2163,34),('chalet_a',-246,2188,20),('town_a',-222,2205,-4),('chalet_b',-187,2214,10),('town_b',-222,2226.5,2),('chalet_b',-150,2224,30),('chalet_a',-245,2229,12),('town_a',-185,2230.5,8),
 ('chalet_a',-134,2246,36),('chalet_c',-118,2200,40),('barn_b',-128,2162,58),('chalet_b',-100,2222,44),('chalet_a',-120,2265,38),('chalet_b',-82,2262,40),('chalet_a',-92,2296,30),('barn_a',-66,2244,60),('chalet_c',-62,2292,36),('chalet_a',-58,2320,32),('chalet_b',-28,2300,44),('chalet_b',-36,2262,50),('chalet_a',-14,2338,40),('barn_a',4,2310,62),('chalet_b',14,2350,48),
 ('chalet_b',-275,2182,34),('barn_a',-290,2198,48),('chalet_a',-284,2222,24),('chalet_b',-268,2208,8),('barn_b',-262,2132,60),('chalet_b',-92,2190,30),('chalet_a',-70,2206,46),('barn_a',-44,2222,62),('chalet_c',-272,2112,40)]
BOATH=[('boathouse',-272.5,2268,212),('boathouse',-108,2314,150)]
def pads(lst):
    for t,x,y,a in lst: w,d=SIZE[t]; r=np.radians(a); yield x,y,np.cos(r),np.sin(r),w/2,d/2
def box_dist(X,Y,x,y,c,s,hw,hd): dx,dy=X-x,Y-y; u=np.abs(dx*c+dy*s)-hw; v=np.abs(-dx*s+dy*c)-hd; return np.hypot(np.maximum(u,0),np.maximum(v,0))+np.minimum(np.maximum(u,v),0)
def vground(X,Y,fine=True):
    """designed ground of the village, blended into the real valley around it"""
    d,s_=shore(X,Y); L=shore_line()[3]; q=ss(L[QUAY[0]]-14,L[QUAY[0]],s_)*ss(L[QUAY[1]]+14,L[QUAY[1]],s_); dn=d+fbm(X,Y,scale=26,oct=4,seed=301)*5.*(1-q)
    z=np.where(dn>0,.02+.105*np.minimum(dn,9)+.050*np.maximum(dn-9,0)+.00030*np.maximum(dn-9,0)**2,-.16*np.minimum(-dn,14)-.42*np.maximum(-dn-14,0)); wall=1.28+.020*np.maximum(d,0)+.050*np.maximum(d-9,0)+.00030*np.maximum(d-9,0)**2; zq=np.where(d>0,wall,-1.1-.12*np.minimum(-d,12)-.42*np.maximum(-d-12,0)); z=z*(1-q)+zq*q
    z=z+(fbm(X,Y,scale=60,oct=4,seed=302)*2.0+fbm(X,Y,scale=13,oct=3,seed=303)*.35)*ss(8,40,d); z=z+9.5*ss(2126,2086,Y+.10*(X+205))*ss(-330,-290,X); o=height(X,Y); w=ss(-352,-318,X)*ss(60,10,X)*ss(2030,2062,Y); w=np.where(d<2,np.maximum(w,ss(-500,-420,X)),w); return z*w+np.maximum(o,-8)*(1-w),d,s_
