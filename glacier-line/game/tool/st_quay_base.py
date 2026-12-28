"""where the quay and the streets of the village are: the edge above the water, both borders of every street, heights of the ground, places that have to stay free. Used by all st_quay_*.py, never inside of Blender"""
import sys,os,json; sys.dont_write_bytecode=True; HT=os.path.dirname(os.path.abspath(__file__))+'/'; sys.path.insert(0,HT); from st_lib import *; from cover import Tiles; from scipy.ndimage import gaussian_filter1d,uniform_filter1d
import village as VV
T_=Tiles()
def gz(x,y):
    """height of the ground as the tiles have it"""
    x,y=np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float)); return np.asarray(T_(x.ravel(),y.ravel())[0],float).reshape(x.shape)
class Track:
    """a curve on the map: at(s) -> place, direction, side (to the left of the direction)"""
    def __init__(s,P): P=np.asarray(P,float)[:,:2]; s.P=P; s.L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; t=np.gradient(P,axis=0); s.t=t/np.hypot(*t.T)[:,None]; s.end=s.L[-1]
    def at(s,u,o=0.):
        u,o=np.broadcast_arrays(np.asarray(u,float),np.asarray(o,float)); c=np.clip(u,0,s.end); p=np.stack([np.interp(c,s.L,s.P[:,i]) for i in(0,1)],-1); t=np.stack([np.interp(c,s.L,s.t[:,i]) for i in(0,1)],-1); t/=np.linalg.norm(t,axis=-1,keepdims=True); n=np.stack([-t[...,1],t[...,0]],-1); return p+t*(u-c)[...,None]+n*o[...,None],t,n
    def near(s,x,y):
        q=np.array([x,y],float); a=s.P[:-1]; d=s.P[1:]-a; k=np.clip(((q-a)*d).sum(1)/np.maximum((d*d).sum(1),1e-9),0,1); e=np.hypot(*(a+d*k[:,None]-q).T); i=int(np.argmin(e)); return s.L[i]+k[i]*(s.L[i+1]-s.L[i]),e[i]
def layer():
    """how much of every layer of paint the ground has: grid of .1 m made by W/quay/map0.py from the tiles is not needed, the tiles are asked directly"""
    from scipy.interpolate import LinearNDInterpolator; import glm; IX=json.load(open(PK+'land/index.json')); V,C=[],[]
    for k,(a,b,s,*_) in IX.items():
        if a>-20 or a+s<-290 or b>2850 or b+s<2560: continue
        Q,v,nn,c,f=glm.read(PK+'land/'+k+'.glm'); V.append(v[:,:2].astype(float)+np.array(Q['at'])[:2]); C.append(c[:,:8])
    V,C=np.concatenate(V),np.concatenate(C); m=(V[:,0]>-292)&(V[:,0]<-18)&(V[:,1]>2560)&(V[:,1]<2852); return LinearNDInterpolator(V[m],C[m])
def shore():
    """the edge of the old quay wall: metres from its west end, side = away from the water is negative"""
    a,t,_,L=VV.shore_line(); a=np.asarray(a,float)+[40,500]; i0,i1=int(L[VV.QUAY[0]]-1),int(L[VV.QUAY[1]]+1); return a,i0,i1
X0,Y0,X1,Y1,ST=-282.,2550.,-28.,2842.,.1
WALLS=dict(chalet_a=(-5.27,5.28,-5.17,5.18,'x-'),chalet_b=(-4.57,4.58,-4.77,4.78,'x-'),chalet_c=(-6.37,6.38,-5.77,5.78,'x-'),town_a=(-4.62,4.68,-5.32,5.28,'y-'),town_b=(-5.72,5.78,-5.97,5.93,'y-'),church=(-5.77,5.78,-2.82,10.63,'y-'),barn_a=(-3.37,3.38,-3.77,3.78,'y-'),barn_b=(-4.27,4.28,-4.87,4.88,'y-'))        # outer walls of the houses of town.py in their own axes, and the side of the door
def maps():
    """asphalt and quay as pictures of .1 m, from the tiles of the ground"""
    p=B+'geo/st_quay_maps.npz'
    if os.path.exists(p) and os.path.getmtime(p)>os.path.getmtime(PK+'land/index.json'): z=np.load(p); return {k:z[k].astype(np.float32) for k in z.files}
    import glm,quick; IX=json.load(open(PK+'land/index.json')); nx,ny=int((X1-X0)/ST),int((Y1-Y0)/ST); h=np.full((ny,nx),-50.,np.float32); C=np.zeros((ny,nx,3),np.float32)
    for k,(a,b,s,*_) in IX.items():
        if a>X1 or a+s<X0 or b>Y1 or b+s<Y0: continue
        Q,v,nn,c,f=glm.read(PK+'land/'+k+'.glm'); quick.ras(h,C,v.astype(float)+np.array(Q['at']),c[:,[0,1,5]].astype(float),f.astype(np.int64),X0,Y0,ST,False,np.array([-1.,0,0]))
    o=dict(lane=C[...,0],quay=C[...,1],path=C[...,2]); np.savez_compressed(p,**{k:v.astype(np.float16) for k,v in o.items()}); return o
