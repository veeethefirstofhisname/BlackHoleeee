"""tools and materials of the lonely houses. Most of it is the kit of the houses in the village (st_houses_kit.py); here is what a hut of boards needs: walls with two faces, roofs of split shingles, doors of planks, grass and gravel that go over into the ground of the valley"""
import st_houses_kit as Q; from st_houses_kit import *; import st_huts_base as BA; from st_huts_base import *; import house
from st_houses_ruedi import boards; from st_houses_demir import shingles,R4; from st_houses_small import bush; from st_houses_room import blossom,coat,cushion; from st_signs_mat import hewn
GEO=B+'geo/'; NEWM=['rockp','blanket','sheetw','mossy','paleo','hsteel','hive0','hive1','hive2','hive3','hive4','hive5','yellowc','fresh','bluew','hu_pic','chalkw','sooty','redbrown','honeyg','wax','dung','straw2','sunburnt','canvasg','whitew','comb']
def camouflage(name):
    """concrete made to look like rock: rough, painted in blotches of grey, green and brown fifty years ago; layer a = how much rust and lime has run down there"""
    m,t=material(name); P=OBJ(t); a=ATT(t,'a'); M=lambda x,y:t.math('MULTIPLY',x,y); k=bw(t,tex(t,'rock_boulder_dry','diff',P,.62,True)); c=t.mix(t.ramp(k,[(.08,0),(.52,1)]),(.095,.092,.082),(.255,.250,.228)); n=noise(t,P,.75,5.,.58); n2=noise(t,P,1.15,5.,.6); w=noise(t,P,11.,6.,.72)
    old=t.ramp(w,[(.34,0),(.50,1)]); c=t.mix(M(M(t.ramp(n,[(.50,0),(.56,1)]),old),.80),c,t.mix(k,(.030,.040,.024),(.100,.118,.068))); c=t.mix(M(M(t.ramp(n2,[(.53,0),(.585,1)]),old),.78),c,t.mix(k,(.048,.034,.022),(.135,.100,.068)))
    s=noise(t,t('Mapping',{0:P,3:(9.,9.,.55)}),1.,5.,.65); c=t.mix(M(t.ramp(s,[(.50,0),(.70,1)]),.62),c,(.045,.043,.036)); e=t.math('ADD',a,M(t.math('SUBTRACT',s,.5),.8)); c=t.mix(M(t.ramp(e,[(.22,0),(.95,1)]),.86),c,t.mix(w,(.120,.045,.016),(.205,.098,.042)))
    li=noise(t,P,17.,5.,.62); c=t.mix(M(t.ramp(li,[(.61,0),(.66,1)]),.6),c,(.33,.34,.26)); h=t.math('ADD',M(tex(t,'rock_boulder_dry','disp',P,.62,True),1.3),M(noise(t,P,38.,4.,.7),.7)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.90,'Specular IOR Level':.28,'Normal':t('Bump',{'Height':h,'Strength':.75,'Distance':.012})})); return m
def materials():
    Q.materials(); Q.STONES=GEO+'st_huts_stone_'; k0=Q.TX; Q.TX=B+'assets/tx/st_huts_'; MAT['hu_pic']=picture('hu_papers','papers',.70,.25); Q.TX=k0; P_=lambda n,c,r=.52,d=.45:paint_h('hu_'+n,[c],r,d)
    MAT.update(rockp=camouflage('hu_rockpaint'),blanket=weave('hu_blanket',(.105,.088,.062),'poly_wool_herringbone',2.4,.95,.18),sheetw=weave('hu_linen',(.60,.575,.50),'rough_linen',3.,.90,.10),yellowc=weave('hu_yellow',(.80,.50,.030),'cotton_jersey',4.,.62,.12),canvasg=weave('hu_canvas',(.135,.140,.080),'rough_linen',2.4,.92,.3),
      mossy=hewn('hu_stone',(.225,.222,.210),moss=1.,lich=.7),whitew=P_('white_paint',(.60,.595,.555),.74,.55),hsteel=P_('steel',(.066,.078,.058),.50,.62),redbrown=P_('primer',(.140,.040,.022),.55,.5),
      hive0=P_('hive_blue',(.055,.140,.270)),hive1=P_('hive_yellow',(.520,.345,.070)),hive2=P_('hive_green',(.060,.190,.085)),hive3=P_('hive_red',(.310,.058,.038)),hive4=P_('hive_white',(.640,.620,.545)),hive5=P_('hive_sky',(.240,.365,.405)),bluew=P_('boat_blue',(.030,.095,.215),.34,.10),
      fresh=wood_h('hu_fresh_wood',(.330,.190,.088),(.640,.430,.235),contrast=.7,stain=.08),sunburnt=wood_h('hu_sunburnt',(.018,.0085,.005),(.105,.044,.020),grey=.10,contrast=1.1),paleo=wood_h('hu_scrubbed',(.150,.098,.058),(.420,.310,.205),grey=.25),sooty=plain('hu_soot',(.018,.016,.015),.78,.3,var=.4,scale=14.),chalkw=plain('hu_chalk',(.72,.71,.67),.95),
      honeyg=pane('hu_honey',(.86,.45,.06)),wax=plain('hu_wax',(.52,.33,.09),.55,var=.25,scale=30.),comb=plain('hu_comb',(.30,.165,.045),.7,var=.3,scale=60.),dung=plain('hu_dung',(.058,.036,.018),.95,var=.55,scale=22.,bump=.9),straw2=plain('hu_straw',(.42,.30,.115),.85,var=.45,scale=70.))
    MAT['ground']=borrow('game','ground_game'); new=[n for n in NEWM+['ground'] if n in MAT and n not in hi]; k=max(hi.values())+1; hi.update({n:k+i for i,n in enumerate(new)}); NAME.update({v:q for q,v in hi.items()})
