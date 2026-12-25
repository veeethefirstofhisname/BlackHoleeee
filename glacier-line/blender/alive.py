"""passengers are never quite still: the train rocks them a little and everyone moves a bit on their own. Each person is a layer: what is behind them stays, the colours at the rim are carried on so that no gap opens.
use: a=Alive(index pass, depth, focal length in pixels); Y=a.move(X, t) with any number of channels"""
import numpy as np,cv2
def _near(m):
    """for every pixel the nearest one of m"""
    lb=cv2.distanceTransformWithLabels((~m).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)[1]; u=np.zeros(lb.max()+1,np.int64); r=np.flatnonzero(m.ravel()); u[lb.ravel()[r]]=r; return u[lb.ravel()].reshape(m.shape)
def _box(m): y,x=np.flatnonzero(m.any(1)),np.flatnonzero(m.any(0)); return (y[0],y[-1]+1,x[0],x[-1]+1)
def _ease(x): x=np.clip(x,0.,1.); return x*x*x*(x*(6*x-15)+10)
# who does what during a ride (pictures; the still is picture 60, there everybody is at rest; after 175 pictures all comes back).  turns: picture, how long, yaw (+ to their left), pitch (+ up), roll in degrees
MOVES=dict(
 coach={'p09':dict(turns=[(86,20,3.,-6.5,0),(131,18,-3.5,2.5,0),(176,22,0,0,0)],blinks=[33,85,130,190]),
        'p04':dict(turns=[(101,17,-7.,-1.5,-1.5),(152,19,0,0,0)],blinks=[46,100,151,205]),
        'p10':dict(turns=[(78,16,7.,1.,1.),(126,15,-3.,-1.5,0),(170,18,0,0,0)],blinks=[30,77,127,186]),
        'p16':dict(turns=[(112,20,-8.,0,-1.),(166,22,0,0,0)],blinks=[]),
        'p11':dict(turns=[(140,16,0,-2.,0),(182,16,0,0,0)],blinks=[],still=.6),
        'p08':dict(turns=[(92,16,-6.,-1.,0),(158,18,0,0,0)],blinks=[52,91,140,200]),
        'p17':dict(turns=[(118,15,6.,-3.,0),(165,18,0,0,0)],blinks=[70,117,172])},
 window={'p00':dict(turns=[(92,17,6.5,2.,1.),(140,18,0,0,0)],blinks=[41,91,139,188]),
        'p12':dict(turns=[(118,17,-6.,2.5,0),(172,18,0,0,0)],blinks=[29,72,117,171]),
        'p09':dict(turns=[(80,18,3.,-5.,0),(124,18,-3.,2.,0),(168,18,0,0,0)],blinks=[35,79,150]),
        'p10':dict(turns=[(104,16,7.,-2.,1.),(150,18,0,0,0)],blinks=[48,103,149,200]),
        'p02':dict(turns=[(74,18,-6.,3.,-1.),(133,20,0,0,0)],blinks=[22,73,132,180]),
        'p05':dict(turns=[(127,13,1.5,7.,0),(158,14,0,0,0)],blinks=[60+35,126,157,212]),
        'p14':dict(turns=[(88,16,-6.,0,0),(146,17,0,0,0)],blinks=[40,87,145])})
