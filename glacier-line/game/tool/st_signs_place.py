"""where the signs stand. Runs outside of Blender"""
from st_signs_base import *; from roads import height; from ground import runs
H_=height(); ground=lambda x,y:float(H_(np.array([float(x)]),np.array([float(y)]))[0])
TUBES=[(-1500,-1252),(-1037,-954),(-568,-445),(0,836),(931,1072),(1149,1511),(1541,1571),(1726,1808),(2788,3522),(3653,3691),(4548,5000)]; SPANS=[(-1184,-1132),(-845,-745),(-627,-587),(-317,-261),(-136,0),(1095,1126),(2230,2262),(2333,2372),(3540,3631),(3960,4081),(4184,4431)]
S_=lambda *q:(lambda S:([S.box(*x) for x in q],S)[1])(Solid())
def place(b):
    end(b)
    for n in('farm','road','rail'):
        if n+'_' in globals(): globals()[n+'_'](b)
    b.slots(lamp=['sg_glow_red','sg_glow_lamp']); b.J['pictures']['st_signs_table']='timetable of the bus, a notice of the railway and a plan of the valley, drawn for this game'
def end(b):
    """metre -1424.6 the wall, -1409 the buffer stop"""
    m=lambda n:'signs_end_'+n; W=on('rail',-1424.6,level=True); u=2.72
    b.model(m('wall'),'tunnel',[W],shape=S_(((-u,-.60,-1.6),(u,.0,5.75),'stone'))); b.model(m('gate'),'thing',[W],shape=S_(((-1.66,-.12,0),(1.66,-.02,3.95),'metal')))
    b.model(m('board'),'thing',[W]); b.model(m('lamp'),'thing',[W]); b.model(m('lamp_glow'),'thing',[W]); b.lamp(times(W,(-2.02,.385,2.90)),(0,0,-1),(1.,.66,.30),300.,14.,(66.,88.),.05)
    P=on('rail',-1409.); b.model(m('buffer'),'thing',[P],shape=S_(((-1.20,-.02,-.30),(1.20,.34,1.35),'wood'),((-.62,-1.55,-.30),(-.44,0,.55),'metal'),((.44,-1.55,-.30),(.62,0,.55),'metal'))); b.model(m('lamp_red'),'thing',[P]); b.model(m('lamp_red_glow'),'thing',[P]); b.lamp(times(P,(0,.19,1.47)),P[:,1],(1.,.03,.015),40.,9.,(20.,80.),.055)
    N=on('rail',-1423.45,3.42,1.15,90.-180.,level=True); b.model(m('phone'),'thing',[N],shape=S_(((-.20,0,-.22),(.20,.16,.22),'metal')))
    Q=on('rail',-1420.6,2.02,-.88,level=True); b.model(m('sleepers'),'thing',[Q],shape=S_(((-.27,-1.02,0),(.27,1.02,.70),'wood'),((.27,-.85,0),(.47,.95,.27),'metal'),((-.16,1.10,0),(.22,1.62,.27),'wood')))
    b.model('signs_railing_end','thing',[on('rail',-138.95,-2.168,0,180,level=True),on('rail',-189.34,2.168,0,180,level=True)],shape=S_(((-.03,-.10,-.90),(.03,.40,.42),'metal')))

# ---- the railway
def masts():
    q=np.load(PL+'track.npz'); x,p=line('rail'); a=np.concatenate([q[k].reshape(-1,3,4)[:,:,3] for k in q.files if 'mast' in k or 'anchor' in k]); return np.sort(x[cKDTree(p).query(a)[1]])
def beside(m,o,yaw,want=(-1.05,.10)):
    """on the ground beside the track, o metres right of its middle, or None when there is no ground at the right height"""
    M=on('rail',m,o,0,yaw,level=True); z=on('rail',m)[2,3]; q=[ground(*times(M,(x,y,0))[:2]) for x,y in((0,0),(.18,0),(-.18,0),(0,.18),(0,-.18))]; M[2,3]=min(q[0],np.mean(q)); return M if want[0]<q[0]-z<want[1] and max(q)-min(q)<.16 else None
