"""everything that depends on where the camera stands: visible distant trees, ground cover. args: name ex ey ez yaw fov [detail]"""
import sys; from scatter import *
a=sys.argv[1:]; name=a[0]; full='ride_'+name; v_=VIEWS[name]; a=[name,*v_['eye'],v_['yaw'],v_['fov'],v_.get('dn',1.)]; EY=[ridecam(name,f_)[:2] for f_ in np.linspace(0,RIDES[name]['n']-1,6)]            # seen from the whole way of the riding camera
E=np.array([float(v) for v in a[1:4]]); YAW,FOV=float(a[4]),float(a[5]); g=np.random.default_rng(77); t0=time.time(); out={}
def seen(x,y,z):
    """is the point above everything between it and one of the places the camera comes to"""
    o=np.zeros(len(x),bool)
    for E_,Y_ in EY:
        A=np.arange(Y_-FOV/2-6,Y_+FOV/2+6,.04); R=30*1.011**np.arange(0,600); R=R[R<17000]; Aa,Rr=np.meshgrid(np.radians(A),R,indexing='ij'); H=height(E_[0]+Rr*np.sin(Aa),E_[1]+Rr*np.cos(Aa)); H=np.maximum(H,0); el=np.maximum.accumulate(np.arctan2(H-E_[2],Rr),1)
        az=(np.degrees(np.arctan2(x-E_[0],y-E_[1]))-Y_+180)%360-180+Y_; r=np.hypot(x-E_[0],y-E_[1]); i=((az-A[0])/.04).round().astype(int); k=(i>=0)&(i<len(A)); i=np.clip(i,0,len(A)-1); j=np.clip(np.log(np.maximum(r,31)/30)/np.log(1.011)-1.5,0,len(R)-1).astype(int); o|=k&(np.arctan2(z-E_[2],r)>el[i,j]-.0004)
    return o
import farfine
def farz(x,y):
    """height of the distant land exactly as it is meshed for this viewpoint"""
    return farfine.far_z(np.asarray(x,float),np.asarray(y,float),farfine.GROUP[name])
def cone(x,y,m=5.): return np.any([np.abs((np.degrees(np.arctan2(x-e_[0],y-e_[1]))-y_+180)%360-180)<FOV/2+m for e_,y_ in EY],0)
AP=None if name.startswith('vil') else np.load(G+'apron.npz')
def lift(x,y,z): return z if AP is None else z+np.interp(x,AP['xs'],AP['dz'],left=0,right=0)*ss(1890,2054,y)*(y<2060)
# ---------------------------------------------------------------- distant forest
T=np.load(G+'trees.npz'); m=T['mid']; H_=np.array([27,24,21.5,19,16,12.5]); k=cone(m[:,0],m[:,1])&(m[:,1]>0); m=m[k]; m[:,2]=lift(m[:,0],m[:,1],farz(m[:,0],m[:,1]))-.3; m=m[seen(m[:,0],m[:,1],m[:,2]+H_[m[:,3].astype(int)]*m[:,4])]
x,y=grid(-9000,9000,-9000,9000,7.0 if FOV<100 else 11.); x2,y2=grid(-16500,16500,0,16500,12.5); k=np.hypot(x2,y2)>8990; x,y=np.r_[x,x2[k]],np.r_[y,y2[k]]; r=np.hypot(x-E[0],y-E[1]); k=((r<9000)|(np.hypot(x,y)>8990))&(r<16500)&cone(x,y)&~((x>-1750)&(x<1750)&(y>-900)&(y<3150)); x,y,r=x[k],y[k],r[k]; f=fsat(x,y); z=farz(x,y); sf=np.hypot(farz(x+14,y)-farz(x-14,y),farz(x,y+14)-farz(x,y-14))/28; rs_=ss(.30,.60,sf); k=(z>4)&(g.random(len(x))<np.clip(f*1.6+.22+.16*rs_,0,1)*(1-ss(1300,1700,z)))
kb=(~k)&(z>3)&(r<11000)&(g.random(len(x))<(.10+.80*rs_)*np.clip(1.25-f*.9,.25,1)*(1-ss(900,1300,z))*(1-ss(1.5,2.2,sf)))                                                    # beech and maple between the spruces
bx,by,bz,br,bs=x[kb],y[kb],z[kb],r[kb],sf[kb]; x,y,z,r=x[k],y[k],z[k],r[k]
s=g.uniform(.72,1.2,len(x))*(1+.15*ss(3000,7000,r)+.45*ss(8500,9500,r)); i=g.choice(6,len(x),p=[.22,.24,.2,.16,.11,.07]); k=seen(x,y,z+H_[i]*s); far=np.stack([x,y,z-.4,i,s,g.uniform(0,6.283,len(x))],-1)[k]; far[:,4]*=1.0
QV=None if name.startswith('vil') else np.load(G+'view_village.npz')                   # the lake village as seen from far away
if QV is not None:
    z_=lambda a_:~((a_[:,0]>-466)&(a_[:,0]<146)&(a_[:,1]>2060)&(a_[:,1]<2466)); m,far=m[z_(m)],far[z_(far)]; nt=QV['near_trees'].copy(); nt[:,3]=np.minimum(nt[:,3],5); m=np.concatenate([m,nt])
