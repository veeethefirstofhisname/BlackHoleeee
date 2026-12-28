"""shapes and materials for everything that stands along roads and railway. The kit is the one of the small things (st_things_kit.py), here it learns old concrete and stone:
faces of the materials in STONY carry the layers edge (dirt in corners), path (rust), wet (damp) and mead (moss), which hewn() of st_signs_mat.py shows"""
import math,numpy as np
import st_things_kit as TK
from st_things_kit import MK,E3,unit,rot,frame,fil,rivet,bolt,screw,fill,ears
from scipy.ndimage import map_coordinates
FR=((-1.,0,0),(0,0,1.))                                                               # the front of a board that looks along +y: to the right for the one who looks at it, up
BK=((1.,0,0),(0,0,1.))
def vn(p,scale,seed=0,oct=1):
    """soft noise in space, about -1 to 1"""
    p=np.asarray(p,float); r=np.zeros(p.shape[:-1]); a=1.; t=0.
    for o in range(oct):
        L=np.random.default_rng(seed*17+o+1).uniform(-1,1,(24,24,24)); r+=a*map_coordinates(L,(np.moveaxis(p,-1,0)*2**o/scale+o*7.3).reshape(3,-1),order=1,mode='grid-wrap').reshape(r.shape); t+=a; a*=.55
    return r/t*1.7
def F2(O=(0,0,0),X=FR[0],Y=FR[1]):
    """a flat face for K.text: points of the drawing -> places and normals"""
    O,X,Y=(np.asarray(q,float) for q in(O,X,Y)); Z=np.cross(X,Y); return lambda p:(O+np.asarray(p)[:,:1]*X+np.asarray(p)[:,1:2]*Y,np.broadcast_to(Z,(len(p),3)))
_T={}
def words(K,txt,cap,O,m,X=FR[0],Y=FR[1],font=None,mid=True,sx=1.,space=1.,off=.0005,w=None,**k):
    """letters as thin paint: cap = height of a capital; w: not wider than this. Gives the width"""
    from skin import text2d,BOLD
    key=(txt,cap,font,sx,space); v,f,b=_T.setdefault(key,text2d(txt,cap,font or BOLD,sx,space)); q=1. if not w or b<=w else w/b; v=v*[q,1.]-[b*q/2 if mid else 0,cap/2]; K.text((v,f),F2(O,X,Y),m=m,off=off,**k); return b*q
def rr(w,h,r=0.,n=6,c=(0,0)):
    """a rectangle with round corners, counter-clockwise"""
    if r<=0: return np.array([(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)])+c
    P=[]
    for sx,sy,a0 in((1,-1,-90),(1,1,0),(-1,1,90),(-1,-1,180)): t=np.radians(np.linspace(a0,a0+90,n)); P+=[(sx*(w/2-r)+r*math.cos(q),sy*(h/2-r)+r*math.sin(q)) for q in t]
    return np.array(P)+c
def ngon(r,n=48,a0=0.,c=(0,0)): t=np.arange(n)*2*np.pi/n+math.radians(a0); return np.c_[np.cos(t),np.sin(t)]*r+c
def board(K,poly,O,m,mb,X=FR[0],Y=FR[1],th=.0016,screws=(),h=.02,dome=0.,edge=.006,chips=(),cr=.0):
    """a painted or enamelled sheet: front m, back and edge mb. Around the screws and at the chips (u,v,radius) the paint has gone (layer cav)"""
    O,X,Y=(np.asarray(q,float) for q in(O,X,Y)); Z=np.cross(X,Y); P,_,_=fil(poly,np.full(len(poly),max(cr,1e-6)),4); v,f=fill(P,h=h); d=np.min(np.linalg.norm(v[:,None]-np.concatenate([a+(b-a)*np.linspace(0,1,max(int(np.linalg.norm(b-a)/.01),1),endpoint=False)[:,None] for a,b in zip(P,np.roll(P,-1,0))])[None],axis=2),1) if len(v)<9000 else np.full(len(v),1.)
    c=.5+.5*np.clip(1-d/edge,0,1)*.8
    for x,y in screws: c=np.maximum(c,.5+.55*np.exp(-((v[:,0]-x)**2+(v[:,1]-y)**2)/.011**2))
    for x,y,r in chips: q=np.hypot(v[:,0]-x,v[:,1]-y); c=np.maximum(c,.5+.7*np.clip(1.25-q/r,0,1))
    ex=np.abs(v).max(0); z=th+dome*(1-(v[:,0]/ex[0])**2)*(1-(v[:,1]/ex[1])**2); K.add(O+v[:,:1]*X+v[:,1:]*Y+z[:,None]*Z,f,None,v,m,0.,np.clip(c,0,1.1)); K.add(O+v[:,:1]*X+v[:,1:]*Y,f[:,::-1],None,v,mb,0.,.5)
    k=len(P); i=np.arange(k); j=(i+1)%k; V=np.concatenate([O+P[:,:1]*X+P[:,1:]*Y,O+P[:,:1]*X+P[:,1:]*Y+th*Z]); K.add(V,np.stack([i,j,k+j,k+i],1),None,None,m,0.,.95)
    for x,y in screws: q=K.R; K.many([O+x*X+y*Y+th*Z],[Z],TK.screw(.0052) if th<.0022 else bolt(.009,.006,thread=.004),m=K.SCREW)
    return K
