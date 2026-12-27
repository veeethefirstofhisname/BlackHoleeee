import sys; sys.dont_write_bytecode=True; sys.path[:0]=['/tmp/claude-0/s/952884577171/scratchpad/dem','/tmp/claude-0/s/952884577171/scratchpad/b3d/py']
import numpy as np,cv2,os; from scipy.ndimage import map_coordinates
SC=np.load('r1.npy'); GX,GY=-1400,-900

from terrain import *
x0,y0,x1,y1=-460,-420,520,900
if not os.path.exists('mine2.npy'):
    x=np.arange(x0,x1,2.)+1; y=np.arange(y0,y1,2.)+1; X,Y=np.meshgrid(x,y); h=np.empty(X.shape,np.float32)
    for i in range(0,len(y),110): h[i:i+110]=height(X[i:i+110],Y[i:i+110])
    np.save('mine2.npy',h)
x0,y0,x1,y1=-460,-420,520,900; k=1.2; M=np.load('mine2.npy'); W,H=int((x1-x0)*k),int((y1-y0)*k); xs=x0+(np.arange(W)+.5)/k; ys=y1-(np.arange(H)+.5)/k; X,Y=np.meshgrid(xs,ys); m=map_coordinates(M,[(Y-y0)/2-.5,(X-x0)/2-.5],order=1,mode='nearest'); s=map_coordinates(SC,[Y-GY-.5,X-GX-.5],order=1,mode='nearest'); d=m-s
def sh(z): gx=np.gradient(z,axis=1)*k; gy=-np.gradient(z,axis=0)*k; n=np.stack([-gx,-gy,np.ones_like(z)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); return np.clip((n*np.array([-.55,.45,.70])).sum(-1),0,1)
def pic(z,c,lab):
    im=np.ascontiguousarray((c*(.4+.8*sh(z)[...,None])).clip(0,255).astype(np.uint8)); G=cv2.GaussianBlur(z.astype(np.float32),(0,0),2)
    for st,col,t in((10,(90,70,50),1),(50,(60,30,10),2)):
        q=np.floor(G/st); e=(q!=np.roll(q,1,0))|(q!=np.roll(q,1,1)); e[0]=0; e[:,0]=0; e=cv2.dilate(e.astype(np.uint8),np.ones((t,t),np.uint8))>0; im[e]=col
    P=lambda x,y:(int((x-x0)*k),int((y1-y)*k)); pl=lambda a,c,w=2:cv2.polylines(im,[np.array([P(*q[:2]) for q in a],np.int32)],False,c,w,cv2.LINE_AA)
    p,_,_=rail(np.arange(-60,500,5.)); pl(p,(220,0,0)); pl([q for q in AXIS if q[1]<900],(0,60,255)); pl(ROAD,(120,0,120)); pl(FACE,(255,255,255)); pl(PATH,(255,160,0),1); pl(BROOK,(0,200,255),2); cv2.rectangle(im,P(-262,640),P(301,-162),(255,255,0),1)
    for g in range(-400,520,100): cv2.putText(im,str(g),(P(g,0)[0]+2,10),0,.36,(0,0,0),1)
    for g in range(-400,900,100): cv2.putText(im,str(g),(2,P(0,g)[1]+4),0,.36,(0,0,0),1)
    for a in range(-450,520,50):
        for b in range(-400,900,50):
            q=P(a,b); 
            if 0<=q[0]<W-20 and 0<=q[1]<H: cv2.circle(im,q,1,(0,0,0),-1); cv2.putText(im,'%d'%lab[q[1],q[0]],(q[0]+2,q[1]-2),0,.33,(0,0,60),1,cv2.LINE_AA)
    return im
g=np.array([170,190,140.]); a=pic(m,np.broadcast_to(g,m.shape+(3,)),m); t=np.clip(d/100,-1,1)[...,None]; c=np.where(t>0,np.array([235,235,235])*(1-t)+np.array([230,80,60])*t,np.array([235,235,235])*(1+t)+np.array([60,110,230])*-t); b=pic(m,c,d); import PIL.Image as I; I.fromarray(a).save('mine.jpg',quality=88); I.fromarray(b).save('diff.jpg',quality=88); print(a.shape)
