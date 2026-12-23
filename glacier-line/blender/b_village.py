"""small things of the village: quay wall, jetty, fences, lamps, benches, fountain, cafe, sail boats -> lib/village.blend"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from b_house import *; import village as V; from village import shore_line,QUAY,VC,pol
Q=np.load(G+'vil.npz')['v']; X0,Y0=Q[0,0,0],Q[0,0,1]
def gz(x,y): return float(map_coordinates(Q[...,2],[[(y-Y0)/.5],[(x-X0)/.5]],order=1)[0])
from scipy.ndimage import map_coordinates
R2=lambda a:np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1.]])
def quay(K):
    a,t,_,L=shore_line(); s0,s1=int(L[QUAY[0]]-1),int(L[QUAY[1]]+1); s=s0+.0
    def at(s): i=min(int(s),len(a)-2); f=s-i; p=a[i]*(1-f)+a[i+1]*f; tt=t[i]*(1-f)+t[i+1]*f; tt/=np.linalg.norm(tt); return p,tt,np.array([-tt[1],tt[0]])          # n points to the water
    for z0,h in((-.95,.44),(-.51,.40),(-.11,.42),(.31,.38),(.69,.36)):
        s=s0-g.uniform(0,.5)
        while s<s1: l=g.uniform(.55,1.25); p,tt,n=at(s+l/2); K.box((*(p+n*(.02+g.normal(0,.012)-.18)),z0+h/2),(l-.016,.42,h-.014),R2(math.atan2(tt[1],tt[0])),.022,'sand' if g.random()<.0 else 'stone',g.random()); s+=l
    s=s0
    while s<s1: l=g.uniform(1.0,1.6); p,tt,n=at(s+l/2); K.box((*(p-n*.13),1.17),(l-.010,.56,.24),R2(math.atan2(tt[1],tt[0])),.028,'step',g.random()); s+=l
    return at,s0,s1
def lamp(K,x,y,z):
    K.lathe((x,y,z),(0,0,1),[(0,0),(0,.13),(.06,.13),(.09,.09),(.55,.075),(.60,.095),(.64,.055),(3.55,.034),(3.60,.055),(3.64,.03),(3.70,.03)],14,hi['iron']); f=Fr((x,y,z+3.72),(0,-1,0)); K.lathe((x,y,z+3.70),(0,0,1),[(0,0),(0,.10),(.03,.11),(.04,.09)],8,hi['iron']); K.lathe((x,y,z+4.10),(0,0,1),[(0,.20),(.05,.18),(.16,.05),(.24,.02),(.24,0)],8,hi['iron'])
    for i in range(6): t=i*np.pi/3; K.cyl((x+.095*np.cos(t),y+.095*np.sin(t),z+3.73),(x+.165*np.cos(t),y+.165*np.sin(t),z+4.11),.007,5,m=hi['iron'])
    K.lathe((x,y,z+3.76),(0,0,1),[(0,0),(0,.035),(.06,.05),(.16,.05),(.24,.02),(.25,0)],10,hi['lace'])
def seat(K,x,y,z,a,l=1.8): f=Fr((x,y,z),(math.sin(a),-math.cos(a),0)); bench(K,f,0,l)
def fence(K,pts,gate=()):
    P=resample(np.c_[pts,np.zeros(len(pts))],2.25)[:,:2]; T=[]
    for x,y in P: z=gz(x,y); K.cyl((x,y,z-.4),(x+g.normal(0,.015),y+g.normal(0,.015),z+1.08+g.normal(0,.02)),.052,10,r1=.047,m=hi['shingle'],a=g.random()); T.append((x,y,z))
    for (x0,y0,z0),(x1,y1,z1) in zip(T[:-1],T[1:]):
        d=np.array([x1-x0,y1-y0,z1-z0]); l=np.linalg.norm(d); ux=d/l; n=np.cross([0,0,1.],ux); n/=np.linalg.norm(n); w=np.cross(ux,n); R=np.stack([ux,n,w],1)
        for h in(.38,.68,.97): K.box((np.array([x0,y0,z0])+np.array([x1,y1,z1]))/2+[0,0,h+g.normal(0,.012)]+n*.062,(l+.18,.030,.105),R,.008,'shingle',g.random())
def jetty(K,at,s,L=27.,w=2.1,z=.72):
    p,tt,n=at(s); A=np.array([*p,0.]); u=np.array([*n,0.]); v=np.array([*tt,0.]); R=np.stack([v,u,[0,0,1.]],1); P=lambda a,b,c:A+u*a+v*b+np.array([0,0,c])
    for i in range(int(L/.148)): K.box(P(.35+i*.148,g.normal(0,.006),z),(w+g.normal(0,.02),.138,.042),R,.005,'shingle',g.random())
    for b in(-w/2+.22,w/2-.22): K.box(P(L/2+.3,b,z-.11),(.12,L,.17),R,.01,'trim')
    pts=[]
    for i,a in enumerate(np.arange(1.6,L+.5,3.15)):
        for b in(-w/2-.07,w/2+.07): h=z+(.95 if i%2==0 else .10); q=P(a,b,h); K.cyl(P(a,b,-4.2),q,.105,14,r1=.095,m=hi['shingle'],a=g.random()); pts.append(q)
        K.box(P(a,0,z-.27),(w+.3,.13,.15),R,.01,'trim')
    return P,pts,math.atan2(v[1],v[0])
def fountain(K,x,y,z):
    n=8; a=np.arange(n)*2*np.pi/n+np.pi/8
    for r0,r1,h0,h1 in((1.62,1.44,0,.66),):
        for i in range(n):
            t0,t1=a[i],a[i]+2*np.pi/n; q=lambda r,t,h:(x+r*math.cos(t),y+r*math.sin(t),z+h); v=[q(r0,t0,-.2),q(r0,t1,-.2),q(r0,t1,h1),q(r0,t0,h1),q(r1,t0,h1),q(r1,t1,h1),q(r1,t1,.25),q(r1,t0,.25)]; K.add(v,[[0,1,2,3],[3,2,5,4],[4,5,6,7]],'sand',g.random())
    for r,h0,h1 in((1.70,.60,.70),): K.lathe((x,y,z+h0),(0,0,1),[(0,1.40),(0,r),(h1-h0,r),(h1-h0,1.40)],8,hi['step'])
    K.lathe((x,y,z),(0,0,1),[(.0,.34),(.5,.34),(.62,.26),(1.75,.20),(1.80,.28),(1.98,.28),(2.04,.16),(2.25,.24),(2.42,.10),(2.55,0)],16,hi['sand']); c=np.linspace(0,2*np.pi,49)[:-1]; K.add(np.vstack([np.c_[x+1.43*np.cos(c),y+1.43*np.sin(c),np.full(48,z+.55)],[[x,y,z+.55]]]),[[i,(i+1)%48,48,48] for i in range(48)],'glass')
    for i in range(4): t=i*np.pi/2; f=Fr((x,y,z),(math.cos(t),math.sin(t),0)); K.tube(f.pts(bend(np.array([(0,.18,1.55),(0,.62,1.60),(0,.70,1.50)]),.06,6)),.020,8,m=hi['brass']); K.tube(f.pts(np.array([(0,.70+.10*s_,1.50-.94*s_**1.6) for s_ in np.linspace(0,1,9)])),.012,6,m=hi['lace'])
    for i in range(8): t=i*np.pi/4; GER.append((x+1.60*math.cos(t+np.pi/8),y+1.60*math.sin(t+np.pi/8),z+.72,t+np.pi/8-np.pi/2+np.pi*0,.9,int(g.integers(0,5))))
CHAIR=[]; LAID={(2,0,0),(2,0,2),(1,0,1),(1,0,3),(1,0,0),(2,1,1)}                             # chairs, and those with a cup and a glass in front of them
def cafe(K,x,y,z,a,n=5):
    f=Fr((x,y,z),(math.sin(a),-math.cos(a),0))
    for i in range(n):
        for j in range(2):
            u,o=(i-(n-1)/2)*2.7+g.normal(0,.08),1.6+j*2.7+g.normal(0,.08); K.lathe(f.p(u,o,0),(0,0,1),[(0,.22),(.02,.22),(.05,.03),(.70,.03),(.72,.38),(.745,.40),(.75,.38),(.75,0)],20,hi['iron'])
            for k in range(4):
                t=k*np.pi/2+g.normal(0,.25)+.5; c=np.array([u+.72*math.cos(t),o+.72*math.sin(t)]); od=f.R@np.array([math.cos(t),math.sin(t),0]); fc=Fr(f.p(c[0],c[1],0),od); CHAIR.append((i,j,k,*f.p(c[0],c[1],0),od[0],od[1])); (i,j,k) in LAID and [K.lathe(f.p(u+r_*math.cos(t+a_),o+r_*math.sin(t+a_),.75),(0,0,1),q_,14,hi[m_]) for r_,a_,q_,m_ in((.245,.18,[(0,0),(.004,.072),(.012,.078),(.012,.040),(.016,.026),(.040,.038),(.070,.041),(.070,.037),(.050,.0)],'trim'),(.20,-.42,[(0,0),(0,.030),(.13,.036),(.13,.033),(.10,0)],'glass'))]; bx(K,fc,(0,0,.45),(.42,.42,.03),.01,'board'); bx(K,fc,(0,.20,.72),(.40,.025,.16),.008,'board'); [K.cyl(fc.p(p_,q_,0),fc.p(p_*.92,q_*.92,.45 if q_<0 else .80),.011,6,m=hi['iron']) for p_ in(-.18,.18) for q_ in(-.18,.18)]
            if j==0 or i%2==0:
                K.cyl(f.p(u,o,0),f.p(u,o,2.62),.024,10,m=hi['trim']); m_=8; e=np.linspace(0,2*np.pi,m_+1); R_=1.42; top=f.p(u,o,2.62)
                for k in range(m_): p0,p1=[f.p(u+R_*math.cos(q),o+R_*math.sin(q),2.16) for q in(e[k],e[k+1])]; md=(p0+p1)/2+[0,0,.05]; K.add([top,p0,md,p1],[[0,1,2,3]],'shutter',(k%2)*.8+.1); K.add([p0,p1,p1-[0,0,.16],p0-[0,0,.16]],[[0,1,2,3]],'shutter',((k+1)%2)*.8+.1)
def sailboat(K,L=7.6,B=2.4,main=True):
    n=29; y=np.linspace(-L/2,L/2,n); u=(y+L/2)/L; hb=B/2*np.where(u<.6,1-(1-np.minimum(u/.6,1))**1.9,1-.30*(np.maximum(u-.6,0)/.4)**1.7); hb[0]=.02; sh=.78+.30*(1-u)**2.2; prof=[(0,-.45),(.55,-.32),(.88,-.02),(.97,.35),(1.,1.)]
    for sd in(-1,1):
        P=np.array([[(sd*hb[i]*a,y[i],b*sh[i] if b>0 else b*(1-.6*abs(2*u[i]-1)**2)) for a,b in prof] for i in range(n)]); K.grid(P,hi['paint'],flip=sd>0); K.tube(P[:,-1],.028,6,m=hi['board'])
        D=np.stack([P[:,-1],P[:,-1]*[0,1,1]+[0,0,.06]],1); K.grid(D,hi['board'],flip=sd>0)
    K.box((0,.2,1.05),(1.25,2.3,.34),None,.10,'paint'); K.add([(hb[-1]*q,L/2,b*sh[-1]) for q,b in((-1,1.),(1,1.),(.97,.35),(-.97,.35))],[[0,1,2,3]],'paint'); my=-.75; H=9.6; K.cyl((0,my,.8),(0,my,H),.055,10,r1=.035,m=hi['zinc']); K.cyl((0,my+.05,1.75),(.42,my+3.5,1.85),.040,8,m=hi['zinc'])
    def sail(p0,p1,p2,bl,m):
        a=np.linspace(0,1,15); A=[]
        for s in a: l0=np.array(p0)*(1-s)+np.array(p2)*s; l1=np.array(p1)*(1-s)+np.array(p2)*s; A.append([l0*(1-q)+l1*q+np.array([bl*math.sin(q*np.pi*.9)*(1-s*.7)*(1.0),0,0]) for q in a])
        K.grid(np.array(A),hi[m])
    sail((0,my+.07,1.85),(.40,my+3.35,1.95),(0,my+.07,H-.15),.42,'cap'); sail((0,-L/2+.15,1.1),(.55,my+.25,1.55),(0,my-.03,H*.80),.36,'cap')
    for p in((0,-L/2+.1,1.1),(B/2*.95,my+.5,.95),(-B/2*.95,my+.5,.95),(0,L/2-.05,.9)): K.cyl((0,my,H-.1),p,.006,4,m=hi['iron'])
if __name__=='__main__':
    reset(); st=dict(log='brown',grey=.2,shutter=[(.62,.56,.46),(.42,.025,.02)]); ms=house_mats(st)
    pr=paint_h('parasol',[(.5,.5,.5)],.8,.12); t_=NT.__new__(NT)
    m,t=material('parasol2'); a=ATT(t,'a'); c=t.ramp(a,[(.0,(.46,.022,.018)),(.5,(.72,.68,.58))]); [setattr(x.color_ramp,'interpolation','CONSTANT') for x in t.n if x.bl_idname=='ShaderNodeValToRGB']; d=t('MixShader',{0:.35,1:t('BsdfDiffuse',{'Color':c}),2:t('BsdfTranslucent',{'Color':c})}); t.surf(d); ms[hi['shutter']]=m
    C=bpy.data.collections.new('village'); bpy.context.scene.collection.children.link(C); GC=bpy.data.collections.new('_ger'); bpy.context.scene.collection.children.link(GC); gm=[hmesh(f'vger{i}',geranium(60+i),ms,GC).data for i in range(5)]; GER.clear()
    K=HK(); at,s0,s1=quay(K); P_,moor,ja=jetty(K,at,s0+(s1-s0)*.52)
    for s in np.arange(s0+6,s1-3,17.): p,tt,n=at(s); q=p-n*1.5; lamp(K,*q,gz(*q))
    for s in np.arange(s0+11,s1-3,17.): p,tt,n=at(s); q=p-n*2.3; seat(K,*q,gz(*q)+.02,math.atan2(n[0],-n[1]))
    fence(K,[(-233,2113.5),(-222,2107.6),(-213.5,2104.6),(-206.6,2103.2)]); fence(K,[(-203.2,2102.2),(-196,2099.4),(-187.5,2095.4),(-180,2089)]); fence(K,[(-216,2151.5),(-219,2163),(-226,2166.5),(-240,2163.5)]); fence(K,[(-190,2141),(-180,2152),(-172,2163)]); fence(K,[(-256,2128),(-246,2136),(-236,2134)])
    fx,fy=-203.6,2188.; fountain(K,fx,fy,gz(fx,fy)-.02); cafe(K,-221.6,2239.7,gz(-221.6,2242.4)+.01,math.pi,3)
    o=hmesh('village_parts',K,ms,C)
    for j,(x,y,z,rz,L,k) in enumerate(GER): q=bpy.data.objects.new(f'vger_{j}',gm[k]); q.location=(x,y,z); q.rotation_euler=(0,0,rz); q.scale=(L,1,1); C.objects.link(q)
    for i,(kw,sm) in enumerate(((dict(),(.70,.70,.68)),(dict(L=6.4,B=2.1),(.02,.06,.18)))): K=HK(); sailboat(K,**kw); Cs=bpy.data.collections.new(f'sail_{i}'); bpy.context.scene.collection.children.link(Cs); m2=list(ms); mm,t=material('sail'); q=t('MixShader',{0:.45,1:t('BsdfDiffuse',{'Color':(.82,.81,.78,1)}),2:t('BsdfTranslucent',{'Color':(.82,.81,.77,1)})}); t.surf(q); m2[hi['cap']]=mm; m2[hi['paint']]=plain(f'hull{i}',sm,.25,coat=.6); hmesh(f'sail_{i}_m',K,m2,Cs)
    np.savez(G+'cafe.npz',c=np.array(CHAIR)); np.savez(G+'moor.npz',p=np.array(moor),a=ja,tip=P_(27.4,0,0),root=P_(0,0,0)); bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/village'+('_light' if os.environ.get('LIGHT') else '')+'.blend'); print('SAVED village',len(o.data.vertices))