def plates(put):
    # number plates on the stones beside the mouths, on the right of who goes in
    for x,n,low in TUN:
        d=1 if low else -1; best=None; F=on('rail',x+d*3.); T3=around(['tunnel','bridges'],F[:,3],7.); 
        if x==0: v,f=mesh('portal_stones'); t=v[f]; T3=np.concatenate([T3,t[(np.abs(t.mean(1)[:,:2]-F[:2,3])<8).all(1)]])
        l=(T3-F[:,3])@F[:,:3]; l=l*[-d,1,1]; T3=T3[(l[...,0].max(1)>2.5)&(l[...,0].min(1)<4.1)&(l[...,2].max(1)>1.1)&(l[...,2].min(1)<2.9)&(np.abs(l[...,1]).min(1)<5)]
        for r in np.arange(2.95,3.7,.1):
            for z in np.arange(1.5,2.6,.1):
                M=on('rail',x+d*3.,-d*r,z,0 if low else 180,level=True); D=flat(T3,M,.50,.38,n=4)
                if not np.isfinite(D).all(): continue
                k=D.max()-D.min()+.02*abs(r-3.15)+.02*abs(z-2.05)
                if best is None or k<best[0]: best=(k,M,D)
        if best is None: print('no flat place for the plate of tunnel',n,low); continue
        k,M,D=best; M=M.copy(); M[:,3]-=M[:,1]*(D.min()-.004); put('tunnel_%02d'%n,M); print('  plate',n,'lower' if low else 'upper','hollow %.0f mm'%(1000*(D.max()-D.min())))
    # kilometres: on posts, in the tunnels on the wall
    for t,x in((q,q*1000-1500.) for q in(.5,1.,2.,2.5,3.,4.5,5.)):
        F=on('rail',x,level=True); T3=around(['tunnel'],F[:,3],7.,skip=('ceil','lamp')); best=None; l=(T3-F[:,3])@F[:,:3]; T3=T3[(l[...,2].max(1)>1.4)&(l[...,2].min(1)<2.7)&(np.abs(l[...,1]).min(1)<3.4)]
        for u in np.arange(-3,3.01,.25):
            for sd in(1,-1):
                for z in(1.75,2.05,2.35):
                    M=on('rail',x+u,0,z,-90*sd,level=True); D=flat(T3,M,.40,.30,4.,4)                       # the board looks to the track
                    if np.isfinite(D).all():
                        k=D.max()-D.min()+.01*abs(u)+.02*(sd<0)+(9 if D.min()<2.31 else 0)
                        if best is None or k<best[0]: best=(k,M,D,u,sd)
        k,M,D,u,sd=best; M=M.copy(); M[:,3]-=M[:,1]*(D.min()-.006); put('kmw_'+('%.1f'%t).replace('.','_'),M); print('  km',t,'moved %.2f m, side %d, %.2f from the middle, hollow %.0f mm'%(u,sd,D.min(),1000*(D.max()-D.min())))
