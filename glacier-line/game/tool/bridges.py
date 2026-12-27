"""stone bridges for roads and railway in the valley: spans follow the line, piers go down to the ground
bridges.py"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from roads import *; from ground import BRIDGE; from stone import ROAD,RAIL
def M4(x,y,z,p): return np.stack([x,y,z,p],1)
def road(G,Hh):
    g=np.random.default_rng(7); W={}; add=lambda n,m:W.setdefault(n,[]).append(m); MOD=[glm.read(PK+'mod/arch_road_%d.glm'%i) for i in(0,1)]; R0=ROAD; hx=(R0['L']-2*R0['R'])/2; zs=-(R0['R']+R0['ring']+R0['fill']); IDX={}; os.makedirs(PK+'bridge',exist_ok=True); log=[]
    for nm in('gorge','ridge','east','west','forest'):
        l=G.net.ways[nm]; R=l.right()
        for a,b in runs(l.bridge):
            s0,s1=l.s[a]-.5,l.s[b]+.5; n=max(int(round((s1-s0)/R0['L'])),1); S=np.linspace(s0,s1,n+1); at=lambda s,Q:np.array([np.interp(s,l.s,Q[:,k]) for k in range(Q.shape[1])]); hw=float(np.interp((s0+s1)/2,l.s,l.hw)); T=hw+.40; pp=[at(s,l.P) for s in S]; V_,N_,C_,F_={}, {}, {}, {}
            for k in range(n):
                A,B=pp[k],pp[k+1]; d=B-A; L=np.hypot(*d[:2]); x=np.r_[d[:2]/L,0]; y=np.r_[-x[1],x[0],0]; H,v,no,c,f=MOD[g.integers(2)]; off=float(g.integers(900)); sx,sy=L/R0['L'],T/R0['T']; sz=np.clip(sx,.8,1.05); q=v.astype(float)*[sx,sy,sz]; w=A+q[:,:1]*x+q[:,1:2]*y; w[:,2]=A[2]-.03+q[:,2]+q[:,0]*d[2]/L; nn=no/np.array([sx,sy,sz]); nn=nn[:,:1]*x+nn[:,1:2]*y+nn[:,2:]*np.array([0,0,1.])-(nn[:,2:]*d[2]/L)*x; nn/=np.linalg.norm(nn,axis=1,keepdims=True); c=c.copy(); c[:,3]+=off
                for m,i,cnt in H['parts']: t=f[i:i+cnt]; u,r=np.unique(t,return_inverse=True); V_.setdefault(m,[]).append(w[u]); N_.setdefault(m,[]).append(nn[u]); C_.setdefault(m,[]).append(c[u]); F_.setdefault(m,[]).append(r.reshape(-1,3)+sum(len(z) for z in V_[m][:-1]))
            low=[]
            for k in range(n+1):
                o=at(S[k],R); o/=np.linalg.norm(o); y=np.r_[-o,0]; x=np.r_[y[1],-y[0],0]; z=np.array([0,0,1.]); sz=np.clip((s1-s0)/n/R0['L'],.8,1.05); top=pp[k][2]-.03+zs*sz; ys=T/R0['T']; q=np.array([[i*hx*1.2,j*T] for i in(-1,0,1) for j in(-1,0,1)]); gd=Hh(*(pp[k][:2]+q[:,:1]*x[:2]+q[:,1:]*y[:2]).T); gd=np.nanmin(gd); dep=top-gd+.6; low.append(round(float(top-gd),1)); add('mod/impost_road',M4(x,y*ys,z,np.r_[pp[k][:2],top+.02])); j=0
                while j<dep and j<40: sc=1+j*.022/hx; add('mod/pier_road_%d'%g.integers(2),M4(x*sc,y*ys*(1+j*.028/T),z,np.r_[pp[k][:2],top-j-.0])); j+=1
                if k in(0,n):                                                      # above the spring line the ends stand in the ground: solid block of masonry up to the road
                    for j in range(int(np.ceil(-zs*sz))): add('mod/pier_road_%d'%g.integers(2),M4(x*.98,y*ys*.995,z,np.r_[pp[k][:2],pp[k][2]-.05-j*1.0]))
            parts=[];nt=nv=0;VV,NN,CC,FF=[],[],[],[]
            for m in V_: v=np.concatenate(V_[m]); t=np.concatenate(F_[m]); VV.append(v); NN.append(np.concatenate(N_[m])); CC.append(np.concatenate(C_[m])); FF.append(t+nv); parts.append([m,nt,len(t)]); nv+=len(v); nt+=len(t)
            v=np.concatenate(VV); at0=np.round(v.mean(0)); name='bridge_%s_%d'%(nm,round(s0)); by=glm.write(PK+'bridge/'+name+'.glm',(v-at0).astype(np.float32),np.concatenate(NN).astype(np.float32),np.concatenate(CC),np.concatenate(FF),parts,step=.0005,cstep=[1/4096.]*2+[1/255.,1.,1/64.,1/255.,1/255.,1/255.],name=name,lib='game',kind='solid',at=at0.tolist()); IDX[name]=[*v.min(0)[:2].tolist(),*v.max(0)[:2].tolist(),nt,by]
            # deck beside the asphalt, and low walls on both sides
            i=np.arange(max(a-3,0),min(b+4,len(l.s))); U=np.linspace(-1,1,13); u=U[None]*(hw+.12); xy=l.P[i,None,:2]+R[i,None]*u[...,None]; z=np.broadcast_to(l.P[i,2][:,None]-.012,u.shape[:0]+(len(i),13)); v=np.concatenate([xy,z[...,None]],-1); q=np.arange(v.shape[0]*13).reshape(-1,13); f=np.concatenate([np.stack([q[:-1,:-1],q[:-1,1:],q[1:,1:]],-1).reshape(-1,3),np.stack([q[:-1,:-1],q[1:,1:],q[1:,:-1]],-1).reshape(-1,3)]); v=v.reshape(-1,3); e=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])[:,2]; f=f if e.mean()>0 else f[:,::-1]; L8=np.zeros((len(v),8),np.float32); L8[:,6 if l.kind=='road' else 5]=1.; at1=np.round(v.mean(0)); no=np.tile([0,0,1.],(len(v),1)); name+='_deck'; by=glm.write(PK+'bridge/'+name+'.glm',(v-at1).astype(np.float32),no.astype(np.float32),L8,f.astype(np.uint32),[['ground_game',0,len(f)]],step=.001,cstep=[1/255.]*8,name=name,lib='game',kind='solid',at=at1.tolist()); IDX[name]=[*v.min(0)[:2].tolist(),*v.max(0)[:2].tolist(),len(f),by]
            for sg in(1.,-1.):
                E=np.arange(max(a-2,0),min(b+3,len(l.s))); P=np.c_[l.P[E,:2]+R[E]*sg*(hw+.40),l.P[E,2]]; q=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; m=max(int(round(q[-1]/3.)),1); st=q[-1]/m; f3=lambda s:np.array([np.interp(s,q,P[:,c]) for c in(0,1,2)])
                for k in range(m): p0,p1=f3(k*st),f3((k+1)*st); o=at(l.s[E[0]]+(k+.5)*st,R)*sg; x=p1-p0; flip=np.cross(x,np.r_[-o,0])[2]<0; X=(p0-p1 if flip else p1-p0)/3.; h=np.r_[-o,0]/np.linalg.norm(o); z=np.cross(X/np.linalg.norm(X),h); add('mod/parapet_%d'%g.integers(4),M4(X,h,z,(p1 if flip else p0)+h*.40))
            log.append((nm,round(s0),round(s1-s0),'spans',n,'height of piers',low))
    return W,IDX,log
def rail(G,Hh):
    """viaducts of the railway from equal spans"""
    g=np.random.default_rng(8); W={}; add=lambda n,m:W.setdefault(n,[]).append(m); l=G.net.rail; r=l.x; R0=RAIL; hx=(R0['L']-2*R0['R'])/2; zs=-(R0['R']+R0['ring']+R0['fill']); R=l.right(); log=[]; at=lambda s,Q:np.array([np.interp(s,r,Q[:,k]) for k in range(Q.shape[1])]); TOP=-.18                       # l.P lies .80 m below the rails, the masonry ends .98 m below them
    for a,b in BRIDGE:
        if (a,b)==(-136,0) or b<r[0]: continue
        s0,s1=a-1.,b+1.; n=max(int(round((s1-s0)/R0['L'])),1); S=np.linspace(s0,s1,n+1); pp=[at(s,l.P) for s in S]; low=[]
        for k in range(n):
            A,B=pp[k],pp[k+1]
            if A[2]>B[2]: A,B=B,A                                                   # the piece rises along its x
            d=B-A; L=np.hypot(*d[:2]); x=np.r_[d[:2]/L,0]; y=np.r_[-x[1],x[0],0]; slope=d[2]/L; add('mod/arch_rail_%s%d'%('u' if slope>.04 else 'm' if slope>.006 else 'f',g.integers(3)),M4(x*L/R0['L'],y,np.array([0,0,1.])*np.clip(L/R0['L'],.88,1.08),A+[0,0,TOP]))
        for k in range(n+1):
            o=at(S[k],R); o/=np.linalg.norm(o); y=np.r_[-o,0]; x=np.r_[y[1],-y[0],0]; z=np.array([0,0,1.]); sz=np.clip((s1-s0)/n/R0['L'],.88,1.08); top=pp[k][2]+TOP+zs*sz; q=np.array([[i*hx*1.25,j*R0['T']*1.2] for i in(-1,0,1) for j in(-1,0,1)]); gd=np.nanmin(Hh(*(pp[k][:2]+q[:,:1]*x[:2]+q[:,1:]*y[:2]).T)); dep=top-gd+.8; low.append(round(float(top-gd),1)); add('mod/impost_rail',M4(x,y,z,np.r_[pp[k][:2],top+.05])); j=0
            while j<dep and j<60: add('mod/pier_rail_%d'%g.integers(4),M4(x*(1+j*.022/hx),y*(1+j*.028/R0['T']),z,np.r_[pp[k][:2],top-j])); j+=2
            if k in(0,n):
                for j in range(int(np.ceil(-zs*sz/2))): add('mod/pier_rail_%d'%g.integers(4),M4(x*.985,y*.99,z,np.r_[pp[k][:2],pp[k][2]+TOP-.02-j*2.]))
        log.append(((a,b),'spans',n,'slope %.3f'%abs((pp[-1][2]-pp[0][2])/(s1-s0)),'height of piers',low))
    return W,log
if __name__=='__main__':
    # railway spans twice: level, and with the slope of the line
    for i in range(3):
        H,v,n,c,f=glm.read(PK+'mod/arch_rail_%d.glm'%i)
        for k,sl in(('f',0.),('m',.012),('u',.0651)): w=v.astype(float).copy(); w[:,2]+=w[:,0]*sl; m=n.astype(float).copy(); m[:,0]-=n[:,2]*sl; m/=np.linalg.norm(m,axis=1,keepdims=True); glm.write(PK+'mod/arch_rail_%s%d.glm'%(k,i),w.astype(np.float32),m.astype(np.float32),c,f,H['parts'],step=.0005,cstep=[1/4096.]*2+[1/255.,1.,1/64.,1/255.,1/255.,1/255.],name='arch_rail_%s%d'%(k,i),lib='game',kind='solid',at=[0.,0.,0.])
    G=Ground(); t=time.time(); Hh=height(); W,IDX,log=road(G,Hh); [print(*a) for a in log]; json.dump(IDX,open(PK+'bridge/index.json','w')); V2,log=rail(G,Hh); [print(*a) for a in log]
    for k,v in V2.items(): W.setdefault(k,[]).extend(v)
    np.savez(PL+'bridges.npz',**{k.replace('/','__'):np.array(v,np.float32) for k,v in W.items()}); print('placed',sum(len(v) for v in W.values()),'road bridges %.1f MB'%(sum(a[5] for a in IDX.values())/1e6),round(time.time()-t),'s')
