"""tools and materials for building the station inside Blender: mouldings around any outline, walls with arched openings, panes, roofs with a cut-off gable, stones from geo/st_station_stone_*.npz"""
from st_lib import *; from house import *; import house; from b_house import wood_h,paint_h,plaster_h,geranium,bw,AT; from st_station_base import *
OWN=['beam','deckb','plwall','panel','ceil','oak','floor','gran','dress','asph','line','enamw','enamb','black','steel','red','cream','glow','dial','green','opal','cloth','conc','rust','dark','leath','chrome','rope','china','coffee','paper','shine','tin','bluep','grey','joint','soil','rubb','pale','copp','wickr','grey_w','shedd','mortar']
hi.update({n:len(HN)+i for i,n in enumerate(OWN) if n not in hi}); NAME={v:k for k,v in hi.items()}; MAT={}
STONES=B+'geo/st_station_stone_'; TX=B+'assets/tx/st_station_'
def box_(s,c,size,R=None,bev=0.,m=None,a=None):
    """HK.box with the narrow faces of its edges the right way round (those of geo.py look inwards), also for mirrored axes"""
    k=Kit(); k.box((0,0,0),size,None,bev); v,q=k.V[0],k.Q[0].copy(); R=np.eye(3) if R is None else np.asarray(R,float); ax=np.argsort(-np.asarray(size,float),kind='stable')
    if len(q)==26: q[6:18]=q[6:18,::-1]
    if np.linalg.det(R)<0: q=np.where((q[:,2]==q[:,3])[:,None],q[:,[1,0,2,2]],q[:,::-1])
    return s.add(v@R.T+np.asarray(c),q,m,a,tc=v[:,ax]+[house.g.uniform(0,60),house.g.uniform(0,60),0])
