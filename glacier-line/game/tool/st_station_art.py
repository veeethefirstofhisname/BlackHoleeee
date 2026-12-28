"""the pictures of the station, drawn line by line from the real data of the railway: nine sheets of the tunnel plan, the lending list, timetables, posters, the board of the signal box
venv/bin/python st_station_art.py [names]   writes assets/tx/st_station_*.png (st_station.py calls it when a picture is missing or older than this script)"""
import sys,os,math; sys.dont_write_bytecode=True; H=os.path.dirname(os.path.abspath(__file__))+'/'; B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; sys.path[:0]=[H,B+'py']; import numpy as np,cv2
OUT=B+'assets/tx/st_station_'; INK=(34,30,28); RED=(38,40,172); BLUE=(150,92,44); PENCIL=(110,104,100)                              # colours as blue, green, red
import lines; RX,RP=lines.read('rail'); rail=lambda m:np.stack([np.interp(m,RX,RP[:,i]) for i in range(3)],-1)
_b=np.load(B+'game/valley/base2.npz'); DEM,DX0,DY0=_b['a'],float(_b['x0']),float(_b['y0'])
def land(x,y): u,v=(np.asarray(x,float)-DX0)/2-.5,(np.asarray(y,float)-DY0)/2-.5; i,j=np.floor(v).astype(int),np.floor(u).astype(int); s,t=u-j,v-i; return (DEM[i,j]*(1-s)+DEM[i,j+1]*s)*(1-t)+(DEM[i+1,j]*(1-s)+DEM[i+1,j+1]*s)*t
g=np.random.default_rng(1942)
def cloud(h,w,cell,seed,octaves=4):
    r=np.random.default_rng(seed); a=np.zeros((h,w),np.float32); k=1.
    for o in range(octaves): n=max(int(max(h,w)/cell),2)+3; c=cv2.resize(r.normal(0,1,(n,n)).astype(np.float32),(max(h,w),)*2,interpolation=cv2.INTER_CUBIC)[:h,:w]; a+=c*k; k*=.5; cell/=2.
    return a/1.4
def arc(cx,cy,rx,ry,a,b,n=0): n=n or max(int(abs(b-a)/12),4); t=np.radians(np.linspace(a,b,n+1)); return [(cx+rx*math.cos(q),cy+ry*math.sin(q)) for q in t]
def _glyphs():
    """letters as a draughtsman draws them with one pen: strokes in units of a tenth of a capital, and the width"""
    o=lambda x,r=2.75:arc(x,3.3,r,3.3,90,450,24); G={'A':([[(0,0),(3.5,10),(7,0)],[(1.2,3.4),(5.8,3.4)]],7),'B':([[(0,0),(0,10),(3.6,10)]+arc(3.6,7.6,2.4,2.4,90,-90)+[(0,5.2)],[(0,5.2),(3.8,5.2)]+arc(3.8,2.6,2.7,2.6,90,-90)+[(0,0)]],6.5),'C':([arc(3.7,5,3.7,5,48,312,24)],6.4),'D':([[(0,0),(0,10),(2.4,10)]+arc(2.4,5,4.3,5,90,-90,20)+[(0,0)]],6.7),'E':([[(5.4,10),(0,10),(0,0),(5.4,0)],[(0,5.2),(4.5,5.2)]],5.4),'F':([[(5.4,10),(0,10),(0,0)],[(0,5.2),(4.5,5.2)]],5.2),'G':([arc(3.8,5,3.8,5,48,322,24)+[(7,4.6),(4.4,4.6)]],7),'H':([[(0,0),(0,10)],[(6.4,0),(6.4,10)],[(0,5.2),(6.4,5.2)]],6.4),'I':([[(0,0),(0,10)]],.2),'J':([[(4,10),(4,2.4)]+arc(2,2.4,2,2.4,0,-170)],4),'K':([[(0,0),(0,10)],[(6,10),(0,3.6)],[(2.2,5.9),(6.2,0)]],6.2),'L':([[(0,10),(0,0),(5.2,0)]],5.2),'M':([[(0,0),(0,10),(4,3),(8,10),(8,0)]],8),'N':([[(0,0),(0,10),(6.4,0),(6.4,10)]],6.4),'O':([arc(3.8,5,3.8,5,90,450,32)],7.6),'P':([[(0,0),(0,10),(3.4,10)]+arc(3.4,7.2,2.8,2.8,90,-90)+[(0,4.4)]],6.2),'Q':([arc(3.8,5,3.8,5,90,450,32),[(4.6,2.4),(7.4,-.4)]],7.6),'R':([[(0,0),(0,10),(3.4,10)]+arc(3.4,7.2,2.8,2.8,90,-90)+[(0,4.4)],[(3.2,4.4),(6.4,0)]],6.4),'S':([arc(3.1,7.5,2.9,2.5,35,270,18)+arc(3.1,2.5,3.1,2.5,90,-145,18)],6.2),'T':([[(0,10),(6.4,10)],[(3.2,10),(3.2,0)]],6.4),'U':([[(0,10),(0,3.2)]+arc(3.2,3.2,3.2,3.2,180,360)+[(6.4,10)]],6.4),'V':([[(0,10),(3.4,0),(6.8,10)]],6.8),'W':([[(0,10),(2.4,0),(5,8),(7.6,0),(10,10)]],10),'X':([[(0,0),(6.2,10)],[(0,10),(6.2,0)]],6.2),'Y':([[(0,10),(3.2,4.8),(6.4,10)],[(3.2,4.8),(3.2,0)]],6.4),'Z':([[(0,10),(6,10),(0,0),(6,0)]],6),
    'a':([o(2.7),[(5.4,6.6),(5.4,0)]],5.4),'b':([[(0,10),(0,0)],o(2.8)],5.6),'c':([arc(2.8,3.3,2.8,3.3,48,312,16)],4.8),'d':([o(2.7),[(5.5,10),(5.5,0)]],5.5),'e':([[(.05,3.5),(5.45,3.5)]+arc(2.75,3.3,2.75,3.3,6,318,20)],5.4),'f':([arc(3.4,8,1.8,2,75,180)+[(1.6,0)],[(0,6.4),(3.4,6.4)]],3.4),'g':([o(2.7),[(5.4,6.6),(5.4,-.8)]+arc(2.8,-.8,2.6,2.2,0,-150)],5.4),'h':([[(0,10),(0,0)],[(0,4)]+arc(2.5,4,2.5,2.6,180,0)+[(5,0)]],5),'i':([[(0,6.6),(0,0)],[(0,9.1),(0,9.3)]],.2),'j':([[(1.6,6.6),(1.6,-1)]+arc(0,-1,1.6,1.9,0,-100),[(1.6,9.1),(1.6,9.3)]],1.8),'k':([[(0,10),(0,0)],[(4.6,6.6),(0,2.4)],[(1.8,4),(4.9,0)]],4.9),'l':([[(0,10),(0,0)]],.2),'m':([[(0,6.6),(0,0)],[(0,4.4)]+arc(2.1,4.4,2.1,2.2,180,0)+[(4.2,0)],[(4.2,4.4)]+arc(6.3,4.4,2.1,2.2,180,0)+[(8.4,0)]],8.4),'n':([[(0,6.6),(0,0)],[(0,4.1)]+arc(2.5,4.1,2.5,2.5,180,0)+[(5,0)]],5),'o':([o(2.8)],5.6),'p':([[(0,6.6),(0,-3)],o(2.8)],5.6),'q':([o(2.7),[(5.5,6.6),(5.5,-3)]],5.5),'r':([[(0,6.6),(0,0)],[(0,3.9)]+arc(2.4,3.9,2.4,2.7,180,65)],3.2),'s':([arc(2.3,4.95,2.1,1.65,35,270,12)+arc(2.3,1.65,2.3,1.65,90,-145,12)],4.6),'t':([[(1.5,9),(1.5,1.6)]+arc(3.1,1.6,1.6,1.6,180,285),[(0,6.4),(3.6,6.4)]],3.6),'u':([[(0,6.6),(0,2.5)]+arc(2.5,2.5,2.5,2.5,180,360),[(5,6.6),(5,0)]],5),'v':([[(0,6.6),(2.6,0),(5.2,6.6)]],5.2),'w':([[(0,6.6),(1.9,0),(3.9,5.6),(5.9,0),(7.8,6.6)]],7.8),'x':([[(0,0),(4.8,6.6)],[(0,6.6),(4.8,0)]],4.8),'y':([[(0,6.6),(2.7,0)],[(5.2,6.6),(1.6,-3)]],5.2),'z':([[(0,6.6),(4.6,6.6),(0,0),(4.6,0)]],4.6),
    '0':([arc(3,5,3,5,90,450,32)],6),'1':([[(0,7.4),(2.4,10),(2.4,0)]],3.),'2':([arc(2.95,7.15,2.75,2.85,165,-32,16)+[(0,0),(6,0)]],6),'3':([arc(2.8,7.55,2.5,2.45,150,-90,16)+arc(2.8,2.6,3.,2.6,88,-150,18)],5.8),'4':([[(4.2,0),(4.2,10),(0,3),(6,3)]],6),'5':([[(5.4,10),(1,10),(.55,5.5)]+arc(2.75,3.2,3.05,3.2,130,-148,18)],5.9),'6':([[(4.9,10),(2.4,7.5),(.5,4.6)]+arc(3,3,2.95,3,155,515,28)],6),'7':([[(0,10),(6,10),(2,0)]],6),'8':([arc(3,7.55,2.4,2.45,270,630,24),arc(3,2.6,3,2.6,90,450,28)],6),'9':([[(1.1,0),(3.6,2.5),(5.5,5.4)]+arc(3,7,2.95,3,-25,335,28)],6),
    '.':([[(.1,0),(.1,.9)]],.6),',':([[(.3,.2),(-.3,-1.7)]],.5),':':([[(0,.6),(0,1.3)],[(0,5.2),(0,5.9)]],.3),'-':([[(0,4.2),(3.6,4.2)]],3.6),'/':([[(0,-1),(4.4,10.6)]],4.4),'!':([[(0,10),(0,3)],[(0,0),(0,.2)]],.3),'?':([arc(2.3,7.6,2.3,2.4,170,-60,14)+[(2.3,3.2)],[(2.3,0),(2.3,.2)]],4.6),"'":([[(0,10),(0,7.8)]],.3),'(':([arc(3,4.4,3,6.4,130,230)],1.6),')':([arc(-1.4,4.4,3,6.4,50,-50)],1.6),'+':([[(0,4.2),(4.6,4.2)],[(2.3,1.9),(2.3,6.5)]],4.6),' ':([],3.0)}
    return G
