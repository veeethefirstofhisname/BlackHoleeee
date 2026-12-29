"""lids over holes that eyes.py has found: small own models story/patch_*, with materials that exist already. Needs no Blender.
st_patch.py        writes game/pkg/story/patch_*.glm, place/st_patch.json and .npz; afterwards hull.py story and world_data.py all
patch_tunnel_N     a sleeve of rock behind the lining and the broken rock of the railway tunnels: the joints between two kinds of wall let the sky through
patch_end_N        blackness at both ends of the line, as if the tunnel went on
patch_exit         floor between the gallery and the platform of the hidden siding
patch_mouth_N      bed under the ballast in the mouth of every tunnel
patch_siding       ground between the end of the bed and the buffer of the hidden siding
patch_exit_back    the collar of that doorway once more with its faces turned round: it was seen from behind"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np,json,glm,eyes as EY
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/'; PK=B+'pkg/'; PL=B+'place/'; J={}; Q={}
ROCK=[0,0,0,0,.6,.5,0,.2]; FLOOR=[0,0,.5,0,.55,0,0,.3]
def put(name,v,f,lib,slot,ch,what,solid=None):
    """one model with flat faces: v points in the world, f triangles that are seen from the side where they run against the clock"""
    v,f=np.asarray(v,float),np.asarray(f,int); at=np.round(v.mean(0),2); P=v[f].reshape(-1,3); n=np.cross(P[1::3]-P[0::3],P[2::3]-P[0::3]); n/=np.linalg.norm(n,axis=1,keepdims=True); k=len(P)
    glm.write(PK+'story/'+name+'.glm',P-at,np.repeat(n,3,0),np.tile(np.array(ch,np.float32),(k,1)),np.arange(k).reshape(-1,3),[[slot,0,k//3]],.0005,14,[1/1024.]*8,name='story/'+name,lib=lib,kind='solid',at=[0.,0.,0.])
    J['story/'+name]=dict(what=what,solid=solid); Q['story__'+name]=np.array([[1,0,0,at[0]],[0,1,0,at[1]],[0,0,1,at[2]]],float).reshape(1,3,4)
def grid(P,flip=False):
    """rows of points -> triangles"""
    r,c=P.shape[:2]; i,j=np.meshgrid(np.arange(r-1),np.arange(c-1),indexing='ij'); a=(i*c+j).ravel(); f=np.concatenate([np.stack([a,a+1,a+c+1],1),np.stack([a,a+c+1,a+c],1)]); return P.reshape(-1,3),f[:,::-1] if flip else f
def main():
    x,P,fl=EY.line('rail'); t=EY.side(P); R=np.c_[t[:,1],-t[:,0],0*t[:,0]]; tun=(fl&1)>0; e=np.flatnonzero(np.diff(np.r_[0,tun.astype(int),0])); T=list(zip(e[::2],e[1::2]-1)); i0=int(-x[0])
    prof=np.array([(-3.85,-1.5),(-3.85,3.2),(-3.3,5.0),(-2.0,6.35),(0,6.85),(2.0,6.35),(3.3,5.0),(3.85,3.2),(3.85,-1.5),(-3.85,-1.5)]); up=np.array([0,0,1.]); n=0; at=lambda k,p:P[k][:,None]+R[k][:,None]*p[None,:,0,None]+up*p[None,:,1,None]
    for a,b in T:
        for c,d in ([(a,b)] if not a<=i0+254<=b else [(a,i0+236),(i0+352,b)]):
            c+=3 if c==a and a>0 else 0; d-=3 if d==b and b<len(x)-1 else 0
            if d-c<4: continue
            for s in range(c,d,120):
                k=np.unique(np.r_[np.arange(s,min(s+120,d),3),min(s+120,d)]); v,f=grid(at(k,prof)); mid=P[k[len(k)//2]]+up*2; q=v[f]; m=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]); g=np.einsum('ij,ij->i',m,mid-q.mean(1)) ; f=f if np.median(np.sign(g))>0 else f[:,::-1]; put('patch_tunnel_%d'%n,v,f,'game','tunnel_rock',ROCK,'tunnel'); n+=1
    for j,(k,s) in enumerate(((0,1),(len(x)-1,-1))):
        o=P[k]+np.r_[t[k],0]*.15*s; c=np.array([o+R[k]*u+up*w for u,w in((-3.9,-1.55),(3.9,-1.55),(3.9,6.9),(-3.9,6.9))]); f=np.array([[0,1,2],[0,2,3]]); m=np.cross(c[1]-c[0],c[2]-c[0]); f=f if m@np.r_[t[k],0]*s>0 else f[:,::-1]; put('patch_end_%d'%j,c,f,'st_houses','ho_dark',[0]*8,'tunnel','ROCK')
    e=np.array([196.85,390.65]); u=np.array([.523,.852]); w=np.array([.852,-.523]); c=np.array([[*(e+u*q[0]+w*q[1]),269.985] for q in((-2.75,-1.30),(-2.75,1.35),(-1.85,1.40),(.20,-1.40))]); f=np.array([[0,1,2],[0,2,3]]); f=f if np.cross(c[1]-c[0],c[2]-c[0])[2]>0 else f[:,::-1]; put('patch_exit',c,f,'st_gallery','gallery_floor',FLOOR,'tunnel')
    import eyes; M,G=eyes.listed(); on={M[m][0]:mm[0] for m,mm in G if len(mm)}; V=[];F=[];n=0                          # the collar of the doorway is seen from behind: the same faces once more, turned round, 5 mm behind
    for q in('story/gallery_tube_12','story/siding_tunnel_1'):
        hd,v,nn,c,f=glm.read(PK+q+'.glm'); v=v@on[q][:,:3].T+on[q][:,3]
        for s,i,k in hd['parts']:
            if not any(b in s for b in('concrete','rock')): continue
            t=f[i:i+k]; m=np.linalg.norm(v[t].mean(1)-np.array([196.3,389.8,271.2]),axis=1)<2.3; t=t[m]
            if not len(t): continue
            w=v[t]; o=np.cross(w[:,1]-w[:,0],w[:,2]-w[:,0]); o/=np.maximum(np.linalg.norm(o,axis=1),1e-9)[:,None]; w=w-o[:,None]*.005; V.append(w[:,::-1].reshape(-1,3)); F.append(np.arange(len(t)*3).reshape(-1,3)+n); n+=len(t)*3
    put('patch_exit_back',np.concatenate(V),np.concatenate(F),'game','tunnel_rock',ROCK,'tunnel')
    e=np.array([197.35,396.45]); u=np.array([-.44,.90]); w=np.array([.90,.44]); c=np.array([[*(e+u*q[0]+w*q[1]),269.86] for q in((-1.2,-1.75),(-1.2,1.2),(1.2,1.62),(1.2,-1.75))]); put('patch_siding',c,np.array([[0,1,2],[0,2,3]]),'game','tunnel_rock',ROCK,'tunnel')
    n=0
    for a,b in T:
        for k0,s in((a,-1),(b,1)):
            if not 4<k0<len(x)-5: continue
            k=np.array([k0-3*s,k0-s,k0+s,k0+2*s]); k=np.sort(k); v,f=grid(at(k,np.array([(-3.3,-1.0),(-1.5,-.98),(0,-.96),(1.5,-.98),(3.3,-1.0)]))); q=np.cross(v[f[0,1]]-v[f[0,0]],v[f[0,2]]-v[f[0,0]])[2]; put('patch_mouth_%d'%n,v,f if q>0 else f[:,::-1],'game','tunnel_rock',ROCK,'tunnel'); n+=1
    x2,P2,_=EY.line('siding'); t2=EY.side(P2); R2=np.c_[t2[:,1],-t2[:,0],0*t2[:,0]]; bed=np.array([(-3.45,-.50),(-3.25,-.98),(0,-.98),(3.25,-.98),(3.45,-.50)])          # rock under the whole siding: between ballast, kerb and gate the sky shone through
    for j,(a,b) in enumerate(((250,282),(282,314),(314,344))): k=np.searchsorted(x2,np.minimum(np.arange(a,b+.1,2.),x2[-1])); k=np.minimum(k,len(x2)-1); v,f=grid(P2[k][:,None]+R2[k][:,None]*bed[None,:,0,None]+up*bed[None,:,1,None]); q=np.cross(v[f[0,1]]-v[f[0,0]],v[f[0,2]]-v[f[0,0]])[2]; put('patch_bed_%d'%j,v,f if q>0 else f[:,::-1],'game','tunnel_rock',ROCK,'tunnel')
    json.dump(dict(models=J,lamps=[]),open(PL+'st_patch.json','w'),indent=0); np.savez(PL+'st_patch.npz',**Q); print(len(J),'patches',sorted(J)[:6])
if __name__=='__main__': main()
