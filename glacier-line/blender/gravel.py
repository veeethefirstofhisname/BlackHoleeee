"""the brook was simulated in a smooth channel whose sides lie above the real ground, and a film of water hung there over the grass. Here the sides become a bank of gravel with cobbles, the film goes, the water runs out on the bank, and the plants stand on it"""
from scene import *
from noise import fbm,ss
from scipy.ndimage import gaussian_filter,map_coordinates,label,binary_dilation,binary_erosion,binary_closing,distance_transform_edt
def survey(q,E,rad=48.,h=.06,keep=(),near=(7.,10.5)):
    """raster round the eye: height of the bank, ground, how near the real water is"""
    v=q['v'].astype(float); dep=q['dep'].astype(float); p=q['vel'].astype(float); g=np.load(G+'near.npz'); gv=g['v']; X0,Y0=float(gv[0,0,0]),float(gv[0,0,1]); st=float(gv[0,1,0]-gv[0,0,0]); x0,y0=E[0]-rad,E[1]-rad; n=int(2*rad/h)+1
    X,Y=np.meshgrid(x0+np.arange(n)*h,y0+np.arange(n)*h); at=lambda A:map_coordinates(np.asarray(A,float),[(Y-Y0)/st,(X-X0)/st],order=1,mode='nearest'); GR=at(gv[...,2])
    def cell(x,y): i,j=((y-y0)/h).round().astype(int),((x-x0)/h).round().astype(int); ok=(i>=0)&(j>=0)&(i<n)&(j<n); return i,j,ok
    i,j,ok=cell(p[:,2],p[:,3]); wet=np.zeros((n,n),bool); wet[i[ok],j[ok]]=True; disk=np.hypot(*np.mgrid[-3:4,-3:4])<=2.3; wet=binary_closing(wet,disk); lab,m=label(binary_erosion(wet,iterations=2)); size=np.bincount(lab.ravel()); size[0]=0; main=binary_dilation((size>4./h**2)[lab],iterations=3)&wet        # water at least 5 cm deep that hangs together over more than 4 square metres
    S=np.zeros((n,n)); N=np.zeros((n,n)); i,j,ok=cell(p[:,2],p[:,3]); np.add.at(S,(i[ok],j[ok]),(p[:,4]-p[:,5])[ok]); np.add.at(N,(i[ok],j[ok]),1.)
    f=dep>.249; i,j,ok=cell(v[f,0],v[f,1]); b=v[f,2]-(dep[f]-.25); np.add.at(S,(i[ok],j[ok]),b[ok]); np.add.at(N,(i[ok],j[ok]),1.); have=N>0; B=None
    for s in(1.6,4.,10.,24.):
        w=gaussian_filter(N,s); z=gaussian_filter(S,s)/np.maximum(w,1e-9); B=z if B is None else np.where(done,B,z); done=w>1e-5
    out=distance_transform_edt(~have)*h; dw=distance_transform_edt(~main)*h; up=np.maximum(B-GR,0)*(1-ss(.12,1.15,out+.22*fbm(X,Y,scale=1.1,oct=3,seed=71)))
    for x,y in keep: up=up*ss(.55,1.5,np.hypot(X-x,Y-y))                                    # where somebody stands the ground stays
    up=np.minimum(up*ss(near[0],near[1],np.hypot(X-E[0],Y-E[1])),1.1); up=gaussian_filter(up,1.2);                        # right in front of the camera the grass stays as it grew
    k=ss(.03,.25,up); Z=GR+up+k*(.055*fbm(X,Y,scale=.62,oct=3,seed=72)+.030*fbm(X,Y,scale=.17,oct=3,seed=73)); return dict(x0=x0,y0=y0,h=h,n=n,X=X,Y=Y,GR=GR,Z=Z,B=B,up=Z-GR,main=main,dw=dw,at=at,g=g)
def look(R,A,x,y,fill=0.): return map_coordinates(A.astype(float),[(np.asarray(y,float)-R['y0'])/R['h'],(np.asarray(x,float)-R['x0'])/R['h']],order=1,mode='constant',cval=fill)
def drain(q,R,E,rad=48.):
    """the water without its film: it ends on the bank, clear and shallow"""
    v,f,dep=q['v'].copy(),q['f'],q['dep'].copy(); r=np.hypot(v[:,0]-E[0],v[:,1]-E[1]); i=np.nonzero(r<rad-1.)[0]; x,y=v[i,0],v[i,1]; dw=look(R,R['dw'],x,y); zb=look(R,R['Z'],x,y); rise=look(R,R['up'],x,y); far=dw>.02
    hang=(dep[i]>.249)|far; deep=np.maximum(v[i,2]-zb,0); d=np.where(rise>.02,np.minimum(dep[i],deep+.20*ss(.12,.55,deep)),dep[i]); z=v[i,2].astype(float); z=np.where(far,np.minimum(z,zb-.02-.16*ss(.0,.30,dw)),z); v[i,2]=z; dep[i]=np.where(far,np.minimum(d,.02-.05*ss(0,.15,dw)),d); foam=q['foam'].copy(); foam[i]*=1-.85*ss(.0,.10,dw)*(rise>.02)
    ok=np.ones(len(v),bool); ok[i]=dw<.30; keep=ok[f].all(1); print('film taken away: faces',int((~keep).sum()),'of',len(f)); return dict(q,v=v.astype(np.float32),dep=dep.astype(np.float32),foam=foam.astype(np.float32),f=f[keep])
