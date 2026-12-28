"""the solid world for feet, wheels, boats and views: every model that can be touched as plain triangles, with few corners far from the ways. Read by core/gl_hull.h
hull.py all            data/hull_0..2.bin (ground and what stands once), data/hull_3.bin (pieces and their places), data/hull_coach.bin, data/hull_loco.bin, data/posts.bin (trunks)
hull.py story          data/hull_4.bin: the floor on the railway, the siding, and everything of the places of the story (place/st_*.npz, solid/*.npz, see MODELS.md); data/hull_coach.bin, data/hull_mail.bin. A few seconds
hull.py size           what is in it"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np,json,os,glm,time,struct,multiprocessing as mp,meshoptimizer as mo
W0='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; PK=W0+'game/pkg/'; PL=W0+'game/place/'; V=W0+'game/valley/'; OUT=__file__.rsplit('/',2)[0]+'/data/'; B=128.
ROCK,GRASS,GRAVEL,ASPHALT,STONE,WOOD,METAL,SNOW,FOREST,MUD=range(10)
def few(v,f,e):
    """no point moves more than e metres"""
    if e<=0 or len(f)<20: return v,f
    u,i=np.unique(np.round(v,5),axis=0,return_inverse=True); f=i.ravel()[f]; f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]; q=f.astype(np.uint32).ravel().copy(); o=np.empty(q.size,np.uint32); r=np.zeros(1,np.float32); k=mo.simplify(o,q,u.astype(np.float32).copy(),target_index_count=0,target_error=e,options=mo.SIMPLIFY_LOCK_BORDER|mo.SIMPLIFY_ERROR_ABSOLUTE,result_error=r); f=o[:k].reshape(-1,3); w,j=np.unique(f,return_inverse=True); return u[w],j.reshape(-1,3)
CACHE=W0+'game/shell/'
def shell(v,f,h=.045,e=.03,part=11.):
    """a skin around everything, without the thousand small parts below it: small cells, what the air outside cannot reach is full, then the surface of that"""
    from numba import njit; from scipy.ndimage import label,binary_dilation,binary_erosion,gaussian_filter; from skimage.measure import marching_cubes
    global _mark
    if '_mark' not in globals():
        @njit(cache=True)
        def _mark(v,f,lo,h,g):
            X,Y,Z=g.shape
            for t in range(len(f)):
                a,b,c=v[f[t,0]],v[f[t,1]],v[f[t,2]]; m=0.
                for k in range(3): m=max(m,abs(b[k]-a[k]),abs(c[k]-a[k]),abs(c[k]-b[k]))
                out=False
                for k in range(3):
                    if max(a[k],b[k],c[k])<lo[k] or min(a[k],b[k],c[k])>lo[k]+g.shape[k]*h: out=True
                if out: continue
                n=int(m/(h*.45))+1
                for i in range(n+1):
                    for j in range(n+1-i):
                        x=int(np.floor((a[0]+(b[0]-a[0])*i/n+(c[0]-a[0])*j/n-lo[0])/h)); y=int(np.floor((a[1]+(b[1]-a[1])*i/n+(c[1]-a[1])*j/n-lo[1])/h)); z=int(np.floor((a[2]+(b[2]-a[2])*i/n+(c[2]-a[2])*j/n-lo[2])/h))
                        if 0<=x<X and 0<=y<Y and 0<=z<Z: g[x,y,z]=1
    v=v.astype(np.float64); f=f.astype(np.int64); a,b=v.min(0)-3*h,v.max(0)+3*h; N=np.ceil((b-a)/h).astype(int); K=max(1,int(round(part/h))); cut=[list(range(0,n,K)) if n>K*1.5 else [0] for n in N]; one=all(len(c)==1 for c in cut); V_,F_,nv=[],[],0; M=0 if one else 7
    for i in cut[0]:
        for j in cut[1]:
            for k in cut[2]:
                o=np.array([i,j,k]); w=np.array([min(K,n-q) if len(c)>1 else n for q,n,c in zip(o,N,cut)]); lo=a+(o-M)*h; g=np.zeros(tuple(w+2*M+1),np.uint8); _mark(v,f,lo,h,g)
                if not g.any(): continue
                c=binary_dilation(g>0); l,_=label(~c); s=set(np.unique(np.concatenate([q.ravel() for q in(l[0],l[-1],l[:,0],l[:,-1],l[:,:,0],l[:,:,-1])])).tolist())-{0}; s=binary_erosion(~np.isin(l,list(s)),border_value=1)|(g>0); q=gaussian_filter(s.astype(np.float32),.6); q=q[M:M+w[0]+1,M:M+w[1]+1,M:M+w[2]+1]
                if q.max()<=.5 or q.min()>=.5: continue
                p,t,_,_=marching_cubes(q,.5); p=a+(o+p+.5)*h; t=t[:,::-1]; p,t=few(p,t,e); V_.append(p); F_.append(t+nv); nv+=len(p)
    return (np.concatenate(V_),np.concatenate(F_)) if V_ else (v[:0],f[:0])
def simple(name,v,f,e,h=.045):
    """few triangles or a shell, whatever needs less; remembered"""
    p=CACHE+name.replace('/','__')+'_%d_%d.npz'%(round(e*1000),round(h*1000)); m=os.path.getmtime(PK+name+'.glm')
    if os.path.exists(p) and os.path.getmtime(p)>m: q=np.load(p); return q['v'],q['f']
    a,b=few(v,f,e)
    if not len(b): a,b=few(v,f,e/5)
    if len(b)>1500:
        c,d=shell(v,f,h,e)
        if 0<len(d)<.7*len(b): a,b=c,d
    if len(b): np.savez(p,v=a,f=b.astype(np.uint32))
    return a,b
def dist():
    q=np.load(V+'crags.npz'); return q['d'].astype(np.float32),float(q['x0']),float(q['y0']),float(q['st'])
D=None
def near(x0,y0,x1,y1):
    global D; D=D or dist(); d,a,b,st=D; j0,j1,i0,i1=(int((y0-b)/st),int((y1-b)/st)+1,int((x0-a)/st),int((x1-a)/st)+1); c=d[max(j0,0):max(j1,0),max(i0,0):max(i1,0)]; return float(c.min()) if c.size else 2000.
def ground(job):
    d,k,x,y,s=job; H,v,n,c,f=glm.read(PK+d+'/'+k+'.glm'); at=np.array(H['at'],float); q=near(x,y,x+s,y+s); e=np.interp(q,[0,30,60,150,500,1000],[.04,.05,.10,.25,.70,1.4] if d=="land" else [.08,.09,.16,.35,.8,1.5]); L=c if d=='land' else None
    v0=v; v,f=few(v.astype(float),f,e)
    if L is not None:
        from scipy.spatial import cKDTree; j=cKDTree(v0).query(v)[1]; L=L[j][f].mean(1); g=lambda i:L[:,i] if L.shape[1]>i else np.zeros(len(L)); kd=np.where(g(4)<-.25,FOREST,GRASS); kd=np.where(np.maximum(g(3),g(5))>.45,GRAVEL,kd); kd=np.where(g(2)>.45,ROCK,kd); kd=np.where((g(7)>.6)&(kd!=ROCK)&(kd!=GRAVEL),MUD,kd); kd=np.where(np.maximum(g(0),g(1))>.5,ASPHALT,kd)
    else: kd=np.full(len(f),ROCK)
    return (v+at).astype(np.float64),f,kd.astype(np.uint8),(x+s/2,y+s/2)
def single(job):
    """a model that stands once, at its own place"""
    p,kd,e=job; H,v,n,c,f=glm.read(PK+p+'.glm'); at=np.array(H.get('at',[0,0,0]),float); w=v+at; m=(w.min(0)+w.max(0))/2; v,f=simple(p,v.astype(float),f,e) if e>=.03 else few(v.astype(float),f,e); return v+at,f,np.full(len(f),kd,np.uint8),(m[0],m[1])
def copies(job):
    """a piece that stands at many places"""
    p,M,kd,e,least=job; H,v,n,c,f=glm.read(PK+p+'.glm'); at=np.array(H.get('at',[0,0,0]),float); M=np.asarray(M,float).reshape(-1,3,4); s=np.linalg.norm(M[:,:,:3],axis=1).max(1); r=np.sort(np.ptp(v,axis=0))[1]/2; M=M[s*r>=least]
    if not len(M): return None
    v,f=simple(p,v.astype(float),f,e); f=f if len(f) else f; return (p,v+at,f,np.full(len(f),kd,np.uint8),M) if len(f) else None
def pieces():
    """all copies of the lists, with the kind of the surface"""
    J=[]
    for n in('walls','bridges','tunnel','track','stream','town'):
        q=np.load(PL+n+'.npz')
        for k in q.files:
            p=k.replace('__','/'); b=p.split('/')[-1]
            if any(w in p for w in('glass','hooks','boat_','sail_','coupe','jeep','bus','arm_','ballast','lamp','washing','ceil','manhole','grass','watering')): continue
            kd=STONE; e=.03; least=0.
            if n=='track': kd=GRAVEL if 'panel' in b else METAL if 'mast' in b or 'guard' in b or 'anchor' in b else STONE; e=.02
            if n=='tunnel': kd=ROCK if 'rock' in b else STONE; e=.05
            if n=='stream': kd=ROCK; e=.05; least=.33
            if n=='town': kd=WOOD; e=.025; least=.1 if b.startswith('pr_') else 0.
            J.append((p,q[k],kd,e,least))
    q=np.load(PL+'forest.npz'); nm=[str(a) for a in q['names']]
    for i,k in enumerate(nm):
        if i<24: continue
        m=q['kind']==i; x,y,z,s,t,a,b=(q[w][m].astype(float) for w in('x','y','z','s','turn','a','b')); cx,sx,cy,sy,cz,sz=np.cos(a),np.sin(a),np.cos(b),np.sin(b),np.cos(t),np.sin(t); R=np.stack([np.stack([cz*cy,cz*sy*sx-sz*cx,cz*sy*cx+sz*sx],-1),np.stack([sz*cy,sz*sy*sx+cz*cx,sz*sy*cx-cz*sx],-1),np.stack([-sy,cy*sx,cy*cx],-1)],1)*s[:,None,None]; J.append((k,np.concatenate([R,np.stack([x,y,z],-1)[:,:,None]],2),ROCK,.05,.42))
    return J
def posts():
    """the trunks of the trees: x y z radius height"""
    q=np.load(PL+'forest.npz'); nm=[str(a) for a in q['names']]; o=[]
    for i,k in enumerate(nm[:13]):
        H,v,n,c,f=glm.read(PK+k+'.glm'); P=[p for p in H['parts'] if 'bark' in p[0]] or H['parts']; j=np.unique(np.concatenate([f[a:a+b].ravel() for _,a,b in P])); w=v[j]; h=v[:,2].max(); z=w[(w[:,2]>.035*h)&(w[:,2]<.075*h)]; r=np.hypot(z[:,0],z[:,1]); r=float(np.percentile(r[r<.12*h],35)) if len(r) else .02*h; m=q['kind']==i; s=q['s'][m]; print('  ',k,'%.1f m high, trunk %.2f m, %d trees'%(h,r,m.sum())); o.append(np.stack([q['x'][m],q['y'][m],q['z'][m],np.clip(r*s,.05,.9),np.minimum(h*s*.8,12.)],-1))
    o=np.concatenate(o).astype('<f4'); q=np.lexsort((o[:,0],o[:,1])); o=o[q]; open(OUT+'posts.bin','wb').write(b'GLP1'+struct.pack('<I',len(o))+o.tobytes()); print('trunks',len(o),round(o.nbytes/1e6,1),'MB')
def pack(v,f,k):
    lo=np.floor(v.min(0)*100)/100; st=max(float((v-lo).max())/65535.,1e-4); q=np.round((v-lo)/st).astype(np.uint16); g=q[f]; m=(g[:,0]!=g[:,1]).any(1)&(g[:,1]!=g[:,2]).any(1)&(g[:,0]!=g[:,2]).any(1); f,k=f[m],k[m]; wd=2 if len(q)<65536 else 4; return struct.pack('<3dfIII',*lo,st,len(q),len(f),wd)+q.astype('<u2').tobytes()+f.astype('<u%d'%wd).tobytes()+k.astype(np.uint8).tobytes()
def write(path,blocks,shapes=()):
    """blocks: (v,f,kind) in world metres; shapes: (v,f,kind,matrices)"""
    n=sum(len(q[3]) for q in shapes); part=path+'.%d'%os.getpid()                      # another program may read or write the same file: it is put in place whole
    with open(part,'wb') as w:
        w.write(b'GLH2'+struct.pack('<III',len(blocks),len(shapes),n))
        for b in blocks: w.write(pack(*b))
        for q in shapes: w.write(pack(*q[:3]))
        for i,q in enumerate(shapes): d=np.zeros(len(q[3]),np.dtype([('s','<u4'),('m','<f4',9),('p','<f8',3)])); d['s']=i; d['m']=q[3][:,:,:3].reshape(-1,9); d['p']=q[3][:,:,3]; w.write(d.tobytes())
    os.replace(part,path)
def gather(parts):
    """parts -> blocks of 128 m"""
    G={}
    for v,f,k,c in parts:
        if len(f): G.setdefault((int(c[0]//B),int(c[1]//B)),[]).append((v,f,k))
    o=[]
    for key in sorted(G):
        P=G[key]; n=np.cumsum([0]+[len(p[0]) for p in P]); o.append((np.concatenate([p[0] for p in P]),np.concatenate([p[1]+a for p,a in zip(P,n)]),np.concatenate([p[2] for p in P])))
    return o
SOLID=W0+'game/solid/'; KINDS=dict(ROCK=ROCK,GRASS=GRASS,GRAVEL=GRAVEL,ASPHALT=ASPHALT,STONE=STONE,WOOD=WOOD,METAL=METAL,SNOW=SNOW,FOREST=FOREST,MUD=MUD)
def own(n):
    """the solid shape that was made by hand for a model: v, f, k in the frame of the model"""
    p=SOLID+n.replace('/','__')+'.npz'
    if not os.path.exists(p): return None
    q=np.load(p); v,f,k=q['v'].astype(float),q['f'].astype(np.uint32).reshape(-1,3),q['k'].astype(np.uint8); assert len(k)==len(f) and f.max()<len(v) and k.max()<10,p; return v,f,k
def ribbon(line,a,b,P,kind):
    """a strip along a line of the game: P = points (to the left, up from the top of the rails); blocks of 128 m"""
    import lines as LN; x,p=LN.read(line); m=(x>=a-1e-6)&(x<=b+1e-6); p=p[m]; d=np.gradient(p,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True); l=np.stack([-d[:,1],d[:,0],0*d[:,0]],1); l/=np.linalg.norm(l,axis=1,keepdims=True); u=np.cross(d,l); q=np.array(P); V=p[:,None]+l[:,None]*q[None,:,0,None]+u[:,None]*q[None,:,1,None]; n,w=V.shape[:2]; V=V.reshape(-1,3); O=[]
    for i in range(0,n-1,64):
        j=min(i+64,n-1); r,c=np.meshgrid(np.arange(i,j),np.arange(w-1),indexing='ij'); r,c=r.ravel(),c.ravel(); A,B_,C_,D_=r*w+c,(r+1)*w+c,(r+1)*w+c+1,r*w+c+1; f=np.concatenate([np.stack([A,B_,C_],1),np.stack([A,C_,D_],1)]); z=np.cross(V[f[0,1]]-V[f[0,0]],V[f[0,2]]-V[f[0,0]])[2]; f=f if z>0 else f[:,::-1]; g,k=np.unique(f,return_inverse=True); v=V[g]; O.append((v,k.reshape(-1,3).astype(np.uint32),np.full(len(f),kind,np.uint8),tuple(v.mean(0)[:2])))
    return O
def story():
    """what the places of the story add: a floor where the ballast lies (it is left out everywhere else), and their models"""
    t=time.time(); BED=[(2.3,-.62),(1.6,-.20),(-1.6,-.20),(-2.3,-.62)]; R=ribbon('rail',-1429,4779,BED,GRAVEL)+(ribbon('siding',255,343.5,BED,GRAVEL) if os.path.exists(OUT+'siding.line') else []); C=[]; miss=[]
    for f in sorted(os.listdir(PL)):
        if not(f.startswith('st_') and f.endswith('.json')) or f[:-5] in os.environ.get('SKIP','').split(): continue
        J=json.load(open(PL+f,encoding='utf-8')).get('models',{}); q=np.load(PL+f[:-5]+'.npz') if os.path.exists(PL+f[:-5]+'.npz') else None
        for k in (q.files if q is not None else ()):
            n=k.replace('__','/'); j=J.get(n,{}); M=np.asarray(q[k],float).reshape(-1,3,4); o=own(n)
            if o: C.append((n,*o,M)); continue
            if n.endswith('_glass') or not j.get('solid'): (n.endswith('_glass') or 'solid' in j) or miss.append(n); continue
            c=copies((n,M,KINDS[j['solid']],j.get('e',.02),j.get('least',0.))); c and C.append(c)
    write(OUT+'hull_4.bin',gather(R),[(q[1],q[2],q[3],q[4]) for q in C]); print('hull_4: floor of the railway',sum(len(r[1]) for r in R),'triangles;',len(C),'models of the story with',sum(len(q[2]) for q in C),'triangles at',sum(len(q[4]) for q in C),'places,',round(os.path.getsize(OUT+'hull_4.bin')/1e6,2),'MB',round(time.time()-t,1),'s'); miss and print('neither a shape in solid/ nor the word solid:',miss)
    for n,m in(('coach','coach'),('mail','story/mail_1974')):                      # what one can walk in: the shape made by hand, if there is one
        o=own(m)
        if o: write(OUT+'hull_%s.bin'%n,[o]); print('hull_%s'%n,len(o[1]),'triangles by hand',o[0].min(0).round(2),o[0].max(0).round(2))
def main():
    t=time.time(); os.makedirs(CACHE,exist_ok=True); J=[(d,k,*q[:3]) for d in('land','crag') for k,q in json.load(open(PK+d+'/index.json')).items()]; S=[]
    for d in('road','bridge'):
        for k in json.load(open(PK+d+'/index.json')): S.append((d+'/'+k,ASPHALT if d=='road' or 'deck' in k else STONE,.012 if d=='road' else .03))
    S+=[(k[:-4],ROCK if k.startswith('rock') else METAL if 'railing' in k else STONE,.05 if k.startswith('rock') else .03) for k in sorted(os.listdir(PK)) if k.startswith(('stones_','edge_','railing','rock_face','rock_cut','rock_plug','portal_stones','portal_kit'))]
    os.environ['OMP_NUM_THREADS']='1'; R=[]; C=[]
    with mp.get_context('spawn').Pool(int(os.environ.get('N','4'))) as p:
        r1=p.imap_unordered(ground,J,16); r2=p.imap_unordered(single,S,2); r3=p.imap_unordered(copies,pieces(),1); a=[0,0]
        for q in r1: R.append(q); a[0]+=len(q[1])
        print('ground',a[0],'triangles',round(time.time()-t,1),'s',flush=True)
        for q in r2: R.append(q); a[1]+=len(q[1])
        print('single models',a[1],'triangles',round(time.time()-t,1),'s',flush=True)
        for q in r3:
            if q: C.append(q)
    C.sort(key=lambda q:q[0]); print('pieces',len(C),'with',sum(len(q[2]) for q in C),'triangles, standing at',sum(len(q[4]) for q in C),'places',round(time.time()-t,1),'s; largest',sorted([(len(q[2]),q[0]) for q in C])[-8:],flush=True); G=gather(R); ys=[(g[0][:,1].min()+g[0][:,1].max())/2 for g in G]; cut=[-1e9,900.,2100.,1e9]
    for i in range(3): g=[b for b,y in zip(G,ys) if cut[i]<=y<cut[i+1]]; write(OUT+'hull_%d.bin'%i,g); print('hull_%d'%i,len(g),'blocks',sum(len(b[1]) for b in g),'triangles',round(os.path.getsize(OUT+'hull_%d.bin'%i)/1e6,1),'MB')
    write(OUT+'hull_3.bin',[],[(q[1],q[2],q[3],q[4]) for q in C]); print('hull_3',round(os.path.getsize(OUT+'hull_3.bin')/1e6,1),'MB')
    for n in('coach','loco'): v,f,k,_=single((n,METAL,.008)); write(OUT+'hull_%s.bin'%n,[(v,f,k)]); print(n,len(f),v.min(0).round(2),v.max(0).round(2),round(os.path.getsize(OUT+'hull_%s.bin'%n)/1e6,2),'MB')
    posts(); story(); print('done',round(time.time()-t,1),'s')
if __name__=='__main__':
    if sys.argv[1]=='all': main()
    if sys.argv[1]=='posts': posts()
    if sys.argv[1]=='story': story()
