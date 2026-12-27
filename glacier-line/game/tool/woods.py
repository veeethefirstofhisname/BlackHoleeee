"""woods far from every place a player can reach: whole pieces of forest instead of single trees. A piece is a round patch of trees that stand upright on sloping ground;
there are pieces for four slopes, three mixtures and two sizes, and they overlap, so that the forest closes.
woods.py parts      pkg/woods/<s|l><mixture 0-2>_<slope 0-3>_<0-1>.glm   (made of the distant tree models)"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import glm,os,time,numpy as np; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
W0='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; PK=W0+'game/pkg/'; OUT=PK+'woods/'; SL=.35; SIZE=dict(s=(16.,26.,4.9),l=(30.,48.,5.9)); MIX=(.05,.40,.86); g=np.random.default_rng(515)
HS=np.array([27,24,21.5,19,16,12.5])
NAMES=['woods/%s%d_%d_%d'%(z,m,s,v) for z in 'sl' for m in range(3) for s in range(4) for v in range(2)]
def kind(size,mix,slope,var): return (24 if size=='l' else 0)+mix*8+slope*2+var
def leaves(name,slot):
    """the leaf part of a tree as separate twigs: corners, normals, layers, triangles, and to which twig they belong"""
    H,v,n,c,f=glm.read(PK+name+'.glm'); a,b=next((p[1],p[2]) for p in H['parts'] if p[0]==slot); f=f[a:a+b]; u,inv=np.unique(f,return_inverse=True); f=inv.reshape(-1,3); v,n,c=v[u].astype(float)+np.array(H.get('at',[0,0,0])),n[u],c[u]; w=np.unique(np.round(v,3),axis=0,return_inverse=True)[1].ravel()[f]; k,l=connected_components(coo_matrix((np.ones(len(f)*2),(np.r_[w[:,0],w[:,1]],np.r_[w[:,1],w[:,2]])),shape=(w.max()+1,)*2),directed=False); q=np.zeros(len(v),int); q[f.ravel()]=np.repeat(l[w[:,0]],3); return v,n,c,f,np.unique(q,return_inverse=True)[1].ravel()
def thin(T,keep,grow):
    """fewer but larger twigs"""
    v,n,c,f,q=T; k=q.max()+1; on=g.random(k)<keep; cnt=np.bincount(q); m=np.stack([np.bincount(q,v[:,i])/cnt for i in range(3)],-1); v=m[q]+(v-m[q])*grow; o=on[q[f[:,0]]]; f=f[o]; u,inv=np.unique(f,return_inverse=True); return v[u],n[u],c[u],inv.reshape(-1,3)
def trunk(h,r,top):
    a=np.arange(5)*2*np.pi/5; v=np.concatenate([np.stack([np.cos(a)*r,np.sin(a)*r,np.full(5,-2.5)],-1),[[0,0,h*top]]]); n=np.concatenate([np.stack([np.cos(a),np.sin(a),a*0],-1),[[0,0,1.]]]); return v,n,np.zeros((6,4)),np.array([[i,(i+1)%5,5] for i in range(5)])
def spots(r,d):
    """places with about the same distance to each other, thinner at the rim"""
    P=np.zeros((0,2))
    for q in g.uniform(-r*1.12,r*1.12,(9000,2)):
        e=np.hypot(*q)
        if e>r*1.12 or g.random()<np.clip((e/r-.84)/.28,0,1)**.8: continue
        if len(P)==0 or np.min(np.hypot(*(P-q).T))>d*g.uniform(.80,1.06): P=np.concatenate([P,q[None]])
    return P
def parts():
    os.makedirs(OUT,exist_ok=True); t0=time.time(); sp=[leaves('trees_so%d'%k,'spruce_leaf_far') for k in range(6)]; bf=[leaves('broad_bf%d'%k,'broadleaf') for k in range(5)]; tot=[0,0]
    for z in 'sl':
        r,_,d=SIZE[z]
        for m in range(3):
            for s in range(4):
                for v_ in range(2):
                    P=spots(r,d*(1+.22*MIX[m])); V={0:[],1:[],2:[]}; nT=len(P); age=g.normal(0,.24,2)
                    for x,y in P:
                        br=g.random()<MIX[m]; sid=g.random(); t=g.uniform(0,2*np.pi); R=np.array([[np.cos(t),-np.sin(t),0],[np.sin(t),np.cos(t),0],[0,0,1]]); at=np.array([x,y,SL*s*x-.3])
                        if br: k=g.integers(0,5); T=bf[k]; sc=g.uniform(.78,1.2); T=thin(T,1.,1.) if z=='s' else thin(T,.62,1.27); h=14.*sc; tr=trunk(h,.16*sc,.55); slot=1
                        else: k=int(np.clip(round(1.9+1.5*g.normal()+2*np.sin(x/9+age[0])),0,5)); T=sp[k]; sc=g.uniform(.84,1.18); T=thin(T,1.,1.) if z=='s' else thin(T,.46,1.42); h=HS[k]*sc; tr=trunk(h,.011*h,.86); slot=0
                        v,n,c,f=T; c=np.column_stack([c[:,:3],np.full(len(c),sid)]); V[slot].append((v*sc@R.T+at,n@R.T,c,f)); v,n,c,f=tr; c=c.copy(); c[:,3]=sid; V[2].append((v@R.T+at,n@R.T,c,f))
                    vv,nn,cc,ff,pp=[],[],[],[],[]; o=0; a=0
                    for slot,nm in((0,'wood_spruce'),(1,'wood_broad'),(2,'wood_bark')):
                        b=a
                        for v,n,c,f in V[slot]: vv.append(v); nn.append(n); cc.append(c); ff.append(f+o); o+=len(v); b+=len(f)
                        if b>a: pp.append([nm,a,b-a])
                        a=b
                    vv,nn,cc,ff=(np.concatenate(q) for q in(vv,nn,cc,ff)); nn/=np.maximum(np.linalg.norm(nn,axis=-1,keepdims=True),1e-9); name='%s%d_%d_%d'%(z,m,s,v_); by=glm.write(OUT+name+'.glm',vv,nn,cc,ff,pp,step=.01 if z=='s' else .02,nbit=9,cstep=[1/256.]*4,name='woods/'+name,lib='game',kind='solid',at=[0,0,0]); tot[0]+=len(ff); tot[1]+=os.path.getsize(OUT+name+'.glm')
            print(z,m,'trees in a piece',nT,'triangles',len(ff),round(time.time()-t0,1),'s',flush=True)
    print('pieces',len(NAMES),'%.2f M triangles %.1f MB'%(tot[0]/1e6,tot[1]/1e6))
def carpet(size,box,dense,height,shrink,rnd,broad):
    """places for the pieces. dense(x,y) 0..1 = chance that a wood stands here, height(x,y), shrink(x,y,z) = size of the trees, broad(x,y,z) = share of broadleaved trees"""
    r,sp,_=SIZE[size]; x0,y0,x1,y1=box; X,Y=np.meshgrid(np.arange(x0,x1,sp),np.arange(y0,y1,sp*.866)); X=X+(np.arange(X.shape[0])[:,None]%2)*sp/2; X=X+rnd.uniform(-.17,.17,X.shape)*sp; Y=Y+rnd.uniform(-.17,.17,X.shape)*sp; x,y=X.ravel(),Y.ravel(); k=rnd.random(len(x))<dense(x,y); x,y=x[k],y[k]
    a=np.arange(8)*np.pi/4; Q=np.stack([height(x+np.cos(b)*r*.62,y+np.sin(b)*r*.62) for b in a],0); z0=height(x,y); m=(Q.sum(0)+z0)/9; gx=(Q*np.cos(a)[:,None]).sum(0)/4/(r*.62); gy=(Q*np.sin(a)[:,None]).sum(0)/4/(r*.62); res=np.sqrt(((Q-(m+gx*np.cos(a)[:,None]*r*.62+gy*np.sin(a)[:,None]*r*.62))**2).mean(0)); sl=np.hypot(gx,gy); ok=np.isfinite(m)&(sl<1.32)&(z0>1.5); x,y,z,gx,gy,res,sl=(q[ok] for q in(x,y,m,gx,gy,res,sl))
    i=np.clip(np.round(sl/SL),0,3).astype(int); s=shrink(x,y,z); b=broad(x,y,z)+rnd.normal(0,.09,len(x)); mix=np.where(b<.22,0,np.where(b<.60,1,2)); turn=np.where(i>0,np.arctan2(gy,gx),rnd.uniform(0,2*np.pi,len(x))); return kind_(size,mix,i,rnd.integers(0,2,len(x))),x,y,z-.45*res-.4,s,turn
def kind_(size,mix,slope,var): return (24 if size=='l' else 0)+mix*8+slope*2+var
if __name__=='__main__':
    if sys.argv[1]=='parts': parts()
