"""gp_sew.py: shoes, socks, hats, vests, aprons, braces, ties and everything else that is built and not cut out of the body like the pieces of gp_tailor.py.
Every garment function takes env (the person, filled by gp.py) and settings and gives back the finished object and the sheet that the next garment lies on. Lengths in metres;
as in gp_tailor.py x>0 is the left side of the person and -y is ahead. A foot has its own measures: a ahead, b outwards, z up from the ground below the bare foot."""
import sys; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/py')
from cast import *
import gp_tailor as tl
from gp_tailor import ss,un,STUFF
from scipy.spatial import cKDTree,ConvexHull
from scipy.ndimage import gaussian_filter1d,gaussian_filter
class Bits(tl.Sewn):
    """a garment made of separate slabs, tubes and shells"""
    def __init__(s,t=.0014): s.P=[]; s.next=0; s.t=t; s.flat=type('Far',(),dict(far=0.))()
    def grid(s,G,W,mat=0,wrap=False,at={},uv=None,flip=None,part=None,under=0):
        """a net of points (rows, columns, 3); wrap: the last column meets the first"""
        r,c=G.shape[:2]; P=G.reshape(-1,3); i,j=np.meshgrid(np.arange(r-1),np.arange(c if wrap else c-1),indexing='ij'); i,j=i.ravel(),j.ravel(); k=(j+1)%c; F=np.stack([i*c+j,i*c+k,(i+1)*c+k,(i+1)*c+j],1)
        if uv is None:
            Q=np.concatenate([G,G[:,:1]],1) if wrap else G; u=np.c_[np.zeros(r),np.cumsum(np.linalg.norm(np.diff(Q,axis=1),axis=2),1)]; u=np.median(u,0) if not wrap else np.quantile(u,.75,0); v=np.r_[0,np.cumsum(np.quantile(np.linalg.norm(np.diff(G,axis=0),axis=2),.75,1))]; U=np.stack([np.stack([u[j],v[i]],1),np.stack([u[j+1],v[i]],1),np.stack([u[j+1],v[i+1]],1),np.stack([u[j],v[i+1]],1)],1)
        else: U=uv.reshape(-1,2)[F]
        if flip is not None:
            n=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,3]]-P[F[:,0]]);
            if (n*(P[F].mean(1)-flip)).sum()<0: F=F[:,::-1]; U=U[:,::-1]
        s.add(P,F.tolist(),U.reshape(-1,2),s.fresh() if part is None else part,W.reshape(len(P),-1),mat,at,under); return F
    def tube(s,P,r,W,mat=0,n=8,flat=1.,closed=False):
        """a cord along the points P; W: weights per point"""
        from face import tube; v,f=tube(P,r,n,flat,closed); k=len(P); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; l=np.r_[l,l[-1]+np.linalg.norm(P[0]-P[-1])]; i=np.arange(len(f))//n; j=np.arange(len(f))%n; rr=float(np.mean(r)); g=2*np.pi*rr/n; U=np.stack([np.stack([j*g,l[i]],1),np.stack([(j+1)*g,l[i]],1),np.stack([(j+1)*g,l[i+1]],1),np.stack([j*g,l[i+1]],1)],1); a=v[f]; o=np.repeat(P,n,0)
        if (np.cross(a[:,1]-a[:,0],a[:,3]-a[:,0])*(a.mean(1)-o[f].mean(1))).sum()<0: f=f[:,::-1]; U=U[:,::-1]
        pc=np.minimum(l[i]//.35,40).astype(int); p0=s.fresh(); s.next+=int(pc.max()); s.add(v,f.tolist(),U.reshape(-1,2),p0+pc,np.repeat(np.atleast_2d(W) if len(np.atleast_2d(W))==k else np.repeat(np.atleast_2d(W),k,0),n,0),mat)
        if not closed:
            for q,a in((0,-1),(k-1,1)): c=v[q*n:q*n+n].mean(0); f2=[[n,(m+1)%n,m] if a<0 else [n,m,(m+1)%n] for m in range(n)]; s.add(np.r_[v[q*n:q*n+n],c[None]],f2,np.zeros((3*n,2)),-1,np.repeat((np.atleast_2d(W)[min(q,len(np.atleast_2d(W))-1)])[None],n+1,0),mat)
tl.Sewn.grid=Bits.grid; tl.Sewn.tube=Bits.tube
def flatmat(name,col,rough=.6,scale=400.,bump=.10,wear=0.,metal=0.,stitch=None,crease=0.,grain=None,dirt=0.,lines=((.0024),),weave=None):
    """leather, rubber, suede, cord, metal. grain: size of the leather's pores per metre; stitch: colour of the seams at `lines` from the edge of a part; crease: folds across the ball of the foot (attribute hem); weave: threads per metre (canvas, lace)"""
    m,t=material(name); P=OBJ(t); mt=t.math; mul=lambda *a,**k:mt('MULTIPLY',*a,**k); add=lambda *a,**k:mt('ADD',*a,**k); bell=lambda x,c,w:mt('EXPONENT',mul(-1.,mt('POWER',mt('DIVIDE',mt('SUBTRACT',x,c),w),2.))); at=t('Attribute'); at.attribute_name='cloth'; sx=t('SeparateXYZ',{0:at.outputs['Vector']}); U,V=sx.outputs[0],sx.outputs[1]
    n0,n1=noise(t,P,35.,4.,.6),noise(t,P,scale,3.,.6); H=mul(n1,bump); c=t.mix(t.ramp(n0,[(.32,0),(.70,1)]),tuple(x*.80 for x in col),tuple(min(1.,x*1.16) for x in col))
    if grain: v=t('TexVoronoi',{'Vector':P,'Scale':grain}); v.feature='DISTANCE_TO_EDGE'; H=add(H,mul(t.ramp(v.outputs[0],[(0,0),(.16,1)]),.10))
    if weave: w=mul(mt('SINE',mul(U,6.28319*weave)),mt('SINE',mul(V,6.28319*weave))); H=add(H,mul(w,.12)); c=t.mix(mul(add(.5,mul(w,.5)),.25),c,tuple(x*.6 for x in col))
    pd=ATT(t,'patch')
    if stitch is not None:
        for q in lines: b=bell(pd,q,.00055); d=t.ramp(mt('PINGPONG',mt('DIVIDE',add(U,V),.0034),.5),[(.12,0),(.22,1)]); c=t.mix(mul(mul(b,d),.95,clamp=True),c,(*stitch,1)); H=add(H,mul(mul(b,d),.22)); H=add(H,mul(bell(pd,q,.0016),-.35))
    if wear: e=mt('LESS_THAN',pd,.0016); c=t.mix(mul(add(mul(e,.55),t.ramp(noise(t,P,70.,5.,.7),[(.58,0),(.74,.6)])),wear,clamp=True),c,tuple(min(1.,x*1.9+.035) for x in col))
    if crease: k=ATT(t,'hem'); cr=noise(t,t('Mapping',{0:P,3:(55.,190.,60.)}),1.,3.,.6); H=add(H,mul(mul(mt('SUBTRACT',cr,.5),k),2.6*crease))
    if dirt: lo=t('MapRange',{0:t('SeparateXYZ',{0:P}).outputs[2],1:.075,2:.0,3:.12,4:1.}).outputs[0]; c=t.mix(mul(mul(t.ramp(noise(t,P,42.,6.,.68),[(.36,0),(.66,1)]),lo),dirt,clamp=True),c,(.19,.155,.115,1))
    c=t.mix(mul(ATT(t,'inside'),.6),c,tuple(x*.35 for x in col)); m['fuzz']=.30 if rough>.85 else .02; t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':add(rough,mul(mt('SUBTRACT',n0,.5),.22),clamp=True),'Metallic':metal,'Specular IOR Level':.35,'Normal':t('Bump',{'Height':H,'Strength':1.,'Distance':.001})})); return m
def band(d,also=True,w=.007,least=14):
    """the points near a cut: where the net of the body is coarse, a little further away"""
    while ((d<w)&also).sum()<least and w<.03: w*=1.25
    return (d<w)&also
def hull(Q,ce,an):
    """how far the hull of flat points Q reaches from ce in the directions an"""
    q=ConvexHull(Q-ce).equations; d=an@q[:,:2].T; return np.where(d>1e-6,-q[:,2]/np.where(d>1e-6,d,1),9.).min(1)
# ------------------------------------------------------------------ shoes
KIND=dict(boot=dict(shaft=.145,top=90,hs=.017,drop=.005,wall=.004,ledge=.0042,box=.047,padded=.0045,rows=7,hooks=3,lug=.0045,tongue=.022,cap=.058,m=.0065,width=1.03),
          work=dict(shaft=.135,top=90,hs=.016,drop=.010,wall=.003,ledge=.0050,box=.048,padded=.0030,rows=7,hooks=0,lug=.0032,tongue=.020,cap=.060,m=.0065,width=1.04),
          sneaker=dict(shaft=0.,top=77,hs=.017,drop=.004,wall=.011,ledge=.0030,box=.040,padded=.0045,rows=6,hooks=0,lug=.0,tongue=.024,cap=.050,m=.0055,width=1.01),
          low=dict(shaft=0.,top=77,hs=.009,drop=.013,wall=.0025,ledge=.0036,box=.034,padded=.0016,rows=4,hooks=0,lug=.0,tongue=.014,cap=.062,m=.0040,width=1.,heel=1,pinch=.007),
          flat=dict(shaft=0.,top=76,hs=.010,drop=.007,wall=.0030,ledge=.0026,box=.031,padded=.0018,rows=4,hooks=0,lug=.0,tongue=.012,cap=0.,m=.0040,width=.98,pinch=.004))
def shoes(env,style='boot',col=(.085,.050,.028),second=None,sole=(.022,.021,.020),welt=None,lace=(.045,.032,.022),metal=(.32,.28,.20),stuff='leather',stitch=(.30,.21,.12),wear=.35,dirt=.25,rough=None,shaft=None):
    """a pair of shoes on the feet of this person. style: boot (hiking), work, sneaker, low (leather, with a heel), flat (soft low shoe); second: colour of caps and side parts; shaft: height of the edge above the foot, for boots"""
    kind=style; K=dict(KIND[kind]); K['m']+=.0018*any(g_.get('name')=='socks' for g_ in env['sheets']); shells=[]; K.update(shaft=shaft) if shaft else None; F=env['F']; s=Bits(.0013); names=F.names; second=second or tuple(c*.72 for c in col); SV=[];SF=[];SE=[]; ns=0; nv=56; low=0.; NW=len(names)
    for x in 'LR':
        i=names.index; J=lambda n:(F.T[i(n)]@np.r_[F.J[n],1.])[:3]; an,to=J('foot.'+x),J('toe2-1.'+x); own=[q for q,n in enumerate(names) if n.endswith('.'+x) and n.startswith(('foot','toe','lowerleg'))]; V=F.P[F.W[:,own].sum(1)>.5]; V=V[V[:,2]<an[2]+.20]; d=(to-an)*[1,1,0]; d=un(d); e=np.array([-d[1],d[0],0.]); e*=np.sign(e[0]*(1 if x=='L' else -1)); o=np.array([an[0],an[1],V[:,2].min()]); R=np.stack([d,e,[0,0,1.]]); V=(V-o)@R.T
        fo=V[V[:,2]<.045]; a1,a0=fo[:,0].max(),fo[:,0].min(); L=a1-a0; k=L/.262; m=K['m']; tip=a1+.013*k; aQ=.064*k; zQ=V[np.abs(V[:,0]-aQ)<.006][:,2].max()+.012; ab=a0+.70*L; ga=np.linspace(a0,tip,120); W0=np.array([[q[:,1].min(),q[:,1].max()] if len(q:=fo[np.abs(fo[:,0]-g)<.007])>2 else [np.nan]*2 for g in ga]); ok=~np.isnan(W0[:,0]); W0=np.stack([np.interp(ga,ga[ok],gaussian_filter1d(W0[ok,c],3.)) for c in(0,1)],1)*K['width']+[-m,m]; ae=tip-.050*k; we=[np.interp(ae,ga,W0[:,c]) for c in(0,1)]; cb=(we[0]+we[1])/2; hw=(we[1]-we[0])/2; big=V[V[:,2]<.04]; big=big[big[:,0]>a1-.02]; cb1=cb+.35*(big[:,1].mean()-cb)
        q=np.clip((ga-ae)/(tip-ae),0,1); wt=hw*(1-q**2.7)**(1/2.2); bc=cb+(cb1-cb)*q; lo=np.where(ga<ae,W0[:,0],bc-wt); hi=np.where(ga<ae,W0[:,1],bc+wt); T0=np.array([q_[:,2].max() if len(q_:=V[np.abs(V[:,0]-g)<.006]) else np.nan for g in ga]); ok=~np.isnan(T0); T0=np.interp(ga,ga[ok],T0[ok])+m; H=np.maximum(gaussian_filter1d(T0,2.),K['box']*k); H=np.where(ga>ae,np.maximum(np.interp(ae,ga,H)+(K['box']*k-np.interp(ae,ga,H))*np.minimum(q*1.6,1),0)*(1-q**3.4)**(1/2.6),H)
        th=np.arange(nv)*2*np.pi/nv; an2=np.stack([-np.cos(th),np.sin(th)],1); O=[];U=[];X=[]; tt=np.linspace(0,2*np.pi,96,endpoint=False)               # sections: from the tip backwards, around the heel, up the ankle
        ds=np.r_[.0007,.0025,.0055,.010,.016,.023,np.linspace(.031,tip-aQ,max(8,int((tip-aQ-.03)/.0085)))*1.]
        def sec(Q,c,org,u): r=hull(Q,c,an2); X.append((org,u,c,r))
        for g in ds: a=tip-g; b0,b1,h=np.interp(a,ga,lo),np.interp(a,ga,hi),np.interp(a,ga,H); bm,w=(b0+b1)/2,(b1-b0)/2; zw=min(.016,h*.45); n_=np.interp(g,[0,.05,.12],[2.5,2.5,2.05]); y,z=np.cos(tt),np.sin(tt); Q=np.stack([bm+w*np.sign(y)*np.abs(y)**(2/n_),np.where(z>0,zw+(h-zw)*np.abs(z)**(2/n_),zw-zw*np.abs(z)**.5)],1); sec(np.stack([zQ-Q[:,1],Q[:,0]],1),np.array([zQ-h*.5,bm]),np.array([a,zQ]),np.array([0.,-1.]))
        for ph in np.radians(np.arange(6,K['top']+.1,6.)): u=np.array([-math.sin(ph),-math.cos(ph)]); p=V[:,[0,2]]-[aQ,zQ]; ro=p@u; k_=band(np.abs(p[:,0]*u[1]-p[:,1]*u[0]),ro>0); Q=np.stack([ro[k_],V[k_,1]],1); mi,ma=Q.min(0),Q.max(0); c=(mi+ma)/2; sec(Q,c,np.array([aQ,zQ]),u); X[-1]=(*X[-1][:3],X[-1][3]+m)
        if K['shaft']:
            for z in np.arange(zQ+.011,K['shaft']+.001,.011): k_=band(np.abs(V[:,2]-z)); Q=np.stack([aQ-V[k_,0],V[k_,1]],1); mi,ma=Q.min(0),Q.max(0); sec(Q,(mi+ma)/2,np.array([aQ,z]),np.array([-1.,0.])); X[-1]=(*X[-1][:3],X[-1][3]+m+.0015)
        n=len(X); C=gaussian_filter1d(np.array([q[2] for q in X]),1.1,axis=0,mode='nearest'); Rr=np.array([q[3] for q in X]); C[:6]=np.array([q[2] for q in X])[:6]; Rr[6:]=gaussian_filter1d(Rr,1.1,axis=0,mode='nearest')[6:]; pad=np.exp(-((np.arange(n)-(n-2.2))/1.3)**2)*K['padded']; Rr=Rr+pad[:,None]*(1-.5*np.exp(-(tl.wrap(th)/.7)**2)); Rr=gaussian_filter1d(Rr,.8,axis=1,mode='wrap')
        q=C[:,None]+an2[None]*Rr[...,None]; G=np.empty((n,nv,3)); og=np.array([q_[0] for q_ in X])[:,None]; uu=np.array([q_[1] for q_ in X])[:,None]; az=og+uu*q[...,:1]; G[...,0],G[...,2],G[...,1]=az[...,0],az[...,1],q[...,1]; G[...,2]=np.maximum(G[...,2],0.0)
        g=G[...,0]; cre=ss(.020,.004,np.abs(g-(ab+.004*k)))*ss(.012,.030,G[...,2]); G[...,2]-=cre*.0014*(1+np.sin((g-ab)*2*np.pi/.0105))*.5
        ks=min(1.,k*1.05); hs,drop=K['hs']*ks,K['drop']*ks; heel=K.get('heel'); ab0=a0+.27*L
        def warp(Q): Q=Q.copy(); a=Q[...,0]; Q[...,2]+=-drop*ss(ab0,ab-.01,a)+.0085*k*np.clip((a-ab)/(tip-ab),0,1)**1.8; return Q
        def world(Q): return warp(Q)@R+o
        def weights(Q): a,z=Q[...,0].ravel(),Q[...,2].ravel(); w=np.zeros((len(a),NW)); t=ss(ab-.022*k,ab+.022*k,a)*ss(.09,.05,z); l=ss(.085,.150,z)*ss(aQ+.03,aQ-.0,a); w[:,i('toe2-1.'+x)]=t*(1-l); w[:,i('foot.'+x)]=(1-t)*(1-l); w[:,i('lowerleg02.'+x)]=l; return w.reshape(*Q.shape[:-1],NW)
        cen=np.stack([G.mean(1)[:,0],G.mean(1)[:,1],G.mean(1)[:,2]],1); Ng=np.cross(np.gradient(G,axis=0),np.roll(G,-1,1)-np.roll(G,1,1)); Ng=un(Ng); Ng*=np.sign((Ng*(G-cen[:,None])).sum()) ; Ng[0]=[1,0,0]
        def at(I,Vv,h=0.):
            """a place on the shoe: number of the section, angle (0: top, above 0: outer side), height above the leather"""
            I=np.clip(I,0,n-1.001); q=(Vv/(2*np.pi)*nv)%nv; a,b=I.astype(int),q.astype(int); f,g=(I-a)[...,None],(q-b)[...,None]; A=lambda M:(M[a,b]*(1-g)+M[a,(b+1)%nv]*g)*(1-f)+(M[a+1,b]*(1-g)+M[a+1,(b+1)%nv]*g)*f; return A(G)+un(A(Ng))*np.asarray(h)[...,None],un(A(Ng))
        mid=world(cen[n//2]); s.grid(world(G),weights(G),0,True,{'hem':cre.ravel()},flip=mid); tp=world(G[0].mean(0)[None]); s.add(np.r_[world(G[0]),tp],[[nv,(q_+1)%nv,q_] for q_ in range(nv)],np.zeros((nv*3,2)),-1,np.r_[weights(G[0]),weights(G[0])[:1]],0)
        t_=.0022+K['padded']*.8; g1=G[-1]; nn=Ng[-1]; ax=un(G[-1]-G[-3]); rim=[g1]+[g1+ax*t_*.62*math.sin(w)-nn*t_*(1-math.cos(w))*.6 for w in(.6,1.3,2.1,2.9)]+[g1-nn*t_*1.25-ax*d_ for d_ in(.006,.016,.030)]; rim=np.array(rim); s.grid(world(rim),np.repeat(weights(g1)[None],len(rim),0),0 if kind!='sneaker' else 1,True,{'inside':np.repeat([0,0,0,0,.2,1,1,1],nv)},flip=None); F_=s.P[-1];
        Pq=F_['V'][np.array(F_['F'][:nv])];
        if (np.cross(Pq[:,1]-Pq[:,0],Pq[:,3]-Pq[:,0])*(Pq.mean(1)-world(cen[-1]))).sum()<0: F_['F']=[q_[::-1] for q_ in F_['F']]; F_['UV']=F_['UV'].reshape(-1,4,2)[:,::-1].reshape(-1,2)
        def slab(I,Vv,t=.0013,mat=1,lift=0.,out=None,wt=None):
            """a part sewn onto the shoe: rows and columns of places"""
            de=np.full(I.shape,.3); P0,_=at(I,Vv); r,c=I.shape; lr=np.c_[np.zeros(r),np.cumsum(np.linalg.norm(np.diff(P0,axis=1),axis=2),1)]; lc=np.r_[np.zeros((1,c)),np.cumsum(np.linalg.norm(np.diff(P0,axis=0),axis=2),0)]; de=np.minimum.reduce([lr,lr[:,-1:]-lr,lc,lc[-1:]-lc]); P,N=at(I,Vv,lift+t*ss(-.0002,.0012,de)); s.slab(world(P),lr,lc,(weights(P) if wt is None else wt(P)).reshape(-1,NW),t,mat,de,up=N@R); return P
        ed=lambda q_:np.unique(np.r_[0,.012,.04,np.linspace(.10,.90,max(4,q_-6)),.96,.988,1]); mesh=lambda a,b:np.meshgrid(ed(a),ed(b),indexing='ij'); sect=lambda a_:float(np.interp(-a_,-(np.array([q_[0][0] for q_ in X[:len(ds)]])),np.arange(len(ds)))); it=sect(tip-(.098 if kind in('low','flat') else .090)*k); ie=n-1.02; vth=lambda I:np.interp(I,[it,it+3,ie],[.17,.24,.30 if not K['shaft'] else .34]); q_n=14
        if K['tongue']:                                                                 # the tongue below the laces, higher than the edge
            A,B_=mesh(20,9); I=it-1.5+(ie+.9-it+1.5)*A; Vv=(B_*2-1)*np.interp(I,[it-1.5,it+2,ie],[.20,.42,.62]); P,N=at(I,Vv,.0010); ex=ss(.86,1.,A)[...,None]; up=un(np.array([-.18,0,1.]) if K['shaft'] else np.array([.10,0,1.])); P=P+up*ex*K['tongue']*(1-.25*(B_[...,None]*2-1)**2)+N*(ex*.0015+ss(.3,1,A)[...,None]*.0008); lr=(B_-.5)*.05; lc=A*.12; s.slab(world(P),lr,lc,weights(P).reshape(-1,NW),.0028,1,up=N@R)
        for sd in(1,-1):                                                                 # the two sides with the eyelets
            A,B_=mesh(20,7); I=it-.4+(ie-it+.4)*A; wd=np.interp(A,[0,.12,1],[.10,.30,.40 if not K['shaft'] else .36]); Vv=sd*(vth(I)+wd*B_); slab(I,Vv,.0014,1,.0011)
            if K['cap'] and kind!='low': A,B_=mesh(12,16); I=.3+(sect(tip-K['cap']*k*.82)-.3)*A; vmax=1.62; Vv=sd*B_*vmax; I=I*(1-.10*np.cos(Vv)*A)
            else: I=None
            if I is not None and sd==1: A,B_=mesh(12,30); Vv=(B_*2-1)*1.66; I=.6+(sect(tip-K['cap']*k*(.86))-.6)*A*(1+.05*np.cos(2*Vv)); slab(I,Vv,.0013,1,.0002)
        if kind=='low': A,B_=mesh(5,30); Vv=(B_*2-1)*1.66; ic=sect(tip-K['cap']*k); I=ic+(A-.5)*.55; slab(I,Vv,.0009,0,.0)
        # around the heel
        ih=len(ds); A,B_=mesh(14,24); hi_=n-1.4 if not K['shaft'] else ih+13.5; I=ih+4.2+(hi_-ih-4.2)*A; Vv=np.pi+(B_*2-1)*(.95-.45*A); slab(I,Vv,.0013,1,.0002)
        if kind in('sneaker','boot','work'):
            for sd in(1,-1): A,B_=mesh(14,10); I=it-1.+(ih+7.-it+1.)*A; v0=np.interp(A,[0,.5,1],[1.30,1.02,1.20]); v1=np.interp(A,[0,.5,1],[1.66,1.70,1.95]); slab(I,sd*(v0+(v1-v0)*B_),.0012,1,.0001)
        # laces
        nr=K['rows']; I=np.linspace(it+.8,ie-.9,nr); ve=vth(I)+np.interp(np.arange(nr)/(nr-1),[0,.2,1],[.055,.10,.12]); lr=.0011 if kind in('low','flat') else .0014; pt=lambda i0,v0,i1,v1,h=0.: [at(np.array([i0+(i1-i0)*q_]),np.array([v0+(v1-v0)*q_]),np.array([.0034+.0010*math.sin(q_*np.pi)+h]))[0][0] for q_ in np.linspace(0,1,9)]
        for j in range(nr):
            for sd in(1,-1):
                c,nn=at(I[j:j+1],sd*ve[j:j+1],np.array([.0027])); c,nn=c[0],nn[0]; a_=un(np.cross(nn,[0,0,1.] if abs(nn[2])<.9 else [1.,0,0])); b_=np.cross(nn,a_); w=np.linspace(0,2*np.pi,14,endpoint=False); P=c+(a_[None]*np.cos(w)[:,None]+b_[None]*np.sin(w)[:,None])*(.0030 if kind!='low' else .0021); s.tube(world(P),np.full(14,.0009 if kind!='low' else .0006),weights(P),4,6,closed=True)
            if j==0: P=np.array(pt(I[0],-ve[0],I[0],ve[0])); s.tube(world(P),np.full(len(P),lr),weights(P),3,7)
            else:
                for sd in(1,-1): P=np.array(pt(I[j-1],sd*ve[j-1],I[j],-sd*ve[j],.0010*(sd>0))); s.tube(world(P),np.full(len(P),lr),weights(P),3,7)
        kn,kN=at(I[-1:]-.2,np.zeros(1),np.array([.0065])); kn,kN=kn[0],kN[0]; fd=un(np.array([1.,0,0])-kN*kN[0])
        for sd in(1,-1):
            for ln,wi,cl in((.030*k,.011,1),(.046*k,.0,0)):
                u_=np.linspace(0,1,18); si=np.array([0,sd,0.]); a_=un(si*.86+fd*(.40 if cl else .95)); b_=np.cross(kN,a_); P=kn+a_*(np.sin(u_*np.pi) if cl else u_)[:,None]*ln+b_*(wi*np.sin(u_*2*np.pi)*.8*cl)[:,None]; tr=getattr(s,'tr_'+x,None) or tl.BVHTree.FromPolygons(G.reshape(-1,3).tolist(),[(q_*nv+j_,q_*nv+(j_+1)%nv,(q_+1)*nv+(j_+1)%nv,(q_+1)*nv+j_) for q_ in range(n-1) for j_ in range(nv)]); setattr(s,'tr_'+x,tr)
                for _ in range(2):
                    for z_ in range(len(P)): l_,_,_,d_=tr.find_nearest(Vector(P[z_])); nl=at_n(G,Ng,l_); P[z_]=np.array(l_)+nl*(.0052 if cl else .0044) if u_[z_]>.05 else P[z_]
                    P[1:-1]=.25*P[:-2]+.5*P[1:-1]+.25*P[2:]
                s.tube(world(P),np.full(len(P),lr),weights(P),3,7)
        s.tube(world(kn+np.array([0,1.,0])*np.linspace(-.0048,.0048,6)[:,None]),np.array([.0014,.0026,.0030,.0030,.0026,.0014]),weights(np.repeat(kn[None],6,0)),3,8)
        # the sole
        B2=G[G[...,2]<.024][:,:2]; hv=B2[ConvexHull(B2).vertices]; hv=np.r_[hv,hv[:1]]; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(hv,axis=0),axis=1))]; no=240 if K['lug'] else 132; g=np.linspace(0,l[-1],no,endpoint=False); C2=np.stack([np.interp(g,l,hv[:,c]) for c in(0,1)],1); C2=gaussian_filter1d(C2,no/90.,axis=0,mode='wrap'); inner=np.sign(C2[:,1]-np.median(C2[:,1]))<0; pi=K.get('pinch',.003); C2[:,1]+=inner*pi*np.exp(-((C2[:,0]-(a0+.40*L))/(.045*k))**2); tn=np.roll(C2,-1,0)-np.roll(C2,1,0); on=un(np.stack([tn[:,1],-tn[:,0]],1)); on*=np.sign((on*(C2-C2.mean(0))).sum()); a=C2[:,0]; bot=-(hs+drop)+(0 if heel else 1)*drop*ss(ab0,ab-.01,a)
        if heel: bot=np.where(a<ab0-.010,-(hs+drop),-hs)
        lu=K['lug']*(np.sin(np.arange(no)*2*np.pi/no*round(l[-1]/.0165))>0) if K['lug'] else 0*a; le=K['ledge']; wl=K['wall']*ks; rings=[(-.004,wl+.0012,1),(le*.35,wl+.0010,1),(le-.0009,wl+.0002,1),(le,wl-.0012,1),(le+(.0006 if kind!='low' else 0),None,.5),(le-.0002,'b',0),(le-.0016,'c',0),(-.016,'c',0)]; S=[]; sl=[]
        for off,z,w in rings: z_=np.full(no,z) if isinstance(z,float) else (wl-.0012+bot)*.5 if z is None else bot+lu+(.0014 if z=='b' else 0); S.append(np.c_[C2+on*(off-(.0012*(lu>0) if z in('b','c') else 0))[:,None] if np.ndim(off-(.0012*(lu>0) if z in('b','c') else 0)) else C2+on*off,z_])
        S=np.array(S); s.grid(world(S[:5]),weights(S[:5]),5 if welt else 2,True,flip=world(np.array([C2[:,0].mean(),C2[:,1].mean(),-.01]))); s.grid(world(S[4:]),weights(S[4:]),2,True,flip=world(np.array([C2[:,0].mean(),C2[:,1].mean(),.0]))); c=np.r_[S[-1].mean(0)[None]]; c0=np.array([[a_,np.interp(a_,[a0,ab,tip],[0,(we[0]+we[1])/2,cb1]),0.] for a_ in S[-1][:,0]]); c0[:,2]=S[-1][:,2]; Q=np.stack([S[-1],c0]); s.grid(world(Q),weights(Q),2,True)
        if kind in('low','work'): P=np.c_[C2+on*(le-.0017),np.full(no,wl+.0010)]; q_=np.nonzero(P[:,0]>ab0-.01)[0]; q_=np.roll(q_,-int(np.nonzero(np.diff(q_)>1)[0][0])-1) if (np.diff(q_)>1).any() else q_; P=P[q_]; dd=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; g=np.arange(0,dd[-1],.0052); s0=np.stack([np.interp(g,dd,P[:,c]) for c in range(3)],1); s1=np.stack([np.interp(g+.0036,dd,P[:,c]) for c in range(3)],1); [s.tube(world(np.stack([u0,(u0+u1)/2+[0,0,.0004],u1])),np.full(3,.00052),weights(np.stack([u0]*3)),6,5) for u0,u1 in zip(s0,s1)]
        low=min(low,float(world(S)[...,2].min()-o[2])); sh=world(G); shells.append((sh,t_*1.25)); SV.append(sh.reshape(-1,3)); SF+=[[ns+q_*nv+j_,ns+q_*nv+(j_+1)%nv,ns+(q_+1)*nv+(j_+1)%nv,ns+(q_+1)*nv+j_] for q_ in range(n-1) for j_ in range(nv)]; SE.append(sh[-1]); f=np.array(SF[-(n-1)*nv:])-ns; q=sh.reshape(-1,3); z=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,3]]-q[f[:,0]]);
        if (z*(q[f].mean(1)-mid)).sum()<0: SF[-(n-1)*nv:]=[w[::-1] for w in SF[-(n-1)*nv:]]
        ns+=n*nv; print(f'   shoe {x}: foot {L*1000:.0f} mm, shoe {(tip-a0+m)*1000:.0f} mm, {n} sections, edge {sh[-1][:,2].min()-o[2]:.3f} to {sh[-1][:,2].max()-o[2]:.3f}')
    into_shoes(env,shells); env['p'].low=float(F.A[:,2].min()+low); r=rough or dict(leather=.46,suede=.92,canvas=.88,mesh=.9)[stuff]; w=env['who']; soft=stuff in('suede','canvas','mesh'); lk=dict(rough=r,grain=None if soft else 1500.,bump=.32 if soft else .10,scale=900. if soft else 420.,wear=wear,stitch=stitch,crease=1. if not soft else .5,dirt=dirt,lines=(.0024,.0050) if kind in('boot','work') else (.0024,),weave=700. if stuff in('canvas','mesh') else None)
    mats=[flatmat('shoe_'+w,col,**lk),flatmat('shoe2_'+w,second,**lk),flatmat('sole_'+w,sole,.80,250.,.16,dirt=min(1.,dirt*1.6)),flatmat('lace_'+w,lace,.85,600.,.1,weave=650.),plain('eyelet_'+w,metal,.34,metal=1.),flatmat('welt_'+w,welt or sole,.70,300.,.12,dirt=dirt),flatmat('thread_'+w,stitch,.8)]
    o=s.build(f'{w}_shoes',mats,env['C'],env['bind'],names,env['slot']); o['bound']=1; o['fine']=1; return o,dict(V=np.concatenate(SV),F=SF,off=.0030,edge=np.concatenate(SE),name='shoes')
