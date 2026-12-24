"""a lower, soft hairline for somebody whose hair starts too high on the forehead: fine hairs grow in front of the old line and run back into the combed hair, a few short ones stay loose.
blender -b -t 1 -P py/hairline.py -- p00 [drop=.012 side=.007 n=6000 baby=1300 from=lib/pp out=lib/pp_hl seed=3]"""
import sys,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from even import *
from hair import curves
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d
from mathutils import Vector
from mathutils.bvhtree import BVHTree
kv=dict(q.split('=') for q in args() if '=' in q); src,out=kv.get('from','lib/pp'),kv.get('out','lib/pp_hl'); DROP,SIDE,N,NB=float(kv.get('drop',.012)),float(kv.get('side',.007)),int(kv.get('n',6000)),int(kv.get('baby',1300)); un=lambda a:a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-12); ss=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1))
def poly(o):
    d=o.data; P=np.empty(len(d.points)*3,np.float32); d.position_data.foreach_get('vector',P); f=np.empty(len(d.curves)+1,np.int32); d.curve_offset_data.foreach_get('value',f); return P.reshape(-1,3).astype(float),f
def line(name,C,g):
    body=next(q for q in C.objects if q.name.startswith(name+'_skin_f')); eyes=cov(next(q for q in C.objects if q.type=='MESH' and 'high-poly' in q.name)); hair=next(q for q in C.objects if q.type=='CURVES' and q.name.startswith('strands_')); P,f=poly(hair); R=P[f[:-1]]; n_=np.diff(f)
    m=eyes.mean(0); a,b=eyes[eyes[:,0]>m[0]].mean(0),eyes[eyes[:,0]<m[0]].mean(0); mid=(a+b)/2; side=un(a-b); fw=un(np.cross(side,(0,0,1.))); fw=fw if fw[1]<0 else -fw; up=np.cross(fw,side); up=up if up[2]>0 else -up; loc=lambda q:np.stack([(q-mid)@side,(q-mid)@up,(q-mid)@fw],-1)
    V=cov(body); T=tris(body)[1]; tr=BVHTree.FromPolygons(V.tolist(),T.tolist()); L=loc(R); front=(L[:,2]>-.075)&(L[:,1]>.02); bins=np.linspace(-.078,.078,40); h0=np.full(39,np.nan)
    for i in range(39):
        q=front&(L[:,0]>=bins[i])&(L[:,0]<bins[i+1])
        if q.sum()>25: h0[i]=np.percentile(L[q,1],2.5)
    c=(bins[1:]+bins[:-1])/2; ok=~np.isnan(h0); h0=gaussian_filter1d(np.interp(c,c[ok],h0[ok]),1.2); print('old line over the eyes, mm, from her right to her left:',(h0[::3]*1000).round(0).astype(int).tolist(),flush=True)
    # points on the skin in front of the old line
    A,B_,C_=V[T[:,0]],V[T[:,1]],V[T[:,2]]; ce=loc((A+B_+C_)/3); nr=np.cross(B_-A,C_-A); ar=np.linalg.norm(nr,axis=1)/2; hh=np.interp(ce[:,0],c,h0); z=(np.abs(ce[:,0])<.074)&(ce[:,2]>-.07)&(ce[:,1]>hh-.022)&(ce[:,1]<hh+.007)&((nr@fw>-.2*ar*2)|(ce[:,2]>-.03)); tk=np.flatnonzero(z); assert len(tk)>40,'no forehead found'
    t=tk[g.choice(len(tk),60000,p=ar[tk]/ar[tk].sum())]; w=g.dirichlet((1,1,1),len(t)); X=A[t]*w[:,:1]+B_[t]*w[:,1:2]+C_[t]*w[:,2:]; nn=un(nr[t]); lx=loc(X); KD=cKDTree(R); d,_=KD.query(X); D=np.interp(np.abs(lx[:,0]),[0,.022,.045,.060,.074],[DROP,DROP*1.02,DROP*.80,SIDE,SIDE*.6]); ph=g.uniform(0,6.28,4); D=D*(1+.10*np.sin(lx[:,0]*210+ph[0])+.07*np.sin(lx[:,0]*433+ph[1])); below=lx[:,1]<np.interp(lx[:,0],c,h0)+.004; rho=np.where(below,(1-ss(.05,1.,d/D))**1.25+.02*(d<D),0.); k=np.flatnonzero(g.random(len(X))<rho); print('points in the band',len(k),'widest gap to the old hair mm',round(float((d*below)[rho>0].max()*1000),1),flush=True)
    k=k[:N]; X,nn,d,D=X[k],nn[k],d[k],D[k]; nx=np.array([tr.find_nearest(Vector(q))[1] for q in X]); q_,near=KD.query(X,k=90); d1=P[np.minimum(f[:-1]+2,f[1:]-1)]-R; dc=un(un(d1)[near[:,:14]].mean(1)); dc=un(dc-nx*(dc*nx).sum(1,keepdims=True)); W=R[near]-X[:,None]; al=(W*dc[:,None]).sum(-1); pe=np.linalg.norm(W-al[...,None]*dc[:,None],axis=-1); sc=pe*2.4+np.abs(al)+np.where(al<.0025,.05,0)+np.where(n_[near]<8,.03,0)+g.uniform(0,.016,al.shape); jq=near[np.arange(len(X)),sc.argmin(1)]
    st=.004; M=int(n_.max())+14; Y=np.zeros((len(X),M,3)); e=np.zeros(len(X),int)
    for i in range(len(X)):
        q=jq[i]; p=P[f[q]:f[q+1]]; m_=max(2,int(np.ceil(np.linalg.norm(p[0]-X[i])/st))); u=np.arange(m_)/m_; way=X[i]+(p[0]-X[i])*u[:,None]; pr=[tr.find_nearest(Vector(v)) for v in way]; base=np.array([np.array(v[0])+np.array(v[1])*(.0002+.0011*uu) for v,uu in zip(pr,u)]); lead=p[0]-(np.array(pr[-1][0]) if m_>1 else X[i]); n2=max(4,int(len(p)*g.uniform(.45,.95))); p=p[:n2]; s=np.arange(len(p))*1.; off=(g.normal(0,.0017,3)*np.minimum(s/5,1)[:,None]+g.normal(0,.0012,3)*np.sin(s*g.uniform(.25,.6)+g.uniform(0,6))[:,None]*np.minimum(s/6,1)[:,None])+np.array(pr[-1][1])*abs(g.normal(0,.0007))*np.exp(-s/9)[:,None]; y=np.concatenate([base,p+off]); y[1:-1]=y[1:-1]*.5+(y[2:]+y[:-2])*.25; y[1:-1]=y[1:-1]*.5+(y[2:]+y[:-2])*.25; y=y[:M]; Y[i,:len(y)]=y; Y[i,len(y):]=y[-1]; e[i]=len(y)
    # short loose ones along the edge
    j=np.flatnonzero(d>.38*D)[:NB]; m2=8; Ls=g.uniform(.004,.013,len(j)); an=g.normal(0,.42,len(j)); bi=np.cross(nx[j],dc[j]); d0=dc[j]*np.cos(an)[:,None]+bi*np.sin(an)[:,None]; tt=np.arange(m2)/(m2-1); turn=np.clip(tt*1.1,0,1)[None,:,None]; dirs=un(d0[:,None]*(1-turn*.7)+dc[j][:,None]*turn*.7+nx[j][:,None]*(g.uniform(.05,.30,len(j))[:,None,None]*(1-tt[None,:,None])-.10*tt[None,:,None])); S_=X[j][:,None]+np.cumsum(np.concatenate([np.zeros((len(j),1,3)),dirs[:,1:]*(Ls/(m2-1))[:,None,None]],1),1)+nx[j][:,None]*.00015
    print('long',len(X),'short',len(j),'points per long hair',int(e.mean()),flush=True); return Y,e,S_,np.full(len(j),m2),hair.data.materials[0],len(n_)
