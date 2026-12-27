"""contour map of the new ground: landmap.py x0 y0 x1 y1 pixels_per_metre out.jpg [step of the numbers]"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); from land import *; import PIL.Image as I,os
def draw(G,x0,y0,x1,y1,k,lines=(),step=100,num=True,every=10):
    W,H=int((x1-x0)*k),int((y1-y0)*k); X,Y=np.meshgrid(x0+(np.arange(W)+.5)/k,y1-(np.arange(H)+.5)/k); Z=G(X,Y); gx=np.gradient(Z,axis=1)*k; gy=-np.gradient(Z,axis=0)*k; n=np.stack([-gx,-gy,np.ones_like(Z)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True); s=np.clip((n*np.array([-.55,.45,.70])).sum(-1),0,1); sl=np.hypot(gx,gy)
    c=np.stack([np.interp(Z,[-60,-2,.1,1,150,400,900,1500],a) for a in([30,90,120,175,150,175,190,235],[90,170,190,195,185,190,180,235],[120,190,190,140,130,150,150,235])],-1); m=sl>1.; c[m]=c[m]*.6+np.array([150,150,160])*.4; im=np.ascontiguousarray((c*(.35+.85*s[...,None])).clip(0,255).astype(np.uint8)); g=gaussian_filter(Z,1.2*k)
    for st,col,t in((every,(90,70,50),1),(50,(60,30,10),2)):
        q=np.floor(g/st); e=(q!=np.roll(q,1,0))|(q!=np.roll(q,1,1)); e[0]=0; e[:,0]=0
        if t>1: e=cv2.dilate(e.astype(np.uint8),np.ones((2,2),np.uint8))>0
        im[e&(Z>.3)]=col
    P=lambda x,y:(int((x-x0)*k),int((y1-y)*k))
    for a,col,w in lines: cv2.polylines(im,[np.array([P(*q[:2]) for q in a],np.int32)],False,col,w,cv2.LINE_AA)
    for a in range(int(np.ceil(x0/step)*step),int(x1)+1,step): cv2.putText(im,str(a),(P(a,0)[0]+2,10),0,.36,(0,0,0),1)
    for b in range(int(np.ceil(y0/step)*step),int(y1)+1,step): cv2.putText(im,str(b),(2,P(0,b)[1]+4),0,.36,(0,0,0),1)
    if num:
        for a in range(int(np.ceil(x0/step)*step),int(x1),step):
            for b in range(int(np.ceil(y0/step)*step)+0,int(y1),step): q=P(a,b); cv2.circle(im,q,1,(0,0,0),-1); cv2.putText(im,'%d'%G(np.array([a]),np.array([b]))[0],(q[0]+2,q[1]-2),0,.34,(0,0,60),1,cv2.LINE_AA)
    return im,P
def base2(): q=np.load(V+'base2.npz'); return Grid(q['a'],float(q['x0']),float(q['y0']),float(q['st']))
if __name__=='__main__':
    x0,y0,x1,y1,k=(float(a) for a in sys.argv[1:6]); G=base2(); B=np.load(V+'stream.npy'); p,_,_=rail(np.arange(-60,420,4.)); L=[(B,(0,60,255),1),(p,(220,0,0),2),(np.vstack([CORE,CORE[:1]]),(255,255,0),1),(np.vstack([FARM,FARM[:1]]),(255,255,0),1),(RAVINE,(0,170,255),1),(np.array(VI.SHORE)+[DX,DY],(255,0,255),1)]+[(np.array(q[1])+[DX,DY],(120,0,120),1) for q in VI.LANES.values()]
    im,P=draw(G,x0,y0,x1,y1,k,L,int(sys.argv[7]) if len(sys.argv)>7 else 100)
    for h in VI.VILH+VI.BOATH: cv2.circle(im,P(h[1]+DX,h[2]+DY),max(2,int(4*k)),(160,30,0),-1)
    for h in VI.ALPH: cv2.circle(im,P(h[1],h[2]),max(2,int(4*k)),(160,30,0),-1)
    I.fromarray(im).save(sys.argv[6],quality=90); print(im.shape)
