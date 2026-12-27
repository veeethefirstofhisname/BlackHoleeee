"""the pictures of the night sky for M_sky_dome (looks.py, sky()): the real stars and the Milky Way.
sky_tex.py FOLDER      FOLDER: the unpacked npm package d3-celestial 0.7.35 (npm pack d3-celestial), of which data/stars.8.json (from the Hipparcos catalogue) and data/mw.json are read
looks/sky_stars.png    512 x 512, the whole sky as an octahedron unfolded into a square, z = pole star, x = spring point. Every point holds the brightest star that stands in it: red, green = where in the point, blue = brightness, alpha = colour. A shader reads the point and draws
                       the star itself, so it stays as sharp as the screen allows. It must reach the shader exactly as it is: no compression, no smaller sizes ("exact" in pictures.json)
looks/sky_milky.png    the light of the Milky Way in the same square"""
import sys,os,json; import numpy as np; from PIL import Image,ImageDraw,ImageFilter
N=512; OUT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/looks/'
def way(lon,lat): a,b=np.radians(lon),np.radians(lat); return np.stack([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)],-1)
def fold(d):
    """direction -> place in the square, 0 to 1"""
    p=d[...,:2]/np.abs(d).sum(-1,keepdims=True); q=(1-np.abs(p[...,::-1]))*np.where(p>=0,1,-1); return np.where(d[...,2:]<0,q,p)*.5+.5
def unfold(u):
    p=u*2-1; z=1-np.abs(p).sum(-1); q=(1-np.abs(p[...,::-1]))*np.where(p>=0,1,-1); p=np.where(z[...,None]<0,q,p); d=np.concatenate([p,z[...,None]],-1); return d/np.linalg.norm(d,axis=-1,keepdims=True)
def stars(folder):
    F=json.load(open(folder+'/data/stars.8.json',encoding='utf-8'))['features']; S=np.array([(*f['geometry']['coordinates'],float(f['properties']['mag']),float(f['properties']['bv'] or .5)) for f in F]); S=S[S[:,2]<6.9]; S=S[np.argsort(-S[:,2])]      # the brightest come last and stay
    u=fold(way(S[:,0],S[:,1]))*N; k=np.minimum(u.astype(int),N-1); A=np.zeros((N,N,4),np.uint8); q=np.round((u-k)*255); A[k[:,1],k[:,0]]=np.stack([q[:,0],q[:,1],np.clip(np.round((7-S[:,2])/8.6*254)+1,1,255),np.clip(np.round((S[:,3]+.4)/2.4*255),0,255)],-1)
    print('stars',len(S),'in the picture',int((A[:,:,2]>0).sum()),'| up to 4 mag:',int((S[:,2]<4).sum()),int((A[:,:,2]>(7-4)/8.6*254+1).sum())); Image.fromarray(A,'RGBA').save(OUT+'sky_stars.png',optimize=True)
    x=unfold((np.argwhere(A[:,:,2]>0)[:,::-1]+A[A[:,:,2]>0][:,:2]/255.)/N); from scipy.spatial import cKDTree; d,_=cKDTree(way(S[:,0],S[:,1])).query(x); print('largest mistake of a place %.4f degrees'%np.degrees(d.max()))
def milky(folder):
    W,H=2048,1024; L=np.zeros((H,W),np.float32)
    for f,b in zip(json.load(open(folder+'/data/mw.json',encoding='utf-8'))['features'],(.10,.17,.22,.25,.26)):
        I=Image.new('L',(W,H),0)
        for poly in f['geometry']['coordinates']:
            M=Image.new('L',(W,H),0); D=ImageDraw.Draw(M)
            for ring in poly:
                r=np.array(ring,float); r[:,0]=np.degrees(np.unwrap(np.radians(r[:,0]))); X=np.zeros((H,W),bool)
                for off in(-360,0,360): m=Image.new('L',(W,H),0); ImageDraw.Draw(m).polygon([((x+off+180)/360*W,(90-y)/180*H) for x,y in r],fill=255); X^=np.array(m)>0
                M=Image.fromarray(((np.array(M)>0)^X).astype(np.uint8)*255)
            I=Image.fromarray(np.maximum(np.array(I),np.array(M)))
        L+=b*np.array(I.filter(ImageFilter.GaussianBlur(9)),np.float32)/255
    yy,xx=np.mgrid[0:N,0:N]; d=unfold((np.stack([xx,yy],-1)+.5)/N); u=(np.degrees(np.arctan2(d[...,1],d[...,0]))+180)/360*W-.5; v=(90-np.degrees(np.arcsin(d[...,2])))/180*H-.5; from scipy.ndimage import map_coordinates; Q=map_coordinates(L,[v,u],order=1,mode='grid-wrap')
    # grains and dark lanes, so that it does not look like a painted band
    r=np.random.default_rng(6); n=sum(np.array(Image.fromarray((r.random((s,s,s))*255).astype(np.uint8)[:,:,0]).resize((N,N),Image.BICUBIC),np.float32)/255*w for s,w in((16,.35),(37,.3),(83,.2),(180,.15))); Q=Q*np.clip(.35+1.3*n,0,1.4)
    Image.fromarray(np.clip(Q/Q.max()*255,0,255).astype(np.uint8)).save(OUT+'sky_milky.png',optimize=True); print('Milky Way: share of the sky',float((Q>.1).mean()))
if __name__=='__main__': stars(sys.argv[1]); milky(sys.argv[1])
