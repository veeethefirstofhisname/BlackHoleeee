"""the list of everything that stands still in the valley (data/world.bin, format in unreal/DESIGN.md section 4) and the folder with all models that the PC needs (models/).
world_data.py all        both
world_data.py list       only the list
world_data.py models     the folder as well as the list needs it; the list is made again but not written
What stands where is the same as in shot.py: the same tiles, the same lists, the same turns and sizes. core/gl_world.h reads the file."""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np,json,os,struct,lzma,time,shutil,filecmp,multiprocessing as mp,glm
W0='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; PK=W0+'game/pkg/'; PL=W0+'game/place/'; HOME=__file__.rsplit('/',2)[0]+'/'; LIMIT=95e6
LAND,ROCK,FARLAND,ROAD,BRIDGE,TRACK,WALL,TUNNEL,STONE,HOUSE,THING,TREE,BUSH,WOOD,FARWOOD,STREAM,LAKE,FALL,SPRAY=range(19); WHAT='land rock farland road bridge track wall tunnel stone house thing tree bush wood farwood stream lake fall spray'.split(); KIND=dict(solid=0,glass=1,water=2,spray=3)
# How far away a thing is still drawn: times its radius (of a big copy), but at least and at most so many metres. The first line that fits counts. None = always.
# Pieces of walls and bridges have a high least distance: they are small, the wall made of them is not, and it must not vanish on the other side of the valley. The same with the trees: a wood must not get holes.
FAR=[(lambda n,k,w:w in(LAND,ROCK,FARLAND,WOOD,FARWOOD,LAKE),None),
     (lambda n,k,w:k==1,(0,1200,1200)),
     (lambda n,k,w:w in(STREAM,SPRAY),(0,3000,3000)),
     (lambda n,k,w:n.startswith('ballast'),(0,260,260)),
     (lambda n,k,w:w==TRACK and not n.startswith('track/'),(0,900,900)),
     (lambda n,k,w:n.startswith('plants_br'),(900,2000,1e9)),                    # young birches, 4 to 11 m high: small trees, not bushes
     (lambda n,k,w:n.startswith('plants_'),(900,80,420)),
     (lambda n,k,w:w in(WALL,BRIDGE),(900,6000,1e9)),
     (lambda n,k,w:w==TREE,(900,9000,1e9)),
     (lambda n,k,w:True,(900,60,1e9))]
SMALL=.25                                                                          # plants and stones that are smaller than this throw no shadow
# lamps: colour (linear), lumen, reach, half angles of the cone (0 = all around), size, only in the dark
WARM,LANTERN,STREET=((1.,.76,.50),900,14,(.95,1.39),.05,0),((1.,.64,.33),450,9,(0,0),.035,1),((1.,.66,.36),1600,18,(.95,1.39),.05,1)
SINGLE=('stones_','mortar','edge_','railing','rock_face','rock_cut','rock_plug','portal_')              # the great bridge and its rock, made in one piece
MOVES=('boat_','sail_','coupe_','jeep_','bus_')                                    # stands in town.npz, but the rules place it
TRAVEL=('story/','lake/near','loco','coach','coupe_','jeep_','bus_','boat_','sail_','table_')           # models without a place in the list
def stop(t): sys.exit('world_data: '+t)
def head(n):
    p=PK+n+'.glm'
    if not os.path.exists(p): stop('a list names the model %s, but there is no file %s'%(n,p))
    with open(p,'rb') as f:
        if f.read(4)!=b'GLM1': stop('%s is not a model'%p)
        H=json.loads(f.read(struct.unpack('<I',f.read(4))[0])); p1=f.tell()+H['size'][0]; return H,p1
def radius(n):
    """distance of the farthest corner from the point at; reads only the places"""
    H,p=head(n); f=open(PK+n+'.glm','rb'); f.seek(p); q=np.cumsum(glm.uz(glm.unplanes(lzma.decompress(f.read(H['size'][1])),H['nv'],3,H['bytes'][1])),axis=0,dtype=np.int64)*H['step']+np.array(H['lo']); return n,float(np.sqrt((q*q).sum(1).max())),H
def euler(a,b,c):
    """turn about x, then y, then z, as Blender makes it from the angles a, b, c"""
    ca,sa,cb,sb,cc,sc=np.cos(a),np.sin(a),np.cos(b),np.sin(b),np.cos(c),np.sin(c); return np.stack([np.stack([cc*cb,cc*sb*sa-sc*ca,cc*sb*ca+sc*sa],-1),np.stack([sc*cb,sc*sb*sa+cc*ca,sc*sb*ca-cc*sa],-1),np.stack([-sb,cb*sa,cb*ca],-1)],1)
