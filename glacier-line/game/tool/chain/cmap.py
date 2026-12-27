"""contour map of part of my frame: cmap.py x0 y0 x1 y1 px_per_m out.jpg [dy of the village]"""
import sys; sys.dont_write_bytecode=True; sys.path[:0]=['/tmp/claude-0/s/952884577171/scratchpad/dem','/tmp/claude-0/s/952884577171/scratchpad/b3d/py']
import numpy as np,cv2; from scipy.ndimage import map_coordinates,gaussian_filter
x0,y0,x1,y1=(float(a) for a in sys.argv[1:5]); k=float(sys.argv[5]); out=sys.argv[6]; DY=float(sys.argv[7]) if len(sys.argv)>7 else 350.
R=np.load('r1.npy'); GX,GY=-1400,-900; W,H=int((x1-x0)*k),int((y1-y0)*k); xs=x0+(np.arange(W)+.5)/k; ys=y1-(np.arange(H)+.5)/k; X,Y=np.meshgrid(xs,ys); Z=map_coordinates(R,[Y-GY-.5,X-GX-.5],order=1,mode='nearest')
gx=np.gradient(Z,axis=1)*k; gy=-np.gradient(Z,axis=0)*k; n=np.stack([-gx,-gy,np.ones_like(Z)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); L=np.array([-.55,.45,.70]); s=np.clip((n*L).sum(-1),0,1); sl=np.hypot(gx,gy)
c=np.stack([np.interp(Z,[-1,.2,1,150,400,900,1500],a) for a in([200,200,150,150,175,190,235],[170,170,190,185,190,180,235],[70,70,130,130,150,150,235])],-1); c[sl>1.0]=c[sl>1.0]*.6+np.array([150,150,160])*.4; im=(c*(.35+.85*s[...,None])).clip(0,255).astype(np.uint8); im=np.ascontiguousarray(im[...,::-1]) if False else np.ascontiguousarray(im)
G=gaussian_filter(Z,1.2*k)
for st,col,t in((10,(90,70,50),1),(50,(60,30,10),2)):
    q=np.floor(G/st); e=(q!=np.roll(q,1,0))|(q!=np.roll(q,1,1)); e[0]=0; e[:,0]=0
    if t>1: e=cv2.dilate(e.astype(np.uint8),np.ones((2,2),np.uint8))>0
    im[e&(Z>.3)]=col
P=lambda x,y:(int((x-x0)*k),int((y1-y)*k)); import layout as LY, village as V
pl=lambda a,c,w=2:cv2.polylines(im,[np.array([P(*q[:2]) for q in a],np.int32)],False,c,w,cv2.LINE_AA)
p,_,_=LY.rail(np.arange(-120,900,5.)); pl(p,(220,0,0)); pl([q for q in LY.AXIS if q[1]<700],(0,60,255)); cr=np.load('creek.npy'); from frame import mine; u,v=mine(cr[:,0],cr[:,1]); pl(np.c_[u,v],(0,200,255),1)
cv2.rectangle(im,P(-262,640),P(301,-162),(255,255,0),1)
pl(V.SHORE+[0,DY],(255,0,255)); [pl(np.array(q[1])+[0,DY],(120,0,120),1) for q in V.LANES.values()]
for h in V.VILH+V.BOATH: cv2.circle(im,P(h[1],h[2]+DY),max(2,int(4*k)),(160,30,0),-1)
for h in V.ALPH: cv2.circle(im,P(h[1],h[2]),max(2,int(4*k)),(160,30,0),-1)
pl(__import__('terrain').ROAD,(120,0,120),1)
for g in range(int(np.ceil(x0/100)*100),int(x1)+1,100): cv2.line(im,P(g,y0),P(g,y1),(0,0,0),1) if g%500==0 else None; cv2.putText(im,str(g),(P(g,0)[0]+2,10),0,.36,(0,0,0),1)
for g in range(int(np.ceil(y0/100)*100),int(y1)+1,100): cv2.line(im,P(x0,g),P(x1,g),(0,0,0),1) if g%500==0 else None; cv2.putText(im,str(g),(2,P(0,g)[1]+4),0,.36,(0,0,0),1)
for gx_ in range(int(np.ceil(x0/100)*100),int(x1)+1,100):
    for gy_ in range(int(np.ceil(y0/100)*100),int(y1)+1,100):
        z=float(map_coordinates(R,[[gy_-GY-.5],[gx_-GX-.5]],order=1,mode='nearest')[0]); q=P(gx_,gy_)
        if 0<=q[0]<W and 0<=q[1]<H: cv2.circle(im,q,1,(0,0,0),-1); cv2.putText(im,'%d'%z,(q[0]+2,q[1]-2),0,.33,(0,0,60),1,cv2.LINE_AA)
import PIL.Image as I; I.fromarray(im).save(out,quality=90); print(im.shape)
