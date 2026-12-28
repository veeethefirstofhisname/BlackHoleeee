"""the last step of the night photograph: the man at the lit window of the signal box and the man with the lamp on the step of the last carriage are put into the picture that
st_things_photo.py night has taken, in the same perspective and behind whatever stands in front of them. Black shapes, nobody has a face.
  python st_things_night.py        out/st_things_ph_night.exr -> out/st_things_ph_night_done.exr, then st_things_pic.py night makes the print"""
import sys,os,math; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import numpy as np,cv2,OpenEXR,glm; from numba import njit; from st_lib import on,at,both,times,PL
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; F=B+'out/st_things_ph_night'; EYE=np.array([-192.,2391.5,27.97]); YAW,PITCH,FOV=263.,4.,36.; SS=3      # the same as in st_things_photo.py
GONE=('bunting','stand','coffee','plan','list','prints','bin','name','name_post','bench')                                                                      # was not there in 1974
@njit(fastmath=True)
def rast(X,Y,Z,T,W,H,zb,ib):
    for k in range(len(T)):
        a,b,c=T[k,0],T[k,1],T[k,2]; x0,y0,x1,y1,x2,y2=X[a],Y[a],X[b],Y[b],X[c],Y[c]; d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(d)<1e-12: continue
        i0=max(int(math.ceil(min(x0,x1,x2)-.5)),0); i1=min(int(math.floor(max(x0,x1,x2)-.5)),W-1); j0=max(int(math.ceil(min(y0,y1,y2)-.5)),0); j1=min(int(math.floor(max(y0,y1,y2)-.5)),H-1)
        for j in range(j0,j1+1):
            for i in range(i0,i1+1):
                px=i+.5-x0; py=j+.5-y0; u=(px*(y2-y0)-(x2-x0)*py)/d; v=((x1-x0)*py-px*(y1-y0))/d
                if u<0 or v<0 or u+v>1: continue
                z=Z[a]+u*(Z[b]-Z[a])+v*(Z[c]-Z[a])
                if z>zb[j,i]: zb[j,i]=z; ib[j,i]=k
unit=lambda v:v/np.linalg.norm(v)
def rings(R): m,n=len(R),len(R[0]); i=np.arange(m-1)[:,None]*n; j=np.arange(n)[None]; a,b=(i+j).ravel(),(i+(j+1)%n).ravel(); return np.concatenate(R),np.concatenate([np.stack([a,b,b+n],1),np.stack([a,b+n,a+n],1)])
def tube(P,r,n=12):
    P=np.asarray(P,float); r=list(np.broadcast_to(r,len(P)).astype(float)); s,e=unit(P[1]-P[0]),unit(P[-1]-P[-2]); P=np.vstack([P[0]-s*r[0]*.9,P[0]-s*r[0]*.5,P,P[-1]+e*r[-1]*.5,P[-1]+e*r[-1]*.9]); r=[.01,r[0]*.8,*r,r[-1]*.8,.01]; g=np.arange(n)*2*np.pi/n; R=[]
    for i,p in enumerate(P): t=unit(P[min(i+1,len(P)-1)]-P[max(i-1,0)]); a=unit(np.cross(t,(1.,0,0) if abs(t[0])<.8 else (0,1.,0))); R.append(p+r[i]*(np.cos(g)[:,None]*a+np.sin(g)[:,None]*np.cross(t,a)))
    return rings(R)
def lathe(prof,sy=1.,n=28): g=np.arange(n)*2*np.pi/n; return rings([np.stack([r*np.cos(g),r*sy*np.sin(g),np.full(n,z)],1) for z,r in prof])
def man(arms,feet=.10):
    """1.80 m with his cap, he looks towards -y"""
    L=[lathe([(.60,.0),(.60,.215),(.80,.226),(.98,.204),(1.12,.192),(1.29,.220),(1.38,.212),(1.435,.166),(1.475,.098),(1.50,.0)],.62),lathe([(1.44,.100),(1.528,.076),(1.532,.0)])]     # coat, collar
    L+=[lathe([(1.50,.060),(1.58,.056)]),lathe([(1.535,.0),(1.545,.043),(1.572,.061),(1.605,.071),(1.650,.079),(1.700,.081),(1.740,.0)],1.24)]                                             # neck, head
    L+=[lathe([(1.688,.0),(1.688,.090),(1.726,.092),(1.764,.138),(1.780,.133),(1.796,.070),(1.801,.0)],1.04)]+[tube([(s*.081,.012,1.632),(s*.086,.018,1.672)],[.011,.015]) for s in(-1,1)]   # cap, ears
    L+=[tube([(-.062,-.092,1.690),(-.030,-.128,1.680),(.030,-.128,1.680),(.062,-.092,1.690)],.010)]                                                                                    # peak of the cap
    for s in(-1,1): L+=[tube([(s*.095,0,.95),(s*(.10+feet)/2*1.02,-.02,.50),(s*feet,0,.09)],[.10,.074,.055]),tube([(s*feet,.05,.045),(s*(feet+.02),-.17,.04)],[.050,.042])]
    for s,(e,h) in zip((-1,1),arms): L.append(tube([(s*.185,0,1.39),e,h],[.060,.049,.038]))
    V,T,n=[],[],0
    for v,t in L: V.append(v); T.append(t+n); n+=len(v)
    return np.concatenate(V),np.concatenate(T)
