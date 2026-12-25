"""a picture of the moving train between two rendered ones. The way of every vehicle is known exactly, so each point of the train is carried
from the picture before and the picture after to its place in between; masts, railings and trees in front of the train stay where they are."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np,cv2,os
from layout import rail,RZ
def pose2(d,h):
    a,b=rail([d+h])[0][0],rail([d-h])[0][0]; y=(a-b)/np.linalg.norm(a-b); return (a+b)/2,y                       # middle, way forward
def whole(V):
    """single pixels of the map that nothing was learned for (holes) or that stick out: they take the middle value of the pixels round them"""
    V=V.copy(); k=0
    for _ in range(3):
        m,m5=cv2.medianBlur(V,3),cv2.medianBlur(V,5); bad=((V<.62*np.minimum(m,m5))&(m>.04))|(V>1.5*np.maximum(m,m5)+.05); k+=int(bad.sum()); V[bad]=np.where(np.abs(m-V)>.02,m,m5)[bad]
        if not bad.any(): break
    print('map: single pixels mended',k,flush=True); return V
def cars(d): return [(d,3.10,6.75)]+[(d-15.9-18.9*k,6.5,9.45) for k in range(8)]
class Between:
    def __init__(s,S,v,d0): s.S=S; s.v=v; s.d0=d0; s.V=None; s.TK=None; s.true=bool(S.c.get('shape'))
    def shape(s,f,sl):
        """the same as proxy, from the real shapes of the locomotive and the coaches (geo/shape.npz)"""
        S=s.S
        if s.TK is None or s.TK[0]!=f:
            from ras import deep
            if not hasattr(s,'SH'): q=np.load(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/geo/shape.npz'); s.SH=[(q[f'v{i}'].astype(np.float64),q[f't{i}'][:int(q[f'n{i}'])],q[f't{i}'][int(q[f'n{i}']):]) for i in(0,1)]
            Z=np.full((S.H,S.W),1e9,np.float32); I=np.full((S.H,S.W),-1,np.int16); P=[]
            for i,(dc,h,L) in enumerate(cars(s.d0+s.v*f)):
                c,y=pose2(dc,h); x=np.array([y[1],-y[0]]); P.append((c,x,y)); v,t,t_=s.SH[min(i,1)]; X=np.empty_like(v); X[:,:2]=c+v[:,:1]*x+v[:,1:2]*y; X[:,2]=v[:,2]+RZ; X-=S.E; z=X@S.F
                if z.max()<.4: continue
                z_=np.maximum(z,.3); p=np.stack([S.W/2+S.FL*(X@S.R)/z_,S.H/2-S.FL*(X@S.U)/z_],-1); k=z>.4
                if p[k,0].max()<-40 or p[k,0].min()>S.W+40 or p[k,1].max()<-40 or p[k,1].min()>S.H+40: continue
                deep(Z,I,p,z,t,i); deep(Z,I,p,z,t_,i+100)                                    # solid parts, then the panes
            s.TK=(f,Z,I,P)
        _,Z,I,P=s.TK; T=Z[sl].astype(np.float64).ravel(); I=I[sl].astype(np.int64); ok=I>=0; gl=I>=100; I=I.ravel()%100*(I.ravel()>=0)-(I.ravel()<0)
        if not ok.any(): return None
        if not ok.all():
            _,lb=cv2.distanceTransformWithLabels((~ok).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); u=np.zeros(lb.max()+1,np.int64); r=np.flatnonzero(ok.ravel()); u[lb.ravel()[r]]=r; j=u[lb.ravel()]; T=T[j]; I=I[j]
        return T,I,P,ok,ok,gl
    def proxy(s,f,sl,W=1.36,z0=.1,z1=3.8):
        """for the pixels of a region: which vehicle, and the point on it, from simple boxes that run on the rails; around the boxes the nearest value goes on"""
        if s.true: return s.shape(f,sl)
        S=s.S; D=S.D[sl].reshape(-1,3).astype(np.float64); n=len(D); T=np.full(n,1e9); I=np.full(n,-1); d=s.d0+s.v*f; P=[]
        for i,(dc,h,L) in enumerate(cars(d)):
            c,y=pose2(dc,h); x=np.array([y[1],-y[0]]); o=S.E[:2]-c; O=np.array([o@x,o@y,S.E[2]-RZ]); q=np.stack([D[:,:2]@x,D[:,:2]@y,D[:,2]],-1); P.append((c,x,y)); q=np.where(np.abs(q)<1e-9,1e-9,q)
            lo,hi=np.array([-W,-L,z0]),np.array([W,L,z1]); a,b=(lo-O)/q,(hi-O)/q; t0,t1=np.minimum(a,b).max(-1),np.maximum(a,b).min(-1); k=(t1>np.maximum(t0,.3))&(t0>.3)&(t0<T); T[k]=t0[k]; I[k]=i
            t=-O[0]/q[:,0]; yy,zz=O[1]+q[:,1]*t,O[2]+q[:,2]*t; k=(I<0)|(T>1e8); k&=(t>.3)&(np.abs(yy)<L+.6)&(zz>-.6)&(zz<6.6)&(t<T); T[k]=t[k]+1e6; I[k]=i                             # roof gear: middle of the vehicle
        body=(T<1e6).reshape(S.D[sl].shape[:2]); T=np.where(T>=1e6,np.where(T<1e8,T-1e6,T),T); h,w=S.D[sl].shape[:2]; ok=(I>=0).reshape(h,w)
        if not ok.any(): return None
        if not ok.all():
            _,lb=cv2.distanceTransformWithLabels((~ok).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); u=np.zeros(lb.max()+1,np.int64); r=np.flatnonzero(ok.ravel()); u[lb.ravel()[r]]=r; j=u[lb.ravel()]; T=T[j]; I=I[j]
        return T,I,P,ok,body
    def source(s,f,g,sl,pr):
        """where the points seen at f were at g: maps of picture positions"""
        S=s.S; T,I,P=pr[:3]; D=S.D[sl].reshape(-1,3).astype(np.float64); X=D*T[:,None]; X[:,:2]+=S.E[:2]; Y=X.copy(); d=s.d0+s.v*g
        for i,(dc,h,L) in enumerate(cars(d)):
            k=I==i
            if not k.any(): continue
            c,x,y=P[i]; c2,y2=pose2(dc,h); x2=np.array([y2[1],-y2[0]]); q=X[k,:2]-c; a,b=q@x,q@y; Y[k,:2]=c2+a[:,None]*x2+b[:,None]*y2
        Y[:,:2]-=S.E[:2]; z=np.maximum(Y@S.F,.3); h,w=S.D[sl].shape[:2]
        return (S.W/2+S.FL*(Y@S.R)/z-.5).reshape(h,w).astype(np.float32),(S.H/2-S.FL*(Y@S.U)/z-.5).reshape(h,w).astype(np.float32),T.reshape(h,w)                               # T is the distance along the lens axis
    def open_(s,frames):
        """how much of the train every pixel lets through past the things that stand in front of it (0 to 1), learned from all rendered pictures"""
        S=s.S; p=S.dir+'open.npz'
        if s.V is not None: return s.V
        if os.path.exists(p): s.V=np.load(p)['V'].astype(np.float32); return s.V
        A=[np.zeros((S.H,S.W),np.float32) for _ in range(4)]; N=np.zeros((S.H,S.W),np.int32); OC=np.zeros((S.H,S.W),np.uint8)
        for f in frames:
            for sl,T,c,z in S.parts(f):
                pr=s.proxy(f,sl)
                if pr is None: continue
                ok=pr[3]; zt=(pr[0]).reshape(ok.shape); fr=S.Z[sl]<zt-.35-.004*zt; OC[sl]|=(fr&ok).astype(np.uint8); inn=cv2.erode(pr[4].astype(np.uint8),np.ones((5,5),np.uint8))>0; a=np.where(inn,1-T,0); N[sl]+=inn
                for i in range(4): m=np.maximum(A[i][sl],a); a=np.minimum(A[i][sl],a); A[i][sl]=m                      # the four highest values, sorted
        V=np.where(N>=12,A[3],np.where(N>=5,A[2],A[0])); nb=cv2.dilate(OC,np.ones((7,7),np.uint8))>0; V=np.where(nb&(N>=5),np.clip(V*1.02,0,1),np.where(nb,1-cv2.GaussianBlur(OC.astype(np.float32),(0,0),.7),1.)); np.savez_compressed(p,V=V.astype(np.float16)); print('open map: occluded',round(float((V<.5).mean()),4),flush=True); s.V=V.astype(np.float32); return s.V
    def map_(s):
        """the same, learned from all rendered pictures; only what hides the body of the train counts, and above the roof what stands nearer than the middle of the track"""
        S=s.S; p=S.dir+'open3.npz'
        if getattr(s,'V3',None) is not None: return s.V3
        o=S.dir+'open3_ok.npz'
        if os.path.exists(o) and os.path.exists(p) and os.path.getmtime(o)>os.path.getmtime(p): s.V3=np.load(o)['V'].astype(np.float32); print('map: the one checked against the rendered pictures',flush=True); return s.V3          # made by mapfit.py
        if os.path.exists(p): s.V3=s.exact(np.load(p)['V'].astype(np.float32)); return s.V3
        import glob; frames=sorted(int(os.path.basename(q)[:4]) for q in glob.glob(S.dir+'[0-9][0-9][0-9][0-9].npy')); few=[q for q in frames if q<240 and q%4==1 or q>=240 and q%2==1]; frames=few if len(few)>=20 else frames; A=[np.zeros((S.H,S.W),np.float32) for _ in range(4)]; N=np.zeros((S.H,S.W),np.int32); OC=np.zeros((S.H,S.W),np.uint8)
        for f in frames:
            for sl,T,c,z in S.real(f):
                pr=s.proxy(f,sl)
                if pr is None: continue
                ok=pr[3]; zt=pr[0].reshape(ok.shape); up=S.E[2]+S.D[sl][...,2]*zt-RZ>3.7; OC[sl]|=((S.Z[sl]<zt-.35-.004*zt)&ok&((up&~pr[4])|s.true)).astype(np.uint8); inn=cv2.erode((pr[4]&~pr[5] if s.true else pr[4]).astype(np.uint8),np.ones((5,5),np.uint8))>0; a=np.where(inn,1-T,0); N[sl]+=inn
                for i in range(4): m=np.maximum(A[i][sl],a); a=np.minimum(A[i][sl],a); A[i][sl]=m
        V=np.where(N>=12,A[3],np.where(N>=5,A[2],np.where(N>=2,A[1],np.where(N>=1,A[0],1-cv2.GaussianBlur(OC.astype(np.float32),(0,0),.7))))); V=np.where(V>.985,1.,V); V=np.where(cv2.dilate(OC,np.ones((7,7),np.uint8))>0,V,1.) if s.true else V; np.savez_compressed(p,V=V.astype(np.float16),N=N.astype(np.int16)); print('map: pictures',len(frames),'occluded',round(float((V<.5).mean()),4),flush=True); s.V3=s.exact(V.astype(np.float32)); return s.V3
    def exact(s,V):
        """where a twig hangs in front of the train and there is only open sky behind, the still picture itself knows how much the twig hides"""
        S=s.S; ZT=np.full((S.H,S.W),1e9,np.float32)
        for f in range(20,561,60):
            pr=s.proxy(f,np.s_[0:S.H,0:S.W])
            if pr is not None: ZT=np.minimum(ZT,np.where(pr[3],pr[0].reshape(S.H,S.W),1e9).astype(np.float32))
        lf=(S.ix==9)&(S.Z<ZT-.35-.004*ZT)&(ZT<1e8); k=np.ones((3,3),np.uint8); pure=cv2.erode((lf|(S.Z>3e4)).astype(np.uint8),k)>0; m=pure&(cv2.dilate(lf.astype(np.uint8),np.ones((5,5),np.uint8))>0)&(ZT<1e8)&((S.PC[...,3]<.995)|(V<.06)); print('twigs before the open sky',int(m.sum()),'pixels, the learned map was off by',round(float(np.abs(V-(1-S.PC[...,3]))[m].mean()) if m.any() else 0.,3),flush=True); return whole(np.where(m,1-S.PC[...,3],V).astype(np.float32))
    def got(s,g):
        """a rendered picture, taken apart (the last ones are kept)"""
        if not hasattr(s,'K'): s.K={}
        if g not in s.K: s.K={k:v for k,v in list(s.K.items())[-7:]}; s.K[g]=s.S.parts(g)
        return s.K[g]
    def beside(s,C,K,sl,pr):
        """behind dense twigs a place of the train may be hidden in every rendered picture. A gap there must not show the sky: the stripes of a train run along it, so the colour comes from the same height a little further forward or back"""
        S=s.S; T,I,P,_,body=pr[:5]; bad=(K<.95)&(cv2.erode(body.astype(np.uint8),np.ones((3,3),np.uint8))>0)&(s.V3[sl]>.02)
        if not bad.any(): return C
        j=np.flatnonzero(bad.ravel()); t=T.ravel()[j]; i=np.asarray(I).ravel()[j]; X=S.D[sl].reshape(-1,3)[j].astype(np.float64)*t[:,None]; Y=np.zeros((len(j),3)); Zs=np.where(body,T.reshape(body.shape),1e9).astype(np.float32); num=np.zeros((len(j),4)); den=np.zeros(len(j)); n=len(j); w_=2048; h_=-(-n//w_)
        for k in np.unique(i): Y[i==k,:2]=P[k][2] if len(P)>k else 0.
        look=lambda A,mx,my,m=cv2.INTER_LINEAR,b=0.: cv2.remap(A,np.resize(mx,(h_,w_)).astype(np.float32),np.resize(my,(h_,w_)).astype(np.float32),m,borderMode=cv2.BORDER_CONSTANT,borderValue=b).reshape(h_*w_,-1)[:n]
        for e in(.12,.25,.5,.9,1.5,2.4,3.6):
            for g in(e,-e):
                Q=X+Y*g; z=np.maximum(Q@S.F,.3); mx=S.W/2+S.FL*(Q@S.R)/z-.5-sl[1].start; my=S.H/2-S.FL*(Q@S.U)/z-.5-sl[0].start; w=look(K.astype(np.float32),mx,my)[:,0]*(np.abs(look(Zs,mx,my,cv2.INTER_NEAREST,1e9)[:,0]-z)<.25+.002*z)/(.1+e)**2; num+=look(C.astype(np.float32),mx,my)*w[:,None]; den+=w
        m=(1-K.ravel()[j])*np.clip(den/.02,0,1); O=C.reshape(-1,C.shape[-1]).copy(); O[j]=O[j]*(1-m[:,None])+num/np.maximum(den,1e-9)[:,None]*m[:,None]; return O.reshape(C.shape).astype(np.float32)
    def make(s,f,g0,g1,frames):
        S=s.S; V=s.map_(); Q={g:s.got(g) for g in(g0,g1)}
        if not Q[g0] or not Q[g1]: return Q[g0] or Q[g1]
        b=[q[0][0] for q in Q.values()]; y0=max(min(q[0].start for q in b)-3,0); y1=min(max(q[0].stop for q in b)+3,S.H); x0=max(min(q[1].start for q in b)-3,0); x1=min(max(q[1].stop for q in b)+3,S.W); sl=np.s_[y0:y1,x0:x1]
        pr=s.proxy(f,sl)
        if pr is None: return []
        C=0; WS=0; Z=None; M=cv2.erode(V,np.ones((3,3),np.uint8))
        def take(g,k):
            nonlocal C,WS,Z
            c4=np.zeros((S.H,S.W,4),np.float32)
            for q,T,c,z in s.got(g): c4[q][...,:3]=c; c4[q][...,3]=1-T
            v=np.maximum(V,.30)[...,None]; top=cv2.dilate(cv2.GaussianBlur(c4[...,:3]*(V>.8)[...,None],(0,0),1.2),np.ones((9,9),np.uint8))*1.6+.02; c4=np.concatenate([np.minimum(c4[...,:3]/v,np.maximum(top,c4[...,:3])),np.minimum(c4[...,3:]/v,1.)],-1); mx,my,zf=s.source(f,g,sl,pr); u=cv2.remap(c4,mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_CONSTANT); u=np.maximum(u,0); w=cv2.remap(M,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=1.); w=np.clip((w-.12)/.7,0,1)**2+1e-6
            if s.true: w=w+.03*np.clip((cv2.remap(V,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0.)-.3)/.45,0,1)**2                          # a spot that is half hidden there still knows the colour of the train: it decides where no clean one exists
            w=w*k*(np.clip(np.minimum(np.minimum(mx-1,S.W-2-mx),np.minimum(my-1,S.H-2-my))/(.05*S.W),1e-4,1) if s.true else np.where((mx<1.)|(mx>S.W-2.)|(my<1.)|(my>S.H-2.),1e-4,1.)).astype(np.float32); C=C+u*w[...,None]; WS=WS+w; Z=zf if Z is None else Z
        for g in(g0,g1): take(g,(g1-f if g==g0 else f-g0)/(g1-g0)*2.)
        low=(WS<.10)&cv2.erode(pr[4].astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool)
        K=np.clip(WS/.02,0,1)
        if low.sum()>40:                                                                      # what a twig or a mast hides in both pictures is seen in others a little further away; its light is fitted to what is around it now
            have=[q for q in getattr(S,'have',[]) if abs(q-f)<=14 and q not in(g0,g1)]; have=sorted(have,key=lambda q:abs(q-f)); have=[q for q in have if q<g0][:2]+[q for q in have if q>g1][:2]
            P=C/WS[...,None]; W1=WS; C=0; WS=0
            for g in sorted(have,key=lambda q:abs(q-f)): take(g,1/(1+abs(g-f)*.3))
            if have:
                yy,xx=np.nonzero(low); r=np.s_[max(yy.min()-60,0):yy.max()+61,max(xx.min()-60,0):xx.max()+61]; F=C[r]/WS[r][...,None]; P_=P[r]; ok=((W1[r]>.3)&(WS[r]>.05)&pr[4][r]&(P_[...,3]>.6)&(F[...,3]>.6)).astype(np.float32); Ra=np.ones_like(F[...,:3]); kn=np.zeros(ok.shape,np.float32)
                for sg in(5.,12.,30.):                                                              # nearest surroundings first
                    n=cv2.GaussianBlur(ok,(0,0),sg); q=(cv2.GaussianBlur(P_[...,:3]*ok[...,None],(0,0),sg)+2e-4*n[...,None]+1e-7)/(cv2.GaussianBlur(F[...,:3]*ok[...,None],(0,0),sg)+2e-4*n[...,None]+1e-7); w=np.clip(n*8,0,1)*(1-kn); Ra=np.where(kn[...,None]>0,Ra*kn[...,None]+q*w[...,None],q)/np.maximum(kn+w,1e-3)[...,None]*np.minimum(kn+w,1)[...,None]+(1-np.minimum(kn+w,1))[...,None]; kn=np.minimum(kn+w,1)
                F=np.concatenate([F[...,:3]*np.clip(cv2.GaussianBlur(Ra.astype(np.float32),(0,0),2.),.08,8.),F[...,3:]],-1); m=np.clip(1.6-W1[r]/.10,0,1)*np.clip(WS[r]/.02,0,1); m=cv2.GaussianBlur(cv2.dilate(m.astype(np.float32),np.ones((3,3),np.uint8)),(0,0),1.)[...,None]; P[r]=P_*(1-m)+F*m
            K=np.maximum(K,np.clip(WS/.02,0,1)) if have else K; C,WS=P,np.ones_like(W1)
        C=C/WS[...,None]
        if s.true: C=s.beside(C,K,sl,pr)
        v=V[sl]; a=np.clip(C[...,3],0,1)*v; return [(sl,(1-a).astype(np.float32),C[...,:3]*v[...,None],np.where(a>.02,Z,1e10).astype(np.float32))]
