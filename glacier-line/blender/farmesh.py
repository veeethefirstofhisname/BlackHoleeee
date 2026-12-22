"""real landscape as a ring shaped mesh around the main viewpoint (fine in front, coarser behind)"""
from terrain import *
def ringgrid(a0,a1,n,r0,r1,q):
    a=np.radians(np.linspace(a0,a1,n)); k=int(np.ceil(np.log(r1/r0)/np.log(q)))+1; r=r0*(r1/r0)**np.linspace(0,1,k); Rr,Aa=np.meshgrid(r,a,indexing='ij'); return Rr*np.sin(Aa),Rr*np.cos(Aa)
def uvsat(E,N): return np.stack([(E-405000)/65000,1-(5192000-N)/54000],-1)
def build():
    t=time.time(); out={}
    for name,a0,a1,n in (('front',-46,46,1700),('back',46,314,1500)):
        x,y=ringgrid(a0,a1,n,120 if name=='front' else 120,52000,1.0072 if name=='front' else 1.013); h=height(x,y); r=np.hypot(x,y)
        E,N=to_map(x,y); rough=ss(1500,5000,r)
        # crags the 30 m elevation model smooths away
        gy,gx=np.gradient(h); sl=np.hypot(np.gradient(h,axis=0)/np.maximum(np.gradient(r,axis=0),1),np.gradient(h,axis=1)/np.maximum(r*np.radians((a1-a0)/n),1))
        nn=(ridged(E,N,scale=260,oct=6,seed=41)-.42)*70+fbm(E,N,scale=90,oct=4,seed=42)*16; land=ss(4,40,h)
        ins=(x>MX0)&(x<MX1)&(y>MY0)&(y<MY1); h=h+np.where(ins,0,nn*np.clip(sl*1.1-.12,0,1)*land)
        h=h-(r/3570.)**2*.87*0                                     # flat earth is fine at this scale
        out[name]=dict(v=np.stack([x,y,h],-1).astype(np.float32),uv=uvsat(E,N).astype(np.float32),ins=ins); print(name,x.shape,round(time.time()-t,1))
    x,y=ringgrid(-44,44,1500,15500,47000,1.0032); h=alps(x,y); r=np.hypot(x,y); E,N=alp_map(x,y)
    gr=np.hypot(np.gradient(h,axis=0)/np.gradient(r,axis=0),np.gradient(h,axis=1)/(r*np.radians(88/1500)))
    h=h+((ridged(E,N,scale=420,oct=7,seed=51)-.42)*150+fbm(E,N,scale=140,oct=4,seed=52)*24)*np.clip(gr*1.1-.25,0,1.2)
    h=h*ss(15800,19000,r)-260*(1-ss(16500,20500,r)); out['alps']=dict(v=np.stack([x,y,h],-1).astype(np.float32),uv=uvsat(E,N).astype(np.float32))
    np.savez(G+'far.npz',**{f'{k}_{q}':v for k,d in out.items() for q,v in d.items()}); print('saved',round(time.time()-t,1))
if __name__=='__main__': build()
