"""the look of the ground for the plants of the game, everywhere near the ways where somebody can walk or drive (core/gl_meadow.h grows the plants from it).
masks.py make          data/masks.bin, about two minutes. Again after every change of the ground, the roads, the houses, the forest or the water, and after hull.py
data/masks.bin is one xz stream. Inside, little endian:
  "GLMK", uint32 n, then for every square (32 m wide): int32 i, int32 j        its corner stands at x = 32 i, y = 32 j
  then the values, each block for all squares one after the other:
  6 masks, mask by mask (rock, gravel, wet, shade, mown, mead): n * 32 * 32 bytes, row by row (y, then x), the value at the middle of every 1 m cell: 0 = 0, 255 = 1; mead: 128 = 0, 1 = -1, 255 = 1
  2 masks (path, bare):  n * 64 * 64 bytes, the same in cells of 50 cm, because the narrow green seam beside paths and roads lives in them
                         every byte is the difference to the byte before in its row (first one: to the first one of the row before, the square starts at 0)
  solid: n * 32 * 32 uint16, for every cell 4 x 4 small squares of 25 cm, bit 4 * y + x: something stands here that nothing grows through (house, road, rails, wall, big stone), or water covers the ground
  height: n float32 = lowest corner, n * 33 * 33 uint16 = height of the corners of the cells above it in cm. Every number is what the plane through its three neighbours misses (all sums modulo 65536)"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import json,os,time,lzma,struct,glm; from cover import *; from numba import njit; from scipy.ndimage import binary_fill_holes,binary_dilation
OUT=__file__.rsplit('/',2)[0]+'/data/'; Q=32; FAR=(104.,120.); ORDER=('rock','gravel','wet','shade','mown','mead'); FINE=('path','bare'); T0=time.time(); say=lambda *a:print('%6.1f s '%(time.time()-T0),*a,flush=True)
@njit(cache=True)
def raster(v,f,c,x0,y0,st,Z,M,edge):
    """highest triangle over every point x0+i*st, y0+j*st: height Z and channels M. edge: so far beside a triangle still counts (points on the rim of a tile)"""
    H,W=Z.shape; n=M.shape[2]
    for t in range(len(f)):
        a,b,d=f[t]; ax,ay,bx,by,cx,cy=v[a,0],v[a,1],v[b,0],v[b,1],v[d,0],v[d,1]; D=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
        if abs(D)<1e-7: continue
        e=-1e-6-edge*max(abs(ax-bx)+abs(ay-by),abs(bx-cx)+abs(by-cy),abs(cx-ax)+abs(cy-ay))/abs(D)
        i0=max(int(np.ceil((min(ax,bx,cx)-x0-edge)/st)),0); i1=min(int(np.floor((max(ax,bx,cx)-x0+edge)/st)),W-1); j0=max(int(np.ceil((min(ay,by,cy)-y0-edge)/st)),0); j1=min(int(np.floor((max(ay,by,cy)-y0+edge)/st)),H-1)
        for j in range(j0,j1+1):
            for i in range(i0,i1+1):
                x,y=x0+i*st,y0+j*st; p=((by-cy)*(x-cx)+(cx-bx)*(y-cy))/D; q=((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/D; r=1-p-q
                if p<e or q<e or r<e: continue
                z=p*v[a,2]+q*v[b,2]+r*v[d,2]; z=min(max(z,min(v[a,2],v[b,2],v[d,2])),max(v[a,2],v[b,2],v[d,2]))                                    # a point beside a triangle that stands nearly upright would shoot up to the sky
                if z>Z[j,i]:
                    Z[j,i]=z
                    for k in range(n): M[j,i,k]=p*c[a,k]+q*c[b,k]+r*c[d,k]
@njit(cache=True)
def stamp(P,F,lo,hi,G,dirs,gx,gy,S,B,mark):
    """small squares in which a triangle passes between lo and hi above the ground. dirs: number of the square of 32 m, G: ground at the small squares"""
    h,w=dirs.shape
    for t in range(len(F)):
        a,b,c=P[F[t,0]],P[F[t,1]],P[F[t,2]]; m=0.
        for k in range(3): m=max(m,abs(b[k]-a[k]),abs(c[k]-a[k]),abs(c[k]-b[k]))
        n=int(m/.12)+1
        for i in range(n+1):
            for j in range(n+1-i):
                x=a[0]+(b[0]-a[0])*i/n+(c[0]-a[0])*j/n; y=a[1]+(b[1]-a[1])*i/n+(c[1]-a[1])*j/n; z=a[2]+(b[2]-a[2])*i/n+(c[2]-a[2])*j/n; u=int(np.floor(x*4)); q=int(np.floor(y*4)); p=(u>>7)-gx; r=(q>>7)-gy
                if p<0 or r<0 or p>=w or r>=h: continue
                s=dirs[r,p]
                if s<0: continue
                g=G[s,q&127,u&127]
                if z>g+lo and z<g+hi: S[s,q&127,u&127]=1; B[s]=max(B[s],mark)
def hull(path):
    """blocks of a file of the solid world (tool/hull.py): (points, triangles, kinds, matrices or None)"""
    b=open(path,'rb').read(); assert b[:4]==b'GLH2'; n0,n1,n2=struct.unpack('<III',b[4:16]); p=16; o=[]
    for _ in range(n0+n1): x,y,z,s,nv,nt,w=struct.unpack('<3dfIII',b[p:p+40]); p+=40; v=np.frombuffer(b,'<u2',3*nv,p).reshape(-1,3)*float(s)+[x,y,z]; p+=6*nv; f=np.frombuffer(b,'<u%d'%w,3*nt,p).reshape(-1,3).astype(np.int64); p+=3*nt*w; k=np.frombuffer(b,np.uint8,nt,p); p+=nt; o.append([v,f,k,None])
    d=np.frombuffer(b,np.dtype([('s','<u4'),('m','<f4',9),('p','<f8',3)]),n2,p)
    for i in range(n1): q=d[d['s']==i]; o[n0+i][3]=np.concatenate([q['m'].reshape(-1,3,3).astype(float),q['p'][:,:,None]],2)
    return o
def ways():
    """places where somebody can be: the open railway, roads, tracks, paths, streets, village and shore, farm, level places of the houses"""
    q=np.load(V+'rail.npz'); x=q['x']; o=np.ones(len(x),bool)
    for a,b in TUNNEL: o&=~((x>a+10)&(x<b-10))
    P=[q['P'][o]]+[np.load(V+'way_%s.npz'%n)['P'][::2,:2] for n in WAYS]; D=__file__.rsplit('/',2)[0]+'/data/'
    for n in sorted(os.listdir(D)):
        if n.startswith('lane_'): b=open(D+n,'rb').read(); k,=struct.unpack('<I',b[4:8]); P.append(np.frombuffer(b,'<f8',3*k,24).reshape(-1,3)[::3,:2])
    g=np.stack(np.meshgrid(np.arange(-290,70,8.),np.arange(2500,2901,8.)),-1).reshape(-1,2); P.append(g[vin(g[:,0],g[:,1])>-10]); f=np.stack(np.meshgrid(np.arange(-260,-120,8.),np.arange(370,600,8.)),-1).reshape(-1,2); P.append(f[inpoly(FARM,f[:,0],f[:,1])>0]); return np.concatenate(P+[p.points(5.) for p in Net(base2()).plots])
def zig(a):
    """differences for the packer: columns inside a row, the first column from row to row"""
    a=a.astype(np.int64); d=a.copy(); d[:,:,1:]-=a[:,:,:-1]; d[:,1:,0]-=a[:,:-1,0]; return d
def make():
    k=cKDTree(ways()); say('ways',k.n); I=json.load(open(PK+'land/index.json')); i,j=np.meshgrid(np.arange(-112,112),np.arange(-80,176)); i,j=i.ravel(),j.ravel(); d=k.query(np.stack([i*Q+16.,j*Q+16.],-1),distance_upper_bound=160.)[0]; i,j=i[d<FAR[1]+23],j[d<FAR[1]+23]; tn=np.full(len(i),-1); names=list(I); box=np.array([I[n][:3] for n in names])
    for t,(x,y,s) in enumerate(box): tn[(i*Q>=x)&(i*Q<x+s)&(j*Q>=y)&(j*Q<y+s)]=t
    ok=tn>=0; i,j,tn=i[ok],j[ok],tn[ok]; o=np.lexsort((i,j,i//4,j//4)); i,j,tn=i[o],j[o],tn[o]; n=len(i); say('squares',n,'of',len(set(tn)),'tiles'); A=np.zeros((n,64,64,8),np.float32); Z=np.zeros((n,33,33)); G=np.zeros((n,128,128),np.float32)
    for q,t in enumerate(sorted(set(tn))):
        x0,y0,s=box[t]; H,v,_,c,f=glm.read(PK+'land/'+names[t]+'.glm'); v=v.astype(np.float64)+np.array(H['at']); f=f.astype(np.int64); c=c[:,:8].astype(np.float64); w=np.flatnonzero(tn==t); c0=np.zeros((len(c),0)); far_=s>300
        if far_: lo,hi=v[f][:,:,:2].min(1),v[f][:,:,:2].max(1)
        for a in(w if far_ else [None]):
            if far_: X,Y=i[a]*Q,j[a]*Q; m=(hi[:,0]>=X-1)&(lo[:,0]<=X+Q+1)&(hi[:,1]>=Y-1)&(lo[:,1]<=Y+Q+1); ff=f[m]; e=Q
            else: X,Y,ff,e=x0,y0,f,int(s)
            m_=np.zeros((e*2,e*2,8)); z_=np.full((e*2,e*2),-1e9); raster(v,ff,c,X+.25,Y+.25,.5,z_,m_,0.); m_[z_<-1e8]=np.nan; zc=np.full((e+1,e+1),-1e9); raster(v,ff,c0,X,Y,1.,zc,np.zeros((e+1,e+1,0)),.01); zs=np.full((e*4,e*4),-1e9); raster(v,ff,c0,X+.125,Y+.125,.25,zs,np.zeros((e*4,e*4,0)),0.)
            for b in([a] if far_ else w): u,r=int(i[b]*Q-X),int(j[b]*Q-Y); A[b]=m_[r*2:r*2+64,u*2:u*2+64]; Z[b]=zc[r:r+33,u:u+33]; G[b]=zs[r*4:r*4+128,u*4:u*4+128]
        if q%100==0: say('tile',q,names[t])
    hole=G<-1e8; say('ground read; holes %.0f m2, corners without ground %d'%(hole.sum()/16,(Z<-1e8).sum())); S=hole.astype(np.uint8); G[hole]=1e9; gx,gy=int(i.min()),int(j.min()); dirs=np.full((int(j.max())-gy+1,int(i.max())-gx+1),-1); dirs[j-gy,i-gx]=np.arange(n); B=np.zeros(n)
    solid(S,G,dirs,gx,gy,B); say('covered by things and water %.1f %%'%(100*S.mean()))
    # all masks at half metres; for most of them the mean of every metre is enough
    x=i[:,None,None]*Q+.25+.5*np.arange(64)[None,None,:]; y=j[:,None,None]*Q+.25+.5*np.arange(64)[None,:,None]; M=[np.zeros((n,Q,Q),np.uint8) for _ in ORDER]+[np.zeros((n,2*Q,2*Q),np.uint8) for _ in FINE]; sh=Shade((i.min()*Q-8.,j.min()*Q-8.,i.max()*Q+40.,j.max()*Q+40.)); say('shade')
    for a in range(0,n,256):
        e=slice(a,min(a+256,n)); X=np.broadcast_to(x[e],A[e].shape[:3]).ravel(); Y=np.broadcast_to(y[e],A[e].shape[:3]).ravel(); L=A[e].reshape(-1,8).astype(np.float64); L[~np.isfinite(L)]=0; m=layers_of(L,X,Y,sh); d=k.query(np.stack([X,Y],-1),distance_upper_bound=140.)[0]; out=ss(FAR[0],FAR[1],np.minimum(d,140.)+fbm(X,Y,scale=14.,oct=3,seed=877)*16.); m['bare']=np.maximum(m['bare'],out)
        for q,nm in enumerate(ORDER+FINE): w=np.where(out>=1,0. if nm!='bare' else 1.,m[nm]).reshape(-1,2*Q,2*Q); w=w if nm in FINE else w.reshape(-1,Q,2,Q,2).mean((2,4)); M[q][e]=np.clip(np.round(w*127+128 if nm=='mead' else w*255),0,255).astype(np.uint8)
    say('masks'); bits=np.zeros((n,Q,Q),np.uint16)
    for a in range(4):
        for b in range(4): bits|=(S[:,a::4,b::4].astype(np.uint16)<<(4*a+b))
    lo=np.where(Z<-1e8,1e9,Z).reshape(n,-1).min(1); lo=np.floor(np.where(lo<1e8,lo,0)*100)/100; Z=np.where(Z<-1e8,lo[:,None,None],Z); h=np.round((Z-lo[:,None,None])*100).astype(np.int64); assert h.max()<65536,h.max(); p=np.pad(h,((0,0),(1,0),(1,0))); p=(h-p[:,1:,:-1]-p[:,:-1,1:]+p[:,:-1,:-1])&65535; P=[b'GLMK'+struct.pack('<I',n)+np.stack([i,j],-1).astype('<i4').tobytes()]+[(zig(a)&255).astype(np.uint8).tobytes() for a in M]+[bits.astype('<u2').tobytes(),lo.astype('<f4').tobytes(),p.astype('<u2').tobytes()]
    F=[dict(id=lzma.FILTER_LZMA2,preset=6,dict_size=1<<26,lc=3,lp=0,pb=1)]; b=lzma.compress(b''.join(P),format=lzma.FORMAT_XZ,check=lzma.CHECK_CRC32,filters=F); open(OUT+'masks.bin','wb').write(b); say('written',n,'squares',round(sum(map(len,P))/1e6,1),'MB, packed',round(len(b)/1e6,2),'MB')
def solid(S,G,dirs,gx,gy,B):
    """marks the small squares where something stands or water lies"""
    x0,y0,x1,y1=gx*Q,gy*Q,(gx+dirs.shape[1])*Q,(gy+dirs.shape[0])*Q; one=lambda P,F,lo,hi:stamp(P,F,lo,hi,G,dirs,gx,gy,S,B,1.)
    def beside(p): u=np.clip((p[:,0]//Q).astype(int)-gx,0,dirs.shape[1]-1); r=np.clip((p[:,1]//Q).astype(int)-gy,0,dirs.shape[0]-1); return dirs[r,u]>=0
    for q in range(3):
        for v,f,k,_ in hull(OUT+'hull_%d.bin'%q):                                      # what stands once: bridges, old walls. Rock, grass, gravel and asphalt can be the ground itself, there the masks know more
            m=(k>=4)&(k<=6)
            if m.any(): a=v[f[m]].mean(1); m[np.flatnonzero(m)[~beside(a)]]=False; one(v,f[m],.04,1.6)
    for nm in json.load(open(PK+'road/index.json')): H,v,_,_,f=glm.read(PK+'road/'+nm+'.glm'); one(v.astype(np.float64)+np.array(H['at']),f.astype(np.int64),.0,1.6)
    # the bed of the railway, where the ground lies close below it
    q=np.load(V+'rail.npz'); x=np.arange(q['x'][0],q['x'][-1],.2); P=np.stack([np.interp(x,q['x'],q['P'][:,0]),np.interp(x,q['x'],q['P'][:,1]),np.interp(x,q['x'],q['z'])],-1); t=np.gradient(P[:,:2],axis=0); t/=np.linalg.norm(t,axis=1)[:,None]; o=np.ones(len(x),bool)
    for a,b in TUNNEL: o&=~((x>a)&(x<b))
    for w in np.arange(-1.8,1.81,.2):
        p=np.c_[P[o,0]+t[o,1]*w,P[o,1]-t[o,0]*w,P[o,2]]; p=p[beside(p)]; u,r=np.floor(p[:,0]*4).astype(int),np.floor(p[:,1]*4).astype(int); s=dirs[(r>>7)-gy,(u>>7)-gx]; m=np.abs(G[s,r&127,u&127]-p[:,2]+.9)<1.6; S[s[m],r[m]&127,u[m]&127]=1
    say('roads and bridges'); c=0
    for v,f,k,M,story in [q+[False] for q in hull(OUT+'hull_3.bin')]+[q+[True] for q in hull(OUT+'hull_4.bin') if q[3] is not None]:       # the second file: houses with floors, jetty, platform and everything else of the story
        ex=v.max(0)-v.min(0); house=k[0]==5 and np.sort(ex)[1]>3.; M=M[beside(M[:,:,3])]; c+=len(M)
        for m in M:
            p=v@m[:,:3].T+m[:,3]; P=p[f]
            if story: one(p,f,-.3,1.6); continue
            if not house: one(p,f,-.6 if k[0]==2 else .04,1.6); continue
            # a house: its outline between floor and door frame, filled
            a=np.floor(p.min(0)[:2]*4).astype(int)-4; w=np.ceil(p.max(0)[:2]*4).astype(int)+4-a; g=np.full((w[1],w[0]),1e9,np.float32); u,r=np.meshgrid(a[0]+np.arange(w[0]),a[1]+np.arange(w[1])); s=dirs[np.clip((r>>7)-gy,0,dirs.shape[0]-1),np.clip((u>>7)-gx,0,dirs.shape[1]-1)]; g=np.where(s>=0,G[s,r&127,u&127],1e9); n=(int(w[1])>>7)+1,(int(w[0])>>7)+1
            t=np.zeros((n[0]*n[1],128,128),np.uint8); gg=np.full((n[0]*n[1],128,128),1e9,np.float32); full=np.full((n[0]*128,n[1]*128),1e9,np.float32); full[:w[1],:w[0]]=g; dd=np.arange(n[0]*n[1]).reshape(n)
            for y in range(n[0]):
                for x in range(n[1]): gg[dd[y,x]]=full[y*128:y*128+128,x*128:x*128+128]
            stamp(p-np.r_[a/4.,0],f,.05,2.6,gg,dd,0,0,t,np.zeros(len(t)),1.); o=np.zeros_like(full,bool)
            for y in range(n[0]):
                for x in range(n[1]): o[y*128:y*128+128,x*128:x*128+128]=t[dd[y,x]]>0
            o=binary_dilation(binary_fill_holes(binary_closing(np.pad(o,4),np.ones((3,3)))),iterations=1)[4:-4,4:-4][:w[1],:w[0]]&(s>=0); S[s[o],r[o]&127,u[o]&127]=1
    say('pieces',c); from st_huts_base import PLOT as HP,CLEAR as HC; c=0                   # floors, gravel and slabs of the lonely houses (st_huts): nothing grows through them
    for q,L in HC.items():
        x0,y0,_,w=HP[q]; w=np.radians(w); cs,sn=np.cos(w),np.sin(w)
        for a,b,d,e in L:
            k=np.array([(x0+x*cs-y*sn,y0+x*sn+y*cs) for x in(a,b) for y in(d,e)]); lo,hi=np.floor(k.min(0)*4).astype(int),np.ceil(k.max(0)*4).astype(int); u,r=(g.ravel() for g in np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1))); X,Y=(u+.5)/4-x0,(r+.5)/4-y0; lx,ly=X*cs+Y*sn,Y*cs-X*sn
            m=(lx>a)&(lx<b)&(ly>d)&(ly<e)&((r>>7)>=gy)&((r>>7)<gy+dirs.shape[0])&((u>>7)>=gx)&((u>>7)<gx+dirs.shape[1]); u,r=u[m],r[m]; s=dirs[(r>>7)-gy,(u>>7)-gx]; m=s>=0; S[s[m],r[m]&127,u[m]&127]=1; c+=int(m.sum())
    say('places of the lonely houses: %.0f m2'%(c/16))
    for d in('water','lake'):
        for nm in json.load(open(PK+d+'/index.json')):
            H,v,_,_,f=glm.read(PK+d+'/'+nm+'.glm'); v=v.astype(np.float64)+np.array(H['at']); f=f.astype(np.int64); a,b=np.floor(v.min(0)[:2]/Q).astype(int),np.floor(v.max(0)[:2]/Q).astype(int)
            for r in range(max(a[1],gy),min(b[1],gy+dirs.shape[0]-1)+1):
                for u in range(max(a[0],gx),min(b[0],gx+dirs.shape[1]-1)+1):
                    s=dirs[r-gy,u-gx]
                    if s<0: continue
                    z=np.full((128,128),-1e9); raster(v,f,np.zeros((len(v),0)),u*Q+.125,r*Q+.125,.25,z,np.zeros((128,128,0)),0.); S[s]|=(z>G[s]-.02)
    say('water')
if __name__=='__main__': dict(make=make)[sys.argv[1]]()
