from mk_via import *; from geo import *
g=np.random.default_rng(8); S0,S1=-60.,232.; END=S1
Zup=np.array([0,0,1.])
def P(s,n,z):
    """also valid beyond the curve"""
    s=np.asarray(s,float); p,t,nn=rail(np.atleast_1d(s)); q=np.zeros((len(p),3)); q[:,:2]=p-nn*np.atleast_1d(n)[:,None]*-1*-1 if 0 else p+NI(np.atleast_1d(s))[:,:2]*np.atleast_1d(n)[:,None]; q[:,2]=z; return q if np.ndim(s) else q[0]
def NI(s):
    """unit vector to the inside of the curve"""
    p,t,nn=rail(np.atleast_1d(s)); a=nin(np.clip(np.atleast_1d(s),-1e9,D_OUT)); a[:,2]=0; return a
def TA(s): p,t,nn=rail(np.atleast_1d(s)); return np.concatenate([t,np.zeros((len(t),1))],1)
def frames(ss,n=0.,z=0.): X=NI(ss); Q=P(ss,np.full(len(ss),n),RZ+z); return [(q,x,Zup) for q,x in zip(Q,X)]
W=Kit()   # wood 0, rail 1, rust 2, galv 3, coping 4, ballast base 5, insulator 6, copper 7
RP=np.array([(-62.5,0),(62.5,0),(62.5,8),(20,22),(7,38),(7,98),(14,106),(32.5,112),(32.5,136),(29,142.5),(14,145.5),(-14,145.5),(-29,142.5),(-32.5,136),(-32.5,112),(-14,106),(-7,98),(-7,38),(-20,22),(-62.5,8)])/1000.
top=np.array([0]*9+[.8,1,1,.8]+[0]*7,float)
ss=np.arange(S0,S1,.5)
for sg in(-1,1): W.sweep(RP,frames(ss,sg*.532,-.1455),m=1,a=top)
sv=np.arange(-6,L_ARC+8,.5)
for sg in(-1,1): W.sweep(RP*[.92,.92],frames(sv,sg*.345,-.150),m=2,a=np.zeros(20))
SL=.62
for s in np.arange(S0+.3,S1-.3,SL):
    c=P(s,g.normal(0,.012),RZ-.157-.075); x=NI(s)[0]; t=TA(s)[0]; y=g.normal(0,.010); x2=x*np.cos(y)+t*np.sin(y); t2=np.cross(Zup,x2); Rm=np.stack([x2,t2,Zup],1)
    W.box(c+[0,0,g.normal(0,.004)],(2.02+g.normal(0,.025),.235+g.normal(0,.008),.15),Rm,bev=.012,m=0,a=g.random())
    for sg in(-1,1):
        q=c+x2*sg*.532; W.box(q+[0,0,.0815],(.33,.165,.013),Rm,m=2,a=0)
        for o in(-1,1):
            W.box(q+x2*o*.088+[0,0,.100],(.060,.10,.030),Rm,bev=.006,m=2,a=0); W.cyl(q+x2*o*.108+[0,0,.09],q+x2*o*.108+[0,0,.152],.012,8,m=2,a=0); W.cyl(q+x2*o*.108+[0,0,.115],q+x2*o*.108+[0,0,.134],.021,6,m=2,a=0)
            W.cyl(q+x2*o*.145+t2*.05*o+[0,0,.088],q+x2*o*.145+t2*.05*o+[0,0,.108],.016,6,m=2,a=0)
    if -6<s<L_ARC+8:
        for sg in(-1,1): W.box(c+x2*sg*.345+[0,0,.080],(.2,.12,.012),Rm,m=2,a=0); W.cyl(c+x2*(sg*.345-.09*sg)+[0,0,.08],c+x2*(sg*.345-.09*sg)+[0,0,.12],.016,6,m=2,a=0)
# bed under the ballast stones
def bed(s): return RZ-.205
nb=np.linspace(-1.86,1.86,17); zb=RZ-.245-np.clip(np.abs(nb)-1.28,0,1)*.90; sb=np.arange(-8,L_ARC+3,.7); W.grid(np.stack([P(np.full(17,q),nb,zb) for q in sb]),m=5)
no=np.r_[np.linspace(-3.1,-1.4,7),np.linspace(-1.2,1.2,7),np.linspace(1.4,3.1,7)]; zo=RZ-.245-np.clip(np.abs(no)-1.42,0,1)*.62-np.clip(np.abs(no)-2.42,0,9)*.1
for a,b in((S0,-7),(WALL_END-.4,S1)): W.grid(np.stack([P(np.full(21,q),no,zo) for q in np.arange(a,b,.7)]),m=5)
nw=np.r_[np.linspace(-3.1,-1.4,7),np.linspace(-1.2,1.70,14)]; zw=RZ-.245-np.where(nw<0,np.clip(np.abs(nw)-1.42,0,1)*.62+np.clip(np.abs(nw)-2.42,0,9)*.1,np.clip(nw-1.28,0,1)*.90); W.grid(np.stack([P(np.full(21,q),nw,zw) for q in np.r_[np.arange(L_ARC+2,WALL_END-.4,.7),WALL_END-.4]]),m=5)      # along the wall the gravel ends at the coping stones
# coping stones on both edges
for sg in(-1,1):
    s=-3.2; SE=L_ARC+3.2 if sg<0 else WALL_END
    while s<SE:
        l=min(g.uniform(1.0,1.45),SE-s+.01); 
        if SE-s-l<.5: l=SE-s
        c=P(s+l/2,sg*2.015,RZ-.98+.145+g.normal(0,.004)); x=NI(s+l/2)[0]; t=TA(s+l/2)[0]; W.box(c,(.60,l-.014,.29+g.normal(0,.006)),np.stack([x,t,Zup],1),bev=.028,m=4,a=g.random()); s+=l
