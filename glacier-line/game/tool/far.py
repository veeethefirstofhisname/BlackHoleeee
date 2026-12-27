"""the mountains around the valley, 36 km wide: real heights (laser scan), real snow, rock and alpine meadows (satellite, July), woods below the tree line.
far.py layers | make | trees          tiles in pkg/far, layers in valley/far.npz, trees in place/forest_far.npz"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import tiles as TL; from tiles import *; from scipy.ndimage import gaussian_filter
OUT=W0+'b3d/game/pkg/far/'; BOX=(-3584.,-2560.,3584.,5632.); PL=W0+'b3d/game/place/'; ERR={4.:.75,8.:1.9,16.:4.4}; DEEP={4.:12.,8.:24.,16.:50.}; ALPINE=1330.
def sat(k,b): return np.load(DEM+'s2_%s_%s.npy'%(k,b)).astype(np.float32)/1e4
def full20():
    """the wide map; the few empty places at its corner are filled from their neighbours"""
    from scipy.ndimage import distance_transform_edt as edt; h=np.load(DEM+'r20.npy').astype(np.float32); n=np.isnan(h)
    if n.any(): i=edt(n,return_distances=False,return_indices=True); h=h[tuple(i)]
    return h
def layers():
    """on the 10 m grid of the satellite: snow, bare rock and scree, alpine meadow, wood"""
    r,g,b,n,s=(sat('jun',k) for k in('B04','B03','B02','B08','B11')); g2,s2,r2=(sat('early',k) for k in('B03','B11','B04')); nd=(n-r)/np.maximum(n+r,.01); sn=(g2-s2)/np.maximum(g2+s2,.01); snow=ss(.12,.42,sn)*ss(.16,.34,g2); wat=np.load(DEM+'s2_jun_SCL.npy')==6
    h=full20(); G20=Grid(h,-18000.,-18000.,20.); x=(np.arange(3600)+.5)*10-18000.; X,Y=np.meshgrid(x,x); H=map_coordinates(h,[(Y+18000)/20-.5,(X+18000)/20-.5],order=1,mode='nearest').astype(np.float32); hs=gaussian_filter(H,1.5); sl=np.hypot(np.gradient(hs,axis=0),np.gradient(hs,axis=1))/10
    n1=fbm(X,Y,scale=1400,oct=5,seed=901); n2=fbm(X,Y,scale=260,oct=4,seed=902); bare=ss(.40,.18,nd)*ss(.05,.10,r)*(1-snow); steep=ss(1.05,1.65,sl+n2*.22); line=1-ss(ALPINE-150,ALPINE+110,H+n1*230+n2*90-60*(nd-.4)); dark=ss(.075,.035,r)*ss(.40,.62,nd)*ss(.36,.24,n)
    wood=np.clip(line*(1-steep)*(1-.85*bare*ss(500,1100,H))*np.clip(1.02+n2*1.1-.30*ss(.10,.45,n1),.12,1)+.8*dark*ss(ALPINE+330,ALPINE+60,H),0,1); wood*=(H>1.)&~wat; fall=ridged(X,Y,H*.3,scale=210,oct=4,seed=903); wood*=1-.75*ss(.62,.80,fall)*ss(.45,.8,sl)*ss(350,900,H)      # avalanche tracks
    # fresh snow on the peaks: lower on slopes that look away from the sun (south is minus y), never on walls
    gy=np.gradient(hs,axis=0)/10; new=ss(1400,1690,H+n1*230+n2*110+90*np.clip(-1.2*gy,-1,1))*ss(1.45,.85,sl+n2*.15); snow=np.maximum(snow,new)
    rock=np.clip(np.maximum(bare*ss(300,900,H),np.maximum(ss(.95,1.5,sl+n2*.2),ss(ALPINE+350,ALPINE+900,H+n1*150))),0,1)*(1-snow); f=lambda a:gaussian_filter(a.astype(np.float32),.8); np.savez_compressed(V+'far.npz',snow=f(snow).astype(np.float16),rock=f(rock).astype(np.float16),wood=f(wood).astype(np.float16),green=f(ss(.30,.70,nd)).astype(np.float16),water=wat&(H>3)); print('snow %.3f rock %.3f wood %.3f'%(snow[H>1].mean(),rock[H>1].mean(),wood[H>1].mean()))
    I=np.stack([.05+.25*rock,.07+.2*rock,.03+.22*rock],-1); I=I*(1-wood[...,None])+np.array([.02,.045,.015])*wood[...,None]; I=I*(1-snow[...,None])+.85*snow[...,None]; I[H<1]=(.03,.16,.17); k=np.gradient(hs,axis=1)*.05-np.gradient(hs,axis=0)*.035+.75; cv2.imwrite(DEM+'far2.jpg',(np.clip(I*np.clip(k,.2,1.6)[...,None]*2.2,0,1)[::-2,::2,::-1]**(1/2.2)*255).astype(np.uint8))
class Far:
    """heights and layers anywhere outside the valley box"""
    def __init__(s):
        s.a=Soft(np.nan_to_num(np.load(DEM+'r5.npy'),nan=0.),-9500.,-8500.,5.); s.b=Soft(full20(),-18000.,-18000.,20.); q=np.load(V+'far.npz'); s.L={k:Grid(q[k].astype(np.float32),-18000.,-18000.,10.) for k in('snow','rock','wood','green')}
    def h(s,x,y): e=np.minimum.reduce([x+9500,9500-x,y+8500,10500-y]); k=ss(15,320,e); o=s.b(x,y); m=k>0; o[m]=o[m]*(1-k[m])+s.a(x[m],y[m])*k[m]; return o
def plan_far():
    T=[]; inn=lambda x,y,s:x>=BOX[0] and y>=BOX[1] and x+s<=BOX[2] and y+s<=BOX[3]
    def go(x,y,s):
        if inn(x,y,s): return
        dx,dy=max(BOX[0]-x-s,x-BOX[2],0),max(BOX[1]-y-s,y-BOX[3],0); d=max(dx,dy); over=x<BOX[2] and x+s>BOX[0] and y<BOX[3] and y+s>BOX[1]
        if over or s>4096 or (s==4096 and d<4200) or (s==2048 and d<1100): [go(x+i*s/2,y+j*s/2,s/2) for i in(0,1) for j in(0,1)]
        elif -18000<=x+s*.5<=18000 and -18000<=y+s*.5<=18000: T.append((x,y,s))
    for i in range(-3,3):
        for j in range(-3,3): go(-3584.+i*8192.,-2560.+j*8192.,8192.)
    return T
def tile_far(q):
    x,y,s=q; st=s/N; t=time.time(); X,Y=np.meshgrid(x+(np.arange(-1,N+2))*st,y+(np.arange(-1,N+2))*st); sh=X.shape; H=np.clip(F.h(np.clip(X.ravel(),-17985,17985),np.clip(Y.ravel(),-17985,17985)),-60,None).reshape(sh); x_,y_=X.ravel(),Y.ravel()
    sl=np.hypot(np.gradient(H,axis=0),np.gradient(H,axis=1))/st; rk=ss(.8,1.5,sl); H=H+(ridged(X,Y,H*.6,scale=46,oct=5,seed=911)-.42)*7.*rk*(st<9)+(ridged(X,Y,H*.5,scale=170,oct=5,seed=912)-.42)*16.*rk*(st>9)                     # ribs that a scan from above cannot hold
    # next to the valley: exactly its height at the common edge
    for sd in 'wesn':
        hit=dict(w=abs(x-BOX[2])<1,e=abs(x+s-BOX[0])<1,s=abs(y-BOX[3])<1,n=abs(y+s-BOX[1])<1)[sd] and (BOX[1]<=y<BOX[3] if sd in 'we' else BOX[0]<=x<BOX[2])
        if not hit: continue
        v=sd in 'we'; hx=x if sd!='e' else x+s; hy=y if sd!='n' else y+s; _,_,h,_,_=G.patch(hx,hy,1 if v else N+1,N+1 if v else 1,st); h=np.r_[h.ravel()[0],h.ravel(),h.ravel()[-1]]; w={'w':(slice(None),1),'e':(slice(None),N+1),'s':(1,slice(None)),'n':(N+1,slice(None))}[sd]; d=h-H[w]; a=np.abs((X if v else Y)-(hx if v else hy)); k=1-ss(0,160,a); H=H+(d[:,None] if v else d[None])*k
    n=np.stack([-(H[1:-1,2:]-H[1:-1,:-2])/(2*st),-(H[2:,1:-1]-H[:-2,1:-1])/(2*st),np.ones((N+1,N+1))],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); c=slice(1,-1); X,Y,H=X[c,c],Y[c,c],H[c,c].copy(); x_,y_=X.ravel(),Y.ravel()
    for sd,(xa,ya) in dict(w=(x-1,y+s/2),e=(x+s+1,y+s/2),s=(x+s/2,y-1),n=(x+s/2,y+s+1)).items():             # beside a coarser one: on its edge
        b=next((p for p in PF if p[0]<=xa<p[0]+p[2] and p[1]<=ya<p[1]+p[2]),None)
        if b is None or b[2]<=s: continue
        k=int(round(b[2]/s)); w=(slice(None),0 if sd=='w' else -1) if sd in 'we' else (0 if sd=='s' else -1,slice(None)); u=np.arange(N+1); H[w]=np.interp(u,u[::k],H[w][::k])
    g=lambda k:F.L[k](x_,y_).reshape(X.shape); nz=n[...,2]; sn=g('snow'); hs=cv2.GaussianBlur(H.astype(np.float32),(0,0),max(28/st,1.)); rib=np.clip((H-hs)/9.+.5,0,1); jag=fbm(X,Y,H,scale=60,oct=4,seed=913); snow=np.clip(ss(.30,.62,sn+jag*.35-(rib-.5)*.35)*ss(.50,.66,nz+jag*.12)+ss(.75,.95,sn)*ss(.42,.6,nz),0,1); rock=np.clip(np.maximum(g('rock'),ss(.80,.62,nz+jag*.10)),0,1)*(1-snow); wood=g('wood')*ss(.55,.68,nz)*(1-snow); bd=(H+.21*X+.12*Y+fbm(X,Y,scale=700,oct=4,seed=914)*120)/(26+14*fbm(X,Y,scale=2100,oct=2,seed=915)); M=np.zeros((N+1,N+1,8),np.float32); M[...,2]=snow; M[...,3]=rib; M[...,4]=bd-np.floor(bd); M[...,5]=wood; M[...,6]=rock; M[...,7]=g('green')
    O=np.zeros(X.shape,bool); O|=H<-14. ; wv=.12*(st/.5)**.8; at,v,no,L,f=mesh(X,Y,H,M,O,ERR[st],wv*1.2,nrm=n)
    if len(f)<2: return None
    used=np.unique(f); r=np.full(len(v),-1); r[used]=np.arange(len(used)); f=r[f]; v,no,L=v[used],no[used],L[used]; g_=np.arange((N+1)**2).reshape(N+1,N+1); K=[]
    for e in(g_[0],g_[:,-1],g_[-1,::-1],g_[::-1,0]): e=r[e]; e=e[e>=0]; K.append(np.stack([e[:-1],e[1:]],-1))
    K=np.concatenate(K)
    if len(K): w=np.unique(K); z=np.full(len(v),-1); z[w]=np.arange(len(w))+len(v); d=v[w].copy(); d[:,2]-=DEEP[st]; f=np.concatenate([f,np.stack([K[:,0],z[K[:,0]],K[:,1]],-1),np.stack([K[:,1],z[K[:,0]],z[K[:,1]]],-1)]); v,no,L=np.concatenate([v,d]),np.concatenate([no,no[w]]),np.concatenate([L,L[w]])
    nm='f%d_%d_%d'%(s,round(x),round(y)); b=save(nm,at,v,no,L,f,mat='far_game',folder=OUT,step=.05 if st<9 else .1); return nm,x,y,s,float(H.min()),float(H.max()),len(f),b,round(time.time()-t,1)
def trees():
    """woods outside the valley box: pieces of forest (woods.py)"""
    import woods as WO; f=Far(); g=np.random.default_rng(77); A=[]; out=lambda x,y:np.maximum.reduce([BOX[0]-x,x-BOX[2],BOX[1]-y,y-BOX[3]])
    for size,r0,r1 in(('s',0.,700.),('l',700.,11500.)):
        def ok(x,y): d=out(x,y); w=f.L['wood'](x,y)*np.clip(1.05+fbm(x,y,scale=150,oct=3,seed=921)*.9,.2,1.15); return np.where((d>=r0)&(d<r1)&(w>.18),np.clip(w*1.5,0,1),0.)
        R=min(r1,14300.); A.append(np.stack(WO.carpet(size,(max(BOX[0]-R,-17900.),max(BOX[1]-R,-17900.),min(BOX[2]+R,17900.),min(BOX[3]+R,17900.)),ok,f.h,lambda x,y,z:g.uniform(.86,1.14,len(x))*(1-.42*ss(850,1450,z)),g,lambda x,y,z:.62*ss(-.15,.35,fbm(x,y,scale=260,oct=3,seed=922)+.10)*(1-ss(140,640,z))),-1)); print('pieces of forest',size,len(A[-1]),flush=True)
    A=np.concatenate(A); np.savez_compressed(PL+'woods_far.npz',names=np.array(WO.NAMES),kind=A[:,0].astype(np.uint8),x=A[:,1].astype(np.float32),y=A[:,2].astype(np.float32),z=A[:,3].astype(np.float32),s=A[:,4].astype(np.float32),turn=A[:,5].astype(np.float32)); print('pieces',len(A),'%.1f MB'%(os.path.getsize(PL+'woods_far.npz')/1e6))
if __name__=='__main__':
    w=sys.argv[1]
    if w=='layers': layers()
    if w=='trees': trees()
    if w=='make':
        os.makedirs(OUT,exist_ok=True); cv2.setNumThreads(1); PF=plan_far(); G=Ground(); F=Far(); t=time.time(); R=[]; print('tiles',len(PF),{s:sum(1 for p in PF if p[2]==s) for s in(1024.,2048.,4096.)},flush=True)
        with mp.get_context('fork').Pool(4) as p:
            for r in p.imap_unordered(tile_far,sorted(PF,key=lambda q:q[2]),chunksize=1):
                if r: R.append(r)
        I={r[0]:r[1:] for r in R}; json.dump(I,open(OUT+'index.json','w')); [os.remove(OUT+f) for f in os.listdir(OUT) if f.endswith('.glm') and f[:-4] not in I]; print('done',len(R),'%.2f M triangles %.1f MB'%(sum(a[6] for a in R)/1e6,sum(a[7] for a in R)/1e6),round(time.time()-t),'s')
