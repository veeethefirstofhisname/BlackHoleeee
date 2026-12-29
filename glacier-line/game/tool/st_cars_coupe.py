"""the inside of the coupe: python st_cars_coupe.py [part ...] -> geo/cars_car_coupe*.npz, geo/cars_car_klara.npz.  Frame of the car: x right, y ahead, z up from the road, driver on the left"""
from st_cars_kit import *; import json
NW[0]=.0032
AT=A((-.42,-.14,.215)); SEAT=.08; EYE=A((-.42,-.05,1.06)); WC,WA,WR=A((-.42,.38,.72)),A((0,-.914,.407)),.18; REAR=(.36,-.92,.235); RSEAT=.15
C0,SC=A((0,-.25,.95)),A((.75,1.25,.43)); NG=700; RG=2.05
def raw():
    """the sheet metal and the panes of the coupe as the film has them"""
    R=B+'game/raw/cars/'; J=json.load(open(R+'index.json')); O={}
    for pl in J['places']:
        if pl[0]!='coupe_blue': continue
        k=pl[1]; z=np.load(R+J['meshes'][k]['file']); M=A(pl[2],float).reshape(3,4); v=z['v']@M[:,:3].T+M[:,3]; g,i=np.unique(np.round(v,5),axis=0,return_inverse=True); O[k.split('_blue')[0]]=(g,i.reshape(-1)[z['lv'][z['t']]])
    return O
def tomap(P): q=(P-C0)/SC; h=np.hypot(q[:,0],q[:,1]); r=np.arctan2(h,q[:,2]); f=r/np.maximum(h,1e-9); return q[:,0]*f,q[:,1]*f,np.linalg.norm(q,axis=1)
@nb.njit(cache=True)
def raster(X,Y,T,tri,G,n,R):
    for t in range(len(tri)):
        a,b,c=tri[t]; x0,y0,x1,y1,x2,y2=[(q+R)/(2*R)*(n-1) for q in(X[a],Y[a],X[b],Y[b],X[c],Y[c])]; D=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(D)<1e-9 or max(abs(x1-x0),abs(x2-x0),abs(y1-y0),abs(y2-y0))>n/4: continue
        for i in range(max(0,int(min(x0,x1,x2))),min(n-1,int(max(x0,x1,x2))+1)+1):
            for j in range(max(0,int(min(y0,y1,y2))),min(n-1,int(max(y0,y1,y2))+1)+1):
                u=((i-x0)*(y2-y0)-(x2-x0)*(j-y0))/D; v=((x1-x0)*(j-y0)-(i-x0)*(y1-y0))/D
                if u>=-.02 and v>=-.02 and u+v<=1.02:
                    z=T[a]+(T[b]-T[a])*u+(T[c]-T[a])*v
                    if z<G[i,j]: G[i,j]=z
def loops(v,t):
    e=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); s=np.sort(e,1); u,i,c=np.unique(s,axis=0,return_inverse=True,return_counts=True); e=e[c[i.reshape(-1)]==1]; n=dict(map(tuple,e)); O=[]
    while n:
        a=next(iter(n)); l=[a]; 
        while l[-1] in n: l.append(n.pop(l[-1]))
        O.append(v[l[:-1]])
    return O
@nb.njit(cache=True)
def foot2(P,V):
    """the nearest place of a line in the map"""
    o=np.empty((len(P),2))
    for i in range(len(P)):
        d=1e18
        for k in range(len(V)-1):
            ex,ey=V[k+1,0]-V[k,0],V[k+1,1]-V[k,1]; wx,wy=P[i,0]-V[k,0],P[i,1]-V[k,1]; t=min(max((wx*ex+wy*ey)/(ex*ex+ey*ey+1e-18),0.),1.); e=(wx-t*ex)**2+(wy-t*ey)**2
            if e<d: d=e; o[i,0]=V[k,0]+t*ex; o[i,1]=V[k,1]+t*ey
    return o
class Hull:
    """how far a point is inside of the body and its panes, and how far from the edge of the nearest pane"""
    def __init__(s):
        from scipy.ndimage import gaussian_filter,distance_transform_edt; O=raw(); G=np.full((NG,NG),np.inf)
        for n in('carShell','Window'): v,t=O[n]; t=t[v[t][:,:,2].min(1)>.50]; t=t[np.abs(v[t][:,:,1]+.35).max(1)<1.75]; raster(*tomap(v),t,G,NG,RG)
        bad=~np.isfinite(G)|(G>1.9); i=distance_transform_edt(bad,return_distances=False,return_indices=True); G=G[tuple(i)]; s.G=gaussian_filter(G,2.2); s.loops=[np.concatenate([l,l[:1]]) for l in loops(*O['Window'])]; s.maps=[]
        for l in s.loops: x,y,_=tomap(l); s.maps.append(np.stack([x,y],1)[:-1])
        g=s.G; s.gx,s.gy=np.gradient(g,2*RG/(NG-1)); s.even=gaussian_filter(G,6.)          # the step between pane and sheet metal crosses the grid at a slant and leaves waves of a centimetre in the map; under the cloth that covers it they showed in every light from the side
        s.ex,s.ey=np.gradient(s.even,2*RG/(NG-1))
    def look(s,F,x,y): from scipy.ndimage import map_coordinates; return map_coordinates(F,[(x+RG)/(2*RG)*(NG-1),(y+RG)/(2*RG)*(NG-1)],order=1,mode='nearest')
    def depth(s,P,even=False):
        G,a,b=(s.even,s.ex,s.ey) if even else (s.G,s.gx,s.gy); x,y,t=tomap(P); T=s.look(G,x,y); d=(T-t); q=(P-C0); l=np.linalg.norm(q,axis=1)/np.maximum(t,1e-6); g=np.hypot(s.look(a,x,y),s.look(b,x,y))/np.maximum(T,.2); return d*l/np.sqrt(1+(g*1.1)**2)
    def on(s,x,y): f=np.sinc(np.hypot(x,y)/math.pi); r=np.hypot(x,y); return C0+SC*(np.stack([x*f,y*f,np.cos(r)],1)*s.look(s.G,x,y)[:,None])          # the point of the sheet that belongs to a place of the map
    def panes(s,P):
        """negative inside of a pane. Measured along the sheet, between the feet of the points and not between the points themselves: a point 2 cm below the edge is 2 cm away from it on both sides, and the sign would jump there (teeth of one cell along every edge)"""
        x,y,_=tomap(P); F=s.on(x,y); o=np.full(len(P),9.)
        for m in s.maps: M=np.concatenate([m,m[:1]]); q=foot2(np.stack([x,y],1),M); e=np.linalg.norm(F-s.on(q[:,0],q[:,1]),axis=1); o=np.minimum(o,np.where(poly(x,y,m)<0,-e,e))
        return o
HU=None
def hull():
    global HU
    if HU is None: HU=Hull()
    return HU
def mapdepth(P): return hull().depth(P)
bow=lambda x:(np.minimum(np.abs(x),.8)/.72)**3
stack_y=lambda z:.512+(z-.70)*.16
SN=nrm((0,-.987,.158)); SR=frame(SN); CN=nrm((0,-.974,.226)); CR=frame(CN); CC=A((-.42,.617,.9015)); WM=frame(WA)
UP=[(1.02,.90),(1.02,.956),(.90,.961),(.74,.967),(.62,.960),(.578,.944),(.560,.918),(.560,.900),(.572,.872),(.60,.858),(.70,.858)]
LOW=[(1.0,.852),(.61,.852),(.586,.842),(.580,.80),(.586,.70),(.60,.60),(.628,.535),(.68,.505),(.80,.500),(.86,.505),(1.0,.56)]
STK=[(.70,.930),(.549,.930),(.5136,.710),(.500,.652),(.462,.592),(.405,.552),(.38,.40),(.70,.40)]
CON=[(.52,.60),(.43,.555),(.36,.534),(.20,.518),(-.02,.507),(-.255,.500),(-.52,.495),(-.535,.47),(-.545,.25),(.62,.25),(.62,.60)]
VENTS=[(0,(x,stack_y(.893),.893),SR,.0445,.0195) for x in(-.055,.055)]+[(1,(x,.560+.0-.060*bow(.66),.905-.03*bow(.66)),frame((-.10*np.sign(x),-1,.10)),.040,.0215) for x in(-.662,.662)]
def carve_vents(P,d,which):
    for w,c,R,a,b in VENTS:
        if w==which: q=L(P,c,R); d=smax(d,-ext(rr2(q[:,0],q[:,2],a+.0022,b+.0022,.007),q[:,1]-.012,.040,.002),.004)
    return d
def upper(P):
    x,y,z=P.T; k=bow(x); d=poly(y+.060*k,z+.030*k,UP)*.96-.004; q=L(P,(-.42,.665,.900),None); h=ext(rr2(q[:,0],q[:,2]*(1+.10*(q[:,0]/.2)**2),.206,.0915,.052),q[:,1],.120,.03); h=smax(h,-(y-(.548+.10*np.clip(.90-z,0,1)+.9*(x+.42)**2)),.012); d=smin(d,h,.045)
    q=L(P,CC-CN*-.045,CR); d=smax(d,-ext(rr2(q[:,0],q[:,2]+.001,.1735-.05*np.clip(q[:,1],-.02,.06),.0605-.03*np.clip(q[:,1],-.02,.06),.034),q[:,1],.0600,.002),.009); d=carve_vents(P,d,1)
    d=groove(d,z+.030*k-.949,.0011,.0035,.0022)*1. if False else d; d=np.where(np.abs(x)>.725,smax(d,np.abs(x)-.735,.012),d); return smax(d,-(mapdepth(P)-.007),.006)