HK.box=box_                                                                           # only while the station is built
def seed(n): house.g=np.random.default_rng(n); return house.g
# ---- materials
def granite(name,base,tint=(1.,1.,1.),speck=1.,dirt=.35,rough=.78,bump=1.):
    """dressed stone: tone of every block by layer a, grain of the crystals, dirt where the rain does not reach, fine marks of the chisel"""
    m,t=material(name); P=OBJ(t); a=ATT(t,'a'); v=t('VectorMath',{0:P,1:t('CombineXYZ',{0:t.math('MULTIPLY',a,91.),1:t.math('MULTIPLY',a,37.),2:t.math('MULTIPLY',a,13.)})},operation='ADD').outputs[0]
    k=bw(t,tex(t,'rock_boulder_dry','diff',v,.55,True)); c=t.mix(t.ramp(k,[(.08,0),(.50,1)]),tuple(x*.74 for x in base),tuple(min(x*1.16,1) for x in base)); c=t.mix(1,c,t.mix(a,(.86,.88,.90),(1.10,1.06,.98)),'MULTIPLY'); f=noise(t,v,210.,3.,.75); f2=noise(t,v,95.,3.,.7)
    c=t.mix(t.math('MULTIPLY',t.ramp(f,[(.36,1),(.44,0)]),.62*speck),c,tuple(x*.24 for x in base)); c=t.mix(t.math('MULTIPLY',t.ramp(f2,[(.58,0),(.68,1)]),.50*speck),c,tuple(min(x*1.75,1) for x in base)); n=noise(t,P,1.1,7.,.66); c=t.mix(t.math('MULTIPLY',t.ramp(n,[(.44,0),(.70,1)]),dirt),c,tuple(x*.30*y for x,y in zip(base,(1.,.95,.82)))); st=noise(t,t('Mapping',{0:P,3:(3.1,3.1,.22)}),1.,6.,.62); c=t.mix(t.math('MULTIPLY',t.ramp(st,[(.52,0),(.74,1)]),dirt*.8),c,tuple(x*.42 for x in base)); c=t.mix(1,c,tint,'MULTIPLY')
    h=t.math('ADD',t.math('MULTIPLY',noise(t,v,60.,4.,.7),1.),t.math('MULTIPLY',tex(t,'rock_boulder_dry','disp',v,.55,True),1.2)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':t.math('ADD',rough,t.math('MULTIPLY',f,.12)),'Specular IOR Level':.35,'Normal':t('Bump',{'Height':h,'Strength':.55*bump,'Distance':.006})})); return m
def asphalt():
    """the old asphalt of the platform: two scales of the scan, dark patches and trodden light ways, hair cracks, spots of chewing gum"""
    m,t=material('st_asphalt'); P=OBJ(t); s=t('SeparateXYZ',{0:P}); a=tex(t,'asphalt_04','diff',P,.55); b=tex(t,'asphalt_04','diff',t('Mapping',{0:P,1:(3.1,7.7,0),2:(0,0,1.1)}),.17); c=t.mix(.45,a,b); c=t('HueSaturation',{'Saturation':.55,'Value':.45,'Color':c}).outputs[0]
    big=noise(t,P,.33,6.,.62); c=t.mix(1,c,t.ramp(big,[(.30,(.70,.71,.73)),(.52,(1.,1.,1.)),(.74,(1.30,1.27,1.22))]),'MULTIPLY'); y=s.outputs[1]; way=t.ramp(t.math('DIVIDE',t.math('SUBTRACT',y,1.8),3.),[(.0,.25),(.35,1),(.62,1),(1.,.2)]); c=t.mix(t.math('MULTIPLY',way,.22),c,(.155,.151,.143)); st=noise(t,P,2.6,6.,.68); c=t.mix(t.math('MULTIPLY',t.ramp(st,[(.60,0),(.76,1)]),.50),c,(.035,.034,.033))
    cr=t('TexVoronoi',{'Vector':t('VectorMath',{0:P,1:t('VectorMath',{0:t('TexNoise',{'Vector':P,'Scale':1.7,'Detail':5.,'Roughness':.6}).outputs[1],'Scale':.13},operation='SCALE').outputs[0]},operation='ADD').outputs[0],'Scale':.42},feature='DISTANCE_TO_EDGE').outputs[0]; on=t.ramp(noise(t,P,.21,3.),[(.50,0),(.58,1)]); ck=t.math('MULTIPLY',t.ramp(cr,[(.0035,1),(.0095,0)]),on); c=t.mix(t.math('MULTIPLY',ck,.85),c,(.018,.018,.017)); g_=t('TexVoronoi',{'Vector':P,'Scale':5.5}); gm=t.math('MULTIPLY',t.math('LESS_THAN',g_.outputs[0],t.math('ADD',.050,t.math('MULTIPLY',t('SeparateColor',{0:g_.outputs[1]}).outputs[2],.045))),t.math('LESS_THAN',t('SeparateColor',{0:g_.outputs[1]}).outputs[0],.13)); c=t.mix(t.math('MULTIPLY',gm,.62),c,(.055,.054,.052))
    h=t.math('SUBTRACT',tex(t,'asphalt_04','disp',P,.55),t.math('MULTIPLY',ck,1.4)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':t.math('SUBTRACT',.92,t.math('MULTIPLY',gm,.18)),'Specular IOR Level':.32,'Normal':t('Bump',{'Height':h,'Strength':.75,'Distance':.007})})); return m
def innerwall(name,col,dirt=.30):
    """painted plaster inside: roller marks and old repairs from the scan, grey where backs have leaned"""
    m,t=material(name); P=OBJ(t); k=bw(t,tex(t,'painted_plaster_wall','diff',P,.50,True)); c=t.mix(t.ramp(k,[(.38,0),(.66,1)]),tuple(x*.86 for x in col),tuple(min(x*1.05,1) for x in col)); n=noise(t,P,.9,6.,.62); c=t.mix(t.math('MULTIPLY',t.ramp(n,[(.48,0),(.76,1)]),dirt),c,tuple(x*.62*y for x,y in zip(col,(1.,.95,.84)))); z=t('SeparateXYZ',{0:P}).outputs[2]; hi_=t.ramp(t.math('DIVIDE',t.math('SUBTRACT',z,2.9),.95),[(0,0),(1,.45)]); c=t.mix(t.math('MULTIPLY',hi_,t.ramp(noise(t,P,2.2,5.),[(.3,.3),(.7,1)])),c,tuple(x*.50*y for x,y in zip(col,(1.,.93,.80))))
    t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.80,'Specular IOR Level':.30,'Normal':t('Bump',{'Height':t.math('ADD',tex(t,'painted_plaster_wall','disp',P,.50,True),t.math('MULTIPLY',noise(t,P,42.,3.),.35)),'Strength':.55,'Distance':.006})})); return m
def glazed_tile():
    """floor of burnt clay tiles: layer a below .5 cream, above .5 dark; a dull path where a hundred years of shoes have gone"""
    m,t=material('st_floor'); P=OBJ(t); a=ATT(t,'a'); c=t.ramp(a,[(0,(.40,.34,.235)),(.20,(.50,.44,.325)),(.49,(.44,.385,.28)),(.51,(.030,.033,.036)),(1.,(.060,.060,.062))]); f=noise(t,P,70.,4.,.7); c=t.mix(1,c,t.ramp(f,[(.32,.80),(.68,1.12)]),'MULTIPLY'); s=t('SeparateXYZ',{0:P}); d=t.math('ABSOLUTE',t.math('SUBTRACT',s.outputs[0],AX)); w=t.math('MULTIPLY',t.ramp(d,[(.35,1),(1.35,0)]),t.ramp(noise(t,P,1.3,5.,.6),[(.28,.45),(.62,1)])); n=noise(t,P,1.7,6.,.64); c=t.mix(t.math('MULTIPLY',t.ramp(n,[(.46,0),(.74,1)]),.42),c,(.105,.090,.068)); c=t.mix(t.math('MULTIPLY',w,.20),c,(.20,.175,.135))
    r=t.math('ADD',.20,t.math('ADD',t.math('MULTIPLY',w,.26),t.math('MULTIPLY',t.ramp(noise(t,P,5.5,5.,.66),[(.35,0),(.75,1)]),.22))); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':r,'Specular IOR Level':.5,'Normal':t('Bump',{'Height':t.math('ADD',noise(t,P,24.,3.),t.math('MULTIPLY',f,.25)),'Strength':.10,'Distance':.004})})); return m
