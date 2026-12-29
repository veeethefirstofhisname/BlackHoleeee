"""the furniture of the terrace: parasols, tables, chairs. Models look along +y, zero = the foot on the ground. Imported only inside of Blender"""
from st_lib import *; import st_things_kit as TK; from st_things_kit import MK,fil,rect,rot as rt,unit,frame,screw,bolt,rivet; import st_terrace_cloth as TC
CL=np.load(B+'geo/st_terrace_cloth.npz') if os.path.exists(B+'geo/st_terrace_cloth.npz') else None; Z_=np.array([0,0,1.]); X_=np.array([1.,0,0]); Y_=np.array([0,1.,0])
ORD=[]; MATS=[]
def names(D): ORD[:]=list(D); MATS[:]=[D[k] for k in ORD]
class I_:
    def __getattr__(s,n): return ORD.index(n)
I=I_()
def fin(c,name,K,sharp=38):
    """a kit becomes a part of the model c"""
    o=TK.put(c,name,K,MATS,sharp); q=o.data; print('  part %-24s %8d triangles'%(c.name+'.'+name,sum(len(p.vertices)-2 for p in q.polygons) if len(q.polygons)<9000 else int((np.array([p.loop_total for p in q.polygons])-2).sum())),flush=True); return o
def curve(P,n=24): return spl(P,n)
def normals(P,wrap=False):
    """normals of a net of points"""
    P=np.asarray(P,float); d0=np.gradient(P,axis=0); d1=(np.roll(P,-1,1)-np.roll(P,1,1)) if wrap else np.gradient(P,axis=1); return unit(np.cross(d1,d0))
