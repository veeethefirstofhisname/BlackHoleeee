"""what one walks on and runs into in the siding: simple shapes made by hand. cave() in the frame MC, room() in the frame MG, tunnel() in the frame MT"""
from st_siding_base import *
from st_siding_track import path,ground_height,bed_top,mc
import st_siding_tunnel as TU, st_siding_gate as GA, st_siding_rock as RO
def facing(S,A,B_,kind,see):
    """a band of quads between two lines of points (n,3); its front looks to the point `see` (3,) or along the direction given as (3,) with see=('d',x,y,z)"""
    A,B_=np.asarray(A,float),np.asarray(B_,float); X=np.stack([A,B_],1); n=np.cross(X[1:,0]-X[:-1,0],X[:-1,1]-X[:-1,0]); m=X[:-1].mean(1); d=np.asarray(see[1:],float)[None] if isinstance(see,tuple) and see[0]=='d' else np.asarray(see,float)-m; good=(n*d).sum(1).sum()>0
    S.grid(X,kind,flip=good); v,f=S.V[-1],S.F[-1]-(S.n-len(S.V[-1])); q=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); c=v[f].mean(1); dd=d if len(d)==1 else np.asarray(see,float)-c
    if (q*dd).sum()<0: S.F[-1]=S.F[-1][:,::-1]
    return S
def walls_of(C):
    """how far one can go to the left and to the right in the cave, every metre: from the finished rock between knee and head"""
    v=np.concatenate([q[0] for q in C.values()]); u,n,h,G=RO.coords(v); k=(h>-.55)&(h<1.95)&(G[:,1]<-.35); u,n=u[k],n[k]; U=np.arange(252.4,300.2,1.); a=aside(U); L,R=[],[]
    for x,o in zip(U,a): q=np.abs(u-x)<.65; l=n[q&(n<-o-1.4)]; r=n[q&(n>1.4)]; L.append(np.percentile(l,88) if len(l)>20 else -o-2.6); R.append(np.percentile(r,12) if len(r)>20 else 2.6)
    return U,np.array(L),np.array(R)
def cave(C):
    from st_lib import Solid; S=Solid(); U,L,R=kept('sides',lambda:walls_of(C),walls_of,repr([len(q[0]) for q in C.values()])); up=('d',0,0,1.); t=np.linspace(0,1,15)
    X=[]
    for u,l,r in zip(np.r_[U,300.45],np.r_[L,L[-1]],np.r_[R,R[-1]]): n=l+(r-l)*t; h=np.maximum(ground_height(np.full(15,min(u,300.3)),n),bed_top(np.full(15,u),n)-.03); p=path(RAIL,np.full(15,u),n,0.); p[:,2]+=h; X.append(p)
    X=np.array(X); S.grid(X,'gravel'); v=X.reshape(-1,3); f=S.F[-1]
    if np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])[:,2].sum()<0: S.F[-1]=f[:,::-1]
    for u,n,s in((np.r_[U,300.6],np.r_[L,L[-1]],1.),(np.r_[U,300.7],np.r_[R,min(R[-1],2.6)],-1.)): a,b=path(RAIL,u,n,-1.3),path(RAIL,u,n,3.4); facing(S,a,b,'rock',tuple(['d',*(s*RAIL.right(276.)@MC[:,:3])]))
    V=np.r_[np.arange(252.4,300.,2.4),300.5]; _,nm,hw,ri=RO.section(np.minimum(V,300.)); T=np.linspace(0,np.pi,9)
    for a,b in zip(T[:-1],T[1:]): facing(S,path(RAIL,V,nm+hw*np.cos(a),RO.ZS+ri*np.sin(a)),path(RAIL,V,nm+hw*np.cos(b),RO.ZS+ri*np.sin(b)),'rock',('d',*(-np.cos((a+b)/2)*RAIL.right(276.)@MC[:,:3]+[0,0,-np.sin((a+b)/2)])))
    return S