GLYPH=_glyphs()
def lettering(t,px,face='pen',thick=0.,seed=0):
    """a line of text as a mask. px = height of a capital; gives the mask, the place of the baseline, where the text begins and how long it is"""
    if face in('sans','bold'):
        from PIL import Image,ImageDraw,ImageFont; F='/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf'%('Bold' if face=='bold' else 'Regular'); f=ImageFont.truetype(F,max(int(round(px/.729)),4)); w=int(f.getlength(t)); p=int(px)+6; im=Image.new('L',(w+2*p,int(px*1.6)+2*p),0); ImageDraw.Draw(im).text((p,p+int(px*1.2)),t,font=f,fill=255,anchor='ls'); return np.array(im),p+int(px*1.2),p,w
    k=px/10.; r=np.random.default_rng(seed+len(t)*13+sum(map(ord,t))); L=[]; x=0.; gap=2.3 if face=='pen' else 1.25
    for c in t:
        S,w=GLYPH.get(c,GLYPH['?']); dx,dy,an,sc=(0,0,0,1) if face=='pen' else (r.normal(0,.12),r.normal(0,.28),r.normal(0,.035),r.uniform(.92,1.07))
        for q in S:
            q=np.array(q,float)
            if face=='hand':
                n=len(q); d=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]; u=np.linspace(0,d[-1],max(int(d[-1]/.7),2)); q=np.stack([np.interp(u,d,q[:,0]),np.interp(u,d,q[:,1])],1); q=np.array([np.convolve(np.pad(q[:,i],2,'edge'),[.1,.2,.4,.2,.1],'valid') for i in(0,1)]).T; low=q[:,1]*np.where((q[:,1]>0)&(q[:,1]<6.7),.86,1.); q=np.stack([q[:,0]*.84,low],1)*sc; q+=np.stack([np.interp(u,np.linspace(0,max(u[-1],.1),4),r.normal(0,.20,4)) for _ in(0,1)],1); q=np.stack([q[:,0]*math.cos(an)-q[:,1]*math.sin(an)+q[:,1]*.30+dx,q[:,0]*math.sin(an)+q[:,1]*math.cos(an)+dy],1)
            L.append(q*k+[x*k,0])
        x+=(w*(.84 if face=='hand' else 1.)+gap*(1. if face=='pen' else r.uniform(.8,1.3))) if c!=' ' else 5.4 if face=='pen' else 4.2
    W=max((x-gap)*k,1); p=int(px*.5)+8; M=np.zeros((int(px*1.7)+2*p,int(W+px*.4)+2*p),np.uint8); b=p+int(px*1.2); tk=max(int(round(thick)),1); cv2.polylines(M,[np.round((q*[1,-1]+[p,b])*16).astype(np.int32) for q in L],False,255,tk,cv2.LINE_AA,4); return M,b,p,W