_C={}
def cards(n): _C or _C.update(json.load(open(GEO+'st_huts_cards.json'))); return _C[n]
def picc(c,name,what,P,U,V,**k): return card(c,name,P,U,V,MAT['hu_pic'],uv=cards(what),**k)
G=lambda n,x,y:float(ground(n,x,y))
E_,W_,S_,N_=(1.,0,0),(-1.,0,0),(0,-1.,0),(0,1.,0)
class Slope:
    """the plane of a roof as a wall: u along the eaves, z up the slope from the eaves, o away from it"""
    def __init__(s,P0,down,pitch): d=np.asarray(down,float); s.es=np.array([-d[0]*math.cos(pitch),-d[1]*math.cos(pitch),math.sin(pitch)]); s.un=np.array([d[0]*math.sin(pitch),d[1]*math.sin(pitch),math.cos(pitch)]); s.ux=np.cross(s.un,s.es); s.O=np.asarray(P0,float); s.R=np.stack([s.ux,s.un,s.es],1)
    def p(s,u,o,z): return s.O+s.R@np.array([u,o,z],float)
    def pts(s,P): return s.O+np.asarray(P,float)@s.R.T
def gable(K,xm,y0,y1,he,half,pitch,ove,cover='shingle',ex=.17,ln=.42,beam='trim',lin='board',raf=.62,sag=.0,ridge=True,purl=(0.,1.),M=None,th=.012,verge='oldwood',b=.12):
    """a roof with two slopes, its ridge along y from y0 to y1 (with everything that sticks out); half: from the middle to the wall, he: height above the wall face; M turns it into its place. Gives the height of the ridge"""
    g=house.g; k0=len(K.V); t=math.tan(pitch); cs=math.cos(pitch); S=(half+ove)/cs; L=y1-y0; ym=(y0+y1)/2; zr=he+half*t
    for sg in(-1,1):
        f=Slope((xm+sg*(half+ove),ym,he-ove*t),(sg,0,0),pitch)
        for u in np.linspace(-L/2+.10,L/2-.10,max(int(L/raf),2)+1): K.box(f.p(u,b/2,S/2),(.085,b,S-.02),f.R,.008,beam)
        n=int(S/.19); w=S/n; [K.box(f.p(g.normal(0,.004),b+.011,(i+.5)*w),(L,.022,w-.005),f.R,.003,lin) for i in range(n)]
        shingles(K,f if not sag else f,-L/2-.02,L/2+.02,-.05,lambda u:S+.02,(),cover,ex,ln,th) if cover=='shingle' else None
        for i in range(len(K.V)-1,k0,-1): break
        K.box(f.p(0,b*.5+.01,-.014),(L,b+.05,.026),f.R,.005,verge)
        for s in(-1,1): K.box(f.p(s*(L/2+.012),b*.55+.02,S/2),(.026,b+.085,S+.04),f.R,.005,verge)
        off=b+.022; 
        for i in range(k0,len(K.V)): pass
    if cover=='shingle':                                                                 # the shingles lie on the boards
        for i in range(k0,len(K.V)):
            if K.QM[i][0]==hi['shingle'] and len(K.V[i])==8: c=K.V[i].mean(0); sg=1 if c[0]>xm else -1; K.V[i]=K.V[i]+np.array([sg*math.sin(pitch),0,math.cos(pitch)])*(b+.022)
    for q in purl:
        for s in((-1,1) if q<1 else (0,)): x=xm+s*(half-.02); z=he+(half-abs(x-xm))*t-.085-(.03 if q==1 else 0); K.box((x,ym,z),(.15,L-.10,.17),None,.010,beam)
    if ridge:
        zt=zr+(b+.022)/cs+.012
        for sg in(-1,1): f=Slope((xm+sg*.19*cs,ym,zt-.19*math.sin(pitch)+(.018 if sg>0 else .0)),(sg,0,0),pitch); n=max(int(L/2.2),1); [K.box(f.p(-L/2+(i+.5)*L/n,.018,.095),(L/n+.06*(i<n-1),.024,.21),f.R@rot('z',g.normal(0,.004)),.004,verge) for i in range(n)]
    if M is not None: turned_kit(K,M,k0)
    return zr
