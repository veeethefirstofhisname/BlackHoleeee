"""the skin pictures carry a painted eye with dark make-up where the rims of the lids lie: real rims are light and pink. Makes a copy of every skin picture with natural rims (assets/eyeskin), changes nothing but the two eyes"""
import cv2,numpy as np,glob,os,sys
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'; D=B+'bcfg/extensions/.user/user_default/mpfb/data/skins/'
FACES=('young_caucasian_male','middleage_caucasian_male','old_caucasian_male','young_caucasian_female','young_caucasian_female2','middleage_caucasian_female','old_caucasian_female','mindfront_skin_male_african_middleage','middleage_african_female','young_asian_male','young_asian_female','cutoff3d_indian_female_skin','onlytheghosts_middle_aged_eurasian_female')
DARK=('mindfront_skin_male_african_middleage','middleage_african_female'); from scipy.interpolate import griddata; q=np.load(B+'geo/liduv.npz'); os.makedirs(B+'assets/eyeskin',exist_ok=True); show=[]
def hull(P,s,x0,y0,w,h,grow=0):
    m=np.zeros((h,w),np.uint8); p=np.stack([P[:,0]*s-x0,(1-P[:,1])*s-y0],-1).astype(np.float32); cv2.fillConvexPoly(m,cv2.convexHull(p).astype(np.int32),255)
    return cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*grow+1,)*2)) if grow else m
for n in FACES:
    f=[p for p in glob.glob(D+n+'/*') if p.lower().endswith(('.png','.jpg')) and not any(k in os.path.basename(p).lower() for k in('norm','thumb','spec','bump','rough'))]
    f=sorted(f,key=lambda p:('diff' not in p.lower(),-os.path.getsize(p)))
    if not f: print(n,'no picture'); continue
    im=cv2.imread(f[0],cv2.IMREAD_UNCHANGED); s=im.shape[1]; k=s/2048.; new=im.copy(); T=[]
    for e in 'LR':
        U,d,Z=q[e+'_uv'],q[e+'_d'],q[e+'_z'][:,2]; on=(U[:,0]*2048>1650)&(U[:,0]*2048<1830)&((1-U[:,1])*2048>900)&((1-U[:,1])*2048<1230); U,d,Z=U[on],d[on],Z[on]; X,Y=U[:,0]*s,(1-U[:,1])*s; g=int(26*k); x0,x1,y0,y1=int(X.min())-g,int(X.max())+g,int(Y.min())-g,int(Y.max())+g; w,h=x1-x0,y1-y0; c=im[y0:y1,x0:x1,:3].copy()
        far=hull(U,s,x0,y0,w,h,int(3*k)); rim=hull(U[d<.0008],s,x0,y0,w,h); soft=lambda m,r:cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),r*k)[...,None]; z=min(1.,512/w); b=cv2.inpaint(cv2.resize(c,None,fx=z,fy=z,interpolation=cv2.INTER_AREA),cv2.resize(far,None,fx=z,fy=z,interpolation=cv2.INTER_NEAREST),5,cv2.INPAINT_TELEA); b=cv2.resize(b,(w,h),interpolation=cv2.INTER_CUBIC); b=cv2.GaussianBlur(b,(0,0),5*k).astype(np.float32)
        yy,xx=np.mgrid[0:h,0:w]; pts=np.stack([X-x0,Y-y0],-1); up=griddata(pts,Z,(xx,yy),method='nearest').astype(np.float32); up=cv2.GaussianBlur(np.clip(up/.0025+.5,0,1).astype(np.float32),(0,0),2.*k)[...,None]          # 1 = upper lid, 0 = lower lid
        dd=griddata(pts,d*1000,(xx,yy),method='linear',fill_value=9.).astype(np.float32); line=np.exp(-((dd-1.15)/.42)**2)[...,None]*soft(far,1.)                    # where the lashes grow
        lum=lambda a:a.astype(np.float32)@np.float32([.11,.59,.30]); r=cv2.GaussianBlur(lum(c),(0,0),1.2*k)/np.maximum(lum(b),1); dark=np.clip((.985-r)/.16,0,1); dark=(dark*dark*(3-2*dark))[...,None]; wgt=soft(far,3.)*(.42+.55*dark)*(1-.30*up); o=c*(1-wgt)+b*wgt; o=o*(1-line*(.34*up+.10*(1-up))*(np.float32([1.,.97,.86]) if n not in DARK else .6)); p=soft(rim,2.4); o=o*(1-p*.75)+o*np.float32([.885,.90,1.0])*p*.75; new[y0:y1,x0:x1,:3]=np.clip(o+.5,0,255).astype(np.uint8); T.append((c,new[y0:y1,x0:x1,:3].copy()))
    ch=np.abs(new.astype(int)-im.astype(int)).max(-1)>0; out=B+'assets/eyeskin/'+os.path.basename(f[0]); cv2.imwrite(out,new); print(n,os.path.basename(f[0]),im.shape,'changed %.3f %%'%(100*ch.mean()),flush=True)
    S=lambda a:cv2.resize(np.ascontiguousarray(np.rot90(a,1)),(250,190),interpolation=cv2.INTER_AREA); show.append(np.hstack([S(T[0][0]),S(T[0][1]),S(T[1][0]),S(T[1][1])]))
show+= [np.zeros_like(show[0])]*(len(show)%2); m=len(show)//2; cv2.imwrite(B+'out/hd/lidnew.jpg',np.hstack([np.vstack(show[:m]),np.vstack(show[m:])]),[1,90])