def at_n(G,N,l): j=np.linalg.norm(G.reshape(-1,3)-np.array(l),axis=1).argmin(); return N.reshape(-1,3)[j]
def round_foot(q,c,an):
    """how far the skin is from c in every direction an: follows hollows too (a tube spanned over them would stand out over the edge of the shoe). A first guess from the points alone: along the flank of a long foot it is too wide"""
    d=q-c; a=np.arctan2(d[:,1],d[:,0]); r=np.hypot(d[:,0],d[:,1]); th=np.arctan2(an[:,1],an[:,0]); w=np.abs((a[None]-th[:,None]+np.pi)%(2*np.pi)-np.pi)<.085; o=np.where(w,r[None],-1.).max(1); k=o>0; x=np.unwrap(th); s=np.argsort(x); x,o,k=x[s],o[s],k[s]; o=np.interp(x,np.r_[x[k]-2*np.pi,x[k],x[k]+2*np.pi],np.tile(o[k],3)); o=gaussian_filter1d(o,1.3,mode='wrap'); z=np.empty_like(o); z[s]=o; return np.minimum(z,hull(q,c,an))
def into_shoes(env,shells):
    """a sock goes into the shoe: what lies below the edge stays inside the lining, above it the sock comes out in a soft line. shells: per foot (sections of the outer side (n, columns, 3), from the tip to the edge; thickness of the padded edge)"""
    for g,o in zip(env['sheets'],env['p'].gm):
        if g.get('name')!='socks': continue
        r,c=g['rows']; v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3).astype(float); most=0.
        for k,(S,dep) in enumerate(shells):
            n,m=S.shape[:2]; f=[[i*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m,(i+1)*m+j] for i in range(n-1) for j in range(m)]; q=S.reshape(-1,3); z=np.array(f); w=np.cross(q[z[:,1]]-q[z[:,0]],q[z[:,3]]-q[z[:,0]]); f=[a[::-1] for a in f] if (w*(q[z].mean(1)-S[n//2].mean(0))).sum()<0 else f; tr=tl.BVHTree.FromPolygons(q.tolist(),f); ed=S[-1]; ax=un(S[-1]-S[-4]); te=cKDTree(ed); G=v[k*r*c:(k+1)*r*c].reshape(r,c,3); mv=np.zeros((r,c,3))
            for a in range(r):
                for b in range(c):
                    p=G[a,b]; d,j=te.query(p); up=float((p-ed[j])@ax[j])
                    if up>.0005: continue
                    l,nn,_,_=tr.find_nearest(Vector(p),.035)
                    if l is None: continue
                    nn=np.array(nn); need=float((p-np.array(l))@nn)+dep*float(np.interp(-up,[0,.03,.045],[1.,1.,.35]))+.0012
                    if need>0: mv[a,b]=-nn*min(need,.02)
            for a in range(1,r):                                                             # above the edge it comes back to the leg little by little
                lo=mv[a-1]*.80; w=np.linalg.norm(lo,axis=1)>np.linalg.norm(mv[a],axis=1); mv[a][w]=lo[w]
            for _ in range(2): mv=.5*mv+.25*(np.roll(mv,1,1)+np.roll(mv,-1,1))
            most=max(most,float(np.linalg.norm(mv,axis=2).max())); v[k*r*c:(k+1)*r*c]=(G+mv).reshape(-1,3)
        o.data.vertices.foreach_set('co',v.astype(np.float32).ravel()); o.data.update(); g['V']=np.concatenate([v[k*r*c:(k*r+r-2)*c] for k in range(len(shells))]); g['edge']=np.concatenate([v[(k*r+r-3)*c:(k*r+r-2)*c] for k in range(len(shells))]); print(f'   the socks go into the shoes, by at most {most*1000:.1f} mm')
def socks(env,col=(.62,.61,.58),high=.12,stuff='jersey',**kw):
    """knitted socks from the shoe up the leg (seen with shorts). high: height of the edge above the ground of the bare foot"""
    F=env['F']; s=Bits(.0016); names=F.names; SV=[];SF=[];SE=[]; nv=64; k=0; an2=(lambda t:np.stack([np.cos(t),np.sin(t)],1))(np.arange(nv)*2*np.pi/nv)
    for x in 'LR':
        own=[q for q,n in enumerate(names) if n.endswith('.'+x) and n.startswith(('foot','toe','lowerleg'))]; m=F.W[:,own].sum(1)>.5; V=F.P[m]; z0=V[:,2].min(); ft=V[V[:,2]<z0+.045]; kf=float(np.clip((ft[:,1].max()-ft[:,1].min())/.262,.6,1.15)); zz=np.arange(.045*kf,high+.001,.0055); G=[]; tr=tl.BVHTree.FromPolygons(F.P.tolist(),[f for f in env['p'].faces if all(m[i] for i in f)]); Rr=[]; Cc=[]          # kf: length of the foot, 1 = grown up
        for z in zz: q=V[band(np.abs(V[:,2]-z0-z),True,.007,24)]; q=q[q[:,1]>q[:,1].max()-np.interp(z/kf,[.04,.09],[.115,.16])*kf][:,:2]; c=(q.min(0)+q.max(0))/2; g_=round_foot(q,c,an2); h_=[tr.ray_cast(Vector((*(c+an2[i]*(g_[i]+.02)),z0+z)),Vector((*(-an2[i]),0.)),.09) for i in range(nv)]; Rr.append([g_[i]+.02-h_[i][3] if h_[i][0] is not None else g_[i] for i in range(nv)]); Cc.append(c)
        Rr=np.array(Rr); Cc=gaussian_filter1d(np.array(Cc),1.,axis=0,mode='nearest')*0+np.array(Cc); so=gaussian_filter1d(gaussian_filter1d(Rr,1.3,axis=1,mode='wrap'),.9,axis=0,mode='nearest'); Rr=np.maximum(so,Rr-.0004)+.0017+.0008*(zz>high-.018)[:,None]+.0004*np.sin(zz*700)[:,None]*(zz<.10)[:,None]; G=[np.c_[Cc[a]+an2*Rr[a][:,None],np.full(nv,z0+z)] for a,z in enumerate(zz)]
        G=np.array(G); G[...,:2]=gaussian_filter1d(G[...,:2],.7,axis=0,mode='nearest'); e=G[-1]; ce=e.mean(0); t=.0020; R=np.r_[G,[e+[0,0,.0010]-(e-ce)*[1,1,0]*.018,e-(e-ce)*[1,1,0]*.045-[0,0,.004]]]; d,j=cKDTree(V).query(R.reshape(-1,3),k=4); W=F.W[m][j].mean(1); W/=W.sum(1,keepdims=True); top=high+z0; hm=np.repeat(np.r_[high-zz,0,-.005],nv); s.grid(R,W,0,True,{'hem':np.maximum(hm,0),'inside':np.repeat(np.r_[0*zz,.3,1],nv)},flip=G[len(G)//2].mean(0)); SV.append(G.reshape(-1,3)); n=len(G); f=[[k+a*nv+b,k+a*nv+(b+1)%nv,k+(a+1)*nv+(b+1)%nv,k+(a+1)*nv+b] for a in range(n-1) for b in range(nv)]; q=np.concatenate(SV); z=np.array(f); w=np.cross(q[z[:,1]]-q[z[:,0]],q[z[:,3]]-q[z[:,0]]); f=[w_[::-1] for w_ in f] if (w*(q[z].mean(1)-G[n//2].mean(0))).sum()<0 else f; SF+=f; SE.append(G[-1]); k+=n*nv
    m=tl.fabric_mat(f"socks_{env['who']}",'knit',col,.1,rib=.0,lines=(),seams=(),crease=.2); o=s.build(f"{env['who']}_socks",[m],env['C'],env['bind'],names,env['slot']); o['bound']=1; return o,dict(V=np.concatenate(SV),F=SF,off=.0022,edge=np.concatenate(SE),name='socks',rows=(n+2,nv))
# ------------------------------------------------------------------ strips that lie on everything that is worn: braces, straps, ties, apron strings
def pull(P,trees,off=.0016,rounds=260,n=90,closed=False,sag=0.,keep=None,reach=.05,tight=0.):
    """a thread through the points P that is pulled tight over the layers below. Gives points and the direction away from the body"""
    P=np.array(P,float); Q=np.r_[P,P[:1]] if closed else P; u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; f=lambda A,u,n:np.stack([np.interp(np.linspace(0,u[-1],n,endpoint=not closed),u,A[:,i]) for i in range(3)],1); X=f(Q,u,n); N=np.zeros_like(X); fix=np.zeros(n,bool)
    if not closed: fix[[0,-1]]=True
    if keep is not None: fix[[int(round(u[i]/u[-1]*(n-1))) for i in keep]]=True
    for r in range(rounds):
        M=.5*X+.25*(np.roll(X,1,0)+np.roll(X,-1,0)); M[:,2]-=sag; M[:,:2]-=tight*(M[:,:2]-M[:,:2].mean(0))*(r<rounds-25); X=np.where(fix[:,None],X,M)
        if r%5 and r<rounds-6: continue
        N*=.6
        for i in range(n):
            for t in trees:
                l,m,_,d=t.find_nearest(Vector(X[i]),reach)
                if l is None: continue
                w=Vector(X[i])-l; h=w.dot(m)
                if (w-m*h).length<.007:
                    if h<off: X[i]+=np.array(m)*(off-h)
                    if h<.02: N[i]+=np.array(m)*.4
    b=np.linalg.norm(N,axis=1)<.05; N[b]=N[~b][cKDTree(X[~b]).query(X[b])[1]] if b.any() and not b.all() else N[b]
    for _ in range(12): N=un(.5*N+.25*(np.roll(N,1,0)+np.roll(N,-1,0))) if closed else un(np.concatenate([N[:1],.25*N[:-2]+.5*N[1:-1]+.25*N[2:],N[-1:]]))
    return X,N
def trunk(F,V):
    """points of the clothes without the sleeves"""
    return V[F.wa[cKDTree(F.P).query(V)[1]]<.25]
def over(env): return [t for t,_ in env['layers']]
def atop(env):
    """the clothes below with their pockets, strips and buttons"""
    return over(env)[:1]+[BVHTree.FromPolygons(q['full'][0].tolist(),q['full'][1]) if q.get('full') else BVHTree.FromPolygons(q['V'].tolist(),q['F']) for q in env['sheets']]
def near_w(env,X,ban=('upperarm','lowerarm','wrist','finger','metacarpal','breast')):
    F=env['F']; d,j=cKDTree(F.P).query(X,k=8); g=1/np.maximum(d,.004)**2; g/=g.sum(1,keepdims=True); W=(F.W[j]*g[...,None]).sum(1); W[:,[i for i,q in enumerate(F.names) if q.startswith(tuple(ban))]]=0; z=W.sum(1)<.05
    if z.any(): W[z,F.names.index('spine03')]=1
    return W/W.sum(1,keepdims=True)
def strip(env,s,P,w,t=.0014,mat=0,off=.0014,W=None,nc=7,trees=None,**kw):
    """a woven strip of the breadth w (one number or one per point of P) along the points P"""
    trees=trees or over(env); X,N=pull(P,trees,off,**kw); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X,axis=0),axis=1))]; T=un(np.gradient(X,axis=0)); N=un(N-T*(N*T).sum(1,keepdims=True)); b=np.cross(T,N); w=np.interp(u/u[-1],np.linspace(0,1,len(w)),w) if np.ndim(w) else np.full(len(X),w); ac=np.r_[-1,-.94,np.linspace(-.7,.7,max(3,nc-4)),.94,1]; G=X[None]+b[None]*(ac[:,None,None]*w[None,:,None]/2);
    for q in G.reshape(-1,3):
        for tr in trees:
            l,m,_,d=tr.find_nearest(Vector(q),.02)
            if l is not None: v=Vector(q)-l; h=v.dot(m); q+=np.array(m)*(off-h) if h<off and (v-m*h).length<.004 else 0
    for _ in range(3): G[1:-1,1:-1]=.5*G[1:-1,1:-1]+.125*(G[:-2,1:-1]+G[2:,1:-1]+G[1:-1,:-2]+G[1:-1,2:]); G[[0,-1],1:-1]=.5*G[[0,-1],1:-1]+.25*(G[[0,-1],:-2]+G[[0,-1],2:])          # a woven band has even edges: no notch where it leaves a pocket
    G+=N[None]*t; Wt=near_w(env,X) if W is None else W; de=np.minimum((1-np.abs(ac))[:,None]*w[None]/2,np.minimum(u,u[-1]-u)[None]); s.slab(G,ac[:,None]*w[None]/2,np.repeat(u[None],len(ac),0),np.repeat(Wt[None],len(ac),0),t,mat,de,up=np.repeat(N[None],len(ac),0)); return X,N,b
def plate(s,c,n,up,w,h,t,mat,W,r=.0015):
    """a small stiff plate or buckle: middle c, looking along n"""
    n=un(np.array(n,float)); up=un(up-n*(up@n)); b=np.cross(up,n); th=np.linspace(0,2*np.pi,28,endpoint=False); p=8.; x=np.sign(np.cos(th))*np.abs(np.cos(th))**(2/p)*w/2; y=np.sign(np.sin(th))*np.abs(np.sin(th))**(2/p)*h/2; ring=lambda k,z:c+b[None]*(x*k)[:,None]+up[None]*(y*k)[:,None]+n*z; G=np.array([ring(1,0),ring(1,t*.75),ring(.97,t),ring(.6,t),ring(.02,t)]); s.grid(G,np.repeat(np.atleast_2d(W)[:1],G.shape[0]*G.shape[1],0),mat,True,flip=c-n*.02)
def braces(env,col=(.115,.020,.016),edge=None,width=.030,metal=(.45,.44,.42),leather_=(.045,.025,.014)):
    """braces: two strips from the front of the trousers over the shoulders, crossing behind, with clips"""
    F=env['F']; s=Bits(.0016); tr_=atop(env); X_=F.chest/(2*np.pi); zt=F.zh+.085; y=lambda th,z:(lambda r:[math.sin(th)*r,F.mid(z)-math.cos(th)*r,z])(float(F.belt(np.array([th]),np.array([z]))[0])+.03);
    for sd in(1,-1):
        P=[y(sd*.62,zt),y(sd*.60,(zt+F.zs)/2),[sd*.098,F.mid(F.zs)-.10,F.zs-.03],[sd*.092,F.mid(F.zs)-.01,F.zs+.10],[sd*.080,F.mid(F.zs)+.10,F.zs],y(sd*(np.pi-.18),F.zs-.18),y(-sd*(np.pi-.30),F.zw+.05),y(-sd*(np.pi-.42),zt+.015)]; X,N,b=strip(env,s,P,width,.0016,0,.0028 if sd>0 else .0046,n=120,rounds=300,trees=tr_); W=near_w(env,X)
        for i,h in((0,1),(len(X)-1,1)): c=X[i]+N[i]*.0022; up=np.array([0,0,1.]); plate(s,c+up*.010,N[i],up,.024,.036,.0022,1,W[i]); plate(s,c-up*.006,N[i],up,.016,.012,.0040,2,W[i])
        j=int(len(X)*.20); up=un(X[j+1]-X[j-1]); plate(s,X[j]+N[j]*.0018,N[j],up,width+.006,.020,.0022,2,W[j])
    w=env['who']; m=tl.fabric_mat('braces_'+w,'twill',col,.2,lines=(('patch',.0030),),seams=(),crease=.1,stitch=edge); o=s.build(w+'_braces',[m,flatmat('braces_leather_'+w,leather_,.5,grain=1500.),plain('braces_metal_'+w,metal,.32,metal=1.)],env['C'],env['bind'],F.names,env['slot']); o['bound']=1; return o,None
def tie(env,col=(.018,.024,.060),stripe=None,length=.50,width=.078):
    """a tie: knot below the collar, blade down to the belt"""
    F=env['F']; s=Bits(.0018); z0=F.zs+.022; ry=lambda z,x=0.:min([h[0].y for h in(tr.ray_cast(Vector((x,-1.,z)),Vector((0,1.,0)),2.) for tr in over(env)) if h[0] is not None and h[0].y<F.mid(z)]+[F.mid(z)-.06]); P=[[0,ry(z)-.012,z] for z in np.linspace(z0-.006,z0-length,9)]; X,N,b=strip(env,s,P,np.r_[.030,.036,.042,.050,.058,.066,.074,width,width*.98,.004],.0022,0,.0040,n=70,rounds=60); i=0; c=np.array([0,ry(z0)-.010,z0]); th=np.linspace(0,2*np.pi,28,endpoint=False); G=[]
    for q,(w,d) in zip(np.linspace(-1,1,9),((.018,.008),(.026,.013),(.029,.0155),(.032,.0165),(.034,.017),(.036,.0165),(.037,.015),(.036,.011),(.030,.006))): G.append(np.stack([c[0]+np.cos(th)*w/2,c[1]+np.sin(th)*d/2+.002,np.full(28,c[2]+q*.0155)+.0015*np.cos(th*2)],1))
    G=np.array(G); s.grid(G,near_w(env,G.reshape(-1,3)),0,True,flip=c); w=env['who']; m=tl.fabric_mat('tie_'+w,'suiting',col,.05,lines=(),seams=(),crease=.25,rough=.48,pattern=[(.022,0,.18,stripe)] if stripe else None); o=s.build(w+'_tie',[m],env['C'],env['bind'],F.names,env['slot']); o['bound']=1; return o,dict(V=s.P[0]['V'],F=[[int(i) for i in f] for f in s.P[0]['F']],off=.0030,edge=None,name='strip')
def apron(env,col=(.42,.40,.35),bib=True,stuff='linen',strings=None,long=.62,wash=.3):
    """an apron of heavy linen: skirt around the front, bib, band around the neck, strings around the waist tied behind. long: how far the skirt reaches below the hip joint"""
    F=env['F']; s=Bits(.0012); trs=over(env); sh=trunk(F,np.concatenate([g['V'] for g in env['sheets'] if g['name']!='shoes'])); zt=F.zw+.010; zb=F.zh-long; nz,nt=46,61; Z=np.linspace(zt,zb,nz); th=np.linspace(-1.75,1.75,nt); D=np.stack([np.sin(th),-np.cos(th)],1); Rr=[]; yc=[]
    for z in Z:
        q=sh[np.abs(sh[:,2]-z)<.014][:,:2]; c=np.array([0,F.mid(max(z,F.zc))]); q=q[np.abs(q[:,0])<.30]; Rr.append(np.minimum(hull(q,c,D),.40)); yc.append(c[1])
    Rr=np.array(Rr); R0=gaussian_filter1d(Rr,1.5,axis=1,mode='nearest')+.0032; Rr=np.maximum.accumulate(Rr*1.0,0)*.55+Rr*.45; Rr=gaussian_filter(Rr,(2.,1.5),mode='nearest')+.0065; dz=(zt-Z)[:,None]; g=np.random.default_rng(3); fold=sum(a*np.sin(th*k+p+dz*q) for a,k,p,q in((.5,5.2,.7,1.),(.35,8.1,2.1,-1.6),(.3,12.7,4.,2.))); Rr+=(.0135*ss(.03,.45,dz)*(fold+.75))+.012*ss(.10,.60,dz)*ss(.9,1.75,np.abs(th)); tight=ss(.13,.035,dz); Rr=Rr*(1-tight)+np.minimum(Rr,R0)*tight      # the string pulls the upper edge onto what is worn below; without this it stood off like a hoop
    G=np.stack([D[:,0]*Rr,np.array(yc)[:,None]+D[:,1]*Rr,np.repeat(Z[:,None],nt,1)],-1); G[...,2]+=.010*np.cos(th*1.2)*ss(.3,.6,dz)*-1; U=th*float(np.median(Rr)); f=lambda a:a
    def lay(G,off):
        for q,off in zip(G.reshape(-1,3),np.broadcast_to(off,G.shape[:-1]).reshape(-1)):
            for t in trs:
                l,m,_,d=t.find_nearest(Vector(q),.03)
                if l is not None: v=Vector(q)-l; h=v.dot(m); q+=np.array(m)*(off-h) if h<off and (v-m*h).length<.005 else 0
        return G
    G=lay(G,.0075-.0045*tight); W=near_w(env,G.reshape(-1,3)).reshape(nz,nt,-1); W=gaussian_filter1d(gaussian_filter1d(W,2.5,axis=0,mode='nearest'),4.,axis=1,mode='nearest'); a_=ss(F.zc+.08,F.zc-.05,G[...,2]); sl=.5+.5*np.clip(G[...,0]/.098,-1,1)
    for i_,m_ in enumerate(F.names):                                                        # below the crotch the cloth hangs from one leg to the other: what is in the middle follows both the same, so nothing tears between the knees of somebody who sits or walks
        if m_.startswith(('upperleg','lowerleg','foot','toe')) and m_.endswith('.L'): j_=F.names.index(m_[:-1]+'R'); t_=W[...,i_]+W[...,j_]; W[...,i_]=W[...,i_]*(1-a_)+t_*sl*a_; W[...,j_]=W[...,j_]*(1-a_)+t_*(1-sl)*a_
    de=np.minimum(np.minimum(np.repeat(U[None]-U[0],nz,0),U[-1]-U[None]),np.minimum(Z[:,None]-zb,zt-Z[:,None]+0)*np.ones((1,nt))); wn=G-np.stack([0*Rr,np.repeat(np.array(yc)[:,None],nt,1),G[...,2]],-1); s.slab(G,np.repeat(U[None],nz,0),np.repeat(Z[:,None],nt,1),W,.0012,0,de,up=wn); wb=.030
    if bib:
        zz=np.linspace(F.zs-.105,zt-.004,26); hw=np.interp(zz,[zt,F.zs-.105],[.165,.112]); a=np.linspace(-1,1,25); B_=np.empty((26,25,3))
        for i,z in enumerate(zz):
            q=sh[np.abs(sh[:,2]-z)<.012][:,:2]; c=np.array([0,F.mid(z)]); q=q[np.abs(q[:,0])<F.xs]; x=a*hw[i]; t=np.arctan2(x,.13); r=hull(q,c,np.stack([np.sin(t),-np.cos(t)],1)); B_[i]=np.stack([np.sin(t)*(r+.005),c[1]-np.cos(t)*(r+.005),np.full(25,z)],1)
        B_=gaussian_filter(B_,(1.5,1.,0),mode='nearest'); B_=lay(B_,.0095-.0047*ss(zt+.055,zt+.012,zz)[:,None]); de=np.minimum(np.repeat(((1-np.abs(a))*hw[:,None]),1,0),np.minimum(zz[0]-zz,zz*0+.3)[:,None]*np.ones((1,25))); s.slab(B_,a[None]*hw[:,None],np.repeat(zz[:,None],25,1),near_w(env,B_.reshape(-1,3)).reshape(26,25,-1),.0012,0,de,up=B_-np.array([0,F.yc.mean(),0])*[0,1,0]-np.stack([0*B_[...,0],0*B_[...,0],B_[...,2]],-1)); p0,p1=B_[0,1],B_[0,-2]; yb=F.mid(F.zs)
        if tl.necks(env):                                                                    # with a collar the band around the neck runs under it: only what can be seen is made, it ends below the turned down part
            for q_ in(p0,p1): sd=np.sign(q_[0]); strip(env,s,[q_,[q_[0]*.93,q_[1]+.012,F.zs+.010],[sd*(abs(float(q_[0]))*.35+.052),yb-.055,F.zs+.060],[sd*.084,yb-.020,F.zs+.084]],.022,.0011,0,.0009,n=44,rounds=60,keep=(1,2))
        else: P=[p0,[p0[0]*.92,p0[1]+.02,F.zs+.03],[-.066,yb-.01,F.zs+.12],[-.045,yb+.075,F.zs+.10],[0,yb+.10,F.zs+.085],[.045,yb+.075,F.zs+.10],[.066,yb-.01,F.zs+.12],[p1[0]*.92,p1[1]+.02,F.zs+.03],p1]; strip(env,s,P,.022,.0014,0,.0020,n=110,rounds=220)
    q=[[math.sin(t)*(float(F.belt(np.array([t]),np.array([zt]))[0])+.05),F.mid(zt)-math.cos(t)*(float(F.belt(np.array([t]),np.array([zt]))[0])+.05),zt-.010] for t in np.linspace(-np.pi,np.pi,20,endpoint=False)]; X,N=pull(q,trs,.0066,rounds=120,n=140,closed=True,tight=.006); X[:,2]=gaussian_filter1d(X[:,2],6,mode='wrap')*.2+.8*(zt-.012); Y=np.r_[X,X[:1]];
    env2=env; T=un(np.roll(X,-1,0)-np.roll(X,1,0)); b=np.array([0,0,1.]); ac=np.array([-1,-.92,-.5,0,.5,.92,1.]); G=X[None]+N[None]*.0012+b*(ac*.011)[:,None,None]; G=np.concatenate([G,G[:,:1]],1); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(G[3],axis=0),axis=1))]; W=near_w(env,G[3]); s.slab(G,np.repeat((ac*.011)[:,None],len(u),1),np.repeat(u[None],7,0),np.repeat(W[None],7,0),.0016,0,np.repeat(((1-np.abs(ac))*.011)[:,None],len(u),1),up=np.repeat(np.r_[N,N[:1]][None],7,0)); i=X[:,1].argmax(); k=X[i]+N[i]*.004; g_=np.random.default_rng(5)
    for sd in(1,-1):
        for loop,ln in((1,.055),(0,.20)):
            t=np.linspace(0,1,14)[:,None]; e=np.array([sd,0,0.]); P=k+(e*np.sin(t*np.pi)*ln*.9+np.array([0,0,-.030])*np.sin(t*np.pi)**2+np.array([0,.0,.014])*np.sin(t*2*np.pi) if loop else e*t*.045*(1+.2*sd)+np.array([0,.010,-ln*(1+.12*sd)])*t); P=P+N[i]*.004; w1=near_w(env,k[None])[0]; T=un(np.gradient(P,axis=0)); n_=np.repeat(N[i][None],14,0); b_=un(np.cross(T,n_)); ac=np.array([-1,-.8,0,.8,1.]); G=P[None]+b_[None]*(ac*.009)[:,None,None]; u=np.linspace(0,ln*(2 if loop else 1),14); s.slab(G,np.repeat((ac*.009)[:,None],14,1),np.repeat(u[None],5,0),np.repeat(np.repeat(w1[None],14,0)[None],5,0),.0013,0,up=np.repeat(n_[None],5,0))
    plate(s,k+N[i]*.001,N[i],np.array([0,0,1.]),.020,.018,.009,0,near_w(env,k[None])[0]); w=env['who']; m=tl.fabric_mat('apron_'+w,stuff,col,wash,lines=(('patch',.0032),('patch',.018)),seams=(),crease=1.1); o=s.build(w+'_apron',[m],env['C'],env['bind'],F.names,env['slot']); o['bound']=1; return o,None
