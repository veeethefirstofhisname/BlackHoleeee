"""the masonry of the old boathouse, stone by stone: rough lime stone in rows that are never quite level, dressed stones at the corners, flat stones on top, lime mortar between them.
Every wall is one skin of triangles: stones and mortar stand out of it as far as they do in a real wall.
Runs outside of Blender (needs numba and the mesh simplifier):   venv/bin/python st_boathouse_stone.py FOLDER [piece ...]   -> FOLDER/<piece>.npz"""
import sys,os; sys.dont_write_bytecode=True; H=os.path.dirname(os.path.abspath(__file__))+'/'; B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; sys.path[:0]=[H,B+'py']; import numpy as np
WX,IX,FY,FI,BY,BI,ZL,ZH,YS,GX=4.30,3.80,-5.60,-5.10,5.60,5.00,1.75,3.40,-.60,1.58            # outer and inner faces, front, back, tops of the walls, the step in the side walls, edge of the gate
def bank(y): return float(np.interp(y,[-5.6,-4.2,-3.2,-1.5,.5,2.5,4.5,6.2],[-.10,.40,.62,1.25,1.95,2.55,3.05,3.30]))        # the ground beside the walls
def walls():
    """name: corners of the plan (the visible side is on the right hand), lower edge along the way, top, width of the top, which sides are inside"""
    out=lambda y:bank(y)-.45
    return dict(
     front_w=(((-WX,YS+.1),(-WX,FY),(-GX,FY),(-GX,FI),(-IX-.05,FI)),[lambda p:min(out(p[1]),.2),lambda p:-.55,lambda p:.05,lambda p:.88],ZL,.25,(0,0,0,1)),
     front_e=(((IX+.05,FI),(GX,FI),(GX,FY),(WX,FY),(WX,YS+.1)),[lambda p:.88,lambda p:.05,lambda p:-.55,lambda p:min(out(p[1]),.2)],ZL,.25,(1,0,0,0)),
     low_w=(((-IX,FI-.05),(-IX,YS+.05)),[lambda p:.88],ZL,.27,(1,)), low_e=(((IX,YS+.05),(IX,FI-.05)),[lambda p:.88],ZL,.27,(1,)),
     high_w=(((-WX,BY),(-WX,YS),(-IX,YS),(-IX,BI+.05)),[lambda p:out(p[1]),lambda p:1.55,lambda p:.88],ZH,.27,(0,1,1)),
     high_e=(((IX,BI+.05),(IX,YS),(WX,YS),(WX,BY)),[lambda p:.88,lambda p:1.55,lambda p:out(p[1])],ZH,.27,(1,1,0)),
     back=(((-IX-.05,BI),(IX+.05,BI)),[lambda p:.88],ZH,.33,(1,)), back_out=(((WX,BY),(-WX,BY)),[lambda p:2.75],ZH,.30,(0,)))
