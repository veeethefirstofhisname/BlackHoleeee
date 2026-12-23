"""map of the face in the layout all skin pictures share: red = where blood shows (cheeks, nose, ears, chin), green = where a beard grows, blue = the thin skin round the eyes; second picture: where skin shines"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import cast; from cast import *
import cv2
def fields(U,N,mk):
    x,y,z=U.T; ax=np.abs(x); ss=lambda a,b,q:(lambda t:t*t*(3-2*t))(np.clip((q-a)/(b-a),0,1)); G=lambda c,s:np.exp(-(((ax-c[0])/s[0])**2+((y-c[1])/s[1])**2+((z-c[2])/s[2])**2)); mz,cz,nz=mk['lip'],mk['chin'],mk['nose']
    t=np.clip((y+.004)/.066,0,1)**1.35; top=(mz+.007)*(1-t)+(-.010)*t; jaw=cz+(mz-.014-cz)*np.clip((y+.010)/.078,0,1); low=jaw-.026
    f=ss(-.009,.009,top-z)*ss(-.014,.012,z-low)*ss(.088,.044,y); out=((x/.0265)**2+((z-mz+.0015)/.0118)**2); f*=ss(.92,1.4,out); f*=1-.45*np.exp(-((ax-.017)/.006)**2-((z-(mz-.016))/.006)**2)
    mu=ss(.036,.027,ax)*ss(mz+.0025,mz+.0065,z)*ss(nz+.0030,nz-.0015,z)*(y<.01)*(1-.4*np.exp(-(x/.0022)**2)); beard=np.maximum(f,mu)*(z>cz-.075)*(ax<.095)
    ear=(ax>.062)*(y>.052)*(y<.135)*ss(-.055,-.040,z)*ss(.040,.026,z)*ss(.0745,.081,ax)
    flush=np.maximum.reduce([.95*G((.046,.012,nz+.013),(.021,.032,.0155)),1.*G((0.,-.030,nz+.012),(.0155,.026,.0125)),.9*ear,.45*G((0.,.0,cz+.012),(.014,.022,.011)),.30*G((0.,-.006,.030),(.030,.03,.012))])
    eye=np.maximum(G((.031,.002,-.013),(.017,.020,.0062)),.8*G((.013,.0,-.004),(.006,.016,.010)))
    oil=np.maximum.reduce([.9*G((0.,-.008,.046),(.044,.036,.024)),1.*G((0.,-.018,nz+.010),(.010,.022,.022)),.55*G((.040,.004,-.022),(.015,.022,.009)),.5*G((0.,.0,cz+.010),(.012,.02,.010))]); return np.stack([flush,beard,eye,oil],1)
def grab(L):
    full,R,m,mk=L['full'],L['RH'],L['mm'][0],L['mk']; me=full.data; me.calc_loop_triangles(); n=len(me.loop_triangles); T=np.empty(n*3,np.int32); me.loop_triangles.foreach_get('vertices',T); T=T.reshape(-1,3); Lp=np.empty(n*3,np.int32); me.loop_triangles.foreach_get('loops',Lp); uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].uv.foreach_get('vector',uv); UV=uv.reshape(-1,2)[Lp].reshape(-1,3,2)
    U=(cov(full)-m)@R; nn=np.empty(len(me.vertices)*3); me.vertices.foreach_get('normal',nn); F=fields(U,nn.reshape(-1,3)@R,mk); S=2048; print('ZONES marks',{k:round(v,4) for k,v in mk.items()},'ears at',U[(np.abs(U[:,0])>.066)&(np.abs(U[:,2])<.03)&(U[:,1]<.14)].mean(0).round(3),'largest',F.max(0).round(2))
    im=np.zeros((S,S,4),np.float32); hd=np.nonzero((U[T].mean(1)[:,2]>mk['chin']-.10)&(np.abs(U[T].mean(1)[:,0])<.12))[0]; P=np.stack([UV[...,0]*S,(1-UV[...,1])*S],-1)
    for i in hd:
        p=np.round(P[i]*16).astype(np.int32)[None]; c=F[T[i]].mean(0); cv2.fillPoly(im,p,tuple(float(q) for q in c),lineType=cv2.LINE_8,shift=4)
    has=np.zeros((S,S),np.uint8); [cv2.fillPoly(has,np.round(P[i]*16).astype(np.int32)[None],1,shift=4) for i in hd]; k=np.ones((3,3),np.uint8)
    for _ in range(8): g=cv2.dilate(im,k); im=np.where(has[...,None]>0,im,g); has=cv2.dilate(has,k)
    im=np.clip(cv2.GaussianBlur(im,(0,0),4.),0,1); cv2.imwrite(ROOT+'assets/zones.png',(im[...,[2,1,0]]*255+.5).astype(np.uint8)); cv2.imwrite(ROOT+'assets/zones2.png',(im[...,3]*255+.5).astype(np.uint8)); print('ZONES written',im.max((0,1)).round(2),flush=True); os._exit(0)
cast.HOOK=(grab,lambda L:None)
log=io.StringIO()
with contextlib.redirect_stdout(log): start()
make(args()[0] if args() else 'p09')