def rail_(b):
    m_=lambda n:'signs_'+n; P={}; T=[]; MA=masts(); put=lambda n,M:(P.setdefault(m_(n),[]).append(M),T.append(M[:,3])); G=b.S; far=lambda M,r:not T or np.linalg.norm(np.array(T)-M[:,3],axis=1).min()>r
    free=lambda m,g=6.:4440>m>-1420 and not any(a-g<m<e+g for a,e in TUBES) and not any(a-g<m<e+g for a,e in SPANS) and not -196<m<2 and np.abs(MA-m).min()>1.6
    # number plates and tunnel kilometres are searched with rays, that takes long: kept in geo/st_signs_plates.npz (delete it after tunnels or mouths were changed)
    KEEP=B+'geo/st_signs_plates.npz'
    if os.path.exists(KEEP): k_=np.load(KEEP); [put(n,M) for n in k_.files for M in k_[n]]
    else: plates(put); np.savez(KEEP,**{n[6:]:np.array(M) for n,M in P.items()})
    def stand(n,m,yaw,sides=(1,),o0=2.62,turn=0.,r=1.5):
        for u in(0,.8,-.8,1.6,-1.6,2.4,-2.4,3.5,-3.5,5,-5,7,-7,10,-10,14,-14):
            for sd in sides:
                for o in(o0,o0+.15,o0+.3):
                    if not free(m+u): continue
                    M=beside(m+u,sd*o,yaw+turn)
                    if M is not None and far(M,r): put(n,M); return True
        print('no place for',n,m); return False
    rng=np.random.default_rng(3); [stand('km_'+t.replace('.','_'),float(t)*1000-1500,0,(1,-1)) for t in('3.5','4.0')]
    for k in range(1,60):
        m=k*100-1500
        if k%5 and free(m): stand('hm_%d'%(k%10),m,0,(1,-1),2.50,rng.normal(0,4))
    # whistle boards before the tunnels, for both directions; speed boards where the bends change
    for m,d in((-1112,1),(-690,1),(-228,1),(884,1),(1655,1),(2640,1),(1905,-1),(-900,-1),(-420,-1),(3830,-1)): stand('whistle',m,180 if d>0 else 0,(d,-d),2.62,rng.normal(0,5))
    x,p=line('rail'); xs=np.arange(-1400,4440,2.); q=np.stack([np.interp(xs,x,p[:,i]) for i in(0,1)],1); a=np.unwrap(np.arctan2(*np.gradient(q,axis=0).T[::-1])); from scipy.ndimage import gaussian_filter1d as gf,minimum_filter1d as mf; kv=np.sqrt(.85/np.maximum(np.abs(gf(np.gradient(a,xs),6)),1e-5))*3.6; kv=mf(kv,41); c=np.where(kv<41,35,np.where(kv<53,45,60)); r=[]; i0=0
    for i in range(1,len(c)+1):
        if i==len(c) or c[i]!=c[i0]: (r.append([xs[i0],int(c[i0])]) if (xs[min(i,len(c)-1)]-xs[i0]>=110 and (not r or r[-1][1]!=c[i0])) else None); i0=i
    print('  speeds',[(int(m),v) for m,v in r]) 
    for e in r[1:]:
        while not free(e[0]): e[0]+=2.                                                 # in a tunnel: at its lower end
    [stand('speed_%d'%v,m,180,(1,-1),2.64,rng.normal(0,4),7.) for m,v in r[1:]]; [stand('speed_%d'%v,m,0,(-1,1),2.64,rng.normal(0,4),7.) for (m,_),(_,v) in zip(r[1:],r[:-1])]
    for n,M in P.items():
        k=n[6:]; sh=None
        if k[:3]=='hm_': sh=S_(((-.10,-.07,-.2),(.10,.07,.45),'stone'))
        elif k[:3]=='km_' or k[:5] in('whist','speed'): sh=S_(((-.05,-.05,-.3),(.05,.05,2.2),'metal'))
        b.model(n,'thing',M,shape=sh)
    print('  railway:',{k[6:]:len(v) for k,v in P.items()})
# ---- the roads
def others():
    """middle lines of all roads and paths, with their half width"""
    q=ways(); L=[]; 
    for n in ROADS: P=q[n+'_P'][:,:2]; hw=q[n+'_hw'].max(0); L.append((n,cKDTree(P),hw))
    for n in('lane_water','road_corner'): L.append((n,cKDTree(line(n)[1][:,:2]),np.full(len(line(n)[1]),3.1)))
    return L
RAILS=cKDTree(line('rail')[1][:,:2])
def clear(L,p,own,r=.6):
    """at least r beside every other road, its own included, and 2.3 m from the middle of the rails"""
    for n,t,hw in L:
        d,i=t.query(p[:2]); lim=hw[i]+(.05 if n==own else r)
        if d<lim: return False
    d,i=RAILS.query(p[:2]); return d>2.9 or abs(line('rail')[1][i,2]-p[2])>7