if QV is None: m=m[~((m[:,0]>-466)&(m[:,0]<146)&(m[:,1]>2060)&(m[:,1]<2466))]
i=g.choice(5,len(bx),p=[.28,.26,.12,.18,.16]); s=g.uniform(.72,1.25,len(bx))*(1+.18*ss(3000,7000,br)); k=seen(bx,by,bz+17*s); bfar=np.stack([bx,by,bz-.5,i,s,g.uniform(0,6.283,len(bx))],-1)[k]
if QV is not None: bfar=bfar[z_(bfar)]
out['broad_far']=bfar.astype(np.float32); print('broadleaf woodland',len(bfar))
def clearing(q,h):
    """keep the view of the lake village open on the left of the locomotive picture"""
    az=np.degrees(np.arctan2(q[:,0]-E[0],q[:,1]-E[1])); r=np.hypot(q[:,0]-E[0],q[:,1]-E[1]); el=np.degrees(np.arctan2(q[:,2]+h*q[:,4]-E[2],r)); return ~((az>-10)&(az<3.5)&(el>-8.05)&(r>40)&(r<2058))
if name=='loco': m=m[clearing(m,H_[np.minimum(m[:,3].astype(int),5)])]; bfar=bfar[clearing(bfar,17.)]; out['broad_far']=bfar.astype(np.float32)
out['trees']=np.concatenate([m,far]).astype(np.float32); print('trees mid',len(m),'far',len(far),round(time.time()-t0,1))
# ---------------------------------------------------------------- ground cover
def vil_trees():
    x,y=grid(-462,146,2062,2464,5.0); z=at(V[...,2],x,y); n=fbm(x,y,scale=40,oct=4,seed=71); k=(z>1.6)&((x<-326+n*16)|((x>18+n*20)&(y<2300+n*40)))&(g.random(len(x))<.86); x,y,z=x[k],y[k],z[k]; age=n[k]+g.normal(0,.22,len(x)); idx=7-np.clip(np.digitize(age,[-.42,-.28,-.14,0,.12,.26,.42]),0,7); return np.stack([x,y,z,idx,g.uniform(.72,1.08,len(x)),g.uniform(0,6.283,len(x))],-1).astype(np.float32)