def room():
    """end wall of the cave, pillar, the room behind the gate with its machine"""
    from st_lib import Solid; S=Solid(); w=lambda x0,y0,x1,y1,see,kind='rock',z0=-1.3,z1=4.2:facing(S,[(x0,y0,z0),(x1,y1,z0)],[(x0,y0,z1),(x1,y1,z1)],kind,see)
    w(-3.4,-.10,-2.33,-.10,(-2.5,-3.,1.)); w(-2.33,-.10,-2.33,.60,(0,.2,1.)); w(-3.05,.60,-2.33,.60,(-2.7,1.5,1.)); w(2.60,-.12,4.45,-.12,(3.,-3.,1.)); w(2.62,-.12,2.62,.64,(0,.2,1.)); w(2.62,.64,GA.X1,.64,(2.8,1.5,1.),'stone')
    S.box((-2.60,-.31,-1.),(2.62,.67,-.02),'stone'); S.quad((GA.X0,.60,-.30),(GA.X1,.60,-.30),(GA.X1,2.05,-.36),(GA.X0,2.05,-.36),'stone')
    S.box((-3.75,.60,-.4),(-2.98,1.02,3.4),'metal'); S.box((-3.80,.98,-.4),(-3.12,1.72,3.4),'metal'); w(GA.X0,1.6,GA.X0,2.0,(0,1.8,1.),'stone'); S.box((2.36,.66,-.4),(3.05,1.90,2.05),'metal')
    w(GA.X0,2.0,-2.48,2.0,(-3.,1.,1.),'stone'); w(2.48,2.0,GA.X1,2.0,(2.8,1.,1.),'stone'); w(GA.X1,.64,GA.X1,2.0,(0,1.2,1.),'stone'); S.quad((GA.X0,2.05,GA.ZC),(GA.X1,2.05,GA.ZC),(GA.X1,.0,GA.ZC),(GA.X0,.0,GA.ZC),'stone'); return S
