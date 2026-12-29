"""bumps.py OUT.jpg WHO … : the chest of FINISHED figures (frozen standing pose, clothes as they are worn) in plain grey with light from the side, as low evening sun shows it: left light from the left, right light from the right; and the strongest round hills in numbers (15 to 30 mm wide). WHO:raw = as sewn, before folds and simpler meshes"""
import sys,os,json,numpy as np,cv2; sys.dont_write_bytecode=True; A=sys.argv[1:]; sys.argv=['x']; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool'); import glm
from scipy.ndimage import gaussian_filter as G
from numba import njit
h=.0015
@njit(cache=True)
def paint(v,f,x0,z0,M,h):
    for t in range(len(f)):
        a,b,c=v[f[t,0]],v[f[t,1]],v[f[t,2]]; d=(b[0]-a[0])*(c[2]-a[2])-(c[0]-a[0])*(b[2]-a[2])
        if abs(d)<1e-14: continue
        i0=max(int((min(a[0],b[0],c[0])-x0)/h),0); i1=min(int((max(a[0],b[0],c[0])-x0)/h)+1,M.shape[1]-1); j0=max(int((min(a[2],b[2],c[2])-z0)/h),0); j1=min(int((max(a[2],b[2],c[2])-z0)/h)+1,M.shape[0]-1)
        for j in range(j0,j1+1):
            for i in range(i0,i1+1):
                x=x0+i*h; z=z0+j*h; u=((x-a[0])*(c[2]-a[2])-(c[0]-a[0])*(z-a[2]))/d; w=((b[0]-a[0])*(z-a[2])-(x-a[0])*(b[2]-a[2]))/d
                if u>=-1e-6 and w>=-1e-6 and u+w<=1+1e-6:
                    y=a[1]+u*(b[1]-a[1])+w*(c[1]-a[1])
                    if y>M[j,i]: M[j,i]=y
D='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg/people/'; rows=[]
for who in A[1:]:
    who,_,src=who.partition(':')
    if src=='raw':
        R='/tmp/claude-0/s/952884577171/scratchpad/b3d/out/'; R=R+('raw21/' if os.path.exists(R+'raw21/%s/raw.npz'%who) else 'fg_')+who+'/'; J=json.load(open(R+'raw.json')); Z=np.load(R+'raw.npz'); K=[k for k in J['slots'] if k.startswith('cloth') or k=='skin']; v=[]; F=[]; q=0
        for k in K: a=Z[k+'|v'].astype(float); v.append(a); F.append(Z[k+'|lv'][Z[k+'|tl']].astype(np.int64)+q); q+=len(a)
        v=np.concatenate(v); v[:,0]*=-1; f=np.concatenate(F); H=dict(parts=[['x',0,len(f)]])
    else: H,v,n,c,f=glm.read(D+who+'.glm'); v=np.asarray(v,float); f=np.asarray(f).reshape(-1,3).astype(np.int64)
    top=v[:,2].max(); x0,z0=-.26,top-.62; M=np.full((int(.46/h),int(.52/h)),-9.); paint(v,np.concatenate([f[a:a+l] for s,a,l in H['parts'] if s not in('hair','lashes','brows')]),x0,z0,M,h); ok=M>-5; y=np.where(ok,M,0.); g=lambda s:G(y,s/h)/np.maximum(G(ok.astype(float),s/h),1e-6)
    s=g(.0022); gy,gx=np.gradient(s,h); N=np.stack([-gx,np.ones_like(gx),-gy],-1); N/=np.linalg.norm(N,axis=-1,keepdims=True); im=[]
    for sx in(-1,1): L=np.array([sx*.80,.42,.42]); L/=np.linalg.norm(L); q=np.clip((N@L),0,1)*.85+.12; im.append((np.where(ok,q,.75)*255).astype(np.uint8)[::-1])
    b=np.where(ok,g(.010)-g(.034),0)*1000; k=np.minimum(-np.gradient(np.gradient(g(.012),axis=1),axis=1),-np.gradient(np.gradient(g(.012),axis=0),axis=0))/h/h; k=np.where(ok&(k>0),k,0); tell=[]; kk=k.copy()
    for _ in range(8): j,i=np.unravel_index(kk.argmax(),kk.shape); tell.append('%.3f,%.3f k %.1f h %.1f'%(x0+i*h,top-(z0+j*h),kk[j,i],b[j,i])); jj,ii=np.ogrid[:k.shape[0],:k.shape[1]]; kk[(jj-j)**2+(ii-i)**2<(.03/h)**2]=0
    print(who,'round hills (x, below the crown; curvature 1/m, height mm):',' | '.join(tell)); t=np.hstack(im); cv2.putText(t,who,(8,22),0,.7,255,1,cv2.LINE_AA); rows.append(t)
w=max(r.shape[1] for r in rows); m=2 if len(rows)>1 else 1; rows+= [np.full_like(rows[0],128)]*(-len(rows)%m); cv2.imwrite(A[0],np.vstack([np.hstack(rows[i:i+m]) for i in range(0,len(rows),m)]))