MK.SCREW=0
def stone(K,poly,z0,z1,m,taper=0.,top='flat',h=.03,seed=1,rough=.002,wear=.006,edge=.012,r=.012,hs=None,rust=(),moss=.5,damp=0.,a=None,lean=0.):
    """a post or a block of concrete or granite that stands: outline poly (counter-clockwise, metres), from z0 to z1. top: flat, dome or pyramid (height hs). Fine enough for its layers: rust = [(x,y,z,width,length,strength)] runs down from there"""
    P,N,_=fil(poly,r,4); per=np.linalg.norm(np.roll(P,-1,0)-P,axis=1); Q=[]
    for p,q,l in zip(P,np.roll(P,-1,0),per): k=max(int(round(l/h)),1); Q+=[p+(q-p)*t for t in np.arange(k)/k]
    Q=np.array(Q); C=Q.mean(0); n=len(Q); zs=np.linspace(z0,z1-edge,max(int((z1-z0)/h),2)); R=[(z,1-taper*(z-z0)/(z1-z0),0.) for z in zs]; s=1-taper; w=np.abs(Q-C).max(); hs=(0. if top=='flat' else .04) if hs is None else hs
    R+=[(z1-edge*.35,s,edge*.3),(z1,s,edge)]; k=max(int(w/h),3)
    for i in range(1,k+1): t=i/k; e=(1-t); R.append((z1+(hs*(1-e*e) if top=='dome' else hs*t),s*e,edge*e))
    V=np.array([np.c_[C+(Q-C)*sc-unit(Q-C)*min(ins,1.)*(sc>1e-6),np.full(n,z)] for z,sc,ins in R]); V[-1]=[C[0],C[1],V[-1][0,2]]
    g=vn(V,.035,seed,2)*rough+vn(V,.22,seed+3,2)*rough*1.6; e=np.clip(vn(V,.055,seed+7,2)-.30,0,1)*wear*1.4; o=unit(V-np.array([C[0],C[1],(z0+z1)/2])*[1,1,0]-np.stack([0*V[...,0],0*V[...,0],V[...,2]*.75],-1)); corner=np.linalg.norm(V[...,:2]-C,axis=-1)/max(np.linalg.norm(Q-C,axis=1).max(),1e-6); wear_=e*np.clip((corner-.72)/.2,.12,1.); V=V+o*(g-wear_*3.)[...,None]*np.clip((V[...,2:3]-z0)/.05,0,1); V[-1]=V[-1].mean(0)
    V[...,0]+=lean*(V[...,2]-z0); K.grid(np.concatenate([V,V[:,:1]],1),m=m,a=a,c=np.concatenate([.5+.5*np.clip(wear_/.004,0,1),.5+.5*np.clip(wear_/.004,0,1)[:,:1]],1)); K.LAY[len(K.L)-1]=dict(rust=list(rust),moss=moss,damp=damp,z0=z0,z1=z1); return K
def stony(K,v,n,c,lay):
    """layers for concrete and stone: edge, path (rust), wet, mead (moss)"""
    e=np.clip(.55-c,0,.5)*1.6; ru=np.zeros(len(v)); w=np.full(len(v),float(lay.get('damp',0.)))
    for x,y,z,b,l,s in lay.get('rust',()):
        d=v-[x,y,z]; q=np.linalg.norm(d[:,:2],axis=1) if lay.get('round',True) else np.abs(d[:,0]); f=vn(np.c_[v[:,0]*9,v[:,1]*9,v[:,2]*.8],.6,5,2)*.55+1; dn=np.clip(-d[:,2],0,None); ru=np.maximum(ru,s*np.exp(-(q/(b*(1+.5*dn/l)*f))**2)*np.exp(-dn/l)*np.clip(1+d[:,2]*-60,0,1))
    for x,z0,z1,b,s in lay.get('runs',()): q=np.abs(v[:,0]-x-.05*vn(np.c_[v[:,2],v[:,2]*0,v[:,2]*0+x],.5,3)); f=1+.6*vn(np.c_[v[:,2:3],v[:,:1]*4,v[:,:1]*0],.35,9); w=np.maximum(w,s*np.exp(-(q/(b*f))**2)*np.clip((z1-v[:,2])/.05,0,1)*np.clip((v[:,2]-z0)/.3,0,1))
    ms=lay.get('moss',.5); up=np.clip(n[:,2],0,1); h=(v[:,2]-lay.get('z0',0.)); md=ms*np.clip(np.maximum(up*.75,.95*np.clip(1-(v[:,2]-lay.get('foot',.0))/.22,0,1))+.18*np.clip(-n[:,1],0,1)+.10,0,1.05)
    return e,ru,w,md
