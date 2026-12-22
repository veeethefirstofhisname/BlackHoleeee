"""what lies on the tables of the panorama coach: water, coffee, route map, lunch card, book, camera, telephone, cake; and six ways of laying a table"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from skin import *
from mats import plain,glazed,ATT,noise
from mathutils import Matrix
reset(); g=np.random.default_rng(21); IT={}
def lathe(P,n=44):
    P=np.asarray(P,float); a=np.linspace(0,2*np.pi,n,endpoint=False); k=len(P); v=np.stack([np.outer(P[:,0],np.cos(a)),np.outer(P[:,0],np.sin(a)),np.repeat(P[:,1:2],n,1)],-1).reshape(-1,3); i=(np.arange(k-1)*n)[:,None]; j=np.arange(n)[None]; f=np.stack([i+j,i+(j+1)%n,i+(j+1)%n+n,i+j+n],-1).reshape(-1,4); return v,f
def soft(P,m=5):
    """profile with its corners rounded"""
    P=np.asarray(P,float); Q=[P[0]]
    for a,b,c in zip(P[:-2],P[1:-1],P[2:]):
        for t in np.linspace(0,1,m): p,q=b+(a-b)*.35,b+(c-b)*.35; Q.append(p*(1-t)**2+2*b*t*(1-t)+q*t*t)
    return np.array(Q+[P[-1]])
def tube(P,r,n=10,flat=1.):
    P=np.asarray(P,float); r=np.broadcast_to(r,len(P)); T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; u=np.cross(T,[0,0,1.]); b=np.linalg.norm(u,axis=1)<.05; u[b]=np.cross(T[b],[1.,0,0]); u/=np.linalg.norm(u,axis=1,keepdims=True); w=np.cross(u,T); a=np.linspace(0,2*np.pi,n,endpoint=False); v=(P[:,None]+r[:,None,None]*(np.cos(a)[None,:,None]*u[:,None]+flat*np.sin(a)[None,:,None]*w[:,None])).reshape(-1,3); k=len(P); i=(np.arange(k-1)*n)[:,None]; j=np.arange(n)[None]; f=np.stack([i+j,i+(j+1)%n,i+(j+1)%n+n,i+j+n],-1).reshape(-1,4); v=np.concatenate([v,P[:1],P[-1:]]); c0,c1=k*n,k*n+1; jj=np.arange(n); f=np.concatenate([f,np.stack([np.full(n,c0),(jj+1)%n,jj,jj],1),np.stack([np.full(n,c1),(k-1)*n+jj,(k-1)*n+(jj+1)%n,(k-1)*n+(jj+1)%n],1)]); return v,f
def rbox(c,s,b=.002):
    k=Kit(); k.box(c,s,bev=b,m=0); A=k.arrays(); return A['v'],A['q']
def round_box(c,s,r,n=5):
    """box with truly round edges"""
    h=np.asarray(s,float)/2; r=min(r,h.min()*.999); V=[];F=[];k=0
    for ax in range(3):
        for sg in(-1,1):
            i,j=[(1,2),(2,0),(0,1)][ax]; e=lambda q:np.r_[-q+r*(1-np.cos(np.linspace(0,np.pi/2,n)))*0+(-0.) if False else np.concatenate([-q+r-r*np.sin(np.linspace(np.pi/4,0,n)),q-r+r*np.sin(np.linspace(0,np.pi/4,n))])]
            a,b=np.meshgrid(e(h[i]),e(h[j])); p=np.zeros(a.shape+(3,)); p[...,i]=a; p[...,j]=b; p[...,ax]=sg*h[ax]; q=np.clip(p,-(h-r),h-r); w=p-q; w[...,ax]=sg*r; ti,tj=w[...,i]/r,w[...,j]/r; w[...,ax]=sg*r*np.sqrt(np.clip(1-ti**2-tj**2,.0,1)); w*=r/np.linalg.norm(w,axis=-1,keepdims=True); v=(q+w).reshape(-1,3); m=a.shape[0]; t=np.arange((m-1)*(m-1)); R,C=divmod(t,m-1); o=R*m+C; g_=np.stack([o,o+1,o+m+1,o+m],1); V.append(v); F.append((g_ if sg>0 else g_[:,::-1])+k); k+=len(v)
    V=np.concatenate(V)+np.asarray(c,float); F=np.concatenate(F); u,ix=np.unique(np.round(V,6),axis=0,return_inverse=True); return u,ix.ravel()[F]
def grid(U,V,F,flip=False):
    ny,nx=U.shape; v=F(U,V).reshape(-1,3); i=np.arange((ny-1)*(nx-1)); r,c=divmod(i,nx-1); a=r*nx+c; f=np.stack([a,a+1,a+nx+1,a+nx],1); uv=np.stack([(U-U.min())/np.ptp(U),(V-V.min())/np.ptp(V)],-1).reshape(-1,2); return v,(f[:,::-1] if flip else f),uv
def clear(name,ior,col):
    """solid clear body: bends the light, and lets the sun pass instead of throwing a black shadow"""
    m,t=material(name); s=t('LightPath').outputs['Is Shadow Ray']; t.surf(t('MixShader',{0:s,1:t('BsdfPrincipled',{'Base Color':(*col,1),'Roughness':0.,'IOR':ior,'Transmission Weight':1.}),2:t('BsdfTransparent',{'Color':(*[x*.93 for x in col],1)})})); return m
def printed(name,img,rough=.55,both=None):
    m,t=material(name); u=t('TexCoord').outputs['UV']; i=t('TexImage',{'Vector':u}); i.image=bpy.data.images.load(ROOT+'assets/'+img,check_existing=True); i.image.pack() if False else None; c=i.outputs[0]; 
    if both: c=t.mix(t('NewGeometry').outputs['Backfacing'],c,both)
    t.surf(t('MixShader',{0:.10,1:t('BsdfPrincipled',{'Base Color':c,'Roughness':rough,'Specular IOR Level':.45}),2:t('BsdfTranslucent',{'Color':c})})); return m
def coffee_mat():
    m,t=material('coffee'); a=ATT(t,'a'); n=noise(t,OBJ(t),90.,4.,.6); t.surf(t('BsdfPrincipled',{'Base Color':t.mix(t.ramp(t.math('ADD',a,t.math('MULTIPLY',t.math('SUBTRACT',n,.5),.5)),[(.55,0),(.95,1)]),(.035,.013,.005),(.24,.115,.045)),'Roughness':.10})); return m
def apple_mat():
    m,t=material('apple'); P=OBJ(t); n=noise(t,t('Mapping',{0:P,3:(40.,40.,7.)}),1.,5.,.6); k=t.ramp(t.math('ADD',n,t.math('MULTIPLY',t('SeparateXYZ',{0:P}).outputs[0],6.)),[(.42,0),(.60,1)]); t.surf(t('BsdfPrincipled',{'Base Color':t.mix(k,(.42,.33,.045),(.36,.022,.014)),'Roughness':.28,'Coat Weight':.3})); return m
def cake_mat(name,a,b,sc): m,t=material(name); P=OBJ(t); n=noise(t,P,sc,6.,.7); t.surf(t('BsdfPrincipled',{'Base Color':t.mix(t.ramp(n,[(.38,0),(.62,1)]),a,b),'Roughness':.7,'Normal':t('Bump',{'Height':n,'Strength':.7,'Distance':.002})})); return m
M=dict(thin=pane('bottle_glass',(.86,.955,.965),1.,film=.004),glass=clear('table_glass',1.5,(.99,1.,.995)),water=clear('table_water',1.333,(.985,.998,1.)),cap=plain('cap_blue',(.012,.10,.26),.35),label=printed('table_label','table_label.png',.4),china=glazed('china',(.80,.79,.76)),coffee=coffee_mat(),steel=steel('cutlery',(.66,.65,.63),.16,.05),map=printed('table_map','table_map.png',.42,(.80,.79,.75)),card=printed('table_card','table_card.png',.40),page=printed('table_book','table_book.png',.75),leafs=plain('paper_edge',(.62,.59,.52),.9),cover=plain('book_cover',(.045,.085,.10),.5),black=plain('gadget',(.012,.012,.013),.38),rubber=plain('gadget_rubber',(.016,.016,.017),.75,.35,scale=220.),screen=plain('dark_screen',(.004,.004,.005),.05,coat=1.),lens=plain('camera_lens',(.010,.008,.022),.04,coat=1.),napkin=plain('napkin',(.74,.73,.70),.9),sugar=plain('sugar_paper',(.66,.10,.08),.5),apple=apple_mat(),stalk=plain('stalk',(.05,.03,.015),.8),crust=cake_mat('cake_crust',(.30,.15,.055),(.42,.24,.10),60.),fill=cake_mat('cake_nuts',(.11,.045,.016),(.30,.16,.06),160.),strap=plain('strap',(.02,.02,.022),.8),shade=plain('sun_lens',(.012,.010,.008),.05,coat=1.),frame=plain('sun_frame',(.045,.018,.008),.22,coat=.7))
def item(name,*parts):
    L=[]
    for i,p in enumerate(parts):
        v,f,m=p[:3]; o=mesh(f'{name}_{i}',v,f,mat=M[m],uv=p[3] if len(p)>3 and p[3] is not None else None,attrs=p[4] if len(p)>4 else None); o.data.set_sharp_from_angle(angle=math.radians(42)); bpy.context.scene.collection.objects.unlink(o); L.append(o.data)
    IT[name]=L
mv=lambda q,d:(np.asarray(q[0])+np.asarray(d,float),)+tuple(q[1:])
def disc(r,z,n=44,k=6):
    v,f=lathe([(r*i/k,z) for i in range(k,-1,-1)],n); return v,f,np.clip(np.hypot(v[:,0],v[:,1])/r,0,1)
def ringband(r,z0,z1,n=60):
    a=np.linspace(0,2*np.pi,n+1); v=np.concatenate([np.stack([r*np.cos(a),r*np.sin(a),np.full(n+1,z)],1) for z in(z0,z1)]); i=np.arange(n); return v,np.stack([i,i+1,n+2+i,n+1+i],1),np.concatenate([np.stack([a/(2*np.pi),np.full(n+1,t)],1) for t in(0.,1.)])
# half a litre of water, partly drunk
def bottle(level):
    P=soft([(0,.006),(.024,.004),(.029,0),(.0325,.003),(.0335,.012),(.0335,.060),(.0335,.128),(.0325,.148),(.027,.170),(.0185,.190),(.0143,.203),(.0141,.214)]); W=[(r*.968,z+.0010) for r,z in P if z+.001<level]; W=[(0,.0065)]+[w for w in W if w[1]>.0062]; rl=np.interp(level,[p[1] for p in P[8:]],[p[0] for p in P[8:]])*.968; W=np.array(W+[(rl,level),(0,level)]); b=ringband(.03375,.044,.112)
    return (*lathe(P,56),'thin'),(*lathe(W,56),'water'),(b[0],b[1],'label',b[2]),(*lathe(soft([(.0143,.2055),(.0158,.2055),(.0158,.2215),(.0145,.2235),(0,.2238)]),40),'cap')
item('bottle',*bottle(.150)); item('bottle_low',*bottle(.086))
def tumbler(level):
    p=[(*lathe(soft([(0,0),(.0275,0),(.0300,.0025),(.0322,.045),(.0345,.0925),(.0340,.0935),(.0330,.0925),(.0308,.045),(.0286,.0125),(.0255,.0100),(0,.0095)]),56),'glass')]
    if level: rl=np.interp(level,[.0125,.045,.0925],[.0286,.0308,.0330])-.0003; p.append((*lathe([(0,.0099),(.0250,.0104),(.0282,.0128),(np.interp(.045,[.0125,level+1e-6],[.0283,rl]) if level>.045 else (rl+.0282)/2,min(.045,(level+.0128)/2)),(rl,level),(0,level)],56),'water'))
    return p
item('tumbler',*tumbler(.058)); item('tumbler_low',*tumbler(.027)); item('tumbler_dry',*tumbler(0))
# coffee
saucer=soft([(0,.0035),(.029,.0030),(.032,0),(.039,.0005),(.058,.0085),(.0725,.0150),(.0745,.0168),(.0730,.0182),(.058,.0120),(.040,.0052),(.030,.0050),(0,.0054)]); cup=soft([(0,.0010),(.0215,0),(.0235,.0020),(.0320,.0165),(.0395,.0400),(.0425,.0620),(.0418,.0634),(.0408,.0620),(.0376,.0400),(.0300,.0185),(.0190,.0080),(0,.0070)]); q=np.array([(.0385,0,.0520),(.0500,0,.0565),(.0605,0,.0520),(.0625,0,.0400),(.0550,0,.0265),(.0440,0,.0205),(.0330,0,.0200)]); from scipy.interpolate import CubicSpline
hd=CubicSpline(np.linspace(0,1,len(q)),q)(np.linspace(0,1,34)); dv,df,da=disc(.0403,.0545)
def spoon(L=.118):
    a=np.linspace(0,2*np.pi,28,endpoint=False); rr=np.linspace(0,1,7); v=np.concatenate([np.stack([.0185*r*np.cos(a)*(1+.10*np.cos(a)),.0118*r*np.sin(a),-.0042*(1-r*r)+0*a],1) for r in rr[1:]]+[np.array([[0,0,-.0042]])]); n=28; f=[]
    for k in range(5): f+=[(k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j) for j in range(n)]
    f+=[(len(v)-1,j,(j+1)%n,(j+1)%n) for j in range(n)]; s=np.linspace(0,1,24); h=tube(np.stack([.0190+(L-.02)*s,0*s,.0045*np.sin(s*np.pi*.9)+.0018*s],1),.0016+.0022*s**2,10,.42); return np.concatenate([v,h[0]]),np.concatenate([np.array(f),h[1]+len(v)])
sv,sf=spoon(); w=.55; Rz=lambda a:np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1.]])
sug=rbox((0,0,.0024),(.052,.017,.0045),.0016)
item('coffee',(*lathe(saucer,60),'china'),(*mv(lathe(cup,60),(0,0,.0055)),'china'),(*mv(tube(hd,.0041,12,1.25),(0,0,.0055)),'china'),(dv+[0,0,.0055],df,'coffee',None,dict(a=da)),((sv@Rz(2.2).T)+[-.020,-.0545,.0205],sf,'steel'),((sug[0]@Rz(.5).T)+[.0400,-.0385,.0110],sug[1],'sugar'))
item('coffee_drunk',(*lathe(saucer,60),'china'),(*mv(lathe(cup,60),(0,0,.0055)),'china'),(*mv(tube(hd,.0041,12,1.25),(0,0,.0055)),'china'),(*[(x*[.82,.82,1]+[0,0,-.021]) if i==0 else x for i,x in enumerate((dv+[0,0,.0055],df))],'coffee',None,dict(a=da)),((sv@Rz(-.7).T)+[-.045,.0385,.0205],sf,'steel'))
# nut cake on a plate, with a fork
pl=soft([(0,.0032),(.052,.0028),(.056,0),(.062,.0008),(.083,.0105),(.1035,.0172),(.1062,.0190),(.1040,.0205),(.083,.0140),(.062,.0052),(0,.0050)]); an=np.radians(np.linspace(-21,21,13)); R0=.082; top=np.concatenate([[[0,0]],np.stack([R0*np.cos(an),R0*np.sin(an)],1)]); nT=len(top); jit=lambda v,s=.0009:v+g.normal(0,s,v.shape)
def slab(z0,z1,grow=0.):
    a=np.c_[top*(1+grow),np.full(nT,z0)]; b=np.c_[top*(1+grow),np.full(nT,z1)]; v=np.concatenate([a,b]); i=np.arange(nT); f=[(j,(j+1)%nT,nT+(j+1)%nT,nT+j) for j in i]+[(nT,nT+j,nT+j+1,nT+j+1) for j in range(1,nT-1)]+[(0,j+1,j,j) for j in range(1,nT-1)]; return jit(v),np.array(f)
fk=[tube([(0,y,0),(.018,y,.0012),(.030,y*.9,0)],.0011,8) for y in(-.0072,-.0024,.0024,.0072)]+[tube([(.030,0,0),(.040,0,-.001),(.052,0,.0005),(.105,0,.005),(.150,0,.0035)],[.0095,.0085,.0030,.0030,.0052],12,.24)]; k=0; FV=[];FF=[]
for v_,f_ in fk: FV.append(v_); FF.append(f_+k); k+=len(v_)
item('cake',(*lathe(pl,64),'china'),(*mv(slab(.005,.0115,.012),(-.045,.004,0)),'crust'),(*mv(slab(.0112,.0265),(-.045,.004,0)),'fill'),(*mv(slab(.0262,.0325,.012),(-.045,.004,0)),'crust'),((np.concatenate(FV)@Rz(-1.15).T)+[-.010,.092,.0180],np.concatenate(FF),'steel'))
# route map lying open, folded five times, and the same map folded up
U,V=np.meshgrid(np.linspace(-.21,.21,85),np.linspace(-.105,.105,31)); fold=lambda u:np.abs(((u+.21)/.084)%2-1)
item('map',(*(lambda r:(r[0],r[1],'map',r[2]))(grid(U,V,lambda u,v:np.stack([u*.992,v,.0016+.0062*fold(u)**1.25*(1+.25*np.sin(v*22))+.010*np.clip((np.abs(u)-.15)/.06,0,1)**2*(.6+.4*np.sin(v*13+u*4))],-1))),))
b=rbox((0,0,.0022),(.084,.208,.0042),.0012); u2,v2=np.meshgrid(np.linspace(-.0415,.0415,5),np.linspace(-.1035,.1035,9)); r=grid(u2,v2,lambda u,v:np.stack([u,v,0*u+.00455],-1)); r[2][:,0]*=.252; item('map_folded',(*b,'leafs'),(r[0],r[1],'map',r[2]))
# lunch card standing like a tent
def leaf(s,k): u,v=np.meshgrid(np.linspace(-.0525,.0525,7),np.linspace(0,.148,9)); r=grid(u,v,lambda a,b:np.stack([a*s,s*(.034-.034*b/.148+.0025*np.sin(b/.148*np.pi)),b*.973],-1),flip=False); r[2][:,0]=(1-r[2][:,0])*.5+k*.5; return r[0],r[1],'card',r[2]
item('card',leaf(-1,0),leaf(1,1))
# open book
u=np.r_[np.linspace(0,.02,14),np.linspace(.023,.122,22)]; zz=lambda a:.0165*(1-np.exp(-a/.0062))*(1-.20*(a/.122)**1.6)+.003
def half(s):
    uu,vv=np.meshgrid(u,np.linspace(-.092,.092,9)); r=grid(uu,vv,lambda a,b:np.stack([s*a,b,zz(a)],-1),flip=s<0); r[2][:,0]=.5+s*.5*uu.ravel()/.122; q=np.concatenate([np.stack([s*u,np.full(len(u),y),z],1) for y in(-.092,.092) for z in(np.full(len(u),.003),zz(u)-.0001)]+[np.array([(s*.1219,-.092,.003),(s*.1219,.092,.003),(s*.1219,.092,zz(.122)-.0001),(s*.1219,-.092,zz(.122)-.0001)])]); n=len(u); i=np.arange(n-1); f=np.concatenate([np.stack([i,i+1,n+i+1,n+i],1),np.stack([2*n+i+1,2*n+i,3*n+i,3*n+i+1],1),[[4*n,4*n+1,4*n+2,4*n+3]]]); return (r[0],r[1],'page',r[2]),(q,f[:,::-1] if s<0 else f,'leafs')
item('book',*half(1),*half(-1),(*rbox((0,0,.0014),(.252,.192,.0028),.0011),'cover'))
# telephone, camera with its strap, sun glasses, napkin, apple
item('phone',(*round_box((0,0,.0041),(.0725,.150,.0080),.0038),'black'),(*rbox((0,0,.00815),(.0670,.1445,.0006),.0002),'screen'))
s=np.linspace(0,1,70); st=np.stack([-.062-.085*np.sin(s*np.pi)*(1+.3*np.sin(s*9)),.025-.10*s+.055*np.sin(s*2*np.pi)*.8,.0022+.030*np.abs(2*s-1)**9],1)
rot=lambda q,R,d:((np.asarray(q[0])@R.T)+np.asarray(d,float),q[1]); X90=np.array([[1.,0,0],[0,0,-1.],[0,1.,0]])
item('camera',(*round_box((0,0,.040),(.124,.040,.074),.010),'black'),(*round_box((-.046,-.008,.038),(.030,.052,.064),.012),'rubber'),(*round_box((.004,.002,.082),(.042,.040,.030),.011),'black'),(*round_box((.0,-.0002,.036),(.108,.0412,.040),.004),'rubber'),(*round_box((-.045,-.004,.0790),(.014,.014,.006),.003),'steel'),(*rot(lathe(soft([(0,0),(.0330,0),(.0340,.004),(.0340,.040),(.0315,.043),(.0315,.058),(.0300,.0600),(.0270,.0600),(.0262,.0520),(0,.0505)]),56),X90,(.012,-.016,.040)),'rubber'),(*rot(lathe([(.0258,.0522),(.018,.0550),(.009,.0565),(0,.0570)],48),X90,(.012,-.016,.040)),'lens'),(*rot(lathe([(.0344,.026),(.0347,.0265),(.0347,.0300),(.0344,.0305)],56),X90,(.012,-.016,.040)),'steel'),(*lathe(soft([(0,.0765),(.0095,.0765),(.0095,.0835),(0,.0840)]),24),'steel'),(*tube(st,.0062,8,.16),'strap'))
E=lambda cx,w=.0265,h=.0205,n=40:np.stack([cx+w*np.cos(np.linspace(0,2*np.pi,n)),0*np.linspace(0,1,n),.0225+h*np.sin(np.linspace(0,2*np.pi,n))*(1+.10*np.cos(np.linspace(0,2*np.pi,n))*np.sign(cx))],1); el=[]
for cx in(-.0325,.0325): r_=np.linspace(1,0,6); p_=E(cx)[:-1]; c_=p_.mean(0); v_=np.concatenate([c_+(p_-c_)*k+[0,-.0035*(1-k*k),0] for k in r_]); n=len(p_); i=(np.arange(5)*n)[:,None]; j=np.arange(n)[None]; el.append((v_,np.stack([i+j,i+(j+1)%n,i+(j+1)%n+n,i+j+n],-1).reshape(-1,4),'shade'))
item('sunglasses',*el,*[(*tube(E(cx),.0019,8),'frame') for cx in(-.0325,.0325)],(*tube([(-.0065,0,.027),(0,-.002,.029),(.0065,0,.027)],.0016,8),'frame'),*[(*tube([(s_*.059,0,.030),(s_*.062,.006,.030),(s_*.052,.012+.004*(s_>0),.028),(-s_*.030,.014+.004*(s_>0),.012),(-s_*.050,.013+.004*(s_>0),.0030)],.0017,8),'frame') for s_ in(-1,1)])
n1=rbox((0,0,.0016),(.118,.118,.0028),.0012); n2=rbox((0,0,.0046),(.114,.116,.0026),.0012); n2=((n2[0]@Rz(.045).T)+[.002,.001,0],n2[1]); item('napkin',(*n1,'napkin'),(n2[0]+np.c_[np.zeros((len(n2[0]),2)),.0035*np.clip(n2[0][:,0]/.055,0,1)**2],n2[1],'napkin'))
ap=soft([(0,.0100),(.0105,.0045),(.0205,.0005),(.0305,.0080),(.0375,.0270),(.0382,.0430),(.0325,.0590),(.0205,.0680),(.0100,.0655),(0,.0560)],7); av,af=lathe(ap,48); th=np.arctan2(av[:,1],av[:,0]); av[:,:2]*=(1+.022*np.cos(5*th)*np.clip(1-av[:,2]/.03,0,1)+.012*np.sin(th*2+1))[:,None]; item('apple',(av,af,'apple'),(*tube([(0,0,.056),(.001,.0005,.068),(.004,.001,.078)],[.0013,.0011,.0016],8),'stalk'))
# six tables; x grows towards the window, y across from seat to seat
SETS=[[('bottle',.375,.045,.4),('tumbler',.262,.118,0),('tumbler_low',.285,-.112,1),('map',-.045,.005,.07),('phone',-.355,-.150,.35)],
 [('coffee',.115,.135,.6),('coffee_drunk',.150,-.135,3.6),('card',.365,.010,1.50),('napkin',-.080,.150,.2),('phone',-.300,-.140,-.25),('tumbler_low',.268,.030,0)],
 [('book',-.070,-.075,3.10),('tumbler',.250,.115,0),('apple',.140,.140,.8),('bottle_low',.385,-.060,2.),('sunglasses',-.300,.140,.5)],
 [('cake',-.010,.125,1.2),('coffee',.215,.130,-.4),('tumbler_low',.300,-.080,0),('map_folded',.050,-.110,1.35),('camera',.385,.020,1.9)],
 [('camera',.275,.075,2.6),('map',-.105,-.015,-.09),('bottle_low',.400,-.120,1.),('tumbler',.262,-.130,0),('napkin',-.370,.160,.7)],
 [('card',.350,.030,1.62),('map_folded',.110,.105,.25),('tumbler_dry',.235,-.130,0),('sunglasses',-.150,-.150,3.3)]]
for k,S in enumerate(SETS):
    C=bpy.data.collections.new(f'set{k}'); bpy.context.scene.collection.children.link(C)
    for nme,x,y,a in S:
        for d in IT[nme]: o=bpy.data.objects.new(f'{d.name}_{k}',d); o.location=(x,y,0); o.rotation_euler=(0,0,a); C.objects.link(o)
# pictures on the end walls of the coach: the route map and a photograph of the lake, behind clear film
C=bpy.data.collections.new('wall'); bpy.context.scene.collection.children.link(C); PH=printed('wall_photo','table_photo.jpg',.22); MP=printed('wall_map','table_map.png',.22); q_=[(0,0),(1,0),(1,1),(0,1)]
for s_ in(1,-1):
    for sx in(-1,1):
        mp_=sx*s_>0; v=np.array([(sx*.86+s_*(u-.5)*.535,s_*6.7315,1.02+1.55+(w_-.5)*.375) for u,w_ in q_]); mesh(f'wall_{s_}_{sx}',v,np.array([[0,1,2,3]]),mat=MP if mp_ else PH,uv=np.array([(.272+.708*u,w_) if mp_ else (u,w_) for u,w_ in q_]),coll=C)
        e=.0085; K_=Kit(); [K_.box((sx*.86+dx,s_*6.7325,1.02+1.55+dz),(wd_,.012,hg_),bev=.002,m=0) for dx,dz,wd_,hg_ in((0,.194,.562,.018),(0,-.194,.562,.018),(.272,0,.018,.40),(-.272,0,.018,.40))]; A_=K_.arrays(); mesh(f'wallframe_{s_}_{sx}',A_['v'],A_['q'],mat=M['steel'],coll=C)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/table.blend'); print('TABLE items',len(IT),'faces',sum(len(d.polygons) for L in IT.values() for d in L))
if 'test' in args():
    cycles(1400,790,int(args()[1]) if len(args())>1 else 32,threads=2,bounces=(12,4,4,12,24)); world(az=200,strength=.9,res='2k'); wd,t=material('wood'); t.surf(t('BsdfPrincipled',{'Base Color':(.30,.29,.27,1),'Roughness':.35}))
    for k in range(6): bpy.data.collections[f'set{k}'].name; d=((k%3-1)*1.02,(k//3)*-.62,0); [setattr(o,'location',o.location+__import__('mathutils').Vector(d)) for o in bpy.data.collections[f'set{k}'].objects]; v,f=rbox((d[0],d[1],-.014),(.90,.50,.028),.01); mesh('top',v,f,mat=wd)
    camera((-.10,-2.05,1.30),(0,-.30,.02),fov=52); render(OUT+'table_a.jpg'); camera((-.55,-1.25,.42),(.10,-.55,.05),fov=48); render(OUT+'table_b.jpg')
