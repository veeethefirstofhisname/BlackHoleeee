"""small helps for the shapes of st_things: paper, frames, chain, hanging cables, letters cut out"""
from st_things_kit import *
from st_things_mat import I,NAMES
import st_things_pic as pic
SHEET={n:getattr(I,n) for n in('letters_1','letters_2','letters_3','letters_4','letters_5','envelopes_1','envelopes_2','docs','photos','night')}
pic.R['map']=('map',(0,0,1,1),(.594,.420)); pic.R['pay']=('pay',(0/2048,1-(910+1024)/2048,724/2048,1-910/2048),(.210,.297)); SHEET['map'],SHEET['pay']=I.map,I.pay
def paper(K,name,back=None,size=None,z=lambda X,Y:0*X,n=(17,25),th=.0002,a=.5,c=None,warp=None,wet=0.):
    """a sheet with its picture, middle at 0, top edge to +y, looking up. z(X,Y): how it lies, X,Y from -1 to 1; back: name of the picture behind; warp(P): the points bent into the world"""
    s,uv,sz=pic.R[name]; w,h=size or sz; X,Y=np.meshgrid(np.linspace(-1,1,n[0]),np.linspace(-1,1,n[1])); Z=z(X,Y); P=np.stack([X*w/2,Y*h/2,Z],-1); e=np.where((np.abs(X)>.985)|(np.abs(Y)>.985),.62,.5) if c is None else c
    for sg,nm in((1,name),(-1,back or name)):
        s2,q,_=pic.R[nm]; u=(X+1)/2 if sg>0 else (1-X)/2; Q=P+[0,0,sg*th/2]; Q=warp(Q) if warp else Q; K.grid(Q,np.stack([q[0]+u*(q[2]-q[0]),q[1]+(Y+1)/2*(q[3]-q[1])],-1),SHEET[s2],a,e,wet,flip=sg<0)
def rag(f,**k): return lambda X,Y:f
def folds(h=(),v=(),d=.004,curl=.0,seed=1):
    """how a sheet lies that was folded for fifty years. h, v: folds at 0..1 from below or left; d: how high they stand (metres)"""
    g=np.random.default_rng(seed); th=np.array([0,*sorted(h),1.])*2-1; tv=np.array([0,*sorted(v),1.])*2-1; zh=np.array([0 if i%2==0 else 1 for i in range(len(th))])*d if h else np.zeros(len(th)); zv=np.array([0 if i%2==0 else 1 for i in range(len(tv))])*d*.8 if v else np.zeros(len(tv)); zh=zh*g.uniform(.7,1.2,len(zh)); zv=zv*g.uniform(.6,1.2,len(zv))
    return lambda X,Y:np.interp(Y,th,zh)+np.interp(X,tv,zv)+curl*(np.maximum(np.abs(X),np.abs(Y))**6)*(1+.6*X*Y)+.0005*np.sin(3*X+seed)*np.cos(2.4*Y)
def moulding(K,w,h,prof,m,O=(0,0,0),X=(1,0,0),Y=(0,1,0),r=.001,a=None,seg=2):
    """a frame with mitred corners around the opening w x h: prof is a closed line (distance outwards from the opening, height), clockwise seen from its left end"""
    O,X,Y=(np.asarray(q,float) for q in(O,X,Y)); Z=np.cross(X,Y); Q,N,C=fil(prof,r,seg)
    if area(np.asarray(prof))<0: Q,N,C=fil(np.asarray(prof)[::-1],r,seg)
    per=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.concatenate([Q,Q[:1]]),axis=0),axis=1))]; k=len(Q); i=np.arange(k); j=(i+1)%k
    for d,L,o in((X,w,-h/2),(Y,h,w/2),(-X,w,-h/2),(-Y,h,w/2)):
        out=np.cross(d,Z); E=[]
        for sg in(-1,1): E.append(O+out*(abs(o)+Q[:,:1])+d*sg*(L/2+Q[:,:1])+Z*Q[:,1:])
        n=out*N[:,:1]+Z*N[:,1:]; V=np.concatenate(E); f=np.stack([i,j,k+j,k+i],1); pt=V[f]; g=np.cross(pt[:,1]-pt[:,0],pt[:,2]-pt[:,0]); flip=(g*n[i]).sum()<0; ru,rv=K.g.random(2)*3; U=np.stack([np.stack([np.full(k,ru)-Q[i,0],per[i]+rv],1),np.stack([np.full(k,ru)-Q[j,0],per[i+1]+rv],1),np.stack([np.full(k,ru)+L+Q[j,0],per[i+1]+rv],1),np.stack([np.full(k,ru)+L+Q[i,0],per[i]+rv],1)],1); K.add(V,f[:,::-1] if flip else f,np.concatenate([n,n]),U[:,::-1] if flip else U,m,K.g.random() if a is None else a,np.r_[C,C])