VIL=name.startswith('vil'); ST=.5 if VIL else .6; q=np.load(G+('vil.npz' if VIL else 'near.npz')); V=q['v']; X0,Y0=V[0,0,0],V[0,0,1]; S=cv2.GaussianBlur(V[...,2],(0,0),1.2); gy,gx=np.gradient(S,ST); at=lambda A,x,y:map_coordinates(A,[(y-Y0)/ST,(x-X0)/ST],order=1,mode='nearest')
BAD=cv2.dilate((q['hole']|(q['nogrow'] if VIL else False)).astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32); near=T['near'].copy() if not VIL else vil_trees(); bk_=resample(BROOK,.5); da_=np.minimum(cKDTree(bed()[:,:2]).query(near[:,:2])[0],cKDTree(bk_[:,:2]).query(near[:,:2])[0]+3.5); near=near[(VIL|(da_>6.4))&(at(BAD,near[:,0],near[:,1])<.05)]; near[:,2]=at(V[...,2],near[:,0],near[:,1])-.12*near[:,4]-.10; out['near_trees']=near; big=near[H_[np.minimum(near[:,3].astype(int),5)]*near[:,4]>9]; TK=cKDTree(big[:,:2]); ax=bed()[::4].copy(); ax[:,2]-=RZ; AK=cKDTree(ax[:,:2])
def turned(nx,ny,nz,turn):
    """lie on the slope: euler angles for (turn about the plant, then tilt to the ground)"""
    up=np.stack([nx,ny,nz],-1); up/=np.linalg.norm(up,axis=1,keepdims=True); c,s=np.cos(turn),np.sin(turn); xa=np.stack([c,s,np.zeros_like(c)],-1); xa-=up*(xa*up).sum(1,keepdims=True); xa/=np.linalg.norm(xa,axis=1,keepdims=True); ya=np.cross(up,xa); return np.arctan2(ya[:,2],up[:,2]),-np.arcsin(np.clip(xa[:,2],-1,1)),np.arctan2(xa[:,1],xa[:,0])
def lay(x,y,idx,scl,follow=1.,sink=.02):
    nx,ny=-at(gx,x,y)*follow,-at(gy,x,y)*follow; a_,b_,c_=turned(nx,ny,np.ones_like(nx),g.uniform(0,6.283,len(x))); return np.stack([x,y,at(V[...,2],x,y)-sink*scl,idx,scl,c_,a_,b_],-1).astype(np.float32)
def cells(rmin,rmax,st,m=8.):
    e0_=np.min([e_ for e_,_ in EY],0); e1_=np.max([e_ for e_,_ in EY],0); x,y=grid(e0_[0]-rmax,e1_[0]+rmax,e0_[1]-rmax,e1_[1]+rmax,st); r=np.min([np.hypot(x-e_[0],y-e_[1]) for e_,_ in EY],0); k=(r<rmax)&(r>=rmin)&(cone(x,y,m)|(r<4)); k&=(x>X0+2)&(x<V[0,-1,0]-2)&(y>Y0+2)&(y<V[-1,0,1]-2); x,y=x[k],y[k]; rd,dd=rail_dist(x,y,step=.5); ns=side(x,y,dd); k=~((rd<3.05)&(dd>L_ARC-4))&~((dd>L_ARC-3)&(dd<WALL_END+1)&(ns>0)&(ns<3.45))&~((dd<L_ARC-3)&(dd>-4)&(rd<2.9)&(at(V[...,2],x,y)>RZ-6))&(at(BAD,x,y)<.05); return x[k],y[k],rd[k],dd[k]
def masks(x,y):
    sl=np.hypot(at(gx,x,y),at(gy,x,y)); road=np.maximum.reduce([at(q[k_],x,y) for k_ in('lane','quay','edge','path')]) if VIL else at(q['path'],x,y); shade=1-ss(1.2,4.5,TK.query(np.stack([x,y],-1))[0]); return dict(rock=at(q['rock'],x,y),gravel=at(q['gravel'],x,y),path=road,mead=at(q['mead'],x,y),sl=sl,shade=shade,da=AK.query(np.stack([x,y],-1))[0])
