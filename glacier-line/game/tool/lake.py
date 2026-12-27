"""the surfaces of the two lakes: flat, reaching a little under the shore, so that the ground itself draws the shore line"""
import sys,os,json; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np,cv2,glm,model; from scipy.ndimage import label; mo=model.mo
W0='/tmp/claude-0/s/952884577171/scratchpad/'; V=W0+'b3d/game/valley/'; OUT=W0+'b3d/game/pkg/lake/'
def flat(m,x0,y0,st,z,name,IX):
    """cells -> as few triangles as possible"""
    h,w=m.shape; i=np.arange((h+1)*(w+1)).reshape(h+1,w+1); a,b,c,d=(q[m] for q in(i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1])); f=np.concatenate([np.stack([a,b,c],-1),np.stack([a,c,d],-1)]); u=np.unique(f); k=np.zeros(i.size,np.int64); k[u]=np.arange(len(u)); f=k[f].astype(np.uint32); v=np.stack([u%(w+1)*st,u//(w+1)*st,u*0.],-1).astype(np.float32); out=np.empty(f.size,np.uint32); r=np.zeros(1,np.float32); L=np.zeros((len(v),1),np.float32)
    n=mo.simplify_with_attributes(out,f.reshape(-1).copy(),v,L,np.ones(1,np.float32),target_index_count=0,target_error=.01,options=mo.SIMPLIFY_LOCK_BORDER|mo.SIMPLIFY_ERROR_ABSOLUTE,result_error=r); g=out[:n].reshape(-1,3); area=lambda t:np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]).astype(np.float64),axis=1).sum()/2
    assert abs(area(g)/area(f)-1)<1e-4; no=np.zeros_like(v); no[:,2]=1; at=[float(x0),float(y0),float(z)]; b=glm.write(OUT+name+'.glm',v,no,np.zeros((len(v),0),np.float32),g,[['lake_game',0,len(g)]],step=.25,nbit=8,name=name,lib='water_game',kind='water',at=at); q=v[np.unique(g)]; IX[name]=[*np.round([*(q.min(0)+at),*(q.max(0)+at)],1).tolist(),len(g),b]; print(name,'%.2f km2'%(area(f)/1e6),'triangles',len(f),'->',len(g),b,'bytes')
def grow(m,r): return cv2.dilate(m.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))>0
def bays(big):
    """the bays that the finished ground has and the map does not (the harbour, the mouth of the stream): everything below the level of the lake that hangs together with it. Read from the ground tiles as they are, so run this again after the ground has changed"""
    import quick; X0,Y0,ST,NX,NY=quick.X0,quick.Y0,quick.ST,quick.NX,quick.NY; H=np.full((NY,NX),-50.,np.float32); C=np.zeros((NY,NX,3),np.float32); w=np.zeros((NY,NX),bool); g=big[20:20+NY,8:8+NX]; w[:len(g)]=g; w[len(g):]=g[-1:]
    for k,(a,b,s,*_) in json.load(open(quick.PK+'land/index.json')).items():
        i,j,m=int((b-Y0)/ST),int((a-X0)/ST),int(s/ST)
        if w[max(i-60,0):i+m+60,max(j-60,0):j+m+60].any(): Q,v,_n,c,f=glm.read(quick.PK+'land/'+k+'.glm'); quick.ras(H,C,v.astype(float)+np.array(Q['at']),c.astype(float),f.astype(np.int64),X0,Y0,ST,False,np.zeros(3))
    low=(H>-49)&(H<.05); l,_=label(low|w,np.ones((3,3))); on=np.unique(l[w]); new=np.isin(l,on[on>0])&low&~w; o=np.zeros(big.shape,bool); o[20:,8:8+NX]=new[:len(big)-20]; print('bays',int(new.sum()*4),'m2'); return big|o
RINGS=[(.5,32),(1,64),(2,128),(4,256),(8,512)]                                        # cell and half width of the squares around the eye
def around():
    """the water around the eye: squares in one another, fine inside and coarse outside, without cracks. The material moves it with the eye in steps of 8 m (LakeEye) and lifts it with the waves"""
    P={}; F=[]; key=lambda x,y:P.setdefault((x,y),len(P))
    for n,(s,b) in enumerate(RINGS):
        a=RINGS[n-1][1] if n else 0; k=int(b/s); edge=n+1<len(RINGS)
        def at(i,j):                                                                    # points on the outer line that the next, coarser square does not have fall together with their neighbour
            if edge and abs(j)==k and i%2: i-=1
            if edge and abs(i)==k and j%2: j-=1
            return key(i*s,j*s)
        for j in range(-k,k):
            for i in range(-k,k):
                if n and -a<=i*s and (i+1)*s<=a and -a<=j*s and (j+1)*s<=a: continue
                q=at(i,j),at(i+1,j),at(i+1,j+1),at(i,j+1)
                one=(i==j) if i in(-k,k-1) and j in(-k,k-1) else (i+j)%2                 # the corner cells are cut towards the corner
                for t in((q[0],q[1],q[2]),(q[0],q[2],q[3])) if one else ((q[0],q[1],q[3]),(q[1],q[2],q[3])):
                    if len(set(t))==3: F.append(t)
    v=np.array([p+(0.,) for p in P],np.float32); f=np.array(F,np.uint32); no=np.zeros_like(v); no[:,2]=1; w=2*RINGS[-1][1]
    e=v[f[:,1]]-v[f[:,0]]; g=v[f[:,2]]-v[f[:,0]]; A=(e[:,0]*g[:,1]-e[:,1]*g[:,0])/2; assert A.min()>0 and abs(A.sum()-w*w)<1e-3*w,(A.min(),A.sum(),w*w)
    E=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1); u,c=np.unique(E,axis=0,return_counts=True); rim=u[c==1]; assert c.max()==2 and (np.abs(v[rim]).max(2)==RINGS[-1][1]).all(),'a crack'
    b=glm.write(OUT+'near.glm',v,no,np.zeros((len(v),0),np.float32),f,[['lake_near',0,len(f)]],step=.25,nbit=8,name='near',lib='water_game',kind='water',at=[0.,0.,0.]); print('near',len(v),'points',len(f),'triangles')
def make():
    os.makedirs(OUT,exist_ok=True); IX={}; around(); q=np.load(V+'lakes2.npz'); big,tarn=bays(q['big']>0),q['tarn']>0; R=np.load(W0+'dem/r20.npy'); l,_=label(np.abs(R)<.35); b=np.bincount(l.ravel()); b[0]=0; far=grow(l==b.argmax(),1)
    # one grid of 16 m over 36 km: the far part from the 20 m map, the middle from the fine one
    N=2250; c=(np.arange(N)+.5)*16-18000; far=far[np.ix_(((c+18000)/20).astype(int),((c+18000)/20).astype(int))]; pool=lambda m:grow(m,5)[:4096,:3600].reshape(512,8,450,8).any((1,3)); i,j=int((-2600+18000)/16),int((-3600+18000)/16); assert (i*16-18000,j*16-18000)==(-2608,-3600); m=far.copy(); near=np.zeros((512,450),bool); near=pool(np.roll(big,4,0)); near[-1]=near[-2]; m[i:i+512,j:j+450]=near; flat(m,-18000,-18000,16.,0.,'lake',IX)      # rows start at -2608: four cells of 2 m further south
    flat(pool(np.roll(tarn,4,0)),-3600,-2608,16.,float(q['lv']),'tarn',IX); json.dump(IX,open(OUT+'index.json','w')); print(IX)
if __name__=='__main__': make()