def oak(name='st_oak',dark=(.060,.026,.010),light=(.30,.155,.060),coat=.45,rough=.42,wear=.35):
    """oak under old varnish, the grain along every piece"""
    m,t=material(name); T=AT(t,'tc'); a=ATT(t,'a'); P=OBJ(t); s=t('SeparateXYZ',{0:T}); al,ac=s.outputs[0],s.outputs[1]; sh=t.math('MULTIPLY',a,17.3); v=t('CombineXYZ',{0:t.math('ADD',t.math('MULTIPLY',ac,.9),sh),1:t.math('ADD',t.math('MULTIPLY',al,.55),sh)}).outputs[0]; k=bw(t,tex(t,'oak_veneer_01','diff',v,1.)); pore=noise(t,t('CombineXYZ',{0:t.math('MULTIPLY',al,7.),1:t.math('ADD',t.math('MULTIPLY',ac,190.),sh)}),1.,4.,.7); c=t.mix(t.math('ADD',t.math('MULTIPLY',t.ramp(k,[(.18,0),(.52,1)]),.74),t.math('MULTIPLY',a,.26),clamp=True),dark,light); c=t.mix(t.math('MULTIPLY',t.ramp(pore,[(.34,1),(.46,0)]),.55),c,tuple(x*.45 for x in dark)); n=noise(t,P,2.1,6.,.66); c=t.mix(t.math('MULTIPLY',t.ramp(n,[(.50,0),(.74,1)]),wear),c,tuple(x*.55 for x in dark)); q=t.ramp(noise(t,P,4.6,6.,.7),[(.42,0),(.72,1)])
    b=t('Bump',{'Height':t.math('ADD',pore,t.math('MULTIPLY',k,.6)),'Strength':.16,'Distance':.0025}); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':t.math('ADD',rough,t.math('MULTIPLY',q,.18)),'Specular IOR Level':.42,'Coat Weight':t.math('MULTIPLY',t.math('SUBTRACT',1.,t.math('MULTIPLY',q,.7)),coat),'Coat Roughness':.16,'Normal':b,'Coat Normal':b})); return m
def picture(name,file,rough=.62,spec=.30):
    """a drawn picture on its place (layer UVMap)"""
    m,t=material(name); x=t('TexImage'); x.image=bpy.data.images.load(TX+file+'.png',check_existing=True); P=OBJ(t); t.surf(t('BsdfPrincipled',{'Base Color':x.outputs[0],'Roughness':rough,'Specular IOR Level':spec,'Normal':t('Bump',{'Height':noise(t,P,320.,3.,.6),'Strength':.12,'Distance':.0008})})); return m
def white_line():
    """thick white paint on asphalt, worn through on top"""
    m,t=material('st_line'); P=OBJ(t); n=noise(t,P,9.,6.,.72); n2=noise(t,P,1.2,5.,.6); w=t.math('ADD',n,t.math('MULTIPLY',t.math('SUBTRACT',n2,.5),.55)); c=t.mix(t.ramp(noise(t,P,34.,4.,.7),[(.3,0),(.7,1)]),(.50,.49,.455),(.66,.65,.61)); c=t.mix(t.ramp(w,[(.60,0),(.70,.85)]),c,(.105,.103,.098)); c=t.mix(t.math('MULTIPLY',t.ramp(n2,[(.40,0),(.75,1)]),.45),c,(.22,.21,.19)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.72,'Normal':t('Bump',{'Height':n,'Strength':.35,'Distance':.003})})); return m