def lay(L,corners,zt,top,g):
    """stones as four-cornered plates in the unrolled wall: (corners u,z), kind"""
    out=[]; rows=[-.62]
    while rows[-1]<zt-.13-.16: rows.append(rows[-1]+g.uniform(.19,.31))
    rows[-1]=zt-.13; n=len(rows)-1; ph=g.uniform(0,9,(n+1,3)); wav=lambda k,u:rows[k]+(0 if k in(0,n) else .030*np.sin(u*1.3+ph[k,0])+.018*np.sin(u*3.1+ph[k,1])+.012*np.sin(u*6.3+ph[k,2]))
    busy=[[] for _ in range(n)]
    for c in corners:                                                              # corner stones: a long and a short leg by turns
        for k in range(n):
            a,b=(g.uniform(.42,.60),g.uniform(.20,.29)) if k%2 else (g.uniform(.20,.29),g.uniform(.42,.60)); a,b=min(a,c-.02),min(b,L-c-.02); s=g.normal(0,.012,4)
            out.append(((c-a+s[0],wav(k,c-a)),(c+b+s[1],wav(k,c+b)),(c+b+s[2],wav(k+1,c+b)),(c-a+s[3],wav(k+1,c-a)),'corner')); busy[k].append((c-a,c+b))
    for k in range(0,n-1):                                                         # now and then a big one through two rows
        for _ in range(int(L*.22+g.random())):
            w=g.uniform(.34,.62); u=g.uniform(0,max(L-w,.01))
            if any(u<b+.12 and u+w>a-.12 for j in(k,k+1) for a,b in busy[j]): continue
            s=g.normal(0,.022,4); out.append(((u+s[0],wav(k,u)),(u+w+s[1],wav(k,u+w)),(u+w+s[2],wav(k+2,u+w)),(u+s[3],wav(k+2,u)),'big')); busy[k].append((u,u+w)); busy[k+1].append((u,u+w))
    for k in range(n):
        q=sorted(busy[k]); free=[]; x=0.
        for a,b in q:
            if a-x>.03: free.append((x,a))
            x=max(x,b)
        if L-x>.03: free.append((x,L))
        for a,b in free:
            cut=[a]
            while b-cut[-1]>.30: cut.append(cut[-1]+float(np.clip(g.lognormal(-1.22,.42),.13,.62)))
            if b-cut[-1]<.10 and len(cut)>1: cut.pop()
            cut.append(b); sl=[(0,0)]+[tuple(g.normal(0,.026,2)) for _ in cut[1:-1]]+[(0,0)]
            for i in range(len(cut)-1):
                u0,u1=cut[i],cut[i+1]; (s0,t0),(s1,t1)=sl[i],sl[i+1]; z=lambda u,f:wav(k,u)*(1-f)+wav(k+1,u)*f; r=g.random(); h=rows[k+1]-rows[k]; sp=[0,1] if r>.34 or u1-u0<.2 else [0,g.uniform(.36,.64),1] if r>.05 else [0,g.uniform(.27,.38),g.uniform(.60,.72),1]
                for f0,f1 in zip(sp[:-1],sp[1:]): e=g.normal(0,.010,2) if len(sp)>2 else (0,0); out.append(((u0+s0*(1-f0)+t0*f0,z(u0,f0)+(e[0] if f0 else 0)),(u1+s1*(1-f0)+t1*f0,z(u1,f0)+(e[1] if f0 else 0)),(u1+s1*(1-f1)+t1*f1,z(u1,f1)),(u0+s0*(1-f1)+t0*f1,z(u0,f1)),'stone'))
    x=0.; c2=sorted(corners)                                                       # flat stones on top, they reach over the edge
    while x<L-.05:
        w=g.uniform(.38,.85); b=x+w
        for c in c2:
            if x<c-.02 and abs(b-c)<.20: b=c+.30
        if L-b<.3: b=L
        s=g.normal(0,.012,2); out.append(((x,zt-.13),(b,zt-.13),(b+s[0],zt+top+.02),(x+s[1],zt+top+.02),'cap')); x=b
    for _ in range(int(L*zt*1.1)):                                                 # small stones pushed into the joints
        q=out[g.integers(len(out))]
        if q[4]=='cap': continue
        u,z=q[g.integers(4)]; r=g.uniform(.022,.045); e=g.uniform(1.,1.8); an=g.uniform(0,1.57); out.append((*[(u+r*e*np.cos(an+k*1.57),z+r*np.sin(an+k*1.57)) for k in range(4)],'chip'))
    return out
