from terrain import *; from scipy.spatial import cKDTree
g=np.random.default_rng(11); t0=time.time()
FOR=np.load(G+'forest.npy').astype(np.float32)/255
def fsat(x,y):
    E,N=to_map(x,y); return map_coordinates(FOR,[(5192000-N)/10-.5,(E-405000)/10-.5],order=1,mode='nearest')
def grid(x0,x1,y0,y1,st):
    X,Y=np.meshgrid(np.arange(x0,x1,st),np.arange(y0,y1,st*.87)); X=X+(np.arange(X.shape[0])[:,None]%2)*st/2; X=X+g.uniform(-.36,.36,X.shape)*st; Y=Y+g.uniform(-.36,.36,X.shape)*st; return X.ravel(),Y.ravel()
def slope(x,y,e=6.): return np.hypot(height(x+e,y)-height(x-e,y),height(x,y+e)-height(x,y-e))/(2*e)
EYE=np.array(CAM['eye'])
def toptrain(az):
    """elevation angle (rad) of the coach roofs, and the distance of the track, seen from the camera"""
    d=np.linspace(0,170,400); p,_,_=rail(d); a=np.arctan2(p[:,0]-EYE[0],p[:,1]-EYE[1]); r=np.hypot(p[:,0]-EYE[0],p[:,1]-EYE[1]); m=(r>30)&(p[:,1]>30); o=np.argsort(a[m]); 
    return np.interp(az,a[m][o],np.arctan2(RZ+3.9-EYE[2],r[m][o])),np.interp(az,a[m][o],r[m][o]),np.interp(az,a[m][o],np.arctan2(RZ-1.2-EYE[2],r[m][o]))
MEAD=[(-215,775,150,105),(-330,1010,150,90),(-500,1250,170,110),(60,2120,520,330),(-420,2050,420,300),(330,1050,90,60)]    # clearings: x,y,rx,ry
def meadow(x,y):
    m=np.zeros(np.shape(x)); w=fbm(x,y,scale=90,oct=4,seed=61)*.9
    for a,b,c,d in MEAD: m=np.maximum(m,1-ss(.75,1.05,np.hypot((x-a)/c,(y-b)/d)+w))
    return np.maximum(m,ss(.15,.6,alpmask(np.asarray(x,float),np.asarray(y,float))))
def corridor(x,y,z,tt):
    """tallest tree that keeps the alp and the lake behind it in view"""
    r,a=polar(x,y); n=fbm(x,y,scale=38,oct=3,seed=234)+g.normal(0,.12,len(x)); e=np.where(r<600,np.maximum(np.degrees(tt)-.35,-8.1),-5.55-.05*np.maximum(a+20,0))+n*.55; e=e+np.maximum(-24.6-a,0)*1.9+np.maximum(-27.0-a,0)*3.; hm=AE[2]+r*np.tan(np.radians(e))-z; return np.where((a>-29.5)&(a<-9)&(r>34),hm,1e9)