ALONGX=lambda x=0.,y=0.:[[0,1,0,x],[-1,0,0,y],[0,0,1,0]]                                 # a roof with its ridge along x: (x,y) -> (y,-x)
def back(f,T): return Fr(f.p(0,-T,0),-f.un)                                             # the same wall from inside: u is mirrored
def walls(K,f,u0,u1,z0,top,holes=(),T=.14,mo='oldwood',mi='larch',zi=None,topi=None,strip_=True,e=.0,flat_=False):
    """a wall of boards with two faces and what its openings look like in between"""
    boards(K,f,u0,u1,z0,top,holes,mo,(.15,.23),.026,0.,strip_); fb=back(f,T); zi=z0 if zi is None else zi; ti=topi or top; boards(K,fb,-u1+e,-u0-e,zi,lambda u:ti(-u),[(-b,-a,c,d) for a,b,c,d in holes],mi,(.13,.19),.018,-.018,False,.002)
    t0,t1,tm=top(u0),top(u1),top((u0+u1)/2); O=[(u0+.02,z0),(u1-.02,z0),(u1-.02,t1-.02)]+([((u0+u1)/2,tm-.04)] if tm>t0+.05 else [])+[(u0+.02,t0-.02)]; sheet(K,f,O,[R4(a+.004,b-.004,max(c,z0+.002),d-.004) for a,b,c,d in holes],'dark',o=-T*.45,h=.6)        # felt between the boards: no light through the joints
    for a,b,c,d in holes:
        casing_(K,f,a,b,c,d,T,mo,mi); zl=max(c,zi+.02)
        for u,s in((-b,-1),(-a,1)): bx(K,fb,(u+s*.032,.012,(zl+d)/2),(.10,.024,d-zl),.004,mi)
        bx(K,fb,(-(a+b)/2,.013,d+.040),(b-a+.19,.026,.095),.004,mi); c>.4 and bx(K,fb,(-(a+b)/2,.022,c-.016),(b-a+.20,.075,.032),.005,mi)
def casing_(K,f,a,b,c,d,T,mo,mi,sill=True):
    m='paint' if mo in('shingle',) else mo; o=(.026-T)/2
    for u in(a+.016,b-.016): bx(K,f,(u,o,(c+d)/2),(.032,T+.030,d-c),.003,mi)
    bx(K,f,((a+b)/2,o,d-.016),(b-a-.064,T+.030,.032),.003,mi); c>.4 and bx(K,f,((a+b)/2,o,c+.014),(b-a-.064,T+.030,.028),.003,mi)
    for u,s in((a,-1),(b,1)): bx(K,f,(u+s*.040,.040,(c+d)/2),(.110,.026,d-c+(.0 if c<.4 else .02)),.004,m)
    bx(K,f,((a+b)/2,.043,d+.045),(b-a+.27,.030,.110),.004,m); bx(K,f,((a+b)/2,.058,d+.108),(b-a+.33,.075,.020),.003,m); c>.4 and bx(K,f,((a+b)/2,.055,c-.022),(b-a+.24,.095,.044),.006,m)
