"""the surfaces of the two lakes: flat, reaching a little under the shore, so that the ground itself draws the shore line"""
import sys,os,json; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np,cv2,glm,model; from scipy.ndimage import label; mo=model.mo
W0='/tmp/claude-0/s/952884577171/scratchpad/'; V=W0+'b3d/game/valley/'; OUT=W0+'b3d/game/pkg/lake/'
def flat(m,x0,y0,st,z,name,IX):
    """cells -> as few triangles as possible"""
    h,w=m.shape; i=np.arange((h+1)*(w+1)).reshape(h+1,w+1); a,b,c,d=(q[m] for q in(i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1])); f=np.concatenate([np.stack([a,b,c],-1),np.stack([a,c,d],-1)]); u=np.unique(f); k=np.zeros(i.size,np.int64); k[u]=np.arange(len(u)); f=k[f].astype(np.uint32); v=np.stack([u%(w+1)*st,u//(w+1)*st,u*0.],-1).astype(np.float32); out=np.empty(f.size,np.uint32); r=np.zeros(1,np.float32); L=np.zeros((len(v),1),np.float32)
    n=mo.simplify_with_attributes(out,f.reshape(-1).copy(),v,L,np.ones(1,np.float32),target_index_count=0,target_error=.01,options=mo.SIMPLIFY_LOCK_BORDER|mo.SIMPLIFY_ERROR_ABSOLUTE,result_error=r); g=out[:n].reshape(-1,3); area=lambda t:np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]).astype(np.float64),axis=1).sum()/2
    assert abs(area(g)/area(f)-1)<1e-4; no=np.zeros_like(v); no[:,2]=1; at=[float(x0),float(y0),float(z)]; b=glm.write(OUT+name+'.glm',v,no,np.zeros((len(v),0),np.float32),g,[['lake_game',0,len(g)]],step=.25,nbit=8,name=name,lib='water_game',kind='water',at=at); q=v[np.unique(g)]; IX[name]=[*np.round([*(q.min(0)+at),*(q.max(0)+at)],1).tolist(),len(g),b]; print(name,'%.2f km2'%(area(f)/1e6),'triangles',len(f),'->',len(g),b,'bytes')
def grow(m,r): return cv2.dilate(m.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))>0
def make():
    os.makedirs(OUT,exist_ok=True); IX={}; q=np.load(V+'lakes2.npz'); big,tarn=q['big']>0,q['tarn']>0; R=np.load(W0+'dem/r20.npy'); l,_=label(np.abs(R)<.35); b=np.bincount(l.ravel()); b[0]=0; far=grow(l==b.argmax(),1)
    # one grid of 16 m over 36 km: the far part from the 20 m map, the middle from the fine one
    N=2250; c=(np.arange(N)+.5)*16-18000; far=far[np.ix_(((c+18000)/20).astype(int),((c+18000)/20).astype(int))]; pool=lambda m:grow(m,5)[:4096,:3600].reshape(512,8,450,8).any((1,3)); i,j=int((-2600+18000)/16),int((-3600+18000)/16); assert (i*16-18000,j*16-18000)==(-2608,-3600); m=far.copy(); near=np.zeros((512,450),bool); near=pool(np.roll(big,4,0)); near[-1]=near[-2]; m[i:i+512,j:j+450]=near; flat(m,-18000,-18000,16.,0.,'lake',IX)      # rows start at -2608: four cells of 2 m further south
    flat(pool(np.roll(tarn,4,0)),-3600,-2608,16.,float(q['lv']),'tarn',IX); json.dump(IX,open(OUT+'index.json','w')); print(IX)
if __name__=='__main__': make()
