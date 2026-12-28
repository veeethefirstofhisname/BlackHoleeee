"""puts down what hangs in the air. Run after torrent.py mesh or woods.py, then world_data.py list and hull.py all.
settle.py boulders     the big stones of the stream: their zero point is at their foot, the simulated water took it for the middle. The head stays where the water flows round it, the stone grows down to the bed
settle.py view         trees between the bench of the last picture and the great bridge are taken away (look: only counts them)
settle.py portal       cuts off the straight barrel behind the portal at the great bridge, where the line bends
settle.py ways         trees and bushes that hang into a road, a path or the way of the train are taken away (after `eyes.py way`, with the same data/world.bin)
settle.py drop         what `eyes.py feet` has found: stones and bushes of place/stream.npz and place/forest.npz go down by their gap and a little more; what hangs more than 2.5 m high on a cliff is taken away"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np,glm,os; from scipy.spatial import cKDTree
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/'; PL=B+'place/'
def save(p,D): np.savez_compressed(p+'.new.npz',**D); os.replace(p+'.new.npz',p)
def boulders():
    from roads import height; hg=height(); p=PL+'stream.npz'; q=np.load(p); D={k:q[k].copy() for k in q.files}; n=[0,0,0]; G=[]
    for k in D:
        if 'boulder' not in k: continue
        H,v,*_=glm.read(B+'pkg/'+k.replace('__','/')+'.glm'); lo,hi=v[:,2].min(),v[:,2].max(); u=v[np.random.default_rng(1).choice(len(v),min(len(v),260),replace=False)]; u=np.concatenate([u,v[np.argsort(v[:,2])[:20]]]); M=D[k].astype(float); W=np.einsum('nij,mj->nmi',M[:,:,:3],u)+M[:,None,:,3]; g=np.concatenate([hg(a[:,0],a[:,1]) for a in W.reshape(-1,3)[None]]).reshape(W.shape[:2])
        up=u[:,2]<lo+.5*(hi-lo); d=np.where(np.isnan(g),1e9,W[:,:,2]-g); gap=np.where(up,d,1e9).min(1); s=np.linalg.norm(M[:,:,2],axis=1); h=s*(hi-lo); bad=(gap>-.04*h)&(gap<20); drop=gap+.14*h; f=np.clip(1+drop/h,1,1.75); rest=np.maximum(drop-(f-1)*h,0); n[0]+=len(M); n[1]+=bad.sum(); n[2]+=(rest[bad]>0).sum(); G.append(gap[bad])
        top=M[:,:,3]+M[:,:,2]*hi; N=M.copy(); N[:,:,2]*=f[:,None]; N[:,:,3]=top-N[:,:,2]*hi; N[:,2,3]-=rest; M[bad]=N[bad]; D[k]=M.astype(q[k].dtype)
    save(p,D); G=np.concatenate(G); print('boulders',n[0],'without contact',n[1],'of these let down as well',n[2],'gap',np.percentile(G,[10,50,90,100]).round(2))
def drop(f):
    p=PL+'stream.npz'; q=np.load(p); S={k:q[k].copy() for k in q.files}; t=PL+'forest.npz'; r=np.load(t); F={k:r[k].copy() for k in r.files}; nm=[str(a) for a in F['names']]; K={}; X=np.c_[F['x'],F['y'],F['z']]; gone=np.zeros(len(X),bool); n=dict(stream=0,forest=0,away=0); out={k:np.zeros(len(a),bool) for k,a in S.items()}
    for l in open(f):
        a=l.split('\t')
        if a[0]!='floats' or not a[1].startswith(('plants_','trees_','broad_')): continue
        c=np.array([float(b) for b in a[3:6]]); gap=float(a[9]); k=a[1].replace('/','__'); far=gap>2.5; more=.05 if a[1].startswith(('trees','broad','plants_b')) else .03+.25*min(gap,.4)
        for name,A in ((k,S.get(k)),('f'+k,X[F['kind']==nm.index(a[1])] if a[1] in nm else None)):
            if A is None or not len(A): continue
            if name not in K: K[name]=cKDTree(A[:,:3,3] if A.ndim==3 else A)
            d,i=K[name].query(c)
            if d>.03: continue
            if A.ndim==3: S[k][i,2,3]-=gap+more; out[k][i]|=far; n['stream']+=1
            else: j=np.flatnonzero(F['kind']==nm.index(a[1]))[i]; F['z'][j]-=gap+more; gone[j]|=far; n['forest']+=1
            n['away']+=far; break
    p2=PL+'st_station.npz'; q=np.load(p2); W={k:q[k].copy() for k in q.files}; n['weeds']=0
    for l in open(f):
        a=l.split('\t'); k=a[1].replace('/','__')
        if a[0]!='floats' or 'station_weed' not in k or k not in W: continue
        c=np.array([float(b) for b in a[3:6]]); d=np.linalg.norm(W[k][:,:3,3]-c,axis=1); i=d.argmin()
        if d[i]<.03 and .03<float(a[9])<1.5: W[k][i,2,3]-=float(a[9])+.02; n['weeds']+=1
    if n['weeds']: save(p2,W)
    save(p,{k:a[~out[k]] for k,a in S.items()}); save(t,{k:(a if k=='names' else a[~gone]) for k,a in F.items()}); print(n)
VIEW=(np.array([-71.61,448.68,244.3]),(-262,8),.30)          # the last picture of the game: eye, metres of the railway that have to be seen, trees may cover this part of the height between the ground and the rails
def view(do=True):
    """takes the trees away that stand between the bench of the last picture and the great bridge"""
    import eyes; from roads import height; o,(m0,m1),part=VIEW; x,P,fl=eyes.line('rail'); P=P[(x>=m0)&(x<=m1)]; hg=height(); g=hg(P[:,0],P[:,1]); g=np.where(np.isnan(g),P[:,2]-40,np.minimum(g,P[:,2]-1)); foot=P[:,2]-(P[:,2]-g)*(1-part); d=P[:,:2]-o[:2]; L=np.hypot(*d.T); yaw=np.degrees(np.arctan2(d[:,0],d[:,1]))%360; el=(foot-o[2])/L; i=np.argsort(yaw); yaw,el,L=yaw[i],el[i],L[i]; print('bridge from',yaw[0].round(1),'to',yaw[-1].round(1),'distance',L.min().round(),L.max().round())
    for f in('forest','woods'):
        p=PL+f+'.npz'; q=np.load(p); D={k:q[k].copy() for k in q.files}; N=[str(a) for a in D['names']]; a=np.c_[D['x'],D['y']]-o[:2]; r=np.hypot(*a.T); w=np.degrees(np.arctan2(a[:,0],a[:,1]))%360; gone=np.zeros(len(r),bool)
        for k in np.unique(D['kind'][r<L.max()]):
            if f=='forest' and not N[k].startswith(('trees_','broad_','plants_')) or 'rock' in N[k] or 'boulder' in N[k]: continue
            H,v,*_=glm.read(B+'pkg/'+N[k].replace('__','/')+'.glm'); R=np.percentile(np.hypot(v[:,0],v[:,1]),97); hi=v[:,2].max(); j=np.flatnonzero((D['kind']==k)&(r<L.max()+20)); s=D['s'][j]; half=np.degrees(np.arctan2(R*s,np.maximum(r[j],.5)))
            top=(D['z'][j]+hi*s-o[2])/np.maximum(r[j],.5); hit=np.zeros(len(j),bool)
            for u in np.linspace(-1,1,7): c=w[j]+u*half; hit|=(c>yaw[0]-1)&(c<yaw[-1]+1)&(top>np.interp(c,yaw,el))&(r[j]<np.interp(c,yaw,L)-R*s*.5)
            gone[j[hit]]=True; print(f,N[k],'height',round(float(hi),1),'radius',R.round(1),'in the way',hit.sum())
        if do and gone.any(): save(p,{k:(b if k=='names' else b[~gone]) for k,b in D.items()})
        print(f,'taken away',gone.sum(),'distances',np.percentile(r[gone],[0,10,50,90,100]).round() if gone.any() else '')
def portal():
    """the mouth of the tunnel at the great bridge has a straight barrel 40 m long, but the line bends: its wall stood across the track. Behind the first pieces of the real tunnel it is cut off"""
    import eyes; p=B+'pkg/portal_kit.glm'; H,v,n,c,f=glm.read(p); x,P,fl=eyes.line('rail'); K=cKDTree(P[:,:2]); at=np.array(H.get('at',[0,0,0]),float); M,G=eyes.listed(); first=min(x[K.query(m[:,:2,3])[1]][(x[K.query(m[:,:2,3])[1]]>-5)].min(initial=99) for k,m in G if M[k][0].startswith(('mod/tube_lining','mod/tube_niche')))
    w=(v[f]+at).mean(1); i=x[K.query(w[:,:2])[1]]; keep=np.ones(len(f),bool); parts=[]; F=[]; tot=0
    for s,a,k in H['parts']:
        if 'lining' in s: keep[a:a+k]=i[a:a+k]<first+1.
        g=f[a:a+k][keep[a:a+k]]; F.append(g); len(g) and parts.append([s,tot,len(g)]); tot+=len(g)
    print('first piece of the tunnel at',first,{s:(k,int(keep[a:a+k].sum()),float(i[a:a+k].max())) for s,a,k in H['parts']})
    F=np.concatenate(F); u,j=np.unique(F,return_inverse=True); info={k:q for k,q in H.items() if k not in('nv','nt','lo','step','m','cl','cs','parts','size','bytes')}
    if len(F)<len(f): glm.write(p+'.new',v[u],n[u],c[u] if c.shape[1] else None,j.reshape(-1,3),parts,H['step'],int(H['m']).bit_length()+1,H['cs'],**info); os.replace(p+'.new',p)
def ways(f):
    """trees and bushes whose branches hang into a road, a path or the free space of the train, as eyes.py way has found them"""
    p=PL+'forest.npz'; q=np.load(p); D={k:q[k].copy() for k in q.files}; N=[str(a) for a in D['names']]; X=np.c_[D['x'],D['y'],D['z']]; gone=np.zeros(len(X),bool); import collections; C=collections.Counter()
    import eyes; M,G=eyes.listed(); I=[]; [I.extend((m,i) for i in range(len(g))) for m,g in G]; GG={m:g for m,g in G}
    for l in open(f):
        w,m,n,sl,d,cnt,side,lo,hi,x,y,z=l.rstrip().split('\t')
        if n not in N or w=='lane_cam': continue
        lim=1.5 if w in('rail','siding') else .42 if w.startswith('path') else 1.0
        if float(side)>lim or int(cnt)<2: continue
        k,i=I[int(d)]; assert M[k][0]==n; j=np.flatnonzero(D['kind']==N.index(n)); e=np.hypot(*(X[j,:2]-GG[k][i][:2,3]).T); b=e.argmin()
        if e[b]<.05 and not gone[j[b]]: gone[j[b]]=True; C[w+' '+n]+=1
    save(p,{k:(b if k=='names' else b[~gone]) for k,b in D.items()}); print('taken away',gone.sum(),dict(C))
if __name__=='__main__':
    if sys.argv[1:]==['boulders']: boulders()
    elif sys.argv[1:2]==['ways']: import eyes; ways(sys.argv[2] if len(sys.argv)>2 else eyes.W+'way.tsv')
    elif sys.argv[1:]==['portal']: portal()
    elif sys.argv[1:2]==['view']: view(sys.argv[2:]!=['look'])
    elif sys.argv[1:2]==['drop']: import eyes; drop(sys.argv[2] if len(sys.argv)>2 else eyes.W+'feet.tsv')
    else: print(__doc__)