class Heads:
    """turns heads and closes eyes in a rendered picture. The distance of every point is known, so a turn is a real turn in space, not a pushed picture; a lid slides down over the eye with its lashes. Positions come from heads.py (heads.npz in the folder of the layers).
    a plan holds for every person: turns [(picture, how long, yaw, pitch, roll)] in degrees, each one is the new pose from there on; blinks [pictures]. After N pictures everything comes back"""
    SHUT=np.array([.38,.86,1.,1.,.90,.66,.40,.18,.06])                                      # how far the lids are down, picture by picture
    def __init__(s,path,W,H,FL,N=175,still=60):
        q=np.load(path); k=W/1920.; s.k=k; s.W,s.H,s.FL,s.N,s.still=W,H,FL,N,still; s.e,s.F,s.R,s.U=q['cam']; s.up=int(q['up']); s.rows=[dict(who=str(q['who'][i]),lm=q['lm'][i],px=q['px'][i]*[k,k,1],box=q['box'][i],eye=q[f'eye{i}'].astype(np.float32) if f'eye{i}' in q else None,out=s.whole(q[f'out{i}'],q[f'outbox{i}']) if f'out{i}' in q else None) for i in range(len(q['who']))]
    def whole(s,A,b):
        """outline of one person in the size of this picture, with the place of its corner"""
        k=s.k; A=A.astype(np.float32)/65535.; x0,y0,x1,y1=b
        if abs(k-1)<1e-6: return A,int(x0),int(y0)
        X0,Y0,X1,Y1=int(np.ceil(x0*k)),int(np.ceil(y0*k)),int(x1*k),int(y1*k); X,Y=np.meshgrid(((np.arange(X0,X1)+.5)/k-x0-.5).astype(np.float32),((np.arange(Y0,Y1)+.5)/k-y0-.5).astype(np.float32)); return cv2.remap(A,X,Y,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).clip(0,1),X0,Y0
    def find(s,m,Z,x0,y0):
        """which of the known heads belongs to this patch"""
        best=(0,None)
        for r in s.rows:
            x,y,z=r['px'][0]; t=r['px'][5]; g=.13*s.FL/z; cy=(y+t[1])/2; Y,X=np.ogrid[y0:y0+m.shape[0],x0:x0+m.shape[1]]; n=(m&((X-x)**2+(Y-cy)**2<g*g)&(np.abs(Z-z)<.24)).sum()
            if n>best[0] and n>.10*np.pi*g*g: best=(n,r)
        return best[1]
    def pose(s,p,f):
        """yaw, pitch, roll at picture f: the head rests, then goes over to the next view"""
        A=np.zeros(3); T=p['turns']; f=(f-s.still)%s.N; last=np.zeros(3)
        for a,d,*v in T: v=np.array((list(v)+[0,0,0])[:3],float); A=A+(v-last)*_ease((f-(a-s.still)%s.N)/d); last=v
        w=2*np.pi*f/s.N; h=p['h']; return A+np.sin(np.array([w*2+h[0],w*3+h[1],w*2+h[2]]))*p['calm']-np.sin(h[:3])*p['calm']
    def gaze(s,p,f):
        """the eyes are quicker than the head: they jump to the new view first, then the head comes after and they end up straight again. Yaw and pitch against the head, degrees"""
        if not p['turns']: return np.zeros(2)
        f=(f-s.still)%s.N; T=np.zeros(3); H=np.zeros(3); last=np.zeros(3)
        for a,d,*v in p['turns']: v=np.array((list(v)+[0,0,0])[:3],float); t=(a-s.still)%s.N; T=T+(v-last)*_ease((f-(t-3))/2.5); H=H+(v-last)*_ease((f-t)/d); last=v
        return np.clip((T-H)[:2]*1.5,-13,13)
    def shut(s,p,f):
        c=0.
        for b in p['blinks']:
            t=(f-b)%s.N
            if t<len(s.SHUT)-1: i=int(t); c=max(c,s.SHUT[i]*(1-t+i)+s.SHUT[i+1]*(t-i))
        return c
    def fit(s,r,q,Z,x0,y0,blur=.0045):
        """everything about one head that stays the same: place in space of every point, how much it goes with the head, the lids"""
        h,w=q.shape; near=_near(q); D=cv2.medianBlur(Z.astype(np.float32).ravel()[near].reshape(h,w),5); D=cv2.medianBlur(D,5); c=r['lm'][0]; zc=(c-s.e)@s.F; D=np.clip(D,zc-.22,zc+.16); M=q.astype(np.float32); bl=lambda A,g:cv2.GaussianBlur(A,(0,0),g); px_=s.FL/zc; D=D.ravel()[near].reshape(h,w); D=bl(D*M,max(1.,blur*px_))/np.maximum(bl(M,max(1.,blur*px_)),1e-4)*M+D*(1-M); D=D.astype(np.float32).ravel()[near].reshape(h,w); Y,X=np.mgrid[y0:y0+h,x0:x0+w].astype(np.float64)      # the surface without its finest steps: a head that turns must not tear
        P=s.e+(s.F+s.R*((X+.5-s.W/2)/s.FL)[...,None]+s.U*((s.H/2-Y-.5)/s.FL)[...,None])*D[...,None]; a=r['lm'][2][2]+.004; g=_ease((P[...,2]-(a-.062))/.062); f=r['lm'][6]-c; f=f/np.linalg.norm(f); o=dict(P=P,g=g,c=c,f=f,s=np.cross(f,[0,0,1.]),X=X,Y=Y,lids=[],M=M,near=near,e=max(2.5,.012*px_)); o['N']=np.maximum(bl(M,o['e']),1e-4)
        if r['eye'] is None: return o
        E=r['eye'][...,0]>.5; u=s.up; n,lb,st,_=cv2.connectedComponentsWithStats(cv2.morphologyEx(E.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))); xb,yb=r['box'][:2]; z=r['px'][3][2]; mm=.001*1.*s.FL/s.k/z*u                       # one millimetre there, in fine pixels
        for j in range(1,n):
            x_,y_,w_,h_,ar=st[j]
            if ar<1.1*u*u or w_<2.2*u: continue
            C=np.arange(x_,x_+w_); q_=[np.flatnonzero(lb[:,i]==j) for i in C]; t_=np.array([v[0] for v in q_],float); b_=np.array([v[-1]+1 for v in q_],float); G=lambda v:np.polyval(np.polyfit(C-C.mean(),v,3 if w_>4*u else 2),C-C.mean()); lo=np.maximum(G(b_),G(t_)+.1); o['lids'].append(dict(C=C,u=np.minimum(G(t_),lo),l=lo,crease=8.5*mm,mm=mm,x=xb,y=yb,w=w_,h=h_))
        return o
    def blink(s,L,o,c,x0,y0,look=(0.,0.)):
        """the upper lid comes down by the share c: its skin and lashes slide over the eye, the eye under it stays"""
        if c<=.01 and np.abs(look).max()<.05: return L
        S=4; u=s.up; f_=np.asarray(o['f']); y_,p_=np.radians(look); d_=12.*((np.cos(p_)*(f_*np.cos(y_)+np.cross([0,0,1.],f_)*np.sin(y_))+np.array([0,0,np.sin(p_)]))-f_)                          # where the iris goes, millimetres
        for d in o['lids']:
            k=s.k; X0,X1=d['x']+d['C'][0]/u-2.5,d['x']+d['C'][-1]/u+2.5; Y0,Y1=d['y']+(d['u'].min()-d['crease'])/u-1.5,d['y']+d['l'].max()/u+2.5; a0,a1,b0,b1=max(int(np.floor(X0*k))-x0,0),min(int(np.ceil(X1*k))+1-x0,L.shape[1]),max(int(np.floor(Y0*k))-y0,0),min(int(np.ceil(Y1*k))+1-y0,L.shape[0])
            if a1-a0<2 or b1-b0<2: continue
            h,w=(b1-b0)*S,(a1-a0)*S; yy,xx=np.mgrid[0:h,0:w].astype(np.float32); fx=((xx+.5)/S+a0+x0)/k; fy=((yy+.5)/S+b0+y0)/k                          # places in the picture 1920 wide
            q=(fx-d['x'])*u; U_=np.interp(q,d['C'],d['u']); L_=np.interp(q,d['C'],d['l']); out=np.maximum(np.maximum(d['C'][0]-q,q-d['C'][-1]),0)/(1.4*u); fade=np.clip(1-out,0,1); L_=U_+(L_-U_)*fade; y=(fy-d['y'])*u; cr=d['crease']; uc=U_+(L_-U_)*c*.97; b=U_-cr; src=np.where(y<uc,b+(y-b)*cr/np.maximum(uc-b,1e-3),y); src=np.where(y<b,y,src)
            my=((src/u+d['y'])*k-y0-.5).astype(np.float32); q0,q1=d['C'][0],d['C'][-1]; ins=(1-np.clip(np.abs((q-(q0+q1)/2)/((q1-q0)/2)),0,1)**3)*(y>uc)*(y<L_); mx=((fx-ins*(d_@s.R)*d['mm']/u)*k-x0-.5).astype(np.float32); n=L.shape[-1]; I=np.dstack([cv2.remap(L[...,j:j+4],mx,my,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).reshape(h,w,-1) for j in range(0,n,4)]); L[b0:b1,a0:a1]=np.maximum(cv2.resize(I,(a1-a0,b1-b0),interpolation=cv2.INTER_AREA).reshape(b1-b0,a1-a0,n),0)
        return L
    def turn(s,o,A):
        """how far every point of the picture goes when the head takes this pose, pixels"""
        yaw,pit,rol=np.radians(A); v=o['P']-o['c']; g=o['g']
        def rot(v,ax,t): c,i=np.cos(t)[...,None],np.sin(t)[...,None]; return v*c+np.cross(ax,v)*i+ax*((v@ax)[...,None])*(1-c)
        v=rot(v,np.asarray(o['s']),pit*g); v=rot(v,np.asarray(o['f']),rol*g); v=rot(v,np.array([0,0,1.]),yaw*g); q=o['c']+v-s.e; z=np.maximum(q@s.F,.2); out=[]
        for A_ in(s.W/2+s.FL*(q@s.R)/z-.5-o['X'],s.H/2-s.FL*(q@s.U)/z-.5-o['Y']):                                   # beside the person the movement goes on softly
            A_=A_.astype(np.float32); E=cv2.GaussianBlur(A_*o['M'],(0,0),o['e'])/o['N']; E=np.where(o['N']>.02,E,A_.ravel()[o['near']].reshape(A_.shape)); out.append(cv2.GaussianBlur(A_*o['M']+E*(1-o['M']),(0,0),max(.7,1.1*s.k)))
        return out
