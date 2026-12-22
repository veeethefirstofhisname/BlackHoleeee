"""the high range seen from the valley: the real elevation model carries the big forms, and what 30 m data cannot hold is worked in:
ribs and gullies that run down the slope and branch, thin ledges of layered limestone, and snow that lies where it could lie.
Points are spent where the camera can see them (about 1.5 pixels of a 3840 pixel picture), few on the hidden sides."""
from farfine import *
def build(group='hero',n=2300,K=720):
    cx,cy,eye,yaw,hw=CEN[group]
    t0=time.time(); az=np.radians(np.linspace(yaw-hw+3,yaw+hw-3,n)); r0,r1=15500.-cy,47000.; rf=np.linspace(r0,r1,1500); R,A=np.meshgrid(rf,az,indexing='ij'); X,Y=cx+R*np.sin(A),cy+R*np.cos(A); H=alps(X,Y); D=np.hypot(X,Y); H=H*ss(15800,19000,D)-260*(1-ss(16500,20500,D))
    r=rows((H-eye)/R,rf,K,cap=14.)
    print('spacing of points, median',np.median(np.diff(r,axis=0)).round(1),'m',round(time.time()-t0,1))
    A=np.broadcast_to(az,r.shape); x,y=cx+r*np.sin(A),cy+r*np.cos(A); D=np.hypot(x,y); E,N=alp_map(x,y)
    # slope of the smoothed real ground, on the map
    Zs=gaussian_filter(Z10.astype(np.float32),7.); gi,gj=np.gradient(Zs,10.); i,j=(5192000-N)/10-.5,(E-405000)/10-.5; sx=map_coordinates(gj,[i,j],order=1,mode='nearest')*ALP['ex']; sy=-map_coordinates(gi,[i,j],order=1,mode='nearest')*ALP['ex']; del Zs,gi,gj; sl=np.hypot(sx,sy)+1e-6
    h=alps(x,y); ab=h+LAKE; steep=np.clip(sl*1.5-.42,0,1.25); high=ss(900,2100,ab)
    g=gullies(E.ravel(),N.ravel(),(sx/sl).ravel(),(sy/sl).ravel(),520.,6,.52,61).reshape(h.shape); wild=fbm(E,N,scale=1500,oct=3,seed=62); rough=ridged(E,N,scale=170,oct=5,seed=63)-.42
    h=h+steep*(.45+.55*high)*(g*88*np.clip(1+1.1*wild,.3,1.8)+rough*52)
    # beds of limestone: ledges a few tens of metres apart, gently tilted
    b=(h+.24*E+.10*N+fbm(E,N,scale=900,oct=5,seed=64)*330)/(78+44*fbm(E,N,scale=2600,oct=2,seed=67)); fr=b-np.floor(b); led=np.where(fr<.72,fr*.55,.396+(fr-.72)*2.157)-fr; band=ss(-.12,.22,fbm(E,N,scale=620,oct=4,seed=68)); h=h+led*70*ss(.62,1.05,sl)*.55*band
    h=h*ss(15800,19000,D)-260*(1-ss(16500,20500,D)); v=np.stack([x,y,h],-1); 
    a=np.zeros_like(v); b_=np.zeros_like(v); a[1:-1]=v[2:]-v[:-2]; b_[:,1:-1]=v[:,2:]-v[:,:-2]; nn=np.cross(b_,a); nz=np.abs(nn[...,2])/np.maximum(np.linalg.norm(nn,axis=-1),1e-6)
    # snow: on what is not too steep, longer in gullies, less on blown ribs, more with height; shade keeps it lower
    al=(ab-2150)/1450.; shade=(sx*np.sin(0)+sy*np.cos(0))*0; lie=nz-.76+.26*np.clip(al,-1,1.1)-.24*g*np.clip(steep,0,1)+.24*fbm(E,N,scale=300,oct=5,seed=65)
    snow=ss(-.02,.10,lie)*ss(-.16,.10,al+.16*fbm(E,N,scale=900,oct=4,seed=66)-.10*g)
    np.savez(G+f'alps_{group}.npz',v=v.astype(np.float32),uv=np.stack([(E-405000)/65000,1-(5192000-N)/54000],-1).astype(np.float32),snow=snow.astype(np.float32),rib=np.clip(g*.5+.5,0,1).astype(np.float32),bed=fr.astype(np.float32)); print('alps',v.shape,'snow above 2600 m',snow[ab>2600].mean().round(2),round(time.time()-t0,1),'s')
if __name__=='__main__':
    for g_ in sys.argv[1:] or ['hero','village']: build(g_)