def materials():
    """everything the station is made of"""
    n=['board','brass_h','chimney_plaster','door_wood','flowerbox','galvanised','gleaf','lace','logend','petal','room','sandstone_trim','stem','step_stone','tile_h','white_letters','window_glass','window_paint','wrought_iron']; h=dict(zip(n,borrow('houses',*n)))
    n=['ashlar_game','mortar_game','coping_game','concrete','rust_game','steel_game','enamel_white','enamel_blue','paint_black','bed_game']; h.update(zip(n,borrow('game',*n))); n=['china','coffee','napkin','cutlery']; h.update(zip(n,borrow('table',*n)))
    MAT.update(log=wood_h('st_beam',(.034,.0145,.0070),(.165,.074,.031),grey=.10),plaster=plaster_h('st_plaster',[(.735,.640,.455)]*3),tile=h['tile_h'],paint=h['window_paint'],glass=h['window_glass'],lace=h['lace'],room=h['room'],shutter=paint_h('st_green',[(.017,.078,.044)],.44,.22),zinc=h['galvanised'],cap=h['chimney_plaster'],box=h['flowerbox'],leaf=h['gleaf'],petal=h['petal'],stem=h['stem'],door=h['door_wood'],cut=h['logend'],iron=h['wrought_iron'],step=h['step_stone'],board=wood_h('st_boards',(.050,.022,.010),(.225,.105,.044),grey=.16),brass=h['brass_h'],sand=h['sandstone_trim'],text=h['white_letters'])
    MAT['trim']=MAT['log']; MAT['beam']=MAT['log']; MAT['stone']=h['ashlar_game']; MAT['copper']=h['steel_game']
    MAT.update(deckb=paint_h('st_cream_wood',[(.58,.545,.43)],.46,.30),plwall=innerwall('st_wall',(.70,.655,.53)),panel=paint_h('st_panel',[(.205,.255,.205)],.34,.24),ceil=paint_h('st_ceiling',[(.70,.665,.56)],.52,.22),oak=oak(),floor=glazed_tile(),gran=granite('st_granite',(.315,.310,.300)),dress=granite('st_sandstone',(.345,.335,.275),speck=.28,dirt=.42,rough=.84),rubb=granite('st_rubble',(.158,.146,.126),speck=.34,dirt=.55,rough=.90),asph=asphalt(),line=white_line(),enamw=h['enamel_white'],enamb=h['enamel_blue'],black=h['paint_black'],steel=h['steel_game'],red=plain('st_red',(.36,.020,.014),.32,spec=.5,coat=.4,var=.10),bluep=plain('st_blue',(.014,.055,.20),.32,spec=.5,coat=.4,var=.10),green=plain('st_enamel_green',(.012,.062,.036),.26,spec=.5,coat=.5,var=.08),cream=plain('st_enamel_cream',(.62,.585,.47),.26,spec=.5,coat=.5,var=.06),glow=glow('st_lamp',(1.,.72,.42),14.),dial=glow('st_dial',(1.,.80,.55),.05),opal=glow('st_opal',(1.,.78,.52),3.2),cloth=h['napkin'],conc=h['concrete'],rust=h['rust_game'],dark=plain('st_dark',(.012,.011,.010),.8),leath=plain('st_leather',(.050,.019,.010),.42,spec=.45,coat=.12,var=.3,scale=60.,bump=.15),chrome=h['cutlery'],rope=plain('st_rope',(.30,.235,.14),.9,bump=.6,scale=240.,var=.3),china=h['china'],coffee=h['coffee'],paper=plain('st_paper',(.60,.545,.425),.85,var=.12,scale=40.),pale=plain('st_pale',(.80,.735,.60),.88,var=.03,scale=30.),shine=plain('st_brass',(.62,.43,.17),.20,1.,var=.12,scale=60.),tin=plain('st_tin',(.52,.52,.50),.34,1.,var=.12,scale=50.),grey=plain('st_grey',(.21,.225,.215),.42,spec=.5,coat=.15,var=.12),joint=plain('st_joint',(.022,.021,.020),.75,var=.3),soil=h['bed_game'],copp=plain('st_copper',(.42,.19,.10),.34,1.,var=.3,scale=30.),grey_w=wood_h('st_old_boards',(.052,.040,.029),(.200,.155,.112),grey=.55),shedd=paint_h('st_shed_door',[(.060,.105,.085)],.62,.45),mortar=h['mortar_game'],wickr=plain('st_straw',(.36,.25,.115),.8,var=.35,scale=120.))
    return h
def fin(c,name,K,sharp=34):
    """a kit becomes a part of the model c, with only the materials that it uses"""
    d=K.arrays(); u=np.unique(d['m']); miss=[NAME[i] for i in u if NAME[i] not in MAT]; assert not miss,(name,'has no material',miss); ms=[]; idx={}
    for i in u: m=MAT[NAME[i]]; m.name in [x.name for x in ms] or ms.append(m); idx[i]=[x.name for x in ms].index(m.name)
    d['m']=np.array([idx.get(i,0) for i in range(u.max()+1)],np.int32)[d['m']]; o=kitmesh(name,d,ms,c,sharp=sharp); at_=o.data.attributes.new('tc','FLOAT_VECTOR','POINT'); at_.data.foreach_set('vector',d['t'].astype(np.float32).ravel()); print('  part %-22s %8d triangles'%(name,int(np.where(d['q'][:,3]==d['q'][:,2],1,2).sum())),flush=True); return o
def stones(c,name,sel=None,mats=('stone','gran','mort','dress'),sharp=32):
    """the masonry that st_station_stone.py has laid. sel: only what lies in front of a test on the middle of every triangle"""
    z=np.load(STONES+name+'.npz'); v,f,m,s,t,a=(z[k] for k in('v','f','m','sid','tone','a'))
    if sel is not None: k=sel(v[f].mean(1)); f,m=f[k],m[k]; u=np.unique(f); r=np.zeros(len(v),int); r[u]=np.arange(len(u)); f=r[f]; v,s,t,a=v[u],s[u],t[u],a[u]
    if not len(f): return
    MM=[MAT['stone'],MAT['gran'],bpy.data.materials['mortar_game'],MAT['dress']]; o=mesh(name+'_stones',v,f,mats=MM,mi=m,coll=c,attrs=dict(sid=s,tone=t,a=a)); o.data.set_sharp_from_angle(angle=math.radians(sharp)); print('  part %-22s %8d triangles'%(name+'_stones',len(f)),flush=True); return o