def main():
    c=OpenEXR.File(F+'.exr').channels(); a=(c['RGB'] if 'RGB' in c else c['RGBA']).pixels[...,:3].astype(np.float32).copy(); H,W=a.shape[:2]; w,h=W*SS,H*SS; ya,pi=math.radians(YAW),math.radians(PITCH); f=np.array([math.sin(ya)*math.cos(pi),math.cos(ya)*math.cos(pi),math.sin(pi)]); r=unit(np.cross(f,(0,0,1.))); u=np.cross(r,f); foc=w/2/math.tan(math.radians(FOV/2)); ref=float(np.percentile(a.mean(-1),85)); V=[];T=[];n=0
    def put(m,M):
        nonlocal n
        if not os.path.exists(B+'game/pkg/'+m+'.glm'): return
        J,v,_,_,t=glm.read(B+'game/pkg/'+m+'.glm'); v=v.astype(float)+np.array(J.get('at',[0,0,0]))
        for A in np.asarray(M,float).reshape(-1,3,4): V.append(times(A,v)); T.append(t.astype(np.int64)+n); n+=len(v)
    q=np.load(PL+'st_station.npz')
    for k in q.files:
        s=k.split('__')[-1]
        if s.startswith('station_weed') or s.endswith('_glass') or s[8:] in GONE: continue             # one looks through the panes
        M=q[k].reshape(-1,3,4); M=M[np.hypot(M[:,0,3]+215,M[:,1,3]-2391)<60]; len(M) and put(k.replace('__','/'),M)
    R=lambda m:on('rail',m,0,0,180,level=True); C=R(4532.95); put('loco',R(4492.4)); [put('story/mail_1974',R(m)) for m in(4505.95,4519.45,4532.95)]; V=np.concatenate(V); T=np.concatenate(T)
    def draw(V,T,zb,ib): q=V-EYE; z=q@f; zz=np.maximum(z,1e-3); T=T[(z[T]>.1).all(1)]; rast(q@r/zz*foc+w/2,-(q@u)/zz*foc+h/2,1/zz,T,w,h,zb,ib); return T
    zb=np.zeros((h,w)); ib=np.full((h,w),-1,np.int64); T=draw(V,T,zb,ib); down=lambda x:x.reshape(H,SS,W,SS,-1).mean((1,3)); jj,ii=np.mgrid[0:h,0:w]; D=((ii+.5-w/2)/foc)[...,None]*r-((jj+.5-h/2)/foc)[...,None]*u+f
    def shape(v,t): z2=zb.copy(); i2=np.full((h,w),-1,np.int64); draw(v,t,z2,i2); return down((i2>=0).astype(np.float32))
    def coat(v,t,lp,I):                                                                   # what the lamp at lp shows of a dark coat: the head (above 1.50 m) stays black
        z2=zb.copy(); i2=np.full((h,w),-1,np.int64); draw(v[0],t,z2,i2); hit=i2>=0; P=EYE+D[hit]/z2[hit][:,None]; tt=v[0][t[i2[hit]]]; up=v[1][t[i2[hit]]][:,:,2].mean(1); g=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]); g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-12); g=np.where(((g*D[hit]).sum(1)>0)[:,None],-g,g); l=lp-P; dd=np.linalg.norm(l,axis=1); e=np.zeros((h,w),np.float32); e[hit]=I*np.where(up<1.50,.035,.0)/math.pi*np.maximum((g*l).sum(1),0)/dd/np.maximum(dd**2,.05); return down(hit.astype(np.float32)),down(e)
    # the signal box: more light in the room behind the panes, and the man
    X=-211.75; k=(X-EYE[0])/D[...,0]; y,z=EYE[1]+D[...,1]*k,EYE[2]+D[...,2]*k; dep=np.where(zb>0,1/np.maximum(zb,1e-9),1e4); room=(k>0)&(y>2391.72)&(y<2393.20)&(z>27.30)&(z<29.40)&(dep>k+.12); m=down(room.astype(np.float32)); s=down(np.clip((z-27.3)/2.1,0,1)[...,None]); a=a*(1-m)+m*(a*2.2+ref*np.array((1.08,1.,.88),np.float32)*(.42+.60*s)); print('room: points',int(room.sum()/SS**2))
    v,t=man((((-.30,-.02,1.15),(-.25,-.20,.98)),((.30,-.02,1.15),(.25,-.20,.98)))); m=shape(times(at(-212.10,2392.18,26.50,270.),v),t); a=a*(1-m)+m*ref*.012; print('man at the window: points',int(m.sum()))
    # the man on the step: he holds his lamp out, away from the carriage
    ca,sa=math.cos(math.radians(9.)),math.sin(math.radians(9.)); lean=lambda q:np.stack([np.asarray(q,float)[...,0]*ca+np.asarray(q,float)[...,2]*sa,np.asarray(q,float)[...,1],np.asarray(q,float)[...,2]*ca-np.asarray(q,float)[...,0]*sa],-1)      # he hangs on the hand rail and leans out
    M=both(C,at(-1.30,6.02,.76,180.)); o=times(C,(-1.74,5.70,1.52))-EYE; x,y_=int((o@r)/(o@f)*foc/SS+W/2),int(-(o@u)/(o@f)*foc/SS+H/2); jj,ii=np.mgrid[0:H,0:W]; d=np.hypot(ii-x,jj-y_); a[d<6]=np.median(a[(d>=6)&(d<10)],0)
    lp=times(M,lean((.66,-.14,1.13))); q=np.where(ib>=0,dep,1e4); P=EYE+D*q[...,None]; l=lp-P; dd=np.sqrt((l**2).sum(-1)); near=(dd<11)&(ib>=0); tt=V[T[ib[near]]]; g=np.cross(tt[:,1]-tt[:,0],tt[:,2]-tt[:,0]); g/=np.maximum(np.linalg.norm(g,axis=1,keepdims=True),1e-12); g=np.where(((g*D[near]).sum(1)>0)[:,None],-g,g); E=np.zeros((h,w),np.float32); E[near]=np.maximum((g*l[near]).sum(1),0)/dd[near]/np.maximum(dd[near]**2,.05)*(1-dd[near]/11); a=a+np.minimum(down(E),6.)*np.array((1.05,1.,.86),np.float32)*30.*.22/math.pi
    o=lp-EYE; x,y_=(o@r)/(o@f)*foc/SS+W/2,-(o@u)/(o@f)*foc/SS+H/2; d=np.hypot(ii-x,jj-y_); a=a+ref*(2.*np.exp(-d/7.)[...,None]+1.5*np.exp(-d/24.)[...,None]*down((dep>o@f-1.5).astype(np.float32)))*np.array((1.05,1.,.86),np.float32)      # damp night air shines round the lamp, behind him and behind all that is nearer
    v,t=man((((-.33,-.02,1.18),(-.42,-.12,1.44)),((.36,-.05,1.22),(.62,-.13,1.34))),.15); m,e=coat((times(M,lean(v)),v),t,lp,.3); a=a*(1-m)+m*ref*.010+np.minimum(e,4*ref)*np.array((1.05,1.,.86),np.float32); print('man on the step: points',int(m.sum()))
    v,t=lathe([(1.01,.0),(1.01,.055),(1.27,.055),(1.30,.02),(1.33,.0)],1.,16); m=shape(times(M,lean(v+[.66,-.14,0])),t); a=a*(1-m)+m*ref*.02; v,t=lathe([(1.05,.0),(1.05,.060),(1.21,.060),(1.21,.0)],1.,16); m=shape(times(M,lean(v+[.66,-.14,0])),t); a=a*(1-m)+m*np.array((1.,.93,.80),np.float32)*240*ref; print('lamp: points',round(float(m.sum()),1))
    OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},{'RGB':np.minimum(a,6e4).astype(np.float16)}).write(F+'_done.exr'); print('NIGHT done',a.shape)
if __name__=='__main__': main()