def oval(w,t,k=20): x=np.arange(k)*2*np.pi/k; q=np.stack([w/2*np.cos(x),t/2*np.sin(x)],1); return q,unit(np.stack([np.cos(x)/w,np.sin(x)/t],1)),np.full(k,.6)
def looks(X,N): X=np.asarray(X,float); f=np.cross(X[:-1,1:]-X[:-1,:-1],X[1:,:-1]-X[:-1,:-1]); return (f*np.asarray(N,float)[:-1,:-1]).sum()>0      # does a net show its front to N?
def stitches(K,P,N,m,pitch=.0085,long=.0052,wide=.0011,high=.0007,every=1.):
    """a row of stitches along the points P that lie on a cloth with normals N"""
    P,N=np.asarray(P,float),np.asarray(N,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; s=np.arange(pitch/2,d[-1]-pitch/2,pitch); s=s+K.g.normal(0,.0003,len(s))
    if len(s)<1: return
    f=lambda u,Q:np.stack([np.interp(u,d,Q[:,i]) for i in range(3)],1); c,a,b,n=f(s,P),f(s-long/2,P),f(s+long/2,P),unit(f(s,N)); t=unit(b-a); w=np.cross(n,t)*wide/2; V=np.stack([a,c-w+n*high*.3,b,c+w+n*high*.3,c+n*high],1).reshape(-1,3); k=np.arange(len(s))[:,None,None]*5; Q=np.array([[0,1,4,4],[1,2,4,4],[2,3,4,4],[3,0,4,4]]); K.add(V,(Q[None]+k).reshape(-1,4),None,None,m,.5,.6,0.)
def ball(K,mid,r,n=16,m=0,**k):
    """an ellipsoid; r: three half axes"""
    r=np.broadcast_to(np.asarray(r,float),(3,)); h=max(n//2,6); a=np.linspace(-np.pi/2,np.pi/2,h+1); b=np.linspace(0,2*np.pi,n+1); U=np.stack([np.cos(a)[:,None]*np.cos(b),np.cos(a)[:,None]*np.sin(b),np.broadcast_to(np.sin(a)[:,None],(h+1,n+1))],-1); K.grid(U*r+np.asarray(mid),m=m,n=unit((U/r)).reshape(-1,3),**k)
def ribbon(K,P,N,w,m,off=.0008,c=.5,ww=0.,a=.5,uv0=0.):
    """a sewn band along P, w wide, lying off above and below the cloth"""
    P,N=np.asarray(P,float),np.asarray(N,float); t=unit(np.gradient(P,axis=0)); s=np.cross(N,t)*w/2; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    for sg in(1,-1): X=np.stack([P-s*1.0+N*sg*off*.4,P-s*.86+N*sg*off,P+s*.86+N*sg*off,P+s+N*sg*off*.4],0); uv=np.stack([np.broadcast_to(d,(4,len(d))),np.broadcast_to((np.array([0,.07,.93,1])*w)[:,None],(4,len(d)))],-1)+uv0; K.grid(X,uv,m,a,c,ww,flip=sg>0)
# ================================================================ parasols
def parasol(c,k,rim,wood=True,mat='canopy'):
    """k: which canopy of st_terrace_cloth.py; rim: height of its rim; wood: ribs of ash and a varnished pole, otherwise steel and ivory paint"""
    q=TC.rib(k); P=CL[k+'__P'].astype(float); UV=CL[k+'__UV'].astype(float); hub,tip,L=CL[k+'__hub'].astype(float),CL[k+'__tip'].astype(float),float(CL[k+'__L']); shut='ang' in q; NC,NR,NV=TC.NC,TC.NR,TC.NV; N=8*NC; P=P+[0,0,rim]; seed=q['seed']; g=np.random.default_rng(seed+90); T=lambda X:TC.tilted(k,X)+[0,0,rim]; up=rt(Y_,q['tilt'][0])@Z_ if 'tilt' in q else Z_
    # ---- the cloth
    K=MK(seed); Nn=normals(P,True); Nn=Nn if (Nn[4]@up).mean()>0 or shut else -Nn
    if shut and (Nn[NR//2]*P[NR//2]*[1,1,0]).sum()<0: Nn=-Nn
    mi=I.canopy if mat=='canopy' else I.canopy2; cols=lambda p:(np.arange(NC+1)+p*NC)%N; s=np.linspace(-1,1,NC+1); seam=np.exp(-((1-np.abs(s))*NC/2/1.4)**2)
    def sheet(X,Nx,uv,cav,wet,a): K.grid(X,uv,mi,a,cav,wet,flip=not looks(X,Nx),n=Nx.reshape(-1,3))
    al=g.uniform(0,1,8)
    for p in range(8): j=cols(p); t=np.linspace(0,1,NR+1); wet=np.clip(np.exp(-t/.10)*.8+np.exp(-(1-t)/.05)*.5,0,1); e2=np.r_[np.arange(0,NR,2 if shut else 3),NR]; sheet(P[e2][:,j],Nn[e2][:,j],UV[e2,p],(.5-.34*np.repeat(seam[None],NR+1,0)*np.clip(t*3,0,1)[:,None])[e2],np.repeat(wet[:,None],NC+1,1)[e2],al[p])
    from scipy.interpolate import CubicSpline
    V=P[NR:]; Vw=np.concatenate([V,V[:,:1]],1); f=CubicSpline(np.arange(N+1),Vw,axis=1,bc_type='periodic'); M=2; Vf=f(np.arange(N*M)/M); u_=UV[NR:]; nv=NV+1; D=np.zeros(N*M); uf=np.zeros((nv,8,NC*M+1,2)); e_=np.arange(NC*M+1)/M
    for p in range(8):
        for r in range(nv): uf[r,p,:,0]=np.interp(e_,np.arange(NC+1),u_[r,p,:,0]); uf[r,p,:,1]=np.interp(e_,np.arange(NC+1),u_[r,p,:,1])
        x=(np.arange(NC*M)/(NC*M)*8)%1; D[(np.arange(NC*M)+p*NC*M)]=.77+.23*np.sqrt(np.clip(1-(2*x-1)**2,0,1))**.8
    row=np.linspace(0,1,nv)[:,None]*D[None]*(nv-1); r0=np.minimum(row.astype(int),nv-2); fr=row-r0; cc=np.arange(N*M)[None]; W=Vf[r0,cc]*(1-fr)[...,None]+Vf[r0+1,cc]*fr[...,None]; Wn=normals(W,True); Wn=Wn if (Wn*np.stack([W[...,0]-0,W[...,1],0*W[...,0]],-1)).sum()>0 else -Wn
    for p in range(8):
        j=(np.arange(NC*M+1)+p*NC*M)%(N*M); uv=uf[:,p].copy(); y0,y1=uf[0,p,:,1],uf[-1,p,:,1]; uv[...,1]=y0+(y1-y0)*np.linspace(0,1,nv)[:,None]*D[j]; e2=np.r_[np.arange(0,nv-1,3),nv-1]; sheet(W[e2][:,j],Wn[e2][:,j],uv[e2],(np.where(np.linspace(0,1,nv)[:,None]<.02,.22,.5)*np.ones(NC*M+1))[e2],(np.linspace(.1,1,nv)[:,None]*np.ones(NC*M+1))[e2],al[p])
    # hem: a tape folded round the edge, stitched through
    E=np.concatenate([W[-1],W[-1][:1]]); En=np.concatenate([Wn[-1],Wn[-1][:1]]); U_=np.concatenate([W[-2],W[-2][:1]]); w=unit(U_-E); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(E,axis=0),axis=1))]; h=.013
    X=np.stack([E+w*h+En*.0009,E+w*.0006+En*.0012,E-w*.0006,E+w*.0006-En*.0012,E+w*h-En*.0009]); K.grid(X,np.stack([np.broadcast_to(d,(5,len(d))),np.broadcast_to(np.array([h,.001,0,.001,h])[:,None],(5,len(d)))],-1),I.tape,.5,.5,.6,flip=np.cross(X[1,1]-X[1,0],X[0,0]-X[1,0])@En[0]<0)
    for sg in(1,-1): stitches(K,E+w*.0105+En*sg*.0013,En*sg,I.thread,.0160,.0100)
    rimP=np.concatenate([P[NR],P[NR][:1]]); q_=np.concatenate([Wn[0],Wn[0][:1]])[::M]; dn=unit(np.concatenate([P[NR+1],P[NR+1][:1]])-rimP)
    for o in(.005,.011): stitches(K,rimP+dn*o+q_*.0009,q_,I.thread,.0150,.0095); stitches(K,rimP+dn*o-q_*.0009,-q_,I.thread,.0125,.0080) if o>.01 else None
    fin(c,'cloth',K,sharp=180)
    # ---- bands under the seams, pockets at the tips, cap over the hub
    K=MK(seed+1); rb=[(i*NC+NC)%N for i in range(8)]
    for i,j in enumerate(rb):
        S=P[:NR+1,j]; n=unit(Nn[:NR+1,j]); n=np.where(((n*S*[1,1,0]).sum(1)<0)[:,None],-n,n) if shut else n; S_=S-n*.0016; r_=slice(1,None); ribbon(K,S_[r_],n[r_],.009 if shut else .030,I.tape,.0006,.42,.3); t=unit(np.gradient(S,axis=0)); sd=np.cross(n,t)
        for o in(() if shut else(-.0118,.0118)): stitches(K,(S_+sd*o-n*.0008)[2:],-n[2:],I.thread,.0165,.0105)
        for o in(-.004,.004): stitches(K,(S+sd*o+n*.0007)[2:],n[2:],I.thread,.0190,.0120)
        e=S[-1]; a=t[-1]; n0=n[-1]; b=sd[-1]; X=[]                                       # the pocket holds the end of the rib from below
        for u in np.linspace(-.052,.004,6): X.append([e+a*u+b*y-n0*z for y,z in(np.array([(-.024,.0022),(-.017,.004),(-.0125,.013+.006*(u<-.045)),(-.007,.0205+.003*(u<-.045)),(.007,.0205+.003*(u<-.045)),(.0125,.013+.006*(u<-.045)),(.017,.004),(.024,.0022)])*([.6,.8] if shut else [1.,1.]))])
        X=np.array(X); K.grid(X,m=I.tape,c=.45,w=.5,flip=np.cross(X[0,4]-X[0,3],X[1,3]-X[0,3])@n0>0); K.grid(np.stack([X[-1],np.broadcast_to(e+a*.004-n0*.006,X[-1].shape)]),m=I.tape,c=.35,w=.5,flip=np.cross(X[0,4]-X[0,3],X[1,3]-X[0,3])@n0>0)
        for y in(() if shut else(-.0205,.0205)): stitches(K,np.array([e+a*u+b*y-n0*.0042 for u in(-.05,0)]),np.array([-n0,-n0]),I.thread)
    top=np.array([0,0,q['h']]); zz=.012; m_=9; th=np.linspace(0,2*np.pi,65); X=[]; ou=0. if not shut else 1.
    for rr in np.linspace(.018,.155,m_): z=(q['h']-(q['h']/(q['R']-q['r0']))*(rr-q['r0'])+zz) if not shut else q['h']+.020-(max(rr-.05,0)*3.); r2=rr if not shut else .018+min(rr,.062)+max(rr-.062,0)*.33; X.append(np.stack([r2*np.cos(th),r2*np.sin(th),np.full(65,z)+.0035*np.cos(8*th-np.pi)*rr/.155+(.002*np.sin(17*th))*rr/.155],1))
    X.append(X[-1]*[1.02,1.02,1]-[0,0,.022]); X=np.array(X); X=T(X); K.grid(X,np.stack([np.broadcast_to(th*.1,X.shape[:2]),np.broadcast_to(np.linspace(0,.17,len(X))[:,None],X.shape[:2])],-1),mi,.3,.5,.8,flip=np.cross(X[2,1]-X[2,0],X[3,0]-X[2,0])@up<0); ribbon(K,X[-1]+up*.004,normals(X)[-1],.010,I.tape); stitches(K,X[-2]+np.array([0,0,-.004]),unit(X[-2]*[1,1,0]),I.thread)
    if shut:                                                                             # the strap hangs loose from the hem
        j=rb[2]; e=P[NR+3,j]; o=unit(e*[1,1,0]); S=np.array([e+o*(.004+.018*math.sin(u*2.6))-Z_*u*.46+np.cross(Z_,o)*.030*math.sin(u*4.) for u in np.linspace(0,1,26)]); tw=[rt(Z_,28*math.sin(u*3.2))@o for u in np.linspace(0,1,26)]; ribbon(K,S,np.array(tw),.028,I.tape,.0010,.5,.6); [stitches(K,S+np.cross(np.array(tw),-Z_)*y+np.array(tw)*sg*.0012,np.array(tw)*sg,I.thread) for y in(-.0115,.0115) for sg in(1,-1)]; K.box(S[-3]+np.array(tw)[-3]*.002,(.034,.005,.024),frame(np.array(tw)[-3],X_)[:,[0,2,1]],.0015,I.steel)
    fin(c,'bands',K,sharp=60)
    # ---- frame
    K=MK(seed+2); RM,PM=(I.ash,I.pole) if wood else (I.grey,I.ivory); rp=.0235 if wood else .0205; hh=q['h']; zh=hh-.012; w_,t_=(.010,.013) if shut else (.017,.022) if wood else (.010,.015); prof=rect(w_,t_,.0035 if wood else .0015); f0=.50; ax=lambda z,x=0.,y=0.:T(np.array([[x,y,z]]))[0]
    ub=np.array([0,0,1.]); rz=.0
    for i in range(8):
        a,b=hub[i],tip[i]; d=unit(b-a); o=unit(np.array([a[0],a[1],0])); n=unit(ub-d*(ub@d)) if not shut else unit(o-d*(o@d)); dn_=n*(t_/2+(.0075 if shut else .0032)); A,B_=a+d*.004-dn_,b-d*.002-dn_
        if shut: A,B_=a-dn_,b-dn_
        S=np.array([A+(B_-A)*u for u in(0,.25,.5,.8,1.)]); K.sweep(prof,T(S),up=rt(Y_,q['tilt'][0])@n if 'tilt' in q else n,m=RM,size=[1,1,1,.9,.72],cap=.0015)
        mp=A+(B_-A)*f0; sd=np.cross(d,n)                                                  # strut from the runner to the middle of the rib
        rn=np.array([o[0]*.047,o[1]*.047,rz_:=((mp[2]-math.sqrt(max(.735**2-(np.hypot(*mp[:2])-.047)**2,1e-6))) if shut else -.105)]); sp=T(np.array([rn,mp-n*.020])); K.sweep(rect(.012,.018,.003) if wood else rect(.007,.013,.0012),sp,up=np.cross(unit(sp[1]-sp[0]),np.cross(up,sp[1]-sp[0])),m=RM,cap=.0015)
        for y in(() if shut else(-1,1)): c0=mp+sd*y*(w_/2+.0010)-n*.010 if shut else mp+sd*y*(w_/2+.0016)-n*.010; R=np.stack([d,sd,n],1); R=(rt(Y_,q['tilt'][0])@R) if 'tilt' in q else R; K.box(T(c0[None])[0],(.018,.0016,.016) if shut else (.026,.0022,.042),R,.0008,I.steel if wood else I.grey); K.many(T((c0+sd*y*.0012-n*.012)[None]),(R[:,1]*y)[None],rivet(.0042,.0022,6,I.steel)); shut or K.many(T((c0+sd*y*.0012+n*.008)[None]),(R[:,1]*y)[None],rivet(.0036,.0018,6,I.steel))
        if not shut: K.cyl(T((mp-sd*(w_/2+.002)-n*.022)[None])[0],T((mp+sd*(w_/2+.002)-n*.022)[None])[0],.0028,8,m=I.steel)
        if i==0: rz=rz_
    lt=lambda z0,pr,m,n=40,**k:K.lathe(ax(z0),up,pr,n,m,**k)
    for z,r_,h_ in((zh-.028,.052,.046),(rz-.022,.054,.050)):                              # crown and runner: turned rings with slots, a wire holds the ribs
        lt(z,[(0,rp+.001),(0,r_-.006),(.004,r_),(h_*.32,r_),(h_*.38,r_-.006),(h_*.62,r_-.006),(h_*.68,r_),(h_-.004,r_),(h_,r_-.006),(h_,rp+.001)],PM if wood else I.ivory,28,r=.0); a=np.linspace(0,2*np.pi,33)[:-1]; K.tube(T(np.stack([(r_-.004)*np.cos(a),(r_-.004)*np.sin(a),np.full(32,z+h_/2)],1)),.0017,5,I.steel,close=True)
    zj=-.62; zt=hh+.045                                                                   # the pole: below the joint upright, above it leans
    if 'tilt' in q:
        K.cyl((0,0,.015),(0,0,rim+zj-.03),rp,24,m=PM); K.cyl(ax(zj+.03),ax(zt),rp,24,m=PM); K.lathe((0,0,rim+zj-.085),Z_,[(0,rp),(0,rp+.005),(.060,rp+.005),(.060,0)],28,I.brass if wood else I.steel,.0015); lt(zj+.015,[(0,0),(0,rp+.005),(.060,rp+.005),(.060,rp)],I.brass if wood else I.steel,28,r=.0015); K.cyl((-.012,0,rim+zj),(.012,0,rim+zj),.024,28,m=I.steel); [K.box((x,0,rim+zj+dz),(.005,.030,.048),None,.002,I.steel) for x in(-.0165,.0165) for dz in(-.012,.014)]; K.cyl((-.028,0,rim+zj),(.028,0,rim+zj),.006,14,m=I.steel); K.lathe((.028,0,rim+zj),X_,[(0,0),(0,.013),(.012,.015),(.016,.011),(.016,0)],20,I.black,.002)
    else:
        K.cyl((0,0,.015),(0,0,1.18),rp,24,m=PM); K.cyl((0,0,1.18),ax(zt),rp,24,m=PM); K.lathe((0,0,1.10),Z_,[(0,rp),(0,rp+.0028),(.004,rp+.0045),(.012,rp+.0030),(.150,rp+.0030),(.158,rp+.0045),(.162,rp+.0028),(.162,rp)],22,I.brass if wood else I.steel,.001); [K.many([(0,-(rp+.003),z)],[(0,-1,0)],screw(.0036,I.brass if wood else I.steel)) for z in(1.125,1.235)]
    if wood: lt(zt-.002,[(0,0),(0,rp+.006),(.006,rp+.008),(.012,rp+.004),(.016,.012),(.022,.011),(.030,.021),(.044,.028),(.060,.026),(.074,.016),(.082,.006),(.085,0)],I.pole,22,r=.002)
    else: lt(zt-.002,[(0,0),(0,rp+.004),(.020,rp+.004),(.030,rp-.002),(.052,.010),(.060,.004),(.062,0)],I.black,28,r=.002)
    # a pin below the runner, with ring and chain; the cord goes over a small pulley down to its cleat
    zp=rz-.030; pa,pb=ax(zp,-.040),ax(zp,.034); K.cyl(pa,pb,.0036,12,m=I.steel); a=np.linspace(0,2*np.pi,25)[:-1]; K.tube(T(np.stack([-.040-.011+.011*np.cos(a),0*a,zp+.011*np.sin(a)],1)),.0013,6,I.steel,close=True)
    ch=T(np.array([[-.052-.01*math.sin(u*3.1),.004*math.sin(u*6),zp-.012-.15*u] for u in np.linspace(0,1,14)])); ch[-1]=ax(zp-.17,-rp-.001); K.tube(spl(ch,20),.0011,4,I.steel)
    if wood:
        x=rp+.010; z1=1.42-rim; cl=T(np.array([[.012,x+.016,rz-.02],[.010,x+.010,rz-.3],[.008,x+.004,(rz+z1)/2],[.004,x+.002,z1+.10],[0,x+.004,z1+.02]])) if not shut else np.array([[.012,x+.016,rim+rz-.02],[.02,x+.03,rim+rz-.07],[0,x+.004,rim+rz-.12]]); zc=rim+z1 if not shut else rim+rz-.14; zc=min(zc,rim+rz-.14)
        cl[-1]=(0,x+.004,zc+.02); K.tube(spl(cl,30),.0028,8,I.tape); K.box((0,rp+.004,zc),(.012,.010,.060),None,.002,I.brass); K.tube(spl([(0,rp+.012,zc-.050),(0,rp+.022,zc-.030),(0,rp+.018,zc),(0,rp+.022,zc+.030),(0,rp+.012,zc+.050)],14),.0042,10,I.brass)
        for j in range(5): t=np.linspace(0,1,14); K.tube(np.stack([.0105*np.sin(2*np.pi*t)*(1+.1*j),rp+.017+.003*np.cos(2*np.pi*t)+.0008*j,zc+.030*np.cos(np.pi*t*2)*(1-.05*j)],1),.0027,5,I.tape,close=True)
        t=np.linspace(0,1,24); K.tube(np.stack([.008+.016*np.sin(t*np.pi),rp+.020+.010*np.sin(t*np.pi),zc-.02-.13*np.sin(np.pi*t)],1),.0027,6,I.tape)
    else:                                                                                 # a crank
        zc=1.36; K.box((0,-rp-.012,zc),(.052,.052,.105),None,.007,I.ivory); K.cyl((0,-rp-.038,zc),(0,-rp-.060,zc),.010,20,m=I.black); K.sweep(rect(.016,.006,.002),[(0,-rp-.062,zc),(.05,-rp-.066,zc-.045),(.075,-rp-.070,zc-.068)],up=(0,-1,0),m=I.black); K.lathe((.075,-rp-.072,zc-.068),(0,-1,0),[(0,0),(0,.010),(.006,.012),(.034,.013),(.044,.010),(.047,0)],20,I.black,.002)
    fin(c,'frame',K)
def foot(c):
    """a round foot of granite with a tube, a star screw and a handle"""
    K=MK(61); R,h=.212,.088; K.lathe((0,0,0),Z_,[(0,0),(0,R-.004),(.006,R),(h-.016,R),(h-.006,R-.005),(h,R-.018),(h,0)],96,I.stone,.004,a=.4); K.lathe((0,0,h-.001),Z_,[(0,0),(0,.066),(.004,.066),(.006,.036),(.200,.034),(.200,.0268),(.02,.0268)],40,I.grey,.001); [K.many([(.052*math.cos(a),.052*math.sin(a),h+.003)],[Z_],bolt(.0085,.006,I.steel)) for a in np.arange(4)*np.pi/2+.4]
    z=h+.150; K.cyl((0,.030,z),(0,.052,z),.0095,16,m=I.grey); K.cyl((0,.052,z),(0,.072,z),.0042,12,m=I.steel); a=np.linspace(0,2*np.pi,61)[:-1]; r=.021+.0045*np.cos(5*a); q=np.stack([r*np.cos(a),r*np.sin(a)],1); K.plate(q,.014,(0,.086,z),X_,Z_,m=I.black,r=.003) if 0 else K.plate(q,.014,(0,.072,z),(-1,0,0),Z_,m=I.black,r=.003)
    P=bend([(-.075,-.10,h-.004),(-.075,-.10,h+.034),(-.060,-.10,h+.050),(.060,-.10,h+.050),(.075,-.10,h+.034),(.075,-.10,h-.004)],.022,6); K.tube(P,.0062,12,I.grey); [K.lathe((x,-.10,h-.001),Z_,[(0,.016),(.003,.015),(.004,.007)],20,I.grey) for x in(-.075,.075)]; fin(c,'foot',K)
# ================================================================ tables
def table(c,i):
    """round table, 75 cm: three legs of cast iron with claws around the pole of the parasol, top of enamelled sheet with a rolled rim. Its top is .74 above the ground"""
    K=MK(70+i); R=.375; zt=.740; K.lathe((0,0,zt-.004),Z_,[(0,.0285),(.004,.0285),(.004,R-.012),(.0036,R-.004)],120,I.top,.001,a=.3+.4*(i%2)); K.lathe((0,0,zt-.005),Z_,[(0,R-.004),(-.001,.0285)],96,I.cast); a=np.linspace(0,2*np.pi,145)[:-1]; K.tube(np.stack([(R-.002)*np.cos(a),(R-.002)*np.sin(a),np.full(144,zt-.0065)],1),.0088,14,I.rim if i%2==0 else I.top,close=True,c=.62)
    K.lathe((0,0,zt-.028),Z_,[(0,R-.020),(.026,R-.018)],96,I.cast); K.lathe((0,0,zt-.028),Z_,[(.026,R-.0215),(0,R-.0225)],96,I.cast); K.lathe((0,0,zt-.004),Z_,[(0,.0275),(.0075,.0275),(.0085,.031),(.0085,.040),(.0045,.043),(.004,.043)],40,I.brass if i%2==0 else I.rim,.001)
    n=40
    for z,r,h in((.690,.118,.026),(.400,.108,.022)): K.lathe((0,0,z),Z_,[(0,r-.016),(0,r-.004),(h*.3,r),(h*.7,r),(h,r-.004),(h,r-.016),(0,r-.016)],72,I.cast,.002)
    for j in range(3):
        a=j*2*np.pi/3; o=np.array([math.cos(a),math.sin(a),0]); sd=np.cross(Z_,o); S=curve([(.300,.712),(.215,.690),(.150,.610),(.116,.500),(.108,.405),(.122,.300),(.172,.185),(.240,.095),(.292,.045),(.325,.026)],n); C=S[:,:1]*o+S[:,1:]*Z_; sz=np.interp(np.linspace(0,1,n),[0,.15,.5,.8,1.],[.62,1.,.82,1.05,.95]); K.sweep(oval(.022,.038),C,up=np.cross(sd,unit(np.gradient(C,axis=0))),m=I.cast,size=sz)
        K.box(o*.290+Z_*.7135,(.080,.030,.007),np.stack([o,sd,Z_],1),.002,I.cast); [K.many([o*r+Z_*.7098],[-Z_],bolt(.0065,.0045,I.steel)) for r in(.268,.318)]
        for y,r_,l_ in((0,.0165,.040),(-.018,.0125,.031),(.018,.0125,.031)): K.push(np.stack([unit(o+sd*y*9),np.cross(Z_,unit(o+sd*y*9)),Z_],1),o*.330+sd*y+Z_*.0155); ball(K,(l_*.35,0,0),(l_,r_*.72,.0155),18,I.cast,c=.72); ball(K,(l_*1.05,0,-.004),(.014,r_*.45,.0105),12,I.cast,c=.85); K.pop()
        ball(K,o*.318+Z_*.026,(.030,.026,.022),18,I.cast)
        t=np.linspace(0,1,34); q=t*2.35*np.pi; r=.040*(1-.80*t); X=np.stack([.172-(r*np.cos(q)-.0)+.0,.560-.060+r*np.sin(q)],1); X=X-X[0]+[.128,.548]; K.sweep(oval(.012,.013,12),X[:,:1]*o+X[:,1:]*Z_,up=sd,m=I.cast,size=np.linspace(1.1,.75,34)); ball(K,X[-1,0]*o+X[-1,1]*Z_,.011,12,I.cast)
    fin(c,'table',K)
def tablecloth(c,k,mat='check'):
    from scipy.ndimage import gaussian_filter,zoom
    P=CL[k+'__P'].astype(float); UV=CL[k+'__UV'].astype(float); m_=int(len(P)*1.45)|1; up_=lambda X:np.stack([zoom(X[...,j],m_/len(X),order=3,mode='nearest',grid_mode=False) for j in range(X.shape[-1])],-1); flat=(np.hypot(P[...,0],P[...,1])<.34)[...,None]; P=up_(np.where(flat,P,np.stack([gaussian_filter(P[...,j],.9,mode='nearest') for j in range(3)],-1))); UV=np.stack(np.meshgrid(*[np.linspace(0,UV.max(),m_)]*2),-1)
    r=np.hypot(P[...,0],P[...,1]); a=np.stack([r-.373,P[...,2]+.0065],-1); d=np.linalg.norm(a,axis=-1); out=(d<.0104)&(r>.36); a=a/np.maximum(d,1e-6)[...,None]*.0104; r2=np.where(out,.373+a[...,0],r); P[...,0]*=r2/np.maximum(r,1e-6); P[...,1]*=r2/np.maximum(r,1e-6); P[...,2]=np.where(out,-.0065+a[...,1],P[...,2]); P[...,2]=np.where((r<.372),np.maximum(P[...,2],.0025),P[...,2])                # smooth over the rolled rim
    K=MK(80); n=normals(P); n=n if n[len(P)//2,40]@Z_>0 else -n; r=np.hypot(P[...,0],P[...,1]); i=I.__getattr__(mat); q=P+Z_*.7415; keep=(r[1:,1:]>.040)&(r[:-1,:-1]>.040); s=UV.max(); e=np.minimum(np.minimum(UV[...,0],s-UV[...,0]),np.minimum(UV[...,1],s-UV[...,1])); nn=len(P); a=np.arange((nn-1)**2); ro,b=divmod(a,nn-1); f=ro*nn+b; Q=np.stack([f,f+1,f+nn+1,f+nn],1)[keep.ravel()]; fl=looks(q,n); Q=Q if fl else Q[:,::-1]; K.add(q.reshape(-1,3),Q,n.reshape(-1,3),UV.reshape(-1,2),i,.5,.5,np.clip(1-e/.03,0,1).ravel()*.3)
    lp=np.concatenate([q[0],q[1:,-1],q[-1,-2::-1],q[-2::-1,0]]); ln=np.concatenate([n[0],n[1:,-1],n[-1,-2::-1],n[-2::-1,0]]); ctr=np.concatenate([q[1],q[1:,-2],q[-2,-2::-1],q[-2::-1,1]]); w=unit(ctr-lp); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(lp,axis=0),axis=1))]; h=.010
    X=np.stack([lp+w*h+ln*.0006,lp+w*.001+ln*.0010,lp-w*.0005,lp+w*.001-ln*.0010,lp+w*h-ln*.0006]); K.grid(X,np.stack([np.broadcast_to(d,(5,len(d))),np.broadcast_to(np.array([.01,.001,0,.001,.01])[:,None],(5,len(d)))],-1),i,.35,.5,.3,flip=np.cross(X[1,1]-X[1,0],X[0,0]-X[1,0])@ln[0]<0); stitches(K,lp+w*.0085+ln*.0008,ln,I.thread,.007,.0045,.0008,.0004); t=np.linspace(0,2*np.pi,49); K.grid(np.stack([np.stack([rr*np.cos(t),rr*np.sin(t),np.full(49,z)],1) for rr,z in((.0275,.7437),(.034,.7444),(.047,.7443),(.053,.7432))]),m=i,flip=False)
    for a in(.5,2.6,4.3): o=np.array([math.cos(a),math.sin(a),0]); sd=np.cross(Z_,o); S=np.array([o*x+Z_*z for x,z in((.340,.7455),(.372,.7462),(.3865,.741),(.3870,.728),(.380,.7125),(.360,.7105),(.345,.712))]); K.sweep(rect(.016,.0014,.0005),spl(S,20),up=np.cross(sd,unit(np.gradient(spl(S,20),axis=0))),m=I.steel)      # clips hold it against the wind
    fin(c,'cloth',K,sharp=120)