# ---- shapes
def gr(K,X,m,a=.5,flip=False): X=np.asarray(X,float); K.grid(X,m,np.full(X.shape[:2],a),flip)
def grow(L,d):
    """an outline moved inwards by d (outwards if d<0)"""
    L=np.asarray(L,float); e=np.roll(L,-1,0)-L; e/=np.linalg.norm(e,axis=1,keepdims=True); n=np.stack([-e[:,1],e[:,0]],1); p=np.roll(n,1,0); return L+(n+p)/(1+(n*p).sum(1,keepdims=True))*d
def clip(L,axis,lim,keep):
    """the part of an outline on one side of a line; keep=1: where the coordinate is larger"""
    P=[tuple(p) for p in np.asarray(L,float)]; o=[]; s=lambda p:(p[axis]-lim)*keep
    for a,b in zip(P,P[1:]+P[:1]):
        if s(a)>=0: o.append(a)
        if s(a)*s(b)<0: t=s(a)/(s(a)-s(b)); o.append((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t))
    q=[o[0]]; [q.append(p) for p in o[1:] if math.dist(p,q[-1])>1e-4]; return np.array(q if math.dist(q[0],q[-1])>1e-4 else q[:-1])
def mold(K,f,loop,prof,m,a=None,closed=True):
    """a moulding with mitred corners along an outline (u,z), counter-clockwise. prof: closed section (inwards, outwards of the wall)"""
    L=np.asarray(loop,float); n=len(L); pr=np.asarray(prof,float); k=len(pr); d=np.roll(L,-1,0)-L; l=np.linalg.norm(d,axis=1,keepdims=True); d=d/np.maximum(l,1e-9)
    if not closed: d[-1]=d[-2]
    nn=np.stack([-d[:,1],d[:,0]],1); p=np.roll(nn,1,0)
    if not closed: p[0]=nn[0]
    mt=(nn+p)/(1+(nn*p).sum(1,keepdims=True)); V=np.zeros((n,k,3)); V[...,0]=L[:,None,0]+mt[:,None,0]*pr[None,:,0]; V[...,2]=L[:,None,1]+mt[:,None,1]*pr[None,:,0]; V[...,1]=pr[None,:,1]; s=np.r_[0,np.cumsum(l[:,0])][:n]; w=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pr,axis=0),axis=1))]; tc=np.stack(np.broadcast_arrays(s[:,None],w[None],0.),-1).reshape(-1,3)+[house.g.uniform(0,60),house.g.uniform(0,60),0]
    i=np.arange((n if closed else n-1)*k); r,c=divmod(i,k); r2=(r+1)%n; c2=(c+1)%k; q=np.stack([r*k+c,r*k+c2,r2*k+c2,r2*k+c],1); A=(pr[:,0]*np.roll(pr[:,1],-1)-np.roll(pr[:,0],-1)*pr[:,1]).sum(); q=q[:,::-1] if A>0 else q
    if not closed: V=np.concatenate([V.reshape(-1,3),V[0].mean(0)[None],V[-1].mean(0)[None]]); tc=np.concatenate([tc,tc[:2]]); j=np.arange(k); e0=np.stack([j,(j+1)%k,np.full(k,n*k),np.full(k,n*k)],1); e1=np.stack([(n-1)*k+(j+1)%k,(n-1)*k+j,np.full(k,n*k+1),np.full(k,n*k+1)],1); e=np.concatenate([e0,e1]); q=np.concatenate([q,e if A<0 else e[:,::-1]])
    K.add(f.pts(V.reshape(-1,3)),q,m,a,tc=tc)
def sect(w,o0,o1,b=.004): return [(0,o0),(w-b,o0),(w,o0+b),(w,o1-b),(w-b,o1),(0,o1)]                  # a plain section with rounded inner edges
def sheet(K,f,outer,holes=(),m='plwall',o=0.,h=.7,out=1,a=.5):
    """flat face of a wall with openings of any outline; out=1 looks outwards"""
    v,q,_=cdt(outer,holes,h=h); K.add(f.pts(np.c_[v[:,0],np.full(len(v),o),v[:,1]]),q[:,::-1] if out>0 else q,m,a)
def cheek(K,f,loop,o0,o1,m,a=.5,skip=()):
    """inside faces of an opening, from depth o0 to o1. skip: numbers of edges left out"""
    L=np.asarray(loop,float); n=len(L); i=np.array([k for k in range(n) if k not in skip]); j=(i+1)%n; V=np.concatenate([np.c_[L[:,0],np.full(n,o0),L[:,1]],np.c_[L[:,0],np.full(n,o1),L[:,1]]]); q=np.stack([i,j,n+j,n+i],1); v=f.pts(V); c=f.p(*[L[:,0].mean(),(o0+o1)/2,L[:,1].mean()]); p=v[q]; nn=np.cross(p[:,1]-p[:,0],p[:,3]-p[:,0]); K.add(v,q if (nn*(c-p.mean(1))).sum()>0 else q[:,::-1],m,a)
