"""darkroom: air between the camera and the mountains, sky, glow, film curve, colour grade, grain. args: scene.exr sky.exr out.jpg [exposure haze [k=v ...]]"""
import sys,numpy as np,cv2,OpenEXR,PyOpenColorIO as ocio
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'
_P={}
def film(X,look='AgX - Medium High Contrast',view='AgX'):
    if (look,view) not in _P:
        cfg=ocio.Config.CreateFromFile(B+'blender-5.2.6-linux-x64/5.2/datafiles/colormanagement/config.ocio'); lt=ocio.DisplayViewTransform(); lt.setSrc('Linear Rec.709'); lt.setDisplay('sRGB'); lt.setView(view); lv=ocio.LegacyViewingPipeline(); lv.setDisplayViewTransform(lt)
        if look: lv.setLooksOverrideEnabled(True); lv.setLooksOverride(look)
        _P[(look,view)]=lv.getProcessor(cfg).getDefaultCPUProcessor()
    Y=X.astype(np.float32).copy(order='C'); _P[(look,view)].applyRGB(Y); return np.clip(Y,0,1)
def rd(p):
    f=OpenEXR.File(p,separate_channels=True); d={}
    for q in f.parts: d.update({k:v.pixels.astype(np.float32) for k,v in q.channels.items()})
    return d
pick=lambda d,s:[k for k in d if k.endswith(s)][0]; lum=lambda X:(X*np.array([.2126,.7152,.0722])).sum(-1,keepdims=True); ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
M1=np.array([[.4122214708,.5363325363,.0514459929],[.2119034982,.6806995451,.1073969566],[.0883024619,.2817188376,.6299787005]]); M2=np.array([[.2104542553,.7936177850,-.0040720468],[1.9779984951,-2.4285922050,.4505937099],[.0259040371,.7827717662,-.8086757660]]); M1i,M2i=np.linalg.inv(M1),np.linalg.inv(M2)
def grade(Y,sat=1.16,leaves=None,vib=.25,warm=.009,green=-5.,leaf=.64,teal=.42,con=.12,shadow=(.0,-.004),lift=0.,gold=.72):
    """on the finished picture, in a space that follows the eye: richer colour (most where it is weak), quieter and slightly golden leaves, clearer water and sky, soft contrast, cool shadows against warm lights"""
    lin=np.where(Y<=.04045,Y/12.92,((Y+.055)/1.055)**2.4); lab=np.cbrt(np.maximum(lin@M1.T,0))@M2.T; L,a,b=lab[...,0],lab[...,1],lab[...,2]; C=np.hypot(a,b); h=np.degrees(np.arctan2(b,a)); near=lambda c,w:np.exp(-((((h-c+180)%360)-180)/w)**2)
    h=h if leaves is None else np.where((h>118)&(h<215),h-(h-118)*gold*leaves,h); g=near(122,30); bl=near(232,40); wt=np.clip(C/.035,0,1); h=h+green*g; k=sat*(1+vib*np.exp(-(C/.075)**2)*wt)*(1+teal*bl*wt); C2=C*k; cap=leaf*(.055+.125*np.clip(L,0,1)); C2=np.where(C2>cap,C2+(cap+(C2-cap)*.30-C2)*g,C2); lim=.27; C2=np.where(C2>lim*.7,lim*.7+(1-np.exp(-(C2-lim*.7)/(lim*.3)))*lim*.3,C2); C2=np.where(C>.16,np.maximum(C2*.35+C*.66,C),C2)
    L2=np.clip(L-con*.16*np.sin(2*np.pi*np.clip(L,0,1))+lift,0,1); t=ss(.35,.85,L); a2=C2*np.cos(np.radians(h))+warm*.35*t+shadow[0]*(1-t); b2=C2*np.sin(np.radians(h))+warm*t+shadow[1]*(1-t)
    o=np.clip(np.maximum(np.stack([L2,a2,b2],-1)@M2i.T,0)**3@M1i.T,0,1); return np.where(o<=.0031308,o*12.92,1.055*o**(1/2.4)-.055)