def road_(b):
    q=ways(); L=others(); par=tree('walls',['parapet']); cop=tree('walls',['coping']); bp=tree('bridges',['parapet']); town=tree('town',['chalet','town_','barn','church']); g=np.random.default_rng(11); P={}; T=[np.zeros(3)]; put=lambda n,M:(P.setdefault('signs_'+n,[]).append(M),T.append(M[:,3])); far=lambda p,r:np.linalg.norm(np.array(T)-p,axis=1).min()>r; SP=2.5; length={}
    def edge(n,j,x,o):
        """point o metres outside of the edge of the road at the metre x"""
        s=q[n+'_s']; sg=(1,-1)[j]; f=lambda v:np.interp(x,s,v); c=np.array([f(q[n+'_P'][:,i]) for i in range(3)]); r=np.array([f(q[n+'_R'][:,i]) for i in(0,1)]); r/=np.linalg.norm(r); e=c[:2]+sg*r*(f(q[n+'_hw'][j])+o); return np.array([*e,ground(*e)]),c[2],r*sg
    for n in('gorge','forest','ridge'):
        s,Z,hw,z,br=(q[n+'_'+k] for k in('s','P','hw','z','br')); O=.14 if n=='gorge' else .62; tot=0
        for j,sg in((0,1),(1,-1)):
            E=np.c_[Z[:,:2]+q[n+'_R'][:,:2]*sg*(hw[j]+.4)[:,None],Z[:,2]]; m=(Z[:,2]-np.nanmin(z[j][:,3:],1)>2)&(par.query(E)[0]>2.2)&(cop.query(E)[0]>1.6)&(bp.query(E)[0]>3)&~br; m=np.array([k and clear(L,e,n,.8) for k,e in zip(m,E)])
            for a,e in runs(m,5):
                a,e=float(s[a]),float(s[min(e,len(s)-1)]); x=a; p,zr,r=edge(n,j,x,O); Q=[(p,r)]
                while x<e:
                    y=x+SP
                    for _ in range(5): p2,zr,r2=edge(n,j,y,O); y+=max(min(SP-np.linalg.norm(p2-Q[-1][0]),1.),-1.)
                    if y>=e+3: break
                    Q.append((p2,r2)); x=y
                if len(Q)<3 or any(abs(u[0][2]-v[0][2])>.95 for u,v in zip(Q,Q[1:])): Q=Q if len(Q)>=3 else []
                hit=g.integers(1,max(len(Q)-2,2)) if len(Q)>6 and g.random()<.4 else -1
                for i,(p,r) in enumerate(Q):
                    k=min(i,len(Q)-2); d=Q[k+1][0]-Q[k][0]; yaw=math.degrees(math.atan2(d[0],d[1])); pi=math.degrees(math.asin(d[2]/np.linalg.norm(d))); kind='f' if i==hit+1 and hit>=0 else str(g.choice(list('abcde'),p=[.24,.22,.25,.22,.07])); lean=g.normal(0,1.3); put('post_'+kind,at(p[0],p[1],p[2],yaw+180*int(g.random()<.5)*(kind!='f'),g.normal(0,1.),lean))
                    if i<len(Q)-1: put('guard_'+('c' if i==hit else str(g.choice(['a','b'],p=[.72,.28]))),at(*p,yaw,pi)); tot+=SP
                    if i==0: put('guard_stub',at(*p,yaw+180,-pi))
                    if i==len(Q)-1: put('guard_stub',at(*p,yaw,pi))
        length[n]=tot
    print('  guard rails, metres:',length)
    def stand(n,road,j,x,o,yaw,turn=0.,r=1.6,seek=range(0,40),slope=.5,wall=1.1):
        """beside a road: j 0 right 1 left of its growing metres; yaw 0 looks towards growing metres"""
        for u in seek:
            for y in({x+u,x-u}):
                s=q[road+'_s']
                if not 2<y<s[-1]-2: continue
                i=int(np.searchsorted(s,y)); 
                if q[road+'_br'][max(i-6,0):i+6].any(): continue
                p,zr,rr=edge(road,j,y,o); w=max(abs(edge(road,j,y,o+k)[0][2]-p[2]) for k in(-.2,.2)); c=min(cop.query([*p[:2],zr])[0],par.query([*p[:2],zr])[0])
                if zr-.75<p[2]<zr+.55 and w<slope*.2+.04 and far(p,r) and clear(L,p,road) and c>wall and town.query(p)[0]>9:
                    f=np.array([-rr[1],rr[0]])*(1,-1)[j]; put(n,at(*p,math.degrees(math.atan2(f[0],f[1]))+yaw+turn,*(g.normal(0,1.3,2) if n[:5]=='road_' else (0,0)))); return y
        n[:8]!='snowpole' and print('no place for',n,road,x); return None
    for road,o,ks in(('gorge',.36,(1,2,3)),('forest',.72,(1,2)),('ridge',.72,(1,2,3,4)),('east',.40,(1,2,3,4)),('west',.40,(1,2,3))): [stand('kmstone_%d'%k,road,0,k*1000,o,0,g.normal(0,4),1.2,range(0,60),1.,.35) or stand('kmstone_%d'%k,road,1,k*1000,o,0,g.normal(0,4),1.2,range(0,60),1.,.35) for k in ks]
    # warning signs: before sharp bends after a straight, for both directions
    A=gauss(q['gorge_k'],3); N=0
    for d,ms in((1,(72,890,1534,2155,2485,2640,2990,3410)),(-1,(3515,3272,2878,2632,2288,1822,1612,1172,1060,160))):
        for m in ms: w=(A[m:m+110] if d>0 else -A[max(m-110,0):m][::-1]); w=w[np.abs(w)>1/28.]; N+=1; stand('road_'+('zig' if (w>0).any() and (w<0).any() else 'bend_l' if w.mean()>0 else 'bend_r'),'gorge',0 if d>0 else 1,m,.52,180 if d>0 else 0,g.normal(0,4),1.6,range(0,22),1.2,.40)
    print('  bends',N); stand('road_steep','gorge',0,175,.52,180); stand('road_rocks','gorge',0,560,.52,180); stand('road_rocks','gorge',1,2480,.52,0); stand('road_narrow','forest',1,2490,1.0,0) if 0 else None; stand('road_narrow','forest',0,22,1.0,180); stand('road_narrow','ridge',1,q['ridge_s'][-1]-25,1.0,0); stand('road_steep','ridge',1,q['ridge_s'][-1]-70,1.0,0,0,1.6,range(0,60),1.2,.4); stand('road_narrow','ridge',0,25,1.0,180)
    n=0
    for i,x in enumerate(np.arange(18,q['ridge_s'][-1]-12,27.)): n+=stand('snowpole_'+'abcd'[g.choice(4,p=[.3,.3,.28,.12])],'ridge',i%2,x+g.normal(0,1.5),.40+g.uniform(0,.15),g.uniform(0,360),0.,1.0,range(0,5),1.2) is not None
    globals().get('bus',lambda *a:None)(b,L)
    SH=dict(post=S_(((-.09,-.09,-.3),(.09,.09,1.03),'stone')),guard_=S_(((-.035,0,.30),(.035,2.5,.86),'metal')),kmstone=S_(((-.13,-.10,-.3),(.13,.10,.68),'stone')),road_=S_(((-.04,-.04,-.3),(.04,.04,2.4),'metal')),snowpole=S_(((-.035,-.035,-.3),(.035,.035,2.2),'wood')))
    for n,M in P.items(): k=n[6:]; b.model(n,'thing',M,shape=None if k=='guard_stub' else next((v for a,v in SH.items() if k.startswith(a)),None))
    print('  roads:',{k[6:]:len(v) for k,v in P.items()})