def fan(K,f,loop,o,m,out=1,a=.5,tilt=0.):
    """a flat plate over an outline; tilt: old panes never stand quite true"""
    L=np.asarray(loop,float); n=len(L); c=L.mean(0); tx,tz=house.g.normal(0,tilt,2) if tilt else (0,0); V=np.vstack([L,c]); V=np.c_[V[:,0],o+(V[:,0]-c[0])*tx+(V[:,1]-c[1])*tz,V[:,1]]; i=np.arange(n); q=np.stack([i,(i+1)%n,np.full(n,n),np.full(n,n)],1); K.add(f.pts(V),q[:,[1,0,2,2]] if out>0 else q,m,a)
def plate(K,f,loop,o0,o1,m,bev=.003,a=None):
    """a board of any outline, from o0 to o1, edges rounded on both faces"""
    L=np.asarray(loop,float); I=grow(L,bev); a=house.g.random() if a is None else a; tc=[house.g.uniform(0,60),house.g.uniform(0,60),0]; n=len(L); lo,hi_=min(o0,o1),max(o0,o1); R=[(I,lo),(L,lo+bev),(L,hi_-bev),(I,hi_)]; V=np.concatenate([np.c_[p[:,0],np.full(n,o),p[:,1]] for p,o in R]); i=np.arange(3*n); r,c=divmod(i,n); q=np.stack([r*n+c,(r+1)*n+c,(r+1)*n+(c+1)%n,r*n+(c+1)%n],1); w=np.ptp(L,axis=0); T=V[:,[0,2,1]] if w[0]>w[1] else V[:,[2,0,1]]; K.add(f.pts(V),q,m,a,tc=T+tc); sheet_=lambda P,o,out:(lambda z:K.add(f.pts(np.c_[z[0][:,0],np.full(len(z[0]),o),z[0][:,1]]),z[1][:,::-1] if out else z[1],m,a,tc=(np.c_[z[0],0*z[0][:,0]] if w[0]>w[1] else np.c_[z[0][:,::-1],0*z[0][:,0]])+tc))(poly2d(P)); sheet_(I,hi_,True); sheet_(I,lo,False)
def card(c,name,P,U,V,mat,wave=.0,n=(9,7),curl=0.,seed_=0,uv=(0,0,1,1)):
    """a sheet of paper with a picture: P lower left corner, U to the right, V up (vectors with their length); the face looks to U x V"""
    P,U,V=(np.asarray(x,float) for x in(P,U,V)); r=np.random.default_rng(seed_); s,t=np.meshgrid(np.linspace(0,1,n[0]),np.linspace(0,1,n[1])); N=np.cross(U,V); N/=np.linalg.norm(N); f=r.uniform(0,6.28,4); w=wave*(np.sin(s*5.1+f[0])*np.cos(t*3.7+f[1])+.5*np.sin(s*11+t*7+f[2])); e=np.minimum(np.minimum(s,1-s)*2,1)*0+np.maximum(np.abs(s-.5)*2-.80,0)*5*np.maximum(np.abs(t-.5)*2-.75,0)*4; X=P+s[...,None]*U+t[...,None]*V+N*(np.abs(w)+wave*.6+curl*e*r.uniform(.3,1.,s.shape)*0+curl*e)[...,None]; i=np.arange((n[1]-1)*(n[0]-1)); a,b=divmod(i,n[0]-1); k=n[0]; q=np.stack([a*k+b,a*k+b+1,(a+1)*k+b+1,(a+1)*k+b],1); o=mesh(name,X.reshape(-1,3),q,mat=mat,uv=np.stack([uv[0]+s*(uv[2]-uv[0]),uv[1]+t*(uv[3]-uv[1])],-1).reshape(-1,2),coll=c); return o
def words(K,f,txt,cap,u,z,o,m='text',font=BOLD,sx=1.,space=1.,mid=True,th=0.):
    """letters on a wall, middle at u; th: thickness if they are cut out of a plate"""
    v,q,w=text2d(txt,cap,font,sx=sx,space=space); X=-(v[:,0]-(w/2 if mid else 0))+u; q=np.asarray(q); A=lambda i:np.stack([X[q[:,i]],v[q[:,i],1]],1); d1,d2=A(1)-A(0),A(2)-A(0); q=np.where((d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0]<0)[:,None],q[:,::-1],q); K.add(f.pts(np.c_[X,np.full(len(v),o),v[:,1]+z]),q[:,::-1],m,.5)
    if th:
        e=np.sort(np.concatenate([q[:,[0,1]],q[:,[1,2]],q[:,[2,0]]]),1); d=np.concatenate([q[:,[0,1]],q[:,[1,2]],q[:,[2,0]]]); _,ix,ct=np.unique(e,axis=0,return_index=True,return_counts=True); b=d[ix[ct==1]]; n=len(v); V=np.concatenate([np.c_[X,np.full(n,o),v[:,1]+z],np.c_[X,np.full(n,o-th),v[:,1]+z]]); K.add(f.pts(V),np.stack([b[:,0],b[:,1],n+b[:,1],n+b[:,0]],1),m,.5)
    return w
