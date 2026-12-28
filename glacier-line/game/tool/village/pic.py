import numpy as np,cv2,re
X0,Y0,S,NX,NY=-310.,2560.,.25,1560,1320; N=NX*NY
def load(p='grid.bin'):
    b=open(p,'rb').read(); g=lambda k,t,o: np.frombuffer(b,t,N,o).reshape(NY,NX); return dict(z=g(0,'<f4',0),top=g(0,'<f4',4*N),over=g(0,'<f4',8*N),kind=g(0,'u1',12*N),clear=g(0,'u1',13*N),lane=g(0,'u1',14*N),tk=g(0,'u1',15*N))
PAL=np.array([[120,120,120],[90,150,90],[150,170,190],[95,95,100],[165,170,175],[90,130,170],[200,180,160],[250,250,250],[50,100,50],[60,80,100]],np.uint8)
def base(g):
    t=np.where(g['top']<-900,0,g['top']); gy,gx=np.gradient(t); sh=np.clip(.75+(gx-gy)*.25,.35,1.25); im=PAL[np.minimum(g['tk'],9)].astype(float); im[g['tk']==255]=(150,110,40); walk=(g['z']>-900)&(g['clear']>0)&(g['top']-g['z']<.4); im*=sh[...,None]; im[~walk&(g['tk']!=255)]*=.62; c1=walk&(g['clear']==1); im[c1]=im[c1]*.8+np.array([0,60,90])*.5; l=(g['lane']>0)&walk; im[l]=im[l]*.75+np.array([0,0,255])*.25
    r=(g['z']>-900)&(g['clear']==0)&(g['over']>.9)&(g['over']<1.2); im[r]=(255,0,255); r=(g['z']>-900)&(g['clear']==0)&(g['over']>.38)&(g['over']<.5); im[r]=(0,255,255); return np.clip(im,0,255).astype(np.uint8)
def crop(im,x0,x1,y0,y1,k,step=10):
    i0,i1,j0,j1=[int(round(q)) for q in ((x0-X0)/S,(x1-X0)/S,(y0-Y0)/S,(y1-Y0)/S)]; o=cv2.resize(im[j0:j1,i0:i1][::-1],None,fx=k*S,fy=k*S,interpolation=cv2.INTER_NEAREST).copy(); P=lambda x,y:(int((x-x0)*k),int((y1-y)*k))
    for x in np.arange(np.ceil(x0/step)*step,x1,step): cv2.line(o,P(x,y0),P(x,y1),(60,60,60),1); cv2.putText(o,'%d'%x,(P(x,y0)[0]+2,o.shape[0]-4),0,.4,(255,255,255),1,cv2.LINE_AA)
    for y in np.arange(np.ceil(y0/step)*step,y1,step): cv2.line(o,P(x0,y),P(x1,y),(60,60,60),1); cv2.putText(o,'%d'%y,(2,P(x0,y)[1]-2),0,.4,(255,255,255),1,cv2.LINE_AA)
    return o,P
def spots():
    o=[]
    for l in open('/home/user/BlackHoleeee/glacier-line/game/story/places.txt'):
        m=re.match(r'^(\w+)\s+(\w+)\s+(-?[\d.]+),(-?[\d.]+),([+-]?[\d.]+)(?:,(-?[\d.]+))?\s',l)
        if m: o.append((m[1],m[2],float(m[3]),float(m[4])))
    return o
if __name__=='__main__':
    im=base(load())
    for n,(x0,x1,y0,y1,k) in enumerate([(-260,-90,2715,2800,9.4),(-240,-40,2640,2725,8),(-130,60,2730,2870,8)]):
        o,P=crop(im,x0,x1,y0,y1,k)
        for a,b,x,y in spots():
            if x0<x<x1 and y0<y<y1: cv2.circle(o,P(x,y),4,(0,200,255),-1); cv2.putText(o,a,(P(x,y)[0]+4,P(x,y)[1]),0,.35,(0,0,0),1,cv2.LINE_AA)
        cv2.imwrite('m%d.jpg'%n,o,[1,85])
