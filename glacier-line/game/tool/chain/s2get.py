"""satellite bands of the real mountains on my own 10 m grid, 36 km wide (row 0 = y -18000)"""
import os,sys,numpy as np,rasterio
from rasterio.windows import from_bounds
from rasterio.enums import Resampling
from concurrent.futures import ThreadPoolExecutor
from scipy.ndimage import map_coordinates
sys.path.insert(0,'.'); from frame import utm
os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR',CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif',GDAL_HTTP_TIMEOUT='60',GDAL_HTTP_MULTIPLEX='YES')
B='/vsicurl/https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/10/U/FU/'
S=dict(jun='2020/8/S2A_10UFU_20200815_1_L2A',early='2022/7/S2B_10UFU_20220711_0_L2A')
g=np.arange(-17995.,18000.,10.); X,Y=np.meshgrid(g,g); E,N=utm(X,Y); e0,e1,n0,n1=E.min()-60,E.max()+60,N.min()-60,N.max()+60
def band(a):
    k,b=a; out='s2_%s_%s.npy'%(k,b)
    if os.path.exists(out): return out
    with rasterio.open(B+S[k]+'/'+b+'.tif') as r:
        w=from_bounds(e0,n0,e1,n1,r.transform); A=r.read(1,window=w,boundless=True,fill_value=0); t=r.window_transform(w)
    c=(E-t.c)/t.a-.5; q=(N-t.f)/t.e-.5; o=map_coordinates(A.astype(np.float32),[q,c],order=0 if b=='SCL' else 1,mode='nearest'); np.save(out,np.clip(o,0,65535).astype(np.uint16 if b!='SCL' else np.uint8)); return out,A.shape,float(np.percentile(o,50))
with ThreadPoolExecutor(5) as ex:
    for r in ex.map(band,[(k,b) for k in S for b in(('B02','B03','B04','B08','B11','SCL') if k=='jun' else ('B02','B03','B04','B08','B11','SCL'))]): print(r,flush=True)