def pick(A,x,y): return A[np.clip(((np.asarray(y)-Y0)/ST-.5).round().astype(int),0,A.shape[0]-1),np.clip(((np.asarray(x)-X0)/ST-.5).round().astype(int),0,A.shape[1]-1)]
def borders(A,soft=.45,least=6.,smooth=.9):
    """outlines of a layer of paint as curves with the paint on their right side: [Track]"""
    import cv2; G=cv2.GaussianBlur(A.astype(np.float32),(0,0),soft/ST); K,_=cv2.findContours((G>.5).astype(np.uint8),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE); o=[]
    for c in K:
        q=c[:,0,:].astype(float); edge=(q[:,0]<3)|(q[:,0]>A.shape[1]-4)|(q[:,1]<3)|(q[:,1]>A.shape[0]-4); P=np.c_[X0+(q[:,0]+.5)*ST,Y0+(q[:,1]+.5)*ST]; closed=not edge.any(); runs_=[P]
        if not closed:
            k=int(np.flatnonzero(edge)[0]); P=np.roll(P,-k,0); e=np.roll(edge,-k); i=0; runs_=[]
            while i<len(P):
                if e[i]: i+=1; continue
                j=i
                while j<len(P) and not e[j]: j+=1
                runs_.append(P[i:j]); i=j
        for R in runs_:
            if len(R)*ST*.9<least: continue
            d=np.r_[0,np.cumsum(np.hypot(*np.diff(np.vstack([R,R[:1]]) if closed else R,axis=0).T))]; R=np.vstack([R,R[:1]]) if closed else R; u=np.linspace(0,d[-1],int(d[-1]/.1)+1); R=np.stack([np.interp(u,d,R[:,i]) for i in(0,1)],1); m='wrap' if closed else 'nearest'; R=gaussian_filter1d(R,smooth/.1,axis=0,mode=m); T=Track(R[::2]); T.closed=closed; s=np.linspace(0,T.end,60); l=pick(A,*T.at(s,.4)[0].T).mean(); r=pick(A,*T.at(s,-.4)[0].T).mean()
            if l>r: T=Track(R[::-2]); T.closed=closed
            o.append(T)
    return o
def houses():
    """the houses of the village: name, place, 3x4 matrix, rectangle of the walls"""
    z=np.load(PL+'town.npz'); return [(n,M.astype(float),WALLS[n]) for n in WALLS for M in z[n] if X0<M[0,3]<X1 and Y0<M[1,3]<Y1]
def inhouse(x,y,HS,m=0.):
    r=np.zeros(np.broadcast(x,y).shape,bool)
    for n,M,(a,b,c,d,_) in HS: dx,dy=np.asarray(x)-M[0,3],np.asarray(y)-M[1,3]; u,v=dx*M[0,0]+dy*M[1,0],dx*M[0,1]+dy*M[1,1]; r|=(u>a-m)&(u<b+m)&(v>c-m)&(v<d+m)
    return r
def lay(p,d,hx,hy,dz=0.,cap=.012,roll=0.,size=1.):
    """a flat thing on the ground: x along d, y to the left, as steep as the ground below it, nowhere under it"""
    d=np.asarray(d,float); d=d/np.linalg.norm(d); n=np.array([-d[1],d[0]]); a,b=np.meshgrid([-1,-.5,0,.5,1],[-1,0,1],indexing='ij'); a,b=a.ravel()*hx,b.ravel()*hy; z=gz(p[0]+d[0]*a+n[0]*b,p[1]+d[1]*a+n[1]*b); c,*_=np.linalg.lstsq(np.c_[a,b,np.ones(len(a))],z,rcond=None); up=min(max((z-c[0]*a-c[1]*b-c[2]).max(),0),cap)
    x=np.array([*d,c[0]]); x/=np.linalg.norm(x); y=np.array([*n,c[1]+roll]); y-=x*(x@y); y/=np.linalg.norm(y); return np.c_[np.stack([x,y,np.cross(x,y)],1)*size,[p[0],p[1],c[2]+up+dz]]
def flat(p,d,z,pitch=0.,roll=0.): d=np.asarray(d,float); d=d/np.linalg.norm(d); x=np.array([*d,pitch]); x/=np.linalg.norm(x); y=np.array([-d[1],d[0],roll]); y-=x*(x@y); y/=np.linalg.norm(y); return np.c_[np.stack([x,y,np.cross(x,y)],1),[p[0],p[1],z]]
def segs(x,y,L):
    """distance to the nearest of some lines (x0,y0,x1,y1)"""
    q=np.stack(np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float)),-1); r=np.full(q.shape[:-1],1e9)
    for a,b,c,d in L: e=np.array([c-a,d-b]); k=np.clip(((q-[a,b])@e)/max(e@e,1e-9),0,1); r=np.minimum(r,np.linalg.norm(q-np.array([a,b])-k[...,None]*e,axis=-1))
    return r
def ray(x,y,yaw,back,ahead): s,c=math.sin(math.radians(yaw)),math.cos(math.radians(yaw)); return (x-s*back,y-c*back,x+s*ahead,y+c*ahead)
CARS=[ray(-148.,2741.01,81,26,16),ray(-196.2,2717.59,52,4,9),ray(-56.02,2774.64,-165,9,19),ray(-56.6,2780.,13.3,5,5),ray(-158.7,2647.3,13,3,3)]          # where the cars of the story start and come back