def fielded(K,f,q,o0,o1,b,m,a=None):
    """a panel with a flat field and a broad chamfer around it, as a joiner planes it: from o0 at its edge to o1 on the field"""
    a=house.g.random() if a is None else a; q=np.asarray(q,float); I=grow(q,b); n=len(q); V=np.concatenate([np.c_[q[:,0],np.full(n,o0),q[:,1]],np.c_[I[:,0],np.full(n,o1-.0015),I[:,1]],np.c_[grow(I,.0025)[:,0],np.full(n,o1),grow(I,.0025)[:,1]]]); i=np.arange(2*n); r,c=divmod(i,n); t=[house.g.uniform(0,60),house.g.uniform(0,60),0]; w=np.ptp(q,axis=0); T=(V[:,[0,2,1]] if w[0]>w[1] else V[:,[2,0,1]])+t; K.add(f.pts(V),np.stack([r*n+c,(r+1)*n+c,(r+1)*n+(c+1)%n,r*n+(c+1)%n],1),m,a,tc=T)
    J=grow(I,.0025); K.add(f.pts(np.c_[J[:,0],np.full(n,o1),J[:,1]]),[[0,3,2,1]],m,a,tc=T[2*n:])
FLAT=np.array([[1.,0,0],[0,0,-1.],[0,1.,0]])                                         # lays a scanned thing on its back
def reach(o,z): return max(v.co.z for v in o.data.vertices) if o else z                 # how high it reaches
def screw(K,p,d,r=.004,m='steel'): p,d=np.asarray(p,float),np.asarray(d,float); K.lathe(p,d,[(-.001,r),(.0012,r),(.002,r*.7),(.0022,0.)],12,m)
def turned(K,p0,p1,prof,n=24,m='oak'):
    """a turned piece between two points: prof = (part of the length, radius)"""
    p0,p1=np.asarray(p0,float),np.asarray(p1,float); d=p1-p0; l=np.linalg.norm(d); K.lathe(p0,d/l,[(s*l,r) for s,r in prof],n,m)