def tunnel(boxes=(),closed=False):
    """walls, walkway, store floor, ditch, opening of the gallery with its steps, end wall, stop. boxes: (u0,u1,n0,n1,z0,z1,kind) of what stands there. closed: a plate behind the opening, as long as there is no gallery"""
    from st_lib import Solid; S=Solid(); F=TU.F; r=SIDE.right(322.)@MT[:,:3]; L_,R_,up=tuple(['d',*r]),tuple(['d',*(-r)]),('d',0,0,1.); wall=lambda u,n,see,z0=-1.,z1=3.3:facing(S,F(u,n,z0),F(u,n,z1),'stone',see); flat_=lambda u,n0,n1,z,kind='stone':facing(S,F(u,n0,z),F(u,n1,z),kind,up)
    # the opening: where its two sides meet my wall
    q=[TU.to_wall(TU.G0+TU.GR_*np.array([[s*TU.GW/2]]),-2.5) for s in(-1,1)]; o=[TU.to_wall(TU.G0+TU.GR_*np.array([[s*TU.GW/2]]),-TU.OUT-.02) for s in(-1,1)]; um=[float(metre(times(MT,p),SIDE)[0][0]) for p in q]; ia,ib=np.argsort(um); ua,ub=um[ia],um[ib]
    U=lambda a,b,st=3.:np.linspace(a,b,max(int((b-a)/st),1)+1); wall(U(301.95,ua),-2.5,L_); wall(U(ub,344.5),-2.5,L_); wall(U(301.95,344.5),2.5,R_); wall(U(ua,ub),-2.5,L_,1.73,3.3); T=np.linspace(0,np.pi,9); V=U(301.95,344.5)
    for a,b in zip(T[:-1],T[1:]): facing(S,F(V,2.5*np.cos(a),TU.ZW+(TU.ZR-TU.ZW)*np.sin(a)),F(V,2.5*np.cos(b),TU.ZW+(TU.ZR-TU.ZW)*np.sin(b)),'stone',('d',*(-np.cos((a+b)/2)*r+TU.E3*-np.sin((a+b)/2))))
    flat_(U(301.95,ua),-2.5,-1.42,-.20); flat_(U(ub,344.5),-2.5,-1.42,-.20); flat_(U(ua,ub),-2.30,-1.42,-.20); facing(S,F(U(301.95,344.5),-1.42,-.20),F(U(301.95,344.5),-1.42,-.95),'stone',L_)
    flat_(U(319.9,333.9),1.42,2.5,-.20); facing(S,F(U(319.9,333.9),1.42,-.20),F(U(319.9,333.9),1.42,-.95),'stone',R_); [facing(S,F(e,np.array([1.42,2.5]),-.20),F(e,np.array([1.42,2.5]),-.95),'stone',tuple(['d',*(s*np.array([0,1.,0]))])) for e,s in((319.9,-1),(333.9,1))]; [flat_(U(a,b),1.40,2.5,-.72,'gravel') for a,b in((301.95,319.9),(333.9,344.5))]; flat_(U(342.8,344.48),-1.44,1.44,-.205,'gravel')
    e=A1=344.48; facing(S,F(A1,np.array([-2.5,2.5]),-1.),F(A1,np.array([-2.5,2.5]),3.3),'stone',('d',0,-1.,0)); S.box((-1.2,-.62,-.6),(1.2,.35,1.),'wood',np.c_[np.stack([*TU.fr(343.95),TU.E3],1),F(343.95)])
    # the passage: sides, floor, slope over the steps
    z=TU.G0[2]; mid=sum(q)/2+sum(o)/2; mid=mid[0]/2; dn=lambda p,h:np.array([[p[0,0],p[0,1],h]])
    for a,b in((q[0],o[0]),(q[1],o[1])): facing(S,np.concatenate([dn(a,z-.3),dn(b,z-.3)]),np.concatenate([dn(a,z+2.3),dn(b,z+2.3)]),'stone',(mid[0],mid[1],z+1.))
    facing(S,np.concatenate([dn(q[0],z+2.3),dn(o[0],z+2.3)]),np.concatenate([dn(q[1],z+2.3),dn(o[1],z+2.3)]),'stone',('d',0,0,-1.))
    if closed: facing(S,np.concatenate([dn(o[0],z-.3),dn(o[1],z-.3)]),np.concatenate([dn(o[0],z+2.35),dn(o[1],z+2.35)]),'stone',(mid[0],mid[1],z+1.))
    n0,n1=[TU.to_wall(TU.G0+TU.GR_*np.array([[s*TU.GW/2]]),-2.28) for s in(-1,1)]; t=F(336.6,0,-.20)[2]; n0,n1=dn(n0,t-.02),dn(n1,t-.02); d=-TU.GD*.55; k0,k1=[TU.to_wall(TU.G0+TU.GR_*np.array([[s*TU.GW/2]]),-2.46)+d for s in(-1,1)]; facing(S,np.concatenate([n0,dn(k0,z)]),np.concatenate([n1,dn(k1,z)]),'stone',up); facing(S,np.concatenate([dn(k0,z),dn(o[0]+d,z)]),np.concatenate([dn(k1,z),dn(o[1]+d,z)]),'stone',up)
    for u0,u1,a,b,z0,z1,kind in boxes: rr,aa=TU.fr((u0+u1)/2); S.box((a,-(u1-u0)/2,z0),(b,(u1-u0)/2,z1),kind,np.c_[np.stack([rr,aa,TU.E3],1),F((u0+u1)/2)])
    return S
def heap(side):
    """the fallen rock before the gate, to climb over in steps; frame MG"""
    from st_lib import Solid; S=Solid(); return S
if __name__=='__main__':
    import pickle; C=RO.cave(); U,L,R=walls_of(C); [print(round(u,1),'left',round(l+float(aside(u)),2),'right',round(r,2)) for u,l,r in zip(U,L,R)]; [print(n,len(np.concatenate(S.F)),np.concatenate(S.V).min(0).round(2),np.concatenate(S.V).max(0).round(2)) for n,S in(('cave',cave(C)),('room',room()),('tunnel',tunnel()))]