_f=np.load(G+'water.npz')['fall'][::5,::3].reshape(-1,3) if name in('hero','stream','window') else np.zeros((0,3)); _fa=np.degrees(np.arctan2(_f[:,0]-E[0],_f[:,1]-E[1])); _fr=np.hypot(_f[:,0]-E[0],_f[:,1]-E[1]); _fe=np.degrees(np.arctan2(_f[:,2]-E[2],_fr))
def hides_fall(x,y,z,h,w):
    """does a plant h high and w wide stand in front of the waterfall"""
    o=np.zeros(len(x),bool)
    if len(_f):
        a_=np.degrees(np.arctan2(x-E[0],y-E[1])); r_=np.hypot(x-E[0],y-E[1]); e0,e1=np.degrees(np.arctan2(z-E[2],r_)),np.degrees(np.arctan2(z+h-E[2],r_)); top=_fe>np.percentile(_fe,18)
        for i in np.nonzero(np.abs(a_-np.median(_fa))<12)[0]: o[i]=(top&(np.abs(_fa-a_[i])<np.degrees(w[i]/r_[i])+.12)&(_fr>r_[i]-1.)&(_fe>e0[i])&(_fe<e1[i]+.1)).sum()>3
    return o
def open_(x,y,h,z=None):
    """main picture: keep the look to the alp and to the footpath free"""
    if name!='hero': return np.ones(len(x),bool)
    z=at(V[...,2],x,y) if z is None else z; a_=np.degrees(np.arctan2(x-E[0],y-E[1])); r_=np.hypot(x-E[0],y-E[1]); e_=np.degrees(np.arctan2(z+h-E[2],r_)); k=~((a_>-25.4)&(a_<-13)&(r_<345)&(r_>30)&(e_>-8.3+np.maximum(-24.2-a_,0)*4)); pw=resample(PATH,1.5); pw=pw[(pw[:,1]>80)&(pw[:,1]<108)]; pa=np.degrees(np.arctan2(pw[:,0]-E[0],pw[:,1]-E[1])); pr=np.hypot(pw[:,0]-E[0],pw[:,1]-E[1]); pe=np.degrees(np.arctan2(at(V[...,2],pw[:,0],pw[:,1])-E[2],pr))
    for A_,R_,E_ in zip(pa,pr,pe): k&=~((np.abs(a_-A_)<np.degrees((.35*h+.9)/np.maximum(r_,1)))&(r_<R_)&(e_>E_-.5))
    return k
PDK=cKDTree(resample(PATH,.5)[:,:2]); FK=cKDTree(np.load(G+'water.npz')['fall'][:,::6].reshape(-1,3))
n_=lambda x,y,s,seed:fbm(x,y,scale=s,oct=3,seed=seed)
L={k:[] for k in('grass','grass_far','bush','broad','fern','herbs','flowers','tall','stones')}
DN=float(a[6]) if len(a)>6 else 1.
for r0,r1,st,c,s0,s1 in((0,24*DN,.52,'grass',.75,1.35),(24*DN,62*DN,.95,'grass',1.0,1.9),(62*DN,150,1.7,'grass_far',1.2,2.3),(150,300,3.4,'grass_far',2.0,3.4)):
    x,y,rd,dd=cells(r0,r1,st); M=masks(x,y); p=ss(1.35,2.2,PDK.query(np.stack([x,y],-1))[0])*(1-ss(.25,.75,M['rock']))*(1-ss(.1,.6,M['gravel']))*(1-ss(.1,.5,M['path']))*(1-.72*M['shade'])*(.72+.5*ss(-.3,.35,n_(x,y,5,401))); p=np.maximum(p,0. if VIL else .85*ss(.25,.7,M['rock'])*ss(.02,.26,n_(x,y,3.4,433))*(1-ss(1.6,2.6,M['sl']))*(1-ss(.1,.5,M['path']))*(1-ss(.1,.6,M['gravel']))); k=g.random(len(x))<p; x,y=x[k],y[k]; nk=len(D:=x); L[c].append(lay(x,y,g.integers(0,5 if c=='grass' else 4,nk),g.uniform(s0,s1,nk)*(.75+.6*ss(-.3,.4,n_(x,y,7,402))),sink=.03))