def window2(K,f,w,z,h,rise,o=-.15,m='paint',rows=3,leaf=2,handle=True,transom=None,glass='glass',fr=.052,st=.044):
    """a window that is right from both sides: fixed frame, leaves with bars, single panes a little out of true. f: frame of the wall with its zero under the middle of the opening"""
    L=arch(w,z,h,rise); mold(K,f,L,[(-.010,o-.066),(fr-.004,o-.066),(fr,o-.062),(fr,o-.020),(fr-.012,o-.020),(fr-.012,o-.004),(fr-.016,o),(-.010,o)],m); I=grow(L,fr-.010); top=z+h+rise; parts=[I]
    if transom: bx(K,f,(0,o-.030,transom),(w-2*fr+.02,.070,.060),.005,m); bx(K,f,(0,o+.010,transom+.018),(w-2*fr+.02,.022,.022),.006,m); parts=[clip(I,1,transom-.028,-1),clip(I,1,transom+.028,1)]
    for j,P in enumerate(parts):
        lf=leaf if not(transom and j==1) else leaf; u0,u1=P[:,0].min(),P[:,0].max(); us=np.linspace(u0,u1,lf+1)
        for i in range(lf):
            Q=P
            if i>0: Q=clip(Q,0,us[i]+.0015,1)
            if i<lf-1: Q=clip(Q,0,us[i+1]-.0015,-1)
            mold(K,f,Q,[(0,o-.052),(st-.012,o-.052),(st,o-.040),(st,o-.022),(st-.010,o-.012),(0,o-.012)],m); G=grow(Q,st-.004); z0,z1=G[:,1].min(),G[:,1].max(); a,b=G[:,0].min(),G[:,0].max(); nr=rows if not(transom and j==1) else 1; zs=np.linspace(z0,z1-(rise if G[:,1].max()>top-rise-.02 else 0)*.45,nr+1)
            for r in range(nr):
                g_=clip(G,1,zs[r],1) if r else G; g_=clip(g_,1,zs[r+1],-1) if r<nr-1 else g_; fan(K,f,g_,o-.031,glass,tilt=.0035)
                if r: 
                    for q,s_ in((-.018,1),(-.044,-1)): bx(K,f,((a+b)/2,o+q-.0,zs[r]),(b-a,.014,.020),.004,m)
                    bx(K,f,((a+b)/2,o-.031,zs[r]),(b-a,.016,.010),0,m)
        if lf>1:
            for u in us[1:-1]: bx(K,f,(u,o-.006,(P[:,1].min()+top)/2-.02),(.034,.014,top-P[:,1].min()-.10),.004,m); bx(K,f,(u,o-.056,(P[:,1].min()+top)/2-.02),(.030,.010,top-P[:,1].min()-.10),.003,m)
        if handle and j==0: zh=z+min(h*.42,.85); q=f.p(us[len(us)//2],o-.061,zh); bx(K,f,(us[len(us)//2],o-.063,zh),(.026,.005,.120),.002,'shine'); K.lathe(q,-f.un,[(0,.008),(.022,.007),(.030,.012),(.044,.012),(.048,.0)],16,'shine'); K.tube(np.array([q-f.un*.036,q-f.un*.038-[0,0,.05],q-f.un*.036-[0,0,.085]]),np.array([.0065,.0055,.0075]),12,'shine')
def leaf(K,f,w,h,th=.044,glass=True,m='door',low=.86,lock=1,knob='shine'):
    """a door leaf in its own frame: u from 0 (hinges) to w, o from 0 to -th, z from 0"""
    s,t_,b_=.105,.110,.215; P=lambda a,b,c,d:np.array([(a,c),(b,c),(b,d),(a,d)],float); box_=lambda u0,u1,z0,z1:bx(K,f,((u0+u1)/2,-th/2,(z0+z1)/2),(u1-u0,th,z1-z0),.003,m); box_(0,s,0,h); box_(w-s,w,0,h); box_(s,w-s,h-t_,h); box_(s,w-s,0,b_); box_(s,w-s,low-.055,low+.055); q=P(s,w-s,b_,low-.055)
    for o,sg in((-.0,1),(-th,-1)): mold(K,f,q,[(-.002,o-.016*sg),(.020,o-.016*sg),(.014,o-.006*sg),(.004,o+.003*sg),(-.006,o+.003*sg),(-.006,o)],m)
    c=grow(q,.030); plate(K,f,c,-.010,-th+.010,m,bev=.007); plate(K,f,q,-.018,-th+.018,m,bev=.001); g_=P(s,w-s,low+.055,h-t_)
    if glass:
        mold(K,f,g_,[(-.002,-.006),(.012,-.010),(.014,-.018),(.014,-th+.018),(.012,-th+.010),(-.002,-th+.006)],m); u0,u1,z0,z1=s+.012,w-s-.012,low+.067,h-t_-.012; nz=3
        for i in range(1,nz): bx(K,f,((u0+u1)/2,-th/2,z0+(z1-z0)*i/nz),(u1-u0,.026,.024),.005,m)
        bx(K,f,((u0+u1)/2,-th/2,(z0+z1)/2),(.024,.026,z1-z0),.005,m)
        for i in range(nz):
            for a,b in((u0,(u0+u1)/2),((u0+u1)/2,u1)): fan(K,f,P(a,b,z0+(z1-z0)*i/nz,z0+(z1-z0)*(i+1)/nz),-th/2,'glass',tilt=.003)
    else: q=P(s,w-s,low+.055,h-t_); [mold(K,f,q,[(-.002,o-.016*sg),(.020,o-.016*sg),(.014,o-.006*sg),(.004,o+.003*sg),(-.006,o+.003*sg),(-.006,o)],m) for o,sg in((-.0,1),(-th,-1))]; plate(K,f,grow(q,.030),-.010,-th+.010,m,bev=.007); plate(K,f,q,-.018,-th+.018,m,bev=.001)
    if lock:
        for o,sg in((0.,1),(-th,-1)):
            bx(K,f,(w-.055,o+.003*sg,1.02),(.046,.006,.230),.002,knob); p=f.p(w-.055,o+.006*sg,1.075); d=f.un*sg; K.lathe(p,d,[(0,.013),(.005,.013),(.007,.012),(.010,.0095),(.038,.0092),(.041,.0108),(.043,.0114),(.056,.0114),(.0590,.0095),(.0605,.0055),(.0608,0)],20,knob); e=-f.ux; K.tube(np.array([p+d*.0495,p+d*.0495+e*.022,p+d*.0497+e*.045,p+d*.0490+e*.070,p+d*.0470+e*.096,p+d*.0450+e*.118,p+d*.0446+e*.1225,p+d*.0445+e*.1245]),np.array([.0085,.0092,.0086,.0085,.0092,.0098,.0086,.0050]),16,knob); K.cyl(f.p(w-.055,o+.0055*sg,.965),f.p(w-.055,o+.0068*sg,.965),.0055,14,m='dark')
    for z in(.20,h/2,h-.20): K.cyl(f.p(-.004,-th-.004,z-.055),f.p(-.004,-th-.004,z+.055),.0085,14,m='iron'); [K.lathe(f.p(-.004,-th-.004,z+sg*.055),[0,0,sg],[(0,.0085),(.006,.0095),(.014,.004),(.017,0)],14,'iron') for sg in(-1,1)]; bx(K,f,(.050,-th-.002,z),(.090,.004,.085),.001,'iron')