# ================================================================ chairs
FR=[(.232,.010),(.030,.330),(-.060,.452),(-.150,.590),(-.212,.735),(-.255,.838)]            # frame that carries the back: front foot to top (y,z)
def yz(P,x): return np.array([[x,y,z] for y,z in P])
def chair(c,kind,i):
    """folding chair of the garden inns: flat iron, six slats and one at the front edge, three in the back. The seat is .46 above the ground"""
    K=MK(100+i); wood=dict(new='honey',old='honey2',grey='grey_wood')[kind]; wm=I.__getattr__(wood); fe=I.iron if kind!='grey' else I.iron2; bar=rect(.0215,.0058,.0014); g=K.g; F=np.array(FR); A=np.concatenate([np.linspace(F[0],F[1],6)[:-1],spl(F[1:],18)]); bow=lambda z:np.interp(z,[.45,.85],[0,.004])
    for sg in(-1,1):
        x=sg*.2215; K.sweep(bar,yz(A,x),up=X_,m=fe); S=np.array([(-.272,.010),(-.03,.262),(.166,.418),(.186,.424)]); S=bend([np.r_[p,0] for p in S],.03,5)[:,:2]; K.sweep(bar,yz(S,sg*.2075),up=X_,m=fe); K.sweep(bar,yz([(.192,.4305),(.02,.4290),(-.180,.4305)],sg*.1925),up=X_,m=fe)        # back frame, front frame, iron under the seat
        for y,z,x0,x1 in((float(np.interp(.4295,A[:,1],A[:,0])),.4295,.190,.226),(.0385,.3166,.2045,.226),(.181,.4235,.190,.2115)):
            K.cyl((sg*x0,y,z),(sg*x1,y,z),.0036,12,m=fe); K.many([(sg*x1,y,z)],[(sg,0,0)],rivet(.0068,.0034,12,fe)); K.many([(sg*x0,y,z)],[(-sg,0,0)],rivet(.0062,.0028,10,fe))
        for y in(.2325,-.2725): t=unit(np.array([0,-.55 if y>0 else .55,.8])); K.box((sg*(.2215 if y>0 else .2075),y,.0028),(.026,.040,.0044),None,.0014,fe); K.box((sg*(.2215 if y>0 else .2075),y,.0062),(.022,.032,.003),None,.0013,fe)
    for y,z,x in((.158,.1255,.2215),(-.185,.1005,.2075)): K.cyl((-x,y,z),(x,y,z),.0048,14,m=fe); [K.many([(s*x,y,z)],[(s,0,0)],rivet(.0062,.0028,10,fe)) for s in(-1,1)]                  # rods between the feet
    def slat(y,z,w,t,L,R,wear,bend_=0.,dy=0.):
        """a board with a round back, its grain along x"""
        n=9; X=np.linspace(-L/2,L/2,n); p=np.stack([X,0*X,0*X],1); p[:,2]-=bend_*(1-(2*X/L)**2); K.push(R,(0,y,z)); h=[(-w/2,-t/2),(w/2,-t/2),(w/2,t/2-.0035),(w/2-.008,t/2-.0006),(0,t/2),(-w/2+.008,t/2-.0006),(-w/2,t/2-.0035)]; pr=fil(h,[.0025,.0025,.004,.012,.03,.012,.004],3); k0=len(K.L); K.sweep(pr,p,up=Z_,m=wm,cap=.0022,a=g.random()); 
        v,q_,nn,uv,m,a,cc,ww,tc=K.L[k0]; k=len(pr[0]); u=np.repeat(X/L*2,k); mid=np.exp(-(u/.62)**2)*wear*(np.tile(pr[0][:,1],n)>0); K.L[k0]=(v,q_,nn,uv,m,a,np.clip(cc*.75+.13+.30*mid,0,1),np.maximum(ww,mid),tc)
        [K.many([(s*xs,0,t/2-.0004)],[Z_],screw(.0042,I.steel if kind=='new' else fe)) for s in(-1,1) for xs in((L/2-.0188 if L<.44 else L/2-.0085),)]; K.pop()
    ys=np.linspace(.170,-.166,7)
    for j,y in enumerate(ys): slat(y,.4500+.0045*abs(y/.17)**2*1.+g.normal(0,.0005),.0445,.0170,.4225,rt(Z_,g.normal(0,.25))@rt(X_,-4.*y/.17),(.35,.8,1.,1.,.9,.6,.3)[j])
    slat(.2085,.4465,.026,.018,.4225,rt(X_,-24.),.7)
    for z in(.625,.708,.791):
        y=float(np.interp(z,A[:,1],A[:,0])); y2=float(np.interp(z+.01,A[:,1],A[:,0])); t=unit(np.array([0,y2-y,.01])); n=np.cross(X_,t); n=n if n[1]>0 else -n; R=np.stack([X_,np.cross(n,X_),n],1); p=np.array([0,y,z])+n*(.0108+.0072); slat(p[1],p[2],.058,.0140,.4640,R,.55,.0)
    fin(c,'chair',K)
