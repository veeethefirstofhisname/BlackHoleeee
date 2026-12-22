"""plants on the steep bank at the foot of the bridge wall, which the general planting leaves bare"""
from scene import *
def wallfoot(y0=22.,y1=62.,n=2600,seed=5):
    q=np.load(G+'near.npz')['v']; X0,Y0=q[0,0,0],q[0,0,1]; st=q[0,1,0]-q[0,0,0]; Z=q[...,2].astype(float); gy,gx=np.gradient(Z,st); g=np.random.default_rng(seed)
    r=np.sqrt(g.uniform(86.**2,97.75**2,n)); a=g.uniform(math.asin((y0-55)/97.),math.asin((y1-55)/97.),n); x,y=86-r*np.cos(a),55+r*np.sin(a)
    def at(A): j,i=(x-X0)/st,(y-Y0)/st; i0,j0=i.astype(int),j.astype(int); b,c=i-i0,j-j0; return A[i0,j0]*(1-b)*(1-c)+A[i0+1,j0]*b*(1-c)+A[i0,j0+1]*(1-b)*c+A[i0+1,j0+1]*b*c
    z=at(Z); nx,ny=-at(gx)*.45,-at(gy)*.45; up=np.stack([nx,ny,np.ones(n)],-1); up/=np.linalg.norm(up,axis=1,keepdims=True); t=g.uniform(0,6.283,n); xa=np.stack([np.cos(t),np.sin(t),np.zeros(n)],-1); xa-=up*(xa*up).sum(1,keepdims=True); xa/=np.linalg.norm(xa,axis=1,keepdims=True); ya=np.cross(up,xa); R=np.stack([np.arctan2(xa[:,1],xa[:,0]),np.arctan2(ya[:,2],up[:,2]),-np.arcsin(np.clip(xa[:,2],-1,1))],-1)
    P=load_coll('plants',('grass','fern','bush','herbs')); kind=g.choice(4,n,p=[.80,.10,.04,.06]); close=r>94.5
    for k,(c,m,s0,s1) in enumerate((('grass',5,.55,1.25),('fern',4,.6,1.3),('bush',6,.14,.40),('herbs',14,.7,1.3))):
        i=(kind==k)&(close|(g.random(n)<.55)); s=g.uniform(s0,s1,n); a_=np.c_[x,y,z-.03*s,g.integers(0,m,n),s,R][i].astype(np.float32); instancer('foot_'+c,a_,P[c])
    print('foot of the wall',n)