def lower(P):
    x,y,z=P.T; k=bow(x); Y,Z=y+.060*k,z+.030*k; d=poly(Y,Z,LOW)*.97-.003; d=smax(d,-(ext(rr2(x-.415,Z-.690,.262,.098,.016),Y-.58,.05,.001)-0),.0025); d=smax(d,-(ext(rr2(x-.43,Z-.824,.292,.0185,.006),Y-.585,.03,.001)),.002)
    q=L(P,WC-WA*.16,WM); d=smax(d,-ext(rr2(q[:,0],q[:,2],.068,.062,.02),q[:,1],.10,.002),.006); g=rr2(x+.42,Z-.66,.205,.120,.03); d=groove(d,g,.0030,.006,.0035); d=smax(d,np.abs(x)-.735,.012); d=smax(d,-(np.abs(x)-.1095),.003); d=smax(d,-(upper(P)-.0016),.0016); return smax(d,-(mapdepth(P)-.01),.006)
def lid(P):
    x,y,z=P.T; k=bow(x); Y,Z=y+.060*k,z+.030*k; d=poly(Y,Z,LOW)*.97-.0035; d=smax(d,ext(rr2(x-.415,Z-.690,.2607,.0967,.015),Y-.60,.03,.001),.005); return smax(d,-ext(rr2(x-.415,Z-.757,.052,.0125,.009),Y-.575,.020,.003),.006)
def decor(P):
    x,y,z=P.T; k=bow(x); Y,Z=y+.060*k,z+.030*k; d=poly(Y,Z,LOW)*.97-.0045; return smax(d,ext(rr2(x-.43,Z-.824,.2908,.0173,.005),Y-.60,.03,.001),.003)
def stack(P):
    x,y,z=P.T; a=poly(y,z,STK); d=ext(a,x,.1075,.009); d=carve_vents(P,d,0)
    for c,h,w in((.8245,.0335,.0905),(.7515,.0290,.0905)): q=L(P,(0,stack_y(c),c),SR); d=smax(d,-ext(rr2(q[:,0],q[:,2],w+.0006,h+.0006,.003),q[:,1],.0045,.0005),.0022)
    q=L(P,(0,.515,.668),SR); d=smax(d,-ext(rr2(q[:,0],q[:,2],.083,.026,.011),q[:,1]-.02,.055,.004),.006); return smax(d,z-.930+0*x,.012)
def console(P):
    x,y,z=P.T; d=ext(poly(y,z,CON),x,.107-.006*np.clip((.52-z)/.2,0,1),.013); d=groove(d,z-.470,.0012,.004,.002)
    d=smax(d,-ext(np.hypot(x,(y-.285)*.92)-.0555,z-.525,.022,.002),.005)
    for sx in(-1,1): d=smax(d,-(np.maximum(np.hypot(x-sx*.0465,y-.135)-(.0385-.06*np.clip(.515-z,0,.07)),.448-z)),.007)
    d=smax(d,-(ext(rr2(x-.040,y+.115,.021,.125,.018),z-.51,.05,.002)),.006); d=smax(d,-(ext(rr2(x+.050,y+.10,.034,.10,.012),z-.505,.030,.003)),.006); return smax(d,-(ext(poly(y,z,STK),x,.1086,.009)),.001)
def armrest(P): x,y,z=P.T; d=box(P,(0,-.40,.543),(.101,.128,.030),.020)-.0035*np.cos(x/.101*1.5); g=rr2(x,y+.40,.078,.104,.03); return soft(d,np.where(z>.55,g,1),.0022,.0022)
def gauge_mask(P):
    q=L(P,CC-CN*-.0005,CR); x,w,z=q.T; e=rr2(x,z,.168,.0585,.030)
    for s in(-1,1): e=np.maximum(e,-(np.hypot(x-s*.088,z)-.0528))
    e=smax(e,-rr2(x,z-.0065,.0262,.0520,.006),.004); return ext(e,w,.0035,.0024)
def floor(P):
    x,y,z=P.T; a=np.abs(x); f=z-np.interp(y,[-1.3,-.70,-.62,.60,.66,.80,.90],[.33,.33,.2345,.215,.235,.44,.62]); f=f*np.interp(y,[-.75,-.62,.60,.68,.85],[.95,.95,1.,.72,.62]); f=smin(f,ext(rr2(a,z-.20,.125,.215,.05),y+.1,1.0,.02),.05); s=np.maximum(-(a-.655),z-.358); f=smin(f,smax(-(a-.655)*.95,z-.358,.02),.035); w=np.maximum((a>.45)*0-(np.hypot(y-1.40,z-.35)-.47)*-1,-(a-.50)) if False else 9; f=f-.0012*rnd(P*22,5); f=smax(f,np.maximum(a-.61,-(y+.80)),.004); return smax(f,-(z-np.where(a>.64,.242,.18)),.004)
def mat_(sx):
    def f(P):
        x,y,z=P.T; X=x-sx*.415; g=z-np.interp(y,[-.70,-.62,.60,.66,.80,.90],[.33,.2345,.215,.235,.44,.62])*1.; g=g*np.interp(y,[.58,.68],[1.,.72]); o=smax(rr2(X-sx*.0,y-.32,.212-.03*np.clip(y,0,.7),.335,.05),-9*np.ones(len(P)),.01); r=.0014*np.cos(X*TAU/.011)*(rr2(X,y-.30,.165,.27,.03)<0)*np.clip(np.cos(y*TAU/.09)*3+2.2,0,1); d=np.maximum(np.abs(g-.0052)-.0042-r*(g>.004),o); return smax(d,o,.004)
    return f
XI=curve([.33,.46,.60,.72,.80,.88,.945],[.742,.752,.757,.752,.740,.727,.716])
def door(P):
    """inner face of the door, seen from inside: how far beyond it"""
    x,y,z=P.T; a=np.abs(x); xi=XI(z)-.030*ss(y,.40,.70)*(z>.5)-.02*ss(y,.45,.70); return (xi-a)*.97
def dcut(d,P,z0,z1,k=.006):
    x,y,z=P.T; d=smax(d,z-z1,k); d=smax(d,z0-z,k); d=smax(d,y-.672,.004); d=smax(d,-(y+.432),.006); return np.maximum(d,-(mapdepth(P)-.004)) if z1>.9 else d
def door_top(P):
    x,y,z=P.T; a=np.abs(x); d=door(P)-.004; d=smin(d,box(np.stack([a,y,z],1),(.752,.12,.925),(.045,.56,.030),.026),.02); d=dcut(d,P,.8155,.962,.012); d=np.maximum(d,a-.79); q=np.stack([a,y,z],1); c=(XI(.838)-.02,.36,.850); d=smax(d,-(ext(rr2(y-.36,z-.853,.060,.0215,.014),a-c[0]-.02,.030,.004)),.007); return d
def door_mid(P): x,y,z=P.T; d=door(P)-.0055*np.clip(1-((z-.712)/.115)**4,0,1); d=soft(d,z-.712+.02*(y),.0022,.0026)*1.; return np.maximum(dcut(d,P,.6055,.8135,.010),np.abs(x)-.79)
def door_low(P):
    x,y,z=P.T; a=np.abs(x); d=door(P); p=ext(poly(y,z,[(.22,.385),(.20,.525),(-.10,.515),(-.36,.505),(-.375,.385)]),a-.735,.040,.012); d=smin(d,p,.018); d=smax(d,-ext(poly(y,z,[(.19,.40),(.185,.60),(-.345,.60),(-.355,.40)]),a-.744,.024,.008),.005)
    s=ext(np.hypot(y-.445,z-.485)-.088,a-.73,.026,.010); d=smin(d,s,.014); d=smax(d,-ext(np.hypot(y-.445,z-.485)-.0745,a-.700,.0125,.002),.003); return np.maximum(dcut(d,P,.362,.6035,.006),a-.79)
def door_arm(P):
    x,y,z=P.T; a=np.abs(x); t=z-.030*ss(y,.02,.22); d=ext(rr2(a-.745,t-.628,.070-.022*ss(y,.06,.24),.0265,.018),y+.045,.275,.018); d=smax(d,-ext(rr2(a-.708,y-.118,.0165,.056,.010),t-.655,.030,.003),.006); return soft(d,np.where(t>.63,rr2(a-.720,y+.12,.038,.135,.02),1),.002,.0018)
QX=lambda y:np.interp(y,[-1.30,-1.0,-.88,-.70,-.52,-.40],[.535,.537,.600,.655,.712,.735])
RAX=1.235
def quarter(P):
    """side of the rear bench: covers the wheel arch"""
    x,y,z=P.T; a=np.abs(x); xi=QX(y)+.030*ss(z,.80,.96)-.0*z; d=(xi-a)*.92; e=ext(rr2(y+.80,z-.655,.215,.020,.016),a-.655,.050,.014); d=smin(d,e,.03); d=groove(d,z-.815,.0013,.005,.003); d=smax(d,z-.985+.03*ss(y,-1.1,-.6),.014); d=smax(d,y+.4335,.006); d=smax(d,-(y+1.42),.004); d=np.maximum(d,-(mapdepth(P)-.004)); d=smax(d,-np.maximum(np.hypot(y+RAX,z-.335)-.400,.615-a),.004); return np.maximum(np.maximum(d,a-.80),np.where(y<-.62,.36,.20)-z)
