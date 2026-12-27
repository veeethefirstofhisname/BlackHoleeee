"""window of the 1 m scan: win.py x0 y0 x1 y1 step out.npy (UTM zone 10)"""
import os,sys,re,time,concurrent.futures as cf,numpy as np
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_USERAGENT='Mozilla/5.0',CURL_CA_BUNDLE='/root/.ccr/ca-bundle.crt',GDAL_HTTP_MAX_RETRY='4',GDAL_HTTP_RETRY_DELAY='1',GDAL_CACHEMAX='256')
import rasterio; from rasterio.enums import Resampling; from rasterio.windows import from_bounds
x0,y0,x1,y1=(float(a) for a in sys.argv[1:5]); st=float(sys.argv[5]); out=sys.argv[6]; pr=('WA_EasternCascades_2019_B19','WA_CentralWildfire_D22'); W,H=int((x1-x0)/st),int((y1-y0)/st); B=[np.full((H,W),np.nan,np.float32) for _ in pr]; J=[]
for i,p in enumerate(pr):
    for k in re.findall(r'<Key>([^<]+)</Key>',open('k_%s.xml'%p).read()):
        m=re.search(r'_10_x(\d+)y(\d+)_',k)
        if m:
            a,b=int(m[1])*10000,int(m[2])*10000
            if a<x1 and a+10000>x0 and b-10000<y1 and b>y0: J.append((i,k,max(x0,a),max(y0,b-10000),min(x1,a+10000),min(y1,b)))
def get(j):
    i,k,a,b,c,d=j
    with rasterio.open('/vsicurl/https://prd-tnm.s3.amazonaws.com/'+k) as f:
        w=int(round((c-a)/st)); h=int(round((d-b)/st)); z=f.read(1,window=from_bounds(a,b,c,d,f.transform),out_shape=(h,w),resampling=Resampling.average if st>1 else Resampling.nearest,boundless=False).astype(np.float32)
    z[(z<-1000)|(z>1e5)]=np.nan; return i,z,int(round((a-x0)/st)),int(round((y1-d)/st))
t0=time.time()
with cf.ThreadPoolExecutor(6) as ex:
    for f in cf.as_completed([ex.submit(get,j) for j in J]): i,z,c,r=f.result(); h,w=z.shape; q=B[i][r:r+h,c:c+w]; B[i][r:r+h,c:c+w]=np.where(np.isnan(z[:q.shape[0],:q.shape[1]]),q,z[:q.shape[0],:q.shape[1]])
A,Z=B; d=(Z-A)[~np.isnan(Z-A)]; R=np.where(np.isnan(A),Z,A); np.save(out,R); print(R.shape,'range',np.nanmin(R),np.nanmax(R),'empty',round(float(np.isnan(R).mean()),4),'both scans differ by (median)',round(float(np.median(np.abs(d))),3) if len(d) else None,round(time.time()-t0,1),'s')