MK.LAY=None
_i=MK.__init__
def _init(s,seed=1): _i(s,seed); s.LAY={}; s.dflt=dict(moss=.35)
MK.__init__=_init
def put(coll,name,K,mats,stony_=(),sharp=38):
    """a kit as an object with all its layers. Every element of concrete or stone has its own rule K.LAY, others the rule K.dflt"""
    import bpy
    d=K.arrays(); o=TK.put(coll,name,K,mats,sharp)
    if o is None: return o
    me=o.data; k=len(d['v']); nn=np.zeros(k*3,np.float32); me.vertices.foreach_get('normal',nn); nn=nn.reshape(-1,3); L={q:np.zeros(k,np.float32) for q in('edge','path','mead')}; wet=d['w'].astype(np.float32).copy(); i=0
    for j,l in enumerate(K.L):
        m=len(l[0])
        if len(l[4]) and int(l[4][0]) in stony_: s=slice(i,i+m); e,r,w,g=stony(K,d['v'][s],nn[s],d['c'][s],{**K.dflt,**K.LAY.get(j,{})}); L['edge'][s],L['path'][s],L['mead'][s]=e,r,g; wet[s]=np.maximum(wet[s],w)
        i+=m
    me.attributes['wet'].data.foreach_set('value',wet)
    for q,x in L.items(): at=me.attributes.new(q,'FLOAT','POINT'); at.data.foreach_set('value',x)
    return o
# ---- parts that are used again and again
def pipe(K,x,y,z0,z1,r,m,cap=True,lean=(0,0),n=20,bow=0.):
    """a post of steel pipe with a cap; lean: how far its top stands aside, bow: how far it is bent in its middle"""
    t=np.linspace(0,1,12 if bow else 3); P=np.c_[x+lean[0]*t+bow*np.sin(t*np.pi),y+lean[1]*t,z0+(z1-z0)*t]; K.tube(P,r,n,m,ends='flat'); d=unit(P[-1]-P[-2])
    if cap: K.lathe(P[-1]-d*.018,d,[(0,r*1.09),(.020,r*1.09),(.027,r*.8),(.030,0)],n,m,.002)
    return lambda z:np.array([np.interp(z,P[:,2],P[:,0]),np.interp(z,P[:,2],P[:,1]),z])
def clamp(K,c,r,m,ms,w=.05,h=.028,back=-1.):
    """a pipe clip that holds a board: a band around the pipe with two bolts on the side of the board"""
    c=np.asarray(c,float); t=np.radians(np.linspace(0,360,29)); K.sweep(fil(rr(.003,h),.0008,2),np.c_[c[0]+(r+.0022)*np.cos(t),c[1]+(r+.0022)*np.sin(t),np.full(29,c[2])][:-1],(0,0,1),m=m,close=True)
    for s in(-1,1): K.between(c+[s*(r+.001),.0,-h/2],c+[s*(r+.024),r+.004,h/2],m=m,r=.001); K.many([c+[s*(r+.014),0,0]],[(0,-1,0)],bolt(.0075,.0055),m=ms)
def chain(K,P,m,d=.007,L=.036,B=.024):
    """links along a line of points: d thickness, L inner length, B outer width"""
    P=np.asarray(P,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; n=max(int(s[-1]/L),1); at=lambda u:np.array([np.interp(u,s,P[:,i]) for i in range(3)]); a=np.linspace(0,2*np.pi,20,endpoint=False); k=(B-d)/2; q=np.c_[np.where(np.cos(a)>0,1,-1)*(L+d)/2*0+np.clip(np.cos(a)*1.0,-1,1)*k+np.sign(np.cos(a))*((L+d)/2-k)*np.minimum(1,np.abs(np.cos(a))*3),np.sin(a)*k]; tw=0
    for i in range(n): u=(i+.5)*s[-1]/n; c=at(u); t=unit(at(min(u+.01,s[-1]))-at(max(u-.01,0))); R=frame(t); w=R[:,0]*math.cos(tw)+R[:,1]*math.sin(tw); tw+=math.pi/2+K.g.normal(0,.12); K.tube(c+q[:,:1]*t+q[:,1:]*w,d/2,8,m,close=True,c=.62)
RAIL=[(-.054,0),(.054,0),(.054,.010),(.016,.022),(.007,.034),(.007,.092),(.013,.100),(.029,.106),(.029,.128),(.024,.134),(-.024,.134),(-.029,.128),(-.029,.106),(-.013,.100),(-.007,.092),(-.007,.034),(-.016,.022),(-.054,.010)]
def railbar(K,P,m,up=(0,0,1),s=1.,**k): return K.sweep(fil(np.array(RAIL)*s,[.004]*3+[.010,.010,.010,.006,.004,.006,.006,.006,.006,.004,.006,.010,.010,.010,.004],3),P,up,m=m,cap=.002,**k)
