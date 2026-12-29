"""what an eye in the valley can see past the mountains: a line of the highest angle so far along every direction. shot.py leaves out what lies hidden behind a ridge (two thirds of all triangles).
Careful by design: the ground that hides is the lowest of its neighbourhood, what may be hidden is taken a little higher than it is."""
import os,json,math,numpy as np
B='/tmp/claude-0/s/952884577171/scratchpad/'; V=B+'b3d/game/valley/'
_M={}
def maps():
    """(lowest, highest) ground in squares of 8 m inside the valley, 20 m outside; made once, kept in valley/horizon.npz"""
    if _M: return _M
    F=V+'horizon.npz'
    if not os.path.exists(F) or os.path.getmtime(F)<os.path.getmtime(V+'quick.npz'):
        H=np.load(V+'quick.npz')['H'].astype(np.float32); b=H[:4096,:3584].reshape(1024,4,896,4); r=np.nan_to_num(np.load(B+'dem/r20.npy').astype(np.float32),nan=-50.); np.savez(F[:-4]+'_new.npz',lo=b.min((1,3)),hi=b.max((1,3)),r=r); os.replace(F[:-4]+'_new.npz',F)
    q=np.load(F); _M.update(lo=q['lo'],hi=q['hi'],r=q['r']); return _M
def ground(x,y,which):
    M=maps(); x,y=np.asarray(x,float),np.asarray(y,float); r=M['r'][np.clip(((y+18000)/20).astype(int),0,1799),np.clip(((x+18000)/20).astype(int),0,1799)]; r=r-(4. if which=='lo' else -4.)
    i,j=np.floor((y+2560)/8).astype(int),np.floor((x+3584)/8).astype(int); inn=(i>=0)&(i<1024)&(j>=0)&(j<896); return np.where(inn,M[which][np.clip(i,0,1023),np.clip(j,0,895)],r)
class Horizon:
    def __init__(s,eye,yaw,fov,step=.1,far=32000.):
        s.p=np.array(eye,float); w=fov/2+4; s.a0=yaw-w; s.st=step; s.n=int(2*w/step)+1; d=[12.]
        while d[-1]<far: d.append(d[-1]+max(4.,d[-1]*.004))
        s.d=np.array(d); a=np.radians(s.a0+step*np.arange(s.n)); X=s.p[0]+np.outer(np.sin(a),s.d); Y=s.p[1]+np.outer(np.cos(a),s.d); t=(ground(X,Y,'lo')-1.-s.p[2])/s.d[None]; s.m=np.maximum.accumulate(t,1)                      # tangent of the highest angle up to here
        # one direction may look through a gap that its neighbour has not: the lowest of three neighbours counts
        m=s.m.copy(); m[1:]=np.minimum(m[1:],s.m[:-1]); m[:-1]=np.minimum(m[:-1],s.m[1:]); s.m=m
    def free(s,x,y,top,r=0.,near=200.):
        """is the point (or a thing of radius r) with its upper end at height top above every ridge between it and the eye"""
        x,y,top,r=np.broadcast_arrays(np.asarray(x,float),np.asarray(y,float),np.asarray(top,float),np.asarray(r,float)); dx,dy=x-s.p[0],y-s.p[1]; d=np.hypot(dx,dy); a=(np.degrees(np.arctan2(dx,dy))-s.a0+180)%360-180; i=np.clip(np.round(a/s.st).astype(int),0,s.n-1); c=np.maximum(d-r-12.,1.); k=np.clip(np.searchsorted(s.d,c)-1,0,len(s.d)-1)
        w=np.clip(np.degrees(np.arctan2(r,np.maximum(d,1.)))/s.st,0,s.n).astype(int); m=s.m[i,k]
        for q in(-1.,-.5,.5,1.): m=np.minimum(m,s.m[np.clip(i+(q*w).astype(int),0,s.n-1),k])
        u=top-s.p[2]; return (d-r<near)|(u/np.where(u>0,np.maximum(d-r,1.),d+r)>=m-.002)
    def tile(s,x,y,size,above=32.):
        """is any piece of this square of ground, with the trees that may stand on it, to be seen"""
        n=int(min(max(size/16.,8),64)); g=(np.arange(n)+.5)*size/n; X,Y=np.meshgrid(x+g,y+g); h=ground(X,Y,'hi')
        for a,b in((-.45,0),(.45,0),(0,-.45),(0,.45)): h=np.maximum(h,ground(X+a*size/n,Y+b*size/n,'hi'))
        return bool(s.free(X,Y,h+above,size/n*.72).any())
if __name__=='__main__':
    import sys,time; e=[float(q) for q in sys.argv[1].split(',')]; yaw,fov=float(sys.argv[2]),float(sys.argv[3]); t=time.time(); H=Horizon(e,yaw,fov); print('line',round(time.time()-t,1),'s'); PK=B+'b3d/game/pkg/'
    def sees(x,y,r,m=4.): dx,dy=x-e[0],y-e[1]; d=math.hypot(dx,dy); a=abs((math.degrees(math.atan2(dx,dy))-yaw+180)%360-180); return d<r+30 or a<fov/2+m+math.degrees(math.asin(min(r/max(d,r+1e-6),1)))
    for f in('land','crag','far'):
        I=json.load(open(PK+f+'/index.json')); a=[(k,v) for k,v in I.items() if sees(v[0]+v[2]/2,v[1]+v[2]/2,v[2]*.72)]; b=[k for k,v in a if H.tile(*v[:3])]; print(f,len(I),'in the angle',len(a),'to be seen',len(b),round(time.time()-t,1),'s')
    # the check: every place of the ground that a fine ray really meets (2 m map, no margins) must lie in a square that is kept
    Q=np.load(V+'quick.npz')['H']; R=maps()['r']; a=np.radians(yaw+np.arange(-fov/2,fov/2,.125)); d=[14.]
    while d[-1]<30000: d.append(d[-1]+max(2.,d[-1]*.0015))
    d=np.array(d); X,Y=e[0]+np.outer(np.sin(a),d),e[1]+np.outer(np.cos(a),d); i,j=((Y+2560)/2).astype(int),((X+3584)/2).astype(int); inn=(i>=0)&(i<4096)&(j>=0)&(j<3584); h=np.where(inn,Q[np.clip(i,0,4095),np.clip(j,0,3583)],R[np.clip(((Y+18000)/20).astype(int),0,1799),np.clip(((X+18000)/20).astype(int),0,1799)])
    t=(h-e[2])/d[None]; m=np.maximum.accumulate(t,1); see=t>=np.c_[np.full(len(a),-9.),m[:,:-1]]; px,py=X[see],Y[see]; bad=0
    for f in('land','far'):
        I=json.load(open(PK+f+'/index.json'))
        for k,v in I.items():
            q=(px>=v[0])&(px<v[0]+v[2])&(py>=v[1])&(py<v[1]+v[2])
            if q.any() and not H.tile(*v[:3]): bad+=1; print('  LOST',f,k,int(q.sum()))
    print('places seen',len(px),'squares wrongly left out',bad)
