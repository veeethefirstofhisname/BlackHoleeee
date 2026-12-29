"""small files for models with every detail: whole numbers, differences, xz. Reading needs only numpy.
A model: v (n,3) metres, n (n,3) directions, c (n,k) channels (texture coordinates and layers), f (t,3) corners, parts [(material, first triangle, triangles)]"""
import os,json,lzma,struct,numpy as np
zz=lambda a:((a<<1)^(a>>31)).astype(np.uint32)
uz=lambda a:(a>>1).astype(np.int32)^-(a&1).astype(np.int32)
def planes(a):
    """column by column, byte by byte"""
    a=a.reshape(len(a),-1); nb=max(1,(int(a.max(initial=0)).bit_length()+7)//8); return nb,a.astype('<u4').view(np.uint8).reshape(len(a),a.shape[1],4)[:,:,:nb].transpose(1,2,0).tobytes()
def unplanes(b,n,k,nb): x=np.zeros((n,k,4),np.uint8); x[:,:,:nb]=np.frombuffer(b,np.uint8).reshape(k,nb,n).transpose(2,0,1); return x.view('<u4').reshape(n,k)
def octa(n):
    n=n/np.maximum(np.abs(n).sum(1,keepdims=True),1e-12); p=n[:,:2]; q=(1-np.abs(p[:,::-1]))*np.where(p>=0,1,-1); return np.where(n[:,2:]<0,q,p)
def unocta(p): z=1-np.abs(p).sum(1); t=np.clip(-z,0,1)[:,None]; xy=p-np.where(p>=0,t,-t); n=np.c_[xy,z]; return n/np.linalg.norm(n,axis=1,keepdims=True)
def write(path,v,n,c,f,parts,step=.0005,nbit=12,cstep=None,**info):
    """cstep: size of a step for every channel. The corners are put in the order in which the triangles use them"""
    f=np.asarray(f,np.int64); u,first=np.unique(f.reshape(-1),return_index=True); o=u[np.argsort(first)]; rm=np.zeros(len(v),np.int64); rm[o]=np.arange(len(o)); f=rm[f]; v,n=v[o],n[o]; c=c[o] if c is not None and c.shape[1] else np.zeros((len(o),0),np.float32)
    # turn every triangle so that its newest corner comes last where possible: smaller numbers
    lo=v.min(0).astype(np.float64); q=np.round((v-lo)/step).astype(np.int64).astype(np.int32); m=(1<<(nbit-1))-1; oc=np.round(octa(n.astype(np.float64))*m).astype(np.int32); cs=np.asarray(cstep if cstep is not None else [1/8192.]*c.shape[1],float); cl=c.min(0).astype(float) if len(c) else np.zeros(c.shape[1]); cl=np.floor(cl/cs)*cs; ci=np.round((c-cl)/cs).astype(np.int64).astype(np.int32)
    i=f.reshape(-1); hw=np.maximum.accumulate(np.r_[-1,i[:-1]])+1; code=(hw-i).astype(np.uint32); S=[planes(code[:,None])]
    for a in(q,oc,ci): S.append(planes(zz(np.diff(a,axis=0,prepend=np.zeros((1,a.shape[1]),np.int32)))) if a.shape[1] else (0,b''))
    F=[dict(id=lzma.FILTER_LZMA2,preset=6,dict_size=1<<26,lc=0,lp=0,pb=0)]; X=[lzma.compress(b,format=lzma.FORMAT_XZ,filters=F) for _,b in S]
    H=dict(nv=len(o),nt=len(f),lo=lo.tolist(),step=step,m=m,cl=cl.tolist(),cs=cs.tolist(),parts=parts,size=[len(x) for x in X],bytes=[nb for nb,_ in S],**info); h=json.dumps(H,separators=(',',':')).encode()
    with open(path+'.part','wb') as w: w.write(b'GLM1'+struct.pack('<I',len(h))+h+b''.join(X))
    os.replace(path+'.part',path)          # whoever reads it meanwhile gets the old one, never half a file
    return sum(H['size'])+len(h)+8
def read(path):
    b=open(path,'rb').read() if not isinstance(path,bytes) else path; assert b[:4]==b'GLM1'; k,=struct.unpack('<I',b[4:8]); H=json.loads(b[8:8+k]); p=8+k; X=[]
    for s in H['size']: X.append(lzma.decompress(b[p:p+s]) if s else b''); p+=s
    n,t=H['nv'],H['nt']; code=unplanes(X[0],3*t,1,H['bytes'][0])[:,0].astype(np.int64); new=code==0; hw=np.r_[0,np.cumsum(new)[:-1]]; f=(hw-code).reshape(-1,3).astype(np.uint32)
    g=lambda j,w:np.cumsum(uz(unplanes(X[j],n,w,H['bytes'][j])),axis=0,dtype=np.int64); v=(g(1,3)*H['step']+np.array(H['lo'])).astype(np.float32); nn=unocta(g(2,2)/H['m']).astype(np.float32); w=len(H['cs']); c=(g(3,w)*np.array(H['cs'])+np.array(H['cl'])).astype(np.float32) if w else np.zeros((n,0),np.float32); return H,v,nn,c,f