def ceiling(P,which):
    """0: cloth of the roof, 1: covers of the front pillars, 2: rear pillars"""
    x,y,z=P.T; s=hull().depth(P,True); h=hull().panes(P); off=.0225+.004*rnd(P*3,2)*0; d=np.maximum(s-off,-(s-.0035)); d=np.maximum(d*1.,.905-z); d=smax(d,-(h+.0105),.011)
    a=(z-1.262)*.8+(y-.33)*.6 if which==1 else None; fr=.80*(y-.300)-.60*(z-1.290); re=-.75*(y+1.075)-.66*(z-1.235); g=np.maximum(fr,re)
    if which==0: d=smax(d,g+.0007,.0025); q=L(P,(0,.165,1.372)); return smax(d,-ext(rr2(q[:,0],q[:,1],.0805,.0405,.012),z-1.36,.03,.001),.003)
    d=smax(d,np.minimum(.992-z,.61-y) if which==1 else np.minimum(.992-z,y+1.235),.004); return smax(d,-(fr if which==1 else re)+.0007,.0025)
def shelf(P):
    x,y,z=P.T; a=np.abs(x); d=np.maximum(z-(1.003-.02*(y+1.2)*0+.012*ss(-y,1.2,1.7)),.95-z); d=smax(d,y+1.168,.012); d=smax(d,-(y+1.74),.004); d=np.maximum(d,-(mapdepth(P)-.004))
    e=np.hypot((x-np.sign(x)*.36)/1.5,y+1.40)*1.05-.062; return smax(d,-np.maximum(e,.999-z+.006*0+.0),.006)
def bench(P):
    x,y,z=P.T; a=np.abs(x); u=a-.335; v=u/.23; t=.383+.030*ss(y,-.95,-.66)+.030*np.clip(np.abs(v)-.45,0,1)**1.5*2.0+.006*np.cos(np.clip(u/.14,-1,1)*math.pi/2); c=np.maximum(z-t,.24-z)*.93; c=smax(c,ext(rr2(x,y+.88,.592,.262,.045),z-.3,.35,.01),.030)
    for g in(.085,-.085): c=soft(c,np.where(z>.33,u-g,1),.0026,.0085)
    c=soft(c,np.where((z>.33)&(np.abs(u)<.085),np.minimum(np.abs(y+.86),np.abs(y+.755)),1),.0026,.0075); c=soft(c,np.where(z>.30,x,1),.004,.013); return c-.0011*rnd(P*9,3)
def benchback(P):
    x,y,z=P.T; a=np.abs(x); u=a-.335; w=z-.36; s=-1.063-.175*w-.010*np.sin(np.clip(w/.62,0,1)*math.pi); f=y-s-.024*np.clip(np.abs(u/.23)-.48,0,1)**1.4*2.0*(1-ss(z,.80,.98)); t=.985+.095*np.exp(-(u/.125)**4); d=smax(f*.96,z-t,.040); d=smax(d,-(y+1.30),.01); d=smax(d,a-(.597-.02*ss(z,.8,1.)),.030); d=np.maximum(d,.34-z)
    for g in(.085,-.085): d=soft(d,np.where(y>s-.05,u-g*(1-.15*ss(z,.6,1.)),1),.0026,.0085)
    for g in(.50,.61,.72,.83): d=soft(d,np.where(np.abs(u)<.085,z-g,1),.0026,.0065)
    d=soft(d,x,.004,.013); d=soft(d,z-.945,.0026,.007); d=np.maximum(d,-(mapdepth(P)-.012)); return d-.0011*rnd(P*9,4)
# ---------------------------------------- the front seat, its zero point on the floor under the hips
def s_cush(P):
    x,y,z=P.T; a=np.abs(x); u=a/.235; t=SEAT+.004+.030*ss(y,.02,.27)+.050*np.clip((u-.60)/.40,0,1)**1.3*(1-.35*ss(y,.05,.27))+.004*np.cos(np.clip(a/.13,0,1)*math.pi/2); d=np.maximum((z-t)*.86,.018-z); d=smax(d,ext(rr2(x,y-.045,.243-.012*ss(y,.1,.3),.245,.055),z,.4,.01),.026)
    p=z>t-.03; d=soft(d,np.where(p,a-.142,1),.0026,.010); [d:=soft(d,np.where(p&(a<.142),y-g,1),.0026,.007) for g in(-.055,.015,.085,.155)]; d=soft(d,np.where(p,y-.225-.0*x,1),.0026,.007); return d-.0012*rnd(P*10,8)
BL=lambda z:-.158-.205*(z-.10)-.012*np.sin(np.clip((z-.1)/.55,0,1)*math.pi)
def s_back(P):
    x,y,z=P.T; a=np.abs(x); w=.238-.040*ss(z,.45,.72); u=a/w; f=(y-BL(z)-.062*np.clip((u-.58)/.42,0,1)**1.35*(1-.6*ss(z,.44,.66)))*.90; d=smax(f,-(y-(BL(z)-.088+.02*u**4)),.045); d=smax(d,rr2(x,z-.375,.246-.040*ss(z,.45,.72),.325,.085),.040)
    p=y>BL(z)-.04; d=soft(d,np.where(p,a-.140*(1-.12*ss(z,.4,.7)),1),.0026,.011); [d:=soft(d,np.where(p&(a<.138),z-g,1),.0026,.007) for g in(.20,.275,.35,.425,.50)]; d=soft(d,np.where(p,z-.575-.10*a*a*4,1),.0026,.008); return d-.0012*rnd(P*10,9)
def s_head(P): x,y,z=P.T; q=L(P,(0,BL(.80)-.030,.815)); d=ext(rr2(q[:,0]*(1+.25*ss(q[:,2],0,.08)),q[:,2],.128,.082,.045),q[:,1]+.35*q[:,0]**2*4*.5,.044,.030); d=soft(d,np.where(np.abs(q[:,0])<.2,q[:,1]-.012+0*x,1),.0022,.003); return d-.0009*rnd(P*12,3)
def s_shell(P): x,y,z=P.T; w=.232-.040*ss(z,.45,.72); return smax(np.abs(y-(BL(z)-.088-.010))-.010,rr2(x,z-.365,w,.300,.075),.010)*.95
def seat():
    M=Model('car_coupe_seat'); w=lambda P,n:np.clip(.75*np.exp(-((P[:,0]+.22)/.05)**2)*ss(P[:,1],-.2,.1)+.35*np.exp(-(P[:,0]/.12)**2)+.25*rnd(P*14,2)-.1,0,1)
    M.body(s_cush,(-.26,-.22,0),(.26,.31,.24),.0026,'seat',w,.00016,.012,say='cushion'); M.body(s_back,(-.26,-.42,.02),(.26,.03,.74),.0026,'seat',lambda P,n:np.clip(.6*np.exp(-((np.abs(P[:,0])-.215)/.04)**2)*np.exp(-((P[:,2]-.28)/.16)**2)+.2*rnd(P*14,3),0,1),.00016,.012,say='back'); M.body(s_head,(-.15,-.42,.70),(.15,-.20,.92),.0026,'seat',None,.00016,.01,say='head'); M.body(s_shell,(-.25,-.45,.04),(.25,-.20,.69),.003,'hard',None,.0002,say='shell')
    K=M.K; ch,bl,st,sa=M.m('chrome'),M.m('black'),M.m('steel'),M.m('satin')
    for s in(-1,1):
        K.tube(spl([(s*.055,BL(.80)-.030,.76),(s*.055,BL(.72)-.040,.70),(s*.055,BL(.66)-.044,.62)],14),.0055,14,ch); K.lathe((s*.055,BL(.70)-.040,.697),nrm((0,.18,1)),[(0,.016),(.006,.015),(.009,.011),(.009,0)],24,bl)
        K.box((s*.17,.03,.006),(.030,.56,.012),bev=.002,m=st); K.box((s*.17,.04,.016),(.040,.44,.010),bev=.002,m=bl); [K.lathe((s*.17,y,.012),(0,0,1),[(0,.008),(.005,.008),(.006,.006),(.006,0)],6,ch) for y in(-.235,.295)]
    M.body(lambda P:ext(poly(P[:,1],P[:,2],[(-.235,.028),(-.27,.10),(-.255,.150),(-.20,.155),(-.12,.105),(.24,.078),(.27,.055),(.26,.024)]),P[:,0]+.252,.010,.006),(-.27,-.29,.01),(-.235,.29,.17),.002,'hard',lambda P,n:.5+.5*rnd(P*9,1),say='side',both=True)
    K.lathe((-.262,-.215,.115),(-1,0,0),[(0,.034),(.012,.033),(.016,.028),(.016,0)],48,bl); [K.box((-.270,-.215+.031*math.cos(a),.115+.031*math.sin(a)),(.014,.004,.004),bev=.001,m=bl) for a in np.arange(24)*TAU/24]; K.box((-.268,.08,.062),(.012,.13,.018),bev=.005,m=bl); K.tube(spl([(-.17,.30,.035),(-.165,.345,.040),(0,.352,.041),(.165,.345,.040),(.17,.30,.035)],40),.006,12,bl)
    # stitches beside the seams
    def seam(f,pts,rows_=(-.0052,.0052),along=0):
        P=A(pts,float); 
        for r in rows_:
            Q=P.copy(); Q[:,along]+=r*np.sign(P[:,along]) if along==0 else r
            for _ in range(7): g=grad(f,Q,.0006); Q=Q-(ev(f,Q)/np.maximum((g**2).sum(1),.2))[:,None]*g
            M.stitch(Q,grad(f,Q,.001),'thread')
    y=np.linspace(-.14,.265,60); t=np.linspace(.13,.60,70)
    for s in(-1,1): seam(s_cush,np.stack([np.full(60,s*.142),y,np.full(60,.11)],1)); seam(s_back,np.stack([s*.140*(1-.12*ss(t,.4,.7)),BL(t)+.004,t],1))
    x=np.linspace(-.18,.18,50); seam(s_back,np.stack([x,np.full(50,BL(.58)),.575+.4*x*x],1),(-.0052,.0052),2)
    # net on the back, buckle on the inner side
    for i in range(15): u=-.16+i*.0229; K.tube(spl([(u,BL(.42)-.113,.42-.004*math.cos(u*9)),(u*1.01,BL(.30)-.120,.30),(u,BL(.17)-.112,.17)],8),.0011,5,bl)
    for i in range(10): z=.18+i*.026; K.tube(spl([(-.165,BL(z)-.112,z),(0,BL(z)-.119,z-.004),(.165,BL(z)-.112,z)],12),.0011,5,bl)
    K.tube(spl([(-.17,BL(.42)-.112,.425),(0,BL(.42)-.116,.419),(.17,BL(.42)-.112,.425)],16),.0045,10,bl); M.save()
