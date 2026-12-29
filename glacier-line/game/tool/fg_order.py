"""fg_order.py: keeps the clothes of a figure in their order after they have been made simpler.
The full mesh of every garment lies cleanly over the one below it, a millimetre or two apart. The simple mesh has flat triangles of half a centimetre: there the inner garment can come through in dark, torn looking patches.
    order(T, full, say)   T, full: {slot: dict(v, f, part, inside, at)}   moves points of T[slot]['v'] by a few tenths of a millimetre
part: number of the garment a point belongs to; inside: 1 on the inner side of a cloth; at: number of the point in the raw data. The simple mesh has only points of the full one, so the full one can be asked, for every single point,
how far the other garment lies below or above it. Nothing is moved where the full mesh has another order (a collar that is folded over another one) or no neighbour at all: guessing there tore the collars."""
import numpy as np
from scipy.spatial import cKDTree
from fg_rig import ARM,kin
unit=lambda a:a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
def dense(v,f,step):
    """points all over the triangles, with the number of their triangle"""
    a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]; l=np.maximum.reduce([np.linalg.norm(b-a,axis=1),np.linalg.norm(c-b,axis=1),np.linalg.norm(a-c,axis=1)]); k=np.clip(np.ceil(l/step),1,14).astype(int); P=[];J=[]
    for q in np.unique(k):
        i=np.nonzero(k==q)[0]; g=[(x/q+1/(3*q),y/q+1/(3*q)) for x in range(q) for y in range(q-x)]+[(x/q+2/(3*q),y/q+2/(3*q)) for x in range(q) for y in range(q-x-1)]
        for x,y in g: P.append(a[i]*(1-x-y)+b[i]*x+c[i]*y); J.append(i)
    return np.concatenate(P),np.concatenate(J)
class Skin:
    """the outer side of one garment: asks how far a point lies above it"""
    def __init__(s,v,f,step=.0030): s.v,s.f=v,f; n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); s.n=unit(n); s.P,s.J=dense(v,f,step); s.t=cKDTree(s.P)
    def above(s,X,reach):
        """height over the nearest triangle (minus: below), its normal, and whether there is one"""
        d,j=s.t.query(X,distance_upper_bound=reach,workers=2); ok=np.isfinite(d); j=np.where(ok,j,0); t=s.J[j]; q=X-s.v[s.f[t,0]]; h=(q*s.n[t]).sum(1); side=np.linalg.norm(X-s.P[j]-s.n[t]*((X-s.P[j])*s.n[t]).sum(1)[:,None],axis=1); return h,s.n[t],ok&(side<.0045),t
W3=np.array([[1,0,0],[0,1,0],[0,0,1],[.5,.5,0],[0,.5,.5],[.5,0,.5],[1/3,1/3,1/3],[.66,.17,.17],[.17,.66,.17],[.17,.17,.66]])
def follow(lower,X,N,near=.010,far=.030):
    """how the points X (normals N) of a garment move with the ones below it. lower: [(v, f, W)] with the weights of their points. Gives weights and how much they count: all of it up to a centimetre, nothing beyond three"""
    best=np.full(len(X),9.); out=None
    for v,f,W in lower:
        S=Skin(v,f,.005); d,j=S.t.query(X,distance_upper_bound=far,workers=2); ok=np.isfinite(d); t=S.J[np.where(ok,j,0)]; ok&=(S.n[t]*N).sum(1)>.25; c=S.v[S.f[t]]; h=np.abs(((X-c[:,0])*S.n[t]).sum(1)); w=1/(np.linalg.norm(c-S.P[np.where(ok,j,0)][:,None],axis=2)+5e-4); w/=w.sum(1,keepdims=True); Y=(W[S.f[t]]*w[...,None]).sum(1)
        out=np.zeros((len(X),W.shape[1])) if out is None else out; q=ok&(np.where(ok,d,9.)<best); out[q]=Y[q]; best[q]=np.maximum(h,np.where(ok,d,9.)-.003)[q]
    x=np.clip((best-near)/(far-near),0,1); return out,(1-x*x*(3-2*x))*(best<8)
