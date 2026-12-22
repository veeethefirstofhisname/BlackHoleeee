# satellite reflectance -> colour without the baked in sun shading, plus masks
import numpy as np,cv2,rasterio
from scipy import ndimage as nd
G='geo/'
r,g,b,n=[np.load(G+f's2_{k}.npy').astype(np.float32)/1e4 for k in('B04','B03','B02','B08')]
scl=np.load(G+'s2_SCL.npy').repeat(2,0).repeat(2,1)
dem=np.load(G+'dem20.npy'); H,W=r.shape
z=cv2.resize(dem,(W,H),interpolation=cv2.INTER_CUBIC)
zs=cv2.GaussianBlur(z,(0,0),1.5)
gy,gx=np.gradient(zs,10.0); gy=-gy              # rows go south
nx,ny,nz=-gx,-gy,np.ones_like(gx); L=np.sqrt(nx*nx+ny*ny+1); nx/=L;ny/=L;nz/=L
az,el=np.radians(145.8),np.radians(63.8)
s=(np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el))
ci=np.clip(nx*s[0]+ny*s[1]+nz*s[2],0,1)
C=.55; f=np.clip((s[2]+C)/(ci+C),.75,1.9)
snow0=((r+g+b)/3>.42)
fs=np.where(snow0,np.clip((s[2]+.35)/(ci+.35),.8,1.9),f)
R=np.stack([r,g,b],-1)*fs[...,None]
ndvi=(n-r)/(n+r+1e-4)
lake=(scl==6)&(np.abs(z-563.6)<6); lake=nd.binary_opening(lake,iterations=2)
lab,k=nd.label(lake); sz=nd.sum(lake,lab,range(1,k+1)); lake=np.isin(lab,1+np.where(sz>20000)[0]); lake=nd.binary_fill_holes(lake)
nf=n*fs
forest=np.clip((0.085-R[...,1])/0.035,0,1)*np.clip((ndvi-.45)/.2,0,1)*np.clip((.47-nf)/.12,0,1)*np.clip((2050-z)/150,0,1)*(~lake)
snow=np.clip(((R.mean(-1))-.30)/.22,0,1)
print('lake px',lake.sum(),'level',z[lake].mean(),'forest',float(forest.mean()),'snow',float(snow.mean()))
print('median forest colour',np.median(R[forest>.8],0),'meadow',np.median(R[(nf>.45)&(ndvi>.7)],0),'lake',np.median(R[lake],0),'snow',np.median(R[snow>.9],0))
np.save(G+'alb.npy',np.clip(R,0,1.2).astype(np.float16)); np.save(G+'forest.npy',(forest*255).astype(np.uint8)); np.save(G+'lake.npy',lake); np.save(G+'snow.npy',(snow*255).astype(np.uint8)); np.save(G+'z10.npy',z.astype(np.float32))
np.save(G+'ndvi.npy',(np.clip(ndvi,0,1)*255).astype(np.uint8)); np.save(G+'nir.npy',(np.clip(nf,0,1)*255).astype(np.uint8))
t=np.clip(R,0,1)**(1/2.2); cv2.imwrite('out/alb.jpg',cv2.resize((t[...,::-1]*255).astype(np.uint8),(W//4,H//4),interpolation=cv2.INTER_AREA))
from rasterio.warp import transform
pts=dict(Brienz=(8.038,46.755),Giessbach=(8.023,46.7345),Boenigen=(7.894,46.687),Iseltwald=(7.965,46.711),Ringgenberg=(7.896,46.70),Oberried=(7.962,46.738),Jungfrau=(7.963,46.537),Rothorn=(8.046,46.787),Harder=(7.853,46.697),Schynige=(7.911,46.652),Brienzwiler=(8.096,46.749))
for k,(lo,la) in pts.items():
    x,y=transform('EPSG:4326','EPSG:32632',[lo],[la]); i,j=int((5192000-y[0])/10),int((x[0]-405000)/10); print(k,round(x[0]),round(y[0]),'z',round(float(z[i,j])))
