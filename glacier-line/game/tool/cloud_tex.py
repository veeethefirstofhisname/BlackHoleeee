"""the two pictures of the clouds: billows as a volume that repeats every 6 km (128 x 128 x 128), and how the clouds lie over 48 km of land. Both go on without a seam.
cloud_tex.py FOLDER      writes sky_cloud.png (layers side by side, 16 in a row) and sky_weather.png"""
import sys,numpy as np; sys.dont_write_bytecode=True
import PIL.Image as I
from scipy.spatial import cKDTree
R=np.random.default_rng(614)
def cells(n,f,d):
    """distance to the nearest of f^d scattered points, 1 at a point and 0 far away; repeats after 1"""
    g=np.stack(np.meshgrid(*[np.arange(f)]*d,indexing='ij'),-1).reshape(-1,d); p=(g+R.random(g.shape))/f; q=(np.stack(np.meshgrid(*[np.arange(n)]*d,indexing='ij'),-1).reshape(-1,d)+.5)/n
    r=cKDTree(p%1,boxsize=1).query(q,workers=2)[0]*f; return np.clip(1-r,0,1).reshape((n,)*d).astype(np.float32)
def waves(n,f,d):
    """gradient noise with f waves, about -1 .. 1; repeats after 1"""
    G=R.normal(size=(f,)*d+(d,)); G/=np.linalg.norm(G,axis=-1,keepdims=True); x=(np.arange(n)+.5)/n*f; i=np.floor(x).astype(int); t=x-i; s=t*t*t*(t*(t*6-15)+10); o=0.
    for c in np.ndindex(*(2,)*d):
        k=np.ix_(*[(i+a)%f for a in c]); w=1.; h=0.
        for a in range(d): sh=[1]*d; sh[a]=n; w=w*(s if c[a] else 1-s).reshape(sh); h=h+G[k][...,a]*(t-c[a]).reshape(sh)
        o=o+w*h
    return (o*1.6).astype(np.float32)
span=lambda a,lo=.1,hi=99.9:np.clip((a-np.percentile(a,lo))/(np.percentile(a,hi)-np.percentile(a,lo)),0,1)
if __name__=='__main__':
    to=sys.argv[1]; n=128; w={f:cells(n,f,3) for f in(4,8,16,32)}; mix=lambda a,b,c:w[a]*.625+w[b]*.25+w[c]*.125; big=mix(4,8,16); p=sum(waves(n,f,3)*.55**k for k,f in enumerate((4,8,16,32))); p=np.abs(p)/np.percentile(np.abs(p),99.9); p=1-np.clip(p,0,1)*.9       # billows: ridges of the waves are the folds between them
    base=span(np.clip(p,0,1)*.45+big*.75); V=np.stack([base,span(mix(4,8,16)),span(mix(8,16,32))],-1); a=(V*255+.5).astype(np.uint8); I.fromarray(a.reshape(8,16,n,n,3).transpose(0,2,1,3,4).reshape(8*n,16*n,3)).save(to+'/sky_cloud.png',optimize=True)
    n=512; f=sum(waves(n,q,2)*k for q,k in((3,.35),(7,.5),(15,1.),(29,.75),(61,.40),(113,.2)))+cells(n,17,2)*.9+cells(n,37,2)*.45; r=np.empty(n*n); r[np.argsort(f.reshape(-1),kind='stable')]=(np.arange(n*n)+.5)/(n*n)                                                    # every value equally often: a number of .3 covers three tenths of the sky
    tall=span(waves(n,5,2)+.6*waves(n,13,2)+.3*waves(n,31,2),.5,99.5); veil=span(waves(n,9,2)*.6+waves(n,23,2)*.5+cells(n,47,2)*.8+waves(n,83,2)*.3,.5,99.5); I.fromarray((np.stack([r.reshape(n,n),tall,veil],-1)*255+.5).astype(np.uint8)).save(to+'/sky_weather.png',optimize=True); print('mean of the billows',V.reshape(-1,3).mean(0).round(3))
