"""stripes run evenly: next to the button strip the cloth of a blouse was pulled wide when its front was closed. The thread coordinate across the front is set anew:
one metre of cloth is one metre of thread, the stripes run up and down along the cloth and parallel to the button strip; what is left over spreads over the whole front panel.
venv/bin/python py/threads.py p00 [first=1.17]      (reads geo/cloth/c_p00.npz from z_dumpc.py, writes geo/cloth/u_p00.npz; sitio.py puts it in)"""
import sys,numpy as np, scipy.sparse as S
from scipy.sparse.linalg import spsolve
from scipy.sparse.csgraph import connected_components
def gradient(A):
    e1,e2=A[:,1]-A[:,0],A[:,2]-A[:,0]; n=np.cross(e1,e2); ar=np.maximum(np.linalg.norm(n,axis=1),1e-12); n=n/ar[:,None]; g1,g2=np.cross(e2,n)/ar[:,None],np.cross(n,e1)/ar[:,None]; return n,ar/2,np.stack([-(g1+g2),g1,g2],1)                 # a function's slope = sum of corner value times this
def even(x,V,c,aw,first=1.17,side=.27,top=1.27):
    u,v=c[...,0],c[...,1]; m=(aw[V].max(1)<.3)&(c[:,0,2]>.5)&(np.abs(u).max(1)<side+.05)&(v.max(1)<top+.05)&(v.min(1)>.70); f=np.flatnonzero(m); W=V[f]; n,ar,g=gradient(x[W]); du=(g*u[f][:,:,None]).sum(1); dv=(g*v[f][:,:,None]).sum(1); un=lambda q:q/np.maximum(np.linalg.norm(q,axis=1),1e-9)[:,None]
    # direction across: square to the threads that run up, smoothed over the neighbours
    nv=len(x); up=np.zeros((nv,3)); [np.add.at(up,W[:,k],un(dv)*ar[:,None]) for k in range(3)]; E=np.unique(np.sort(np.concatenate([W[:,[0,1]],W[:,[1,2]],W[:,[2,0]]]),1),axis=0); M=S.coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(nv,nv)).tocsr(); dg=np.maximum(np.asarray(M.sum(1)),1)
    for _ in range(60): up=.4*up+.6*(M@up)/dg
    d=up[W].mean(1); d=un(d-n*(d*n).sum(1)[:,None]); G=np.cross(d,n); s=np.sign(np.sum(ar*(G*du).sum(1))); G*=s; print('threads that ran the other way %',round(100*float(ar[(G*du).sum(1)<0].sum()/ar.sum()),1))
    ids=np.unique(W); re=np.full(nv,-1); re[ids]=np.arange(len(ids)); Q=re[W]; N=len(ids); I=np.repeat(Q,3,1).ravel(); J=np.tile(Q,(1,3)).ravel(); L=S.coo_matrix(((np.einsum('tik,tjk->tij',g,g)*ar[:,None,None]).ravel(),(I,J)),shape=(N,N)).tocsr(); b=np.zeros(N); np.add.at(b,Q.ravel(),((g*G[:,None]).sum(-1)*ar[:,None]).ravel())
    u0=np.zeros(N); k=np.zeros(N); np.add.at(u0,Q.ravel(),u[f].ravel()); np.add.at(k,Q.ravel(),1); u0/=k; v0=np.zeros(N); np.add.at(v0,Q.ravel(),v[f].ravel()); v0/=k; hold=np.clip((np.abs(u0)-side)/.03,0,1)+np.clip((v0-top)/.03,0,1); w=L.diagonal().mean()*5*hold
    # the two front edges: one thread runs down the whole edge
    e=np.sort(np.concatenate([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,0]]]),1); ue,cn=np.unique(e,axis=0,return_counts=True); rim=ue[(cn==1)]; rim=rim[(np.abs(u0[rim]).max(1)<.09)&(v0[rim].max(1)<first)&(hold[rim].max(1)==0)&(np.abs(v0[rim[:,0]]-v0[rim[:,1]])>1e-4)]; cc=connected_components(S.coo_matrix((np.ones(len(rim)),(rim[:,0],rim[:,1])),shape=(N,N)),directed=False)[1]; print('front edges',[(int((cc==q).sum()),x[ids[cc==q]].mean(0).round(2).tolist()) for q in np.unique(cc[rim[:,0]]) if (cc==q).sum()>8])
    R=S.coo_matrix((np.r_[np.ones(len(rim)),-np.ones(len(rim))],(np.r_[np.arange(len(rim))]*1 if 0 else np.r_[np.arange(len(rim)),np.arange(len(rim))],np.r_[rim[:,0],rim[:,1]])),shape=(max(len(rim),1),N)).tocsr(); H=L+S.diags(w+L.diagonal().mean()*1e-7)+(R.T@R)*L.diagonal().mean()*20; un_=spsolve(H.tocsc(),b+(w+L.diagonal().mean()*1e-7)*u0)
    gn=np.linalg.norm((g*un_[Q][:,:,None]).sum(1),axis=1); go=np.linalg.norm(du,axis=1); wq=lambda z:np.sort(z)[np.searchsorted(np.cumsum(ar[np.argsort(z)])/ar.sum(),[.02,.1,.5,.9,.98])].round(2); print('stripe density before',wq(go),'now',wq(gn))
    c=c.copy(); c[f,:,0]=un_[Q]; return c
if __name__=='__main__':
    B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/geo/cloth/'; p=sys.argv[1]; kv=dict(a.split('=') for a in sys.argv[2:]); q=np.load(B+f'c_{p}.npz'); r=np.load(B+f's_{p}.npz'); bn=[str(b) for b in np.load(B+f'pose_{p}.npz')['bn']]; ab=[i for i,b in enumerate(bn) if b.startswith(('upperarm','lowerarm','wrist','metacarpal','finger'))]; aw=(r['w']*np.isin(r['i'],ab)).sum(1)
    c=even(q['x'],q['V'],q['c'].astype(float),aw,**{k:float(v) for k,v in kv.items()}); np.savez(B+f'u_{p}.npz',c=c.astype(np.float32),T=q['T'])