def _edge(front):
    """what stands in front of a person. Its colour reaches up to two points further out than its mask, so the points of its edge (ri; ro = those outside) are taken apart by their colours: rf, rb = the nearest clean point in front and behind.
    fk = its middle; fn, fc = its points and where the picture behind it is carried on from; fi, fb = the same with one point more, for the outline of the clothes"""
    no=dict(fi=None)
    if not front.any(): return no
    c=cv2.getStructuringElement(cv2.MORPH_CROSS,(3,3)); d=lambda A:cv2.dilate(A.astype(np.uint8),c)>0; o1=d(front)&~front; o2=d(front|o1)&~front&~o1; i1=front&d(~front); mid=front&~i1; back=~front&~o1&~o2
    if not back.any(): return no
    r=np.flatnonzero((o1|o2|i1).ravel()); rf=_near(front).ravel()[r]
    if mid.any(): near=cv2.distanceTransform((~mid).astype(np.uint8),cv2.DIST_L2,5).ravel()[r]<3.6; rf=np.where(near,_near(mid).ravel()[r],rf)          # thin things have no clean middle
    m=front|o1; fi=np.flatnonzero(m.ravel()); fn=np.flatnonzero(front.ravel()); return dict(fi=fi,fb=_near(~m).ravel()[fi],fn=fn,fc=_near(~front).ravel()[fn],fk=np.flatnonzero(mid.ravel()),ri=r,ro=~front.ravel()[r],rf=rf,rb=_near(back).ravel()[r],rg=cv2.GaussianBlur(front.astype(np.float32),(0,0),.55).ravel()[r],fm=front,fx=_box(front),fw=cv2.dilate((o1|o2|i1).astype(np.uint8),np.ones((3,3),np.uint8))>0)
def _rim(q,front,e):
    """the edge of clothes and arms (ce) and for every point there the nearest one well inside (cf)"""
    K=np.ones((3,3),np.uint8); i=cv2.erode(q.astype(np.uint8),K)>0; m=(cv2.dilate(q.astype(np.uint8),K)>0)&~i&~front&(e<.05)
    if not i.any() or not m.any(): return dict(ce=None)
    return dict(ce=np.flatnonzero(m.ravel()),cf=_near(i)[m])