# railing
RI,RO=Kit(),Kit()
for sg in(-1,1):
    W0=W; W=RI if sg>0 else RO
    SE=L_ARC+3.0 if sg<0 else WALL_END-.3; ps=np.arange(-2.6,SE,PITCH/11); n=sg*2.17
    for s in ps:
        b=P(s,n,RZ-.69); x=NI(s)[0];t=TA(s)[0]; Rm=np.stack([x,t,Zup],1); W.box(b+[0,0,.006],(.15,.15,.014),Rm,m=3); W.cyl(b,b+[0,0,1.08],.024,10,m=3)
        for u in(-1,1):
            for w in(-1,1): W.cyl(b+x*u*.055+t*w*.055+[0,0,.01],b+x*u*.055+t*w*.055+[0,0,.03],.010,6,m=3)
    sr=np.arange(-2.6,SE,.4)
    for h,r in((1.08,.024),(.72,.017),(.37,.017)): W.tube(P(sr,np.full(len(sr),n),RZ-.69+h),r,8,m=3)
    W=W0
# iron fence along the left foreground, outer side
for sg,a,b in((-1,L_ARC+3.6,L_ARC+44),):
    ps=np.arange(a,b,2.1); n=sg*3.35
    for s in ps: q=P(s,n,RZ-1.05); W.cyl(q,q+[0,0,1.30],.024,8,m=3)
    sr=np.arange(a,b,.5)
    for h in(1.28,.88,.5): W.tube(P(sr,np.full(len(sr),n),RZ-1.05+h),.017,8,m=3)
# masts and overhead line
MS=[k*PITCH for k in range(0,SPANS+1)]+[L_ARC+PITCH*k for k in(1,2,3,4)]; MS[0]=3.0; wp=[]; zc,zm=5.95,6.95
def ins(k,p,q,n=5,r=.055):
    p,q=np.asarray(p),np.asarray(q); d=q-p; L=np.linalg.norm(d); pr=[(0,.018)]
    for i in range(n): x=L*(i+.5)/n; pr+=[(x-L*.32/n,.022),(x-L*.10/n,r),(x+L*.10/n,r),(x+L*.30/n,.022)]
    pr+=[(L,.018)]; k.lathe(p,d,pr,14,m=6)
for i,s in enumerate(MS):
    on=s<=L_ARC+2; n=-2.52 if on else -2.75; x=NI(s)[0]; t=TA(s)[0]; b=P(s,n,0.); z0=RZ-2.3 if on else RZ-1.8; z1=RZ+7.95; h=.075; f=.150; tw=.008
    for q in(-1,1): W.box(b+x*0+t*q*(f/2-tw/2)+[0,0,(z0+z1)/2],(f,tw,z1-z0),np.stack([x,t,Zup],1),m=3)
    W.box(b+[0,0,(z0+z1)/2],(tw,f-2*tw,z1-z0),np.stack([x,t,Zup],1),m=3)
    if on:
        for zz in(RZ-2.05,RZ-1.35): W.box(P(s,-2.40,zz),(.30,.34,.09),np.stack([x,t,Zup],1),bev=.008,m=3)
    # cantilever: tie, strut, insulators, steady arm
    A0=b+x*.09+[0,0,RZ+zm+.42]; A1=P(s,-.25,RZ+zm); B0=b+x*.09+[0,0,RZ+zc+.15]; 
    e=(A1-A0)/np.linalg.norm(A1-A0); ins(W,A0+e*.10,A0+e*.55); W.cyl(A0,A0+e*.1,.02,8,m=3); W.cyl(A0+e*.55,A1+e*.25,.021,10,m=3)
    e2=(A1-B0)/np.linalg.norm(A1-B0); ins(W,B0+e2*.10,B0+e2*.55); W.cyl(B0,B0+e2*.1,.02,8,m=3); W.cyl(B0+e2*.55,A1-e2*.05,.024,10,m=3)
    off=.28 if s<D_OUT else 0.; c=P(s,-off*0-.30,RZ+zc); wp.append((s,A1-[0,0,.03],c)); q=B0+e2*1.35; W.cyl(q,c+[0,0,.10],.013,8,m=3); W.cyl(c+[0,0,.10],c+[0,0,.012],.010,6,m=3)
    W.box(b+[0,0,RZ+1.9],(.19,.012,.25),np.stack([x,t,Zup],1),m=6,a=1.)
