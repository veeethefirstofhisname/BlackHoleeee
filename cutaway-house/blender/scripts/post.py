# motion-compensated blend of neighbouring frames, then Khronos PBR Neutral + sRGB: -- in out sign a-b...
import sys,os,numpy as np,OpenImageIO as oi
def load(p):
    i=oi.ImageInput.open(p); n=None; ch={}
    k=0
    while i.seek_subimage(k,0):
        sp=i.spec(); d=i.read_image(k,0,0,sp.nchannels,oi.FLOAT)
        for j,c in enumerate(sp.channelnames): ch[c]=d[...,j]
        k+=1
    i.close(); g=lambda pre,cs:np.stack([next(v for q,v in ch.items() if q.endswith(pre+'.'+c)) for c in cs],-1)
    return g('Combined','RGB'),g('Vector','XYZW')
def tone(c):
    x=c.min(-1,keepdims=True); o=np.where(x<.08,x-6.25*x*x,.04); c=c-o; p=c.max(-1,keepdims=True); s=.8-.04; d=1-s; q=1-d*d/(p+d-s); g=1/(.15*(p-q)+1); r=np.where(p<s,c,(c*q/np.maximum(p,1e-6))*g+q*(1-g)); r=np.clip(r,0,1); return np.where(r<=.0031308,r*12.92,1.055*r**(1/2.4)-.055)
def warp(im,dx,dy):
    H,W=im.shape[:2]; y,x=np.mgrid[0:H,0:W].astype(np.float32); x=np.clip(x+dx,0,W-1.001); y=np.clip(y+dy,0,H-1.001); a=x.astype(int); b=y.astype(int); u=(x-a)[...,None]; v=(y-b)[...,None]
    return (im[b,a]*(1-u)+im[b,a+1]*u)*(1-v)+(im[b+1,a]*(1-u)+im[b+1,a+1]*u)*v
def box(c):
    P=np.pad(c,((1,1),(1,1),(0,0)),'edge'); S=[P[i:i+c.shape[0],j:j+c.shape[1]] for i in range(3) for j in range(3)]; S=np.stack(S); return S.min(0),S.max(0),S.std(0)
def one(j):
    src,dst,s,f,a,b=j; c,v=load(f'{src}/{f:04d}.exr'); c=tone(c); lo,hi,sd=box(c); lo=lo-.5*sd-.004; hi=hi+.5*sd+.004; acc=c.copy(); w=1.; e=[]
    for g,k,s in ((f-1,0,1.),(f+1,2,-1.)):
        q=f'{src}/{g:04d}.exr'
        if a<=g<=b and os.path.exists(q):
            n=tone(load(q)[0]); z=warp(n,s*v[...,k],-s*v[...,k+1]); e.append(float(np.abs(z-c).mean())); e.append(float(np.abs(n-c).mean())); acc+=np.clip(z,lo,hi); w+=1
    out=acc/w; o=(np.clip(out+(np.random.default_rng(f).random(out.shape)-.5)/255,0,1)*255+.5).astype(np.uint8); tmp=f'{dst}/{f:04d}.part.png'; i=oi.ImageOutput.create(tmp); i.open(tmp,oi.ImageSpec(o.shape[1],o.shape[0],3,oi.UINT8)); i.write_image(o); i.close(); os.rename(tmp,f'{dst}/{f:04d}.png'); return f,e
if __name__=='__main__':
    A=sys.argv[sys.argv.index('--')+1:]; J=[]
    os.makedirs(A[1],exist_ok=True)
    for r in A[3:]:
        a,b=map(int,r.split('-')); J+=[(A[0],A[1],float(A[2]),f,a,b) for f in range(a,b+1) if os.path.exists(f'{A[0]}/{f:04d}.exr')]
    # run several copies at once with SHARD=0/3, 1/3, 2/3 to go faster
    k,n=map(int,os.environ.get('SHARD','0/1').split('/'))
    for j in J[k::n]:
        if not os.path.exists(f'{j[1]}/{j[3]:04d}.png'): one(j)
    print('done',len(J[k::n]))