# ------------------------------------------------------------------ hats
def skull(p,clear=.010,tilt=.17,up=.034):
    """the rim of a hat on this head: middle, axes (right, ahead, up as rows), and how far the head with its hair reaches in every direction"""
    F=p.F; m=(p.eye['L']+p.eye['R'])/2; w=F.W[:,[i for i,n in enumerate(F.names) if n in('head','neck03') or n.startswith(('head','special','oculi','orbic','levator','temporalis','eye'))]].sum(1)>.4; V=F.P[w&(F.P[:,2]>m[2]-.02)]; up_=np.array([0,-math.sin(-tilt),math.cos(tilt)]); up_=un(np.array([0,math.sin(tilt)*-1*-1,math.cos(tilt)])); ah=un(np.array([0,-1.,0])-up_*(-up_[1])); ri=np.cross(ah,up_); fr=V[V[:,1].argmin()]; f=V[(np.abs(V[:,0])<.02)&(np.abs(V[:,2]-m[2]-up)<.008)]; f0=f[f[:,1].argmin()]; R=np.stack([ri,ah,up_]); Q=(V-f0)@R.T; k=Q[:,2]>-.006; yb=Q[k][:,1].min(); o=f0+ah*(yb/2); Q=(V-o)@R.T; return o,R,Q,clear