for r0,r1,st,p0,s0,s1 in((0,34*DN,1.1,.30,.8,1.5),(34*DN,120,3.0,.30,1.3,2.4)):
    x,y,rd,dd=cells(r0,r1,st); M=masks(x,y); k=g.random(len(x))<p0*(.18+1.2*M['shade']+.5*ss(.1,.4,n_(x,y,9,403)))*(1-ss(.4,.8,M['rock']))*(1-ss(.1,.4,M['path']+M['gravel'])); x,y=x[k],y[k]; L['fern'].append(lay(x,y,g.integers(0,4,len(x)),g.uniform(s0,s1,len(x))))
for c,n0,p0,s0,s1,r1,sd in(('herbs',99,.34,.8,1.7,20,404),('flowers',6,.30,.9,1.5,30,405),('tall',12,.34,1.2,2.6,42,406)):
    x,y,rd,dd=cells(0,r1*DN,.62); M=masks(x,y); k=g.random(len(x))<p0*ss(-.05,.4,n_(x,y,4.5,sd))*(1-ss(.4,.8,M['rock']))*(1-ss(.1,.4,M['path']+M['gravel']))*(1-.6*M['shade']); x,y=x[k],y[k]; nk={'herbs':14}.get(c,n0); L[c].append(lay(x,y,g.integers(0,nk,len(x)),g.uniform(s0,s1,len(x)),.35))
x,y,rd,dd=cells(5.5,330,3.1); M=masks(x,y); wet=1-ss(9,30,M['da']); k=(g.random(len(x))<(.10+.30*ss(.0,.45,n_(x,y,16,407))+.35*wet+.16*ss(.5,1.1,M['sl']))*(1-ss(.05,.4,M['path']+M['gravel']))*(1-.6*M['shade']))&(rd>4.6); x,y=x[k],y[k]; r=np.hypot(x-E[0],y-E[1]); s=g.uniform(.55,1.25,len(x))*(.55+.45*ss(8,40,r)); k=open_(x,y,1.9*s); x,y,s=x[k],y[k],s[k]; L['bush'].append(lay(x,y,g.integers(0,6,len(x)),s,.3))
x,y,rd,dd=cells(40,360,8.5); M=masks(x,y); wet=1-ss(14,60,M['da']); k=(g.random(len(x))<(.05+.36*wet)*(1-ss(1.,1.5,M['sl'])))&(M['da']>8.5)&(rd>6)&(M['path']<.05); x,y=x[k],y[k]; i=g.choice(5,len(x),p=[.24,.30,.08,.22,.16]); s=g.uniform(.65,1.1,len(x))
# keep the look down to the water open
hb=np.array([11.6,7.7,4.4,7.5,4.6])[i]*s; az=np.arctan2(x-E[0],y-E[1]); rr=np.hypot(x-E[0],y-E[1]); z=at(V[...,2],x,y); ax2=ax[(ax[:,1]>97)&(ax[:,1]<300)]; qa=np.arctan2(ax2[:,0]-E[0],ax2[:,1]-E[1]); qr=np.hypot(ax2[:,0]-E[0],ax2[:,1]-E[1]); qe=np.arctan2(RZ+ax2[:,2]-E[2],qr); k=np.ones(len(x),bool)
for a_,r_,e_ in zip(qa,qr,qe): k&=~((np.abs(az-a_)<3./np.maximum(rr,1)+2.5/r_)&(rr<r_-2)&(np.arctan2(z+hb-E[2],rr)>e_-.02))
k&=open_(x,y,hb); L['broad'].append(lay(x[k],y[k],i[k],s[k],0.,.05))
if name=='hero':                                                                      # forest floor below the cliff: ferns, blueberry bushes, grass and stones in the shade
    x,y,rd,dd=cells(58,135,.92); M=masks(x,y); ok_=(x>24)&(y<122)&(M['da']>5.5)&(PDK.query(np.stack([x,y],-1))[0]>1.6); wt=ok_*(1-ss(.45,.85,M['rock']))*(1-ss(.1,.4,M['path']+M['gravel'])); nz=n_(x,y,5,441); g2=np.random.default_rng(441)
    for c,nk,p0,s0,s1,lo,hi in(('fern',4,.42,1.0,2.1,-.35,.15),('bush',6,.20,.20,.42,-.05,.35),('grass_far',4,.62,1.0,1.9,-.5,.1),('stones',0,.028,.2,.7,-1,0)):
        k=g2.random(len(x))<p0*wt*(.25+.75*ss(lo,hi,nz if c!='bush' else -nz)); ii=np.nonzero(k)[0]; jx,jy=x[ii]+g2.normal(0,.25,len(ii)),y[ii]+g2.normal(0,.25,len(ii))
        if nk: L[c].append(lay(jx,jy,g2.integers(0,nk,len(ii)),g2.uniform(s0,s1,len(ii)),.4))
