"""dressed stone portal set into the rock at d=0"""
import mk_via as m; from mk_via import *
P0=at(0.,0.,0.); TD=tan(0.); ND=nin(0.); HW,ZSP,RG=2.60,RZ+2.95,.70; W0,W1=-5.3,5.3; ZB,ZT=RZ-1.3,RZ+8.1
def pt(y,z,d): y,z,d=np.broadcast_arrays(np.asarray(y,float),np.asarray(z,float),np.asarray(d,float)); return P0+TD*d[...,None]+ND*y[...,None]+np.stack([np.zeros_like(z),np.zeros_like(z),z],-1)
def nrm(a,b,c): a,b,c=np.broadcast_arrays(np.asarray(a,float),np.asarray(b,float),np.asarray(c,float)); return ND*a[...,None]+TD*c[...,None]+np.stack([np.zeros_like(b),np.zeros_like(b),b],-1)
D0=.30
def wall(u,v): return pt(u,v,D0),nrm(np.zeros_like(np.asarray(u,float)),0.,1.)
lv=[ZT]
while lv[-1]>ZB: lv.append(lv[-1]-g.uniform(.36,.50))
re=HW+RG
for i in range(len(lv)-1):
    z1,z0=lv[i],lv[i+1]
    def half(z): return HW+RG if z<=ZSP else (np.sqrt(max(re*re-(z-ZSP)**2,0)) if z-ZSP<re else 0.)
    h0,h1=half(z0),half(z1)
    if h0==0 and h1==0: iv=[((W0,W0),(W1,W1))]
    elif h1==0:
        x=np.linspace(-h0,h0,max(int(round(2*h0/.6)),2)+1)
        for a,b in zip(x[:-1],x[1:]): zz=ZSP+np.sqrt(max(re*re-max(abs(a),abs(b))**2,0))-.03; emit(wall,((a,min(zz,z1-.1)),(b,min(zz,z1-.1)),(b,z1),(a,z1)),8,6,tone=g.normal())
        iv=[((W0,W0),(-h0,-h0)),((h0,h0),(W1,W1))]
    else: iv=[((W0,W0),(-h0,-h1)),((h0,h1),(W1,W1))]
    for (l0,l1),(r0,r1) in iv:
        x=cuts(max(l0,l1),min(r0,r1),.55,1.1,off=.5*(i%2))
        for j in range(len(x)-1):
            q_=[x[j],x[j+1],x[j+1],x[j]]
            if j==0: q_[0],q_[3]=l0,l1
            if j==len(x)-2: q_[1],q_[2]=r0,r1
            emit(wall,((q_[0],z0),(q_[1],z0),(q_[2],z1),(q_[3],z1)),8,7,tone=g.normal(),zone=1)
# voussoirs and jambs turn the corner into the bore
def ring(w,a):
    w=np.asarray(w,float); a=np.asarray(a,float); fr=w<RG; rr=HW+np.where(fr,RG-w,0.); d=np.where(fr,D0+.10,D0+.10-(w-RG)); y=rr*np.cos(a); z=ZSP+rr*np.sin(a); p=pt(y,z,d); rad=nrm(-np.cos(a),-np.sin(a),np.zeros_like(a)); f_=nrm(np.zeros_like(a),0.,1.); N_=np.where((w<RG-1e-6)[...,None],f_,rad); N_=np.where((np.abs(w-RG)<1e-4)[...,None],f_+rad,N_); return p,N_
an=np.linspace(0,np.pi,22)
def scaled(fun,uv4,nu,nv_,corner,**k): m.emit_scaled(fun,uv4,nu,nv_,corner=corner,**k)
for i in range(21): e=.62 if i%2 else .95; scaled(ring,((0,an[i]),(RG+e,an[i]),(RG+e,an[i+1]),(0,an[i+1])),10,6,RG,boss=.03,tone=g.normal()+.4,zone=2)
zz=[ZSP]
while zz[-1]>ZB: zz.append(zz[-1]-g.uniform(.42,.52))
for sg in(-1,1):
    def jamb(w,z,sg=sg):
        w=np.asarray(w,float); z=np.asarray(z,float); 
        if sg<0: w=2*RG-w if False else w
        fr=w<RG; y=sg*(HW+np.where(fr,RG-w,0.)); d=np.where(fr,D0+.10,D0+.10-(w-RG)); p=pt(y,z,d); si=nrm(np.full(z.shape,-sg*1.),0.,0.); f_=nrm(np.zeros_like(z),0.,1.); N_=np.where((w<RG-1e-6)[...,None],f_,si); N_=np.where((np.abs(w-RG)<1e-4)[...,None],f_+si,N_); return p,N_
    for i in range(len(zz)-1): e=.95 if i%2 else .62; emit(jamb,((0,zz[i+1]),(RG+e,zz[i+1]),(RG+e,zz[i]),(0,zz[i])),10,7,corner=RG,boss=.03,tone=g.normal()+.3,zone=2)
print('portal',finish(G+'portal.npz'))
# cornice, bore lining
from geo import *
K=Kit(); R3=np.stack([ND,TD,[0,0,1.]],1); y=W0-.1
while y<W1: l=min(g.uniform(1.,1.5),W1+.1-y); K.box(pt(y+l/2,ZT+.14,D0+.02),(l-.012,.62,.28),R3,.03,4,a=g.random()); y+=l
ss_=np.arange(-.3,-75,-.8); prof=[(HW*np.cos(a),2.95+HW*np.sin(a)) for a in np.linspace(0,np.pi,25)]+[(-HW,z) for z in np.linspace(2.5,-1.2,8)]; prof=[(HW,z) for z in np.linspace(-1.2,2.5,8)]+prof
Q=np.array([[at(s,p[0],RZ+p[1]) for p in prof] for s in ss_]); K.grid(Q[:,::-1],m=8); save(G+'portal_kit.npz',w=K)