def cushion(c,i):
    """a flat pad with piping and four buttons, tied to the back with ribbons"""
    K=MK(130+i); n=41; u=np.linspace(-1,1,n); U,V=np.meshgrid(u,u); W=.196; f=lambda q:np.sign(q)*np.abs(q); sup=(np.abs(U)**7+np.abs(V)**7)**(1/7.); k=np.maximum(np.abs(U),np.abs(V))/np.maximum(sup,1e-6); X=U*W*k*.995; Y=V*W*k*.97; h=.0165*np.clip(1-np.maximum(np.abs(U),np.abs(V))**5,0,1)**.55
    for a in(-.45,.45):
        for b in(-.45,.45): h=h-.0085*np.exp(-((U-a)**2+(V-b)**2)/.012)
    wr=.0009*np.sin(U*23+3*np.sin(V*5))*np.abs(V)+.0008*np.sin(V*19+2*np.sin(U*6))
    top=np.stack([X,Y,.0135+h+wr],-1); bot=np.stack([X,Y,.0135-np.minimum(h*.75,.0125)],-1); uv=np.stack([X,Y],-1); K.grid(top,uv,I.cushion,.5,.5+.0*U,.4*(np.hypot(U,V)<.7)); K.grid(bot,uv,I.cushion,.4,flip=True); a=np.concatenate([np.stack([X[0],Y[0]],1),np.stack([X[1:,-1],Y[1:,-1]],1),np.stack([X[-1,-2::-1],Y[-1,-2::-1]],1),np.stack([X[-2:0:-1,0],Y[-2:0:-1,0]],1)]); K.tube(np.c_[a,np.full(len(a),.0135)],.0034,8,I.cushion,close=True,a=.75)
    for a in(-.45,.45):
        for b in(-.45,.45): j=np.argmin((U-a)**2+(V-b)**2); ball(K,top.reshape(-1,3)[j]+[0,0,.0015],(.0075,.0075,.0032),12,I.cushion,a=.8)
    for s in(-1,1):
        for e in(-1,1): p=np.array([s*.186,-.186,.013]); K.tube(spl([p,p+[s*.012,-.020,.004+.004*e],p+[s*.030,-.030+.012*e,-.02],p+[s*.034,-.028+.018*e,-.075-.03*(e>0)]],14),.0022,6,I.tape)
    fin(c,'cushion',K,sharp=60)
