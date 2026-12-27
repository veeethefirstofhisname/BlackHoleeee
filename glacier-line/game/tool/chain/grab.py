"""my map, any part, any step, straight from the scan: grab.py X0 Y0 X1 Y1 step out.npy   (row 0 = Y0)"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/dem')
import os,re,time,concurrent.futures as cf,numpy as np; from frame import *
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_USERAGENT='Mozilla/5.0',CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1',GDAL_CACHEMAX='256')
import rasterio; from rasterio.enums import Resampling; from rasterio.windows import from_bounds; from scipy.ndimage import map_coordinates
X0,Y0,X1,Y1=(float(a) for a in sys.argv[1:5]); st=float(sys.argv[5]); out=sys.argv[6]; ss_=st; pr=('WA_EasternCascades_2019_B19','WA_CentralWildfire_D22','WA_NorthCentral_2021_B21','WA_Mount','x')
c=np.array([utm(x,y) for x in(X0,X1) for y in(Y0,Y1)]); a0,b0=np.floor(c.min(0)/100)*100-200; a1,b1=np.ceil(c.max(0)/100)*100+200; W,H=int(round((a1-a0)/ss_)),int(round((b1-b0)/ss_)); L=[]; J=[]
import glob
P=[p for p in('WA_EasternCascades_2019_B19','WA_CentralWildfire_D22','WA_NorthCentral_2021_B21') if os.path.exists('k_%s.xml'%p)]
for i,p in enumerate(P):
    for k in re.findall(r'<Key>([^<]+)</Key>',open('k_%s.xml'%p).read()):
        m=re.search(r'_10_x(\d+)y(\d+)_',k)
        if m:
            a,b=int(m[1])*10000,int(m[2])*10000
            if a<a1 and a+10000>a0 and b-10000<b1 and b>b0: J.append((i,k,max(a0,a),max(b0,b-10000),min(a1,a+10000),min(b1,b)))
B=np.full((len(P),H,W),np.nan,np.float32); t0=time.time()
def get(j):
    i,k,a,b,cc,d=j
    for q in range(3):
        try:
            with rasterio.open('/vsicurl/https://prd-tnm.s3.amazonaws.com/'+k) as f: z=f.read(1,window=from_bounds(a,b,cc,d,f.transform),out_shape=(int(round((d-b)/ss_)),int(round((cc-a)/ss_))),resampling=Resampling.average if st>1 else Resampling.nearest).astype(np.float32); break
        except Exception as e:
            if q==2: print('lost',k[-60:],repr(e)[:90]); return i,None,0,0
            time.sleep(1)
    z[(z<-1000)|(z>1e5)]=np.nan; return i,z,int(round((a-a0)/ss_)),int(round((b1-d)/ss_))
with cf.ThreadPoolExecutor(8) as ex:
    for f in cf.as_completed([ex.submit(get,j) for j in J]):
        i,z,cc,r=f.result()
        if z is None: continue
        h,w=z.shape; q=B[i][r:r+h,cc:cc+w]; z=z[:q.shape[0],:q.shape[1]]; B[i][r:r+h,cc:cc+w]=np.where(np.isnan(z),q,z)
A=B[0]
for i in range(1,len(P)): A=np.where(np.isnan(A),B[i],A)
print('loaded',A.shape,'empty',round(float(np.isnan(A).mean()),4),round(time.time()-t0,1),'s',flush=True); nx,ny=int(round((X1-X0)/st)),int(round((Y1-Y0)/st)); Z=np.empty((ny,nx),np.float32); x=X0+(np.arange(nx)+.5)*st; hole=np.isnan(A); A=np.where(hole,LAKE,A)
def rows(r):
    y=Y0+(np.arange(r,min(r+400,ny))+.5)*st; X,Y=np.meshgrid(x,y); e,n=utm(X,Y); q=[(b1-n)/ss_-.5,(e-a0)/ss_-.5]; Z[r:r+len(y)]=map_coordinates(A,q,order=1,mode='nearest')-LAKE; h=map_coordinates(hole.astype(np.float32),q,order=1,mode='nearest'); Z[r:r+len(y)][h>.01]=np.nan
with cf.ThreadPoolExecutor(3) as ex: list(ex.map(rows,range(0,ny,400)))
np.save(out,Z); print(out,Z.shape,'range',np.nanmin(Z),np.nanmax(Z),'empty',round(float(np.isnan(Z).mean()),4),round(time.time()-t0,1),'s')