def build(name,seed,st=.0145,err=.0013):
    from noise import fbm,ridged; from scipy.ndimage import gaussian_filter as blur; import meshoptimizer as mo; import ctypes as ct
    _f=mo.simplifier.lib.meshopt_simplifyWithAttributes; _u,_p=ct.c_size_t,ct.POINTER; _f.argtypes=[_p(ct.c_uint),_p(ct.c_uint),_u,_p(ct.c_float),_u,_u,_p(ct.c_float),_u,_p(ct.c_float),_u,_p(ct.c_ubyte),_u,ct.c_float,ct.c_uint,_p(ct.c_float)]; _f.restype=_u
    plan,low,zt,top,inside=walls()[name]; g=np.random.default_rng(seed); P=np.array(plan,float); D=np.diff(P,axis=0); Ls=np.linalg.norm(D,axis=1); D/=Ls[:,None]; Nn=np.stack([D[:,1],-D[:,0]],1); S=np.r_[0,np.cumsum(Ls)]; L=S[-1]
    out_=not inside[0] or len(inside)>1; st=st*(1.25 if name=='back_out' else 1.); us=[]; sg=[]; no=[]; ps=[]
    for i,l in enumerate(Ls):
        m=max(int(round(l/st)),2); t=np.linspace(0,1,m+1); t=t if i==len(Ls)-1 else t[:-1]; us.append(S[i]+t*l); sg.append(np.full(len(t),i)); q=np.repeat(Nn[i][None],len(t),0).copy()
        if i>0: q[0]=(Nn[i]+Nn[i-1])/np.linalg.norm(Nn[i]+Nn[i-1])
        no.append(q); ps.append(P[i]+t[:,None]*(P[i+1]-P[i]))
    U,sg,N2,P2=map(np.concatenate,(us,sg,no,ps)); zlo=np.array([low[s](p) for s,p in zip(sg,P2)]); z0=float(zlo.min()); nz=max(int(round((zt-z0)/st)),2); Vz=np.r_[np.linspace(z0,zt,nz+1),zt+np.arange(1,int(round(top/st))+1)*st]; nu,nv=len(U),len(Vz); over=np.maximum(Vz-zt,0)
    X=np.zeros((nv,nu,3)); X[...,:2]=P2[None]-N2[None]*over[:,None,None]; X[...,2]=np.minimum(Vz,zt)[:,None]; N=np.zeros((nv,nu,3)); up=Vz>zt+1e-9; ed=np.abs(Vz-zt)<1e-9; N[~up,:,:2]=N2; N[up,:,2]=1.; N[ed,:,2]=1.; N/=np.linalg.norm(N,axis=2,keepdims=True)
    UU,ZZ=np.meshgrid(U,Vz); o=seed*13.7; wu=fbm(UU+o,ZZ,0.,scale=.11,oct=4,seed=3)*.020; wz=fbm(UU+o,ZZ,7.,scale=.11,oct=4,seed=4)*.020; UW,ZW=UU+wu,ZZ+wz; ins=np.array(inside)[sg].astype(float)[None].repeat(nv,0)
    Hs=np.full(UU.shape,-1.); Dm=np.full(UU.shape,-9.); sid=np.zeros(UU.shape,np.int32); E=X+N*0; rel=lambda q,off:(fbm(q[...,0]+off[0],q[...,1]+off[1],q[...,2]+off[2],scale=.36,oct=6,seed=90)*.030+(ridged(q[...,0]+off[0],q[...,1]+off[1],q[...,2]+off[2],scale=.26,oct=6,seed=91)-.42)*.026+fbm(q[...,0]+off[0],q[...,1]+off[1],q[...,2]+off[2],scale=.05,oct=4,seed=92)*.0065)
    cor=[float(c) for c in S[1:-1]]; stones=lay(L,cor,zt,top,g)
    for k,q in enumerate(stones):
        kd=q[4]; Q=np.array(q[:4],float); lo,hi=Q.min(0)-.06,Q.max(0)+.06; a,b=np.searchsorted(U,(lo[0],hi[0])); c,d=np.searchsorted(Vz,(lo[1],hi[1]))
        if b-a<2 or d-c<2 or (hi[1]<np.min(zlo[a:b])): continue
        x,z=UW[c:d,a:b],ZW[c:d,a:b]; e=np.roll(Q,-1,0)-Q; l=np.linalg.norm(e,axis=1); w=[((x-Q[i,0])*-e[i,1]+(z-Q[i,1])*e[i,0])/max(l[i],1e-6) for i in range(4)]; kk=.028 if kd!='chip' else .016; dd=-kk*np.log(sum(np.exp(-np.clip(v,-.5,.5)/kk) for v in w)); gap=g.uniform(.010,.026) if kd!='chip' else .002; dd=dd-gap/2+kk*.55
        off=g.uniform(0,300,3); p=1-np.exp(-np.maximum(dd,0)/.017); boss=dict(corner=.012,big=.022,stone=g.uniform(.002,.024),cap=.006,chip=-.010)[kd]; t=np.clip(dd/.085,0,1); t=t*t*(3-2*t); uc,zc=Q.mean(0); h=g.normal(0,.0065)+p*.030+boss*t+g.normal(0,.030)*(x-uc)+g.normal(0,.030)*(z-zc)+rel(X[c:d,a:b],off)*(.25+.75*p)*(.75 if kd in('cap','corner') else 1.)*(1. if kd!='chip' else .4)
        h=np.where(dd>0,h,-.05+dd*1.5); m=(dd>Dm[c:d,a:b]) if kd!='chip' else (dd>0)&(h>Hs[c:d,a:b]); Hs[c:d,a:b][m]=h[m]; Dm[c:d,a:b][m]=dd[m]; sid[c:d,a:b][m]=k+1
    mo_=np.where(ins>0,.0285,.0065)+fbm(UU+o,ZZ,3.,scale=.55,oct=4,seed=11)*.022+fbm(UU+o,ZZ,5.,scale=.07,oct=4,seed=12)*.0075+fbm(UU+o,ZZ,5.,scale=.016,oct=2,seed=13)*.0018; diff=Hs-mo_; k_=.004; t=np.clip(.5+.5*diff/k_,0,1); h=mo_+(Hs-mo_)*t+k_*t*(1-t); h=np.where(ins>0,np.maximum(.30*h+.70*blur(h,1.3,mode='nearest'),blur(h,2.4,mode='nearest')-.0012),h); h-=.032                                                      # inside, forty coats of lime have filled the corners between stone and mortar
    F=X+N*h[...,None]; a=np.clip(diff/.030+.5,0,1); cav=np.clip((blur(h,4.,mode='nearest')-h)/.012*.5+.5,0,1)
    keep=(Vz[:,None]>=zlo[None]-st*1.01); i=np.arange(nu*nv).reshape(nv,nu); A,Bq,C,Dq=i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]; ok=keep[1:,:-1]&keep[1:,1:]; s=np.abs(h[:-1,:-1]-h[1:,1:])<=np.abs(h[:-1,1:]-h[1:,:-1]); f=np.concatenate([np.stack([A,Bq,C],-1)[s&ok],np.stack([A,C,Dq],-1)[s&ok],np.stack([A,Bq,Dq],-1)[~s&ok],np.stack([Bq,C,Dq],-1)[~s&ok]]).astype(np.uint32)
    v=F.reshape(-1,3).astype(np.float32); T=v[f]; fn=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); n=np.zeros((len(v),3)); [np.add.at(n,f[:,j],fn) for j in range(3)]; n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
    if (n.reshape(nv,nu,3)*N).sum(2).mean()<0: f=f[:,::-1].copy(); n=-n
    at=np.concatenate([n,a.reshape(-1,1),cav.reshape(-1,1),ins.reshape(-1,1)*0],1).astype(np.float32); o_=np.empty(f.size,np.uint32); r=np.zeros(1,np.float32); c=mo.simplify_with_attributes(o_,np.ascontiguousarray(f).reshape(-1).copy(),v,at.copy(),np.array([.0030]*3+[.0050,.0012,0.],np.float32),target_index_count=0,target_error=err,options=mo.SIMPLIFY_ERROR_ABSOLUTE,result_error=r); q=o_[:c].reshape(-1,3); u=np.unique(q); m=np.zeros(len(v),np.int64); m[u]=np.arange(len(u)); q2=m[q]
    seg=sg[(q%nu)].min(1); mi=np.array(inside)[np.minimum(seg,len(inside)-1)]
    print('%-9s stones %4d triangles %7d of %7d'%(name,len(stones),len(q),len(f)),'relief',np.percentile(h,[2,50,98]).round(3),flush=True); return dict(v=v[u],f=q2,n=n[u].astype(np.float32),a=a.ravel()[u].astype(np.float32),sid=sid.ravel()[u].astype(np.float32),cav=cav.ravel()[u].astype(np.float32),mi=mi.astype(np.int32))
if __name__=='__main__':
    out=sys.argv[1]; os.makedirs(out,exist_ok=True); W=walls()
    for i,n in enumerate(W):
        if len(sys.argv)<3 or n in sys.argv[2:]: np.savez(out+'/'+n+'.npz',**build(n,31+i))