class Sheet:
    """a sheet of drawing paper, in millimetres from the upper left corner, drawn twice as fine as it is stored"""
    def __init__(s,w=841.,h=594.,px=2048,seed=1,paper=(196,222,232),old=1.):
        s.w,s.h,s.k=w,h,2*px/max(w,h); s.W,s.H=int(round(w*s.k)),int(round(h*s.k)); a=cloud(s.H//4+1,s.W//4+1,90,seed); b=cloud(s.H//4+1,s.W//4+1,14,seed+1); c=1+.018*a*old+.010*b; c=cv2.resize(c,(s.W,s.H)); d=np.minimum(np.minimum(np.arange(s.W),np.arange(s.W)[::-1])[None],np.minimum(np.arange(s.H),np.arange(s.H)[::-1])[:,None])/s.k; e=np.exp(-d/9.)*.10*old+np.exp(-d/60.)*.05*old
        im=np.array(paper,np.float32)[None,None]*c[...,None]; im*=1-e[...,None]*np.array([1.5,1.,.7],np.float32); s.im=im.clip(0,255); s.blank=s.im.astype(np.uint8); s.seed=seed; s.m=np.zeros((s.H,s.W),np.uint8)
    def P(s,p): return np.round(np.asarray(p,float).reshape(-1,2)*s.k*16).astype(np.int32)
    def lay(s,mask,col,amt=1.,mul=False):
        a=(mask.astype(np.float32)/255*amt)[...,None]; c=np.array(col,np.float32); s.im=s.im*(1-a)+(s.im*c/255 if mul else c)*a
    def pen(s,col,fun,amt=.93):
        s.m[:]=0; fun(s.m); ys=np.flatnonzero(s.m.any(1));
        if not len(ys): return
        xs=np.flatnonzero(s.m.any(0)); y0,y1,x0,x1=ys[0],ys[-1]+1,xs[0],xs[-1]+1; q=s.im[y0:y1,x0:x1]; a=(s.m[y0:y1,x0:x1].astype(np.float32)/255*amt)[...,None]; s.im[y0:y1,x0:x1]=q*(1-a)+np.array(col,np.float32)*a
    def th(s,w): return max(int(round(w*s.k)),1)
    def line(s,P,w=.35,col=INK,dash=None,close=False,amt=.93):
        P=np.asarray(P,float).reshape(-1,2)
        if close: P=np.vstack([P,P[:1]])
        if dash is None: s.pen(col,lambda m:cv2.polylines(m,[s.P(P)],False,255,s.th(w),cv2.LINE_AA,4),amt); return
        d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; L=[]; t=0.; i=0; at=lambda u:np.stack([np.interp(u,d,P[:,0]),np.interp(u,d,P[:,1])],-1)
        while t<d[-1]:
            q=dash[i%len(dash)]
            if i%2==0: u=np.r_[t,d[(d>t)&(d<min(t+q,d[-1]))],min(t+q,d[-1])]; L.append(s.P(at(u)))
            t+=q; i+=1
        s.pen(col,lambda m:cv2.polylines(m,L,False,255,s.th(w),cv2.LINE_AA,4),amt)
    def lines(s,Ls,w=.25,col=INK,amt=.93): s.pen(col,lambda m:cv2.polylines(m,[s.P(p) for p in Ls],False,255,s.th(w),cv2.LINE_AA,4),amt)
    def wash(s,P,col,amt=.55,holes=(),edge=.30,seed=0):
        """watercolour: a little uneven, darker where the brush stopped"""
        m=np.zeros((s.H,s.W),np.uint8); cv2.fillPoly(m,[s.P(P)],255,cv2.LINE_AA,4); [cv2.fillPoly(m,[s.P(h)],0,cv2.LINE_AA,4) for h in holes]; ys=np.flatnonzero(m.any(1))
        if not len(ys): return
        xs=np.flatnonzero(m.any(0)); q=(slice(ys[0],ys[-1]+1),slice(xs[0],xs[-1]+1)); m=m[q]; c=cloud(m.shape[0],m.shape[1],160,seed+s.seed*7+3)*.16+1; b=cv2.blur(m,(2*s.th(.9)+1,)*2).astype(np.float32)/255; a=m.astype(np.float32)/255*amt*np.clip(c+edge*(1-b)*2,0,1.5); s.im[q]=s.im[q]*(1-a[...,None])+s.im[q]*np.array(col,np.float32)/255*a[...,None]
    def ink(s,P,col=INK,amt=.93): s.pen(col,lambda m:cv2.fillPoly(m,[s.P(P)],255,cv2.LINE_AA,4),amt)
    def dot(s,p,r,col=INK,amt=.93,w=None): c=s.P(p)[0]; s.pen(col,lambda m:cv2.circle(m,tuple(int(v) for v in c),int(r*s.k*16),255,-1 if w is None else s.th(w),cv2.LINE_AA,4),amt)
    def text(s,p,t,h=4.,col=INK,at='l',turn=0.,face='pen',w=None,amt=.93,wide=1.,seed=0):
        """lettering; h = height of a capital in millimetres, at: l c r, face: pen hand sans bold"""
        M,ay,x0_,tw=lettering(t,h*s.k,face,(w or h*.105)*s.k,seed); ax=x0_+dict(l=0,c=tw/2,r=tw)[at]; a=math.radians(turn); c_,s_=math.cos(a),math.sin(a); x,y=np.asarray(p,float)*s.k; A=np.array([[c_*wide,s_,x-(c_*wide*ax+s_*ay)],[-s_*wide,c_,y-(-s_*wide*ax+c_*ay)]],np.float32)
        q=np.array([[0,0],[M.shape[1],0],[0,M.shape[0]],[M.shape[1],M.shape[0]]],float); q=q@A[:,:2].T+A[:,2]; x0,y0=np.maximum(np.floor(q.min(0)).astype(int),0); x1,y1=np.minimum(np.ceil(q.max(0)).astype(int),[s.W,s.H])
        if x1<=x0 or y1<=y0: return tw/s.k*wide
        A[:,2]-=[x0,y0]; m=cv2.warpAffine(M,A,(int(x1-x0),int(y1-y0)),flags=cv2.INTER_LINEAR); a=(m.astype(np.float32)/255*amt)[...,None]; r=s.im[y0:y1,x0:x1]; s.im[y0:y1,x0:x1]=r*(1-a)+np.array(col,np.float32)*a; return tw/s.k*wide
    def clean(s,x0,y0,x1,y1,outside=False):
        """blank paper again, inside or outside of a frame"""
        i0,i1,j0,j1=(int(round(v*s.k)) for v in(y0,y1,x0,x1))
        if not outside: s.im[i0:i1,j0:j1]=s.blank[i0:i1,j0:j1]; return
        for q in((slice(0,i0),slice(None)),(slice(i1,None),slice(None)),(slice(None),slice(0,j0)),(slice(None),slice(j1,None))): s.im[q]=s.blank[q]
    def dim(s,a,b,t,off=6.,h=3.4,col=INK,w=.18):
        """a measure with arrows"""
        a,b=np.asarray(a,float),np.asarray(b,float); d=b-a; L=np.linalg.norm(d); d/=L; n=np.array([d[1],-d[0]]); p,q=a+n*off,b+n*off; s.lines([[a+n*off*.15,p+n*1.6],[b+n*off*.15,q+n*1.6],[p,q]],w,col); [s.ink([e,e+v*2.6+n*.55,e+v*2.6-n*.55],col) for e,v in((p,d),(q,-d))]; an=-math.degrees(math.atan2(d[1],d[0])); an=an+180 if an>95 or an<-85 else an; m=(p+q)/2; up=np.array([-math.sin(math.radians(an)),-math.cos(math.radians(an))]); s.text(m+up*1.2,t,h,col,'c',an)
    def hatch(s,P,step=3.,ang=45.,w=.15,col=INK,holes=(),amt=.75):
        m=np.zeros((s.H,s.W),np.uint8); cv2.fillPoly(m,[s.P(P)],255,cv2.LINE_8,4); [cv2.fillPoly(m,[s.P(h)],0,cv2.LINE_8,4) for h in holes]; P=np.asarray(P,float); c=P.mean(0); R=np.linalg.norm(P-c,axis=1).max(); a=math.radians(ang); d=np.array([math.cos(a),-math.sin(a)]); n=np.array([d[1],-d[0]]); Ls=[s.P([c+n*k-d*R,c+n*k+d*R]) for k in np.arange(-R,R,step)]; l=np.zeros_like(m); cv2.polylines(l,Ls,False,255,s.th(w),cv2.LINE_AA,4); s.lay(cv2.min(l,m),col,amt)
    def fold(s,nx=4,ny=2):
        """the sheet has been folded for years"""
        y,x=np.arange(s.H)/s.k,np.arange(s.W)/s.k; r=np.random.default_rng(s.seed+5)
        for i in range(1,nx): c=s.w*i/nx+r.normal(0,1.5); d=x-c; q=(-.085*np.exp(-(d/.45)**2)+.05*np.exp(-((d-.9)/.7)**2)-.018*np.exp(-np.abs(d)/9.)); s.im*=(1+q[None,:]*(1+.35*cloud(s.H//8+1,1,30,i+s.seed).repeat(8,0)[:s.H]))[...,None].astype(np.float32)
        for i in range(1,ny): c=s.h*i/ny+r.normal(0,1.5); d=y-c; q=(-.085*np.exp(-(d/.45)**2)+.05*np.exp(-((d-.9)/.7)**2)-.018*np.exp(-np.abs(d)/9.)); s.im*=(1+q[:,None])[...,None].astype(np.float32)
    def stain(s,n=3):
        r=np.random.default_rng(s.seed+9)
        for i in range(n):
            c=r.uniform([40,40],[s.w-40,s.h-40]); R=r.uniform(8,30); x0,y0=np.maximum((c-R*1.4)*s.k,0).astype(int); x1,y1=(np.minimum(c+R*1.4,[s.w,s.h])*s.k).astype(int); Y,X=np.mgrid[y0:y1,x0:x1]/s.k; t=np.arctan2(Y-c[1],X-c[0]); f=r.uniform(0,6.28,6); d=np.hypot(X-c[0],Y-c[1])/(R*(1+sum(.020/(k+1)*3*np.sin((k+2)*t+f[k]) for k in range(6)))); q=(.050*np.exp(-((d-1)/.03)**2)+.022*np.exp(-np.clip(1-d,0,1)/.12))*(d<1.12)*(.55+.45*np.sin(t+f[0])); s.im[y0:y1,x0:x1]*=(1-np.clip(q,0,1)[...,None]*np.array([1.8,1.1,.6]))
    def border(s,m=12.): s.clean(m,m,s.w-m,s.h-m,True); s.line([[m,m],[s.w-m,m],[s.w-m,s.h-m],[m,s.h-m]],.7,close=True); q=m-4; s.line([[q,q],[s.w-q,q],[s.w-q,s.h-q],[q,s.h-q]],.18,close=True); [s.lines([[[s.w/2+d*(s.w/2-m),s.h/2],[s.w/2+d*(s.w/2-q+2),s.h/2]] for d in(-1,1)]+[[[s.w/2,s.h/2+d*(s.h/2-m)],[s.w/2,s.h/2+d*(s.h/2-q+2)]] for d in(-1,1)],.5)]
    def title(s,n,what,scale,extra='',year='1942'):
        x,y,w,h=s.w-12-205,s.h-12-82,205,82; s.clean(x,y,x+w,y+h); s.line([[x,y],[x+w,y],[x+w,y+h],[x,y+h]],.7,close=True); s.lines([[[x,y+24],[x+w,y+24]],[[x,y+46],[x+w,y+46]],[[x,y+64],[x+w,y+64]],[[x+150,y+46],[x+150,y+h]],[[x+75,y+46],[x+75,y+h]]],.25)
        s.text((x+6,y+16.5),'GLACIER LINE',9.,w=1.15); s.text((x+w-6,y+16.5),'TUNNEL I',7.,at='r',w=.8); s.text((x+6,y+38),what,5.6,w=.62)
        for i,(a,b) in enumerate((('Scale',scale),('Drawn',year),('Checked',year))): s.text((x+4+75*i,y+51.5),a,2.7); s.text((x+8+75*i,y+61),b,5.) if i<2 else s.text((x+8+75*i,y+61),b,5.)
        s.text((x+4,y+69.5),'Lake Station, copy 2',2.7); s.text((x+79,y+69.5),'Metres from the bridge',2.7); s.text((x+79,y+77.5),extra or '-',4.4); s.text((x+154,y+69.5),'Sheet',2.7); s.text((x+178,y+79),'%d'%n,10.,at='c',w=1.3); s.text((x+w-4,y+79),'of 9',4.,at='r')
        for i in(0,1):                                                               # initials nobody can read
            t=np.linspace(0,1,40); c=np.array([x+46+75*i,y+58.5]); r=np.random.default_rng(n*3+i); s.line(np.stack([c[0]+t*21,c[1]+np.sin(t*(17+5*i)+r.uniform(0,3))*(3.2-2*t)*r.uniform(.8,1.1)-1.5*t],1),.28,(70,40,30),amt=.8)
    def save(s,name,mark=()):
        im=s.im.clip(0,255); r=np.random.default_rng(s.seed); im=im+r.normal(0,1.6,im.shape[:2]+(1,)); o=cv2.resize(im.astype(np.float32),(s.W//2,s.H//2),interpolation=cv2.INTER_AREA); cv2.imwrite(OUT+name+'.png',o.clip(0,255).astype(np.uint8)); print(name,o.shape[1],'x',o.shape[0],os.path.getsize(OUT+name+'.png')//1000,'kB',flush=True)
CARMINE,GREY,OCHRE,GREEN,SEPIA,WATER=(150,140,232),(190,196,196),(150,205,238),(160,215,185),(168,196,220),(235,205,160)
PORT=(837,930,1073,1148,1512,1540,1572,1725,1809,2787,3523,3652,3692,4547)              # mouths of the tunnels, metres of the line (measured on the finished railway)
LINED=[(-2,18),(66,90),(130,150),(242,262),(354,370),(422,438),(526,542),(590,610),(690,702),(798,806),(822,838)]; NICHES=[4,72,136,248,360,428,532,596,696,804]; LAMPS=[9+24*i for i in range(35)]; MASTS=np.arange(5,836,24.)
ZONES=[(0,58,'Limestone, firm'),(58,152,'Limestone with marl, broken'),(152,240,'Limestone, firm'),(240,268,'Fault, water'),(268,352,'Limestone, firm and dry'),(352,452,'Marl'),(452,548,'Limestone, firm'),(548,612,'Broken rock, water'),(612,690,'Limestone, firm'),(690,836,'Marl and gravel')]
def smoothed(P,n=9): k=np.hanning(n+2)[1:-1]; k/=k.sum(); return np.stack([np.convolve(np.pad(P[:,i],n//2,'edge'),k,'valid') for i in(0,1)],1)
def north(s,c,ang,r=17.):
    a=math.radians(ang); d=np.array([math.sin(a),-math.cos(a)]); n=np.array([-d[1],d[0]]); c=np.asarray(c,float); s.dot(c,r*.62,w=.25); s.ink([c+d*r,c+n*r*.16,c-d*r*.18]); s.line([c+d*r,c-n*r*.16,c-d*r*.18],.25,close=True); s.line([c-d*r*.18,c-d*r*.75],.25); s.text(c+d*(r+4)+[0,1.8],'N',4.6,at='c')
def scalebar(s,p,scale,step,n,unit='m'):
    x,y=p; w=step/scale*1000
    for i in range(n): q=[[x+i*w,y],[x+(i+1)*w,y],[x+(i+1)*w,y+2.2],[x+i*w,y+2.2]]; (s.ink if i%2==0 else lambda P:s.line(P,.2,close=True))(q); s.text((x+i*w,y-1.8),'%g'%(i*step),3.,at='c')
    s.line([[x,y],[x+n*w,y],[x+n*w,y+2.2],[x,y+2.2]],.2,close=True); s.text((x+n*w,y-1.8),'%g %s'%(n*step,unit),3.,at='c')
def sheet1():
    """map of the whole line"""
    s=Sheet(seed=11); sc=5000.; x0,y1=-1690.,2800.; T=lambda x,y:np.stack([9+(np.asarray(x,float)-x0)/sc*1000,9+(y1-np.asarray(y,float))/sc*1000],-1); X1,Y0=x0+(s.w-18)/1000*sc,y1-(s.h-18)/1000*sc; i0,i1,j0,j1=(int((v-o)/2) for v,o in((Y0,DY0),(y1,DY0),(x0,DX0),(X1,DX0))); D=cv2.GaussianBlur(DEM[i0:i1,j0:j1].astype(np.float32),(0,0),4.); xs=lambda j:DX0+(j0+j+.5)*2; ys=lambda i:DY0+(i0+i+.5)*2
    wet=(D<.35).astype(np.uint8); wet=cv2.morphologyEx(wet,cv2.MORPH_OPEN,np.ones((9,9),np.uint8)); C,_=cv2.findContours(wet,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); big=[c[:,0].astype(float) for c in C if len(c)>400]
    for c in big: P=T(xs(c[:,0]),ys(c[:,1])); s.wash(P,WATER,.85,edge=.5); s.line(smoothed(P,7),.35,BLUE,close=False); [s.line(smoothed(P,7)*0+smoothed(P,7),.01,BLUE)]
    m=np.isin(np.zeros(1),[0]); top=float(D.max())
    for lv in np.arange(20,top,20):
        C,_=cv2.findContours((D>lv).astype(np.uint8),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE); idx=lv%100==0; L=[]
        for c in C:
            c=c[:,0].astype(float)
            if len(c)<70: continue
            e=(c[:,0]<2)|(c[:,1]<2)|(c[:,0]>D.shape[1]-3)|(c[:,1]>D.shape[0]-3); p=smoothed(np.vstack([c,c[:1]]),11); k=np.r_[e,e[:1]]; P=T(xs(p[:,0]),ys(p[:,1])); cut=np.flatnonzero(k); seg=np.split(np.arange(len(P)),cut) if len(cut) else [np.arange(len(P))]; L+=[P[q[1:] if len(cut) else q][::2] for q in seg if len(q)>8]
            if idx and len(P)>900: q=P[len(P)//3]; (30<q[0]<s.w-60 and 30<q[1]<s.h-40) and s.text(q,'%d'%lv,2.9,(60,96,140),'c')
        s.lines(L,.28 if idx else .13,(70,105,150),.85 if idx else .62)
    st=np.load(B+'game/valley/stream.npy'); s.line(T(st[::3,0],st[::3,1]),.5,BLUE)
    for n,w in(('road_east',.3),('road_west',.3),('road_station',.3),('road_gorge',.25),('road_corner',.3),('lane_main',.25)):
        try: _,P=lines.read(n); s.line(T(P[::4,0],P[::4,1]),w,(80,120,150))
        except Exception: pass
    m=np.arange(-1429,4780,4.); P=rail(m); inside=np.zeros(len(m),bool); mouths=[(-1251,-1038),(-953,-569),(-444,-300),(0,837),(930,1073),(1148,1512),(1540,1572),(1725,1809),(2787,3523),(3652,3692),(4547,4900)]
    for a,b in mouths: inside|=(m>a)&(m<b)
    k=np.flatnonzero(np.diff(inside.astype(int)));
    for q in np.split(np.arange(len(m)),k+1):
        Q=T(P[q,0],P[q,1]); (s.line(Q,.9,RED,dash=(3.2,1.8)) if inside[q[0]] else s.line(Q,1.0,INK))
    for a in range(-1000,4500,500): p,q=rail(np.array([a-2.,a+2.])); d=(q-p)[:2]; d/=np.linalg.norm(d); n=np.array([-d[1],d[0]]); c=T(*rail(a)[:2]); e=np.array([n[0],-n[1]]); s.line([c-e*2.4,c+e*2.4],.35); s.text(c+e*4.6+[0,1.3],'%d'%a,3.,at='c')
    b=np.arange(-136,1,4.); s.line(T(*rail(b)[:,:2].T),2.4,INK,amt=.95); c=T(*rail(-70.)[:2]); s.line([c,c+[-32,6]],.25); s.text(c+[-34,8],'Great bridge',4.2,at='r'); s.text(c+[-34,13.4],'metre -136 to 0',3.,at='r')
    c=T(*rail(400.)[:2]); s.line([c,c+[30,-6]],.25); s.text(c+[32,-5],'TUNNEL I',5.4,w=.7); s.text(c+[32,1.],'836 m, sheets 2 to 9',3.4); c=T(*rail(4495.)[:2]); s.dot(c,1.8); s.line([c,c+[-26,-16]],.25); s.text(c+[-28,-15],'Lake Station',5.,at='r',w=.6); s.text(c+[-28,-9.6],'26 m above the lake',3.,at='r')
    if big: s.text((560,60),'THE LAKE',9.,BLUE,'c',w=.9)
    s.border(); north(s,(44,60),0); scalebar(s,(40,s.h-24),sc,100,6); s.title(1,'Map of the line','1 : 5000','-1429 to 4779'); s.fold(); s.stain(3); s.save('sheet_1')
def rough_line(P,amp,cell,seed): r=np.random.default_rng(seed); P=np.asarray(P,float); t=np.gradient(P,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9; n=np.stack([-t[:,1],t[:,0]],1); w=np.convolve(np.pad(r.normal(0,1,len(P)),cell,'wrap'),np.hanning(cell+2)[1:-1]/np.sqrt(cell),'same')[cell:-cell]; return P+n*(w*amp)[:,None]
def sheet2():
    """long section"""
    s=Sheet(seed=12); sc=1250.; m0,z1=-62.,452.; X=lambda m:(np.asarray(m,float)-m0)/sc*1000+38; Z=lambda z:(z1-np.asarray(z,float))/sc*1000+34; m=np.arange(-56,888,2.); R=rail(m); G=land(R[:,0],R[:,1]); G=np.convolve(np.pad(G,2,'edge'),np.ones(5)/5,'valid'); zb=208.
    top=np.stack([X(m),Z(G)],1); s.wash(np.vstack([top,[[X(m[-1]),Z(zb)],[X(m[0]),Z(zb)]]]),SEPIA,.40,edge=.2); s.line(top,.55)
    for (a,b,t),c in zip(ZONES,(None,OCHRE,None,WATER,None,GREEN,None,WATER,None,GREEN)):
        q=(m>=a)&(m<=b); P=np.vstack([np.stack([X(m[q]),Z(G[q])],1),[[X(b),Z(zb)],[X(a),Z(zb)]]])
        if c: s.wash(P,c,.42,edge=.15)
        k=1.4 if 'firm' in t else .7
        for z in np.arange(zb+4,420,9.*k):                                          # beds of the rock, dipping to the right
            r=np.random.default_rng(int(z*7+a)); u=np.arange(a,b,3.); v=z+(u-a)*-.16+np.interp(u,np.arange(a-9,b+9,9.),r.normal(0,.7,len(np.arange(a-9,b+9,9.)))); gg=np.interp(u,m,G); ok=(v<gg-3)&(v>zb+1);
            for g_ in np.split(np.arange(len(u)),np.flatnonzero(np.diff(ok.astype(int)))+1):
                if ok[g_[0]] and len(g_)>3: w=g_[int(len(g_)*r.uniform(0,.35)):max(int(len(g_)*r.uniform(.5,1.)),3)]; len(w)>2 and s.line(np.stack([X(u[w]),Z(v[w])],1),.13,(90,110,130),amt=.7)
        s.line([[X(b),Z(np.interp(b,m,G))],[X(b),Z(zb)]],.2,RED,dash=(4,1.4,.8,1.4)); c_=(X(a)+X(b))/2; s.text((c_,Z(zb)-4 if b-a>60 else Z(zb)-4),t,2.9 if b-a>60 else 2.5,at='c',turn=0 if b-a>86 else 90) if b-a>86 else s.text((c_+1.2,Z(zb)-4),t,2.7,at='l',turn=90)
    q=(m>=0)&(m<=837); lo,hi=R[q,2]-.88,R[q,2]+5.55; tube=np.vstack([np.stack([X(m[q]),Z(hi)],1),np.stack([X(m[q]),Z(lo)],1)[::-1]]); s.ink(tube,(236,240,242),1.); s.line(tube,.35,close=True); s.line(np.stack([X(m),Z(R[:,2])],1),.45,RED)
    for a,b in LINED: u=np.linspace(max(a,0),min(b,837),6); r=rail(u)[:,2]; [s.line(np.stack([X(u),Z(r+h)],1),.95,(96,80,205)) for h in(5.7,-1.)]
    for n in NICHES: r=float(rail(n)[2]); s.ink([[X(n)-.7,Z(r+.1)],[X(n)+.7,Z(r+.1)],[X(n)+.7,Z(r+2.1)],[X(n)-.7,Z(r+2.1)]])
    for a in(0,836): r=float(rail(a)[2]); s.line([[X(a),Z(r-3)],[X(a),Z(r+9)]],1.1)
    s.text((X(-34),Z(300)),'Bridge',4.,at='c'); s.text((X(6),Z(290)+8.5),'Upper mouth',3.4); s.text((X(832),Z(238)+9.5),'Lower mouth',3.4,at='r')
    for a,z,t in((120,410,'Hill pasture'),(610,322,'Old spruce wood')): s.text((X(a),Z(z)),t,3.8,at='c')
    # table of numbers
    y0=Z(zb)+8; rows=['Metre','Height of the rail','Height of the ground','Rock above the rail','Way of the line']; hh=11.; x0,x1=X(m0)+1,X(888);
    for i in range(6): s.line([[x0-24,y0+i*hh],[x1,y0+i*hh]],.35 if i in(0,5) else .18)
    for i,t in enumerate(rows): s.text((x0-22,y0+i*hh+7.2),t,2.55)
    for a in range(0,851,50):
        p=rail(a); gz=float(land(p[0],p[1])); s.line([[X(a),y0],[X(a),y0+4*hh]],.18); s.line([[X(a),y0-3.5],[X(a),y0]],.18); v=(X(a)-1.,)
        for i,t in enumerate(('%d'%a,'%.2f'%p[2],'%.1f'%gz,'%.1f'%max(gz-p[2],0) if 0<a<836 else '-')): s.text((X(a)+1.2,y0+i*hh+7.4),t,2.9)
    d=np.arange(0,850,10.); q=rail(d); h=np.unwrap(np.arctan2(np.gradient(q[:,1]),np.gradient(q[:,0]))); k=np.gradient(h,d); yy=y0+4*hh+hh/2; P=np.stack([X(d),yy-np.clip(k*700,-4,4)],1); s.line(P,.5,RED); s.line([[X(0),yy],[X(850),yy]],.13,dash=(3,1.5)); j=0
    while j<len(d):
        e=j
        while e+1<len(d) and (abs(k[e+1])>.0012)==(abs(k[j])>.0012): e+=1
        if e-j>=5: r_=abs(1/np.median(k[j:e+1])) if abs(k[j])>.0012 else 0; s.text((X((d[j]+d[e])/2),y0+5*hh+5.2),'radius %d m'%(round(r_/5)*5) if r_ else 'straight',2.7,at='c')
        j=e+1
    s.text((40,30),'LONG SECTION',7.,w=.9); s.text((40,38.5),'Lengths and heights in the same scale. The line falls 6.5 metres in every 100.',3.2); p=rail(np.array([50.,800.]));
    a0,b0=rail(0.)[:2],rail(836.)[:2]; e=(b0-a0)/np.linalg.norm(b0-a0); f=np.array([-e[1],e[0]]); ox,oy=50.,436.; TT=lambda x,y:np.stack([ox+((np.stack([x,y],-1)-a0)@e)/sc*1000,oy-((np.stack([x,y],-1)-a0)@f)/sc*1000],-1)        # the same piece from above, with the heights of the ground
    u,v=np.meshgrid(np.arange(-45,735,2.),np.arange(-150,152,2.)); wx,wy=a0[0]+u*e[0]+v*f[0],a0[1]+u*e[1]+v*f[1]; D=cv2.GaussianBlur(land(wx,wy).astype(np.float32),(0,0),3.)
    for lv in np.arange(210,420,10):
        C,_=cv2.findContours((D>lv).astype(np.uint8),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE); L=[]
        for c in C:
            c=c[:,0].astype(float)
            if len(c)<40: continue
            k=(c[:,0]<2)|(c[:,1]<2)|(c[:,0]>D.shape[1]-3)|(c[:,1]>D.shape[0]-3); p=smoothed(np.vstack([c,c[:1]]),9); P=np.stack([ox+(-45+p[:,0]*2)/sc*1000,oy-(-150+p[:,1]*2)/sc*1000],1); cut=np.flatnonzero(np.r_[k,k[:1]]); sg=np.split(np.arange(len(P)),cut) if len(cut) else [np.arange(len(P))]; L+=[P[q[1:] if len(cut) else q][::2] for q in sg if len(q)>8]
            if lv%50==0:
                big=max(L,key=len) if L else None
                if big is not None and len(big)>30: q=big[len(big)//2]; q[0]<600 and s.text(q+[1,-1],'%d'%lv,2.7,(60,96,140))
        s.lines(L,.3 if lv%50==0 else .13,(70,105,150),.8 if lv%50==0 else .6)
    q=np.arange(0,837,4.); r_=rail(q); s.line(TT(r_[:,0],r_[:,1]),1.7,INK,amt=.9); s.line(TT(r_[:,0],r_[:,1]),1.05,(236,240,242),amt=1.); s.line(TT(r_[:,0],r_[:,1]),.35,RED,dash=(5,1.2,1,1.2)); q=np.arange(-60,1,4.); r_=rail(q); s.line(TT(r_[:,0],r_[:,1]),1.,INK); q=np.arange(836,880,4.); r_=rail(q); s.line(TT(r_[:,0],r_[:,1]),1.,INK)
    for k in range(0,801,50): p_,q_=rail(np.array([k-2.,k+2.]))[:,:2]; t=(q_-p_)/np.linalg.norm(q_-p_); n_=np.array([-t[1],t[0]]); m_=rail(float(k))[:2]; A,B_=(TT(*(m_+n_*z)) for z in(-7,7)); s.line([A,B_],.25,RED); s.text(TT(*(m_+n_*-14))+[0,1.2],'%d'%k,3. if k%100 else 3.8,at='c')
    s.text((40,330),'PLAN',7.,w=.9); s.text((40,338),'Heights of the ground every 10 metres. Sheets 4 to 9 show the tunnel from the lower mouth to the bridge, 1 : 200.',3.2); north(s,(590,342),math.degrees(math.atan2(e[1],f[1])))
    s.ink([[40,46],[48,46],[48,50],[40,50]],(96,80,205),.75); s.text((51,49.8),'walled with stone',3.); s.ink([[92,46],[93.6,46],[93.6,50],[92,50]]); s.text((96,49.8),'refuge for people, every 60 to 120 metres',3.); s.border(); s.title(2,'Long section','1 : 1250','-56 to 888'); s.fold(); s.stain(2); s.save('sheet_2')
SECT={4:(712,770,804,832),5:(560,596,650,696),6:(412,428,500,532),7:(248,290,360,385),8:(110,136,200),9:(4,40,72)}                                  # where the cross sections are cut
HW,ZS,ZF=2.60,2.95,-.88
def ringpts(o=0.,n=48,foot=ZF): a=np.linspace(0,np.pi,n); return np.vstack([[[HW+o,foot]],np.stack([(HW+o)*np.cos(a),ZS+(HW+o)*np.sin(a)],1),[[-HW-o,foot]]])
def profile(s,c,sc,kind,labels=True,seed=0,niche=False):
    """cross section of the tunnel at c (middle of the track, top of the rails)"""
    k=1000./sc; T=lambda P:np.asarray(P,float).reshape(-1,2)*[k,-k]+np.asarray(c,float); r=np.random.default_rng(seed)
    if kind=='rock':
        A=ringpts(.0,80); A=np.vstack([A[:1],A[1:-1]+(A[1:-1]-[0,1.8])/np.linalg.norm(A[1:-1]-[0,1.8],axis=1,keepdims=True)*np.convolve(r.normal(.10,.16,80),np.ones(3)/3,'same')[:,None],A[-1:]]); Y=ringpts(1.05,60,-1.5); s.wash(T(np.vstack([Y,A[::-1]])),SEPIA,.55); s.line(T(A),.7)
        for i in range(46): a=r.uniform(-.15,np.pi+.15); q=np.array([math.cos(a)*(HW+r.uniform(.3,.95)),max(ZS+math.sin(a)*(HW+r.uniform(.3,.95)),-1.2)]); l=r.uniform(.15,.5); s.line(T([q,q+[l*.94,-l*.30]]),.16,amt=.8)
    else:
        t=.46; A,Y=ringpts(),ringpts(t,48,-1.35); s.wash(T(np.vstack([Y,A[::-1]])),CARMINE,.75); s.line(T(A),.7); s.line(T(Y),.4); n=23
        for a in np.linspace(0,np.pi,n): s.line(T([[HW*math.cos(a),ZS+HW*math.sin(a)],[(HW+t)*math.cos(a),ZS+(HW+t)*math.sin(a)]]),.2)
        for z in np.arange(ZF+.42,ZS,.42): [s.line(T([[d*HW,z],[d*(HW+t),z]]),.2) for d in(-1,1)]
        Q=ringpts(t+.75,50,-1.5); s.wash(T(np.vstack([Q,Y[::-1]])),SEPIA,.38)
        for i in range(40): a=r.uniform(-.1,np.pi+.1); R_=HW+t+r.uniform(.15,.65); q=np.array([math.cos(a)*R_,max(ZS+math.sin(a)*R_,-1.2)]); l=r.uniform(.1,.3); s.line(T([q,q+[l*.94,-l*.30]]),.16,amt=.8)
    if niche: N=[[HW-.02,-.30],[HW+1.05,-.30],[HW+1.05,1.35],[HW+.75,1.72],[HW-.02,1.72]]; s.ink(T(N),(228,236,240),1.); s.line(T(N[:]),.5)
    fl=[[-HW,ZF],[HW,ZF]]; s.line(T(fl),.5); s.wash(T([[-HW-.4,ZF],[HW+.4,ZF],[HW+.4,ZF-.5],[-HW-.4,ZF-.5]]),SEPIA,.4)
    bed=[[-2.0,ZF],[-1.45,-.26],[1.45,-.26],[2.0,ZF]]; s.wash(T(bed),GREY,.8); s.line(T(bed),.35)
    for i in range(150): x=r.uniform(-1.8,1.8); z=r.uniform(ZF+.05,-.34); abs(x)<1.45+(-.26-z)*.88 and s.dot(T([x,z])[0],r.uniform(.16,.42)*50/sc,w=.13,amt=.75)
    sl=[[-.90,-.30],[.90,-.30],[.90,-.145],[-.90,-.145]]; s.ink(T(sl),(140,176,205),1.); s.line(T(sl),.35,close=True)
    for d in(-1,1): s.ink(T(np.array([[-.055,-.145],[.055,-.145],[.055,-.128],[.012,-.105],[.012,-.045],[.031,-.036],[.031,0],[-.031,0],[-.031,-.036],[-.012,-.045],[-.012,-.105],[-.055,-.128]])+[d*.532,0]))
    dr=[[1.95,ZF],[1.95,ZF-.34],[2.30,ZF-.34],[2.30,ZF]]; s.ink(T(dr),(232,214,190),1.); s.line(T(dr),.35); s.line(T([[1.97,ZF-.12],[2.28,ZF-.12]]),.3,BLUE)
    veh=[[-1.33,.42],[1.33,.42],[1.36,1.0],[1.36,2.75],[1.05,3.35],[.6,3.55],[-.6,3.55],[-1.05,3.35],[-1.36,2.75],[-1.36,1.0]]; s.line(T(veh),.3,dash=(2.6,1.1),close=True)
    s.line(T([[0,ZF-.55],[0,ZS+HW+1.2]]),.2,RED,dash=(6,1.4,1,1.4)); s.dot(T([.0,5.02])[0],.6); s.line(T([[0,5.02],[0,5.38],[-.35,5.38],[-.35,5.62]]),.25)
    return T
def sheet3():
    """cross sections"""
    s=Sheet(seed=13); s.text((34,32),'CROSS SECTIONS',7.,w=.9); s.text((34,40.5),'All measures in metres, from the top of the rails',3.2)
    T=profile(s,(116,250),40.,'rock',seed=3); s.text((116,306),'Good rock, without a wall',5.,at='c',w=.5); s.text((116,313.5),'metre 24 to 66, 90 to 130, 262 to 354 and others',3.1,at='c'); P=lambda x,z:T([x,z])[0]
    s.dim(P(-HW,ZF),P(HW,ZF),'5.20',-26.); s.dim(P(HW,ZF),P(HW,ZS+HW),'6.43',-6.); s.dim(P(-HW,ZS),P(-HW,0),'2.95',-6.,); s.text(P(.72,1.7),'our widest carriage',2.9,at='c'); s.line([P(-.35,5.62),P(-2.3,7.15)],.18); s.text(P(-2.35,7.1),'wire holder',3.,at='r')
    T=profile(s,(322,250),40.,'wall',seed=5,niche=True); P=lambda x,z:T([x,z])[0]; s.text((322,306),'Broken rock, walled, with a refuge',5.,at='c',w=.5); s.text((322,313.5),'metre 4, 72, 136, 248, 360, 428, 532, 596, 696, 804',3.1,at='c'); s.dim(P(HW,ZS+HW*0),P(HW+.46,ZS),'0.46',-0.,3.); s.dim(P(HW+1.05,-.30),P(HW+1.05,1.72),'2.02',-5.); s.dim(P(-1.45,-.26),P(1.45,-.26),'2.90',-32.); s.line([P(2.12,ZF-.2),P(3.0,-1.75)],.18); s.text(P(3.05,-1.95),'drain 35 x 34 cm, falls with the line',3.)
    # stone portal from the front
    c=np.array([600.,250.]); k=25.; T=lambda q:np.asarray(q,float).reshape(-1,2)*[k,-k]+c; W,to=5.3,8.1; O=[[-W/1.0,ZF],[W,ZF],[W,to-.7],[-W,to-.7]]; A=ringpts(); s.wash(T(O),CARMINE,.45,holes=[T(A)]); r=np.random.default_rng(8)
    m=np.zeros((s.H,s.W),np.uint8); cv2.fillPoly(m,[s.P(T(O))],255,cv2.LINE_8,4); cv2.fillPoly(m,[s.P(T(ringpts(.62)))],0,cv2.LINE_8,4); l=np.zeros_like(m); z=ZF;
    while z<to-.7:
        h=r.uniform(.38,.52); cv2.polylines(l,[s.P(T([[-W,z],[W,z]]))],False,255,s.th(.2),cv2.LINE_AA,4); x=-W+r.uniform(.2,.6)
        while x<W: cv2.polylines(l,[s.P(T([[x,z],[x,z+h]]))],False,255,s.th(.2),cv2.LINE_AA,4); x+=r.uniform(.5,1.05)
        z+=h
    s.lay(cv2.min(l,m),INK,.85);
    for a in np.linspace(0,np.pi,20): s.line(T([[HW*math.cos(a),ZS+HW*math.sin(a)],[(HW+.62)*math.cos(a),ZS+(HW+.62)*math.sin(a)]]),.25)
    for d in(-1,1): [s.line(T([[d*HW,z],[d*(HW+.62),z]]),.25) for z in np.arange(ZF,ZS,.47)]
    s.line(T(ringpts(.62)),.4); s.ink(T(np.vstack([A])),(150,156,160),.55); s.line(T(A),.7); s.line(T(O),.7,close=True); cp=[[-W-.25,to-.7],[W+.25,to-.7],[W+.25,to-.35],[-W-.25,to-.35]]; s.ink(T(cp),(214,222,226),1.); s.line(T(cp),.6,close=True); s.text((600,306),'Mouth, seen from outside',5.,at='c',w=.5); s.text((600,313.5),'1 : 40',3.1,at='c'); s.text(T([0,6.45])[0],'1911',7.5,at='c',w=.8)
    # details: niche plan, drain, rail
    c=np.array([112.,430.]); k=50.; T=lambda q:np.asarray(q,float).reshape(-1,2)*[k,-k]+c; wl=[[-1.5,0],[-.6,0],[-.6,.95],[.6,.95],[.6,0],[1.5,0],[1.5,1.4],[-1.5,1.4]]; s.wash(T(wl),CARMINE,.75); s.line(T(wl[:6]),.7); s.hatch(T([[-1.5,1.4],[1.5,1.4],[1.5,1.62],[-1.5,1.62]]),2.2); s.dim(T([-.6,0])[0],T([.6,0])[0],'1.20',-8.); s.dim(T([.6,0])[0],T([.6,.95])[0],'0.95',12.); s.text((112,472),'Refuge from above',4.2,at='c'); s.text((112,478.5),'1 : 20',3.,at='c')
    c=np.array([300.,440.]); k=300.; T=lambda q:np.asarray(q,float).reshape(-1,2)*[k,-k]+c; a=np.array([[-.055,0],[.055,0],[.055,.010],[.014,.026],[.008,.050],[.008,.090],[.0305,.108],[.0305,.138],[.020,.145],[-.020,.145],[-.0305,.138],[-.0305,.108],[-.008,.090],[-.008,.050],[-.014,.026],[-.055,.010]]); s.wash(T(a),(190,160,130),.9); s.line(T(a),.7,close=True); s.hatch(T(a),1.6,45,.13); s.dim(T([-.055,0])[0],T([.055,0])[0],'110',-6.); s.dim(T([.055,0])[0],T([.055,.145])[0],'145',-9.); s.text((300,472),'Rail, 36 kg for the metre',4.2,at='c'); s.text((300,478.5),'3 : 10, measures in millimetres',3.,at='c')
    c=np.array([480.,410.]); k=100.; T=lambda q:np.asarray(q,float).reshape(-1,2)*[k,-k]+c; o=[[-.42,0],[-.175,0],[-.175,-.34],[.175,-.34],[.175,0],[.42,0],[.42,-.5],[-.42,-.5]]; s.wash(T(o),GREY,.95); s.line(T(o),.6,close=True); s.hatch(T(o),2.4,45,.13); lid=[[-.24,0],[.24,0],[.24,.08],[-.24,.08]]; s.wash(T(lid),OCHRE,.9); s.line(T(lid),.5,close=True); s.wash(T([[-.175,-.34],[.175,-.34],[.175,-.2],[-.175,-.2]]),WATER,.9); s.line(T([[-.175,-.2],[.175,-.2]]),.3,BLUE); s.dim(T([-.175,-.34])[0],T([.175,-.34])[0],'0.35',-23.); s.text((480,478.5),'Drain with slab, 1 : 10',4.2,at='c')
    s.border(); s.title(3,'Cross sections and mouth','1 : 40','all'); s.fold(); s.stain(3); s.save('sheet_3')
def strip(n,m0,m1,siding=False,name=None):
    """plan and long section of one piece of the tunnel, 1:200, drawn along its own chord"""
    s=Sheet(seed=20+n); sc=200.; a,b=rail(float(m0))[:2],rail(float(m1))[:2]; d=(b-a)/np.linalg.norm(b-a); q=np.array([-d[1],d[0]]); mm=np.arange(m0,m1+.1,1.); R=rail(mm); U=(R[:,:2]-a)@d; V=(R[:,:2]-a)@q; L=U[-1]; x0=(s.w-L/sc*1000)/2; yc=226.+(V.max()+V.min())/2/sc*1000
    T=lambda x,y:np.stack([x0+((np.stack([x,y],-1)-a)@d)/sc*1000,yc-((np.stack([x,y],-1)-a)@q)/sc*1000],-1); tn=np.gradient(R[:,:2],axis=0); tn/=np.linalg.norm(tn,axis=1,keepdims=True); no=np.stack([-tn[:,1],tn[:,0]],1); side=lambda o,i=slice(None):T(*(R[i,:2]+no[i]*np.asarray(o)[...,None]).T); at=lambda m,o:T(*(rail(float(m))[:2]+np.array([np.interp(m,mm,no[:,k]) for k in(0,1)])*o))
    A0,A1=max(m0,0),min(m1,836); tun=(mm>=A0)&(mm<=A1); i=np.flatnonzero(tun); r=np.random.default_rng(n*31); sm=lambda x,k:np.convolve(np.pad(x,k,'edge'),np.hanning(2*k+3)[1:-1]/np.hanning(2*k+3)[1:-1].sum(),'valid')
    j=np.linspace(A0,A1,int((A1-A0)/.35)); RR=rail(j); t_=np.gradient(RR[:,:2],axis=0); t_/=np.linalg.norm(t_,axis=1,keepdims=True); nn=np.stack([-t_[:,1],t_[:,0]],1); lin=np.zeros(len(j),bool)
    for e,f in LINED: lin|=(j>=e)&(j<=f)
    W=[]
    for sg in(-1,1): o=np.where(lin,HW,HW+.12+sm(r.normal(0,1.,len(j)),1)*.13); W.append(T(*(RR[:,:2]+nn*(sg*o)[:,None]).T))
    out=[T(*(RR[:,:2]+nn*(sg*6.4)).T) for sg in(-1,1)]; s.wash(np.vstack([out[0],W[0][::-1]]),SEPIA,.42,edge=.1); s.wash(np.vstack([out[1],W[1][::-1]]),SEPIA,.42,edge=.1)
    for a_,b_,t in ZONES:                                                          # nature of the rock around the tunnel
        k=(j>=max(a_,A0))&(j<=min(b_,A1))
        if k.sum()>4:
            c=WATER if 'water' in t.lower() else GREEN if 'Marl' in t else OCHRE if 'broken' in t else None
            if c: [s.wash(np.vstack([out[h][k],W[h][k][::-1]]),c,.40,edge=.1) for h in(0,1)]
            m_=(max(a_,A0)+min(b_,A1))/2; s.text(at(m_,-13.2 if siding and 268<=a_<352 else 9.6),t,3.3,at='c');
            for e in(a_,b_):
                if A0<e<A1: s.line([at(e,8.6),at(e,-8.6)],.22,RED,dash=(4,1.4,.8,1.4))
    ds=[]                                                                           # beds of the rock in the plan
    for q_ in range(int((A1-A0)*1.5)):
        e=r.uniform(A0+1,A1-2); o=r.choice([-1,1])*r.uniform(3.0,6.2); l=r.uniform(.8,2.6); ds.append([at(e,o),at(e+l*.92,o+l*.22*(1 if o>0 else 1))])
    s.lines(ds,.14,(80,96,112),.7)
    for e,f in LINED:                                                              # walled pieces: two lines and a carmine wash
        e,f=max(e,A0),min(f,A1)
        if f-e<1: continue
        k=np.linspace(e,f,max(int(f-e),2)+1);
        for sg in(-1,1): I=np.array([at(v,sg*HW) for v in k]); O_=np.array([at(v,sg*(HW+.46)) for v in k]); s.wash(np.vstack([I,O_[::-1]]),CARMINE,.95,edge=.1); s.line(O_,.4); s.lines([[at(v,sg*HW),at(v,sg*(HW+.46))] for v in np.arange(e,f+.1,.8)],.14)
        s.text(at((e+f)/2,-8.6),'walled %d to %d'%(round(e),round(f)),3.,at='c')
    [s.line(w,.7) for w in W]
    for k,sg in((0,-1),(1,1)): pass
    for e in np.arange(math.ceil(A0/.6)*.6,A1,.6): s.lines([[at(e,-.9),at(e,.9)]],.12,(96,120,140),.7)
    for o in(-.532,.532): s.line([at(v,o) for v in np.linspace(m0,m1,160)],.42)
    s.line([at(v,0) for v in np.linspace(m0,m1,160)],.22,RED,dash=(7,1.5,1.2,1.5)); s.line([at(v,2.12) for v in np.linspace(A0,A1,160)],.22,BLUE,dash=(3,1.));
    for e in np.arange(math.ceil(m0/10)*10,m1+.1,10): big=e%50==0; s.line([at(e,-1.6 if big else -1.2),at(e,1.6 if big else 1.2)],.35 if big else .2,RED); s.text(at(e,-4.2)+[0,1.2],'%d'%e,3.8 if big else 2.9,RED if big else INK,'c')
    for e in NICHES:
        if A0<=e<=A1: q_=[at(e-.6,HW-.05),at(e-.6,HW+.95),at(e+.6,HW+.95),at(e+.6,HW-.05)]; s.ink(q_,(236,240,242),1.); s.line(q_,.5); s.text(at(e-(2.0 if any(abs(e-v)<3 for v in SECT[n]) else 0.),HW+2.4)+[0,1.],'R %d'%e,2.9,at='c')
    for e in LAMPS:
        if A0<=e<=A1 and e%48==9: c=at(e,2.35); s.dot(c,.9,w=.2); s.lines([[c-[.65,.65],c+[.65,.65]],[c-[.65,-.65],c+[.65,-.65]]],.16)
    for e,t in((0,'Upper mouth'),(836,'Lower mouth')):
        if m0<=e<=m1:
            for sg in(-1,1): q_=[at(e-.5,sg*HW),at(e+.5,sg*HW),at(e+.5,sg*5.3),at(e-.5,sg*5.3)]; s.wash(q_,CARMINE,1.); s.line(q_,.6,close=True)
            s.text(at(e,-11.2),t,4.2,at='c',w=.45)
    for h_,e in enumerate(SECT[n]):                                                 # what the tunnel looks like at these metres
        k=any(p<=e<=q for p,q in LINED); c=(x0+44+(L/sc*1000-88)*(h_+.5)/len(SECT[n]),122.); f_=at(e,-10.); profile(s,c,100.,'wall' if k else 'rock',seed=e,niche=e in NICHES); s.text((c[0],150),'Metre %d'%e,4.,at='c',w=.42); s.line([at(e,-3.6),at(e,3.6)],.7,RED,amt=.8); s.text(at(e,4.2)+[1.6,-1.],'%s'%'ABCDE'[h_],4.4,RED,w=.5); s.text((c[0]-24,150),'ABCDE'[h_],4.4,RED,w=.5)
    s.text((26,60),'SECTIONS',6.,w=.8); s.text((26,67),'1 : 100',3.1)
    # long section below
    zz=R[:,2]; G=land(R[:,0],R[:,1]); yb=432.; ZZ=lambda z:yb-(np.asarray(z,float)-zz.min())/sc*1000; X=lambda m:x0+(np.asarray(m,float)-m0)/(m1-m0)*L/sc*1000; lid=np.minimum(G[i],zz[i]+11.); gr=np.vstack([np.stack([X(mm[i]),ZZ(lid)],1),np.stack([X(mm[i]),ZZ(zz[i]-4.)],1)[::-1]]); tube=np.vstack([np.stack([X(mm[i]),ZZ(zz[i]+5.55)],1),np.stack([X(mm[i]),ZZ(zz[i]-.88)],1)[::-1]]); s.wash(gr,SEPIA,.45,holes=[tube],edge=.1)
    for a_,b_,t in ZONES:
        k=(mm>=max(a_,A0))&(mm<=min(b_,A1)); c=WATER if 'water' in t.lower() else GREEN if 'Marl' in t else OCHRE if 'broken' in t else None
        if k.sum()>2 and c: s.wash(np.vstack([np.stack([X(mm[k]),ZZ(np.minimum(G[k],zz[k]+11))],1),np.stack([X(mm[k]),ZZ(zz[k]-4)],1)[::-1]]),c,.40,holes=[tube],edge=.1)
    top=np.stack([X(mm[i]),ZZ(lid)],1); real=G[i]<zz[i]+11; (s.line(top[real],.6) if real.sum()>2 else None); (~real).sum()>2 and s.line(top[~real],.18,PENCIL,dash=(5,2)); s.line(tube,.6,close=True); s.line(np.stack([X(mm),ZZ(zz)],1),.4,RED); s.line(np.stack([X(mm),ZZ(zz-.30)],1),.2)
    for e in range(int((A1-A0)*2.2)):
        u=r.uniform(A0+1,A1-3); h=r.choice([r.uniform(6.1,10.4),r.uniform(-3.6,-1.4)]); l=r.uniform(1.,3.4); f=np.interp([u,u+l],mm,zz); s.line([[X(u),ZZ(f[0]+h)],[X(u+l),ZZ(f[1]+h-l*.16)]],.14,(80,96,112),amt=.7) if np.interp(u,mm,G)>f[0]+h+1 else None
    for e,f in LINED:
        e,f=max(e,A0),min(f,A1)
        if f-e<1: continue
        k=np.linspace(e,f,5); h=np.interp(k,mm,zz); q_=np.vstack([np.stack([X(k),ZZ(h+5.55)],1),np.stack([X(k),ZZ(h+6.05)],1)[::-1]]); s.wash(q_,CARMINE,1.); s.line(q_,.4,close=True)
        for w in np.arange(e+.5,f,1.): z=float(np.interp(w,mm,zz)); s.line([[X(w),ZZ(z-.88)],[X(w),ZZ(z+5.55)]],.10,(120,100,210),amt=.5)
    for e in NICHES:
        if A0<=e<=A1: z=float(np.interp(e,mm,zz)); s.line([[X(e-.6),ZZ(z-.3)],[X(e-.6),ZZ(z+1.2)],[X(e-.3),ZZ(z+1.72)],[X(e+.3),ZZ(z+1.72)],[X(e+.6),ZZ(z+1.2)],[X(e+.6),ZZ(z-.3)]],.45,close=True)
    y0=yb+30; x9=X(m1);
    for k,t in enumerate(('Metre','Height of the rail','Rock above')): s.line([[x0,y0+k*9],[x9,y0+k*9]],.3 if k==0 else .15); s.text((x0+1,y0+k*9+6.4),t,2.5) if False else None
    s.line([[x0,y0+27],[x9,y0+27]],.3); lim=s.w-12-205-6
    for e in np.arange(math.ceil(m0/10)*10,m1+.1,10):
        p=rail(float(e)); x=X(e); s.line([[x,y0],[x,y0+27]],.15); gz=float(land(p[0],p[1])); [s.text((x+.8,y0+k*9+6.4),t,2.7) for k,t in enumerate(('%d'%e,'%.2f'%p[2],'%.0f'%max(gz-p[2],0) if 0<=e<=836 else '-')) if x<s.w-40]
    [s.text((x0-1.5,y0+k*9+6.4),t,2.4,at='r') for k,t in enumerate(('m','rail','rock'))]
    s.text((26,yc-44),'PLAN',6.,w=.8); s.text((26,yb-88),'LONG SECTION',6.,w=.8); s.text((26,yc-37),'from above, uphill is %s'%('left' if m0<m1 else 'right'),3.1)
    if m0>0: s.text((26,yc+34),'to sheet %d'%(n+1),3.6); s.line([[26,yc+38],[44,yc+38]],.4); s.ink([[26,yc+38],[30,yc+36.6],[30,yc+39.4]])
    if m1<836: s.text((s.w-26,yc+34),'to sheet %d'%(n-1),3.6,at='r'); s.line([[s.w-44,yc+38],[s.w-26,yc+38]],.4); s.ink([[s.w-26,yc+38],[s.w-30,yc+36.6],[s.w-30,yc+39.4]])
    if siding:                                                                      # the secret of the story, drawn into the sheet in red a year later
        sx,sp=lines.read('siding'); k=(sx>=250)&(sx<=344); P=T(sp[k][:,0],sp[k][:,1]); D=np.gradient(P,axis=0); D/=np.linalg.norm(D,axis=1,keepdims=True); N_=np.stack([-D[:,1],D[:,0]],1); w=5.; hw=np.interp(sx[k],[250,296,301,344],[0,0,2.6*w,2.6*w]); f=sx[k]>=297; c0=P[f]; [s.line(c0+N_[f]*(sg*hw[f])[:,None],.7,RED) for sg in(-1,1)]; s.line([c0[-1]-N_[f][-1]*13,c0[-1]+N_[f][-1]*13],.7,RED); s.wash(np.vstack([c0+N_[f]*13,(c0-N_[f]*13)[::-1]]),(120,130,240),.35); [s.line(P+N_*(o*w),.42,RED) for o in(-.532,.532)]; e=c0[3]; s.line([e-N_[f][3]*15,e+N_[f][3]*15],1.6,RED)
        s.text(c0[len(c0)//2]+[0,-24],'SIDING F',7.,RED,'c',w=.9); s.text(c0[len(c0)//2]+[0,-15.5],'Built in 1943. Secret.',5.,RED,'c',w=.6); s.text(c0[len(c0)//2]+[0,-5.5],'120 m of track. Gate at metre 300, painted like rock.',3.4,RED,'c'); c=P[-1]+[-16,(30 if P[-1,1]>yc else -30)*-.0+2]; s.dot(c,3.,RED,w=.4); s.line([c,c+[34,-52]],.25,RED,dash=(4,1.5)); s.text(c+[36,-53],'air shaft, 0.9 m wide, to the hillside',3.3,RED); st=[62,526]; s.line([[st[0],st[1]],[st[0]+104,st[1]-9],[st[0]+106,st[1]+13],[st[0]+2,st[1]+22]],1.1,RED,close=True,amt=.62); s.text((st[0]+10,st[1]+16.5),'S E C R E T',10.,RED,turn=5,w=1.5,amt=.62)
    s.border(); an=math.degrees(math.atan2(*(np.array([[d[0],d[1]],[-q[0],-q[1]]])@np.array([0,1.]))[::-1])); up=np.array([d@[0,1.],-(q@[0,1.])]); north(s,(s.w-52,56),math.degrees(math.atan2(up[0],-up[1]))); scalebar(s,(40,38),sc,5,6); s.title(n,'Metre %d to %d'%(m0,m1),'1 : 200','%d to %d'%(m0,m1)); s.fold(); s.stain(2+n%3); s.save(name or 'sheet_%d'%n)
def hand(s,p,t,h=4.6,col=(96,44,30),seed=0,at='l',amt=.85): return s.text(p,t,h,col,at,face='hand',w=h*.085,amt=amt,seed=seed,turn=np.random.default_rng(seed).normal(0,.5))
def lending():
    """the list that hangs beside the plan"""
    s=Sheet(297,420,2048,31,(188,214,226),1.5); s.text((148.5,32),'PLANS OF TUNNEL I',9.5,at='c',w=1.1); s.text((148.5,43),'Lending list. Every sheet that leaves this wall is written down here.',4.,at='c'); s.text((148.5,49.5),'Nine sheets, drawn 1942, copy 2, Lake Station',4.,at='c'); X=[18,46,166,214,279]; y0,h=60.,15.; n=20
    s.lines([[[x,y0],[x,y0+h*n+9]] for x in X],.25); s.lines([[[X[0],y0+(9 if i else 0)+h*max(i-1,0)],[X[-1],y0+(9 if i else 0)+h*max(i-1,0)]] for i in range(n+2)],.22); s.line([[X[0],y0],[X[-1],y0],[X[-1],y0+h*n+9],[X[0],y0+h*n+9]],.6,close=True); [s.text((a+3,y0+6.4),t,3.8) for a,t in zip(X,('Sheet','Lent to','Date','Returned'))]
    E=[('1 - 3','Head office, drawing room','4 May 1943','11 May 1943'),('5','Track gang two','19 Oct 1946','20 Oct 1946'),('2','Head office','3 Feb 1949','9 Feb 1949'),('8, 9','Bridge inspection','12 June 1951','15 June 1951'),('4','Track gang one, new drain','7 Sept 1954','8 Sept 1954'),('3','School, for a lesson','21 Jan 1958','21 Jan 1958'),('6','Track gang two, water','30 Mar 1961','4 Apr 1961'),('1, 2','Dam, office of the engineers','15 Aug 1967','2 Sept 1967'),('9','Bridge inspection','10 May 1971','12 May 1971'),('5, 6','Signal works','8 Nov 1973','14 Nov 1973'),('7','Viktor Grauholz, building company','February 1974',''),('1 - 3','Head office','6 June 1979','20 June 1979'),('9','Bridge inspection','2 Oct 1988','4 Oct 1988'),('4','New lamps','17 Apr 1996','19 Apr 1996')]
    for i,(a,b,c,d) in enumerate(E):
        y=y0+9+h*i+10.6; col=[(96,44,30),(60,52,48),(120,60,40)][(i//4)%3]; sd=i*7; q=4.7; hand(s,(X[0]+14,y),a,q,col,sd,'c'); hand(s,(X[1]+3,y),b,q if len(b)<28 else 4.3,col,sd+1); hand(s,(X[2]+3,y),c,q-.4,col,sd+2); hand(s,(X[3]+3,y),d,q-.4,col,sd+3) if d else None
        if a=='7': s.line([[X[3]+3,y-3],[X[4]-4,y-3.6]],.5,RED,amt=.8); hand(s,(X[3]+7,y+2.4),'not returned!',4.6,RED,5); t=np.linspace(0,2*np.pi*1.08,80); s.line(np.stack([X[0]+14+11*np.cos(t)*(1+.03*t),y-2.2+6.6*np.sin(t)],1),.55,RED,amt=.75)
    r=np.random.default_rng(4); [s.im.__setitem__((slice(None),slice(None)),s.im) for _ in(0,)]
    for q in range(5): c=r.uniform([30,80],[270,400]); s.wash(np.stack([c[0]+7*np.cos(np.linspace(0,6.28,24))*r.uniform(.6,1.2),c[1]+10*np.sin(np.linspace(0,6.28,24))],1),(150,170,180),.12,edge=0.)                                                                  # thumbs of fifty years
    s.fold(2,2); s.stain(3); s.save('list')
def timetable(name,title,paper,rows,note,first,seed):
    s=Sheet(420,594,1448,seed,paper,.5); s.ink([[0,0],[420,0],[420,62],[0,62]],INK,.9); s.text((22,43),title,20.,(paper[0],paper[1],paper[2]),face='bold'); s.text((398,28),'GLACIER LINE',7.,paper,'r',face='sans'); s.text((398,43),'Lake Station',7.,paper,'r',face='sans'); X=[22,92,196,316,398]; y=80.; [s.text((a,y),t,5.,face='sans') for a,t in zip(X[:4],('Time','Train',first,'Note'))]; s.line([[20,86],[400,86]],.9); y=101.
    for i,(t,no,to,nt) in enumerate(rows): s.text((X[0],y),t,9.4,face='bold'); s.text((X[1],y),no,6.4,face='sans'); s.text((X[2],y),to,6.4,face='sans'); s.text((X[3],y),nt,4.4,face='sans'); s.line([[20,y+5.6],[400,y+5.6]],.2); y+=19.6
    for i,t in enumerate(note): s.text((22,y+12+i*9.5),t,5.2,face='sans')
    s.stain(2); s.save(name)
def times():
    U=[('6:12','601','Upper Station'),('7:12','603','Upper Station'),('8:32','605','Upper Station'),('9:12','607','Great Bridge, Dam'),('10:32','609','Upper Station'),('11:12','611','Great Bridge, Dam'),('12:32','613','Upper Station'),('14:12','615','Great Bridge, Dam'),('15:32','617','Upper Station'),('16:12','619','Great Bridge, Dam'),('17:12','621','Upper Station'),('18:32','623','Upper Station'),('19:50','614','Great Bridge')]
    timetable('departures','DEPARTURES',(90,206,244),[(a,b,c,'last train' if a=='19:50' else 'not on Sunday' if i%5==1 else '') for i,(a,b,c) in enumerate(U)],['Today is the last day of the old line.','From tomorrow all trains run through the new tunnel.','Please ask at the ticket window for the new times.'],'To',41)
    timetable('arrivals','ARRIVALS',(228,236,238),[(a,b,c,'') for a,b,c in(('5:58','600','Upper Station'),('6:58','602','Upper Station'),('8:10','604','Great Bridge'),('8:58','606','Upper Station'),('10:18','608','Dam, Great Bridge'),('10:58','610','Upper Station'),('12:18','612','Dam, Great Bridge'),('13:58','616','Upper Station'),('15:18','618','Dam, Great Bridge'),('16:58','620','Upper Station'),('18:18','622','Dam, Great Bridge'),('20:58','624','Upper Station'))],['Trains stop here for the time that a train stands in a station.','Lost things are kept at the ticket window.'],'From',42)
def ptext(im,xy,t,size,col,font='B',anchor='mm',space=0):
    from PIL import ImageFont,ImageDraw; f=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf'%dict(B='Bold',R='Regular',N='Bold')[font],int(size)); d=ImageDraw.Draw(im);
    if not space: d.text(xy,t,font=f,fill=col,anchor=anchor); return
    w=sum(d.textlength(c,font=f)+space for c in t)-space; x=xy[0]-(w/2 if anchor[0]=='m' else w if anchor[0]=='r' else 0)
    for c in t: d.text((x,xy[1]),c,font=f,fill=col,anchor='l'+anchor[1]); x+=d.textlength(c,font=f)+space
def printed(im,name,seed,fade=.10,grain=2.2,out=1448):
    """ink on paper that has hung in the light: paler, a little uneven, corners soft"""
    a=np.asarray(im.convert('RGB'),np.float32); h,w=a.shape[:2]; n=cloud(h//4+1,w//4+1,60,seed); n=cv2.resize(n,(w,h)); a=a*(1-fade)+np.array([236,226,204],np.float32)*fade; a*=(1+.02*n)[...,None]; r=np.random.default_rng(seed); a+=r.normal(0,grain,(h,w,1)); d=np.minimum(np.minimum(np.arange(w),np.arange(w)[::-1])[None],np.minimum(np.arange(h),np.arange(h)[::-1])[:,None]); a*=(1-.10*np.exp(-d/(w*.012)))[...,None]; k=out/max(h,w); o=cv2.resize(a,(int(w*k),int(h*k)),interpolation=cv2.INTER_AREA).clip(0,255).astype(np.uint8); cv2.imwrite(OUT+name+'.png',o[...,::-1]); print(name,o.shape[1],'x',o.shape[0],os.path.getsize(OUT+name+'.png')//1000,'kB',flush=True)
def ridge(w,y,amp,seed,rough=.55,n=9,peak=None):
    r=np.random.default_rng(seed); x=np.linspace(0,1,w); z=np.zeros(w); a=1.
    for o in range(n): k=2**o+1; z+=np.interp(x,np.linspace(0,1,k+1),r.uniform(-1,1,k+1))*a; a*=rough
    if peak: z+=sum(h*np.clip(1-np.abs(x-c)/b,0,1) for c,b,h in peak)
    return y-z*amp
def posters():
    from PIL import Image,ImageDraw
    W,H_=2000,2828
    # 1: the old travel poster: bridge, red train, ice
    im=Image.new('RGB',(W,H_)); d=ImageDraw.Draw(im);
    for y in range(1900): t=y/1900; d.line([(0,y),(W,y)],fill=tuple(int(a+(b-a)*t) for a,b in zip((38,96,140),(238,206,150))))
    lay=lambda ys,c:d.polygon([(0,H_)]+[(x,float(v)) for x,v in enumerate(ys)]+[(W,H_)],fill=c); m=ridge(W,1010,250,5,.5,9,[(.62,.34,1.9),(.30,.22,1.0)]); lay(m,(214,222,226)); r=np.random.default_rng(3)
    for i in range(0,W,1):                                                          # blue shadow on the side away from the light
        if i>4 and m[i]>m[i-4]: d.line([(i,m[i]),(i,m[i]+min(560,90+(m[i]-m[i-4])*70))],fill=(112,146,182))
    lay(ridge(W,1380,150,8,.52,8,[(.05,.3,1.4),(.95,.35,1.8)]),(66,104,128)); lay(ridge(W,1660,110,12,.55,9,[(.98,.4,2.2)]),(38,78,84)); v=ridge(W,2050,60,15,.5,8,[(.0,.35,4.2),(1.0,.30,5.0)]); lay(v,(26,58,52)); ry=1500; d.rectangle([0,ry,W,ry+64],fill=(222,196,150));
    d.polygon([(0,ry+64),(W,ry+64),(W,ry+110),(0,ry+110)],fill=(196,166,120)); s0=250
    for k in range(-1,9):
        x=k*s0+60; d.rectangle([x-36,ry+100,x+36,2740],fill=(206,178,132)); d.rectangle([x+12,ry+100,x+36,2740],fill=(150,120,86))
    M=Image.new('L',(W,H_),0); q=ImageDraw.Draw(M); q.rectangle([0,ry+60,W,ry+260],fill=255)
    for k in range(-1,9): x=k*s0+60; q.pieslice([x+36,ry+92,x+s0-36,ry+92+2*(s0-72)],180,360,fill=0); q.rectangle([x+36,ry+92+(s0-72),x+s0-36,ry+400],fill=0)
    im.paste(Image.new('RGB',(W,H_),(206,178,132)),(0,0),M); lay2=ridge(W,2560,50,21,.5,8,[(.0,.4,7.5),(1.,.36,8.2)]); d.polygon([(0,H_)]+[(x,float(z)) for x,z in enumerate(lay2)]+[(W,H_)],fill=(16,42,38));
    for x0,x1,c in((250,760,(196,36,28)),(790,1330,(196,36,28)),(1360,1900,(196,36,28))): d.rounded_rectangle([x0,ry-168,x1,ry-24],26,fill=c); d.rectangle([x0+10,ry-60,x1-10,ry-46],fill=(240,226,196)); [d.rounded_rectangle([a,ry-140,a+58,ry-84],10,fill=(250,226,150)) for a in range(x0+36,x1-70,82)]; [d.ellipse([a,ry-40,a+38,ry-2],fill=(30,30,34)) for a in(x0+50,x0+110,x1-150,x1-90)]
    d.line([(520,ry-168),(560,ry-238),(480,ry-262)],fill=(30,30,34),width=9); d.line([(0,ry-262),(W,ry-262)],fill=(40,50,60),width=4); d.rectangle([0,2430,W,H_],fill=(196,36,28)); ptext(im,(W/2,2560),'GLACIER LINE',206,(250,238,208),space=12); ptext(im,(W/2,2716),'over the great bridge to the ice',84,(250,238,208),'R'); ptext(im,(W/2,150),'ONE HOUR',150,(250,240,214),space=26); ptext(im,(W/2,290),'from the lake to the winter',84,(250,240,214),'R'); printed(im,'poster_ice',51,.16)
    # 2: the lake
    im=Image.new('RGB',(W,H_),(244,226,184)); d=ImageDraw.Draw(im);
    for y in range(1500): t=y/1500; d.line([(0,y),(W,y)],fill=tuple(int(a+(b-a)*t) for a,b in zip((250,196,110),(250,230,180))))
    d.ellipse([W*.62,300,W*.62+420,720],fill=(250,246,224)); lay=lambda ys,c:d.polygon([(0,H_)]+[(x,float(v)) for x,v in enumerate(ys)]+[(W,H_)],fill=c); lay(ridge(W,1180,210,31,.5,9,[(.22,.3,1.8),(.75,.25,.7)]),(172,150,166)); lay(ridge(W,1350,120,33,.5,9,[(.95,.5,2.4)]),(112,108,140)); d.rectangle([0,1480,W,H_],fill=(30,130,146)); r=np.random.default_rng(9)
    for i in range(520): y=1480+(r.random()**1.7)*950; w=20+(y-1480)*.24*r.uniform(.4,1.5); x=r.uniform(-60,W); d.rounded_rectangle([x,y,x+w,y+3+(y-1480)*.008],2,fill=[(70,170,178),(18,104,124),(236,210,150)][int(r.choice(3,p=[.45,.4,.15]))])
    d.polygon([(560,1960),(1500,1960),(1390,2110),(650,2110)],fill=(120,52,30)); d.polygon([(560,1960),(1500,1960),(1486,1984),(574,1984)],fill=(240,226,196)); d.line([(1010,1960),(1010,960)],fill=(70,40,26),width=16); d.polygon([(1030,990),(1030,1900),(1440,1900)],fill=(250,242,220)); d.polygon([(990,1080),(990,1900),(640,1900)],fill=(226,60,40)); d.polygon([(660,2110),(1380,2110),(1300,2180),(760,2180)],fill=(18,90,104)); d.rectangle([0,2430,W,H_],fill=(22,58,88)); ptext(im,(W/2,2560),'THE LAKE',220,(250,238,208),space=16); ptext(im,(W/2,2716),'boats at the jetty, every day in summer',80,(250,238,208),'R'); printed(im,'poster_lake',52,.13)
    # 3: the last day
    im=Image.new('RGB',(W,H_),(240,232,212)); d=ImageDraw.Draw(im); d.rectangle([70,70,W-70,H_-70],outline=(34,30,28),width=12); d.rectangle([100,100,W-100,H_-100],outline=(34,30,28),width=4); ptext(im,(W/2,300),'THE OLD LINE',210,(172,32,26),space=6); ptext(im,(W/2,500),'SAYS GOODBYE',178,(172,32,26),space=2); d.line([(300,640),(W-300,640)],fill=(34,30,28),width=6)
    c=(W/2,1180);
    for rr,cc in((430,(34,30,28)),(414,(240,232,212)),(394,(34,30,28))): d.ellipse([c[0]-rr,c[1]-rr,c[0]+rr,c[1]+rr],fill=cc)                                                                # the mouth of the tunnel with rails, seen from inside
    im2=Image.new('L',(W,H_),0); q=ImageDraw.Draw(im2); q.ellipse([c[0]-394,c[1]-394,c[0]+394,c[1]+394],fill=255); im3=Image.new('RGB',(W,H_),(34,30,28)); e=ImageDraw.Draw(im3); e.polygon([(c[0]-210,c[1]+150)]+[(c[0]+210*math.cos(a),c[1]-60+230*-math.sin(a)) for a in np.linspace(math.pi,0,40)]+[(c[0]+210,c[1]+150)],fill=(238,170,70)); e.polygon([(c[0]-210,c[1]+40),(c[0]-120,c[1]-70),(c[0]-30,c[1]+10),(c[0]+70,c[1]-110),(c[0]+210,c[1]+50),(c[0]+210,c[1]+150),(c[0]-210,c[1]+150)],fill=(172,32,26)); [e.polygon([(c[0]+a*26,c[1]+150),(c[0]+a*34,c[1]+150),(c[0]+a*210,c[1]+400),(c[0]+a*170,c[1]+400)],fill=(214,206,190)) for a in(-1,1)]; [e.rectangle([c[0]-w_,y,c[0]+w_,y+t_],fill=(120,96,72)) for y,w_,t_ in((168,60,8),(190,80,10),(218,104,13),(254,134,17),(300,172,22),(354,214,28))for y in(c[1]+y,)]; im.paste(im3,(0,0),im2)
    for y,t,sz,ft in((1760,'TODAY',150,'B'),(1920,'Old photographs in the church, all day',86,'R'),(2050,'Coffee at the station, free',86,'R'),(2180,'Brass band at the bridge, at sunset',86,'R'),(2420,'After that we close the tunnel for ever.',78,'B'),(2560,'Everybody is welcome.',78,'B')): ptext(im,(W/2,y),t,sz,(34,30,28),ft)
    printed(im,'poster_last',53,.05,1.4)
def notices():
    """two small papers behind glass and the board of the signal box"""
    from PIL import Image,ImageDraw
    im=Image.new('RGB',(1600,1132),(238,234,222)); d=ImageDraw.Draw(im); d.rectangle([36,36,1564,1096],outline=(170,30,24),width=16); ptext(im,(800,190),'DO NOT CROSS THE TRACK',104,(170,30,24)); d.line([(200,290),(1400,290)],fill=(170,30,24),width=8)
    for i,t in enumerate(('Stand back from the edge when a train comes in.','Use the crossing at the end of the platform','only when the railwayman tells you to.','Nobody walks into the tunnel.')): ptext(im,(800,420+i*140),t,62,(34,30,28),'R')
    ptext(im,(800,1020),'Glacier Line',50,(34,30,28)); printed(im,'notice',54,.06,1.6,1024)
    im=Image.new('RGB',(2400,800),(28,58,50)); d=ImageDraw.Draw(im); cr=(236,228,204); y=430
    d.line([(60,y),(2340,y)],fill=cr,width=16); d.line([(1500,y),(1640,y-120),(1980,y-120),(2100,y)],fill=cr,width=16); d.line([(330,y),(430,y+110),(640,y+110)],fill=(200,60,44),width=10); [d.line([(700+i*56,y+190),(728+i*56,y+190)],fill=cr,width=6) for i in range(0)]
    for a,b in((560,1240),): d.rectangle([a,y-60,b,y+60],outline=cr,width=6); ptext(im,((a+b)/2,y-104),'TUNNEL I',52,cr)
    ptext(im,(210,y-104),'BRIDGE',52,cr); ptext(im,(1800,y-190),'LAKE STATION',58,cr); ptext(im,(1800,y+70),'track 1',40,cr,'R'); ptext(im,(1800,y-72),'track 2',40,cr,'R'); ptext(im,(1200,90),'GLACIER LINE   SIGNAL BOX',62,cr,space=8)
    for x,t,c in((110,'A',(200,60,44)),(500,'B',(70,180,110)),(1300,'C',(200,60,44)),(1420,'D',(70,180,110)),(2200,'E',(200,60,44))): d.line([(x,y+16),(x,y+120)],fill=cr,width=6); d.ellipse([x-26,y+110,x+26,y+162],fill=c,outline=cr,width=5); ptext(im,(x,y+206),t,50,cr)
    ptext(im,(150,740),'metre -136',34,cr,'R'); ptext(im,(560,740),'0',34,cr,'R'); ptext(im,(1240,740),'836',34,cr,'R'); ptext(im,(1800,740),'4500',34,cr,'R'); printed(im,'board',55,.03,1.2,1536)
JOBS={**{'sheet_%d'%i:f for i,f in((1,sheet1),(2,sheet2),(3,sheet3))},'sheet_4':lambda:strip(4,700,840),'sheet_5':lambda:strip(5,550,700),'sheet_6':lambda:strip(6,400,550),'sheet_7':lambda:strip(7,240,400,True),'sheet_8':lambda:strip(8,100,240),'sheet_9':lambda:strip(9,-20,100),'list':lending,'departures':times,'posters':posters,'notices':notices}
if __name__=='__main__':
    os.makedirs(OUT.rsplit('/',1)[0],exist_ok=True)
    for n,f in JOBS.items():
        if len(sys.argv)<2 or n in sys.argv[1:]: f()