def glow(H,s):
    """wide soft light: the wide ones on a smaller copy, which nobody can tell apart"""
    q=max(int(s/3.),1); h,w=H.shape[:2]
    return cv2.GaussianBlur(H,(0,0),s) if q<2 else cv2.resize(cv2.GaussianBlur(cv2.resize(H,(w//q,h//q),interpolation=cv2.INTER_AREA),(0,0),s*(w//q)/w),(w,h),interpolation=cv2.INTER_LINEAR)
def compose(S,sky,EV=.7,HZ=1.,wb=(1.055,1.,.93),skysat=1.30,skyk=.86,skytint=(1.,1.,1.),air=(.47,.60,.80),over=(),wsoft=0,lens=0,**kw):
    C=np.stack([S[pick(S,f'Combined.{c}')] for c in 'RGB'],-1); A=np.clip(S[pick(S,'Combined.A')],0,1)[...,None]; M=S[[k for k in S if 'Mist' in k][0]][...,None]
    ix=[k for k in S if 'Object Index' in k or 'IndexOB' in k]
    if ix: wm=(np.round(S[ix[0]])==8)[...,None].astype(np.float32); wm=cv2.GaussianBlur(wm[...,0],(0,0),float(wsoft))[...,None] if wsoft else wm; C=C*(1-wm)+wm*C/np.maximum(A,.25); A=A*(1-wm)+wm       # looking into deep water is not looking at the sky
    if sky is None: sky=np.zeros_like(C)
    l=lum(sky); sky=np.maximum(l+(sky-l)*(1+(skysat-1)*(1-ss(.7,1.6,l))),0)*(skyk+(1-skyk)*ss(.7,1.6,l))*(1+(np.array(skytint)-1)*(1-ss(.9,1.8,l)))
    m=np.clip((M-(1-A))/np.maximum(A,.02),0,1); d=m*60.; d=np.where(A>.03,d,0)                                   # km
    z=[k for k in S if k.endswith('Depth.Z') or k.endswith('Depth.V')]
    if z:                                                                                                     # glass, spray and leaves: the mist pass looks through them, the plain depth does not
        Z=np.minimum(S[z[0]],6e4)/1000.; far_=cv2.dilate(Z,np.ones((5,5),np.uint8)); d=np.where((far_<1.2)[...,None],Z[...,None],d)
    d=cv2.medianBlur(cv2.medianBlur(d[...,0].astype(np.float32),5),5)[...,None]
    T=np.exp(-d*np.array([.0150,.0205,.0330])*HZ)
    if lens and z:                                                                                            # a portrait: behind it all is blurred, and there the plain depth is that of one single ray, so the haze would have frayed borders. Farther than `lens` metres it is the mean of its neighbourhood, without the sharp person in front and without the sky
        k_=np.array([.0150,.0205,.0330])*HZ; mean=lambda t,w,r:np.stack([cv2.GaussianBlur((t[...,i]*w).astype(np.float32),(0,0),r)/np.maximum(cv2.GaussianBlur(w,(0,0),r),1e-4) for i in range(3)],-1); a_=A[...,0]>.004
        solid=(Z<55)&a_; back=solid&(Z*1000>lens); T=np.exp(-Z[...,None]*k_); T=np.where(back[...,None],mean(T,back.astype(np.float32),float(wsoft or 14)*.6),T); T=np.where((~solid&a_)[...,None],mean(T,solid.astype(np.float32),2.5),T)          # half hair, half sky: the hair keeps the air of its neighbours
        n_=(solid&~back).astype(np.uint8); e_=np.ones((5,5),np.uint8); rim=(cv2.dilate(n_,e_)>0)&(cv2.erode(n_,e_)==0); T=np.where(rim[...,None],np.stack([cv2.GaussianBlur(T[...,i].astype(np.float32),(0,0),1.3) for i in range(3)],-1),T)          # along the outline of the sharp person a point is partly near, partly far
    X=C*T+A*np.array(air)*.80*(1-T)+(1-A)*sky
    for sl,t,c,z in over: t=t[...,None]; u=np.exp(-z[...,None]/1000*np.array([.0150,.0205,.0330])*HZ); X[sl]=X[sl]*t+c*u+(1-t)*np.array(air)*.80*(1-u)          # what moves in front of the far land: the land keeps its own haze, also where a blurred edge or a pane lets it through
    h,w=X.shape[:2]; X=X.astype(np.float32); hot=np.clip(X-1.1,0,12); X=X+sum(glow(hot,w*s)*k for s,k in((.0016,.10),(.006,.045),(.022,.022)))
    yy,xx=np.mgrid[0:h,0:w]; r2=((xx/w-.5)**2+((yy/h-.5)*h/w)**2)/(.25+.25*(h/w)**2); return X*(1-.20*r2[...,None]**1.5)*np.array(wb)*2**EV,d
def clarity(Y,k,fill=0.,hold=0.):
    """more contrast inside surfaces (stone, needles, rock) and none across outlines, with deep shade opened up and bright snow held back: guided filter on the logarithm of brightness, done on a smaller copy"""
    h,w=Y.shape[:2]; l0=np.log(lum(Y)[...,0]+.03).astype(np.float32); q=max(int(w/1280),1); l=cv2.resize(l0,(w//q,h//q),interpolation=cv2.INTER_AREA) if q>1 else l0
    def smooth(r,e): f=lambda z:cv2.blur(z,(2*r+1,2*r+1),borderType=cv2.BORDER_REFLECT); m=f(l); v=f(l*l)-m*m; a=v/(v+e); A,B_=f(a),f(m-a*m); A,B_=(cv2.resize(z,(w,h),interpolation=cv2.INTER_LINEAR) for z in(A,B_)) if q>1 else (A,B_); return A*l0+B_
    g=0
    if k: g=g+k*np.clip(l0-smooth(11,.06),-.7,.7)*(1-.55*ss(-.45,-.02,l0))
    if fill or hold: b=smooth(26,.25); g=g+fill*(1-ss(-3.1,-1.35,b))-hold*ss(-.55,-.02,b)
    return np.clip(Y*np.exp(g)[...,None],0,1)
def develop(X,look='AgX - Medium High Contrast',view='AgX',sharp=.35,grain=.012,seed=1,graded=True,leaves=None,clar=0.,fill=0.,hold=0.,soft=None,**kw):
    h,w=X.shape[:2]; Y=film(X,look,view)
    if graded: Y=grade(Y,leaves=leaves,**kw)
    if clar or fill or hold: Y=clarity(Y,clar,fill,hold)
    L=cv2.GaussianBlur(Y.astype(np.float32),(0,0),max(w/1900.,.6)); Y=np.clip(Y+(Y-L)*(sharp if soft is None else sharp*(1-soft[...,None])),0,1); n=cv2.GaussianBlur(np.random.default_rng(seed).normal(0,1,(h,w)).astype(np.float32),(0,0),.65)[...,None]; q=Y.mean(-1,keepdims=True); return np.clip(Y+n*grain*(.35+1.3*q*(1-q)*2),0,1)
def num(v):
    try: return eval(v,{})
    except Exception: return v
GK=('sat','vib','warm','green','leaf','teal','con','shadow','lift','gold'); DK=('look','view','sharp','grain','graded','clar','fill','hold')
if __name__=='__main__':
    a=sys.argv[1:]; kv={k:num(v) for k,v in (x.split('=',1) for x in a if '=' in x)}; a=[x for x in a if '=' not in x]; EV=float(a[3]) if len(a)>3 else .7; HZ=float(a[4]) if len(a)>4 else 1.
    S=rd(a[0]); sky=None
    if a[1]!='-': K=rd(a[1]); sky=np.stack([K[pick(K,f'Combined.{c}')] for c in 'RGB'],-1)
    if 'w' in kv:                                                                                               # smaller, for look tests
        w=int(kv.pop('w')); h0,w0=next(iter(S.values())).shape; q=(w,round(h0*w/w0)); S={k:cv2.resize(v,q,interpolation=cv2.INTER_NEAREST if 'Index' in k or 'Depth' in k else cv2.INTER_AREA) for k,v in S.items()}; sky=None if sky is None else cv2.resize(sky,q,interpolation=cv2.INTER_AREA)
    X,d=compose(S,sky,EV,HZ,**{k:v for k,v in kv.items() if k not in GK+DK}); ix_=[k for k in S if 'Object Index' in k or 'IndexOB' in k]; lv_=cv2.GaussianBlur((np.round(S[ix_[0]])==9).astype(np.float32),(0,0),max(.8,float(kv.get('wsoft',0) or 0)*.6)) if ix_ else None; Y=develop(X,leaves=lv_,**{k:v for k,v in kv.items() if k in GK+DK}); cv2.imwrite(a[2],(Y[...,::-1]*255+.5).astype(np.uint8),[cv2.IMWRITE_JPEG_QUALITY,95]); print('developed',a[2],X.shape,'median distance',round(float(np.median(d)),2),'km')
