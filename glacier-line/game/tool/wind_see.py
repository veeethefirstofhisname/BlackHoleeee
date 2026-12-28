"""the wind in the plants, looked at without Unreal: the very text of the material moves the points of a model
    wind_see.py OUT.jpg MODEL [wind=.3] [heading=.6] [yaw=30] [size=1] [t=0,1,2,3]        (needs the python with slangpy)
One picture for every time, seen from where the wind goes across; the still plant grey behind it. It also says how far points move, how fast, and how much two parts that touch each other come apart."""
import sys; sys.dont_write_bytecode=True
import os,json,numpy as np,slangpy as spy,PIL.Image as I,PIL.ImageDraw as ID
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import glm
W=dict(wind=.3,heading=.6,yaw=30.,size=1.,t='0,1.1,2.2,3.3'); W.update(a.split('=',1) for a in sys.argv[3:]); wind,head,yaw,size=[float(W[k]) for k in('wind','heading','yaw','size')]; T=[float(x) for x in W['t'].split(',')]
J=json.load(open(HERE+'/../looks/materials.json',encoding='utf-8')); INS={n['name']:n for n in J['instances']}; MAS={m['name']:m for m in J['masters']}
import re; clean=lambda s:re.sub(r'[^A-Za-z0-9_]','_',s.replace('-','m')); mi=lambda l,s:'MI_%s__%s'%(clean(l),'__'.join(clean(p) for p in s.split('#')))
D=spy.Device(type=spy.DeviceType.vulkan,enable_debug_layers=False); BU=spy.BufferUsage
H,v,n,c,f=glm.read(HERE+'/../models/%s.glm'%sys.argv[2]); v=v.astype(np.float32); at=np.array([1234.5,5678.9,320.1]); a=np.radians(yaw); R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]]); F=np.diag([1.,-1.,1.])
print(sys.argv[2],H['lib'],[p[0] for p in H['parts']],'%d points, %.1f m high'%(len(v),v[:,2].max()))
def lift(slot,ids,t):
    m=MAS[INS[mi(H['lib'],slot)]['master']]
    if not m.get('lift'): return np.zeros((len(ids),3))
    uv=c[ids][:,2:4] if c.shape[1]>=4 else np.zeros((len(ids),2)); w=(v[ids]*size)@R.T+at; A=np.concatenate([w*[100,-100,100],uv[:,:1],(n[ids]@R.T)*[1,-1,1],uv[:,1:]],1).astype(np.float32); local=np.linalg.inv(F@(R*size)@F)          # world axes in the space of the thing
    kind=dict(Beat='float',Wind='float',WindHeading='float',UV1='float2'); arg=m['lift_inputs']; src='StructuredBuffer<float4> A;RWStructuredBuffer<float4> Q;float3 LIFT(%s){\n%s\n}\n[shader("compute")][numthreads(32,1,1)]void main(uint3 id:SV_DispatchThreadID){uint i=id.x;if(i>=%d)return;'%(','.join('%s %s'%(kind.get(x,'float3'),x) for x in arg),m['lift'],len(ids))
    val=dict(WP='A[i*2].xyz',UV1='float2(A[i*2].w,A[i*2+1].w)',WN='A[i*2+1].xyz',OP='float3(%.6f,%.6f,%.6f)'%tuple(at*[100,-100,100]),WR='float3(500,0,0)',Beat='%.5f'%t,Wind='%.5f'%wind,WindHeading='%.5f'%head,**{k:'float3(%.7f,%.7f,%.7f)'%tuple(local[:,j]) for j,k in enumerate(('MX','MY','MZ'))}); src+='Q[i]=float4(LIFT(%s),0);}'%','.join(val[x] for x in arg)
    M=D.load_module_from_source('w%d_%s_%d'%(abs(hash((slot,t)))%10**6,clean(slot),int(t*1000)),src); K=D.create_compute_kernel(D.link_program([M],[M.entry_point('main')])); Q=D.create_buffer(element_count=len(ids),struct_size=16,usage=BU.unordered_access|BU.shader_resource)
    K.dispatch([len(ids),1,1],vars=dict(A=D.create_buffer(element_count=len(A)*2,struct_size=16,usage=BU.shader_resource,data=A.reshape(-1).copy()),Q=Q)); q=np.frombuffer(Q.to_numpy().tobytes(),np.float32).reshape(-1,4)[:,:3]*[.01,-.01,.01]; assert np.isfinite(q).all(); return q
P=[(s,np.unique(f[x:x+k])) for s,x,k in H['parts']]; still=(v*size)@R.T; to=np.array([np.cos(head),np.sin(head),0])          # the wind blows towards this (metres, y to the north)
S=[]
for t in T:
    d=np.zeros_like(still)
    for s,ids in P: d[ids]=lift(s,ids,t)
    S.append(d)
step=np.zeros_like(still)
for s,ids in P: step[ids]=lift(s,ids,T[0]+.05)
top=np.argmax(still[:,2]); print('largest shift %.3f m, fastest %.2f m/s, top %s, mean along the wind %.3f m'%(max(np.linalg.norm(d,axis=1).max() for d in S),np.linalg.norm(step-S[0],axis=1).max()/.05,' '.join('(%.2f %.2f %.2f)'%tuple(d[top]) for d in S),np.mean([(d@to).mean() for d in S])))
cell=lambda ids,o:(np.floor(still[ids]/.02+o).astype(np.int64)*[73856093,19349663,83492791]).sum(1)          # points in the same cube of 2 cm
for i,(s,x) in enumerate(P):
    for u,y in P[i+1:]:
        A,B=[],[]
        for o in(0,.5):
            a_,b_=cell(x,o),cell(y,o); q=np.argsort(b_); j=np.searchsorted(b_[q],a_); ok=j<len(b_); ok[ok]=b_[q][j[ok]]==a_[ok]; A.append(x[ok]); B.append(y[q[j[ok]]])
        A,B=np.concatenate(A),np.concatenate(B); ok=np.linalg.norm(still[A]-still[B],axis=1)<.035; A,B=A[ok],B[ok]
        if len(A)>5: e=[np.linalg.norm(d[A]-d[B],axis=1) for d in S]; print('  %s and %s touch at %d points, come apart by %.1f mm (99 of 100), at most %.1f mm'%(s,u,len(A),1000*np.percentile(np.concatenate(e),99),1000*max(x.max() for x in e)))
hi,lo=still.max(0),still.min(0); r=max(hi[2]-lo[2],np.linalg.norm((hi-lo)[:2]))*1.08; px=900; im=I.new('RGB',(px*len(T),px),(236,240,244)); g=ID.Draw(im); col=[(70,52,38),(38,96,44),(120,60,60),(50,70,130),(150,120,40),(90,40,110),(30,110,110)]; mid=(hi+lo)/2; pick=np.random.default_rng(1).choice(len(v),min(len(v),60000),replace=False); who=np.zeros(len(v),int)
for i,(s,ids) in enumerate(P): who[ids]=i
def xy(p,k): q=p-mid; return np.stack([px*k+px/2+(q@to)*px/r,px/2-q[:,2]*px/r],1)
for k,d in enumerate(S):
    for x,y in xy(still[pick],k): g.point((x,y),(196,200,206))
    for (x,y),i in zip(xy((still+d)[pick],k),who[pick]): g.point((x,y),col[i%len(col)])
    g.text((px*k+10,10),'%.1f s  wind %.2f'%(T[k],wind),(0,0,0))
im.save(sys.argv[1],quality=88)