def crown(Q,th,z,clear):
    """radius of the head around the axis of the hat at the height z"""
    q=Q[np.abs(Q[:,2]-z)<.012][:,:2]; return hull(q,np.zeros(2),np.stack([np.sin(th),np.cos(th)],1))+clear if len(q)>8 else np.zeros(len(th))+.03
def baseball(p,s,o,R,Q,cl,w1,W,visor_mat=0,L=.070):
    """a cap of six panels as it is sold everywhere: the front stands up, the back is round with an opening and a strap, the rim runs in an arch over the forehead and goes over the ears, the peak grows out of it and is bent like a part of a pipe.
    o, R: middle and axes of the hat (right, ahead, up), Q: the points of the head in them, cl: air between head and rim. Gives height, radius of the rim at 96 angles, and the outline for press()"""
    import gp_hair; F=p.F; world=lambda G:np.asarray(G)@R+o; E=np.zeros(len(F.P),bool); m=min(len(E),13380); ew=np.maximum(gp_hair.target('ears/l-ear-wing-incr'),gp_hair.target('ears/r-ear-wing-incr'))[:m]; E[:m]=ew>.05
    me=(p.eye['L']+p.eye['R'])/2; near_=np.linalg.norm(F.P-me,axis=1)<.24; flap=np.zeros(len(F.P),bool); flap[:m]=ew>.45; ear=(F.P[flap&near_]-o)@R.T; X=(F.P[~E&near_]-o)@R.T; X=X[(X[:,2]>-.02)&(X[:,1]>-.16)&(X[:,1]<.16)]; hz=X[:,2].max(); H=hz+.017
    da=.40; th=np.unique(np.round(np.r_[np.linspace(0,2*np.pi,120,endpoint=False),[np.pi+q*(da+e) for q in(1,-1) for e in(-.09,-.055,-.03,-.012,-.003,0,.006,.02,.05)]],6)); n=len(th); di=np.stack([np.sin(th),np.cos(th)],1); wr=lambda t:(t+np.pi)%(2*np.pi)-np.pi; t_=wr(th)
    sm=lambda x,w: gaussian_filter1d(np.interp(np.linspace(0,2*np.pi,360,endpoint=False),np.r_[th,2*np.pi],np.r_[x,x[0]]),w*2.5,mode='wrap'); back=lambda y: np.interp(th,np.linspace(0,2*np.pi,361),np.r_[y,y[0]]); hu=lambda z:(lambda q: hull(q,np.zeros(2),di) if len(q)>8 else np.zeros(n))(X[np.abs(X[:,2]-z)<.012][:,:2])
    R0=back(sm(np.maximum(hu(0.),hu(.016)),3.))+cl; T_=1.10; wx=math.sin(T_)*float(np.interp(T_,th,R0)); A=.015; x_=di[:,0]*R0; zr=np.where(np.abs(t_)<T_,A*(1-(x_/wx)**2),0.); zr=back(sm(zr,1.2)); arch=np.where(np.abs(np.abs(t_)-np.pi)<da,.043*np.sqrt(np.maximum(1-((np.pi-np.abs(t_))/da)**2,0)),0.)
    if len(ear):                                                                             # the rim goes over the ears, it does not cut through them
        te=np.arctan2(ear[:,0],ear[:,1]); re=np.hypot(ear[:,0],ear[:,1]); out=re>np.interp(te%(2*np.pi),np.r_[th,2*np.pi],np.r_[R0,R0[0]])-.004
        if out.any(): top_=np.zeros(n); d=np.abs(wr(th[:,None]-te[out][None])); top_=np.where(d<.10,np.clip(ear[out][:,2]+.004,0,.024)[None],0).max(1); zr=np.maximum(zr,back(sm(top_,4.))*1.25*(np.abs(t_)>.9)*(np.abs(t_)<2.6))
    low=np.maximum(zr,arch); c_=.5+.5*np.cos(t_); p_=2.15+1.35*c_**1.5; q_=2.1+.45*c_
    e0=np.arcsin(np.clip(low/H,0,.9)); G=[]; rows=30
    for a in np.r_[0,np.linspace(.012,1,rows)]:
        e=e0+(np.pi/2-e0)*a**1.02; u=np.clip(np.sin(e),0,1); G.append(np.c_[R0*np.maximum(1-u**p_,0)**(1/q_)*(1+.010*np.abs(np.sin(3*t_))*np.cos(e)*np.sin(2*e)),H*u])
    G=np.array(G); zs_=np.arange(0,hz-.010,.008); N_=np.array([back(sm(hu(z),2.)) for z in zs_])+.0035; N_[N_<.02]=0; need=np.stack([np.interp(G[:,j,1],zs_,N_[:,j],right=0.) for j in range(n)],1); r_=np.maximum(G[...,0],need)          # wide enough for the head everywhere, and smooth
    for _ in range(14): q=np.pad(r_,((1,1),(3,3)),mode='edge'); q[:,:3],q[:,-3:]=q[:,-6:-3],q[:,3:6]; q=(q[:-2,3:-3]+q[2:,3:-3]+q[1:-1,2:-4]+q[1:-1,4:-2]+2*q[1:-1,3:-3])/6; q[0]=r_[0]; q[-3:]=r_[-3:]; r_=np.maximum(q,need)
    G=np.concatenate([di[None]*np.maximum(r_,.0004)[...,None],G[...,1:]],2)
    rad=lambda z:np.array([np.interp(q,G[:,j,2],r_[:,j]) for j,q in enumerate(np.broadcast_to(z,n))]); seam=np.abs(((th[None]+np.pi/6)%(np.pi/3))-np.pi/6)*np.linalg.norm(G[...,:2],axis=2); hem=np.r_[np.zeros((1,n)),np.cumsum(np.linalg.norm(np.diff(G,axis=0),axis=2),0)]
    s.grid(world(G),W(G),0,True,{'side':seam.ravel(),'hem':hem.ravel()},flip=o+R[2]*.02); rimp=G[0].copy(); s.tube(world(rimp),np.full(n,.0011),np.repeat(w1,n,0),0,8,closed=True)
    # inside: a band against the head, seen from below and through the opening
    b_=(np.abs(np.abs(t_)-np.pi)>da+.01); k=np.nonzero(b_)[0]; k=np.r_[k[t_[k]<0][np.argsort(t_[k[t_[k]<0]])],k[t_[k]>=0][np.argsort(t_[k[t_[k]>=0]])]]; bz=np.linspace(.0008,.024,4); B=np.array([np.c_[di[k]*(rad(low+q)[k]-.0019)[:,None],low[k]+q] for q in bz]); s.grid(world(B),W(B),1,False,flip=o-R[2]*9)
    # the strap across the opening
    for e_,(ta,tb) in enumerate(((-.54,.54),(-.54,.07))): t=np.pi+np.linspace(ta,tb,30 if not e_ else 18); r=np.interp(t%(2*np.pi),np.r_[th,2*np.pi],np.r_[R0,R0[0]])+.0012+.0021*e_; zz=np.linspace(.002,.022,5); S=np.array([np.c_[np.sin(t)*r,np.cos(t)*r,np.full(len(t),z)] for z in zz]); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(S[2],axis=0),axis=1))]; de=np.minimum(np.minimum(zz-zz[0],zz[-1]-zz)[:,None]*np.ones((1,len(t))),np.minimum(u,u[-1]-u)[None]*np.ones((5,1))); s.slab(world(S),np.repeat(u[None],5,0),np.repeat(zz[:,None],len(t),1),W(S).reshape(5,len(t),-1),.0017,visor_mat,de,up=(np.stack([np.sin(t),np.cos(t),0*t],1)@R)[None])
    # air holes with a sewn edge, one in every panel
    for tc in np.radians([30,90,150,210,270,330]):
        j=int(np.argmin(np.abs(wr(th-tc)))); i=int(np.argmin(np.abs(G[:,j,2]-.64*H))); c=G[i,j]; a_,b2=G[i,(j+2)%n]-G[i,(j-2)%n],G[min(i+1,len(G)-1),j]-G[i-1,j]; nn=np.cross(a_,b2); nn/=np.linalg.norm(nn); nn*=np.sign(nn@(c-[0,0,.03])) or 1; a_=a_/np.linalg.norm(a_); b2=np.cross(nn,a_); q=np.linspace(0,2*np.pi,14,endpoint=False); C_=c+nn*.0004+(a_*np.cos(q)[:,None]+b2*np.sin(q)[:,None])*.0027; s.tube(world(C_),np.full(14,.0011),np.repeat(w1,14,0),visor_mat,6,closed=True); plate(s,world(c+nn*.0001),nn@R,b2@R,.0034,.0034,.0004,1,w1)
    # the peak
    f=np.linspace(-1,1,47); ti=T_*np.sin(f*np.pi/2)**1.; ri=np.interp(ti%(2*np.pi),np.r_[th,2*np.pi],np.r_[R0,R0[0]]); xi,yi=np.sin(ti)*(ri-.0016),np.cos(ti)*(ri-.0016); ye=yi[0]*.5+yi[-1]*.5; nq=2.45; xo=wx*1.035*np.sign(f)*np.abs(np.sin(f*np.pi/2))**(2/nq); yo=ye+(yi.max()-ye+L)*np.maximum(np.cos(f*np.pi/2),0)**(2/nq); a=np.r_[0,.02,np.linspace(.09,.91,11),.975,1]; zf=lambda x:A*(1-(x/wx)**2)
    V=[]
    for q in a: x=xi*(1-q)+xo*q; y=yi*(1-q)+yo*q; yj=np.interp(x,xi,yi); d=np.maximum(y-yj,0); V.append(np.c_[x,y,zf(x)+.0046-.13*d-.9*d*d])
    V=np.array(V); V[:,[0,-1]]=.5*V[:,[0,-1]]+.5*V[:,[1,-2]]; from scipy.spatial import cKDTree; oc=np.stack([np.interp(np.linspace(0,46,900),np.arange(47),V[-1][:,i]) for i in range(3)],1); de=cKDTree(oc).query(V.reshape(-1,3))[0].reshape(V.shape[:2]); s.slab(world(V),V[...,0],V[...,1],W(V).reshape(len(a),47,-1),.0034,visor_mat,de,up=R[2][None,None]); plate(s,o+R[2]*(H-.0010),R[2],R[1],.0115,.0115,.0034,0,w1)
    print(f'   cap: rim {R0.min():.3f} to {R0.max():.3f}, height {H:.3f}, over the ears {zr[np.abs(np.abs(t_)-1.6)<.5].max()*1000:.0f} mm'); u96=np.arange(96)*2*np.pi/96; return H,np.interp(u96,np.r_[th,2*np.pi],np.r_[R0,R0[0]]),(lambda t,z:np.maximum(1-np.clip(z/H,0,1)**2.15,0)**(1/2.1))
