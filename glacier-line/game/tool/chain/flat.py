"""flat spots in a region: flat.py x0 x1 y0 y1 length depth zmin zmax [count]"""
import sys; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool'); from ways import *
from scipy.ndimage import maximum_filter,minimum_filter,distance_transform_edt
G=base2(); x0,x1,y0,y1,L,D,z0,z1=map(float,sys.argv[1:9]); n=int(sys.argv[9]) if len(sys.argv)>9 else 8; st=G.st; i0,i1,j0,j1=int((x0-G.x0)/st),int((x1-G.x0)/st),int((y0-G.y0)/st),int((y1-G.y0)/st); a=G.a[j0:j1,i0:i1]; q=np.load(V+'lakes2.npz'); lake=(q['big']|q['tarn'])[j0:j1,i0:i1]; d=distance_transform_edt(~lake)*st
r=(int(D/2/st),int(L/2/st)); hi=np.maximum(maximum_filter(a,(2*r[0]+1,2*r[1]+1)),0); lo=minimum_filter(a,(2*r[0]+1,2*r[1]+1)); hj=maximum_filter(a,(2*r[1]+1,2*r[0]+1)); lj=minimum_filter(a,(2*r[1]+1,2*r[0]+1)); s=np.minimum(hi-lo,hj-lj); s=np.where((a>z0)&(a<z1)&~lake,s,99)
for _ in range(n):
    j,i=np.unravel_index(np.argmin(s),s.shape)
    if s[j,i]>50: break
    print('  (%d, %d) z %.1f  difference %.1f m  to the water %.0f m'%(x0+(i+.5)*st,y0+(j+.5)*st,a[j,i],s[j,i],d[j,i])); b=int(45/st); s[max(j-b,0):j+b,max(i-b,0):i+b]=99