def hold(G,pairs,poses,bend,four,stiff,say=print,rounds=4,reach=.030):
    """keeps the order while somebody moves. The figure is put into every pose; where something worn below comes through, the points of the outer garment take over the weights of what they lie on, so that both move as one there.
    G: {garment: dict(v, n, W, f)} points, directions and weights in the rest pose, f: its outer faces; pairs: [(inner, outer)], from the skin outwards; poses: {name: what bend() takes}; changes G[..]['W']"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    outer=list(dict.fromkeys(b for _,b in pairs)); start={b:G[b]['W'].copy() for b in outer}; share={b:np.zeros(len(G[b]['v'])) for b in outer}; no={}; first=None
    for x,g in G.items():
        f=g['f']; n=len(g['v']); e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); e=np.unique(np.sort(e,1),axis=0); g['e']=e; g['u']=np.unique(f); M=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); g['M']=coo_matrix((1/np.maximum(np.asarray(M.sum(1)).ravel(),1),(np.arange(n),np.arange(n))),shape=(n,n))@M; g['alone']=np.asarray(M.sum(1)).ravel()==0
        c=connected_components(M,directed=False)[1]; big=np.bincount(c[g['u']]); g['main']=np.nonzero(np.isin(c,np.nonzero(big>.3*big.max())[0]))[0]                                    # the cloth itself (two pieces when it is a pair: socks, shoes); buttons, loops and patches are pieces of their own that lie on it
    W0={x:g['W'].astype(np.float32) for x,g in G.items()}; close=lambda x,i,y,j,far=.12: (((G[x]['v'][i]-G[y]['v'][j])**2).sum(1)<far*far)&(np.minimum(W0[x][i],W0[y][j]).sum(1)>.25)          # near one another at rest and on the same part of the body: a cuff beside the hip belongs to the arm
    def through(X):
        """per outer garment the points that lie wrong in this pose"""
        A={x:bend(g['v'],g['n'],*four(g['W']),X) for x,g in G.items()}; S={x:Skin(A[x][0],G[x]['f'],.0055) for x in G}; bad={b:np.zeros(len(G[b]['v']),bool) for b in outer}
        for a,b in pairs:                                                                    # only what lies on one another at rest as well: a sleeve that touches the thigh of somebody who sits is no fault
            u=G[b]['u']; h,m,ok,t=S[a].above(A[b][0][u],reach); ok&=(A[b][1][u]*m).sum(1)>.2; ok&=close(a,G[a]['f'][np.maximum(t,0),0],b,u); bad[b][u[ok&(h<.0001)]]=True; u=G[a]['u']; h,m,ok,t=S[b].above(A[a][0][u],reach); ok&=(A[a][1][u]*m).sum(1)>.2; ok&=close(b,G[b]['f'][np.maximum(t,0),0],a,u); bad[b][G[b]['f'][t[ok&(h>-.0001)]].ravel()]=True
        return bad
    def grown(p,e,k,by):
        for _ in range(k): q=p.copy(); np.maximum.at(q,e[:,0],by*p[e[:,1]]); np.maximum.at(q,e[:,1],by*p[e[:,0]]); p=q
        return p
    before=None; rest=through(poses['rest']); no={b:grown(rest[b].astype(float),G[b]['e'],3,1.)>.5 for b in outer}                                                      # collars that are folded over another one and the like: their order is meant that way
    for r in range(rounds+1):
        worst={}; sum_={b:np.zeros(len(G[b]['v']),bool) for b in outer}
        for n,X in poses.items():
            if n=='rest': continue
            bad=through(X); c=0
            for b in outer: q=bad[b]&~no[b]; sum_[b]|=q; c+=int(q.sum())
            worst[n]=c
        first=first or dict(worst); say('    in motion, points that lie wrong:',' '.join(f'{n} {c}' for n,c in worst.items()))
        if r==rounds or not sum(worst.values()) or (before is not None and sum(worst.values())>.97*before): break
        before=sum(worst.values())
        for b in outer:
            g=G[b]; low=[a for a,c in pairs if c==b]
            if not sum_[b].any(): continue
            Y,t=follow([(G[a]['v'],G[a]['f'],G[a]['W']) for a in low],g['v'],g['n'],.10,.13); share[b]=np.maximum(share[b],grown(sum_[b].astype(float),g['e'],11,.90))*(t>.5)*kin(start[b],Y); s=share[b][:,None]; W=start[b]*(1-s)+Y*s; k=np.minimum(1,2*s)*.6
            for _ in range(5): W=W*(1-k)+(g['M']@W)*k*(~g['alone'])[:,None]+W*k*g['alone'][:,None]
            small=np.ones(len(W),bool); small[g['main']]=False
            on_arm=start[b][:,ARM].sum(1)>.5
            for sd in(False,True):                                                               # a cuff lies on the sleeve, never on the hem beside which it hangs
                q=np.nonzero(small&(on_arm==sd))[0]; m=g['main'][on_arm[g['main']]==sd]
                if len(q) and len(m)>2: d,j=cKDTree(g['v'][m]).query(g['v'][q],k=3); w=1/(d+.0005); o=d[:,0]<.06; W[q[o]]=((W[m][j]*w[...,None]).sum(1)/w.sum(1)[:,None])[o]            # a cuff whose sleeve is cut away below a jacket has no cloth of its own beside it: it keeps what it has, instead of taking it from the other arm
                elif len(q): W[q]=start[b][q]
            g['W']=stiff(b,W/np.maximum(W.sum(1,keepdims=True),1e-9))
    return first,worst
def order(T,full,say=print,gap=.0011,reach=.011,rounds=5,most_=.0025):
    G=[]                                                                                     # every garment: slot, part, its outer faces in the simple mesh and in the full one
    for k in T:
        p=T[k]['part'][T[k]['f'][:,0]]; q=full[k]['part'][full[k]['f'][:,0]]; i=T[k]['inside'][T[k]['f']].min(1)>.5; j=full[k]['inside'][full[k]['f']].min(1)>.5
        for g in np.unique(p):
            if (p==g).sum()>60 and (q==g).sum()>60: G.append(dict(k=k,g=int(g),out=np.nonzero((p==g)&~i)[0],fo=full[k]['f'][(q==g)&~j]))
    V={k:np.asarray(T[k]['v'],float).copy() for k in T}; same={k:np.unique(np.round(V[k]*1e5).astype(np.int64),axis=0,return_inverse=True)[1].reshape(-1) for k in T}            # points at the same place (seams of the picture) always move together
    here={}
    for k in T: q=np.full(int(max(full[k]['at'].max(),T[k]['at'].max()))+1,-1); q[full[k]['at']]=np.arange(len(full[k]['at'])); here[k]=q[T[k]['at']]
    for a in G: a['S']=Skin(full[a['k']]['v'],a['fo'],.004)
    def asked(a,b):
        """for every point of the outer faces of a, in the full mesh: how high it lies above b (nan: b is not near, or looks the other way)"""
        M=full[a['k']]; u=np.unique(a['fo']); n=np.zeros((len(M['v']),3)); fn=np.cross(M['v'][a['fo'][:,1]]-M['v'][a['fo'][:,0]],M['v'][a['fo'][:,2]]-M['v'][a['fo'][:,0]]); [np.add.at(n,a['fo'][:,c],fn) for c in range(3)]
        h,m,ok,_=b['S'].above(M['v'][u],reach); ok&=(unit(n[u])*m).sum(1)>.3; H=np.full(len(M['v']),np.nan); H[u[ok]]=h[ok]; return H
    pairs=[]
    for i,a in enumerate(G):
        for b in G[i+1:]:
            x,y=asked(a,b),asked(b,a); p,q=x[~np.isnan(x)],y[~np.isnan(y)]
            if len(p)+len(q)<40: continue
            m=(np.sign(p).sum()-np.sign(q).sum())/(len(p)+len(q))
            if abs(m)>.25: pairs.append((a,b,x,y) if m<0 else (b,a,y,x))                     # (the inner one, the outer one, heights of the inner one over the outer one: minus, heights of the outer one: plus)
    def room(g,H,sg):
        """per outer face of garment g in the simple mesh: how much room the full mesh leaves there; 0: leave this face alone"""
        i=here[g['k']][T[g['k']]['f'][g['out']]]; h=np.where(i>=0,H[np.maximum(i,0)],np.nan)*sg; ok=~np.isnan(h); w=np.where(ok,h,9.).min(1); return np.where(ok.any(1)&(w>.0002),np.clip(w*.8,.0002,gap),0.)
    R=[(a,b,room(a,x,-1.),room(b,y,1.)) for a,b,x,y in pairs]; moved=0; left=0; first=None
    for r in range(rounds):
        push={k:np.zeros((len(V[k]),3)) for k in V}; most={k:np.zeros(len(V[k])) for k in V}; bad=0
        def press(k,f,d,n):
            """triangles f of slot k have to go by d along n: shared out to their corners, the largest wish counts"""
            for c in range(3):
                i=f[:,c]; o=np.argsort(d); i,dd,nn=i[o],d[o],n[o]; w=dd>most[k][i]; push[k][i[w]]=nn[w]*dd[w][:,None]; most[k][i[w]]=dd[w]
        for a,b,ra,rb in R:
            fa=T[a['k']]['f'][a['out']]; fb=T[b['k']]['f'][b['out']]
            for (f,k,rm,sg,share),S in (((fb,b['k'],rb,1.,1.),Skin(V[a['k']],fa)),((fa,a['k'],ra,-1.,.6),Skin(V[b['k']],fb))):      # the outer garment goes out; and a corner of the inner one that stands out through a large flat triangle goes in
                j=np.nonzero(rm>0)[0]
                if not len(j): continue
                X=(V[k][f[j]][:,None]*W3[None,:,:,None]).sum(2).reshape(-1,3); h,n,ok,_=S.above(X,reach); t=np.repeat(j,len(W3)); nf=unit(np.cross(V[k][f[:,1]]-V[k][f[:,0]],V[k][f[:,2]]-V[k][f[:,0]]))[t]
                need=rm[t]-sg*h; q=ok&((nf*n).sum(1)>.3)&(need>1e-5)&(need<.006); bad+=int((q&(sg*h<0)).sum()); press(k,f[t[q]],np.minimum(need[q],.002)*share,n[q]*sg)
        for k in V:                                                                          # the same place moves the same way; what lies between moves along a little; nobody goes farther than a few millimetres
            u=same[k]; m=np.zeros((u.max()+1,3)); g=np.zeros(u.max()+1); o=np.argsort(most[k]); m[u[o]]=push[k][o]; g[u[o]]=most[k][o]; f=u[T[k]['f']]; e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); c=np.bincount(e.ravel(),minlength=len(g)); s=np.stack([np.bincount(e[:,0],m[e[:,1],q],len(g))+np.bincount(e[:,1],m[e[:,0],q],len(g)) for q in range(3)],1)/np.maximum(c,1)[:,None]; m=np.where((np.linalg.norm(s,axis=1)*.7>g)[:,None],s*.7,m)
            d=V[k]+m[u]-T[k]['v']; l=np.linalg.norm(d,axis=1); V[k]=T[k]['v']+d*np.minimum(1.,most_/np.maximum(l,1e-9))[:,None]; moved=max(moved,float(np.linalg.norm(V[k]-T[k]['v'],axis=1).max()))
        first=bad if first is None else first; left=bad
    for k in T: T[k]['v']=V[k]
    say(f'   order of the clothes: {len(pairs)} pairs; {first} places came through, {left} in the last round; points moved by at most {moved*1000:.1f} mm'); return first,left,[(a['k'],a['g'],b['k'],b['g']) for a,b,_,_ in pairs]
