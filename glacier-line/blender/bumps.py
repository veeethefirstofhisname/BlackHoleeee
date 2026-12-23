"""does anything that moves run through something that stands still? every point of the still picture is put back into the scene with its depth and compared with the space the vehicles and people sweep. args: clip tag view [out.jpg]"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from cut import *
import moves
from scipy.ndimage import map_coordinates
clip,tag,view=sys.argv[1:4]; Q=rd(MO(tag)+'plate.exr'); Z=Q[[k for k in Q if k.endswith('Depth.Z')][0]]; IX=np.round(Q[[k for k in Q if 'Index' in k][0]]); A=Q[pick(Q,'Combined.A')]; V=VIEWS[view]; H,W=Z.shape
y,p=np.radians(V['yaw']),np.radians(V['pitch']); F=np.array([np.sin(y)*np.cos(p),np.cos(y)*np.cos(p),np.sin(p)]); R_=np.array([np.cos(y),-np.sin(y),0.]); U=np.cross(R_,F); FL=W/2/np.tan(np.radians(V['fov']/2)); E=np.array(V['eye'],float)
yy,xx=np.mgrid[0:H,0:W]; ok=(Z<160)&(A>.5); yy,xx=yy[ok],xx[ok]; X=E+Z[ok][:,None]*(F+R_*((xx+.5-W/2)/FL)[:,None]+U*((H/2-yy-.5)/FL)[:,None]); ix=IX[ok]
v=np.load(B+'geo/vil.npz',allow_pickle=True)['v']; gz=map_coordinates(v[...,2],[(X[:,1]-v[0,0,1])/.5,(X[:,0]-v[0,0,0])/.5],order=1,mode='nearest'); up=X[:,2]-gz; k=(up>.30)&(up<4.); X,ix,xx,yy,up=X[k],ix[k],xx[k],yy[k],up[k]
from scipy.spatial import cKDTree; T=cKDTree(X[:,:2]); mark=np.zeros((H,W),np.uint8); n=c_=0
for o in moves.load(clip):
    name=getattr(o,'n','?'); car=isinstance(o,moves.Drive); hx,hy=(o.h[0]-.06,o.h[1]) if car else (.22,.18); top=o.h[2] if car else 1.7; hit={}
    for f in range(0,CLIPS[[q for q,c in CLIPS.items() if c.get('clip')==clip][0]]['n'],2):
        M=o.at(f); i=np.array(T.query_ball_point(M[:2,3],np.hypot(hx,hy)+.1),int)
        if not len(i): continue
        q=(X[i]-M[:3,3])@M[:3,:3]; m=(np.abs(q[:,0])<hx)&(np.abs(q[:,1])<hy)&(q[:,2]<top)&(q[:,2]>.30)
        if m.any(): hit[f]=int(m.sum()); mark[yy[i[m]],xx[i[m]]]=1 if car else 2; dep=np.abs(np.abs(q[m][:,0])-hx).max()
    kinds={}
    for j in np.unique(ix[mark[yy,xx]>0]): kinds[int(j)]=int((ix[mark[yy,xx]>0]==j).sum())
    print(f'{name:14s}','free' if not hit else f'touches something in pictures {min(hit)}..{max(hit)}, most points {max(hit.values())} at {max(hit,key=hit.get)}')
if len(sys.argv)>4:
    C=np.clip(xyz(Q,'Combined'),0,None)*1.7; C=(np.clip(C/(1+C),0,1)**(1/2.2)*255)[...,::-1].copy(); C[cv2.dilate((mark==1).astype(np.uint8),np.ones((3,3),np.uint8))>0]=(0,0,255); C[cv2.dilate((mark==2).astype(np.uint8),np.ones((3,3),np.uint8))>0]=(255,0,255); cv2.imwrite(sys.argv[4],C.astype(np.uint8),[1,90]); print('index of what was hit',kinds)
