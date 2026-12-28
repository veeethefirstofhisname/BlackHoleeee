"""which triangles of a mesh look the wrong way: for the packer, because Unreal does not draw the back of a surface (Blender does, so nobody notices it there).
wrong(v,t) -> bool for every triangle.   v: points (n,3), t: triangles (m,3) as numbers of points. Turn these round (swap two corners) and turn their directions (normals) too.
What it does: points at the same place count as one; neighbours have to use their common edge in opposite directions. A body whose faces disagree is put right as a whole:
when it is closed its volume decides, when it is open the side with the larger area wins. A body that agrees with itself but is inside out is turned only when it is closed and small
(thinner than `room` metres in one direction): the inside of a room is a closed box that looks inwards on purpose.
Alone: python st_coach_wind.py library ...     counts the wrong triangles in game/raw/<library> (nothing is changed)"""
import sys,numpy as np; sys.dont_write_bytecode=True
def wrong(v,t,step=1e-5,room=.60):
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    v=np.asarray(v,float); t=np.asarray(t).astype(np.int64); m=len(t); out=np.zeros(m,bool)
    if not m: return out
    g=np.unique(np.round(v/step).astype(np.int64),axis=0,return_inverse=True)[1].reshape(-1)[t]; n=int(g.max())+1; ok=(g[:,0]!=g[:,1])&(g[:,1]!=g[:,2])&(g[:,2]!=g[:,0]); F=np.flatnonzero(ok); g=g[ok]
    if not len(F): return out
    a=g.reshape(-1); b=np.roll(g,-1,1).reshape(-1); own=np.repeat(F,3); up=a<b; key=np.where(up,a*n+b,b*n+a); o=np.argsort(key,kind='stable'); _,st,cn=np.unique(key[o],return_index=True,return_counts=True); two=st[cn==2]; i,j=o[two],o[two+1]; same=up[i]==up[j]; fi,fj=own[i],own[j]
    e0=np.r_[fi,fi+m]; e1=np.r_[np.where(same,fj+m,fj),np.where(same,fj,fj+m)]; lab=connected_components(coo_matrix((np.ones(len(e0),np.int8),(e0,e1)),shape=(2*m,2*m)),directed=False)[1]; p,q=lab[:m],lab[m:]; body=np.minimum(p,q); keep=p==body; nb=int(body.max())+1      # every triangle twice, as it is and turned round: a body falls into two halves
    P=v[t]; mid=np.zeros((nb,3)); w=np.bincount(body,minlength=nb).astype(float); mid=np.stack([np.bincount(body,P[...,k].mean(1),minlength=nb) for k in range(3)],1)/np.maximum(w,1)[:,None]; Q=P-mid[body][:,None]; c=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); area=np.linalg.norm(c,axis=1)/2; vol=np.einsum('ij,ij->i',Q[:,0],np.cross(Q[:,1],Q[:,2]))/6; s=np.where(keep,1.,-1.)
    V=np.bincount(body,vol*s,minlength=nb); A=np.bincount(body,area*s,minlength=nb); openb=np.zeros(nb,bool); openb[body[own[np.repeat(st,cn)[np.repeat(cn,cn)!=2]]]] = True if (cn!=2).any() else False
    openb[:]=False; bad=np.repeat(cn!=2,cn); openb[body[own[o[bad]]]]=True; mixed=np.bincount(body,keep,minlength=nb); mixed=(mixed>0)&(mixed<w); twist=np.zeros(nb,bool); twist[body[p==q]]=True
    lo=np.full((nb,3),1e9); hi=-lo; [np.minimum.at(lo,body,P[:,k]) for k in range(3)]; [np.maximum.at(hi,body,P[:,k]) for k in range(3)]; thin=(hi-lo).min(1)<room; size=np.abs(np.bincount(body,area,minlength=nb))**1.5
    side=np.where(openb,A>=0,V>=0); turn_half=~side                                       # True: the half called keep is the wrong one
    out=np.where(turn_half[body],keep,~keep); agree=~mixed; stay=twist|(agree&(openb|~thin|(np.abs(V)<1e-6*size))); out[stay[body]]=False; out[~ok]=False; return out
if __name__=='__main__':
    import json,os,re; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import looks; T='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/raw/'
    for lib in sys.argv[1:]:
        I=json.load(open(T+lib+'/index.json')); n=w=o=0; ar=0.; S={}
        for k,m in I['meshes'].items():
            if not m: continue
            z=np.load(T+lib+'/'+m['file']); t=z['lv'][z['t']]; v=z['v'].astype(float)
            if not len(t) or len(t)>4e6: continue
            q=wrong(v,t); n+=len(t); w+=int(q.sum())
            if q.any():
                x=[re.sub(r'\.\d+$','',str(s)) for s in m['mats']] or ['']; tm=np.minimum(z['tm'],len(x)-1); one=np.array([(lib,s) not in looks.BACK and lib!='table' for s in x])[tm]; P=v[t[q&one]]; o+=int((q&one).sum()); ar+=float(np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1).sum()/2)
                for i in np.unique(tm[q&one]): S[x[i]]=S.get(x[i],0)+int((q&one&(tm==i)).sum())
        print('%-14s triangles %9d  wrong way round %7d  of these on materials with one side %7d (%.1f m2)'%(lib,n,w,o,ar),dict(sorted(S.items(),key=lambda e:-e[1])[:6]),flush=True)