class Alive:
    def __init__(s,ix,Z,FL,first=20,mm=9.,seed=3,heads=None,plan=None,T=None):
        s.P=[]; H,W=ix.shape; s.H=Heads(heads,W,H,FL) if heads else None; s.plan=MOVES.get(plan,{}) if isinstance(plan,str) else plan or {}; done={}; g=np.random.default_rng(seed); ix=np.round(ix).astype(int); s.FL=FL
        one=[]
        for i in sorted(set(np.unique(ix))):                                                 # the same figure can sit in two places: every patch that hangs together at one depth is a person
            if i<first or i>400: continue
            m=ix==i; lo,hi=Z[m].min(),Z[m].max(); cut=[lo-1]+[float(v) for v in np.arange(lo+.9,hi,.9) if not (np.abs(Z[m]-v)<.12).any()]+[hi+1]
            for a_,b_ in zip(cut[:-1],cut[1:]):
                u=m&(Z>a_)&(Z<=b_); n,lb=cv2.connectedComponents(cv2.dilate(u.astype(np.uint8),np.ones((9,9),np.uint8))); one+=[(i,u&(lb==j)) for j in range(1,n)]
        for i,m in s.join(one,Z,FL):
            m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0
            if m.sum()<60*(W/640)**2: continue
            yy,xx=np.nonzero(m); z=float(np.median(Z[m])); k=FL/max(z,.3); a=mm*.001*k                      # millimetres at the head, in pixels
            if a<.15: continue
            hd=s.H.find(m,Z,0,0) if s.H else None; todo=None
            if hd is not None: todo=s.what(hd,done,z)
            p=int(min(30*W/1920+3*a,60))+(int(14*W/1920) if todo else 0); y0,y1,x0,x1=max(yy.min()-p,0),min(yy.max()+p+1,H),max(xx.min()-p,0),min(xx.max()+p+1,W); sl=np.s_[y0:y1,x0:x1]; q=m[sl]; top=yy.min(); lean=min(max(float(yy.max()-top),1.),.62*k)          # from the head down to the hips
            zn=cv2.medianBlur(Z[sl].astype(np.float32).ravel()[_near(q)].reshape(q.shape),5); lim=np.maximum(z-.12,np.where(q,0,zn)-.035).astype(np.float32); o=None; far=0.                 # the edge of a seat bends back: compared with the hair right beside it, it still lies in front
            if todo:                                                                      # how far the head gets at most
                for g_ in(.0045,.0065,.009,.0125,.017,.023):
                    o=s.H.fit(hd,q,Z[sl],x0,y0,g_); far=steep=0.
                    for v in todo['turns']: dx,dy=s.H.turn(o,(list(v[2:])+[0,0,0])[:3]); far=max(far,float(np.hypot(dx,dy).max())); steep=max(steep,max(float(np.abs(np.diff(A_,axis=i_)).max()) for A_ in(dx,dy) for i_ in(0,1)))
                    if steep<.55: break
                o['steep']=(g_,steep)
            al=None
            if o is not None and hd['out'] is not None:                                   # head and hair with their exact outline, clothes and arms with the mask of the index picture
                A_,ax,ay=hd['out']; al=np.zeros(q.shape,np.float32); u0,u1,v0,v1=max(ax,x0),min(ax+A_.shape[1],x1),max(ay,y0),min(ay+A_.shape[0],y1); al[v0-y0:v1-y0,u0-x0:u1-x0]=A_[v0-ay:v1-ay,u0-ax:u1-ax]; e=np.clip(o['g'].ravel()[_near(q)].reshape(q.shape)*4,0,1); e=cv2.GaussianBlur(e.astype(np.float32),(0,0),1.5); al=al*e+cv2.GaussianBlur(q.astype(np.float32),(0,0),.55)*(1-e); al=np.where(al<.012,0,al).astype(np.float32); q0=q; q=q|(al>.5)&(Z[sl]>lim)
            if al is None: al=cv2.GaussianBlur(q.astype(np.float32),(0,0),.55); al=np.where(al<.012,0,al).astype(np.float32); e=np.zeros(q.shape,np.float32)                  # no head known: the mask of the index picture for all of it
            me=dict(h=g.uniform(0,6.28,5),u=g.uniform(.8,1.25,5),big=g.uniform(.7,1.25),rest=(0.,0.)); me['rest']=s.way(me,(s.H.still if s.H else 60)/25.); reach=max(float(np.hypot(*s.way(me,f_/25.))) for f_ in range(0,201,2))
            r=max(int(np.ceil(a*reach+far))+2,3); K=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)); zone=cv2.dilate((q|((al>0) if al is not None else False)).astype(np.uint8),K)>0; behind=(Z[sl]>z*.55+.0*Z[sl])&(~q); front=s.things((~q)&(Z[sl]<=lim),W)&zone                        # tables, arm rests and people in front stay where they are
            kn=np.zeros(q.shape,bool)
            if T is not None: al,kn=s.pane(T[sl],al,q,front,W,e); q=q|(al>.5)&(Z[sl]>lim); front&=~q; behind&=~q
            ed=_edge(front)
            if ed['fi'] is not None: i_,j_=ed['fi'],ed['fb']; t_=e.ravel()[i_]<.05; A_=al.copy(); A_.ravel()[i_[t_]]=al.ravel()[j_[t_]]; al=A_                  # clothes and arms go on behind what stands in front of them (of the head the whole outline is known)
            wide=(al>0)|((cv2.dilate((al>0).astype(np.uint8),np.ones((3,3),np.uint8))>0)&(e>.05)); bg=~wide&~front&behind                  # on the head one point more than the outline: a last breath of light round the hair goes with it
            if not bg.any(): continue
            Y=np.mgrid[y0:y1,x0:x1][0]; w=np.clip(1-(Y-top)/lean,0,1)**1.25; s.P.append(dict(i=int(i),kn=kn,sl=sl,a=a,z=z,w=w.astype(np.float32),wo=np.flatnonzero((~q&zone).ravel()),wj=_near(q)[~q&zone],bo=np.flatnonzero(wide.ravel()),bj=_near(bg)[wide],m=cv2.GaussianBlur(q.astype(np.float32),(0,0),.55),f=cv2.GaussianBlur(cv2.dilate(front.astype(np.uint8),np.ones((2,2),np.uint8)).astype(np.float32),(0,0),.5),zone=cv2.GaussianBlur(zone.astype(np.float32),(0,0),.8),**ed,**_rim(q,front|kn,e),**s.deep(al,front,W),**me,head=o,todo=todo,x0=x0,y0=y0,near=_near(q),far=far,al=al,bw=wide,bb=_box(wide),bs=max(1.,2.4*W/1920.),fo=np.flatnonzero((front&(al>0)).ravel()) if al is not None else None,fj=_near(q&(al>.97))[front&(al>0)] if al is not None else None,**s.loose(al,q,front,W,e if al is not None else None)))
        s.P.sort(key=lambda p:-p['z'])                                                       # far people first
    def deep(s,al,front,W):
        """the points a person covers (nearly) completely, and for each the nearest one of the rim, where the ground still shows"""
        wide=al>.55; rim=(cv2.dilate(wide.astype(np.uint8),np.ones((3,3),np.uint8))>0)&~wide&~front
        if not wide.any() or not rim.any(): return dict(dn=None)
        return dict(dn=np.flatnonzero(wide.ravel()),dj=_near(rim)[wide],dm=wide,dx=_box(wide),ds=max(1.,1.6*W/1920.))
    def under(s,p,G,C,al):
        """the ground behind a person: at the rim it is seen through the hair and the soft edge (picture = person x share + ground x rest), further in it is carried on from there. So a post or a head right behind stays dark and the open window stays bright"""
        n=G.shape[-1]; w=np.maximum(1-al[...,None],.2); R=np.minimum(G,C/w)
        if n==6: r=2*int(round(4*p['ds']/1.6))+1; T=C[...,3:6]; top=1.03*cv2.dilate(T,np.ones((r,r),np.uint8)); R[...,3:6]=np.minimum(T/w,top)              # people let no light through: what comes through the panes belongs to the ground alone, so there it is known exactly
        Q=R.reshape(-1,n); Q[p['dn']]=Q[p['dj']]; s.soft(R,p['dm'],p['dx'],p['ds'])
        if n==6: R[...,3:6]=np.maximum(R[...,3:6],np.minimum(T/np.maximum(1-al[...,None],.06),top))
        return R
    def solid(s,p,D,al,n):
        """what a person adds to the picture: none of the light that comes through the panes, for people let nothing through"""
        if n==6: D[...,3:6]*=np.clip((al-.97)/.03,0,1)
        return D
    def things(s,m,W):
        """what stands in front of a person without the specks: a single hair that lies a little nearer than the head is no table and no arm rest"""
        n,lb,st,_=cv2.connectedComponentsWithStats(m.astype(np.uint8),connectivity=8); h,w=m.shape; keep=(st[:,4]>=60*(W/1920.)**2)|(st[:,0]==0)|(st[:,1]==0)|(st[:,0]+st[:,2]==w)|(st[:,1]+st[:,3]==h); keep[0]=False; return keep[lb]
    def pane(s,T,al,q,front,W,e):
        """where there is nothing but clear pane behind a person, the share of the land that is still seen tells exactly how much of a point the person covers. A frame or a post close by would count as person: there the outline stays as it was"""
        t=T.max(-1).astype(np.float32); k=W/1920.; K=lambda r:cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*int(round(r*k))+1,)*2); u=np.uint8; out=~(cv2.dilate(((al>0)|q).astype(u),K(2.5))>0)&~(cv2.dilate(front.astype(u),K(2))>0)
        hi=cv2.dilate(np.where(out,t,0),K(8)); n_=cv2.GaussianBlur(out.astype(np.float32),(0,0),3.2*k); lo=cv2.GaussianBlur((out&(t<.86*hi)).astype(np.float32),(0,0),3.2*k)/np.maximum(n_,1e-4); hom=(hi>.3)&(lo<.22)&~(cv2.dilate(front.astype(u),K(2))>0); w=(out&(t>.93*hi)).astype(np.float32); g=lambda A:cv2.GaussianBlur(A,(0,0),4.*k); b=g(w); hom&=b>1e-3
        a=np.clip((1-t/np.maximum(g(t*w)/np.maximum(b,1e-6),1e-3)-.025)/.95,0,1); hom&=np.abs(a-al)<np.where(al>0,.40,np.where(e>.5,.0,.25))              # an outline that says something quite different: a post, a frame, the edge of a seat. Of a head the whole outline is known: outside of it there is no hair
        top=cv2.dilate(np.where(out,t,0),K(14)); a=np.where(hom,np.where(a<.012,0,a),np.where(top>.3,np.minimum(al,np.clip(1.03-t/np.maximum(top,1e-3),0,1)),al)); return a.astype(np.float32),hom        # everywhere: what still lets light through cannot be covered
    def join(s,one,Z,FL):
        """a window post or a seat cuts a person in pieces: pieces of the same figure, close together and at the same distance, are one person and move as one"""
        q=[[i,m,float(np.median(Z[m])),_box(m)] for i,m in one if m.any()]; a=0
        while a<len(q):
            b=a+1
            while b<len(q):
                A,B=q[a],q[b]; k=.35*FL/max(min(A[2],B[2]),.3); u,v=A[3],B[3]
                if A[0]==B[0] and abs(A[2]-B[2])<.3 and max(u[0],v[0])-min(u[1],v[1])<k and max(u[2],v[2])-min(u[3],v[3])<k: m=A[1]|B[1]; q[a]=[A[0],m,float(np.median(Z[m])),_box(m)]; del q[b]; b=a+1
                else: b+=1
            a+=1
        return [(i,m) for i,m,_,_ in q]
    def loose(s,al,q,front,W,e):
        """places where single hairs lie over the ground: how much hair, and where the nearest full hair is"""
        no=dict(ho=None)
        if al is None: return no
        core=q&(al>.97)&~front; m=(cv2.dilate((al>0).astype(np.uint8),np.ones((3,3),np.uint8))>0)&(al<.85)&~front&(e>.05)                 # e: how far the exact outline of the head counts here; clothes have only the mask of the index picture
        if not core.any() or not m.any(): return no
        d=cv2.distanceTransform((~core).astype(np.uint8),cv2.DIST_L2,5)[m]*1920./W; k=1-(1-np.clip((al[m]-.30)/.5,0,1))*np.clip((e[m]-.05)/.7,0,1)*np.clip((d-1.3)/1.4,0,1); return dict(ho=np.flatnonzero(m.ravel()),hj=_near(core)[m],ha=al[m][:,None].astype(np.float32),hk=(k*k*(3-2*k))[:,None].astype(np.float32),core=core.astype(np.float32),hb=_box(core),ha4=_box(m),hs=max(1.,1.2*W/1920.),hr=2*max(1,int(round(4*W/1920.)))+1)
    def what(s,r,done,z):
        """what this person does: written down for those close by, thrown with dice for the others"""
        w=r['who']; k=done[w]=done.get(w,-1)+1; key=w if k==0 else f'{w}.{k}'; g=np.random.default_rng(100+17*k+sum(ord(c)*(i+3) for i,c in enumerate(w))); T=s.plan.get(key)
        if T is None:
            a=int(g.integers(78,112)); b=a+int(g.integers(45,70)); y=float(g.choice([-1,1])*g.uniform(4,7)); q=float(g.uniform(-3,2)); T=dict(turns=[(a,int(g.integers(14,24)),y,q,.25*y*float(g.uniform(-.5,1))),(b,int(g.integers(16,26)),0,0,0)],blinks=[a-2,(a+62)%175,(a+121)%175])
        T=dict(T); T.setdefault('turns',[]); T.setdefault('blinks',[]); T['h']=g.uniform(0,6.28,3); T['calm']=np.array([.7,.45,.3])*T.get('still',1.); return T
    def way(s,p,t):
        """how far the head is from its rest, in shares of the full swing: the rocking of the coach, the same for all but not quite at once, and slow moves of their own"""
        h,u=p['h'],p['u']; roll=.50*np.sin(2*np.pi*.62*t+.35*np.sin(h[0]))+.28*np.sin(2*np.pi*1.17*t+1.1+.5*np.sin(h[1])); own=.62*np.sin(2*np.pi*.125*u[2]*t+h[2])+.30*np.sin(2*np.pi*.29*u[3]*t+h[3]); up=.16*np.sin(2*np.pi*1.45*t+.4*np.sin(h[0]))+.10*np.sin(2*np.pi*.25*u[4]*t+h[4]); return (roll+own)*p['big']-p['rest'][0],up*p['big']-p['rest'][1]                     # nothing is moved in the still picture, so the large picture stays exactly as it was rendered
    def still_(s,p,t):
        """nothing of this person moves at this moment"""
        if max(abs(v) for v in s.way(p,t))>1e-6: return False
        if p['head'] is None: return True
        f=t*25.; return abs(float(np.max(np.abs(s.H.shut(p['todo'],f)))))<1e-3 and float(np.abs(np.asarray(s.H.pose(p['todo'],f),float)).max())<.01
    def soft(s,A,m,box,g):
        """smooths a filled part of the picture only within itself: no streaks, no cells, and nothing comes in from outside"""
        a,b,c,d=box; B=A[a:b,c:d]; W=m[a:b,c:d].astype(np.float32); n=A.shape[-1]; V=B*W[...,None]; V=np.dstack([cv2.GaussianBlur(V[...,j:j+4],(0,0),g).reshape(b-a,d-c,-1) for j in range(0,n,4)])/np.maximum(cv2.GaussianBlur(W,(0,0),g),1e-3)[...,None]; A[a:b,c:d]=np.where(W[...,None]>0,V,B)
    def move(s,X,t):
        X=np.atleast_3d(X).astype(np.float32).copy(); n=X.shape[-1]
        for p in s.P:
            if X.shape[1]>2600 and s.still_(p,t): continue                                  # the large still picture: at rest it stays exactly as rendered
            C0=C=X[p['sl']]; h,w=C.shape[:2]
            if p['fi'] is not None:                                                         # the picture without what stands in front. Its edge points are taken apart: share of the thing by colour where that is clear, else by the shape of the edge; the rest is what lies behind
                O=C0.reshape(-1,n); C=C0.copy(); K_=C.reshape(-1,n); co,cf,cb=O[p['ri']],O[p['rf']],O[p['rb']]; u_=cf-cb; q_=(u_*u_).sum(1); v_=np.clip(((co-cb)*u_).sum(1)/np.maximum(q_,1e-7),0,1); w_=np.exp(-((co-cb-v_[:,None]*u_)**2).sum(1)/np.maximum(q_,1e-7)/.02)*(q_>1e-6); cv=(w_*v_+(1-w_)*p['rg'])[:,None]; t_=p['ro']
                K_[p['ri'][t_]]=np.where(cv[t_]<.6,np.clip((co[t_]-cv[t_]*cf[t_])/np.maximum(1-cv[t_],.3),.5*np.minimum(co[t_],cb[t_]),1.5*np.maximum(co[t_],cb[t_])),cb[t_]); K_[p['fn']]=K_[p['fc']]; s.soft(C,p['fm'],p['fx'],p['bs'])
            L=C.copy(); F=L.reshape(-1,n); F[p['wo']]=F[p['wj']]; G=C.copy(); Q=G.reshape(-1,n); Q[p['bo']]=C.reshape(-1,n)[p['bj']]
            if p['bb'] is not None:                                                         # what the head uncovers: carried on from beside it, without streaks or cells
                s.soft(G,p['bw'],p['bb'],p['bs'])                 # smoothed only within itself: nothing from further out comes in
            # loose hair and the ground behind it share a point. The ground is what lies beside it; hair lit from behind can be brighter than the hair inside, up to about twice. What is brighter still belongs to the ground, a handle for instance
            if p['ho'] is not None:                                                         # behind loose hair the ground is still seen: picture = hair x share + ground x rest, so the ground follows from it. Towards full hair the soft fill takes over
                q0,q1,q2,q3=p['hb']; W_=p['core'][q0:q1,q2:q3]; bl=lambda A:np.dstack([cv2.GaussianBlur(A[...,j:j+4],(0,0),p['hs']).reshape(A.shape[0],A.shape[1],-1) for j in range(0,A.shape[-1],4)]) if A.ndim==3 else cv2.GaussianBlur(A,(0,0),p['hs']); hair=np.zeros_like(C); hair[q0:q1,q2:q3]=cv2.dilate(bl(C[q0:q1,q2:q3]*W_[...,None])/np.maximum(bl(W_),1e-3)[...,None]*W_[...,None],np.ones((p['hr'],p['hr']),np.uint8)).reshape(q1-q0,q3-q2,n)
                c_,f_,a_=C.reshape(-1,n)[p['ho']],hair.reshape(-1,n)[p['hj']],p['ha']; Q=G.reshape(-1,n); s_=Q[p['ho']]; f_=np.repeat(f_.reshape(len(f_),-1,3).max(-1),3,1) if n%3==0 else f_; g_=np.clip(np.maximum(s_,(c_-2.2*f_*np.maximum(a_,.06))/(1-a_)),0,1.15*np.maximum(s_,c_)); Q[p['ho']]=g_; q0,q1,q2,q3=p['ha4']; b_=bl(G[q0:q1,q2:q3]); z_=np.zeros((h,w,n),np.float32); z_[q0:q1,q2:q3]=b_; v_=.6*np.clip(a_/.3,0,1); Q[p['ho']]=Q[p['ho']]*(1-v_)+z_.reshape(-1,n)[p['ho']]*v_
            dx,dy=s.way(p,t); yy,xx=np.mgrid[0:h,0:w].astype(np.float32); sx,sy=np.float32(dx*p['a'])*p['w'],np.float32(dy*p['a'])*p['w']; mx,my=xx-sx,yy-sy; o=p['head']
            if o is not None:
                f=t*25.; c=s.H.shut(p['todo'],f); lk=s.H.gaze(p['todo'],f); A=s.H.pose(p['todo'],f); L=s.H.blink(L,o,c,p['x0'],p['y0'],lk)
                if np.abs(A).max()>.01:
                    ux,uy=s.H.turn(o,A); ux,uy=(sx+ux).astype(np.float32),(sy+uy).astype(np.float32)
                    for _ in range(12): mx,my=xx-cv2.remap(ux,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE),yy-cv2.remap(uy,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)       # from the place in the new picture back to the point that comes to lie there
            R_=None; K3=np.ones((3,3),np.uint8)
            r=lambda A,i=cv2.INTER_CUBIC:(lambda q:q if q.ndim==A.ndim else q[...,None])(np.dstack([cv2.remap(A[...,j:j+4],mx,my,i,borderMode=cv2.BORDER_REPLICATE) for j in range(0,A.shape[-1],4)]) if A.ndim==3 else cv2.remap(A,mx,my,i,borderMode=cv2.BORDER_REPLICATE))
            if p['al'] is None: a=r(p['m'],cv2.INTER_LINEAR)[...,None]; Y=np.maximum(r(L),0)*a+G*(1-a); R_=L*p['m'][...,None]+G*(1-p['m'][...,None])
            else:                                                                           # what the person adds to the picture, and how much of the ground it covers: at rest both together give exactly the old picture
                al=p['al']
                if p['ce'] is not None:                                                     # the mask knows an edge point of the clothes only as yes or no: how much of it the cloth covers follows from the colours on both sides, where they are clearly different
                    c_,f_,b_=C.reshape(-1,n)[p['ce']],C.reshape(-1,n)[p['cf']],G.reshape(-1,n)[p['ce']]; u_=f_-b_; q_=(u_*u_).sum(1); v_=np.clip(((c_-b_)*u_).sum(1)/np.maximum(q_,1e-7),0,1); w_=np.exp(-((c_-b_-v_[:,None]*u_)**2).sum(1)/np.maximum(q_,1e-7)/.02)*(q_>1e-6); al=al.copy(); al.ravel()[p['ce']]=w_*v_+(1-w_)*al.ravel()[p['ce']]
                m_=np.clip((al-.80)/.15,0,1)[...,None]; G=np.minimum(G,C/np.maximum(1-al[...,None],1e-3)) if p['dn'] is None else s.under(p,G,C,al); al=np.where(al>.5,np.maximum(al,1-((C+1e-4)/(G+1e-4)).min(-1)),al).astype(np.float32); ca=al; al=al[...,None]; B_=C if o is None else s.H.blink(C.copy(),o,c,p['x0'],p['y0'],lk); D=s.solid(p,np.maximum(B_-G*(1-al),0),al,n); V=D.reshape(-1,n); V[p['fo']]=C.reshape(-1,n)[p['fj']]*ca.ravel()[p['fo']][:,None]; Y=np.clip(r(D),np.maximum(r(cv2.erode(D,K3),cv2.INTER_NEAREST),0),r(cv2.dilate(D,K3),cv2.INTER_NEAREST))+G*(1-(am:=np.clip(r(ca),0,1).reshape(h,w))[...,None]);                  # never darker or brighter than the points around: no dark row beside a hard edge
                R_=D+G*(1-al)
            k=p['zone'][...,None]; N=C*(1-k)+Y*k
            if p['fi'] is not None:                                                         # it comes back over the moved picture; every point of its edge keeps the share it had
                N_=N.reshape(-1,n); N_[p['fk']]=O[p['fk']]; m_=N_[p['ri']]; k_=k.reshape(-1,1)[p['ri']]; o_=C.reshape(-1,n)[p['ri']]*(1-k_)+R_.reshape(-1,n)[p['ri']]*k_; N_[p['ri']]=np.clip(co+(1-cv)*(m_-o_),np.minimum(np.minimum(co,cf),m_),np.maximum(np.maximum(co,cf),m_))
            # last: single points that neither the old picture nor their surroundings know are taken out. What the person brings along stays, and at rest nothing changes
            K8=np.array([[1,1,1],[1,0,1],[1,1,1]],np.uint8); cl=lambda A:np.clip(A,cv2.erode(A,K8).reshape(A.shape),cv2.dilate(A,K8).reshape(A.shape))                 # a point that stands alone, brighter or darker than all its eight neighbours; lines and strands are none
            d0=np.abs(C0-cl(C0)).max(-1); M_=cl(N); dv=np.abs(N-M_).max(-1); od=np.maximum(cv2.dilate(d0,np.ones((5,5),np.uint8)),r(cv2.dilate(d0,K3),cv2.INTER_LINEAR).reshape(h,w)); inn=cv2.erode((am>.97).astype(np.uint8),K3)>0
            if p['fi'] is not None: inn&=~p['fw']
            bad=(dv>.08*M_.max(-1)+.001)&(dv>1.6*od)&~inn; N[bad]=M_[bad]
            X[p['sl']]=N
        return X