def hat(p,kind='felt',col=(.060,.048,.034),band=(.020,.016,.013),visor=(.010,.010,.011),second=None,tilt=None,up=None,clear=None):
    """kind: felt (a farmer's or walker's hat), cap (with a visor, for the boy and walkers), uniform (flat top, band, small visor, no sign), knit"""
    d=dict(felt=(.13,.040,.013),cap=(.20,.031,.0075),uniform=(.15,.045,.012),knit=(.24,.034,.008),straw=(.12,.042,.013))[kind]; o,R,Q,cl=skull(p,clear or d[2],tilt if tilt is not None else d[0],up or d[1]); n=96; th=np.arange(n)*2*np.pi/n; hz=Q[:,2].max(); s=Bits(.0016); NW=len(p.names); w1=np.zeros((1,NW)); w1[0,p.names.index('head')]=1; W=lambda G:np.repeat(w1,G.shape[0]*G.shape[1],0); r0=gaussian_filter1d(np.maximum(crown(Q,th,0.,cl),crown(Q,th,.02,cl)),2.,mode='wrap'); di=np.stack([np.sin(th),np.cos(th)],1); c_=np.cos(th); world=lambda G:G@R+o; ring=lambda r,z:np.c_[di*np.asarray(r)[:,None],np.broadcast_to(z,n)]; inside=None; top=hz+cl; one=np.ones(n)
    if kind in('felt','straw'):
        H=max(top+.006,.105); prof=[]; bw=.056 if kind=='felt' else .066
        for a in np.linspace(0,1,12): z=a*H*.86; prof.append((r0*(1-.10*a**1.6)-.0065*ss(.35,1,a)*np.exp(-((np.abs(tl.wrap(th))-.42)/.30)**2)*2.2,z*one))
        for a in np.linspace(.1,1,14): q=1-a; rr=r0*.895*(math.cos(a*np.pi/2)**.62) if a<1 else r0*0+.0004; prof.append((np.maximum(rr-.0065*np.exp(-((np.abs(tl.wrap(th))-.42)/.30)**2)*2.2*(1-a),.0004),H*.86+H*.14*math.sin(a*np.pi/2)*one))
        G=np.array([ring(r,z) for r,z in prof]); x,y=G[...,0],G[...,1]; ins=ss(.62,.98,G[...,2]/H); G[...,2]-=ins*.020*np.exp(-(x/.022)**2)*ss(-.10,-.02,y)*ss(.10,.05,y)*.9+ins*.0*x; lip=np.array([ring(r0+w,-.002+(.020*np.abs(np.sin(th))**2.2-.006*np.maximum(c_,0)+.010*np.maximum(-c_,0))*(max(w,0)/bw)**1.5) for w in np.r_[-.001,.002,.008,np.linspace(.016,bw,9)]]); up2=lip+[0,0,.0011]; dn=lip-[0,0,.0011]; e=lip[-1]+np.c_[di*.0011,0*th]; br=np.concatenate([up2,e[None],dn[::-1]]); s.grid(world(G),W(G),0,True,flip=o+R[2]*.04); s.grid(world(br),W(br),0,True); B2=np.array([ring(r0*(1-.10*a**1.6)+t,a*H*.86) for a,t in((.015,.0),(.016,.0024),(.05,.0030),(.14,.0030),(.27,.0026),(.29,.0022),(.295,.0))]); s.grid(world(B2),W(B2),1,True,flip=o); i=int(n*.25*1.02); q=np.array([[ring(r0*(1-.10*(a)**1.6)+t+.0015*math.sin(b*3.1),a*H*.86)[(i+b)%n] for b in range(-4,5)] for a,t in((.03,.0040),(.06,.0062),(.15,.0066),(.24,.0060),(.27,.0040))]); s.grid(world(q),W(q),1,False,flip=o); inside=np.array([ring(r0*(1-.03*a)-.0015,a*.05) for a in np.linspace(0,1,4)]); hh=lambda t,z:np.interp(z/H,[0,.86,1.],[1,.90,.5]); lipz=0.
    elif kind=='cap':
        H,r0,hh=baseball(p,s,o,R,Q,cl,w1,W,0 if second is None else 2); lipz=0.
    elif kind=='uniform':
        fr=.5+.5*c_; bh=.036; sd_=np.abs(np.sin(th)); tz=bh+.028+.019*fr-.0055*sd_**2; fl=.0105+.0065*fr+.0025*sd_; soft_=lambda a:(.0013*np.sin(3*th+1.)+.0009*np.sin(5*th+.4))*math.sin(a*np.pi);          # a small old cap: the crown stands out little more than a centimetre, hangs a little at the sides and is of cloth, not of tin
        yr=c_*(r0+fl); ky=(tz[0]-tz[n//2])/(yr[0]-yr[n//2]); dome=.009; tz=tz+max(0.,(Q[:,2]+.006-dome*np.clip(1-(Q[:,0]**2+Q[:,1]**2)/(r0+fl).mean()**2,0,1)-(tz[n//2]+ky*(Q[:,1]-yr[n//2]))).max()); zm=tz.mean(); print('   cap: the head reaches %.0f mm into it, crown %.0f mm in front, %.0f mm behind'%(hz*1e3,tz[0]*1e3,tz[n//2]*1e3)); prof=[(r0,0.*one),(r0+.0004,.5*bh*one),(r0+.0004,bh*one),(r0+.0028,bh*one+.0008)]+[(r0+.0028+fl*math.sin(a*np.pi/2)**.9+soft_(a),bh+(tz-bh)*a**1.25) for a in np.linspace(.12,1,8)]+[(r0+.0018+fl-.004*a,tz+.0030*math.sin(a*np.pi)) for a in(.33,.66,1.)]+[((r0+fl)*a,zm+(tz-zm)*a+dome*(1-a*a)-.0015*(a>.9)) for a in(.93,.8,.6,.4,.2,.004)]; G=np.array([ring(r,z*one) for r,z in prof]); s.grid(world(G[:4]),W(G[:4]),1,True,flip=o); s.grid(world(G[3:]),W(G[3:]),0,True,{'patch':np.repeat(np.r_[.0,np.full(len(G)-4,.3)],n)},flip=o+R[2]*.03); pc=np.array([[*(di[i]*(r0[i]+.0028+fl[i])),tz[i]] for i in range(n)]); s.tube(world(pc),np.full(n,.0016),np.repeat(w1,n,0),0,8,closed=True); vis=np.linspace(-1.0,1.0,41); rf=lambda t:np.interp(t%(2*np.pi),np.r_[th,2*np.pi],np.r_[r0,r0[0]]); a=np.r_[0,.03,np.linspace(.12,.9,8),.97,1]; X0=np.stack([np.sin(vis)*rf(vis),np.cos(vis)*rf(vis)],1); wx=X0[:,0].max(); f_=np.maximum(np.cos(vis/1.0*np.pi/2),0)**.55; V_=np.array([np.c_[X0[:,0]*(1-.004*(q<.01)),X0[:,1]*(1-.004*(q<.01))+.040*f_*q,.0075-.0385*f_*q-.0035*(X0[:,0]/wx)**2] for q in a]); s.slab(world(V_),np.repeat(X0[:,0][None],len(a),0),np.repeat((a*.05)[:,None],41,1),W(V_).reshape(len(a),41,-1),.0020,2,np.minimum(((1-a)[:,None])*.05,.3)*np.ones((1,41)),up=np.repeat(R[2][None],41,0)[None]); cd=np.linspace(-1.02,1.02,40); P=np.stack([np.sin(cd)*(rf(cd)+.0030),np.cos(cd)*(rf(cd)+.0030),.0125+0*cd],1); s.tube(world(P),np.full(40,.0021),np.repeat(w1,40,0),3,8); [plate(s,world(P[i_:i_+1])[0],(P[i_]*[1,1,0])@R,R[2],.011,.011,.004,3,w1) for i_ in(0,39)]; H=max(hz+.005,bh+.05); hh=lambda t,z:1.+0*z; lipz=0.
    elif kind=='knit':
        H=top+.012; prof=[(r0-.001,-.002)]+[(r0+.004,z) for z in(0,.012,.030,.044)]+[(r0+.0012,.046)]+[(np.maximum(r0*math.cos(a*np.pi/2)**.55,.0005),.046+(H-.046)*math.sin(a*np.pi/2)**.95) for a in np.linspace(.08,1,16)]; G=np.array([ring(r,z*one) for r,z in prof]); s.grid(world(G),W(G),0,True,{'hem':np.repeat(np.r_[0,np.cumsum(np.linalg.norm(np.diff(G[:,0],axis=0),axis=1))],n)},flip=o); hh=lambda t,z:np.sqrt(np.maximum(1-(z/H)**2,0))**.55; lipz=0.
    w=p.who; felt=lambda q,c,st='wool',**k:tl.fabric_mat(f'hat{q}_{w}',st,c,.15,crease=.35,**k); mats=dict(felt=lambda:[felt('',col,lines=(),seams=()),felt('b',band,'twill',lines=(('patch',.002),),seams=())],straw=lambda:[felt('',col,'canvas',lines=(),seams=()),felt('b',band,'twill',lines=(),seams=())],cap=lambda:[felt('',col,'twill',lines=(('side',.003),('hem',.003),('hem',.024),('patch',.004),('patch',.011),('patch',.018),('patch',.025),('patch',.032)),seams=('side',)),felt('b',band,'twill',lines=(),seams=()),felt('v',second or col,'twill',lines=(('patch',.004),('patch',.011),('patch',.018),('patch',.025),('patch',.032)),seams=())],uniform=lambda:[felt('',col,'suiting',lines=(('patch',.002),),seams=()),felt('b',band,'suiting',lines=(),seams=()),plain('visor_'+w,visor,.16,coat=.6),plain('cord_'+w,(.55,.55,.56),.30,metal=1.)],knit=lambda:[felt('',col,'knit',rib=.045,band='hem',lines=(),seams=())])[kind](); ob=s.build(f'{w}_hat',mats,p.C,tl_bind(p),p.names,'cloth_4'); ob['bound']=1; p.hatfit=dict(o=o,R=R,r0=r0,H=H,hz=np.linspace(0,H,80),hv=np.array([float(np.clip(hh(0,q_),0,1)) for q_ in np.linspace(0,H,80)]),n=n); print(f'   hat {kind}: rim at {o.round(3).tolist()}, height {H:.3f}, head {np.ptp(Q[:,0]):.3f} wide'); return ob
def tl_bind(p):
    import gp; return gp.bind
def press(p):
    """hair below a hat: what would come through goes under it"""
    f=getattr(p,'hatfit',None)
    if f is None: return
    o,R,r0,H,n=f['o'],f['R'],f['r0'],f['H'],f['n']
    for q in p.C.objects:
        if q.type!='CURVES' or 'brow' in q.name or 'lash' in q.name: continue
        P=np.empty(len(q.data.points)*3,np.float32); q.data.position_data.foreach_get('vector',P); M=np.array(q.matrix_world); X=(P.reshape(-1,3)@M[:3,:3].T+M[:3,3]-o)@R.T; t=np.arctan2(X[:,0],X[:,1])%(2*np.pi); r=np.hypot(X[:,0],X[:,1]); z=np.clip(X[:,2],0,H-.004); rm=np.interp(t,np.arange(n+1)*2*np.pi/n,np.r_[r0,r0[0]])*np.clip(np.interp(z,f['hz'],f['hv']),.02,1)-.0045; k=X[:,2]>-.004; bad=k&((r>rm)|(X[:,2]>H-.004)); s_=np.where(bad,np.minimum(rm/np.maximum(r,1e-6),1),1.); X[:,:2]*=s_[:,None]; X[:,2]=np.where(bad,np.minimum(X[:,2],H-.004),X[:,2])
        near=(X[:,2]<=-.004)&(X[:,2]>-.03); lim=np.interp(t,np.arange(n+1)*2*np.pi/n,np.r_[r0,r0[0]])-.004+(-.004-X[:,2])*.55; s2=np.where(near&(r>lim),lim/np.maximum(r,1e-6),1.); X[:,:2]*=s2[:,None]; P=((X@R+o)-M[:3,3])@np.linalg.inv(M[:3,:3]).T; q.data.position_data.foreach_set('vector',P.astype(np.float32).ravel()); print('   hair under the hat',q.name,int(bad.sum()),'of',len(bad))

# ------------------------------------------------------------------ more pieces that are cut like those of gp_tailor.py
def base(env,kw,**d): return tl.twice(tl.upper,env['F'],env['form'],env['cols'],env['layers'],**{**d,**kw})
def ring_collar(s,body,high=.05,fall=0.,lean=.06,t=None,mat=0,off=.0035,soft=1.):
    """a collar without corners around a closed neck: fall 0: it stands, else it is turned over like that of a roll neck"""
    p=s.p; i=p.neckline; c0=s.X[i].mean(0); om=np.arctan2(s.X[i][:,0]-c0[0],-(s.X[i][:,1]-c0[1])); o_=np.argsort(om); c=s.X[i][o_]; om=om[o_]; k=np.r_[True,np.diff(om)>1e-4]; c,om,i=c[k],om[k],i[o_][k]; m=112; g=np.linspace(-np.pi,np.pi,m,endpoint=False); f=lambda A:np.stack([np.interp(g,np.r_[om-2*np.pi,om,om+2*np.pi],np.tile(A[:,q],3)) for q in range(A.shape[1])],1); C=gaussian_filter1d(f(c),2.2,axis=0,mode='wrap'); W=f(p.Wg[i]); T=un(np.roll(C,-1,0)-np.roll(C,1,0)); o=(C-c0)*[1,1,0]; o=un(o); up=un(np.array([0,0,1.])-o*lean); up=un(up-T*(up*T).sum(1,keepdims=True)); o=un(np.cross(T,up)); o*=np.sign((o*(C-c0)).sum()); L=float(np.linalg.norm(C-np.roll(C,1,0),axis=1).sum()); rows=[C-up*.005-o*.0008]; v=[-.005]; fr=.5+.5*np.cos(g); hs=high*(1-.22*fr)
    for q in(.12,.3,.5,.7,.86,1.): rows.append(C+up*(hs*q)[:,None]+o*(.0022*math.sin(q*np.pi)*soft)); v.append(high*q)
    if fall:
        top=rows[-1]; r=.0045
        for a in(.6,1.2,1.9,2.6): rows.append(top+up*r*math.sin(a)+o*r*(1-math.cos(a))); v.append(high+r*a)
        for q in(.25,.5,.75,1.): rows.append(top+o*(2*r+.0015*q+.002*math.sin(q*np.pi))-up*(fall*q)*(1+.10*(1-fr))[:,None]); v.append(high+.012+fall*q)
    G=np.array(rows)
    for r in range(1,len(G)):
        for tr,of in((body,.0030),):
            for j in range(m):
                l_,n_,_,_=tr.find_nearest(Vector(G[r,j]),.03)
                if l_ is not None: h=(Vector(G[r,j])-l_).dot(n_); G[r,j]+=np.array(n_)*(of-h) if h<of else 0
    G=gaussian_filter1d(G,1.,axis=1,mode='wrap'); t=t or s.t*1.6; vv=np.array(v); U=np.linspace(0,L,m,endpoint=False); ct=G.mean((0,1)); N=np.cross(np.roll(G,-1,1)-np.roll(G,1,1),np.gradient(G,axis=0)); N=un(N); q=((N[1:4]*(G[1:4]-c0)*[1,1,0]).sum()); N*=np.sign(q); O=G+N*t*.5; I=G-N*t*.5; tp=G[-1]; dn=un(G[-1]-G[-2]); E=np.concatenate([O,[tp+dn*t*.42+N[-1]*t*.2,tp+dn*t*.42-N[-1]*t*.2],I[::-1]]); vz=np.r_[vv,vv[-1]+.001,vv[-1]+.002,vv[-1]+.003+(vv[-1]-vv[::-1])]; uv=np.stack([np.repeat(np.r_[U,L][None],len(E),0),np.repeat(vz[:,None],m+1,1)],-1); E2=np.concatenate([E,E[:,:1]],1); W2=np.repeat(np.concatenate([W,W[:1]])[None],len(E),0); n=len(O); de=np.minimum(np.abs(np.r_[vv[-1]-vv,0,0,(vv[-1]-vv)[::-1]]),.3); Bits.grid(s,E2,W2,mat,False,{'patch':np.repeat(np.maximum(de,.0001),m+1),'hem':np.repeat(np.r_[np.full(n,.0),0,0,np.full(n,.0)]+.012,m+1)},uv=uv); P=s.P[-1]; F_=np.array(P['F'][:m]); q=P['V'][F_]; 
    if (np.cross(q[:,1]-q[:,0],q[:,3]-q[:,0])*((q.mean(1)-c0)*[1,1,0])).sum()<0: P['F']=[x[::-1] for x in P['F']]; P['UV']=P['UV'].reshape(-1,4,2)[:,::-1].reshape(-1,2)
    return G
def knit(env,col=(.2,.06,.085),stuff='knit',vee=.16,sleeve=1.95,open_=False,buttons=5,button=(.16,.10,.06),high=0.,fall=0.,wash=.15,melange=.25,pattern=None,band=.030,**kw):
    """what is knitted: vest (sleeve=0), pullover, cardigan (open_=True: buttons in front), roll neck (vee=0, high and fall of the collar)"""
    F=env['F']; k=dict(stuff=stuff,vee=vee,sleeve=sleeve,hem=.035,ease=(.15,.15,.10),arm=(.12,.11,.09),cuff=.055 if sleeve else 0.,cuffease=.055,tailor=.35,longer=(.022,.022),wide=.016 if high else .024,neck=(.030,.092) if high else (.010,.088),nape=-.002 if high else -.010,side=.008 if high else .010,over=.0055,fitted=.15,hemw=.012,pad=(.3,.001,.6))          # pad: a thin lining, so that the chest below does not show
    if open_: k.update(slit=.012 if env['female'] else -.012,buttons=max(vee,.02)+.012,opening=(.012,0,0))
    if not sleeve: k.update(drop=-.004,ease=(.17,.18,.15),over=.0085,longer=(0.,.010))
    p=base(env,kw,**k); RIB=.0050
    if not high:                                                                            # ribbed bands along the neckline and, without sleeves, around the armholes
        mid_=lambda c: abs(c[:,0].mean())<.05
        tl.Sewn.along(p,'band',RIB,lambda c: c[:,2].max()>F.zs-.10 and (mid_(c) or not sleeve),lambda c: c[:,1].argmax() if mid_(c) else c[:,2].argmin())
        if not sleeve: p.at['low']=np.where(p.R0[:,2]<F.zc+.15,p.at['hem'],.3)      # 'hem' is every lower edge, the armholes of a vest too: only the band at the bottom is meant
    s=tl.Sewn(p,p.X); s.thick(.05)
    if high:                                                                                # a jacket worn over it keeps its collar outside of this one
        g_=ring_collar(s,env['body'],high,fall,t=s.t*1.15); r_,m_=g_.shape[:2]; f_=[[i*m_+j,i*m_+(j+1)%m_,(i+1)*m_+(j+1)%m_,(i+1)*m_+j] for i in range(r_-1) for j in range(m_)]; v_=g_.reshape(-1,3); n_=tl.normals(v_,f_).reshape(g_.shape); q_=g_[-1]-g_.mean((0,1)); f_=f_ if (n_[-1]*q_*[1,1,0]).sum()>0 else [x[::-1] for x in f_]; env['p'].__dict__.setdefault('neckwear',[]).append((v_,f_))
    if open_:
        zt=F.zs+p.k['neck'][0]-p.k['buttons']+.004; zb=F.zc+p.k['hem']+.003; s.patch(0,p.k['slit'],(zt+zb)/2,.040,zt-zb,bulge=.0012,on=s.t*1.5+.0014,t=.0022,smooth=10)
        for z in np.linspace(zt-.018,zb+.022,buttons): s.button(0,p.k['slit'],z,s.t*2.9+.0050,.0078,1,int(z*991))
    m=tl.fabric_mat(f"knit_{env['who']}",stuff,col,wash,melange=melange,pattern=pattern,rib=0. if high else max(band*.55,.021),band='band',run=RIB,low='low' if 'low' in p.at else 'hem',rib_hem=.058 if not open_ else .050,rib_front=0.,lines=(),seams=('armhole','side') if sleeve else ('side',),crease=.55); return tl.ready(env,p,s,'knit',[m,*tl.button_mats(button)],.0065)
def fleece(env,col=(.022,.095,.105),zip_=.20,trim=None,high=.050,wash=.1,pocket=True,**kw):
    """a pullover of fleece with a zip at the neck, or (zip_=1) with a zip down to the hem"""
    F=env['F']; p=base(env,kw,stuff='fleece',neck=(.030,.092),nape=-.002,wide=.016,ease=(.15,.15,.08),sleeve=2.0,arm=(.13,.12,.10),cuff=.030,cuffease=.060,tailor=.40,longer=(.016,.015),hem=.03,over=.006,pad=(.3,.001,.6)); s=tl.Sewn(p,p.X); s.thick(.05); G=ring_collar(s,env['body'],high,0.,t=.0050,lean=.02); zt=F.zs+p.k['neck'][0]; zb=max(zt-(zip_ if zip_<1 else 9),F.zc+p.k['hem']+.004); s.patch(0,0.,(zt+zb)/2,.022,zt-zb,on=.0034,bulge=.0006,t=.0018,mat=3,smooth=12); s.patch(0,0.,(zt+zb)/2,.0062,zt-zb,on=.0056,bulge=.0006,t=.0012,mat=4,smooth=12); P,N,W=s.flat(np.array([0.,0.]),np.array([zt-.012,zt-.030]),0); plate(s,P[1]+N[1]*.0074,N[1],P[0]-P[1],.0055,.024,.0020,4,W[:1]); plate(s,P[0]+N[0]*.0070,N[0],P[0]-P[1],.0090,.011,.0030,4,W[:1]); j=np.argmin(np.abs(G[1][:,0])+(G[1][:,1]>G[1][:,1].mean())*9); X=G[1:,j]; o=np.array([0,-1.,0]); w0=np.repeat(s.p.Wg[p.neckline].mean(0)[None],len(X),0); ac=np.array([-1,-.8,0,.8,1])*.0100; H_=X[None]+np.array([1.,0,0])*ac[:,None,None]+o*.0036; s.slab(H_,np.repeat(ac[:,None],len(X),1),np.repeat(np.linspace(0,high,len(X))[None],5,0),np.repeat(w0[None],5,0),.0012,3,up=np.repeat(o[None],len(X),0)[None]); ac=ac*.31; H_=X[None]+np.array([1.,0,0])*ac[:,None,None]+o*.0050; s.slab(H_,np.repeat(ac[:,None],len(X),1),np.repeat(np.linspace(0,high,len(X))[None],5,0),np.repeat(w0[None],5,0),.0012,4,up=np.repeat(o[None],len(X),0)[None])
    if pocket: s.patch(0,.085,F.zs-.150,.0062,.115,on=.0010,bulge=.0006,mat=4,t=.0012); s.patch(0,.085,F.zs-.150,.022,.130,on=.0004,bulge=.0003,mat=3,t=.0010)
    w=env['who']; tr=trim or tuple(c*.45 for c in col); m=tl.fabric_mat('fleece_'+w,'fleece',col,wash,lines=(('hem',.022),('patch',.0035)),seams=('armhole','side','shoulder'),crease=.8,melange=.12); return tl.ready(env,p,s,'fleece',[m,*tl.button_mats((.05,.05,.05)),tl.fabric_mat('trim_'+w,'twill',tr,.1,lines=(('patch',.002),),seams=(),crease=.2),flatmat('teeth_'+w,(.10,.10,.11),.4,metal=.6,stitch=(.02,.02,.02),lines=(.0030,))],.0060)
def knob(s,c,n,r,h,mat,w):
    """a round, domed button of a uniform"""
    a=un(np.cross(n,[0,0,1.])); b=np.cross(n,a); q=np.array([(.34,.955),(.62,.82),(.83,.58),(.95,.33),(1.,.12),(.96,-.02),(.80,-.10)]); m=22; t=np.arange(m)*2*np.pi/m; V=[c+n*h]+[c+n*h*y+(a*math.cos(x)+b*math.sin(x))*r*k for k,y in q for x in t]; F=[[0,1+i,1+(i+1)%m] for i in range(m)]+[[1+j*m+i,1+(j+1)*m+i,1+(j+1)*m+(i+1)%m,1+j*m+(i+1)%m] for j in range(len(q)-1) for i in range(m)]; V=np.array(V); N=tl.normals(V,F); F=F if (N[0]*n).sum()>0 else [f[::-1] for f in F]; s.add(V,F,np.zeros((sum(len(f) for f in F),2)),-1,np.repeat(w,len(V),0),mat)
def blazer(env,col=(.02,.024,.036),stuff='suiting',vee=.30,button=(.06,.05,.045),nb=2,metal=False,lapel=None,flaps=True,chest='welt',wash=.05,pattern=None,melange=.10,trim=None,**kw):
    """a jacket with collar and lapels. vee: depth of the opening above the first button, nb: buttons, metal: buttons of a uniform, chest: welt (a slit) or flaps"""
    F=env['F']; f=env['female']; sg=1 if f else -1; every=.105 if not metal else None; lapel=lapel or (.070 if metal else .074 if f else .086); k=dict(spine=1,stuff=stuff,neck=(.018,.084),nape=-.010,side=.011,wide=.024,sleeve=1.905,hem=.0,ease=(.16,.14,.14),arm=(.100,.088,.082),cuff=0.,tailor=.85,longer=(.0,.002),fitted=.35,opening=(.012,0,0),vee=vee,buttons=vee+.012,slit=.012*sg,over=.006,collar=True,frames=45,hang=.0135,taper=.22,calm=.94,pad=(.96,.0075,.85),**({} if metal else dict(away=.030,last=vee+.010+(nb-1)*every,corner=.055))); p=base(env,kw,**k); s=tl.Sewn(p,p.X); s.thick(.09); uv=np.zeros((p.n,2))
    for i_,f_ in enumerate(p.F): uv[f_]=p.UV[p.f_s[i_]:p.f_s[i_]+p.f_n[i_]]
    whole=p.neckline; z_=uv[whole][:,1]; zb=F.zs+k['neck'][0]-p.k['vee']; vt=F.zs+.022; vk=F.zs-.006; vg=F.zs+.008; ed=[]; lay=[]; tips=[]          # lower end of the lapels, their upper end under the collar, their peaks, the front ends of the collar
    for sd in(1,-1): q=whole[(p.right[whole]==(sd<0))&(p.V[whole][:,1]<F.mid(F.zs)-.02)]; q=q[np.argsort(uv[q][:,1])]; ed.append((uv[q][:,1],np.abs(uv[q][:,0]-p.k['slit']),s.X[q]))          # the cut edge of the opening: along the cloth, across it, in space
    for sd,(ev,eu,ex) in zip((1,-1),ed):
        E=lambda v:np.interp(v,ev,gaussian_filter1d(eu,3.,mode='nearest')); K=np.array([E(vk)+lapel,vk]); B=np.array([E(zb)+.003,zb-.012]); T_=np.array([E(vt)+.005,vt]); a_=lapel*.54; I_=np.array([E(vg)+a_,vk+.10*(lapel-a_)]); e_=.034 if not f else .028; Z_=I_+e_*np.array([.50,.866]); t1=np.linspace(0,1,30); t2=np.linspace(0,1,7)[1:]; o1=B+(K-B)*t1[:,None]; nn=np.array([K[1]-B[1],-(K[0]-B[0])]); nn/=np.linalg.norm(nn); o1=o1+nn*(.007*np.sin(np.pi*t1))[:,None]; o2=np.concatenate([K+(I_-K)*t2[:,None],I_+(T_-I_)*t2[:,None]]); O_=np.concatenate([o1,o2]); rv=np.concatenate([zb-.012+(vk+.004-zb+.012)*t1,vk+.004+(vt-vk-.004)*np.linspace(0,1,13)[1:]]); R=np.stack([E(rv),rv],1); wd=np.linalg.norm(O_-R,axis=1)          # outer edge and roll line, column by column
        q=np.r_[np.linspace(.12,.90,9),.965,1.]; UV_=R[None]+(O_-R)[None]*q[:,None,None]; P,N,W=s.flat(p.k['slit']+sd*UV_[...,0],UV_[...,1],0); Pi,Ni,Wi=s.flat(p.k['slit']+sd*(R[:,0]+.010),R[:,1],0)
        for _ in range(3): P[1:-1,1:-1]=.5*P[1:-1,1:-1]+.125*(P[:-2,1:-1]+P[2:,1:-1]+P[1:-1,:-2]+P[1:-1,2:]); N=un(gaussian_filter(N,(1,1,0),mode='nearest'))
        lo=np.zeros(P.shape[:2])                                                              # the lapel lies on the cloth: where a fold below it rises, it is lifted by a soft tent
        for i_ in np.ndindex(lo.shape):
            b_,m_,_,_=s.tree.find_nearest(Vector(P[i_]),.03)
            if b_ is not None: lo[i_]=max(0.,.0004-float((P[i_]-np.array(b_))@np.array(m_)))
        for _ in range(12): q_=np.pad(lo,1,mode='edge'); lo=np.maximum(lo,.25*(q_[:-2,1:-1]+q_[2:,1:-1]+q_[1:-1,:-2]+q_[1:-1,2:]))
        P=P+N*lo[...,None]; g_,_,_=s.flat(p.k['slit']+sd*np.array([I_[0],Z_[0]]),np.array([I_[1],Z_[1]]),0); tips.append(g_); print(f'   lapel: tip {1000*K[0]:.0f},{1000*(K[1]-F.zs):.0f} notch {1000*I_[0]:.0f},{1000*(I_[1]-F.zs):.0f} collar tip {1000*Z_[0]:.0f},{1000*(Z_[1]-F.zs):.0f} mm (from the middle, over the shoulder joint), lifted by at most {1000*lo.max():.1f} mm',flush=True)
        Ni=un(gaussian_filter1d(Ni,2.,axis=0,mode='nearest')); C=np.stack([np.interp(rv,ev,ex[:,i]) for i in range(3)],1)
        for _ in range(12): C[1:-1]=.5*C[1:-1]+.25*(C[:-2]+C[2:])
        Oe=C-Pi; Oe=un(Oe-Ni*(Oe*Ni).sum(1,keepdims=True)); Oe=un(gaussian_filter1d(Oe,2.,axis=0,mode='nearest')); g_=np.clip(wd/.030,.15,1.)[:,None]; t0=s.t
        roll=[C-Oe*.0070-Ni*(t0+.0016),C+Oe*.0004-Ni*(t0+.0016),C+Oe*.0026*g_-Ni*.0006,C+Oe*.0024*g_+Ni*.0018,C-Oe*.0008+Ni*(.0020+.0018*g_)]; h_=np.interp(q,[0,.12,.40,.90,1.],[.0040,.0044,.0044,.0034,.0028])[:,None]*np.clip(wd/.030,.55,1.)[None]; G=np.concatenate([np.array(roll),P+N*h_[...,None]]); Nn=np.concatenate([np.repeat(Oe[None],3,0),np.repeat(un(Oe+Ni)[None],1,0),np.repeat(Ni[None],1,0),N])
        for tr in tl.necks(env):                                                              # outside of the collars below
            for i_ in np.ndindex(G.shape[:2]):
                if i_[0]<4: continue
                l_,m_,_,_=tr.find_nearest(Vector(G[i_]),.02)
                if l_ is not None: G[i_]+=np.array(m_)*min(max(0.,.0030-float((G[i_]-np.array(l_))@np.array(m_))),.010)
        A=G[4:]; A[1:-1,1:-1]=.5*A[1:-1,1:-1]+.125*(A[:-2,1:-1]+A[2:,1:-1]+A[1:-1,:-2]+A[1:-1,2:]); Wg_=np.concatenate([np.repeat(Wi[None],5,0),W]); x_=np.concatenate([np.array([-.007,0,.003,.006,.009])[:,None]*np.ones(len(rv)),.009+(q[:,None]*wd[None])]); de=np.minimum((x_[-1][None]-x_),np.r_[np.full(30,.3),.0005+np.zeros(12)][None]+np.maximum(0,(1-np.r_[np.zeros(5),q])[:,None]*.05)); s.slab(G,x_,np.repeat(np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))][None],len(G),0),Wg_,.0014,0,np.maximum(de,0),up=Nn); lay.append(G)
    m_=lay[0].shape[1]; q_=[[i*m_+j,i*m_+j+1,(i+1)*m_+j+1,(i+1)*m_+j] for i in range(4,lay[0].shape[0]-1) for j in range(m_-1)]; V_=[s.X]; F_=list(p.F); n_=len(s.X)
    for G,sg_ in zip(lay,(1,-1)):
        a_=tl.normals(G.reshape(-1,3),q_).reshape(G.shape)[8,15]; f_=q_ if a_@s.flat(np.array([p.k['slit']+sg_*.09]),np.array([F.zs-.05]),0)[1][0]>0 else [x[::-1] for x in q_]; V_.append(G.reshape(-1,3)); F_+=[[int(i)+n_ for i in x] for x in f_]; n_+=G.shape[0]*m_
    p.neckline=whole[z_>vg]; s.collar(stand=.029,fall=.043,path=(((1.,-.28),lapel*.52),((.60,.80),.030 if not f else .025)),open_=.94,body=env['body'],over=tl.necks(env),on=dr_tree(np.concatenate(V_),F_),flat=True,tips=tips); p.neckline=whole
    zh=F.zc+p.k['hem']; r=.0085 if not metal else .0090; s.under_front(low=None if metal else zb-.010-(nb-1)*.105-.045)
    for i in range(nb):
        z=zb-.010-i*(.105 if not metal else (zb-zh-.12)/max(nb-1,1))
        if metal: P,N,W=s.flat(np.array([p.k['slit']-sg*.014]*2),np.array([z,z+.01]),0); knob(s,P[0]+N[0]*.0032,N[0],.0092,.0048,1,W[:1])
        else: s.button(0,p.k['slit']-sg*.016,z,s.t*1.6+.0012,r,1,i)
    for sd in(1,-1):
        u=sd*.142; v=zh+.205*(F.zs-F.zc)/.56
        if flaps: s.patch(0,u,v,.150,.056,cut=.008,bulge=.0012,lift=.0018,on=.0010)
        s.patch(0,u,v+.030,.152,.007,bulge=.0006,on=.0006,step=.01)
        if chest=='flaps': s.patch(0,sd*.112,F.zs-.170,.105,.120,cut=.012,bulge=.0022); s.patch(0,sd*.112,F.zs-.170+.052,.112,.044,cut=.010,bulge=.0012,lift=.002,on=.0030); P,N,W=s.flat(np.array([sd*.112]*2),np.array([F.zs-.140,F.zs-.13]),0); knob(s,P[0]+N[0]*.0058,N[0],.0068,.0036,1,W[:1]) if metal else s.button(0,sd*.112,F.zs-.140,s.t*3+.004,.0065,1,3)
    if chest=='welt':                                                                       # the slit of the breast pocket begins beside the lapel, never under it
        v=F.zs-.160; x0=p.k['slit']+float(np.interp(v,ed[0][0],ed[0][1]))+lapel*(v-zb)/(vk-zb)+.008; s.patch(0,max(x0+.007+.040,.120),v,.080,.020,bulge=.0006,on=.0004)
    if metal:
        for sd in(1,-1):                                                                 # shoulder loops
            P=[]; x=np.linspace(F.xs*.52,F.xs+.012,14); y0=F.mid(F.zs); T=env2_tree(s); X=[];Nn=[]
            for q_ in x: l,m_,_,_=T.ray_cast(Vector((sd*q_,y0+.004,F.zs+.4)),Vector((0,0,-1.)),1.); X.append(np.array(l) if l is not None else [sd*q_,y0,F.zs]); Nn.append(np.array(m_) if l is not None else [0,0,1.])
            X=np.array(X); Nn=np.array(Nn); ac=np.r_[-1,-.9,-.4,0,.4,.9,1]*.021; G=X[None]+np.array([0,1.,0])*ac[:,None,None]; 
            for q_ in G.reshape(-1,3): l,m_,_,_=T.ray_cast(Vector((q_[0],q_[1],F.zs+.4)),Vector((0,0,-1.)),1.); q_[:]=np.array(l)+np.array(m_)*.0030 if l is not None else q_
            j=cKDTree(s.X).query(G.reshape(-1,3))[1]; s.slab(G,np.repeat(ac[:,None],14,1),np.repeat(np.abs(x)[None],7,0),p.Wg[j].reshape(7,14,-1),.0018,0,np.minimum(.021-np.abs(ac)[:,None],np.minimum(x-x[0],x[-1]-x)[None]+.0005),up=np.repeat(Nn[None],7,0)); knob(s,G[3,2]+Nn[2]*.0012,Nn[2],.0062,.0034,1,p.Wg[j].reshape(7,14,-1)[3,2:3])
    w=env['who']; m=tl.fabric_mat('blazer_'+w,stuff,col,wash,melange=melange,pattern=pattern,lines=(('hem',.028),('patch',.0022)) if metal else (('patch',.0016),),seams=('side','armhole','shoulder','middle'),crease=.45); b=[plain('silver_'+w,(.62,.62,.63),.28,metal=1.),plain('silver_dark_'+w,(.2,.2,.2),.5)] if metal else tl.button_mats(button); return tl.ready(env,p,s,'jacket',[m,*b],.0050)