def pin(K,f,u,o,z,r=.0045,m='rust'): K.lathe(f.p(u,o,z),f.un,[(-.001,r),(.0012,r),(.0022,r*.6),(.0026,0)],8,m)
def plankdoor(K,H_,ang,w,h,m='oldwood',side=1,th=.030,ledge='oldwood',iron='iron',n=5,lift=.012,ring=True):
    """a door of planks on two strap hinges. H_: foot of the hinge line; ang: compass of its outer face in degrees (0 = looks to +y); side: 1 if the hinges are on the right hand as one looks at the outer face"""
    a=math.radians(ang); f=Fr(np.asarray(H_,float)+[0,0,lift],(math.sin(a),math.cos(a),0)); s=1. if side<0 else -1.; s=-s; g=house.g; ww=w/n; U=lambda u:s*u         # u runs from the hinge to the lock
    s_=1 if f.ux@np.array([1,0,0])==9 else 1
    for i in range(n): bx(K,f,(U((i+.5)*ww),-th/2+g.normal(0,.0012),h/2),(ww-.0035,th,h+g.normal(0,.002)),.004,m)
    for z in(.28,h-.30): bx(K,f,(U(w/2),-th-.014,z),(w-.07,.028,.125),.005,ledge)
    L=math.hypot(w-.16,h-.72); R=rot('o',math.atan2(h-.72,(w-.16))*(1 if s>0 else -1)*-1); bx(K,f,(U(w/2),-th-.013,h/2),(L-.10,.026,.105),.005,ledge,tilt=R)
    for z in(.28,h-.30):
        bx(K,f,(U(w*.36),.003,z),(w*.72,.006,.036),.0015,iron); K.cyl(f.p(U(-.012),.004,z-.045),f.p(U(-.012),.004,z+.045),.011,14,m=iron); [pin(K,f,U(u),.006,z+.0,.006,iron) for u in(.09,.24,.40,.56) if u<w*.70]; [pin(K,f,U(u),.0,z+q,.004,'rust') for u in((np.arange(n)+.5)*ww) for q in(-.035,.035)]
    if ring: zl=1.02; bx(K,f,(U(w-.07),.004,zl),(.055,.008,.20),.003,iron); K.tube(f.pts(bend(np.array([(U(w-.07),.010,zl+.075),(U(w-.07),.050,zl+.060),(U(w-.07),.050,zl-.060),(U(w-.07),.010,zl-.075)]),.02,5)),.007,10,m=iron); bx(K,f,(U(w-.05),-th-.012,zl+.13),(.18,.022,.030),.003,iron)
    return f
def box5(K,p,L,W,H_,m,g,yaw=0.,t=.012,open_=True,lid=False,a=None):
    """a small wooden case, open at the top"""
    R=rot('z',yaw); q=lambda x,y,z:np.asarray(p,float)+R@np.array([x,y,z],float); K.box(q(0,0,t/2),(L-.002,W-.002,t),R,.0015,m,a); [K.box(q(0,s*(W/2-t/2),H_/2),(L,t,H_),R,.0015,m,a) for s in(-1,1)]; [K.box(q(s*(L/2-t/2),0,H_/2),(t,W-2*t,H_),R,.0015,m,a) for s in(-1,1)]
    if lid: K.box(q(0,0,H_+t/2),(L+.006,W+.006,t),R,.002,m,a)
    return q
def stack(K,f,uL,uR,h,dep,g,r=(.042,.070),neat=.0,m='bark'):
    """split wood, laid as tight as a wall: faces to the front, one row on the other"""
    z=.0; i=0
    while z<h-.03:
        rh=g.uniform(.085,.105); u=uL
        while u<uR-.03:
            w=min(g.uniform(.075,.150),uR-u); w=uR-u if uR-u-w<.05 else w; k=int(g.integers(0,4)); a=u+.0015; b=u+w-.0015; zz=z+.0015; t=z+rh-.0015; mid=(a+b)/2
            P=[[(a,zz),(b,zz),(b,t),(a,t)],[(a,zz),(b,zz),(b-.012,t-.01),(mid,t+.002),(a+.010,t-.012)],[(a,zz+.012),(mid,zz-.002),(b,zz+.014),(b-.004,t),(a+.004,t)],[(a,zz),(b,zz),(b,t-.02),(b-.03,t),(a+.03,t),(a,t-.024)]][k]; P=np.array(P)+g.normal(0,.0025,(len(P),2)); n=len(P); o=dep+g.normal(0,.0022+neat); ii=np.arange(n); j=(ii+1)%n; q=g.random()
            I=grow(P,.0035); v=np.vstack([np.c_[P[:,0],np.full(n,.0),P[:,1]],np.c_[P[:,0],np.full(n,o-.004),P[:,1]],np.c_[I[:,0],np.full(n,o),I[:,1]]]); K.add(f.pts(v[:2*n]),np.stack([ii,n+ii,n+j,j],1),m if k==1 else 'fresh2' if 0 else 'larch',q,tc=v[:2*n][:,[1,0,2]]+g.uniform(0,40)); c=I.mean(0); vv=np.vstack([v[n:],[[c[0],o+.0006,c[1]]]]); K.add(f.pts(vv),np.concatenate([np.stack([ii,n+ii,n+j,j],1),np.stack([n+ii,np.full(n,2*n),n+j,n+j],1)]),'cut',q,tc=np.c_[vv[:,0]-c[0],vv[:,2]-c[1],0*vv[:,0]]); u+=w
        z+=rh; i+=1
    return z