def stiff(M):
    """a turn times a size for every matrix. Parapets on a slope are pushed askew in their list; Unreal cannot do that, and shot.py (split) could not either: the same answer as there"""
    M=np.asarray(M,float).reshape(-1,3,4).copy(); s=np.linalg.norm(M[:,:,:3],axis=1); s[np.linalg.det(M[:,:,:3])<0,0]*=-1; R=M[:,:,:3]/s[:,None,:]; bad=np.abs(np.einsum('nki,nkj->nij',R,R)-np.eye(3)).max((1,2))>1e-4
    if bad.any(): R=R[bad]; M[bad,:,:3]=euler(np.arctan2(R[:,2,1],R[:,2,2]),-np.arcsin(np.clip(R[:,2,0],-1,1)),np.arctan2(R[:,1,0],R[:,0,0]))*s[bad][:,None,:]
    return M,int(bad.sum())
def STORY(): skip=os.environ.get('SKIP','').split(); return {f[:-5]:json.load(open(PL+f,encoding='utf-8')) for f in sorted(os.listdir(PL)) if f.startswith('st_') and f.endswith('.json') and f[:-5] not in skip}      # SKIP=st_quay: without a part that is not finished yet
def gather():
    """name of the model -> (what, matrices or None for a model at its own place)"""
    W={}; askew={}
    def once(n,w): n in W and stop('%s stands twice'%n); W[n]=(w,None)
    def many(n,w,M):
        if n in W: w=W[n][0]                                                       # the same stone in the stream and in the wood, the same parapet on a wall and on a bridge: one model, the first list says what it is
        M,b=stiff(M); askew[n]=askew.get(n,0)+b; W.setdefault(n,(w,[]))[1].append(M)
    for d,w in(('land',LAND),('crag',ROCK),('far',FARLAND),('road',ROAD),('bridge',BRIDGE),('track',TRACK),('water',STREAM)):
        for k in json.load(open(PK+d+'/index.json')): once(d+'/'+k,w)
    for f in sorted(os.listdir(PK)):
        if f.endswith('.glm') and f.startswith(SINGLE): once(f[:-4],ROCK if f.startswith('rock') else TUNNEL if f.startswith('portal') else BRIDGE)
    for n,w in(('lake/lake',LAKE),('lake/tarn',LAKE),('lake/fall',FALL)): once(n,w)
    for l,w in(('walls',WALL),('bridges',BRIDGE),('track',TRACK),('tunnel',TUNNEL),('stream',STONE),('town',HOUSE),('mist',SPRAY)):
        q=np.load(PL+l+'.npz')
        for k in q.files:
            n=k.replace('__','/')
            if not(l=='town' and n.startswith(MOVES)): many(n,THING if n.startswith('pr_') else w,q[k])
    for l,J in STORY().items():                                                    # the places of the story, each with its own list; what a model is stands beside it
        q=np.load(PL+l+'.npz') if os.path.exists(PL+l+'.npz') else None
        for k in(q.files if q is not None else ()): n=k.replace('__','/'); many(n,WHAT.index(J.get('models',{}).get(n,{}).get('what','thing')),q[k])
    for l,w in(('forest',None),('woods',WOOD),('woods_far',FARWOOD)):
        q=np.load(PL+l+'.npz'); q={k:q[k] for k in q.files}
        for i,n in enumerate(str(a) for a in q['names']):
            m=q['kind']==i; z=np.zeros(int(m.sum())); a,b=(q['a'][m].astype(float),q['b'][m].astype(float)) if w is None else (z,z)
            if len(z): many(n if w!=FARWOOD else n+'@far',w if w is not None else TREE if n.startswith(('trees_','broad_')) else BUSH if n.startswith(('plants_bu','plants_br')) else STONE,np.concatenate([euler(a,b,q['turn'][m].astype(float))*q['s'][m].astype(float)[:,None,None],np.stack([q['x'][m],q['y'][m],q['z'][m]],-1).astype(float)[:,:,None]],2))
    print('pushed askew, now straight:',{k:v for k,v in askew.items() if v}); return W
def near_first(M):
    """copies that stand close together come one after the other: packs better, and the engine can take them in lumps"""
    c=np.floor(M[:,:,3]/256.); return M[np.lexsort((M[:,0,3],c[:,0],c[:,1]))]
