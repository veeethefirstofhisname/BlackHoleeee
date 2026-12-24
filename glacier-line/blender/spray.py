"""Spray of the waterfall in the bridge scene: where the strands land, small clouds of fine water leave the rock, rise a little, drift with the wind and thin out, and drops jump. A function of time alone, so every picture can be made by itself, and the moving scene and the large still get the same. Lengths in points of a picture 1920 wide (one point is about 14 cm there)."""
import numpy as np,cv2
SRC=(dict(line=((1564,771),(1589,777),(1613,781),(1643,764)),n=70,k=.95,rise=23.,rad=(3.5,15.),col=(.42,.44,.45),drops=80),       # the foot of the fall, in the sun
     dict(line=((1572,766),(1613,772),(1650,757)),n=16,k=.26,rise=21.,rad=(9.,30.),col=(.40,.43,.45),drops=0,slow=2.1),       # the thin veil that hangs longer
     dict(line=((1666,591),(1693,574)),n=18,k=.6,rise=10.,rad=(2.5,8.),col=(.38,.40,.42),drops=26),                               # the ledge half way up
     dict(line=((1637,671),(1670,676)),n=16,k=.5,rise=7.,rad=(2.5,7.5),col=(.15,.175,.21),drops=16))                              # the bulge below it, in the shade
def _tiles(n=14,m=64):
    g=np.random.default_rng(5); o=[]
    for _ in range(n):
        a=sum(w*(lambda q:(q-q.mean())/q.std())(cv2.GaussianBlur(np.tile(g.normal(0,1,(m,m)).astype(np.float32),(3,3)),(0,0),s)[m:2*m,m:2*m]) for w,s in((1.,11.),(.8,5.5),(.55,2.8),(.3,1.4))); o.append(np.clip(.5+.32*a/a.std(),0,1).astype(np.float32))
    return o
TILE=_tiles()
def _on(line,u):
    P=np.array(line,float); d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; return np.interp(u*d[-1],d,P[:,0]),np.interp(u*d[-1],d,P[:,1])
def cloud(t,x0,y0,w,h,q=1.):
    """share covered and light (premultiplied) of the spray at time t in seconds, for the piece of the picture that starts at x0,y0 (in its own points), q: its points per point of a picture 1920 wide"""
    D=np.zeros((h,w),np.float32); C=np.zeros((h,w,3),np.float32)
    def put(cx,cy,r,o,col,tile=None,ang=0.,wide=1.):
        X,Y=(cx*q-x0),(cy*q-y0); R=r*q; n=int(np.ceil(R*2.3*wide))+1; a,b,c,d=max(int(X)-n,0),max(int(Y)-n,0),min(int(X)+n+2,w),min(int(Y)+n+2,h)
        if a>=c or b>=d: return
        yy,xx=np.mgrid[b:d,a:c].astype(np.float32); u,v=(xx-X)/(R*wide),(yy-Y)/R; e=np.exp(-(u*u+v*v)*1.35)
        if tile is not None: cs,sn=np.cos(ang),np.sin(ang); m=tile.shape[0]; e*=np.clip(-.18+1.55*cv2.remap(tile,((u*cs-v*sn)*11.5+m/2).astype(np.float32),((u*sn+v*cs)*11.5+m/2).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP),0,1.4)
        e=(e*o).astype(np.float32); D[b:d,a:c]+=e; C[b:d,a:c]+=e[...,None]*np.array(col,np.float32)
    for j,s in enumerate(SRC):
        for i in range(s['n']):
            z=np.random.default_rng([j,i]).random(2); P=(1.0+1.5*z[0])*s.get('slow',1.); p=t/P+z[1]; k=int(np.floor(p)); a=p-k; g=np.random.default_rng([j,i,k+4096]).random(9); T=a*P; f=(1-np.exp(-1.9*T))/1.9
            x,y=_on(s['line'],(i+g[0])/s['n']); x+=(g[1]-.5)*26*f+6.5*T; y+=-s['rise']*(.45+1.1*g[2])*f*1.6+1.6*T*T-1.; r=s['rad'][0]+(s['rad'][1]*(.65+.7*g[3])-s['rad'][0])*a**.62
            put(x,y,r,.19*s['k']*min(a/.09,1.)*(1-a)**1.45*(.55+.9*g[4]),s['col'],TILE[int(g[5]*len(TILE))],6.283*g[6]+(g[7]-.5)*1.1*T,1.+.35*g[8])
        for i in range(s['drops']):                                                             # drops thrown up: 5 metres a second at most, then they fall
            z=np.random.default_rng([j,i,77]).random(2); P=.45+.5*z[0]; p=t/P+z[1]; k=int(np.floor(p)); T=(p-k)*P; g=np.random.default_rng([j,i,k+9000]).random(5); x,y=_on(s['line'],g[0]); vy=-(10+30*g[1]**1.6)*(.5+.5*s['k']); yy=y+vy*T+35.*T*T
            if yy<y+5: put(x+(g[2]-.5)*42*T,yy,.50+.30*g[3],.46*(.35+.65*g[4]),[1.2*v for v in s['col']])
    A=1-np.exp(-D); return A,C/np.maximum(D,1e-6)[...,None]*A[...,None]
def before(Z,Zf,soft=1.7,deep=2.4):
    """how much of the spray stands before what the picture shows: the ledge in front of the foot hides it, softly, because a cloud has depth"""
    u=np.clip((Z-(Zf-deep))/soft,0,1); return (u*u*(3-2*u)).astype(np.float32)
def veil(Z,x0=0,y0=0,q=1.):
    """the share of the spray that is seen at every point of the piece of depth Z"""
    H,W=Z.shape; o=[]
    for j in (0,2,3): L=[_on(SRC[j]['line'],u) for u in np.linspace(.05,.95,15)]; o.append(float(np.median([Z[min(max(int(y*q-y0),0),H-1),min(max(int(x*q-x0),0),W-1)] for x,y in L])))
    y=(np.arange(H)+y0)/q; f=np.interp(y,[600,650,680,725],[o[1],o[2],o[2],o[0]]); w=before(Z.astype(np.float32),f[:,None].astype(np.float32))                         # single blades give single points in the depth: the cloud passes them softly
    k=2*int(round(1.5*q))+3; return np.clip(cv2.GaussianBlur(cv2.medianBlur((w*255).astype(np.uint8),min(k,9) if k>5 else 5).astype(np.float32)/255.,(0,0),1.5*q),0,1)
BOX=(1490,520,1750,850)                                                                         # the piece of the picture that spray can reach
if __name__=='__main__':                                                                        # big.exr out.exr picture: the spray of one picture of the scene in the large still
    import sys,os,OpenEXR; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from dark import rd,pick
    big,out,f=sys.argv[1],sys.argv[2],int(sys.argv[3]); A={n:v.copy() for n,v in rd(big).items()}; H,W=A[pick(A,'Combined.R')].shape; q=W/1920.; x0,y0,x1,y1=[int(v*q) for v in BOX]; sl=np.s_[y0:y1,x0:x1]
    Z=A[[n for n in A if 'Depth' in n][0]][sl]; a,c=cloud(f/25.,x0,y0,x1-x0,y1-y0,q); w=veil(Z,x0,y0,q); a=a*w; c=c*w[...,None]
    for i,k in enumerate('RGB'): n=pick(A,'Combined.'+k); A[n][sl]=A[n][sl]*(1-a)+c[...,i]
    t=out+'.tmp.exr'; OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},{n:np.ascontiguousarray(v.astype(np.float32)) for n,v in A.items()}).write(t); os.replace(t,out); print('written',out,'largest cover',round(float(a.max()),2))