for (s0,m0,c0),(s1,m1,c1) in zip(wp[:-1],wp[1:]):
    u=np.linspace(0,1,17)[:,None]; mm=m0*(1-u)+m1*u; mm[:,2]-=(4*u*(1-u))[:,0]*.52; cc=c0*(1-u)+c1*u; W.tube(mm,.0065,6,m=7); W.tube(cc,.0065,6,m=7)
    for k in(3,6,8,10,13): W.cyl(cc[k],mm[k],.0028,5,m=7,cap=False)
save(G+'track.npz',w=W,ri=RI,ro=RO); a=W.arrays(); print('track',len(a['v']),len(a['q'])); 
# loose stones: shapes, and two kinds of track panel to repeat
from scipy.spatial import ConvexHull,HalfspaceIntersection
sh=[]
def crushed(g):
    """broken stone: few flat faces, sharp edges"""
    n=g.integers(8,12); k=np.arange(n)+.5; ph=np.arccos(1-2*k/n); th=np.pi*(1+5**.5)*k; q=np.stack([np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)],1)+g.normal(0,.33,(n,3)); q/=np.linalg.norm(q,axis=1,keepdims=True); d=g.uniform(.50,1.0,n)
    q=np.concatenate([q,np.eye(3),-np.eye(3)]); d=np.r_[d,np.full(6,1.18)]; p=HalfspaceIntersection(np.c_[q,-d],np.zeros(3)).intersections; p=p[np.isfinite(p).all(1)]
    p=p[np.unique(p.round(4),axis=0,return_index=True)[1]]; p*=np.array([1,g.uniform(.62,.98),g.uniform(.45,.85)]); p-=p.mean(0); return p/np.abs(p).max()*1.06
for i in range(26):
    p=crushed(g); h=ConvexHull(p); f=h.simplices.copy()
    for j,(a_,b_,c_) in enumerate(f):
        if np.dot(np.cross(p[b_]-p[a_],p[c_]-p[a_]),p[a_]+p[b_]+p[c_])<0: f[j]=(a_,c_,b_)
    sh.append((p,f))
def panel(kind,L,seed):
    g=np.random.default_rng(seed); v=[];f=[];a=[];n0=0; hw=1.80 if kind=='via' else 2.65; lo_,hi_=-hw,1.76 if kind=='wall' else hw; N=int(L*(hi_-lo_)*700)
    for i in range(N):
        n=g.uniform(lo_,hi_); s=g.uniform(0,L); 
        z=-.228-(np.clip(abs(n)-1.28,0,1)*.90 if kind=='via' or (kind=='wall' and n>0) else np.clip(abs(n)-1.42,0,1)*.62)+g.normal(0,.021); r=g.uniform(.024,.050)*(1+.35*(g.random()<.12))
        # nothing on the sleepers and rail feet
        m=(s%SL); m=min(m,SL-m)
        if m<.125 and abs(n)<1.03: 
            if g.random()<.985: continue
            z=-.157+r*.4
        if min(abs(abs(n)-.532),1)<.075: z=min(z,-.215)
        p,q=sh[g.integers(26)]; c=g.normal(size=4); c/=np.linalg.norm(c); w,x,y,zz=c; Rm=np.array([[1-2*(y*y+zz*zz),2*(x*y-zz*w),2*(x*zz+y*w)],[2*(x*y+zz*w),1-2*(x*x+zz*zz),2*(y*zz-x*w)],[2*(x*zz-y*w),2*(y*zz+x*w),1-2*(x*x+y*y)]])
        v.append(p@Rm.T*r+[n,s,z]); f.append(q+n0); a.append(np.full(len(p),g.random())); n0+=len(p)
    return np.concatenate(v),np.concatenate(f),np.concatenate(a)
out={}
for k in('via','open','wall'):
    for i in range(3): v,f,a=panel(k,SL*3,30+i); out[f'{k}{i}_v']=v.astype(np.float32); out[f'{k}{i}_f']=f.astype(np.int32); out[f'{k}{i}_a']=a.astype(np.float32); print(k,i,len(f))
inst=[]
for i,s in enumerate(np.arange(S0+.3-SL/2,S1-SL*3,SL*3)):
    q=P(s+SL*1.5,0.,RZ); x=NI(s+SL*1.5)[0]; kd=0 if -7<s<L_ARC+2.6 else 2 if L_ARC+2.6<=s<WALL_END-1.5 else 1; o=q-TA(s+SL*1.5)[0]*SL*1.5; inst.append((*o,kd*3+g.integers(3),1.,np.arctan2(x[1],x[0])))
out['inst']=np.array(inst); np.savez(G+'ballast.npz',**out); print('panels',len(inst))