def bank(R,lv=None,seed=9,density=26.):
    """the gravel itself, cobbles on it, plants lifted to it"""
    n,h=R['n'],R['h']; up,dw,X,Y,Z=R['up'],R['dw'],R['X'],R['Y'],R['Z']; deep=R['main']&(distance_transform_edt(R['main'])*h>1.0); on=(up>.012)&~deep; q=np.stack([on[:-1,:-1],on[:-1,1:],on[1:,1:],on[1:,:-1]],0).all(0); a=np.nonzero(q.ravel())[0]; r,c=divmod(a,n-1); i0=r*n+c; F=np.stack([i0,i0+1,i0+n+1,i0+n],1); u=np.unique(F); m=np.full(n*n,-1); m[u]=np.arange(len(u)); x,y=X.ravel()[u],Y.ravel()[u]
    gr=1-ss(.45,1.5,dw+.45*fbm(X,Y,scale=.8,oct=4,seed=74)); g=R['g']; A={k:R['at'](g[k]) for k in('rock','gravel','mead','path','wet')}; at={k:(A[k]*(1-gr)+(gr if k=='gravel' else 0)).ravel()[u].astype(np.float32) for k in A}; z=(Z-.05*(1-ss(.0,.05,up))).ravel()[u]
    mat=ground_material(); mat.name='bankside'; mesh('bankside',np.c_[x,y,z],m[F],mat=mat,attrs=at); print('bank',round(len(F)*h*h,1),'square metres, highest',round(float(up.max()),2))
    g_=np.random.default_rng(seed); p=(on*(gr**1.5)*ss(.02,.12,up)*np.where(R['main'],.35,1.)).ravel(); cnt=int(p.sum()*h*h*density); k=g_.choice(n*n,cnt,p=p/p.sum()); rad=np.exp(g_.normal(np.log(.062),.52,cnt)).clip(.022,.30); C=np.c_[X.ravel()[k]+g_.uniform(-h/2,h/2,cnt),Y.ravel()[k]+g_.uniform(-h/2,h/2,cnt),Z.ravel()[k]-rad*.22,g_.integers(0,18,cnt),rad/1.05,g_.uniform(0,6.283,cnt),g_.normal(0,.3,cnt),g_.normal(0,.3,cnt)]; print('cobbles',cnt)
    moved=gone=0
    for o in bpy.data.objects:
        if not o.name.startswith('c_') or o.type!='MESH': continue
        me=o.data; w=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',w); w=w.reshape(-1,3); l=look(R,np.maximum(up,0)*on,w[:,0],w[:,1]); gv=look(R,gr*on,w[:,0],w[:,1]); wa=look(R,R['main'],w[:,0],w[:,1]); w[:,2]+=l; me.vertices.foreach_set('co',w.ravel()); s=np.empty(len(w),np.float32); me.attributes['scl'].data.foreach_get('value',s); off=((gv>.62)|(wa>.5))&(l>.02)&(o.name.split('.')[0]!='c_stones'); s[off]=0; me.attributes['scl'].data.foreach_set('value',s); me.update(); moved+=int((l>.02).sum()); gone+=int(off.sum())
    gs=next((c for c in bpy.data.collections if c.name.split('.')[0]=='grass'),None)
    if gs:                                                                               # as dense as around it, thinner and shorter towards the water
        w=(on*ss(.04,.20,up)*~R['main']*((1-ss(.25,.66,gr))*3.6+.7*ss(.25,1.1,dw))).ravel(); cnt=int(w.sum()*h*h); k=g_.choice(n*n,cnt,p=w/w.sum()); s_=g_.uniform(.55,1.15,cnt)*(.55+.45*(1-gr.ravel()[k])); instancer('bank_grass',np.c_[X.ravel()[k]+g_.uniform(-h/2,h/2,cnt),Y.ravel()[k]+g_.uniform(-h/2,h/2,cnt),Z.ravel()[k]-.03,g_.integers(0,5,cnt),s_,g_.uniform(0,6.283,cnt),g_.normal(0,.16,cnt),g_.normal(0,.16,cnt)].astype(np.float32),gs); print('grass on the bank',cnt)
    print('plants lifted',moved,'taken from the gravel',gone); return C.astype(np.float32),mat