if name=='hero':                                                                      # single trees around the chalets
    x,y=grid(-262,-120,418,560,1.25); M=masks(x,y); k=(M['path']<.10)&(M['rock']<.4)&(M['mead']>.3)&(at(BAD,x,y)<.05)&(g.random(len(x))<.55+.6*n_(x,y,9,451)); x,y=x[k],y[k]; L['grass_far'].append(lay(x,y,g.integers(0,4,len(x)),g.uniform(.45,.95,len(x))*(.8+.5*ss(-.1,.4,n_(x,y,14,452))),1.,.12)); print('alp tufts',len(x))
    q_=np.array([(-205,470,1,.95),(-176,480,3,.9),(-189,509,0,1.),(-157,478,4,1.1),(-176,522,1,.8),(-204,512,2,1.),(-163,531,3,1.),(-150,502,0,.9),(-222,497,1,1.05),(-183,457,2,.8)],float); L['broad'].append(lay(q_[:,0],q_[:,1],q_[:,2].astype(int),q_[:,3],0.,.05))
x,y,rd,dd=cells(4,120,2.6); M=masks(x,y); k=(g.random(len(x))<.05+.10*ss(.1,.5,n_(x,y,12,409)))&(rd>4.2)&(M['path']<.1); x,y=x[k],y[k]; L['stones'].append(lay(x,y,g.integers(0,18,len(x)),g.uniform(.10,.42,len(x))**1.2,.6,.25))
if VIL:                                                                               # mown meadows and gardens instead of wild growth
    from village import VILH,BOATH,pads,box_dist
    for c in('fern','tall','bush','stones','broad'): L[c]=[a_[a_[:,0]<-322] for a_ in L[c]]
    for c in('grass','grass_far'):
        for a_ in L[c]: r_=np.hypot(a_[:,0]-E[0],a_[:,1]-E[1]); a_[:,4]*=np.where(a_[:,0]<-322,1.,1-.62*ss(16,60,r_))
    hs=np.array(list(pads(VILH))); bx_=[]; 
    for px,py,c_,s_,hw,hd in hs:
        n=int(g.integers(9,20)); t_=g.random(n)*2*(hw+hd)*2; o_=g.uniform(.9,2.6,n); sd_=g.integers(0,4,n); u=np.where(sd_%2==0,g.uniform(-hw,hw,n),(hw+o_)*np.where(sd_==1,1,-1)); v=np.where(sd_%2==0,(hd+o_)*np.where(sd_==0,1,-1),g.uniform(-hd,hd,n)); k=~((sd_==2)&(np.abs(u)<1.6)); bx_.append(np.c_[px+u*c_-v*s_,py+u*s_+v*c_][k])
    p=np.concatenate(bx_); M=masks(p[:,0],p[:,1]); k=(M['path']<.25)&(at(BAD,p[:,0],p[:,1])<.05); p=p[k]; L['bush'].append(lay(p[:,0],p[:,1],g.integers(0,6,len(p)),g.uniform(.30,.72,len(p)),.2))
    for A_,B_,gap in(((-208.5,2156.2),(-201.0,2172.8),(.46,.60)),((-219.4,2160.2),(-219.8,2172.2),(2,2)),((-205.9,2208.8),(-207.6,2221.),(.4,.52)),((-265.,2196.),(-275.2,2196.2),(.5,.62)),((-113.,2268.),(-101.,2266.2),(.4,.5))):      # clipped hedges
        L_=np.hypot(B_[0]-A_[0],B_[1]-A_[1]); n=int(L_/.34); s_=(np.arange(n)+.5)/n; k=~((s_>gap[0])&(s_<gap[1])); s_=s_[k]; px=A_[0]+(B_[0]-A_[0])*s_+g.normal(0,.05,len(s_)); py=A_[1]+(B_[1]-A_[1])*s_+g.normal(0,.05,len(s_)); L['bush'].append(lay(px,py,np.full(len(s_),int(g.integers(0,6))),g.uniform(.40,.50,len(s_)),0.,.15))
    # fruit trees, limes along the water, a few spruces
    x,y=g.uniform(-300,40,2600),g.uniform(2098,2330,2600); d_=np.min([box_dist(x,y,*h_) for h_ in hs],0); r=np.hypot(x-E[0],y-E[1]); a_=np.degrees(np.arctan2(x-E[0],y-E[1])); M=masks(x,y); from village import shore; ds,_=shore(x,y); k=(d_>4.6)&(d_<17)&(M['path']<.05)&(ds>11)&~((np.abs(a_-YAW)<FOV/2+3)&(r<54))&~((np.abs(a_+1.5)<4.5)&(r<150)); x,y=x[k],y[k]; keep=[]
    for i_ in range(len(x)):
        if all(np.hypot(x[i_]-x[j_],y[i_]-y[j_])>9.5 for j_ in keep): keep.append(i_)
    keep=np.array(keep[:64]); x,y=x[keep],y[keep]; L['broad'].append(lay(x,y,g.choice(5,len(x),p=[.10,.18,.34,.18,.20]),g.uniform(.72,1.12,len(x)),0.,.05)); print('gardens',len(p),'trees',len(x))
    from village import shore_line,QUAY; sa,st_,_,sl_=shore_line(); i_=np.arange(int(sl_[QUAY[0]])+4,int(sl_[QUAY[1]])-2,17); q_=sa[i_]+np.stack([st_[i_,1],-st_[i_,0]],-1)*4.7; L['broad'].append(lay(q_[:,0],q_[:,1],np.full(len(q_),1),g.uniform(.66,.76,len(q_)),0.,.05))
    x,y,rd,dd=cells(0,26,.42); M=masks(x,y); k=g.random(len(x))<.55*ss(-.2,.35,n_(x,y,3.2,431))*(1-ss(.1,.4,M['path'])); x,y=x[k],y[k]; L['flowers'].append(lay(x,y,g.integers(0,6,len(x)),g.uniform(.8,1.4,len(x)),.35)); k=g.random(len(x))<.5; L['herbs'].append(lay(x[k]+.2,y[k]+.15,g.integers(0,14,k.sum()),g.uniform(.8,1.5,k.sum()),.35))