def link(L=.036,w=.022,d=.0062,m=0,n=8,k=18):
    """one link of a chain, lying along x, flat in x,y"""
    K=MK(2); s=L/2-w/2+d/2; r=w/2-d/2; t=np.linspace(-np.pi/2,np.pi/2,k//2); P=np.concatenate([np.stack([s+r*np.cos(t),r*np.sin(t)],1),np.stack([-s-r*np.cos(t),-r*np.sin(t)],1)]); K.tube(np.c_[P,0*P[:,0]],d/2,n,m,close=True,c=.62); return K
def chain(K,P,pitch=.0238,base=None,m=0,twist=0.,**k):
    """links along the points P: every second one stands across"""
    base=base or link(m=m,**k); P=np.asarray(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; n=int(d[-1]/pitch); s=(np.arange(n)+.5)*d[-1]/n; q=np.stack([np.interp(s,d,P[:,i]) for i in range(3)],1); e=np.stack([np.interp(np.clip(s+pitch/2,0,d[-1]),d,P[:,i])-np.interp(np.clip(s-pitch/2,0,d[-1]),d,P[:,i]) for i in range(3)],1); u=None
    for i in range(n):
        t=unit(e[i]); u=(np.array([0,0,1.]) if abs(t[2])<.9 else np.array([1.,0,0])) if u is None else u; u=unit(u-t*(u@t)); a=math.radians(45+90*(i%2)+twist*i+K.g.normal(0,5)); y=u*math.cos(a)+np.cross(t,u)*math.sin(a); K.copy(base,np.stack([t,y,np.cross(t,y)],1),q[i])
    return q
def sag(a,b,d,n=40):
    """a chain or rope that hangs between two points, d lower than their middle"""
    a,b=np.asarray(a,float),np.asarray(b,float); t=np.linspace(0,1,n)[:,None]; return a+(b-a)*t-np.array([0,0,1.])*d*4*t*(1-t)
def heap(P,z,r=.004):
    """points that fell on the ground: nothing below z"""
    P=np.asarray(P,float).copy(); P[:,2]=np.maximum(P[:,2],z+r); return P
def cut(poly_fn): return poly_fn
def label(K,txt,size,O,X,Y,m,off=.0007,font='sb',align='c'):
    """letters that lie on a surface, standing up a little: from the fonts that are installed"""
    from skin import text2d
    v,f=text2d(txt,size,'/usr/share/fonts/truetype/liberation/Liberation'+dict(sb='Sans-Bold',s='Sans-Regular',rb='Serif-Bold')[font]+'.ttf')[:2]; v=np.asarray(v,float); lo,hi=v.min(0),v.max(0); v=v-[(lo[0]+hi[0])/2 if align=='c' else lo[0],(lo[1]+hi[1])/2]; X,Y=unit(X),unit(Y); K.add(np.asarray(O,float)+v[:,:1]*X+v[:,1:]*Y+np.cross(X,Y)*off,f,np.cross(X,Y),v,m,.5,.5)
def screws(K,P,N=(0,0,1),r=.0045,m=None,**k): K.many(P,N,screw(r,I.steel if m is None else m),**k)
def bolts(K,P,N=(0,0,1),r=.010,h=.007,m=None,**k): K.many(P,N,bolt(r,h,I.galv if m is None else m,**k))
def glass(K,w,h,O,X=(1,0,0),Y=(0,1,0),th=.002):
    """a pane, both sides"""
    O,X,Y=(np.asarray(q,float) for q in(O,X,Y)); K.plate([(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)],th,O,X,Y,m=I.glass,r=.0003)
def model_of(name,K,mats):
    from st_lib import model; c=model(name); g=[l for l in K.L]
    return put(c,name,K,mats)
