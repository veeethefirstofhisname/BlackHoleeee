"""the picture of the boot prints (chapter 4): four prints side by side, .18 x .36 metres each: right and left with much clay, right and left with little. Red = where clay lies, green = how thick, blue = how wet.   python st_along_pics.py OUT.png"""
import sys,numpy as np,cv2
rng=np.random.default_rng(614); W,H=512,1024; PX=.36/H          # one cell; metres per point
def soft(n,s): a=cv2.GaussianBlur(rng.standard_normal((H,W)).astype(np.float32),(0,0),s); return (a-a.mean())/a.std()
def sole():
    """outline of the sole of a rubber boot, size 47: .335 m long, .122 m wide at the ball, .088 at the heel; toe upwards. Right foot"""
    y=(1-np.cos(np.linspace(0,np.pi,90)))/2; w=np.interp(y,[0,.12,.26,.42,.56,.72,.86,1.],[.082,.084,.088,.074,.092,.120,.114,.104]); L=.335          # width of the middle part; both ends are round
    w*=np.sqrt(np.clip(1-np.clip((.125-y)/.125,0,1)**2,0,1))*np.sqrt(np.clip(1-np.clip((y-.83)/.17,0,1)**2.2,0,1)); mid=np.interp(y,[0,.26,.45,.72,1.],[.000,.000,-.004,-.004,.008])
    a=np.r_[np.c_[mid+w/2,y*L],np.c_[mid-w/2,y*L][::-1]]; return np.c_[a[:,0]/PX+W/2,H/2+(.5*L-a[:,1])/PX]
def lugs():
    """the profile that presses clay away: bars across the ball and the heel, a smooth arch between them, a rim all around. 1 = rubber stood here, clay stays in the gaps beside it"""
    y,x=np.mgrid[0:H,0:W].astype(np.float32); u=(x-W/2)*PX; v=(H/2-y)*PX+.5*.335; zig=.010*np.abs(((u/.030)%1)*2-1); p=((v+zig)/.0165)%1; bar=(p<.50); gap=np.abs(((u/.030)%1)-.5)<.07; arch=(v>.105)&(v<.150); return bar&~gap&~arch
def one(clay,left):
    S=np.zeros((H,W),np.uint8); cv2.fillPoly(S,[np.round(sole()*16).astype(np.int32)],1,cv2.LINE_8,4); d=cv2.distanceTransform(S,cv2.DIST_L2,5)*PX; v=(H/2-np.mgrid[0:H,0:W][0])*PX+.5*.335; A=np.exp(-((v-.128)/.020)**2); out=cv2.distanceTransform(1-S,cv2.DIST_L2,5)*PX; L=lugs().astype(np.float32); L=cv2.GaussianBlur(L,(0,0),2.2)
    press=.35*soft(0,60)+.25*soft(0,18)+.12*soft(0,5)          # where the foot stood hard
    k=(S>0)*(.50+.42*clay-.62*L+.42*press-1.0*(1-clay)*np.clip((d-.012)/.03,0,1)-.35*A); rim=np.exp(-(out/.0032)**2)*(S==0)*(.75*clay+.3*soft(0,9)); y=np.mgrid[0:H,0:W][0].astype(np.float32)
    drag=cv2.blur((k*(S>0)).astype(np.float32),(3,91))*(S==0)*(y>H/2)*.9*clay          # a little clay is dragged along behind the heel
    k=np.maximum(np.maximum(k,rim),drag); crumbs=np.zeros((H,W),np.float32)
    for _ in range(int(26*clay)+6): a=rng.uniform(0,2*np.pi); r=rng.uniform(.4,1.15); cv2.circle(crumbs,(int(W/2+np.cos(a)*r*.075/PX),int(H/2+np.sin(a)*r*.165/PX)),int(rng.uniform(1.5,6.5)),1.,-1,cv2.LINE_AA)
    k=np.maximum(k,crumbs*(.6+.2*soft(0,3))); m=np.clip((k-.42+.10*soft(0,1.4))/.16,0,1); thick=np.clip(.5+.9*(k-.5)+.22*soft(0,4),0,1); wet=np.clip(.55+.3*soft(0,26)+.25*(out<.02),0,1); f=np.stack([m,thick,wet],2); e=np.ones((H,W),np.float32); e[:6]=e[-6:]=0; e[:,:6]=e[:,-6:]=0; f[:,:,0]*=e; return f[:,::-1] if left else f
A=np.concatenate([one(.92,False),one(.92,True),one(.40,False),one(.40,True)],1); cv2.imwrite(sys.argv[1],np.round(A[:,:,::-1]*255).astype(np.uint8)); print(sys.argv[1],A.shape,'clay covers',[round(float(q[:,:,0].mean()),3) for q in np.split(A,4,1)])
