"""the waterfall as a loop: every drop runs down its own way (geo/fallpaths.npz) and is drawn as a short streak; the water comes in packets that fall with it, over still ropes of thick and thin water.
water(k) gives the streaks of picture k: points (n,K,3), radius (n,K), how opaque (n)"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter1d
G=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/geo/'; FPS=25.; DT=.03; NF=72; T_=NF/FPS/DT; K=6                     # 72 pictures = 2.88 s = 96 steps of the simulation
q=np.load(G+'fallpaths.npz'); H,L,HIT,side,lo,hi=q['H'],q['L'].astype(int),q['hits'],q['side'].astype(float),q['lo'],q['hi']; N=len(H); g=np.random.default_rng(77)
def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def grain(seed,sx,sz):                                                                 # the same still pattern as in mk_fall.py
    S_=np.array([sx,sx,sz]); f=np.random.default_rng(seed).normal(0,1,np.ceil((hi-lo)/S_).astype(int)+3); return lambda p:map_coordinates(f,((p-lo)/S_).T,order=2,mode='nearest')
G1,G2,G3=grain(31,.15,1.5),grain(32,.34,2.6),grain(33,.8,1.1)
def braid(m): w=G1(m)*.9+G2(m)*1.0+G3(m)*.55; return 1/(1+np.exp(-1.9*(w-.10)))
# packets: a pattern over (time at the lip, place along the lip) that repeats after one loop
nt,ns=int(T_),96; X0,DX=-1.6,.035
def pattern(seed,st,sp): f=np.random.default_rng(seed).normal(0,1,(nt,ns)); f=gaussian_filter1d(f,st,axis=0,mode='wrap'); f=gaussian_filter1d(f,sp,axis=1,mode='nearest'); return f/f.std()
PK=pattern(5,1.5,2.4)*.75+pattern(6,3.6,6.)*.65+pattern(7,8.,14.)*.40; PK=1/(1+np.exp(-2.9*(PK-.0)))
def packet(t,x): return map_coordinates(PK,[np.mod(t,nt),np.clip((x-X0)/DX,0,ns-1)],order=1,mode='grid-wrap')
PER=21.                                                                               # streaks on one way at any time
D0,D1=.045,.17                                                                        # how long the water runs while a streak is drawn, in seconds
m_=PER*T_/L; c_=np.floor(m_+g.random(N)).astype(int); I=np.repeat(np.arange(N),c_); M=len(I); PH=g.random(M)*T_; DU=g.uniform(D0,D1,M)/DT; JT=g.normal(0,.030,(M,1,3)).astype(np.float32); RA=g.uniform(.0040,.0105,M)*(1+1.6*(g.random(M)<.08)); U=g.random(M); AL=g.beta(1.6,3.0,M); U_=np.linspace(0,1,K)
SHAPE=np.sin(np.pi*(.10+.82*U_))**.8
def at(i,s): a=np.floor(s).astype(int); f=(s-a)[...,None]; return H[i,a]*(1-f)+H[i,np.minimum(a+1,H.shape[1]-1)]*f
def water(k):
    t=(k%NF)/FPS/DT; P,R,A=[],[],[]
    for n in range(int(np.ceil(H.shape[1]/T_))+1):
        s0=PH+t+n*T_-T_; ok=(s0>=0)&(s0+DU<L[I]-1); j=np.nonzero(ok)[0]
        if not len(j): continue
        s=s0[j,None]+DU[j,None]*U_[None]; p=at(I[j][:,None],s)+JT[j]; w=braid(p[:,K//2].astype(float)); pk=packet(t-s0[j],side[I[j]])                                      # the packet a drop belongs to: when it left the lip
        kp=(.10+.90*w)*(.12+1.25*pk); a=np.clip((kp-U[j])/.14+.5,0,1)*np.clip(AL[j]*(.45+.75*w)*(.52+.78*pk),.04,.90)*ss(0,2.5,s0[j])*ss(0,5.,L[I[j]]-1-s0[j]-DU[j]); on=a>.02; P.append(p[on]); R.append(RA[j][on][:,None]*SHAPE[None]); A.append(a[on])
    return np.concatenate(P).astype(np.float32),np.concatenate(R).astype(np.float32),np.concatenate(A).astype(np.float32)
# spray where the water strikes the rock: every droplet flies for up to half a second, more of them when a packet arrives
jx=np.argwhere(HIT[:N]>1.6); jx=jx[jx[:,1]<L[jx[:,0]]]; w_=HIT[jx[:,0],jx[:,1]]**1.5; FLY=.55/DT; MN=int(16000*T_/FLY); mj=jx[g.choice(len(jx),MN*2,p=w_/w_.sum())]; te=g.random(MN*2)*T_; keep=g.random(MN*2)<np.clip(.15+1.0*packet(te-mj[:,1],side[mj[:,0]]),0,1); mj,te=mj[keep][:MN],te[keep][:MN]
MP0=H[mj[:,0],np.minimum(mj[:,1],H.shape[1]-1)].astype(float); MV=g.normal(0,.55,(len(mj),3))+np.array([-.25,-.35,.50]); MR=g.uniform(.004,.010,len(mj)); ME=g.uniform(.02,.06,len(mj))
def spray(k):
    t=(k%NF)/FPS/DT; a=np.mod(t-te,T_)*DT; on=a<.55; a=a[on][:,None]; v=MV[on]; p=MP0[on]+v*a+np.array([0,0,-4.9])*a**2*.6; e=(v+np.array([0,0,-9.8])*a*.6)*ME[on][:,None]; P=(p[:,None]+e[:,None]*np.linspace(-.5,.5,3)[None,:,None]).astype(np.float32); return P,np.repeat(MR[on][:,None],3,1).astype(np.float32),(.30*ss(0,.04,a[:,0])*ss(0,.20,.55-a[:,0])).astype(np.float32)
if __name__=='__main__':
    import time,cv2
    from layout import VIEWS
    t0=time.time(); V=VIEWS['hero']; e=np.array(V['eye'],float); y,p=np.radians(V['yaw']),np.radians(V['pitch']); F=np.array([np.sin(y)*np.cos(p),np.cos(y)*np.cos(p),np.sin(p)]); Rr=np.array([np.cos(y),-np.sin(y),0.]); Uu=np.cross(Rr,F); W,Hh=1920,1074; FL=W/2/np.tan(np.radians(V['fov']/2)); up=3; x0,y0,x1,y1=1540,460,1790,830
    def lay(P,R_,A_):
        n,k=P.shape[:2]; m=6; u=np.linspace(0,k-1,m*(k-1)+1); i=np.minimum(u.astype(int),k-2); f=(u-i)[None,:,None]; q=P[:,i]*(1-f)+P[:,i+1]*f; r=R_[:,i]*(1-f[...,0])+R_[:,i+1]*f[...,0]; X=q-e; z=X@F; px=(W/2+FL*(X@Rr)/z-x0)*up; py=(Hh/2-FL*(X@Uu)/z-y0)*up; ln=np.zeros_like(px); d=np.hypot(np.diff(px,axis=1),np.diff(py,axis=1)); ln[:,1:]+=d/2; ln[:,:-1]+=d/2; wd=2*r*FL/z*up; o=ln*wd*A_[:,None]; ix,iy=np.floor(px).astype(int),np.floor(py).astype(int); ok=(ix>=0)&(iy>=0)&(ix<(x1-x0)*up)&(iy<(y1-y0)*up); return np.bincount((iy*(x1-x0)*up+ix)[ok],o[ok],(x1-x0)*(y1-y0)*up*up).reshape((y1-y0)*up,(x1-x0)*up).astype(np.float32)
    if 'still' in sys.argv: w=np.load(G+'water.npz'); D=cv2.GaussianBlur(lay(w['streak'],w['streak_r'],w['streak_a'])+lay(w['mist'],np.repeat(w['mist_r'][:,None],3,1),np.full(len(w['mist']),.30)),(0,0),.8); al=1-np.exp(-D); print('the still picture: covered',round(float(al.mean()),4)); np.save(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/z_fall0.npy',cv2.resize(al,(x1-x0,y1-y0),interpolation=cv2.INTER_AREA))
    O=[]
    for k in [int(v) for v in sys.argv[1].split(',')]:
        a=lay(*water(k)); b=lay(*spray(k)); D=cv2.GaussianBlur(a+b,(0,0),.8); al=1-np.exp(-D); O.append(cv2.resize(al,(x1-x0,y1-y0),interpolation=cv2.INTER_AREA)); print('picture',k,'streaks',len(water(k)[0]),'spray',len(spray(k)[0]),'covered',round(float(al.mean()),4),round(time.time()-t0,1),flush=True)
    np.save(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/out/z_fall.npy',np.stack(O))
