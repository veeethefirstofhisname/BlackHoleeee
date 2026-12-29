"""figure: hair of a person (tens of thousands of curves) -> about a thousand flat, slightly arched locks. The picture of a lock is drawn from the real hairs that it stands for;
hairs also leave their first millimetres and their shade on the skin, so that no scalp shines through. Pictures of hair run from the root (above) to the tip (below)."""
import math,numpy as np,cv2
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter,map_coordinates
from fg_lib import *
from fg_lib import _scan,_short
def melanin(mel,red):
    """colour of hair (linear) as one sees it in daylight, where light goes through many hairs. mel: 0 white, .25 light blond, .4 dark blond, .55 brown, .75 dark brown, .95 black; red: .15 usual, .7 a red head"""
    m=np.clip(np.atleast_1d(mel).astype(float),0,1); r=float(red)-.15; c=np.stack([np.exp(np.interp(m,[0,.12,.25,.40,.55,.75,.95,1],np.log(q))) for q in((.60,.57,.47,.290,.125,.046,.0155,.010),(.55,.46,.325,.172,.067,.0245,.0115,.008),(.47,.30,.175,.081,.033,.0140,.0095,.007))],1); return c*np.maximum(1+r*np.array([.45,-.30,-.70]),.2)
def even(n,p,r,m):
    """hairs with any number of points -> m points each, the same way apart"""
    X=np.zeros((len(n),m,3)); R=np.zeros((len(n),m)); st=np.r_[0,np.cumsum(n)][:-1]; t=np.linspace(0,1,m)
    for c in np.unique(n[n>1]):
        for k in np.array_split(np.nonzero(n==c)[0],max(1,int((n==c).sum())//15000)):
            i=st[k][:,None]+np.arange(c); q=p[i].astype(float); s=np.c_[np.zeros(len(k)),np.cumsum(np.linalg.norm(np.diff(q,axis=1),axis=2),1)]; s/=np.maximum(s[:,-1:],1e-9); s[:,-1]=1.; j=np.clip((s[:,:,None]<=t+1e-9).sum(1)-1,0,c-2); a=np.arange(len(k))[:,None]; u=(t-s[a,j])/np.maximum(s[a,j+1]-s[a,j],1e-9); X[k]=q[a,j]*(1-u[...,None])+q[a,j+1]*u[...,None]; rr=r[i]; R[k]=rr[a,j]*(1-u)+rr[a,j+1]*u
    ok=n>1; return X[ok],R[ok],ok
class Skin:
    """the nearest place of the skin for any point"""
    def __init__(s,v,f,n): c=v[f].mean(1); s.p=np.r_[v,c]; s.n=np.r_[n,unit(n[f].mean(1))]; s.t=cKDTree(s.p)
    def near(s,X): j=s.t.query(X.reshape(-1,3),workers=2)[1].reshape(X.shape[:-1]); return s.p[j],s.n[j],((X-s.p[j])*s.n[j]).sum(-1)
class Volume:
    """how thick the hair is everywhere: tells which way leads out of it and how much light comes in"""
    def __init__(s,X,R,cell=.005,blur=2.):
        q=X.reshape(-1,3); s.lo=q.min(0)-.05; s.c=cell; g=np.zeros(np.ceil((q.max(0)+.05-s.lo)/cell).astype(int)+1,np.float32); L=np.linalg.norm(np.diff(X,axis=1),axis=2).sum(1)/X.shape[1]; np.add.at(g,tuple(np.floor((q-s.lo)/cell).astype(int).T),np.repeat(2*R.mean(1)*L,X.shape[1]).astype(np.float32)/cell**3); s.g=gaussian_filter(g,blur)
    def at(s,x): return map_coordinates(s.g,((x.reshape(-1,3)-s.lo)/s.c-.5).T,order=1,mode='constant').reshape(x.shape[:-1])
    def out(s,x,e=.006): return unit(-np.stack([s.at(x+d)-s.at(x-d) for d in np.eye(3)*e],-1)+1e-9)
    def light(s,x,n,far=.045,k=.42): d=np.linspace(.002,far,12); return np.exp(-k*sum(s.at(x+n*a) for a in d)*far/12)
def kmeans(F,k,g,it=9):
    F=F.astype(np.float32); k=min(k,len(F)); c=F[g.choice(len(F),k,replace=False)]
    for _ in range(it):
        j=np.concatenate([np.argmin(-2*q@c.T+(c*c).sum(1)[None],1) for q in np.array_split(F,max(1,len(F)//6000))]); w=np.bincount(j,minlength=k); s=np.stack([np.bincount(j,F[:,i],minlength=k) for i in range(F.shape[1])],1); c=np.where((w>0)[:,None],s/np.maximum(w,1)[:,None],F[g.integers(0,len(F),k)]).astype(np.float32)
    return j,np.linalg.norm(F-c[j],axis=1)
class Atlas:
    """one picture for all locks of a slot: columns x rows of cells"""
    def __init__(s,cols,rows,cw,ch): s.cols,s.rows,s.cw,s.ch=cols,rows,cw,ch; s.o=np.zeros((rows*ch,cols*cw,6),np.float32); s.next=0
    def finish(s,rough=.42,dark=.30,bend=.65):
        a=np.clip(s.o[...,3],0,1); d=np.maximum(a,1e-4)[...,None]; c=np.clip(s.o[...,:3]/d,0,1); m=(a>.10).astype(np.uint8); c=(srgb(c)*255+.5).astype(np.uint8); c=margin(c,m,500) if m.any() else c; x=np.clip(s.o[...,4]/d[...,0]*bend,-.9,.9); x[a<.03]=0; z=np.sqrt(1-x*x); n=(np.stack([x,x*0,z],-1)*127.5+128).astype(np.uint8); ao=1-dark*np.clip(s.o[...,5]/d[...,0],0,1); ao[a<.03]=1-dark*.5
        return np.dstack([c,(a*255+.5).astype(np.uint8)]),n,np.dstack([(ao*255).astype(np.uint8),np.full(a.shape,int(rough*255),np.uint8),np.zeros(a.shape,np.uint8)])
def soft(a,r=1):
    for _ in range(r): a=np.concatenate([a[:1],.25*a[:-2]+.5*a[1:-1]+.25*a[2:],a[-1:]])
    return a
def rim(P,g,near=40):
    """how much a hair grows at the edge of the hair (0..1): its neighbours all stand on one side"""
    i=g.choice(len(P),min(len(P),9000),replace=False); d,j=cKDTree(P[i]).query(P,k=near,workers=2); return smoothstep(.30,.52,np.linalg.norm(P[i][j].mean(1)-P,axis=1)/np.maximum(d.mean(1),1e-6))
smoothstep=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def cards(X,R,C,k,atlas,cells,skin=None,vol=None,up=None,seed=1,wide=(.0008,.0075),step=.011,most=12,arch=.16,lift=.0004,cover=1.7,boost=1.2,feel=(1.,1.,.8,.6,2.2),tilt=.5,loose=.03,name='',most_tri=None):
    """X: hairs (n,m,3), R: their radius (n,m), C: colour at root and tip (n,2,3), k: how many locks. cells: how many places of the atlas may be used. up: function that gives the outward direction where neither skin nor volume can tell.
    A head of hair is made of three kinds of locks: a few broad ones below that close it, many narrow ones on top where the eye looks, and at the hairline ribbons of 2 to 4 mm with single hairs. most_tri: how many triangles all of them may have"""
    g=np.random.default_rng(seed); n,m,_=X.shape; t=np.linspace(0,1,m); fuzz='babyhair' in name; beard='beard' in name; k=max(k,n//5) if fuzz else max(k,min(n//6,1300)) if beard else k; wide=(.0005,.0022) if beard else wide; wide=(.0004,.0015) if fuzz else wide; step=step*1.35 if skin and name!='brows' else step; main=bool(vol and skin and n>8000 and not fuzz); brief=float(np.median(np.linalg.norm(np.diff(X[::7],axis=1),axis=2).sum(1)))<.05; k=int(k*(3.8 if main and brief else 1.)); most_tri=most_tri or (60000 if main else 6000)
    hg=skin.near(X[:,m//2])[2] if skin else np.zeros(n); F=np.c_[X[:,0]*feel[0],X[:,m//3]*feel[1],X[:,2*m//3]*feel[2],X[:,-1]*feel[3],np.clip(hg,-.01,.06)*feel[4]]; low=np.zeros(n,bool)
    if main: q_=X[:,[m//4,m//2,(3*m)//4]]; ex=vol.light(q_,vol.out(q_),far=.03).mean(1); low=ex<np.quantile(ex,.45); k1=int(k*.34); k2=int(k*1.05); j=np.zeros(n,int); far=np.zeros(n); j[low],far[low]=kmeans(F[low],k1,g); a_,far[~low]=kmeans(F[~low],k2,g); j[~low]=a_+j.max()+1; k=j.max()+1
    else: j,far=kmeans(F,k,g)
    single=np.zeros(n,bool)
    if loose and n>2000: q=far>np.quantile(far,1-loose); j[q]=k+kmeans(F[q],max(int(k*loose*(4 if not main else 2.5)),4),g)[0]; single[q]=main
    ed=np.zeros(n,bool)
    if skin and n>8000:                                                                  # the hairs of the hairline make narrow locks of their own, so that it does not look cut
        ed=rim(X[:,0],g)>g.uniform(.25,.75,n)
        if ed.sum()>200: j[ed]=j.max()+1+kmeans(F[ed]*np.array([1.8]*3+[1.]*(F.shape[1]-3)),int(min(k*.70,ed.sum()/6)),g)[0]
        else: ed[:]=False
    fine=name=='brows'; cover=.42 if fine else cover; boost=.95 if fine else boost*1.7 if fuzz else boost
    _,j=np.unique(j,return_inverse=True); k=j.max()+1; cnt=np.bincount(j); eg=np.bincount(j,ed|single)/cnt>.5; lw=np.bincount(j,low)/cnt>.5; C0=np.stack([np.stack([np.bincount(j,X[:,i,c],minlength=k) for c in range(3)],1) for i in range(m)],1)/cnt[:,None,None]; T=unit(np.gradient(C0,axis=1))
    if skin:
        sp,sn,h=skin.near(C0); N=sn
        if main and brief:                                                               # short clipped hair lies close: as broad ribbons that stand off it would look like bristles
            L0=np.linalg.norm(np.diff(C0,axis=1),axis=2).sum(1); f0=np.interp(L0,[.010,.026],[.72,.0]); d0=np.maximum(h-.0005-.0011*t,0)*f0[:,None]; C0=C0-sn*d0[...,None]; h=h-d0; T=unit(np.gradient(C0,axis=1))
        if vol: w=np.exp(-np.maximum(h,0)/.010)[...,None]; N=unit(N*w+vol.out(C0)*(1-w)+1e-9)
    else: N=np.array(np.broadcast_to(up(C0),C0.shape))
    for _ in range(3): N[:,1:-1]=.25*N[:,:-2]+.5*N[:,1:-1]+.25*N[:,2:]
    N0=unit(N); N=unit(N-T*(N*T).sum(-1,keepdims=True)+1e-9); B=np.cross(T,N); O=[]; od=np.argsort(j,kind='stable'); st=np.r_[0,np.cumsum(cnt)]
    for i in range(k):
        M=od[st[i]:st[i+1]]; c,T_,N_,B_=C0[i],T[i],N[i],B[i]; ln=float(np.linalg.norm(np.diff(c,axis=0),axis=1).sum())
        if ln<(.0012 if not(main and brief) else .0009) or (main and not brief and len(M)<3 and ln>.03): continue          # one hair alone would look like a wire
        d=X[M]-c; s=(d*B_).sum(2); hh=(d*N_).sum(2)
        if len(M)>3: q=float(np.clip(.5*math.atan2(2*(s*hh).mean(),(s*s).mean()-(hh*hh).mean()),-tilt,tilt)); a,b=math.cos(q),math.sin(q); B_,N_=a*B_+b*N_,a*N_-b*B_; s,hh=a*s+b*hh,a*hh-b*s
        al=(d*T_).sum(2)/ln+t; lo,hi=np.quantile(s,[.05,.95],axis=0) if len(M)>2 else (s.min(0),s.max(0)); mid=soft((lo+hi)/2,2); w=np.clip(soft((hi-lo)/2*1.12+(.0004 if not eg[i] else .0002),2),*((.0005,.0021) if eg[i] else (wide[0],.0095) if lw[i] else (wide[0],.0048) if main else wide)); c=c+B_*mid[:,None]; s=s-mid; a0,a1=(float(np.clip(np.quantile(al[:,0],.1),-.35,0)),float(np.clip(np.quantile(al[:,-1],.92),.8,1.25))) if len(M)>2 else (0.,1.)
        al=np.maximum.accumulate(al+np.arange(m)*1e-5,1); bent=float(np.arccos(np.clip((T_[1:]*T_[:-1]).sum(1),-1,1)).sum()); S=float(np.clip(max(ln*(a1-a0)/(step*(1.5 if lw[i] else 1.)),bent/(.42 if lw[i] else .26)),2,most)); O.append(dict(M=M,c=c,T_=T_,B_=B_,N_=N_,N_0=N0[i],S=S,W=w,ln=ln,a0=a0,a1=a1,s=s,al=al,h=hh.mean(1),r=float(R[M].mean()),low=bool(lw[i]),edge=bool(eg[i]),flat=bool(main or eg[i] or fuzz or w.mean()<.0045)))
    f_=1.
    for _ in range(40):                                                                  # as many pieces as the figure can afford: curved locks get more
        if sum(max(2,round(o['S']*f_))*(2 if o['flat'] or fine else 4) for o in O)<=most_tri or f_<.2: break
        f_*=.96
    for o in O:
        S=int(max(2,round(o['S']*f_))); u=np.linspace(o['a0'],o['a1'],S+1)
        if main: q=np.r_[0,np.cumsum(.35/m+np.arccos(np.clip((o['T_'][1:]*o['T_'][:-1]).sum(1),-1,1)))]; z=np.interp(np.linspace(np.interp(max(o['a0'],0),t,q),np.interp(min(o['a1'],1),t,q),S+1),q,t); u=z; u[0]=o['a0']; u[-1]=o['a1']                  # the pieces are short where the lock bends
        at=lambda A:np.stack([np.interp(u,t,A[:,q]) for q in range(A.shape[1])],1); o.update(p=at(o['c'])+o['T_'][0]*np.minimum(u,0)[:,None]*o['ln']+o['T_'][-1]*np.maximum(u-1,0)[:,None]*o['ln'],B=unit(at(o['B_'])),N=unit(at(o['N_'])),N0=unit(at(o['N_0'])),w=np.interp(u,t,o['W']),u=u)
    # which locks share a picture
    f=np.array([[math.log(o['w'].mean()),math.log(o['ln']),.7*math.log(len(o['M'])/o['w'].mean()),3*o['a0'],3*o['a1']] for o in O]); f/=np.maximum(f.std(0),.05); q,far=kmeans(f,cells,g,12) if len(O)>cells else (np.arange(len(O)),np.zeros(len(O))); base=atlas.next; _,q=np.unique(q,return_inverse=True); atlas.next+=q.max()+1; model={}
    for a in range(q.max()+1): z=np.nonzero(q==a)[0]; model[a]=int(z[np.argmin(far[z])])
    cw,ch=atlas.cw,atlas.ch; used=0.
    for a,i in model.items():
        o=O[i]; M=o['M']; x=o['s']/np.interp(o['al'],t,o['W']); y=(o['al']-o['a0'])/(o['a1']-o['a0']); r=np.maximum(R[M],1e-5)/np.interp(o['al'],t,o['W'])*boost*(1.3 if o['edge'] and main else 1.); h=o['h'].copy(); c=C[M]; now=float((r.mean(1)).sum())
        if len(M)>2 and now<cover:                                                       # more hairs between the ones that are there, until the lock is as thick as real hair
            z=int(min((cover-now)/max(r.mean(),1e-5),len(M)*(5 if len(M)>9 else .6)))
            if z>0: a_=g.integers(0,len(M),z); pre=np.argsort(np.abs(x[a_][:,m//2,None]-x[None,:,m//2])+g.random((z,len(M)))*.35,1)[:,1]; v=g.random((z,1))*.8+.1; x=np.r_[x,x[a_]*(1-v)+x[pre]*v+g.normal(0,.02,(z,1))]; y=np.r_[y,y[a_]*(1-v)+y[pre]*v]; r=np.r_[r,r[a_]]; h=np.r_[h,h[a_]*(1-v[:,0])+h[pre]*v[:,0]]; c=np.r_[c,c[a_]]
        ok=np.abs(x).max(1)<1.03; ok=ok if ok.any() else np.ones(len(x),bool); x,y,r,h,c=x[ok],y[ok],r[ok],h[ok],c[ok]; y=y+(g.random((len(y),1))**(1.6 if not o['flat'] else 1.)*min(1. if not main else .22,(.0012 if fine else .0060 if main and not o['edge'] else .0022 if not o['flat'] else .0050)/max(o['ln'],.004)))*(1-t)**2; r=r*np.interp(t,[0,.05,.12],[.35,.85,1.]) if main else r; y=y*(1-min(.34,.016/max(o['ln'],.004))*g.random((len(y),1))**1.5) if skin and not fine else y; e=np.argsort(h); x,y,r,c=x[e],y[e],r[e],c[e]; rank=np.linspace(1,0,len(x)) if len(x)>1 else np.zeros(1); r=r*np.interp(t,[0,.7,1],[1,.92,.22] if not fine else [.75,.80,.12]); col=np.concatenate([c,np.stack([rank,rank],1)[...,None]],2); X_=(np.clip(x,-1,1)*.5*(cw-3)/(cw)+.5)*cw-.5; Y_=np.clip(y,-.02,1.02)*(ch-3)+1; Y_=np.maximum.accumulate(Y_+np.arange(m)*1e-3,1)
        row,cl=divmod(base+a,atlas.cols); _scan(atlas.o,cl*cw,row*ch,X_.astype(np.float64),Y_.astype(np.float64),(r*.5*(cw-3)).astype(np.float64),col.astype(np.float64),np.full(len(x),.96 if not fine else .80)*(g.uniform(.55,1.,len(x)) if fine or o['flat'] else 1.),cw,ch); used+=float(atlas.o[row*ch:(row+1)*ch,cl*cw:(cl+1)*cw,3].mean())
    V,Nn,U,K,Fc,root,num=[],[],[],[],[],[],[]; nv=0
    for i,o in enumerate(O):
        S=len(o['u']); row,cl=divmod(base+int(q[i]),atlas.cols); mir=-1. if (i!=model[int(q[i])] and g.random()<.5) else 1.; y=np.linspace(0,1,S); rn=g.random()
        F_=o['flat'] or fine; mid=(-1.,1.) if F_ else (-1.,0.,1.)
        for e in mid: V.append(o['p']+o['B']*(o['w']*e)[:,None]+o['N']*((arch*o['w']*(.55 if e==0 else -.45)) if not F_ else o['w']*0)[:,None]); nn=o['N']*np.sign((o['N']*o['N0']).sum(1,keepdims=True)+1e-9); Nn.append(unit(nn*.55+o['N0']*.45+o['B']*e*.40)); U.append(np.stack([np.full(S,(cl+.5+.5*mir*e*(cw-3)/cw)/atlas.cols),1-(row+(y*(ch-3)+1.5)/ch)/atlas.rows],1)); K.append(np.stack([np.clip(o['u'],0,1),np.full(S,rn),np.zeros(S)],1)); root.append(np.repeat(o['p'][:1],S,0)); num.append(np.full(S,i))
        a=np.arange(S-1)
        for l,rr in[(nv+q_*S,nv+q_*S+S) for q_ in range(len(mid)-1)]: Fc+= [np.stack([l+a,rr+a,l+a+1],1),np.stack([rr+a,rr+a+1,l+a+1],1)]
        nv+=len(mid)*S
    V,Nn,U,K,root,num=[np.concatenate(z) for z in(V,Nn,U,K,root,num)]; Fc=np.concatenate(Fc); turn=(np.cross(V[Fc[:,1]]-V[Fc[:,0]],V[Fc[:,2]]-V[Fc[:,0]])*Nn[Fc].mean(1)).sum(1)<0; Fc[turn]=Fc[turn][:,[0,2,1]]
    if skin:                                                                             # high enough that the round skull does not come through a flat lock; the root itself stays on the skin
        sg_=np.array([o['ln']*np.diff(o['u']).max() for o in O]); wm=np.array([o['w'].mean() for o in O]); hi_=np.array([0. if o['low'] else .0003+.0011*g.random() for o in O]) if main else np.zeros(len(O)); lf=(lift+hi_+np.minimum(sg_,.03)**2/.60+wm**2/.13)[num]*np.where((K[:,0]<1e-6)&(n>400),.70,1.) if name!='brows' else lift; p,nn,h=skin.near(V); go=np.where((h<lf)&(np.linalg.norm(V-p,axis=1)<.014),lf-h,0); V=V+nn*go[:,None]
    K[:,2]=vol.light(V,Nn) if vol else 1.
    print(f'   {name or "hair"}: {n} hairs -> {len(O)} locks, {len(Fc)} triangles, {len(model)} pictures filled {used/max(len(model),1):.2f}, width mm {np.quantile([o["w"].mean()*2000 for o in O],[.1,.5,.9]).round(1)}, length mm {np.quantile([o["ln"]*1000 for o in O],[.1,.5,.9]).round(0)}',flush=True); return dict(v=V,n=Nn,uv=U,f=Fc,col=K,root=root,num=num)
class Onskin:
    """places in the picture of the skin for points on the skin, and lines that lie on it"""
    def __init__(s,v,f,uv,size):
        a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]; ar=np.linalg.norm(np.cross(b-a,c-a),axis=1); k=ar>1e-12; f=f[k]; a,b,c,ar=a[k],b[k],c[k],ar[k]; s.t=cKDTree((a+b+c)/3); s.a=a; s.P=np.stack([a,b,c],1); s.G=np.linalg.pinv(np.stack([b-a,c-a],2)); s.D=np.stack([uv[f[:,1]]-uv[f[:,0]],uv[f[:,2]]-uv[f[:,0]]],2); s.u=uv[f[:,0]]; s.J=s.D@s.G; s.size=size; s.px=np.sqrt(np.abs(np.linalg.det(s.D))/ar)*size
    def at(s,p): k=s.t.query(p,k=8,workers=2)[1]; q=np.einsum('nkij,nkj->nki',s.G[k],p[:,None]-s.a[k]); low=np.minimum(np.minimum(q[...,0],q[...,1]),1-q.sum(-1)); r=np.arange(len(p)); b=np.argmax(np.maximum(low,-9)-.02*np.arange(8),1); t=k[r,b]; q=np.clip(q[r,b],0,1); return t,s.u[t]+np.einsum('nij,nj->ni',s.D[t],q)
    def draw(s,im,X,R,C,al):
        """hairs X (n,m,3) onto the picture im (rows from above). R radius in metres, C colours in the values of the picture"""
        al=np.asarray(al,np.float64)*(.55 if len(X)>12000 else 1.); t,u=s.at(X[:,0]); L=u[:,None]+np.einsum('nij,nmj->nmi',s.J[t],X-X[:,:1]); P=np.stack([L[...,0]*s.size-.5,(1-L[...,1])*s.size-.5],-1); _short(im,P.astype(np.float64),(R*s.px[t][:,None]).astype(np.float64),C.astype(np.float64),np.broadcast_to(np.asarray(al,np.float64),(len(X),)).copy())
    def shade(s,p,blur=.0036,n=1024):
        """how many hairs grow per square millimetre: a small picture"""
        t,u=s.at(p)
        if blur>.0012:                                                                   # counted in space at the corners of the skin, not in the picture: so its pieces show no seam. The normal counts too: the ear gets nothing from the head behind it
            _,k=np.unique(np.round(s.P.reshape(-1,3)*1e5),axis=0,return_inverse=True); k=k.reshape(-1); m=k.max()+1; Q=np.zeros((m,3)); Q[k]=s.P.reshape(-1,3); fn=np.cross(s.P[:,1]-s.P[:,0],s.P[:,2]-s.P[:,0]); N=unit(np.stack([np.bincount(k,np.repeat(fn[:,c],3),minlength=m) for c in range(3)],1)+1e-15); w=.006
            r=cKDTree(np.c_[p,N[k.reshape(-1,3)[t]].mean(1)*w]); v=sum(z*r.query_ball_point(np.c_[Q,N*w],q*blur,return_length=True,workers=2)/(math.pi*(q*blur*1000)**2) for q,z in((.8,.30),(1.5,.40),(2.3,.30))); v=v[k].reshape(-1,3); d=np.zeros((n,n),np.float32); on=np.zeros((n,n),np.uint8)
            q=np.stack([s.u,s.u+s.D[:,:,0],s.u+s.D[:,:,1]],1); q=np.stack([q[...,0]*n-.5,(1-q[...,1])*n-.5],-1)
            for i in range(len(q)):
                x0,y0=np.maximum(np.floor(q[i].min(0)).astype(int)-1,0); x1,y1=np.minimum(np.ceil(q[i].max(0)).astype(int)+2,n); M=np.c_[q[i],np.ones(3)]
                if x1<=x0 or y1<=y0 or abs(np.linalg.det(M))<1e-9: continue
                X,Y=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1)); b=np.stack([X,Y,np.ones_like(X)],-1)@np.linalg.inv(M); e=b.min(-1); o=on[y0:y1,x0:x1]; new=(e>-1e-6)|((e>-.6)&(o==0)); b=np.clip(b,0,1); d[y0:y1,x0:x1][new]=((b@v[i])/b.sum(-1))[new]; o[new]=1
            k3=np.ones((3,3),np.uint8)
            for _ in range(3): e=cv2.dilate(d,k3); o=cv2.dilate(on,k3); d=np.where(on>0,d,e); on=o
        else:
            g=np.zeros((n,n),np.float32); x=np.clip((u[:,0]*n).astype(int),0,n-1); y=np.clip(((1-u[:,1])*n).astype(int),0,n-1); pl=s.px[t]*n/s.size; px=np.median(pl); np.add.at(g,(y,x),(pl/1000)**2); d=cv2.GaussianBlur(g,(0,0),max(blur*px,.8))          # the pieces of the skin have different scales in the picture
        if blur>.0012 and (d>.05).any(): d*=.75*np.clip(d/np.quantile(d[d>.05],.65),0,1)**3.2                    # single hairs stand at the edge of a head of hair, no colour between them
        if blur>.0012 and len(p)<2500: d*=.03                                              # a few fine hairs throw no shade (figure.py makes small groups 20 times stronger)
        return d
# ------------------------------------------------------------------ eyelashes
def lashes(L,sg,woman,g,m=9):
    """hairs along both lids of one eye. L: Lid, sg: -1 left, 1 right (which way the temple lies)"""
    out=[]
    for up,n,ln in((True,150 if woman else 115,.0102 if woman else .0086),(False,78 if woman else 60,.0058 if woman else .0050)):
        x=np.sort(g.uniform(L.x0+.0009,L.x1-.0005,n)) if sg>0 else np.sort(g.uniform(L.x0+.0005,L.x1-.0009,n)); f=(x-L.x0)/(L.x1-L.x0); f=f if sg>0 else 1-f; e=L.up(x) if up else L.low(x); r=np.interp(x,L.x,L.rh if up else L.rl)+g.uniform(-.0002,.0003,n); X=np.zeros((n,m,3)); X[:,0]=L.c+np.stack([x,r*np.cos(e),r*np.sin(e)],1); l=ln*np.interp(f,[0,.12,.45,.8,1],[.42,.66,.92,1.,.74])*np.clip(g.normal(1,.12,n),.55,1.25); fan=np.interp(f,[0,.5,1],[-.38,.06,.80])*sg+g.normal(0,.10,n); a0,a1=((-.12,.95 if woman else .66) if up else (-.62,-.20)); a0=a0+g.normal(0,.07,n)+(e*.25 if up else 0); a1=a1+g.normal(0,.10,n)
        for i in range(1,m): s=i/(m-1); a=a0+(a1-a0)*s**.85; X[:,i]=X[:,i-1]+unit(np.stack([fan*(.75+.5*s),np.cos(a),np.sin(a)],1))*(l/(m-1))[:,None]
        c=np.floor(np.arange(n)/g.choice([2,3,4],1)[0]).astype(int); mean=np.stack([np.bincount(c,X[:,-1,i])/np.bincount(c) for i in range(3)],1)[c]; X+=((mean-X[:,-1])*g.uniform(.25,.75,n)[:,None])[:,None]*(np.linspace(0,1,m)**1.6)[None,:,None]; out.append((X,np.outer(np.full(n,.000048 if up else .000036),np.linspace(1,.22,m))))
    return np.concatenate([o[0] for o in out]),np.concatenate([o[1] for o in out])