def turf(c,name,X,mead=1.,flip=False,**att):
    """a piece of ground with the material of the valley; X (n,m,3); att: layers of the ground (gravel, path, rock, wet, quay, edge) as numbers or arrays"""
    X=np.asarray(X,float); n,m=X.shape[:2]; r,q=np.meshgrid(np.arange(n-1),np.arange(m-1),indexing='ij'); a=(r*m+q).ravel(); F=np.stack([a,a+1,a+m+1,a+m],1); F=F[:,::-1] if flip else F; ok=np.isfinite(X).all(-1).ravel()[F].all(1); F=F[ok]; v=np.nan_to_num(X.reshape(-1,3)); w=np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,3]]-v[F[:,0]])[:,2].sum(); F=F if w>0 else F[:,::-1]
    A=lambda x:np.broadcast_to(np.asarray(x,float),(n,m)).ravel().astype(np.float32); u=np.unique(F); s=np.zeros(len(v),int); s[u]=np.arange(len(u)); o=mesh(name,v[u],s[F],mat=MAT['ground'],coll=c,attrs={**{k:A(0.)[u] for k in('rock','gravel','path','edge','wet','lane','quay')},'mead':A(mead)[u],**{k:A(x)[u] for k,x in att.items()}}); o.data.shade_smooth(); print('  part %-22s %8d triangles'%(name,2*len(F)),flush=True); return o
def boulder(K,p,s,g,m='mossy',n=26,rough=.14,squash=.75,a=None):
    """a stone from the field: a ball beaten flat on some sides"""
    u=np.linspace(0,2*np.pi,n+1); w=np.linspace(0,np.pi,n//2+1); U,W=np.meshgrid(u,w); d=np.stack([np.sin(W)*np.cos(U),np.sin(W)*np.sin(U),np.cos(W)],-1); r=np.ones(U.shape)
    for _ in range(17): q=g.normal(0,1,3); q/=np.linalg.norm(q); h=g.uniform(.70,.93); k=np.maximum(d@q,1e-3); r=np.minimum(r,np.where(d@q>.2,h/k,9)+.02)
    for f,z in((2.3,.08),(5.1,.05),(11.,.026),(19.,.014)): q=g.uniform(0,6,3); r=r+rough*z/.10*.5*np.sin(d[...,0]*f+q[0])*np.sin(d[...,1]*f+q[1]+d[...,2]*f*.7)*np.cos(d[...,2]*f+q[2])
    s=np.broadcast_to(np.asarray(s,float),3)*[1,1,squash]; R=rot('z',g.uniform(0,6.28)); X=(d*r[...,None]*s)@R.T+np.asarray(p,float); X[:,-1]=X[:,0]; X[0]=X[0].mean(0); X[-1]=X[-1].mean(0); gr(K,X,m,float(g.random()) if a is None else a,True)
def enamelpot(K,p,r,h,m='enamw',rim='bluep',spout=False): K.lathe(p,(0,0,1),[(0,0),(0,r*.92),(.006,r),(h-.006,r),(h,r+.003),(h+.002,r),(h-.002,r-.004),(.010,r-.004),(.008,0)],32,m); K.lathe(np.asarray(p)+[0,0,h-.003],(0,0,1),[(0,r+.0008),(.003,r+.004),(.006,r+.0025),(.006,r-.003)],32,rim)
def mugh(K,p,a,m='enamw',rim='bluep',r=.040,h=.080): enamelpot(K,p,r,h,m,rim); t=np.linspace(-1.2,1.2,12); K.tube(np.array([[p[0]+(r-.003+.028*math.cos(q))*math.cos(a),p[1]+(r-.003+.028*math.cos(q))*math.sin(a),p[2]+h*.5+.029*math.sin(q)] for q in t]),.0042,8,m=m)
def rope_coil(K,p,r,turns,th=.007,m='rope',axis=2,g=None): g=g or house.g; a=np.linspace(0,2*np.pi*turns,int(44*turns)); q=np.stack([(r+.010*np.sin(a*1.31))*np.cos(a),(r+.010*np.cos(a*1.7))*np.sin(a),th+.0045*a/6.28*(1+.3*np.sin(a*.7))+.004*np.sin(a*2.3)],1); q=q if axis==2 else q[:,[0,2,1]] if axis==1 else q[:,[2,0,1]]; K.tube(q+np.asarray(p,float),th,8,m=m)