def cages(n,H):
    """the lanterns of a house: rings of six thin rods of iron. Gives the middle of every ring (metres, before the matrix) and the height of its rods"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.cluster.hierarchy import fcluster,linkage
    if not any(p[0].startswith('wrought_iron') for p in H['parts']): return []
    _,v,_,_,f=glm.read(PK+n+'.glm'); t=np.concatenate([f[a:a+b] for s,a,b in H['parts'] if s.startswith('wrought_iron')]); u,i=np.unique(np.round(v[t.ravel()]/8e-4).astype(int),axis=0,return_inverse=True); i=i.reshape(-1,3); k=len(u); _,l=connected_components(coo_matrix((np.ones(2*len(i)),(np.r_[i[:,0],i[:,1]],np.r_[i[:,1],i[:,2]])),(k,k)),False)
    lo,hi=np.full((l.max()+1,3),1e9),np.full((l.max()+1,3),-1e9); np.minimum.at(lo,l,u*8e-4); np.maximum.at(hi,l,u*8e-4); d=hi-lo; m=(d[:,2]>.20)&(d[:,2]<.40)&(d[:,:2].max(1)<.09); c=((lo+hi)/2)[m]; d=d[m]
    if len(c)<6: return []
    g=fcluster(linkage(c),.16,'distance'); return [(c[g==j].mean(0)+np.array(H.get('at',[0,0,0]),float),float(d[g==j,2].mean())) for j in range(1,g.max()+1) if (g==j).sum()==6]
def lamps(W,H):
    """the lamps that never move: x y z, direction, colour, lumen, reach, cone, size, only in the dark"""
    L=[]; count={}
    def add(n,M,p,d,k):
        for q in M: L.append([*(q[:,:3]@p+q[:,3]),*(q[:,:3]@d/np.linalg.norm(q[:,:3]@d)),*k[0],k[1],k[2],*k[3],k[4],k[5],0]); count[n]=count.get(n,0)+1
    for n,(w,M) in W.items():
        if M is None: M=np.eye(3,4)[None]
        if any(p[0]=='lamp_glow' for p in H[n]['parts']):                           # a bar 38 cm wide on the wall, steel behind it: shines to the other wall and, more important, down on the track
            _,v,_,_,f=glm.read(PK+n+'.glm'); t=np.concatenate([v[f[a:a+b]].reshape(-1,3) for s,a,b in H[n]['parts'] if s=='lamp_glow']); s=np.concatenate([v[f[a:a+b]].reshape(-1,3) for s,a,b in H[n]['parts'] if s=='steel_game']); c=(t.min(0)+t.max(0))/2; o=np.sign(c[1]-(s[:,1].min()+s[:,1].max())/2); p=np.array([c[0],(t[:,1].min() if o<0 else t[:,1].max())+o*.06,c[2]]); add(n,M,p+np.array(H[n].get('at',[0,0,0]),float),np.array([0,o*np.cos(.45),-np.sin(.45)]),WARM)
        elif w==HOUSE and not n.endswith('_glass'):
            for p,h in cages(n,H[n]): street=h>.3; add(n,M,p+[.17,0,-.27] if street else p,np.array([0,0,-1.]),STREET if street else LANTERN)      # a street lamp has a closed glass in its middle: a light in there would stay in there. So it hangs just below the foot of the lantern, beside the pole
    for l,J in STORY().items(): q=[[*map(float,r),0.] for r in J.get('lamps',[])]; assert all(len(r)==16 for r in q),l; L+=q; count[l]=len(q)          # x y z, direction, colour, lumen, reach, cone (inner, outer), size, only in the dark
    print('lamps',len(L),count); return np.array(L,'<f4').reshape(-1,16)
def write(path,N,G,L):
    """one file; N: list of models, G: groups (number of the model in N, matrices)"""
    o=[b'GLW1',struct.pack('<I',len(N))]; [o.append(struct.pack('<H',len(n.encode()))+n.encode()+struct.pack('<BBBBff3d',k,w,sh,0,r,far,*at)) for n,k,w,sh,r,far,at in N]
    o.append(struct.pack('<I',len(G))); [o.append(struct.pack('<II',i,len(M))+M.astype('<f4').tobytes()) for i,M in G]; o.append(struct.pack('<I',len(L))+L.tobytes()); b=b''.join(o)
    x=lzma.compress(b,format=lzma.FORMAT_XZ,check=lzma.CHECK_CRC32,preset=9|lzma.PRESET_EXTREME); return b,x
def the_list(save=True):
    t=time.time(); W=gather(); names=sorted({n.split('@')[0] for n in W})
    [head(n) for n in names]                                                       # a missing model is found at once, not after a minute
    with mp.get_context('fork').Pool(int(os.environ.get('N','2'))) as p: Q={n:(r,H) for n,r,H in p.imap_unordered(radius,names,8)}
    print('%d models read, %.0f s'%(len(names),time.time()-t)); N=[]; G=[]; w3=np.zeros(len(WHAT),int); tri=0
    for n in W: W[n]=(W[n][0],None if W[n][1] is None else near_first(np.concatenate(W[n][1])))
    for n0,(w,M) in W.items():
        n=n0.split('@')[0]; r,H=Q[n]; k=KIND[H['kind']]; big=1. if M is None else float(np.percentile(np.linalg.norm(M[:,:,:3],axis=1).max(1),90)); f=next(f for ok,f in FAR if ok(n,k,w)); far=0. if f is None else float(np.clip(f[0]*r*big,f[1],f[2]))
        shadow=k==0 and not(n.startswith('plants_') and 2*r*big<SMALL); M=np.eye(3,4)[None] if M is None else M; G.append((len(N),M)); N.append((n,k,w,int(shadow),r,far,H.get('at',[0.,0.,0.]))); w3[w]+=len(M); tri+=len(M)*H['nt']
    L=lamps({n:q for n,q in W.items() if '@' not in n},{n:H for n,(_,H) in Q.items()}); print('models',len(N),'groups',len(G),'things',sum(len(M) for _,M in G),'triangles of all copies %.1f billion'%(tri/1e9),{a:int(b) for a,b in zip(WHAT,w3)})
    if save:
        os.makedirs(HOME+'data',exist_ok=True); b,x=write('',N,G,L); P=[(b,x)]
        if len(x)>LIMIT:                                                            # the forest into a second file of the same kind
            part=[[i for i,q in enumerate(N) if (q[2] in(TREE,BUSH,WOOD,FARWOOD))==s] for s in(False,True)]; P=[write('',[N[i] for i in I],[(I.index(i),M) for i,M in G if i in set(I)],L if not s else L[:0]) for s,I in enumerate(part)]
        for i,(b,x) in enumerate(P):
            q=HOME+'data/world%s.bin'%('' if not i else '_%d'%(i+1)); open(q,'wb').write(x); print('%s %.1f MB, unpacked %.1f MB'%(q,len(x)/1e6,len(b)/1e6)); len(x)>LIMIT and stop('still too big for the repo')
        if len(P)<2 and os.path.exists(HOME+'data/world_2.bin'): os.remove(HOME+'data/world_2.bin')
    print('list ready, %.0f s'%(time.time()-t)); return names
def models(names):
    """models/: what the list names, what moves, what the meadow draws (cover.txt), nothing else"""
    want=set(names); have=[(d+'/')*(d!='')+f[:-4] for d in('','lake','story','people') if os.path.isdir(PK+d) for f in sorted(os.listdir(PK+d)) if f.endswith('.glm')]; want|={n for n in have if n.startswith(TRAVEL)}; plants={k for l in open(HOME+'data/cover.txt') if l.startswith('kinds') for k in l.split()[1:]}; [head(n) for n in plants]; want|=plants
    D=HOME+'models/'; new=same=gone=0; size=tri=0
    for d,_,F in os.walk(D):
        for f in F:
            if f.endswith('.glm') and os.path.relpath(d+'/'+f,D)[:-4] not in want: os.remove(d+'/'+f); gone+=1
    for n in sorted(want):
        a,b=PK+n+'.glm',D+n+'.glm'; H,_=head(n); size+=os.path.getsize(a); tri+=H['nt']
        if os.path.exists(b) and filecmp.cmp(a,b,shallow=False): same+=1; continue
        os.makedirs(os.path.dirname(b),exist_ok=True); shutil.copyfile(a,b+'.new'); os.replace(b+'.new',b); new+=1
    [os.rmdir(d) for d,_,_ in os.walk(D,topdown=False) if d.rstrip('/')!=D.rstrip('/') and not os.listdir(d)]; big=max(want,key=lambda n:os.path.getsize(PK+n+'.glm')); print('models/ %d files, %.1f MB, %.1f million triangles; new %d, same %d, removed %d; biggest %s %.1f MB; %d only for the meadow'%(len(want),size/1e6,tri/1e6,new,same,gone,big,os.path.getsize(PK+big+'.glm')/1e6,len(plants-set(names))))
if __name__=='__main__':
    a=sys.argv[1] if len(sys.argv)>1 else ''
    if a not in('all','list','models'): stop(__doc__)
    n=the_list(a!='models'); a!='list' and models(n)
