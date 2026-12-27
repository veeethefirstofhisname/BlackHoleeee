"""the whole valley as one height map with trees, houses, roads, rails and colours: instant views for finding standpoints, and the map of the game world.
quick.py make                                        valley/quick.npz
quick.py see out.jpg x,y,z,yaw,pitch[,fov] ...       one or more views in one picture (z with + = above the ground)
quick.py sight x,y,z x,y,z                           free line of sight?
quick.py map out.jpg [scale]                         map seen from above"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np,json,os,glm,time; from numba import njit,prange
W0='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; PK=W0+'game/pkg/'; PL=W0+'game/place/'; V=W0+'game/valley/'; X0,Y0,ST,NX,NY=-3584.,-2560.,2.,3584,4096
@njit(cache=True)
def ras(H,C,v,c,f,x0,y0,st,over,fixed):
    """triangles into the grid; the highest surface wins"""
    for t in range(len(f)):
        a,b,d=v[f[t,0]],v[f[t,1]],v[f[t,2]]; ax,ay,bx,by,dx,dy=(a[0]-x0)/st-.5,(a[1]-y0)/st-.5,(b[0]-x0)/st-.5,(b[1]-y0)/st-.5,(d[0]-x0)/st-.5,(d[1]-y0)/st-.5; q=(bx-ax)*(dy-ay)-(by-ay)*(dx-ax)
        if abs(q)<1e-9: continue
        i0,i1=max(int(np.ceil(min(ax,bx,dx)-1e-6)),0),min(int(np.floor(max(ax,bx,dx)+1e-6)),H.shape[1]-1); j0,j1=max(int(np.ceil(min(ay,by,dy)-1e-6)),0),min(int(np.floor(max(ay,by,dy)+1e-6)),H.shape[0]-1)
        for j in range(j0,j1+1):
            for i in range(i0,i1+1):
                u=((i-ax)*(dy-ay)-(j-ay)*(dx-ax))/q; w=((bx-ax)*(j-ay)-(by-ay)*(i-ax))/q
                if u<-1e-4 or w<-1e-4 or u+w>1.0001: continue
                z=a[2]+u*(b[2]-a[2])+w*(d[2]-a[2])
                if z>H[j,i] or over:
                    H[j,i]=z
                    for k in range(3): C[j,i,k]=fixed[k] if fixed[0]>=0 else c[f[t,0],k]*(1-u-w)+c[f[t,1],k]*u+c[f[t,2],k]*w
@njit(cache=True)
def crowns(T,K,x,y,h,r,col,x0,y0,st):
    for n in range(len(x)):
        cx,cy=(x[n]-x0)/st-.5,(y[n]-y0)/st-.5; R=r[n]/st; i0,i1=int(np.ceil(cx-R)),int(np.floor(cx+R)); j0,j1=int(np.ceil(cy-R)),int(np.floor(cy+R))
        for j in range(max(j0,0),min(j1,T.shape[0]-1)+1):
            for i in range(max(i0,0),min(i1,T.shape[1]-1)+1):
                e=np.hypot(i-cx,j-cy)/R; z=h[n]*(1-.75*min(e,1.))
                if z>T[j,i]: T[j,i]=z; K[j,i]=col[n]
def colour(c):
    """a rough colour of the ground from its layers"""
    g=lambda k:c[:,k:k+1] if c.shape[1]>k else np.zeros((len(c),1)); mix=lambda a,b,t:a*(1-t)+np.array(b)*t; k=np.tile(np.array([[.20,.27,.075]]),(len(c),1)); k=mix(k,(.07,.075,.035),np.clip(-g(4),0,1)*.8); k=mix(k,(.50,.48,.43),np.clip(g(2),0,1)); k=mix(k,(.42,.39,.33),np.clip(g(3),0,1)); k=mix(k,(.36,.30,.20),np.clip(g(5),0,1)*.8); return k
def make():
    H=np.full((NY,NX),-50.,np.float32); C=np.zeros((NY,NX,3),np.float32); t0=time.time(); no=np.array([-1.,0,0])
    for d in('land','crag'):
        for k in json.load(open(PK+d+'/index.json')): Q,v,n,c,f=glm.read(PK+d+'/'+k+'.glm'); v=v.astype(float)+np.array(Q['at']); ras(H,C,v,(colour(c) if d=='land' else np.tile([[.47,.455,.41]],(len(v),1))).astype(float),f.astype(np.int64),X0,Y0,ST,False,no)
    print('ground',round(time.time()-t0,1)); water=H<0; H[water]=0; C[water]=(.03,.24,.27)
    Q,v,n,c,f=glm.read(PK+'lake/tarn.glm'); v=v.astype(float)+np.array(Q.get('at',[0,0,0])); ras(H,C,v,c.astype(float),f.astype(np.int64),X0,Y0,ST,False,np.array([.05,.20,.19]))
    for d,k in(('road',(.13,.13,.135)),('water',(.30,.52,.52))):
        for n_ in json.load(open(PK+d+'/index.json')):
            if not os.path.exists(PK+d+'/'+n_+'.glm'): continue
            Q,v,n,c,f=glm.read(PK+d+'/'+n_+'.glm'); v=v.astype(float)+np.array(Q.get('at',[0,0,0])); ras(H,C,v,c.astype(float),f.astype(np.int64),X0,Y0,ST,False,np.array(k))
    T=np.zeros((NY,NX),np.float32); K=np.zeros((NY,NX),np.uint8); q=np.load(PL+'forest.npz'); nm=[str(a) for a in q['names']]; hs=[27,24,21.5,19,16,12.5,8.5,5]+[10.6,8.5,4.7,6.7,4.2]; m=q['kind']<13; k=q['kind'][m]; h=np.array(hs)[k]*q['s'][m]; crowns(T,K,q['x'][m].astype(float),q['y'][m].astype(float),h.astype(float),np.maximum(np.where(k<8,h*.17,h*.42),1.5).astype(float),np.where(k<8,1,2).astype(np.uint8),X0,Y0,ST)
    import woods as WO; q=np.load(PL+'woods.npz'); g=np.random.default_rng(4)
    for i in range(6): r=np.where(q['kind']>=24,28.,15.)*np.sqrt(g.random(len(q['x']))); a=g.uniform(0,6.28,len(r)); mx=(q['kind']%24)//8; h=q['s']*g.uniform(13,25,len(r))*np.where(mx==2,.65,1.); [crowns(T,K,(q['x']+r*np.cos(a+b)).astype(float),(q['y']+r*np.sin(a+b)).astype(float),(h*c_).astype(float),(h*.2).astype(float),np.where(mx==2,2,np.where(mx==1,1+(i&1),1)).astype(np.uint8),X0,Y0,ST) for b,c_ in((0,1.),(2.1,.9),(4.2,1.1))]
    T[H<.3]=0
    for f_ in('town','bridges','track'):                                             # houses, bridges, masts: whole models
        q=np.load(PL+f_+'.npz')
        for n_ in q.files:
            if 'glass' in n_ or n_.startswith(('pr_','sail','ballast','sleep')): continue
            try: Q,v,n,c,f=glm.read(PK+n_.replace('__','/')+'.glm')
            except FileNotFoundError: continue
            v=v.astype(float)+np.array(Q.get('at',[0,0,0])); col=(.36,.17,.11) if f_=='town' else (.50,.46,.38)
            if f_=='town' and v[:,2].max()<2.4: continue
            if f_!='town' and len(q[n_])>400: continue
            for M in q[n_].reshape(-1,3,4): B=np.full((8,8),0.); w=v@M[:,:3].T+M[:,3]; ras(H,C,w,w,f.astype(np.int64),X0,Y0,ST,False,np.array(col))
    for n_ in sorted(os.listdir(PK)):
        if n_.startswith(('stones_','rock_face','portal_stones')): Q,v,n,c,f=glm.read(PK+n_); v=v.astype(float)+np.array(Q.get('at',[0,0,0])); ras(H,C,v,v,f.astype(np.int64),X0,Y0,ST,False,np.array((.55,.50,.42) if n_[0]!='r' else (.47,.455,.41)))
    np.savez_compressed(V+'quick.npz',H=H,C=(np.clip(C,0,1)*255).astype(np.uint8),T=T.astype(np.float16),K=K); print('done',round(time.time()-t0,1),'s')
@njit(cache=True,parallel=True)
def march(H,T,K,C,S,W,Q,p,R,tx,ty,out,Z,far):
    ny,nx=H.shape
    for j in prange(Q):
        for i in range(W):
            d=np.array([(2*(i+.5)/W-1)*tx,1.,(1-2*(j+.5)/Q)*ty]); d=R@d; d/=np.sqrt(d[0]*d[0]+d[1]*d[1]+d[2]*d[2]); t=1.; hit=False; last=0.
            while t<far:
                x,y,z=p[0]+d[0]*t,p[1]+d[1]*t,p[2]+d[2]*t; u,v=(x-X0)/ST-.5,(y-Y0)/ST-.5; a,b=int(u),int(v)
                if u<0 or v<0 or a>=nx-1 or b>=ny-1 or z>2600: break
                fu,fv=u-a,v-b; h=(H[b,a]*(1-fu)+H[b,a+1]*fu)*(1-fv)+(H[b+1,a]*(1-fu)+H[b+1,a+1]*fu)*fv; tr=T[int(v+.5),int(u+.5)]
                if z<h+tr: hit=True; break
                last=t; t+=max(.25,min((z-h-tr)*.35,8+t*.01),t*.0012)
            if hit:
                b,a=int(v+.5),int(u+.5); s=S[b,a]; k=K[b,a] if T[b,a]>1. and z>h+.4 else 0; c0,c1,c2=C[b,a,0],C[b,a,1],C[b,a,2]
                if k==1: c0,c1,c2=.035,.065,.022
                elif k==2: c0,c1,c2=.07,.12,.025
                e=np.exp(-t/9000.); l=.30+1.15*s
                if H[b,a]<.05 and T[b,a]<.5: l=1.
                out[j,i,0]=c0*l*e+.42*(1-e); out[j,i,1]=c1*l*e+.55*(1-e); out[j,i,2]=c2*l*e+.70*(1-e); Z[j,i]=t
            else: q=max(d[2],0.); out[j,i,0]=.40-.28*q; out[j,i,1]=.56-.24*q; out[j,i,2]=.78-.12*q; Z[j,i]=1e9
@njit(cache=True)
def sunlit(A,az,el):
    """light on every cell with shadows of mountains and trees"""
    ny,nx=A.shape; sx,sy,k=np.sin(az),np.cos(az),np.tan(el); m=max(abs(sx),abs(sy)); dx,dy=sx/m,sy/m; dz=k*ST/m; L=np.zeros((ny,nx),np.float32); R=np.full((ny,nx),-1e9,np.float32); xs=range(nx-1,-1,-1) if dx>0 else range(nx); ys=range(ny-1,-1,-1) if dy>0 else range(ny)
    for j in ys:
        for i in xs:
            u,v=i+dx,j+dy; a,b=int(np.floor(u)),int(np.floor(v)); w=-1e9
            if a>=0 and b>=0 and a<nx-1 and b<ny-1: fu,fv=u-a,v-b; w=(max(R[b,a],A[b,a])*(1-fu)+max(R[b,a+1],A[b,a+1])*fu)*(1-fv)+(max(R[b+1,a],A[b+1,a])*(1-fu)+max(R[b+1,a+1],A[b+1,a+1])*fu)*fv-dz
            R[j,i]=w; L[j,i]=1. if A[j,i]>=w-.6 else 0.
    return L
def light(q,sun):
    A=q['H']+q['T']*.8; gy,gx=np.gradient(q['H'].astype(np.float32),ST); n=np.stack([-gx,-gy,np.ones_like(gx)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); az,el=np.radians(sun); s=np.array([np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el)]); return (np.clip(n@s,0,1)*sunlit(A.astype(np.float32),az,el)).astype(np.float32)
def load(): q=np.load(V+'quick.npz'); q={k:q[k] for k in q.files}; q['T']=q['T'].astype(np.float32); return q
def ground(q,x,y): return float(q['H'][int((y-Y0)/ST),int((x-X0)/ST)])
def see(q,L,w,W=640,Q=360,far=12000.):
    a=w.split(','); p=np.array([float(a[0]),float(a[1]),0.]); p[2]=float(a[2])+(ground(q,p[0],p[1]) if a[2][0]=='+' else 0); yaw,pit=np.radians(float(a[3])),np.radians(float(a[4])); fov=float(a[5]) if len(a)>5 else 70.; tx=np.tan(np.radians(fov/2)); f=np.array([np.sin(yaw)*np.cos(pit),np.cos(yaw)*np.cos(pit),np.sin(pit)]); r=np.array([np.cos(yaw),-np.sin(yaw),0.]); R=np.stack([r,f,np.cross(r,f)],1); o=np.zeros((Q,W,3),np.float32); Z=np.zeros((Q,W),np.float32); march(q['H'],q['T'],q['K'],q['C'].astype(np.float32)/255.,L,W,Q,p,R,tx,tx*Q/W,o,Z,far)
    d=open(__file__.rsplit('/',2)[0]+'/data/rail.line','rb').read(); n=int(np.frombuffer(d,'<u4',1,4)[0]); P=np.frombuffer(d,'<f8',n*3,24).reshape(n,3); fl=np.frombuffer(d,np.uint8,n,24+n*28)                                    # the railway in red, where it can be seen
    u=(P-p)@R; m=(u[:,1]>2)&((fl&1)==0); u=u[m]; i=((u[:,0]/u[:,1]/tx+1)/2*W); j=((1-u[:,2]/u[:,1]/(tx*Q/W))/2*Q); g=(i>=1)&(j>=1)&(i<W-1)&(j<Q-1); i,j,dd=i[g].astype(int),j[g].astype(int),np.linalg.norm(u[g],axis=1); k=dd<Z[j,i]+6+dd*.01; o[j[k],i[k]]=(.8,.03,.02); return np.clip(o,0,1)**(1/2.2),p
if __name__=='__main__':
    a=sys.argv
    if a[1]=='make': make()
    elif a[1]=='sight':
        q=load(); A,B=(np.array([float(c) for c in w.split(',')]) for w in a[2:4]); A[2]+=ground(q,*A[:2]) if a[2].split(',')[2][0]=='+' else 0; B[2]+=ground(q,*B[:2]) if a[3].split(',')[2][0]=='+' else 0; t=np.linspace(.002,.998,4000)[:,None]; P=A+(B-A)*t; i,j=((P[:,0]-X0)/ST).astype(int),((P[:,1]-Y0)/ST).astype(int); c=P[:,2]-q['H'][j,i]-q['T'][j,i]; print('free' if c.min()>0 else 'blocked','least %.1f m at'%c.min(),P[c.argmin()].round(0))
    elif a[1]=='see':
        import cv2; q=load(); L=light(q,(210.,42.)); O=[]
        for w in a[3:]: o,p=see(q,L,w); o=(o*255).astype(np.uint8)[...,::-1].copy(); cv2.putText(o,w+' z %.0f'%p[2],(8,16),0,.45,(255,255,255),1,cv2.LINE_AA); O.append(o)
        while len(O)%2 and len(O)>1: O.append(np.zeros_like(O[0]))
        cv2.imwrite(a[2],np.concatenate([np.concatenate(O[i:i+2],1) for i in range(0,len(O),2)],0) if len(O)>1 else O[0],[1,90])
    elif a[1]=='map':
        import cv2; q=load(); L=light(q,(315.,45.)); c=q['C'].astype(np.float32)/255.; t=q['T']>1; c[t&(q['K']==1)]=(.045,.085,.03); c[t&(q['K']==2)]=(.08,.13,.03); o=c*(.35+1.1*L)[...,None]; o[q['H']<.05]=(.03,.26,.30); o=(np.clip(o*1.25,0,1)**(1/2.2)*255).astype(np.uint8)[::-1,:,::-1]; k=float(a[3]) if len(a)>3 else .5; cv2.imwrite(a[2],cv2.resize(o,None,fx=k,fy=k,interpolation=cv2.INTER_AREA),[1,92])