def gauss(a,s): from scipy.ndimage import gaussian_filter1d; return gaussian_filter1d(np.asarray(a,float),s)
# ---- hiking signs, fences, trough, gate
def farm_(b):
    P={}; put=lambda n,M:P.setdefault('signs_'+n,[]).append(M); g=np.random.default_rng(21); L=others()
    def way(x,y,arms):
        """a post at (x,y); arms: (sign, point to which it shows)"""
        z=ground(x,y); put('waypost',at(x,y,z)); 
        for i,(n,t) in enumerate(arms):
            d=np.array(t,float)[:2]-(x,y); h=2.42-.185*i; put('way_'+n,at(x+.035*(h/2.62),y-.02*(h/2.62),z+h,math.degrees(math.atan2(d[1],-d[0]))+g.normal(0,2)))
        if not clear(L,np.array([x,y,z]),'',.45): print('  hiking sign near a road',x,y)
    for path,m,arms in WAYPOSTS:
        l,p=line(path); best=None
        for u in np.arange(m,m+14*(1 if m>=0 else -1),.5*(1 if m>=0 else -1)):
            for sd in((1.25,-1.25,1.7,-1.7) if path[:4]=='path' else (3.6,-3.6,3.9,-3.9,4.3,-4.3)):
                M=on(path,u if u>=0 else l[-1]+u,sd,level=True); x,y=M[:2,3]; z=ground(x,y); k=[ground(x+a,y+c)-z for a,c in((.25,0),(-.25,0),(0,.25),(0,-.25))]
                if best is None and clear(L,np.array([x,y,z]),'',.65) and max(np.abs(k))<.16 and abs(z-M[2,3])<.8 and np.linalg.norm(line(path)[1][:,:2]-(x,y),axis=1).min()>1.: best=(x,y)
        if best is None: print('no place for a hiking sign',path,m); continue
        way(*best,[(n,on(a,b)[:2,3] if b>=0 else on(a,line(a)[0][-1]+b)[:2,3]) for n,a,b in arms])
    def fence(Q,gaps=()):
        """along the points Q: posts every 2.6 m, on the ground"""
        Q=np.asarray(Q,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; f=lambda u:(lambda x,y:np.array([x,y,ground(x,y)]))(*[np.interp(u,s,Q[:,i]) for i in(0,1)]); u=0.; p=f(0.); D=[p]
        while True:
            v=u+1.5
            while v<=s[-1] and np.linalg.norm(f(v)-p)<2.6: v+=.02
            if v>s[-1]: break
            u,p=v,f(v); D.append(p)
        for i,(a,c) in enumerate(zip(D,D[1:])): d=c-a; put('fence_'+str(g.choice(['a','b','c'],p=[.45,.37,.18])),at(*a,math.degrees(math.atan2(d[0],d[1])),math.degrees(math.asin(d[2]/np.linalg.norm(d)))))
        put('fence_post',at(*D[-1],g.uniform(0,360))); bad=[tuple(p.round(0)) for p in D if not clear(L,p,'',.55)]; bad and print('  fence near a road',bad[:4]); return D
    n=sum(len(fence([on(*a[:3])[:2,3] if isinstance(a[0],str) else a for a in Q]))-1 for Q in FENCES); print('  fences, metres:',n*2.6)
    C=[(x,y,yaw) for x in np.arange(TROUGH[0]-4,TROUGH[0]+4.1,1.) for y in np.arange(TROUGH[1]-4,TROUGH[1]+4.1,1.) for yaw in range(0,180,20)]; W=np.array([[times(at(*c[:2],0,c[2]),(u,v,0))[:2] for u,v in((-1.2,0),(0,0),(1.2,0),(-.86,-.47),(0,.6),(1.2,.6))] for c in C]); Z=H_(W[...,0].ravel(),W[...,1].ravel()).reshape(len(C),-1); i=np.ptp(Z,1).argmin(); best=(np.ptp(Z[i]),*C[i],Z[i].max()); q=(0,best[0]); _,x,y,yaw,z=best; M=at(x,y,z-.03,yaw); print('  trough, ground differs %.2f'%(max(q)-min(q))); put('trough',M); b.loop('signs_trough','water_lap',times(M,(-.86,-.05,.7)),.35,16.,1.35)
    best=None                                                              # the gate: where the open leaves reach no road and the ground beside is even
    for n,u in[(n,u) for n,a,e in GATE for u in np.arange(a,e,2.)]:
        M=on(n,u,level=True); f=lambda x,y:ground(*times(M,(x,y,0))[:2])
        for d in(1,-1):
            tip=[times(M,(k*2.9,d*2.3,0)) for k in(-1,1)]; e=[abs(f(k*2.55,0)-f(-k*2.55,0))/2 for k in(-1,1)]+[max(f(k*2.75,d*v)-min(f(-2.55,0),f(2.55,0)) for v in(.8,1.6,2.3)) for k in(-1,1)]; ok=all(clear(L,np.array([*t[:2],f(k*2.9,d*2.3)]),'forest') for k,t in zip((-1,1),tip)) and all(clear(L,np.array([*times(M,(k*2.55,0,0))[:2],f(k*2.55,0)]),'forest') for k in(-1,1))
            if ok and (best is None or max(e)<best[0]): best=(max(e),u,d,n)
    if best is None or best[0]>.45: print('no place for the gate',best)
    else:
        e,u,d,n=best; M=on(n,u,level=True); M[2,3]=min(f_ for f_ in[ground(*times(M,(s*2.55,0,0))[:2]) for s in(-1,1)])+.03+max(0,e-.14); put('gate_posts',M); print('  gate at',n,u,'uneven %.2f'%e)
        for s,a in((-1,-101.),(1,-84.)): put('gate_leaf',both(M,at(s*2.43,0,.02,a if d>0 else -a)))
    SH=dict(way_=None,waypost=S_(((-.04,-.04,-.3),(.04,.04,2.6),'metal')),fence_post=S_(((-.06,-.06,-.3),(.06,.06,1.18),'wood')),fence_=S_(((-.06,-.06,-.3),(.06,.06,1.18),'wood'),((.05,0,.28),(.12,2.6,1.08),'wood')),trough=S_(((-1.36,-.33,0),(1.36,.33,.62),'wood'),((-.96,-.57,0),(-.76,-.37,1.3),'wood')),gate_posts=S_(((-2.64,-.09,-.2),(-2.46,.09,1.42),'wood'),((2.46,-.09,-.2),(2.64,.09,1.42),'wood')),gate_leaf=S_(((0,-.03,.18),(2.36,.05,1.22),'wood')))
    for n,M in P.items(): k=n[6:]; b.model(n,'thing',M,shape=next((v for a,v in SH.items() if k.startswith(a)),None))
    print('  farm:',{k[6:]:len(v) for k,v in P.items()})
# ---- the two bus stops: metre and side of the road, turning; the shelter stands with its open side to the road
def bus(b,L):
    for k,(x,y,yaw,fl) in zip('ab',STOPS):
        M=at(x,y,0,yaw); W,D=((3.9,1.65),(2.9,1.50))['ab'.index(k)]; q=[ground(*times(M,(u,v,0))[:2]) for u in np.linspace(-W/2-.15,W/2+.15,5) for v in(.12,-D/2,-D-.12)]; print('  shelter',k,'ground differs %.2f'%(max(q)-min(q))); M[2,3]=max(q)-.035; w=W/2; z=2.6
        b.model('signs_bus_shelter_'+k,'thing',[M],shape=S_(((-w-.17,-D-.15,-.5),(w+.17,.18,.055),'stone'),((-w,-D-.02,0),(w,-D+.06,2.2),'wood'),((-w,-D,0),(-w+.10,-.0,2.4),'wood'),((w-.10,-D,0),(w,-.0,2.4),'wood'),((-w-.24,-D-.26,2.32),(w+.24,.30,2.75),'metal'),((-w+.3,-D+.1,0),(w-.3,-D+.56,.495),'wood')))
        F=times(M,fl); F[2]=ground(*F[:2]); b.model('signs_bus_flag','thing',[*b.P.get('story/signs_bus_flag',np.zeros((0,3,4))),at(*F,yaw+90)],shape=S_(((-.04,-.04,-.3),(.04,.04,2.7),'metal'))); B_=times(M,((-1 if fl[0]>0 else 1)*(w+.55),-.35,0)); B_[2]=ground(*B_[:2]); b.model('signs_bus_bin','thing',[*b.P.get('story/signs_bus_bin',np.zeros((0,3,4))),at(*B_,yaw)],shape=S_(((-.17,-.03,-.3),(.17,.37,.92),'metal')))
        for n,p in(('shelter',times(M,(w,.3,0))),('shelter',times(M,(-w,.3,0))),('flag',F)):
            if not clear(L,p,''): print('  bus stop',k,n,'nearer than .6 m to a road')
WAYPOSTS=[('path_trail',3.,[('bridge_10','path_trail',60),('waterfall_12','path_trail',60),('farm_20','road_gorge',2610),('lake_40','road_gorge',2520)]),('path_yard',3.,[('bridge_10','path_yard',30),('lake_40','road_gorge',3540)]),('path_view',3.,[('bridge_25','path_view',30),('waterfall_30','path_view',30),('farm_45','road_east',470)]),
 ('path_shore',3.,[('lake_5','path_shore',30)]),('path_bay',3.,[('lake_5','path_bay',20)]),('path_trail',-16.,[('farm_20','path_trail',-60)])]
FENCES=[[('road_gorge',3499.,-4.3),('road_gorge',3510.,-4.3),('road_gorge',3520.,-4.3),('road_gorge',3531.,-4.3),(-172.,481.5),(-164.5,482.5)],[(-233.7,465.),(-227.,448.),(-217.,433.),(-205.,422.),(-196.5,414.)]]
TROUGH=(-202.,446.5); GATE=[('road_forest',14.,26.),('path_yard',4.,45.)]
_q=on('lane_water',101.,3.1,0,-90,level=True); STOPS=[(_q[0,3],_q[1,3],math.degrees(math.atan2(_q[0,1],_q[1,1])),(2.6,.5,0)),(107.45,2606.74,108.2,(2.15,.45,0))]          # the first one on the grass beside the mouth of the main street
