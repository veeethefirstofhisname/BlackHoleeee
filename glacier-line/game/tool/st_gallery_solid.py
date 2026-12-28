"""what one can stand on and walk into in the package gallery: much simpler than the models, made of the same surfaces"""
from st_gallery_base import *
import st_gallery_tube as TB, st_gallery_out as O, st_gallery_door as D, st_gallery_things as T, st_gallery_data as DA
def coarse(v,f,err=.035): v,f,_=thin(v,f,np.zeros((len(v),1)),err,wn=0.,wl=0.); return v,f
def skin(S,X,kind,want):
    """a grid of points that looks along want"""
    X=np.asarray(X,float); v=X.reshape(-1,3); f=facing(v,gridf(*X.shape[:2]),np.asarray(want,float)); S.add(v,f,kind)
def floor_(S,a,b,w,kind):
    u=np.linspace(a,b,int(np.ceil((b-a)/.5))+1); n=np.r_[-w,-1.05,-.75,-.4,0.,.4,.60,.70,.90,1.0,w]; U,N=np.meshgrid(u,n,indexing='ij'); h,_=TB.ground(U,N,False,False); skin(S,G(U,N,h),kind,Z3)
def tube(i):
    """one of the twelve pieces, seen from MG"""
    a,b=TB.CUT[i],TB.CUT[i+1]; k=TB.SEC[i][2]; S=Solid(); w=1.14 if k in('cast','stone') else 1.8; floor_(S,a,b,w,'stone' if k=='cast' else 'mud')
    if k in('cast','stone'): pr=TB.CASTP if k=='cast' else TB.VAULT; e=b if b<TB.BULK else TB.BULK+.02; u=np.linspace(a,e,int(np.ceil((e-a)/1.2))+1); s=np.linspace(0.,pr.S,17); U,S_=np.meshgrid(u,s,indexing='ij'); P,N=TB.surf(pr,U.ravel(),S_.ravel()); skin(S,P.reshape(*U.shape,3),'stone',-N)
    else:
        for p,q in([(a,74.6),(85.9,b)] if a<TB.CH<b else [(a,b)]): v,f,_=TB.rock(p,q,.075,.10,.06,.02); S.add(*coarse(v,f),'rock')
        if a<TB.CH<b: v,f,_=TB.chamber(.13); S.add(*coarse(v,f,.045),'rock'); v,f,_=TB.room_floor(); S.add(*coarse(v,f,.02),'mud'); room(S)
    for u in T.U_SETS[(T.U_SETS>a)&(T.U_SETS<b)]:
        for s in(-1,1): S.box((-.085 if s>0 else -.6,-.085,-.1),(.6 if s>0 else .085,.085,2.13),'wood',inv(MG,WAY.M(u,s*1.035)))          # reaches far into the rock: nobody is squeezed through between a post and the wall
    for u in T.U_ARCH[(T.U_ARCH>a)&(T.U_ARCH<b)]:
        for s in(-1,1): S.box((-.04 if s>0 else -.6,-.03,-.1),(.6 if s>0 else .04,.03,1.35),'metal',inv(MG,WAY.M(u,s*.93)))
    p,q=max(a,T.DECK[0]),min(b,T.DECK[1])
    if q>p: u=np.linspace(p,q,int((q-p)/1.)+2); z=T.deck(u); [skin(S,np.stack([G(u,n0,z*k0+(1-k0)*-.05),G(u,n1,z*k1+(1-k1)*-.05)],1),'wood',w_) for n0,k0,n1,k1,w_ in((-.25,1,.25,1,Z3),(.25,1,.25,0,WAY.right(u).mean(0)),(-.25,1,-.25,0,-WAY.right(u).mean(0)))]
    if i==0: v,f,_,_=D.passage()[-1]; S.add(*coarse(times(inv(MG,D.MD),v),f,.01),'stone')
    if i==11:
        P=TB.passage(); [S.add(*coarse(P[j][0],P[j][1],.012),'stone') for j in(0,1)]; q=np.linspace(-.76,.76,5); r=np.array([TB.GP+TB.GR*x for x in q]); d=WAY.ahead(TB.BULK); o=WAY(TB.BULK-.1); A_=r+TB.GD*(((o-r)@d)/(TB.GD@d))[:,None]; A_[:,2]=o[2]; B_=TB.to_side(r,-2.90); B_[:,2]=TB.GP[2]; skin(S,np.stack([A_,B_],0)-MG[:,3],'stone',Z3)
    return S
def room(S):
    """the wagon, the pile of posts, the bench"""
    M=T.WAGON; S.box((-.58,-.86,.0),(.58,.86,1.19),'metal',M); F=lambda x,a:inv(MG,WAY.M(TB.CH+x,a)); S.box((-.45,-1.35,-.1),(.48,1.35,.50),'wood',F(1.62,-3.95)); S.box((-.27,-.9,-.1),(.27,.9,.535),'wood',F(-1.93,-3.16))