if __name__=='__main__':
    for name in [q for q in args() if '=' not in q]:
        reset(); g=np.random.default_rng(int(kv.get('seed',3)))
        with bpy.data.libraries.load(ROOT+src+f'/{name}.blend',link=False) as (s,d): d.collections=[c for c in(name,name+'f') if c in s.collections]
        C=d.collections[0]; CF=d.collections[1] if len(d.collections)>1 else None; assert not any(q.name.startswith('front_') for q in C.objects),'already has a new hairline'
        Y,e,S_,e2,mat,nh=line(name,C,g); k_=(20000/max(nh,20000))**.5; curves('front_'+name,Y.astype(np.float32),e,mat,.000050*k_,.000034*k_,C); curves('loose_'+name,S_.astype(np.float32),e2,mat,.000030*k_,.000010*k_,C)
        if CF: q=np.arange(len(e))%9==0; curves('farfront_'+name,Y[q][:,::2].astype(np.float32),np.maximum((e[q]+1)//2,2),mat,.00016,.00008,CF)
        body=next(q for q in C.objects if q.name.startswith(name+'_skin_f')); G=[q for q in C.objects if q.type=='MESH' and q.name.startswith(name+'.') and 'suit' in q.name and q.name.endswith('_f')]; mi=np.empty(len(body.data.polygons),np.int32); body.data.polygons.foreach_get('material_index',mi); assert (mi==1).sum()>1500 and body.data.materials[1].name.startswith('underlayer'),'underlayer missing on '+name
        r=sticks_out(body,G); assert r[0]<=12,'the body comes through the clothes of '+name
        os.makedirs(ROOT+out,exist_ok=True); t=ROOT+out+f'/{name}.blend'; bpy.data.libraries.write(t+'.new',set(d.collections),fake_user=True); os.replace(t+'.new',t); print('SAVED',name,t,os.path.getsize(t),flush=True)
    os._exit(0)