class Stand:
    """a person who stands somewhere in a still picture: the weight goes from one leg to the other, the head follows a little later, an arm that points sinks and rises a little. Works on the finished picture.
    box = where the person stands (x0,y0,x1,y1 at 1920 pixels width, y1 = the soles, or the seat of the chair with sit=1), tall = real height in metres, z = distance from the camera, arm = (shoulder x,y, hand x,y); T = length of the loop in seconds"""
    def __init__(s,Z,box,T,tall=1.72,arm=None,seed=1,cm=3.,ix=None,z=None,sit=0):
        H,W=Z.shape; k=W/1920.; x0,y0,x1,y1=[v*k for v in box]; p=int(12*k); s.ok=False; X0,X1,Y0,Y1=max(int(x0)-p,0),min(int(x1)+p,W),max(int(y0)-p,0),min(int(y1)+p,H); s.sl=np.s_[Y0:Y1,X0:X1]; D=Z[s.sl]; yy,xx=np.mgrid[Y0:Y1,X0:X1].astype(np.float32); h=y1-y0; w=x1-x0
        c=(yy>y0+.25*h)&(yy<y0+.55*h)&(xx>x0+.05*w)&(xx<x1-.05*w); n_,e_=np.histogram(D[c][D[c]<60],np.arange(0,60.1,.4)); zc=float(e_[np.argmax(n_)]+.2) if z is None else z; m=(np.abs(D-zc)<.55)&(xx>=x0-2)&(xx<=x1+2)&(yy<=y1)&(yy>=y0-2)
        if ix is not None: m&=ix[s.sl]!=9
        n,lb,st,_=cv2.connectedComponentsWithStats(cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8)),connectivity=8); m&=lb==1+np.argmax(st[1:,4]); m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))>0; s.m=m; s.z=zc
        r=max(3.,6*k); d=cv2.distanceTransform((~m).astype(np.uint8),cv2.DIST_L2,5); w_=np.clip(1-(d-2.5*k)/(2*r),0,1); w_=w_*w_*(3-2*w_); e=np.minimum(np.minimum(xx-X0,X1-1-xx),np.minimum(yy-Y0,Y1-1-yy)); s.w=(cv2.GaussianBlur(w_,(0,0),1.5*k)*np.clip(e/(4*k),0,1)).astype(np.float32)                    # everything right beside the person gives way softly: for so small a movement no outline has to be cut
        s.px=h/tall; s.h=np.clip((y1-yy)/h,0,1.05); s.f=(np.clip(s.h,0,1)**1.3 if sit else np.interp(s.h,[0,.08,.28,.54,.82,1.05],[0,.02,.55,1,.86,.72])).astype(np.float32); s.hd=np.clip((s.h-.855)/.05,0,1); s.xx,s.yy=(xx-X0).astype(np.float32),(yy-Y0).astype(np.float32); s.T=T; g=np.random.default_rng(seed); s.p=g.random(8)*2*np.pi; s.cm=cm; s.arm=None; s.ok=True
        if arm: a=np.array(arm,float).reshape(2,2)*k-[X0,Y0]; d=a[1]-a[0]; L=np.hypot(*d); u=((s.xx-a[0,0])*d[0]+(s.yy-a[0,1])*d[1])/L; v=np.abs(-(s.xx-a[0,0])*d[1]+(s.yy-a[0,1])*d[0])/L; s.arm=(a[0],np.clip(u/(.30*L)-.15,0,1)*np.clip(1.6-v/(.16*L),0,1))
    def shift(s,t):
        """the movement at one moment, in pixels; everything comes back to its start after T seconds"""
        w=2*np.pi*t/s.T; p=s.p; S=lambda q:np.tanh(2.6*np.sin(q+p[0])+.9*np.sin(2*q+p[1]))*.8+.2*np.sin(3*q+p[2]); a=S(w); b=S(w-.35/s.T*2*np.pi)
        dx=s.px*.01*s.cm*(a*s.f+(b-a)*.6*np.clip((s.h-.5)/.4,0,1)); dy=s.px*.006*abs(a)*s.f+s.px*.0025*np.sin(w*max(round(s.T/3.9),1)+p[3])*np.clip((s.h-.6)/.2,0,1)*np.clip((1.02-s.h)/.1,0,1); dx=dx+s.px*.012*np.sin(2*w+p[4])*np.maximum(np.sin(w+p[5]),0)*s.hd
        if s.arm is not None: r=.020*np.sin(w+p[6])+.012*np.sin(3*w+p[7]); (cx,cy),g=s.arm; dx=dx-r*(s.yy-cy)*g; dy=dy+r*(s.xx-cx)*g
        return dx.astype(np.float32),dy.astype(np.float32)
    def __call__(s,Y,t,near=None):
        """near = where something moves past in front: there nothing bends"""
        if not s.ok: return Y
        dx,dy=s.shift(t)
        if near is not None and near[s.sl].any(): q=1-cv2.GaussianBlur(cv2.dilate(near[s.sl].astype(np.uint8),np.ones((5,5),np.uint8)).astype(np.float32),(0,0),2.); dx,dy=dx*q,dy*q
        I=cv2.remap(Y[s.sl].astype(np.float32),s.xx-dx*s.w,s.yy-dy*s.w,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); Y=Y.copy(); Y[s.sl]=np.clip(I,0,255 if Y.dtype==np.uint8 else None).astype(Y.dtype); return Y