def env2_tree(s): return s.tree
def dr_tree(V,F): return tl.dr.tree_of(V,F)
def waist(env,col=(.045,.026,.014),width=.034,metal=(.55,.53,.48),low=.0):
    """a leather belt with a buckle"""
    F=env['F']; s=Bits(.0022); trs=over(env); z=F.zh+.075-.020+low; rise=lambda x,y:.013*(1-np.cos(np.arctan2(x,-(y-F.mid(z)))))
    def ring(z):
        """a string pulled tight around the hips at the height z (behind 2.6 cm higher)"""
        P=[[math.sin(t)*(float(F.belt(np.array([t]),np.array([z]))[0])+.045),F.mid(z)-math.cos(t)*(float(F.belt(np.array([t]),np.array([z]))[0])+.045),z+.013*(1-math.cos(t))] for t in np.linspace(-np.pi,np.pi,24,endpoint=False)]; X,N=pull(P,trs,.0036,rounds=130,n=150,closed=True,tight=.006); X[:,2]=z+rise(X[:,0],X[:,1]); return X,N
    (lo,N1),(up,N2)=ring(z-width*.36),ring(z+width*.36); a_=lambda X:np.unwrap(np.arctan2(X[:,0]-X[:,0].mean(),-(X[:,1]-X[:,1].mean()))); t1,t2=a_(lo),a_(up); sg=np.sign(t2[-1]-t2[0]); o_=np.argsort(sg*t2); tt=sg*t1; per=2*np.pi; q_=lambda V:np.stack([np.interp(tt,np.r_[(sg*t2)[o_]-per,(sg*t2)[o_],(sg*t2)[o_]+per],np.tile(V[o_,c],3)) for c in range(3)],1); up,N2=q_(up),q_(N2)          # both strings point by point at the same angle
    lean=gaussian_filter1d(up-lo,3.,axis=0,mode='wrap')/.72; X=lo+lean*.36; N=un(gaussian_filter1d(un((N1+N2)*[1,1,0]),2.,axis=0,mode='wrap')); lean[:,2]=width; ac=np.r_[-1,-.93,-.5,0,.5,.93,1.]*width/2; G=X[None]+N[None]*.0024+lean[None]*(ac/width)[:,None,None]          # the leather leans with the hips: it touches with its upper and its lower edge
    i_=np.argmin(np.abs(X[:,0])+9*(X[:,1]>X[:,1].mean())); up_=un(lean[i_]); N=un(N-un(lean)*(N*un(lean)).sum(1,keepdims=True)); G=np.concatenate([G,G[:,:1]],1); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(G[3],axis=0),axis=1))]; W=near_w(env,G[3]); s.slab(G,np.repeat(ac[:,None],len(u),1),np.repeat(u[None],7,0),np.repeat(W[None],7,0),.0030,0,np.repeat((width/2-np.abs(ac))[:,None],len(u),1),up=np.repeat(np.r_[N,N[:1]][None],7,0)); i=i_; c=X[i]+N[i]*.0045; w1=W[i]; h=width/2+.004; r=np.array([[-.021,0,-h],[.021,0,-h],[.024,0,0],[.021,0,h],[-.021,0,h],[-.024,0,0]]); r=np.concatenate([r[j]+(r[(j+1)%6]-r[j])*q for j in range(6) for q in(np.linspace(0,1,5)[:-1,None],)]); s.tube(c+(lambda q:q[:,:1]*[1.,0,0]+q[:,2:]*up_)(gaussian_filter1d(r,.8,axis=0,mode='wrap'))+N[i]*.001,np.full(len(r),.0021),np.repeat(w1[None],len(r),0),1,8,closed=True); s.tube(c+N[i]*.0025+np.array([1.,0,0])*np.linspace(-.022,.020,6)[:,None],np.full(6,.0015),np.repeat(w1[None],6,0),1,6)
    tr_=next((q for q in env['p'].D.get('wear',()) if q['kind']=='pants'),{}); w=env['who']; an=np.arctan2(X[:,0]-X[:,0].mean(),-(X[:,1]-X[:,1].mean())); h_=width/2+.0075
    for a in(-.52,.52,-1.62,1.62,np.pi):                                                    # the loops of the trousers hold the belt: they run over it
        i=np.abs(np.angle(np.exp(1j*(an-a)))).argmin(); T=un(np.cross(un(lean[i]),N[i])); vv=np.array([-h_,-h_+.0035,-width/2-.0012,-width/2+.0012,-width/4,0,width/4,width/2-.0012,width/2+.0012,h_-.0035,h_]); of=np.array([.0008,.0020,.0042,.0064,.0067,.0067,.0067,.0064,.0042,.0020,.0008]); uu=np.array([-1,-.8,-.3,.3,.8,1.])*.0055; G_=X[i]+un(lean[i])*vv[:,None,None]+T*uu[None,:,None]+N[i]*(of[:,None]-.0008*(uu/.0055)**4)[...,None]
        s.slab(G_,np.repeat(uu[None],len(vv),0),np.repeat(vv[:,None],len(uu),1),np.tile(W[i],(len(vv),len(uu),1)),.0011,2,np.minimum(np.repeat((.0055-np.abs(uu))[None],len(vv),0),np.repeat((h_-np.abs(vv))[:,None],len(uu),1)),up=np.tile(N[i],(len(vv),len(uu),1)))
    o=s.build(w+'_belt',[flatmat('belt_'+w,col,.42,grain=1300.,stitch=tuple(min(1,c*1.6+.02) for c in col),lines=(.003,),wear=.3),plain('buckle_'+w,metal,.26,metal=1.),tl.fabric_mat('loop_'+w,tr_.get('stuff','twill'),tr_.get('col',(.03,.032,.036)),tr_.get('wash',.3),lines=(('patch',.0016),),seams=(),crease=.1,stitch=tr_.get('stitch'))],env['C'],env['bind'],F.names,env['slot']); o['bound']=1; return o,dict(V=s.P[0]['V'],F=[[int(i) for i in f] for f in s.P[0]['F']],off=.0095,edge=None,name='strip')
MADE=('shoes','socks','braces','tie','apron','knit','fleece','blazer','waist')