def shawl(c):
    P=CL['shawl__P'].astype(float); UV=CL['shawl__UV'].astype(float); K=MK(140); F=np.array(FR)[1:]; top=int(np.argmax(P[:,P.shape[1]//2,2])); mid=P[:,P.shape[1]//2]; end=int(np.flatnonzero((np.arange(len(P))<top)|(mid[:,2]>.497))[-1])+1; P=P[:end].copy(); UV=UV[:end]
    from scipy.ndimage import gaussian_filter
    fy=np.interp(P[...,2],F[:,1],F[:,0]); w=np.clip((np.arange(end)-top)/5.,0,1)[:,None]; P[...,1]=np.maximum(P[...,1],P[...,1]*(1-w)+w*(fy+.031+.0045*(1+np.sin(P[...,0]*62+P[...,2]*6+1.)*np.sin(P[...,0]*23)))); P[top:,:,1]=gaussian_filter(P[top:,:,1],1.2,mode='nearest')          # in front it lies on the slats and ends above the seat
    n=normals(P); nv,nu=P.shape[:2]; K.grid(P,UV,I.wool,.5,.5,0.,n=n.reshape(-1,3),flip=not looks(P,n)); g=K.g
    for r,s in((0,-1),(nv-1,1)):
        for j in np.linspace(0,nu-1,58): i=int(j); p=P[r,i]*(1-(j-i))+P[r,min(i+1,nu-1)]*(j-i); q=unit(P[r,i]-P[r-s,i])*.4+[0,0,-.8]; q=unit(q) if P[r,i,2]>.50 or P[r,i,1]<-.2 else unit((P[r,i]-P[r-s,i])*[1,1,.0]+[0,0,-.02]); K.tube([p,p+q*.022+g.normal(0,.002,3),p+q*.045+g.normal(0,.004,3)],[.0013,.0012,.0008],5,I.wool)
    fin(c,'shawl',K,sharp=180)
