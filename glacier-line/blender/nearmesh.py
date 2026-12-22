from terrain import *; from scatter import meadow
from scipy.spatial import cKDTree; import os
def near_h(X,Y):
    h=height(X,Y); r,d=rail_dist(X,Y,step=.5); s=np.hypot(np.gradient(h,axis=1),np.gradient(h,axis=0))/abs(X[0,1]-X[0,0])
    ax=bed(); da,ia=cKDTree(ax[:,:2]).query(np.stack([X.ravel(),Y.ravel()],-1)); da=da.reshape(X.shape); fl=ax[ia,2].reshape(X.shape)
    k=ss(4,16,r)*ss(5,14,da); rk=ss(.75,1.5,s)
    wx=fbm(X,Y,h,scale=17,oct=3,seed=81)*6; wy=fbm(X,Y,h,scale=17,oct=3,seed=82)*6
    det=(ridged(X+wx,Y+wy,h*.5,scale=13,oct=6,seed=83)-.4)*(1.0+4.2*rk)+fbm(X,Y,scale=5,oct=4,seed=84)*(.55+.5*rk); h=h+det*k
    # formation of the line on the hillside: cut on the uphill side, retaining wall on the valley side
    n=side(X,Y,d); on=(d>L_ARC-3)&(d<400); f=RZ-.80; w=ss(3.4,10.,r); wl=(d<WALL_END)|(d>D_OUT+400)
    out_=f*(1-w)+h*w; foot=RZ-np.interp(d,[136,150,190,215],[8.6,8.,6.6,5.])-(np.maximum(n-2.6,0))*.66+fbm(X,Y,scale=6,oct=4,seed=87)*1.1; low=np.minimum(h,foot); fw_=ss(28,46,n); low=low*(1-fw_)+h*fw_; in_=np.where(n<1.0,f,low*ss(1.0,1.5,n)+f*(1-ss(1.0,1.5,n)))
    fade=ss(0,14,WALL_END-d); in_=in_*fade+out_*(1-fade); h=np.where(on,np.where(n>0,in_,out_),h)
    # shelf in front of the tunnel mouth and the bore itself
    bore=(d<1.5)&(d>-30)&(r<3.6)&(h<RZ+16); h=np.where((d<6)&(d>-1.5)&(r<3.4),np.minimum(h,RZ-.85),h)
    # footpath beside the stream
    pt=resample(PATH,1.); dp,ip=cKDTree(pt[:,:2]).query(np.stack([X.ravel(),Y.ravel()],-1)); dp=dp.reshape(X.shape); 
    # stream bed: stony trough
    h=fl+(h-fl)*ss(2.0,14.,da)-1.5*(1-ss(2.5,8,da))+fbm(X,Y,scale=2.2,oct=3,seed=85)*.5*(1-ss(6,14,da))
    bk=resample(BROOK,.5); db=cKDTree(bk[:,:2]).query(np.stack([X.ravel(),Y.ravel()],-1))[0].reshape(X.shape); h=np.where(db<14,h*(1-(1-ss(3,13,db))*.75)+cv2.GaussianBlur(h.astype(np.float32),(0,0),5)*(1-ss(3,13,db))*.75,h)-.75*(1-ss(.9,3.2,db))
    rdw=cKDTree(resample(ROAD,1.)[:,:2]).query(np.stack([X.ravel(),Y.ravel()],-1))[0].reshape(X.shape); dp=np.minimum(dp,np.maximum(rdw-1.1,0)); lvl=cv2.GaussianBlur(h.astype(np.float32),(0,0),6); pw=1-ss(1.0,2.6,dp); h=h*(1-pw)+(lvl+.05)*pw
    return h,s,np.minimum(da,db+1.2),r,d,dp,bore
def build(x0=-262,x1=302,y0=-162,y1=640,st=.6):
    x=np.arange(x0,x1,st); y=np.arange(y0,y1,st); X,Y=np.meshgrid(x,y); h,s,da,r,d,dp,bore=near_h(X,Y)
    
    if os.path.exists(G+'rock.npz'):
        fp=np.load(G+'rock.npz')['foot']; m=np.zeros(X.shape,np.uint8); m[np.clip(np.round((fp[:,1]-y0)/st).astype(int),0,len(y)-1),np.clip(np.round((fp[:,0]-x0)/st).astype(int),0,len(x)-1)]=1; m=cv2.erode(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)),np.ones((3,3),np.uint8)); bore=bore|(m>0)
    e=np.minimum.reduce([X-x0,x1-X,Y-y0,y1-Y]); h=h-3.0*(1-ss(0,14,e))
    gx=np.gradient(h,axis=1)/st; gy=np.gradient(h,axis=0)/st; sl=np.hypot(cv2.GaussianBlur(gx,(0,0),2),cv2.GaussianBlur(gy,(0,0),2)); n=fbm(X,Y,scale=22,oct=4,seed=86)
    rock=ss(.95,1.45,sl+n*.9)*np.maximum(ss(3.5,7,r),ss(1.5,4,np.abs(h-RZ))); gravel=np.maximum((1-ss(3.2,6.2,da+n*4)),0); mead=meadow(X,Y)
    np.savez(G+'near.npz',v=np.stack([X,Y,h],-1).astype(np.float32),rock=rock.astype(np.float32),gravel=gravel.astype(np.float32),mead=mead.astype(np.float32),wet=(1-ss(2,9,da)).astype(np.float32),path=(1-ss(.75,1.25,dp+fbm(X,Y,scale=2.5,oct=3,seed=88)*.5)).astype(np.float32),hole=bore); print('near',X.shape,float(rock.mean()))
if __name__=="__main__": build()