# ---------------------------------------------------------------- ledges of the rock faces
R=np.load(G+'rock.npz'); LT=[np.zeros((0,6),np.float32)]
for nm,pb in(() if VIL else (('face',1.),('cut',1.))):
    v,f=R[nm+'_v'],R[nm+'_f']; n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,3]]-v[f[:,0]]); ar=np.linalg.norm(n,axis=1); n/=ar[:,None]+1e-9; c=v[f].mean(1); rr=np.min([np.linalg.norm(c-e_,axis=1) for e_,_ in EY],0); up=(n[:,2]>.66)&(R[nm+'_cr'][f[:,0]]<.35); vis=cone(c[:,0],c[:,1]); area=ar*1.; rd,dd=rail_dist(c[:,0],c[:,1],step=1.); ok=up&vis&~((rd<4.3)&(c[:,2]>RZ-1.4)&(c[:,2]<RZ+7)&(dd>-1))
    turf=ss(-.20,.25,n_(c[:,0],c[:,1]+c[:,2]*.7,6,411)); lush=(2.4 if nm=='cut' else 1.8) if name in('hero','fly') else 1.; dens=np.where(rr<45,3.2,np.where(rr<100,1.1,.55))*lush; okg=ok; w_=.25+turf
    if name in('hero','coach','stream','window','fly'): okg=(n[:,2]>.40)&(R[nm+'_cr'][f[:,0]]<.45)&vis&~((rd<4.3)&(c[:,2]>RZ-1.4)&(c[:,2]<RZ+7)&(dd>-1)); dens=np.where(rr<45,11.,np.where(rr<100,6.5,3.2))*(1.15 if nm=='cut' else 1.); w_=ss(.42,.64,n[:,2]+.30*n_(c[:,0]*1.7,c[:,1]*1.7+c[:,2],2.2,417))*(.35+.75*turf)
    j=np.nonzero(okg&(g.random(len(c))<np.minimum(area*dens*w_,1)))[0]; p=c[j]; a_,b_,c_=turned(n[j,0]*.7,n[j,1]*.7,n[j,2],g.uniform(0,6.283,len(j))); fr=rr[j]<60; s=np.where(fr,g.uniform(.45,1.05,len(j)),g.uniform(.65,1.35,len(j))); idx=np.where(fr,g.integers(0,5,len(j)),g.integers(0,4,len(j))); arr=np.stack([p[:,0],p[:,1],p[:,2]-.03,idx,s,c_,a_,b_],-1).astype(np.float32); L['grass'].append(arr[fr]); L['grass_far'].append(arr[~fr])
    for cc,dn,s0,s1,nk in(('bush',(.075 if nm=='face' else .20)*lush,.40,1.0,6),('fern',.10*lush,.8,1.7,4),('tree',(.026 if nm=='face' else .03)*(1.+.8*(lush>1)),.35,1.0,3),('tall',.10*lush,.8,1.6,12),('herbs',.16*lush*(nm=='cut'),.9,1.8,14))+((('broad',.055 if nm=='cut' else .030,.20,.46,5),) if lush>1 else ()):
        j=np.nonzero(ok&(n[:,2]>.60)&(g.random(len(c))<area*dn*(.3+turf)))[0]; p=c[j]; s=g.uniform(s0,s1,len(j)); aa=np.stack([p[:,0],p[:,1],p[:,2]-.08,g.integers(0,nk,len(j)),s,g.uniform(0,6.283,len(j)),np.zeros(len(j)),np.zeros(len(j))],-1).astype(np.float32); aa=aa[FK.query(aa[:,:3])[0]>(3.0 if cc=='tree' else 1.5)]
        if cc in('tall','herbs'): aa=aa[np.linalg.norm(aa[:,:3]-E,axis=1)<75]
        if lush>1 and cc in('bush','broad','tree'): aa=aa[open_(aa[:,0],aa[:,1],dict(broad=10.,tree=13.,bush=2.4)[cc]*aa[:,4],aa[:,2])]
        if cc in('bush','broad','tree') and len(aa): H0=dict(broad=10.,tree=13.,bush=2.4)[cc]*aa[:,4]; aa=aa[~hides_fall(aa[:,0],aa[:,1],aa[:,2],H0,H0*dict(broad=.45,tree=.20,bush=.7)[cc])]
        if cc=='tree': aa[:,3]+=5; LT.append(aa[:,:6])
        else: L[cc].append(aa)
if QV is not None: L['broad'].append(QV['broad']); L['bush'].append(QV['bush'])
for c,l in L.items(): out[c]=np.concatenate(l) if len(l) else np.zeros((0,8),np.float32); print(c,len(out[c]),end='  ')
out['ledge_trees']=np.concatenate(LT); print('ledge trees',len(out['ledge_trees'])); np.savez(G+f'view_{full}.npz',**out); print('done',round(time.time()-t0,1))