def near():
    x,y=grid(-420,460,-260,640,4.3); r=np.hypot(x,y); z=height(x,y); s=slope(x,y,4.); rd,dd=rail_dist(x,y); ax=resample(AXIS,3.); da,_=cKDTree(ax[:,:2]).query(np.stack([x,y],-1))
    dens=np.clip(.86+fbm(x,y,scale=45,oct=3,seed=71)*1.5,0.1,1)*(1-meadow(x,y))*(1-ss(1.35,1.9,s)*.8); k=g.random(len(x))<dens
    k&=da>7.5; k&=cKDTree(resample(ROAD,2.)[:,:2]).query(np.stack([x,y],-1))[0]>4.; pt=resample(PATH,2.); dp,_=cKDTree(pt[:,:2]).query(np.stack([x,y],-1)); k&=dp>2.6; fu,ft=face_uv(x,y); k&=~((np.abs(ft-20)<125)&(fu>-13)&(fu<7)&(g.random(len(x))<.93)); ns=side(x,y,dd); k&=~((dd>L_ARC-3)&(dd<WALL_END+10)&(ns>0)&(ns<4.7)); k&=~((rd<8)&(dd>L_ARC-3)&(ns<0)); k&=~((rd<5.2)&(dd<=L_ARC-3)&(dd>-2)); k&=~((dd<-1)&(rd<10)&(z<RZ+20))
    age=fbm(x,y,scale=70,oct=3,seed=72)+g.normal(0,.22,len(x)); idx=np.clip(np.digitize(age,[-.42,-.28,-.14,0,.12,.26,.42]),0,7); idx=7-idx
    scl=g.uniform(.82,1.18,len(x)); H=np.array([27,24,21.5,19,16,12.5,8.5,5.])
    edge=np.minimum(ss(7,24,da),1); scl*=.55+.45*edge                                     # smaller by the water
    # keep the picture open: shrink or drop whatever would stand in front of bridge, train and lake
    az=np.arctan2(x-EYE[0],y-EYE[1]); rr=np.hypot(x-EYE[0],y-EYE[1]); tt,rt,db=toptrain(az); inview=(y>EYE[1]+4)&(az>np.radians(-44))&(az<np.radians(34))
    front=inview&(rr<rt-2); w_=np.clip(np.sin(x*.21)+np.sin(y*.17),-1,1); da_=np.degrees(az); lim=db-np.radians(np.interp(da_,[-40,-24,-14,-7,-3,2,14,20,27,33],[3.2,2.2,2.6,5.,11,14,15,12,9,8])+2.2*w_)
    hmax=EYE[2]+rr*np.tan(lim)-z; h=H[idx]*scl; bad=front&(h>hmax); scl=np.where(bad,hmax/H[idx],scl)
    beh=inview&(rr>rt+2)&(az>np.radians(-19.5))&(az<np.radians(12)); hm2=EYE[2]+rr*np.tan(tt-np.radians(.35))-z; scl=np.where(beh&(h>hm2),hm2/H[idx],scl); hm3=corridor(x,y,z,tt); h=H[idx]*scl; scl=np.where(~front&(h>hm3),hm3/H[idx],scl)
    # clear view down to the stream and the path under the arches: whatever stands in front stays low
    ax2=bed()[::6].copy(); ax2[:,2]-=RZ; ax2=ax2[(ax2[:,1]>97)&(ax2[:,1]<300)]; qa=np.arctan2(ax2[:,0]-EYE[0],ax2[:,1]-EYE[1]); qr=np.hypot(ax2[:,0]-EYE[0],ax2[:,1]-EYE[1]); qe=np.arctan2(RZ+ax2[:,2]-EYE[2],qr)
    pw=resample(PATH,1.5); pw=pw[(pw[:,1]>80)&(pw[:,1]<108)]; pz=height(pw[:,0],pw[:,1]); pa_=np.arctan2(pw[:,0]-EYE[0],pw[:,1]-EYE[1]); pr_=np.hypot(pw[:,0]-EYE[0],pw[:,1]-EYE[1]); pe_=np.arctan2(pz-EYE[2],pr_)
    for a_,r_,e_ in zip(pa_,pr_,pe_): h_=H[idx]*scl; blk=(np.abs(az-a_)<.10*h_/np.maximum(rr,1)+1.3/r_)&(rr<r_-1); hs=EYE[2]+rr*np.tan(e_-.012)-z; scl=np.where(blk&(h_>hs),np.maximum(hs,0.)/H[idx],scl)
    for a_,r_,e_ in zip(qa,qr,qe): h_=H[idx]*scl; blk=(np.abs(az-a_)<.10*h_/np.maximum(rr,1)+2.2/r_)&(rr<r_-3)&(a_>np.radians(-3.4)); hs=EYE[2]+rr*np.tan(e_-.02)-z; scl=np.where(blk&(h_>hs),np.maximum(hs,0.)/H[idx],scl)
    # pick a fitting smaller tree instead of a squeezed tall one
    h=H[idx]*scl; k&=h>1.9; small=scl<.62; j=np.argmin(np.abs(H[None]-h[:,None]),1); idx=np.where(small,j,idx); scl=np.where(small,h/H[idx],scl)
    for (cx,cy) in np.array([rail([q])[0][0] for q in np.arange(0,L_ARC,2.)]): k&=np.hypot(x-cx,y-cy)>3.6
    k&=(rr>9)|(z+h<EYE[2]-3)
    return x[k],y[k],z[k],idx[k],scl[k]
def mids():
    x,y=grid(-1750,1750,-900,3150,5.2); r=np.hypot(x,y); z=height(x,y); ins=((x>-420)&(x<460)&(y>-260)&(y<640)); s=slope(x,y,8.)
    dens=np.clip(.95+fbm(x,y,scale=130,oct=4,seed=73)*1.3,.05,1)*(1-meadow(x,y))*(1-ss(1.5,2.1,s)); k=(~ins)&(g.random(len(x))<dens)&(z>3.0)
    ax=resample(AXIS,6.); da,_=cKDTree(ax[:,:2]).query(np.stack([x,y],-1)); k&=da>8
    az=np.arctan2(x-EYE[0],y-EYE[1]); r=np.hypot(x-EYE[0],y-EYE[1]); tt,_,_=toptrain(az); beh=(az>np.radians(-19.5))&(az<np.radians(12))&(y>0); hm=EYE[2]+r*np.tan(tt-np.radians(.25))-z; scl=g.uniform(.72,1.15,len(x)); H=np.array([27,24,21.5,19,16,12.5]); idx=g.choice(6,len(x),p=[.2,.22,.2,.18,.12,.08]); h=H[idx]*scl; scl=np.where(beh&(h>hm),hm/H[idx],scl); hm3=corridor(x,y,z,tt); h=H[idx]*scl; scl=np.where(h>hm3,hm3/H[idx],scl); k&=scl>.18
    return x[k],y[k],z[k],idx[k],scl[k]
def fars(a0,a1,rmax,st):
    x,y=grid(-rmax,rmax,-rmax,rmax,st); r=np.hypot(x,y); a=np.degrees(np.arctan2(x,y)); k=(r<rmax)&(a>a0)&(a<a1)&~((x>-1750)&(x<1750)&(y>-900)&(y<3150)); x,y,r=x[k],y[k],r[k]
    f=fsat(x,y); k=g.random(len(x))<np.clip(f*1.5+.30,0,1)*(1-ss(.72,1.,r/rmax)*.5); x,y=x[k],y[k]; z=height(x,y); k=z>4; x,y,z=x[k],y[k],z[k]; idx=g.choice(6,len(x),p=[.2,.22,.2,.18,.12,.08]); return x,y,z,idx,g.uniform(.75,1.2,len(x))*(1+.25*ss(3000,7000,np.hypot(x,y)))
if __name__=='__main__':
    out={}
    for n,f in (('near',near),('mid',mids),('far',lambda:fars(-42,34,8200,9.0))):
        x,y,z,i,s=f(); out[n]=np.stack([x,y,z-.15*s,i,s,g.uniform(0,6.283,len(x))],-1).astype(np.float32); print(n,len(x),round(time.time()-t0,1))
    np.savez(G+'trees.npz',**out)