def ledge(k,n=3):
    """a third of the shelf, seen from MO"""
    e=np.linspace(O.UA,O.UE,n+1); a,b=e[k],e[k+1]; S=Solid(); su=O.SU[(O.SU>a+.03)&(O.SU<b-.08)]; u=np.unique(np.round(np.r_[a,b,su-.004,su+.052,np.arange(a+.2,b-.1,.33)],3)); u=u[np.r_[True,np.diff(u)>.0035]]; c=O.centre(u); r=np.stack([c-.50,c-.38,c-.15,c+.10,c+.35,c+.60,c+1.05],1); U=np.repeat(u[:,None],7,1); z,_=O.floorz(U,r); z=np.where(U<2.3,z-O.tread(U.ravel()).reshape(U.shape)+O.slope_line(U)-.086,z); z[:,0]-=.03; X=O.LP(U,r,z)-MO[:,3]; skin(S,X,'rock',Z3); o=np.stack([X[:,0],X[:,0]-O._R(u)*.10-Z3*1.3],1); skin(S,o,'rock',-O._R(u).mean(0))
    for (g0,g1),(A_,B_,s) in zip(O.GAPS,_planks()):
        if a<=(g0+g1)/2<b: t=.0225; up=np.cross(s,(B_-A_)/np.linalg.norm(B_-A_)); up*=np.sign(up[2]); p=[A_-s*.385+up*t,A_+s*.385+up*t,B_+s*.385+up*t,B_-s*.385+up*t]; skin(S,np.array([[p[0],p[1]],[p[3],p[2]]])-MO[:,3],'wood',up); [skin(S,np.array([[p[i],p[j]],[p[i]-up*.1,p[j]-up*.1]])-MO[:,3],'wood',w) for i,j,w in((0,3,-s),(1,2,s))]
    return S
_PL=[]
def _planks():
    if not _PL: _PL.extend(O.planks()[2])
    return _PL
def hollow():
    """seen from MA"""
    S=Solid(); v,f,_=kept('solid_hollow',lambda:O.hollow(.12),'1',T.inspect_(O.hollow),T.inspect_(O.bite),T.inspect_(O.clear)); S.add(*coarse(v,f,.045),'rock'); v,f,_=O.hollow_floor(.075); S.add(*coarse(v,f,.014),'rock'); return S
def door():
    """front and passage, seen from the door"""
    S=Solid(); P=D.passage(); [S.add(*coarse(v,f,.01),'stone') for i,(v,f,_,_) in enumerate(P) if i in(0,1,2,3,4,5,7)]; x,z0,z1=D.OX,D.Z0,D.Z1; S.box((-x-.02,-.192,-.1),(x+.02,.0,z0),'metal'); [S.box((s*x,-.192,-.1),(s*(D.PW+.02),.005,z1+.1),'metal') for s in(-1,1)]; S.box((-D.PW,-.192,z1),(D.PW,.005,D.PH+.03),'metal'); return S
def disc(S,c,r,h,kind='rock',n=11,seed=0):
    """a stone with a flat top"""
    g=np.random.default_rng(seed); t=np.arange(n)*2*np.pi/n; q=np.stack([np.cos(t),np.sin(t),0*t],1)*np.asarray(r); c=np.asarray(c,float); v=np.concatenate([[c],c+q*1.04,c+q*1.07+[0,0,-.03],c+q*1.10+[0,0,-h]]); i=np.arange(n); j=(i+1)%n; f=[np.stack([0*i,1+i,1+j],1)]
    for k in(0,1): a=1+k*n; f+=[np.stack([a+i,a+n+i,a+n+j],1),np.stack([a+i,a+n+j,a+j],1)]
    S.add(v,np.concatenate(f),kind)
def stones(L):
    """L: list of (x,y,top,half length, half width, yaw) in the valley"""
    S=Solid()
    for i,(x,y,z,a,b,w) in enumerate(L):
        q=Solid(); disc(q,(0,0,0),1.,.9); v=q.V[0]*[a,b,1.]; c,s=math.cos(math.radians(-w)),math.sin(math.radians(-w)); S.add(np.stack([v[:,0]*c-v[:,1]*s,v[:,0]*s+v[:,1]*c,v[:,2]],1)+[x,y,z]-MS[:,3],q.F[0],'rock')
    return S
def path():
    S=Solid()
    for x,y,z,w in O.footsteps(): S.box((-.56,-.075,-.35),(.56,.50,-.012),'mud',inv(MP,at(x,y,z,w)))
    for x,y,z,w in O.path_marks(): S.box((-.26,-.22,-.2),(.26,.22,.42),'rock',inv(MP,at(x,y,z,w)))
    return S