def wheel():
    """steering wheel: turns about its own y, which points away from the driver; it stands straight ahead at zero"""
    M=Model('car_coupe_wheel'); an=lambda P:np.arctan2(P[:,0],P[:,2])
    def rim(P):
        a=np.abs(an(P)); r=np.hypot(P[:,0],P[:,2])-WR; b=np.exp(-((a-1.02)/.16)**2); e=np.hypot(r/(1+.10*b),(P[:,1]+.0012*b)/1.12)-.0150-.0012*b; d=e*.95
        for g in(1.36,1.86,2.72): d=soft(d,(a-g)*WR,.0012,.0016)
        return soft(d,np.where(r<0,P[:,1]-.002,1),.0010,.0012)
    M.body(rim,(-.20,-.02,-.20),(.20,.021,.20),.0019,'leather',lambda P,n:np.clip(.95*np.exp(-((an(P)+.95)/.42)**2)+.45*np.exp(-((an(P)-1.0)/.3)**2)-.35*np.clip(n[:,1],0,1)+.18*rnd(P*30,2),0,1),.00009,.005,say='rim')
    for s in(-.0036,.0036): t=np.linspace(-math.pi,math.pi,361); M.stitch(np.stack([(WR-.0148)*np.sin(t),.002+s+0*t,(WR-.0148)*np.cos(t)],1),np.stack([-np.sin(t),0*t,-np.cos(t)],1),step=.0068,long=.0050)
    t=np.linspace(-math.pi,math.pi,361); M.K.tube(np.stack([(WR-.0140)*np.sin(t[:-1]),.002+0*t[:-1],(WR-.0140)*np.cos(t[:-1])],1),.0007,5,M.m('black'),close=True)
    hub=[(-.066,.040),(.066,.040),(.070,.012),(.058,-.036),(.034,-.060),(-.034,-.060),(-.058,-.036),(-.070,.012)]
    def pad(P): x,y,z=P.T; d=ext(poly(x,z,hub)-.012,y-.030,.026+.0045*np.clip(1-(x*x+z*z)/.006,0,1),.011); return groove(d,poly(x,z,hub)-.0005,.0012,.003,.002)
    M.body(pad,(-.09,-.01,-.08),(.09,.062,.06),.0018,'soft',None,.0001,.005,say='pad')
    def spokes(P):
        x,y,z=P.T; a=np.abs(x); Y=y-.021+.017*ss(np.hypot(x,z),.09,.172); d=ext(poly(a,z,[(.055,.024),(.110,.022),(.176,.030),(.176,-.004),(.110,-.016),(.050,-.030)]),Y,.0085,.004); e=ext(poly(a,z,[(-.01,-.05),(.026,-.055),(.018,-.110),(.022,-.176),(-.01,-.176)]),Y,.0075,.004); d=np.minimum(d,e); d=np.maximum(d,np.hypot(x,z)-.1705); return smax(d,-ext(rr2(a-.103,z-.004,.0205,.0125,.006),Y+.010,.0065,.001),.0015)
    M.body(spokes,(-.18,-.02,-.18),(.18,.036,.05),.0018,'hard',lambda P,n:.4*np.exp(-((np.abs(P[:,0])-.15)/.02)**2),.0001,.005,say='spokes'); M.body(lambda P:(lambda a,Y:ext(np.maximum(np.maximum(poly(a,P[:,2],[(.076,.0),(.126,.0065),(.166,.020),(.166,.006),(.126,-.0095),(.076,-.019)]),-(rr2(a-.103,P[:,2]-.004,.0225,.0145,.007))),-9),Y,.0098,.0012))(np.abs(P[:,0]),P[:,1]-.021+.017*ss(np.hypot(P[:,0],P[:,2]),.09,.172)),(-.17,-.02,-.03),(.17,.034,.03),.0012,'satin',None,.00008,.004,say='inlays')
    K=M.K; bl=M.m('black')
    for s in(-1,1):
        for z in(.0095,-.0025): K.box((s*.103,.0165-.0045,z+.0005),(.0365,.009,.0108),bev=.0016,m=bl)
        for i,(x,z) in enumerate(((.094,.010),(.112,.010),(.094,-.002),(.112,-.002))): c=(200+i*160,1)
    K.lathe((0,.058,0),(0,1,0),[(-.02,.050),(.01,.052),(.050,.050),(.050,0)],48,bl); F=frame((0,-1,0)); M.pic((0,-.0006,-.030),F,.034,.0058,((800-130)/2048,(1850-20)/2048,(800+130)/2048,(1850+20)/2048),'print_coupe_plain',off=.0002)
    for s in(-1,1):
        for j,(dx,z,u) in enumerate(((-.009,.0095,'9'),(.009,.0095,'6'),(-.009,-.0025,'7'),(.009,-.0025,'8'))): i=int(u); M.pic((s*.103+dx,.0074,z+.0005),F,.0062,.0062,((1330+(i%4)*180-70)/2048,(860+(i//4)*180-70)/2048,(1330+(i%4)*180+70)/2048,(860+(i//4)*180+70)/2048),'print_coupe_plain',off=.0002)
    M.save()
def needle(name,l,tail,w,hubr,col='needle',hubm='black'):
    M=Model(name); K=M.K; c=M.m(col); h=M.m(hubm); y=-.0022; K.add([(-w,y,-tail),(w,y,-tail),(w*.9,y,l*.72),(w*.28,y,l),(-w*.28,y,l),(-w*.9,y,l*.72),(0,y-.0007,-tail),(0,y-.0007,l*.72),(0,y-.0004,l)],[[0,6,7,5],[6,1,2,7],[5,7,8,4],[7,2,3,8]],c); K.add([(-w,y,-tail),(w,y,-tail),(w*.9,y,l*.72),(w*.28,y,l),(-w*.28,y,l),(-w*.9,y,l*.72)],[[0,5,2,1],[5,4,3,2]],c); K.lathe((0,0,0),(0,-1,0),[(0,hubr),(.0048,hubr*.97),(.0062,hubr*.86),(.0066,hubr*.5),(.0066,0)],40,h); M.save()
def pedals():
    """hanging pedals; zero point on their axle, a positive pitch presses them"""
    for n,w,h_,rib in(('clutch',.034,.027,1),('brake',.036,.027,1),('gas',.020,.056,0)):
        M=Model('car_coupe_'+n); K=M.K; st,ru=M.m('steel'),M.m('rubber'); pz=-.255 if n!='gas' else -.250; c=A((0,-.050,pz)); R=frame(nrm((0,-.86,.51))); K.cyl((-.03,0,0),(.03,0,0),.011,20,m=st); a=spl([(0,0,0),(0,.012,-.10),(0,-.012,-.19),(0,-.040,pz)],16)
        for i in range(15): d=a[i+1]-a[i]; e=nrm(d); K.box((a[i]+a[i+1])/2,(.010,.026,np.linalg.norm(d)*1.12),np.stack([[1,0,0],np.cross(e,[1,0,0]),e],1),bev=.001,m=st)
        def f(P,c=c,R=R,w=w,h_=h_,rib=rib):
            q=L(P,c,R); e=rr2(q[:,0],q[:,2],w,h_,.008); Y=q[:,1]-.6*q[:,2]**2*(1 if rib==0 else 0); g=np.maximum(e+.006,-9); return smax(np.maximum(e,np.abs(Y)-.0065)-0*g,-(Y+.0065-.0022*np.clip(np.cos(q[:,2]*TAU/.0095)*2+.4,0,1)*(g<0)),.0015)
        M.body(f,c-.075,c+.075,.0014,'rubber',lambda P,n:np.clip(1.1*np.exp(-(((P[:,0]+.006)/(w*.6))**2+((P[:,2]-pz)/(h_*.7))**2))+.3*rnd(P*60,1),0,1),.0001,.004,say='pad'); K.box(c+R[:,1]*.010,(w*1.7,.005,h_*1.7),R,bev=.001,m=st); M.save()
def lever():
    M=Model('car_coupe_lever'); K=M.K                                                       # zero point: the ball below the boot (0,.285,.470)
    def boot(P):
        x,y,z=P.T; a=np.arctan2(x,y); t=np.clip((z-.046)/.080,0,1); r=.050*(1-t)**1.25+.0125; f=(.0050*np.sin(a*5+1.+7*t)+.0028*np.sin(a*9+3*t))*np.sin(np.clip(t,0,1)*math.pi)**.8-.0045*np.sin(t*3.2*TAU+.8*np.sin(a*2))*(t>.12)*np.sin(np.clip(t,0,1)*math.pi); d=(np.hypot(x,(y)*.94)-r-f)*.62; return smax(smax(d,z-.128,.004),.040-z,.004)
    M.body(boot,(-.066,-.07,.036),(.066,.07,.132),.0016,'soft',lambda P,n:np.clip(.4*rnd(P*30,2)+.25,0,1),.0001,.006,say='boot')
    def ring(P): x,y,z=P.T; e=np.hypot(x,y*.92); return np.maximum(np.abs(e-.0565)-.0055,np.abs(z-.0515+.10*(e-.0565))-.0035)-.0008
    M.body(ring,(-.07,-.075,.04),(.07,.075,.06),.0012,'satin',None,.00008,say='ring')
    def kn(P): q=L(P,(0,-.002,.196)); r=np.linalg.norm(q*[1.,.96,.84],axis=1)-.0238; d=smin(r,caps(P,(0,0,.128),(0,-.001,.18),.0125,.0155),.016); return groove(d,P[:,2]-.158,.0010,.0016,.0012)
    M.body(kn,(-.03,-.032,.115),(.03,.03,.232),.0012,'leather',lambda P,n:np.clip(.5+.5*n[:,2]+.2*rnd(P*40,2),0,1)*(P[:,2]>.158),.00008,.004,say='knob'); K.lathe((0,-.002,.196+.0268),nrm((0,-.12,1)),[(0,.0142),(.0014,.0138),(.0020,.0128),(.0016,.0126),(.0016,0)],48,M.m('satin')); T=nrm((0,-.12,1)); u=nrm(A((0,1,0))-T*T[1]); M.disc(A((0,-.002,.196+.0268))+T*.0017,np.stack([[1,0,0],-T,u],1),.0125,(1440/2048,1620/2048),(330/2048,330/2048),'print_coupe_plain',off=.0002); M.save()
def mirror():
    """inside mirror, zero point its middle; the glass alone is story/car_mirror_glass, so that it can become a real mirror"""
    M=Model('car_mirror'); f=lambda P:ext(rr2(P[:,0],P[:,2]-.10*P[:,0]**2*0,.122-.05*(P[:,2]+.03),.0325,.024),P[:,1]-.010-.10*(P[:,0]**2),.0165,.011); M.body(lambda P:smax(f(P),-ext(rr2(P[:,0],P[:,2],.1165-.05*(P[:,2]+.03),.0275,.019),P[:,1]+.006,.0040,.0008),.0015),(-.13,-.012,-.036),(.13,.032,.036),.0016,'soft',None,.0001,say='housing'); K=M.K; bl=M.m('black'); K.box((0,-.006,-.0345),(.022,.006,.010),bev=.002,m=bl); K.lathe((0,.026,.004),(0,1,0),[(0,.013),(.010,.012),(.014,.009),(.014,0)],24,bl); M.save()
    G=Model('car_mirror_glass'); t=np.linspace(0,TAU,97)[:-1]; from math import copysign; hx,hz,r=.1163,.0273,.019; P=[]; 
    for cx,cz,a0 in((hx-r,hz-r,0),(-hx+r,hz-r,90),(-hx+r,-hz+r,180),(hx-r,-hz+r,270)): P+=[(cx+r*math.cos(math.radians(a)),cz+r*math.sin(math.radians(a))) for a in np.linspace(a0,a0+90,12)]
    P=A(P); P[:,0]*=1-.05*(P[:,1]+.03)/hx; n=len(P); v=np.concatenate([[(0,-.0030,0)],np.stack([P[:,0],np.full(n,-.0030),P[:,1]],1)]); i=np.arange(n); G.flat.append((v,np.stack([np.zeros(n,int),1+(i+1)%n,1+i,1+i],1),np.concatenate([[[.5,.5]],P*4+.5]),G.m('mirror'))); G.save()
def dials():
    """everything printed or lit: by day car_coupe_dials, with the lamps on car_coupe_dials_lit"""
    M=Model('car_coupe_dials'); k=6.2; p='print_coupe'; U=lambda cx,cy,w,h:((cx-w/2)/2048,(cy-h/2)/2048,(cx+w/2)/2048,(cy+h/2)/2048); M.pic(CC-CN*.0055,CR,2046/k/1000,716/k/1000,U(1024,360,2046,716),p,off=0)
    c=A((0,stack_y(.8245),.8245)); M.pic(c,SR,.180,.066,U(600,1010,180*k,66*k),p,off=-.0026); c=A((0,stack_y(.7515),.7515)); M.pic(c,SR,.180,.058,U(600,1460,180*k,58*k),p,off=-.0026)
    I=lambda i:U(1330+(i%4)*180,860+(i//4)*180,150,150); M.pic(A((0,stack_y(.893),.893))-0*SN,SR,.0115,.0115,I(0),p,off=.0033); [M.pic(A((x,stack_y(.7515-.0195),.7515-.0195)),SR,.0088,.0088,I(i),p,off=.0022) for x,i in((-.029,2),(.029,11))]
    R=frame((0,-1,.10)); M.pic((-.664,.5255,.802),R,.010,.010,I(5),p,off=.0); M.save(); a=dict(np.load(B+'geo/cars_car_coupe_dials.npz')); a['mats']=np.array([m+'_lit' for m in a['mats']]); np.savez(B+'geo/cars_car_coupe_dials_lit.npz',**a)
def car():
    M=Model('car_coupe'); hull(); K=M.K; bl,sa,ch,st,ru,gl=[M.m(n) for n in('black','satin','chrome','steel','rubber','gloss')]; lo,hi=(-.745,.45,.84),(.745,1.03,1.0)
    M.body(upper,lo,hi,.0025,'soft',lambda P,n:np.clip(.35*rnd(P*7,3)-.05,0,1)*(P[:,1]<.60),.00013,.007,say='dash pad'); M.body(lower,(-.745,.46,.49),(.745,1.01,.86),.0028,'hard',lambda P,n:np.clip(.5*rnd(P*11,3)*np.exp(-((P[:,2]-.56)/.08)**2),0,1),.00013,say='dash low'); M.body(lid,(.14,.48,.585),(.69,.64,.795),.0024,'hard',None,.00011,say='glove box'); M.body(decor,(.13,.47,.795),(.73,.64,.846),.0018,'satin',lambda P,n:np.clip(rnd(P*30,3),0,1)*.6,.00008,say='decor')
    M.body(stack,(-.112,.37,.545),(.112,.71,.935),.0021,'hard',lambda P,n:np.clip(.6*np.exp(-((P[:,2]-.68)/.03)**2)*rnd(P*30,3),0,1),.0001,say='stack'); M.body(console,(-.112,-.55,.30),(.112,.56,.60),.0024,'hard',lambda P,n:np.clip(.8*np.clip(n[:,2],0,1)*np.exp(-((P[:,0]-.03)/.06)**2)*(rnd(P*16,3)+.2),0,1),.00011,say='console'); M.body(armrest,(-.11,-.54,.50),(.11,-.26,.59),.0022,'leather',lambda P,n:np.clip(n[:,2],0,1)*np.exp(-((P[:,1]+.33)/.07)**2)*.8,.0001,say='arm rest'); M.body(gauge_mask,CC-(.18,.03,.07),CC+(.18,.03,.07),.0014,'gloss',None,.00007,.004,say='mask')
    # instrument rings
    for s in(-1,1): c=CC+CR[:,0]*s*.088; K.lathe(c-CN*.0050,CN,[(0,.0530),(.0080,.0528),(.0092,.0520),(.0088,.0508),(.0,.0495)],128,sa)
    # vents
    for w,c,R,a,b in VENTS:
        c=A(c); q=lambda x,y,z:c+R@A((x,y,z)); O=[]
        for X,Z,r in((a+.0016,b+.0016,.0085),): 
            for cx,cz,a0 in((X-r,Z-r,0),(-X+r,Z-r,90),(-X+r,-Z+r,180),(X-r,-Z+r,270)): O+=[(cx+r*math.cos(math.radians(t)),cz+r*math.sin(math.radians(t))) for t in np.linspace(a0,a0+90,9)]
        O=A(O); n=len(O); rings=[(1.0,.030),(1.0,.0000),(1.0,-.0022),(.985,-.0032),(.955,-.0030),(.945,-.0005),(.94,.030)]; V=np.concatenate([[q(x*(1 if i<3 else f),y,z*(1 if i<3 else 1-(1-f)*a/b)) for x,z in O] for i,(f,y) in enumerate(rings)]); i=np.arange(n); Q=np.concatenate([np.stack([j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i],1) for j in range(len(rings)-1)]); K.add(V,Q,sa)
        for j in range(4): z=(j-1.5)*b*.47; T=np.stack([R[:,0],R[:,1]*math.cos(.30)-R[:,2]*math.sin(.30),R[:,2]*math.cos(.30)+R[:,1]*math.sin(.30)],1); slat(K,q(0,.0085,z),T,a*1.88,.0135,.0021,bl)
        for j in range(7): slat(K,q((j-3)*a*.265,.0225,0),np.stack([R[:,2],R[:,1],-R[:,0]],1),b*1.95,.012,.0016,bl)
        K.box(q(0,.0040,-.5*b*.47),(.011,.011,.0068),R,bev=.0018,m=bl); K.box(q(0,.034,0),(a*2.05,.002,b*2.05),R,m=bl)
    # hazard button, buttons and knobs of the stack
    pl=lambda x,z,y=0.:A((x,stack_y(z),z))+SR[:,1]*y+0.; K.box(pl(0,.893),(.0165,.006,.030),SR,bev=.0014,m=bl)
    for z,h,w in((.8245,.0330,.0900),(.7515,.0285,.0900)): K.box(pl(0,z,.0040),(2*w,.0028,2*h),SR,bev=.0006,m=gl)
    for i in range(6): K.box(pl(-.045+i*.018,.8245-.0232,.0004),(.0156,.0040,.0100),SR,bev=.0011,m=bl)
    for s in(-1,1): knob(K,pl(s*.0715,.8290,.0026),SN,.0135,.0150,bl,40,sa); K.box(pl(s*.0715,.8245-.0232,.0006),(.022,.0036,.0090),SR,bev=.001,m=bl)
    for x,a in((-.058,-.6),(0,.5),(.058,.2)): F=SR@A([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]]); knob(K,pl(x,.7515,.0026),SN,.0178,.0175,bl,48,sa,F); K.lathe(pl(x,.7515,.0026)+SN*.0172,SN,[(0,.0158),(.0014,.0154),(.0016,.0140),(.0008,.0136)],64,sa)
    for x in(-.029,.029): K.box(pl(x,.7515-.0195,.0004),(.0125,.0040,.0110),SR,bev=.001,m=bl)
    # tray: socket and coins
    K.lathe((-.052,.560,.660),(0,-1,.1),[(0,.0145),(.006,.0145),(.007,.0125),(-.012,.0108),(-.012,0)],32,sa); [K.lathe((x,y,.6432),(0,0,1),[(0,r),(.0018,r),(.0020,r*.92),(.0017,r*.88),(.0017,0)],40,c) for x,y,r,c in((.030,.540,.0118,sa),(.046,.552,.0105,M.m('brass')),(.018,.556,.0095,sa))]
    # glove box handle, light switch, bonnet lever
    k=bow(.415); K.box((.415,.5805-.060*k,.757-.03*k),(.096,.0045,.0135),frame((0,-1,-.12)),bev=.0018,m=bl); R=frame((0,-1,.10)); knob(K,(-.664,.534,.802),(0,-1,.10),.0165,.0085,bl,0,None); K.lathe((-.664,.5365,.8015),(0,-1,.1),[(0,.0225),(.002,.0225),(.0034,.0212),(.0034,.017)],56,sa); K.box((-.60,.590,.548),(.050,.018,.022),frame((0,-1,-.3)),bev=.004,m=bl)
    # column with stalks and key
    ax=-WA; q=lambda u,v,w:WC+WM@A((u,v,w)); Y0=.128
    def column(P): u,v,w=L(P,WC,WM).T; d=ext(rr2(u,w+.010,.046-.010*ss(v,.06,.2),.048-.012*ss(v,.06,.2),.020),v-.155,.085,.010); return groove(d,w+.006,.0012,.004,.002)
    M.body(column,WC-(.08,-.02,.20),WC+(.08,.27,.06),.0022,'hard',None,.0001,say='column')
    for s in(-1,1):
        def stalk(P,s=s): a=caps(P,q(s*.035,.096,.012),q(s*.150,.088,.030),.0060,.0082); e=q(s*.150,.088,.030)-q(s*.10,.0915,.0222); return groove(groove(a,(P-q(s*.118,.090,.025))@nrm(e),.0010,.0012,.001),(P-q(s*.136,.089,.028))@nrm(e),.0010,.0012,.001)
        M.body(stalk,np.minimum(q(s*.03,.07,-.01),q(s*.165,.11,.05))-.012,np.maximum(q(s*.03,.07,-.01),q(s*.165,.11,.05))+.012,.0013,'black',lambda P,n:.5*np.clip(rnd(P*40,1),0,1),.00008,.004,say='stalk')
    kc=q(.047,.125,-.012); kd=nrm(WM@A((1.,-.42,.05))); K.lathe(kc-kd*.006,kd,[(0,.0165),(.010,.0165),(.013,.014),(.013,.004),(.010,0)],40,sa); F=np.stack([WM[:,2],kd,np.cross(WM[:,2],kd)],1); K.box(kc+kd*.016,(.0085,.026,.0022),F,bev=.0004,m=st); K.box(kc+kd*.040,(.020,.030,.0075),F,bev=.003,m=bl); r0=kc+kd*.052; K.tube([r0+F[:,1]*.006*math.sin(t)+A((0,0,-1.))*(.009-.009*math.cos(t)) for t in np.linspace(0,TAU,25)[:-1]],.0009,6,st,close=True); K.box(r0+A((0,-.001,-.040)),(.0035,.024,.046),np.eye(3),bev=.0015,m=M.m('leather'))
    # ---- floor, mats, sills
    M.body(floor,(-.80,-1.05,.17),(.80,.90,.62),.0045,'carpet',lambda P,n:np.clip(.6*np.exp(-((P[:,1]-.45)/.2)**2)*rnd(P*8,3)+.2*rnd(P*30,4),0,1),.0004,.02,say='carpet')
    for s in(-1,1): M.body(mat_(s),(s*.415-.225,-.03,.205),(s*.415+.225,.68,.28),.0022,'mat',lambda P,n:np.clip(1.2*np.exp(-(((P[:,0]-s*.40-.09*(s<0))/.09)**2+((P[:,1]-.46)/.10)**2))+.35*rnd(P*15,4),0,1),.00016,.006,say='mat')
    for s in(-1,1): K.box((s*.695,.12,.3600),(.052,.98,.0024),bev=.0009,m=sa); [K.box((s*.695+u,.12,.3614),(.0022,.94,.0010),bev=.0003,m=bl) for u in(-.012,-.004,.004,.012)]; K.tube(spl([(s*.735,y,.366) for y in(-.42,0,.62)],30),.0075,10,ru)
    # ---- doors
    w=lambda P,n:np.clip(.55*np.exp(-((P[:,2]-.65)/.02)**2)*(rnd(P*14,3)+.5),0,1); hx=.60
    def sill(y): u=np.linspace(.6,.9,1201); k=np.nonzero(mapdepth(np.stack([u,np.full(1201,y),np.full(1201,.958)],1))<.009)[0]; return u[k[0]]
    ys=np.r_[np.linspace(-1.19,.58,60)]; xs=np.array([sill(y) for y in ys]); [K.tube(np.stack([s*(xs-.004),ys,np.full(60,.9585)],1),.0078,12,M.m('rubber')) for s in(-1,1)]; [K.tube(np.stack([s*(xs-.0125),ys,np.full(60,.9560)],1),.0052,10,M.m('rubber')) for s in(-1,1)]
    M.body(door_top,(.60,-.44,.80),(.80,.68,.97),.0026,'soft',None,.00013,both=True,say='door top'); M.body(door_mid,(.64,-.44,.60),(.80,.68,.82),.0026,'seat',None,.00014,both=True,say='door middle'); M.body(door_low,(.66,-.44,.355),(.80,.68,.61),.0028,'hard',lambda P,n:np.clip(1.2*np.exp(-((P[:,2]-.40)/.05)**2)*rnd(P*13,3),0,1),.00014,both=True,say='door low'); M.body(door_arm,(.66,-.34,.59),(.82,.25,.70),.0024,'leather',w,.00012,both=True,say='door arm')
    for s in(-1,1):
        x=lambda a:s*a; K.lathe((x(.7105),.445,.485),(s*-1.,0,0),[(0,.0742),(.0035,.0735),(.0045,.070),(.0050,.040),(.0052,0)],72,M.m('holes')); K.lathe((x(.7150),.445,.485),(s*-1.,0,0),[(0,.0752),(.0072,.0750),(.0086,.0735),(.0070,.0722)],72,sa)
        c=A((x(.737),.36,.853)); K.box(c+(x(.012),0,0),(.004,.118,.040),bev=.001,m=bl); K.tube(spl([c+(x(-.002),.046,.0),c+(x(-.0075),.020,.001),c+(x(-.0085),-.020,.001),c+(x(-.0065),-.044,0)],20),np.interp(np.linspace(0,1,20),[0,.2,1],[.0085,.0062,.0070]),16,ch)
        K.box((x(.708),.118,.650+.013),(.031,.110,.006),frame((0,0,1),(0,1,0))@np.eye(3) if False else np.eye(3),bev=.002,m=gl)
        for j,(yy,l) in enumerate(((.142,.026),(.108,.026)) if s<0 else ((.128,.028),)): K.box((x(.708),yy,.6685),(.021,l,.0065),A([[1,0,0],[0,.985,.17],[0,-.17,.985]]),bev=.0022,m=bl)
        K.lathe((x(.750),.28,.957),(0,0,1),[(-.004,.0075),(.001,.0075),(.002,.006),(.002,.0036),(.018,.0036),(.022,.0028),(.0235,0)],20,bl)
        P=np.stack([np.full(60,x(.80)),np.linspace(-.40,.64,60),np.full(60,.8155+.006)],1); g=lambda P:door_top(P); X=np.linspace(-.40,.62,70); Pz=np.stack([s*(XI(.823)-.030*ss(X,.40,.70)-.02*ss(X,.45,.70)-.0045),X,np.full(70,.8235)],1); M.stitch(Pz,np.tile([-s*1.,0,0],(70,1)))
        K.box((x(.7545),.66,.93),(.012,.06,.05),bev=.004,m=bl) if False else None
        K.tube(np.stack([np.full(30,x(.7355)),np.linspace(-.41,.62,30),np.full(30,.960)],1),.0055,8,ru)
    # ---- behind: sides, bench, shelf
    M.body(quarter,(.49,-1.43,.21),(.80,-.43,1.0),.0036,'hard',None,.0002,both=True,say='quarter'); M.body(bench,(-.60,-1.15,.23),(.60,-.60,.50),.0034,'seat',lambda P,n:np.clip(.3*rnd(P*12,2),0,1),.0002,.012,say='bench'); M.body(benchback,(-.60,-1.31,.33),(.60,-.98,1.09),.0036,'seat',None,.0002,.012,say='bench back'); M.body(shelf,(-.78,-1.75,.94),(.78,-1.15,1.03),.0032,'felt',None,.0002,say='shelf')
    for s in(-1,1): t=np.linspace(0,TAU,65); K.add(np.concatenate([[[s*.36,-1.40,1.0005]],np.stack([s*.36+.087*np.cos(t[:-1]),-1.40+.058*np.sin(t[:-1]),np.full(64,1.0005)],1)]),np.stack([np.zeros(64,int),1+np.arange(64),1+(np.arange(64)+1)%64,1+(np.arange(64)+1)%64],1),M.m('holes'))
    # ---- roof
    for w_,n_,a,b in((0,'headliner',(-.76,-1.22,1.10),(.76,.42,1.43)),(1,'pillar',(.45,.15,.90),(.80,.78,1.36)),(2,'pillar',(.45,-1.80,.90),(.80,-.98,1.33))): M.body(lambda P:ceiling(P,w_),a,b,.0024 if w_ else .0032,n_,None,.00012 if w_ else .00018,.012,both=w_>0,say='roof %d'%w_)
    zr=lambda x,y:float(brent_z(x,y)); lamp=A((0,.165,zr(0,.165)-.0235)); rn=nrm((0,.13*0-.10,-1)); K.box(lamp+(0,0,.0125),(.170,.004,.088),frame(rn,(0,1,0)),m=M.m('pillar')); K.box(lamp+(0,0,.004),(.158,.014,.078),frame(rn,(0,1,0)),bev=.004,m=M.m('pillar')); K.box(lamp+(0,.006,-.003),(.074,.008,.050),frame(rn,(0,1,0)),bev=.003,m=M.m('lens')); [K.box(lamp+(x,.004,-.003),(.022,.007,.030),frame(rn,(0,1,0)),bev=.002,m=bl) for x in(-.058,.058)]
    for s in(-1,1):                                                                        # sun visors, folded up
        z0,z1=zr(s*.36,.265),zr(s*.36,.115); c=A((s*.36,.19,(z0+z1)/2-.036)); e=nrm((0,.15,z0-z1)); n=np.cross([1.,0,0],e); R=np.stack([[1.,0,0],e,n],1); M.body(lambda P:(lambda q:soft(ext(rr2(q[:,0],q[:,1],.172,.074,.022),q[:,2]+.25*q[:,0]**2,.0085,.0065),rr2(q[:,0],q[:,1],.164,.066,.018),.0015,.0014))(L(P,c,R)),c-(.18,.085,.035),c+(.18,.085,.035),.0022,'headliner',lambda P,n:.25*np.clip(rnd(P*14,2),0,1),.00012,both=False,say='visor'); K.tube(spl([c+R@A((s*.150,.066,.0)),c+R@A((s*.185,.070,.004)),c+R@A((s*.200,.070,.026))],14),.0045,12,bl); K.lathe(c+R@A((-s*.150,.066,.022)),-R[:,2],[(0,.011),(.012,.009),(.020,.007),(.020,0)],20,bl)
    y=np.linspace(-.13,.13,24); hz=[zr(.55,-.45+q) for q in y]; K.tube(np.stack([.565+0*y,-.45+y,A(hz)-.026-.030*np.sin(np.linspace(0,1,24)*math.pi)**.5],1),.0085,14,M.m('pillar'))
    # ---- mirror foot on the screen, belts
    g=A((0,.417,zr(0,.417)-.004)); K.lathe(g,nrm((0,-.43,-.9)),[(0,.019),(.004,.019),(.012,.013),(.016,.0075),(.016,0)],28,bl); K.tube(spl([g+(0,-.006,-.012),g+(0,-.018,-.022),(0,.388,1.238)],14),.0062,12,bl)
    for s in(-1,1):
        belt(M,[(s*.668,-.545,.905),(s*.655,-.485,.895),(s*.660,-.40,.74),(s*.672,-.37,.52),(s*.680,-.36,.385)],.0235,[(0,-.3,1),(0,-1,.7),(-s*.8,-.8,.2),(-s*1,-.4,0),(-s*1,-.2,0)]); K.box((s*.672,-.553,.905),(.022,.064,.026),bev=.006,m=bl); K.lathe((s*.688,-.36,.385),(-s*1.,0,0),[(0,.012),(.010,.012),(.012,.009),(.012,0)],6,st); K.box((s*.6585,-.392,.70),(.0055,.052,.040),A([[1,0,0],[0,.92,-.39],[0,.39,.92]]).T,bev=.0015,m=ch); K.box((s*.655,-.398,.728),(.012,.056,.022),A([[1,0,0],[0,.92,-.39],[0,.39,.92]]).T,bev=.004,m=bl)
        K.tube(spl([(s*.150,-.30,.26),(s*.150,-.27,.34),(s*.150,-.255,.385)],10),.0085,10,bl); K.box((s*.150,-.247,.412),(.020,.036,.062),A([[1,0,0],[0,.96,-.28],[0,.28,.96]]).T,bev=.0045,m=bl); K.box((s*.150,-.2395,.441),(.012,.022,.005),A([[1,0,0],[0,.96,-.28],[0,.28,.96]]).T,bev=.0015,m=M.m('redplastic'))
    # ---- hand brake
    M.body(lambda P:(lambda t:smin(caps(P,(.040,-.175,.512),(.040,-.030,.548),.0150+.0*t,.0128),caps(P,(.040,-.235,.480),(.040,-.150,.520),.0095),.02)-.0010*np.cos(((P[:,1]+.10)*TAU/.013))*(P[:,1]>-.165)*(P[:,1]<-.05)*(P[:,2]<.545))(0),(.015,-.255,.46),(.065,-.01,.575),.0016,'leather',lambda P,n:np.clip(n[:,2]+.2*rnd(P*30,1),0,1)*.8,.0001,.004,say='hand brake'); K.cyl((.040,-.022,.550),(.040,-.0085,.5533),.0062,20,m=ch)
    # ---- crumbs, dust and a parking disc
    r=np.random.RandomState(5)
    for i in range(90): p=A((r.normal(.0,.05),r.uniform(-.25,.45),0)) if i<40 else A((r.choice([-.42,.42])+r.normal(0,.10),r.uniform(.15,.55),0)); f=console if i<40 else floor; z=.60 if i<40 else .40; q=np.stack([np.full(120,p[0]),np.full(120,p[1]),np.linspace(z,.2,120)],1); d=f(q); j=np.argmax(d<0); K.box((p[0],p[1],q[j,2]+.0010),r.uniform(.0008,.0030,3),np.linalg.qr(r.normal(size=(3,3)))[0],bev=.0002,m=M.m('crumb'))
    M.save()
def brent_z(x,y):
    z=np.linspace(1.05,1.45,801); d=mapdepth(np.stack([np.full(801,float(x)),np.full(801,float(y)),z],1)); return z[np.argmax(d<0)]
def belt(M,P,w,N,mat='belt',t=.0006):
    """a strap of the half width w along P, its flat side to N"""
    P=spl(P,40); N=nrm(np.stack([np.interp(np.linspace(0,1,40),np.linspace(0,1,len(N)),A(N,float)[:,j]) for j in range(3)],1)); T=nrm(np.gradient(P,axis=0)); X=nrm(np.cross(T,N)); N=np.cross(X,T); u=np.linspace(-1,1,9); V=[P[:,None]+X[:,None]*u[None,:,None]*w+N[:,None]*(s*t*(1-.5*u**8))[None,:,None] for s in(1,-1)]; i=np.arange(8); n=9
    for V_,f in zip(V,(0,1)): M.K.grid(V_,M.m(mat),flip=bool(f))
def klara():
    """what tells of Klara, only in the blue car: linen bag with a loaf, two cups to go, the delivery slip, a hair tie"""
    M=Model('car_klara'); K=M.K; c=A((0,-.93,.405))
    def loaf(P): q=L(P,c+(0.01,.0,.165),None); a=.25; x=q[:,0]*math.cos(a)-q[:,1]*math.sin(a); y=q[:,0]*math.sin(a)+q[:,1]*math.cos(a); r=np.sqrt((x/.135)**2+(y/.056)**2+(q[:,2]/.050)**2); d=(r-1)*.05; return d-.004*np.maximum(np.cos((x+.4*y)*TAU/.05),.3)*(q[:,2]>.0)-.0006*rnd(P*60,1)
    M.body(loaf,c+(-.14,-.09,.10),c+(.16,.09,.23),.002,'crust',lambda P,n:np.clip(np.cos((P[:,0]+.4*P[:,1])*TAU/.05)*.9*n[:,2],0,1),.0001,.004,say='loaf')
    def fold(P,seed): return .0035*np.sin(P@A((31.,17.,22.))+1.4*np.sin(P@A((13.,-24.,9.))+seed))+.0022*rnd(P*13,seed)+.0012*rnd(P*34,seed+1)
    def bag(P):
        q=L(P,c+(0,0,.075)); z=q[:,2]; w=.108+.012*np.sin(z*30+1); e=rr2(q[:,0]+.012*np.sin(z*22),q[:,1]+.008*np.sin(z*17+2),w,.066+.010*np.cos(z*26),.05); lipz=.085+.018*np.sin(q[:,0]*28)+.012*np.cos(q[:,1]*35); d=smax(e-fold(P,3),-z-.075,.03); d=smax(d,z-lipz,.004); return smax(d,-smax(e-fold(P,3)+.0035,-z-.071,.03),.0015)*.8
    M.body(bag,c+(-.14,-.10,-.005),c+(.14,.10,.20),.0022,'linen',None,.00016,.008,say='bag')
    def wrap(P): q=L(P,c+(0.01,.0,.150)); a=.25; x=q[:,0]*math.cos(a)-q[:,1]*math.sin(a); y=q[:,0]*math.sin(a)+q[:,1]*math.cos(a); r=np.sqrt((y/.064)**2+(q[:,2]/.062)**2)+0; d=(r-1)*.06-fold(P*1.7,9)*.8; d=np.abs(d)-.0011; return smax(smax(d,x-.045-.012*np.sin(y*60)-.010*np.sin(q[:,2]*75),.001),-x-.150,.002)*.8
    M.body(wrap,c+(-.15,-.09,.07),c+(.08,.09,.23),.0018,'kraft',None,.00014,.006,say='paper')
    belt(M,[c+(-.06,.062,.13),c+(-.062,.085,.10),c+(-.03,.105,.03),c+(.02,.105,.03),c+(.055,.085,.10),c+(.06,.062,.13)],.013,[(0,1,0),(0,1,.2),(0,.4,1),(0,.4,1),(0,1,.2),(0,1,0)],'linen',.0012)
    for x,y,t in((-.0465,.135,0.),(.0465,.135,1.9)):
        z=.449; K.lathe((x,y,z),(0,0,1),[(.004,0),(.004,.0275),(0,.028),(0,.0295),(.094,.0392),(.0955,.0402),(.097,.0392)],72,M.m('cup')); K.lathe((x,y,z+.030),(0,0,1),[(0,.0329),(0,.0336),(.040,.0378),(.040,.0371)],72,M.m('kraft')); K.lathe((x,y,z+.094),(0,0,1),[(0,.0405),(.004,.0412),(.0062,.0404),(.0066,.0385),(.0125,.0372),(.0135,.0358),(.0112,.0345),(.0112,0)],72,M.m('lid')); K.box((x+.027*math.cos(t),y+.027*math.sin(t),z+.1058),(.012,.005,.0012),A([[math.cos(t+1.57),-math.sin(t+1.57),0],[math.sin(t+1.57),math.cos(t+1.57),0],[0,0,1]]),bev=.0004,m=M.m('black'))
    # hair tie round the gear lever, slip behind the visor
    t=np.linspace(0,TAU,161)[:-1]; p=np.stack([.0166*np.cos(t),.285-.0005+.0166*np.sin(t),.604+.0022*np.sin(t*2+1)],1)
    for o in(0,2.1,4.2): u=t*9+o; K.tube(p+np.stack([np.cos(t)*np.cos(u),np.sin(t)*np.cos(u),np.sin(u)],1)*.0016,.0014,7,M.m('tie'),close=True)
    hull(); z0,z1=brent_z(-.36,.265),brent_z(-.36,.115); e=nrm((0,.15,z0-z1)); n=np.cross([1.,0,0],e); R=np.stack([[1.,0,0],e,n],1); q=A((-.42,.19,(z0+z1)/2-.036)); g=np.linspace(-1,1,21); G=np.stack(np.meshgrid(g,g),-1).reshape(-1,2); rot=.09; X=G[:,0]*.052; Yy=G[:,1]*.074-.058; X,Yy=X*math.cos(rot)-Yy*math.sin(rot),X*math.sin(rot)+Yy*math.cos(rot); Zz=-.0108-.010*np.clip(-(Yy+.060)/.06,0,1)**1.6-.0010*np.sin(X*70); V=q+np.stack([X,Yy,Zz-.25*(X-.06)**2],1)@R.T; i=np.arange(400); r_,c_=divmod(i,20); f=r_*21+c_; Q=np.stack([f,f+1,f+22,f+21],1); UV=np.stack([(1080+(1-(G[:,0]+1)/2)*930)/2048,1-(20+(1-(G[:,1]+1)/2)*620)/2048],1); M.flat.append((V,Q[:,::-1],UV,M.m('print_paper'))); M.flat.append((V+R[:,2]*.0004,Q,UV*0+(.60,1-300/2048*3),M.m('print_paper'))); M.save()
WIPE=[(-.50,1.018,.972),(.06,1.045,.998)]; WF=nrm(A((0,.43,.90))); WR_=np.stack([[1.,0,0],WF,[0,-WF[2],WF[1]]],1)
def wipers():
    """two wipers in front of the screen, as they rest; zero point on the axle, own +y out of the glass, so they turn by roll (minus: up)"""
    import glm; from scipy.interpolate import LinearNDInterpolator as I
    g=np.concatenate([(lambda r:r[1][np.unique(r[4])])(glm.read(B+'keep/cars/coupe_blue_glass.glm'))]); g=g[(g[:,1]>.2)&(g[:,1]<1.02)&(g[:,2]>.925)&(np.abs(g[:,0])<.78)]; f=I(g[:,:2],g[:,2])
    for n,o,x0,x1 in(('left',WIPE[0],-.47,.045),('right',WIPE[1],.10,.555)):
        M=Model('car_coupe_wiper_'+n); K=M.K; bl,ru=M.m('black'),M.m('rubber'); o=A(o); loc=lambda P:(A(P,float)-o)@WR_
        x=np.linspace(x0,x1,26); y=.925-.30*x*x; z=f(x,y); ok=np.isfinite(z); z=np.interp(x,x[ok],z[ok]); q=np.stack([x,y,z],1); up=WF
        K.tube(loc(q+up*.0045),.0032,6,ru); K.tube(loc(q+up*.0115),np.interp(np.arange(26),[0,3,22,25],[.0035,.0062,.0062,.0035]),8,bl); c=q[13]+up*.024; e=nrm(c-o-up*.02)
        K.lathe(loc(o-up*.020)[0:3],(0,1,0),[(0,.017),(.018,.017),(.026,.0145),(.032,.0145),(.037,.011),(.038,0)],28,bl); s=np.linspace(0,1,14)[:,None]; a=o+up*.010+(c-o-up*.010)*s+up*.018*np.sin(s*math.pi)**.8
        for i in range(13): d=a[i+1]-a[i]; h=nrm(d); K.box(loc((a[i]+a[i+1])/2),(.020-.008*i/13,.006,np.linalg.norm(d)*1.1),WR_.T@np.stack([np.cross(up,h),np.cross(h,np.cross(up,h)),h],1),bev=.0015,m=bl)
        K.box(loc(c-up*.004),(.018,.018,.030),WR_.T@np.stack([np.cross(up,nrm(q[14]-q[12])),up,nrm(q[14]-q[12])],1),bev=.003,m=bl); M.save()
def all_():
    wipers()
    car(); seat(); wheel(); needle('car_coupe_needle',.0470,.012,.0012,.0095); needle('car_coupe_needle_small',.0125,.0030,.0006,.0036); pedals(); lever(); mirror(); dials(); klara()
if __name__=='__main__': [globals()[n]() for n in sys.argv[1:]] if len(sys.argv)>1 else all_()
