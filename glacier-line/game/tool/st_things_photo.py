"""the old photographs of which we had no picture yet, taken of our own models: bl.sh -P st_things_photo.py -- night carriage tunnel dam camp [small]
gives b3d/out/st_things_ph_<name>.exr; st_things_night.py puts the two men into the night picture, st_things_pic.py makes the old prints of them. People are only black shapes, nobody has a face"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_lib import *; from mathutils import Matrix; import time,st_things_mat as mat,st_things_kit as kit
arg=args(); SMALL='small' in arg; KL=400.; at_=at
def load(*L):
    for l in L:
        with bpy.data.libraries.load(ROOT+'lib/%s.blend'%l,link=False) as (s,d): d.collections=[c for c in s.collections if c not in bpy.data.collections]
def show(n,M):
    o=bpy.data.objects.new(n,None); o.instance_type='COLLECTION'; o.instance_collection=bpy.data.collections[n]; o.matrix_world=Matrix([*np.asarray(M,float).tolist(),[0,0,0,1]]); bpy.context.scene.collection.objects.link(o); return o
def low(n):
    """the lowest point of a model, to set wheels on their rails"""
    return min(min((o.matrix_world@v.co).z for v in o.data.vertices) for o in bpy.data.collections[n].all_objects if o.type=='MESH' and len(o.data.vertices))
def lamp(p,col,lm,size=.05): L=bpy.data.lights.new('l','POINT'); L.energy=lm/1000.*KL; L.color=col; L.shadow_soft_size=size; o=bpy.data.objects.new('l',L); o.location=p; bpy.context.scene.collection.objects.link(o)
def plain(n,col,rough=.9): m,t=material(n); t.surf(t('BsdfPrincipled',{'Base Color':(*col,1.),'Roughness':rough,'Specular IOR Level':.25})); return m
def soft(n,tx,tile,tint,bump=.03,bs=4.):
    """ground of which we have only the colour picture: its relief is noise"""
    import glob; m,t=material(n); U=t('UVMap').outputs[0]; g=t('TexImage',{0:t('Mapping',{0:U,3:(1/tile,)*3}).outputs[0]}); g.image=bpy.data.images.load(glob.glob(A+'textures/%s/*iff*'%tx)[0],check_existing=True); b=t('Bump',{'Height':noise(t,U,bs,7.,.62),'Strength':.6,'Distance':bump}); t.surf(t('BsdfPrincipled',{'Base Color':t.mix(1,g.outputs[0],tint,'MULTIPLY'),'Roughness':.95,'Specular IOR Level':.2,'Normal':b.outputs[0]})); return m
def shine(n,col,k): m,t=material(n); t.surf(t('Emission',{0:(*col,1.),1:k})); return m
def mesh(n,K,M,c=None):
    if c is None: c=bpy.data.collections.new(n); bpy.context.scene.collection.children.link(c)
    return kit.put(c,n,K,M)
def fb(X,Y,s,seed,o=6,g=.5):
    """hills and stones out of noise, 0..1"""
    from scipy.ndimage import map_coordinates
    X,Y=np.asarray(X,float),np.asarray(Y,float); q=np.broadcast(X,Y).shape; X,Y=(np.broadcast_to(v,q).reshape(-1) for v in(X,Y))
    T=np.random.default_rng(seed).random((64,64)); z=0.; a=1.; n=0.
    for i in range(o): z=z+a*map_coordinates(T,[(X*s*2**i+17.3*i)%64,(Y*s*2**i+9.1*i)%64],order=3,mode='grid-wrap'); n+=a; a*=g
    return (z/n).reshape(q)
def land(K,f,x,y,m,tile=1.):
    X,Y=np.meshgrid(x,y); K.grid(np.stack([X,Y,f(X,Y)],-1),np.stack([X/tile,Y/tile],-1),m)
def person(n,M,hat='cap'):
    """one of the walkers as a black shape, with a cap or a helmet"""
    if n not in bpy.data.collections: load('walk/'+n)
    c=bpy.data.collections[n]
    if 'hat_'+n not in bpy.data.objects:
        bk=bpy.data.materials.get('ph_black') or plain('ph_black',(.006,.006,.006)); top=None
        for o in [o for o in c.all_objects if o.type=='MESH']:
            if any(q in o.name for q in('ponytail','brow','lash','hair','strands','far','afro','bob','short0','long0','props','beard','high-poly')): [k.objects.unlink(o) for k in(c,*c.children_recursive) if o.name in k.objects]; continue
            if 'skin' in o.name: V=np.array([o.matrix_world@v.co for v in o.data.vertices]); top=V[:,2].max(); h=V[V[:,2]>top-.10]; h=(h.min(0)+h.max(0))/2
            for s in o.material_slots: s.material=bk
        K=kit.MK(3); P=[(-.065,.0),(-.065,.112),(-.02,.118),(.03,.110),(.052,.075),(.058,0)] if hat=='helmet' else [(-.075,0),(-.075,.100),(-.030,.102),(-.012,.128),(.022,.130),(.040,.105),(.042,0)]; K.lathe((h[0],h[1],top),(0,0,1),P,28,0,.004); K.box((h[0],h[1]-.125,top-.066),(.17,.10,.008),R=kit.rot((1,0,0),12),m=0,r=.003); mesh('hat_'+n,K,[bk],c)
    return show(n,M)
TREE=[('spruce_near', 27.8)]                                    # spruces of the valley and how high they are
def spruce(K,p,h,m,g):
    """one real spruce, h metres high"""
    TREE[0][0] in bpy.data.collections or load('trees'); n,h0=TREE[g.integers(len(TREE))]; M=np.array(at(*p,g.uniform(0,360)),float); M[:,:3]*=h/h0; show(n,M)
def snowy(L):
    """snow on everything that looks up"""
    for m in L:
        nt=m.node_tree if m and m.use_nodes else None; out=nt and next((n for n in nt.nodes if n.type=='OUTPUT_MATERIAL' and n.inputs[0].links),None)
        if not out: continue
        src=out.inputs[0].links[0].from_socket; N=lambda k:nt.nodes.new('ShaderNode'+k); geo,sep,noi,add,rng,sn,mix=(N(k) for k in('NewGeometry','SeparateXYZ','TexNoise','Math','MapRange','BsdfDiffuse','MixShader')); l=nt.links.new; l(geo.outputs['Normal'],sep.inputs[0]); noi.inputs['Scale'].default_value=2.4; add.operation='MULTIPLY_ADD'; l(noi.outputs[0],add.inputs[0]); add.inputs[1].default_value=.30; l(sep.outputs[2],add.inputs[2]); l(add.outputs[0],rng.inputs[0]); rng.inputs[1].default_value=.52; rng.inputs[2].default_value=.70; sn.inputs[0].default_value=(.84,.86,.90,1); l(rng.outputs[0],mix.inputs[0]); l(src,mix.inputs[1]); l(sn.outputs[0],mix.inputs[2]); l(mix.outputs[0],out.inputs[0])
def shoot(name,eye,at,fov,W=960,H=720,spp=72,sky=None):
    s=cycles(W//2 if SMALL else W,H//2 if SMALL else H,20 if SMALL else spp,threads=int(os.environ.get('T','3')),bounces=(6,4,4,6,16)); s.view_settings.exposure=0.
    if sky: world(az=sky[0],strength=sky[1],res='1k'); s.world.cycles.sample_map_resolution=1024
    camera(eye,at,fov=fov,clip=(.05,20000)); render(ROOT+'out/st_things_ph_%s%s.exr'%(name,'_small' if SMALL else ''),'OPEN_EXR')
def carriage(M,inside=True):
    show('mail_1974',M); inside and show('mail_inside',M); dz=-low('mail_wheels')
    for y in(-4.1,4.1): show('mail_bogie',both(M,at_(0,y,0))); [show('mail_wheels',both(M,at_(0,y+q,dz))) for q in(-.9,.9)]
def track(K,M,y0,y1,rail,wood,bed=None):
    """two rails, one metre apart, on their sleepers"""
    prof=kit.fil([(-.055,-.14),(.055,-.14),(.055,-.128),(.009,-.112),(.009,-.040),(.032,-.030),(.032,0),(-.032,0),(-.032,-.030),(-.009,-.040),(-.009,-.112),(-.055,-.128)],.004,2)
    for s in(-1,1): K.sweep(prof,[times(M,(s*.532,y,0)) for y in np.linspace(y0,y1,30)],(0,0,1),m=rail)
    [K.box(times(M,(0,y,-.215)),(1.8,.22,.14),R=M[:,:3],m=wood,r=.012,ins=.02) for y in np.arange(y0,y1,.62)]
def night():
    """the platform in the evening of 14 February 1974, from the place that is called photo_spot"""
    load('loco','st_mail','st_station'); O=np.array([-193.,2394.,26.35]); rel=lambda M:np.c_[np.asarray(M,float)[:,:3],np.asarray(M,float)[:,3]-O]; q=np.load(PL+'st_station.npz'); new=('bunting','stand','coffee','plan','list','prints','bin','name','name_post','bench')
    for k in q.files:
        n=k.split('__')[-1]
        if n in bpy.data.collections and not n.startswith('station_weed') and n[8:] not in new: [show(n,rel(M)) for M in q[k].reshape(-1,3,4)]
    for b in open(PL+'st_station.things',encoding='utf-8').read().split('\n\n'):
        w=dict((l.split()[0],l.split()[1:]) for l in b.strip().split('\n') if l.strip())
        if 'clock' in w.get('thing',[''])[0]: show(w['model'][0].split('/')[-1],rel(at(*[float(x) for x in w['at']])))
    for r in json.load(open(PL+'st_station.json'))['lamps']: lamp(np.array(r[:3])-O,r[6:9],r[9],r[13])
    # the train: the engine looks uphill, behind it two carriages and the mail
    R=lambda m:rel(on('rail',m,0,0,180,level=True)); E=R(4492.4); show('loco',E); dz=-low('loco_wheels')
    for y in(-3.1,3.1): show('loco_bogie',both(E,at(0,y,0))); [show('loco_wheels',both(E,at(0,y+p,dz))) for p in(-1.15,1.15)]
    gl=shine('ph_glow',(1.,.86,.62),22.); K=kit.MK(1)
    for p in((-.865,6.24,1.66),(.865,6.24,1.66),(0,6.06,3.545)): K.lathe(times(E,p),E[:,1],[(0,0),(0,.075),(.012,.060),(.016,0)],20,0); lamp(times(E,np.array(p)+[0,.12,0]),(1.,.86,.62),260.,.06)
    for i,m in enumerate((4505.95,4519.45,4532.95)):
        C=R(m); carriage(C); [lamp(times(C,(0,y,2.72)),(1.,.74,.45),420.,.05) for y in(-3.6,0,3.6)]
    p=times(C,(-1.74,5.70,1.52)); K.lathe(p-[0,0,.05],(0,0,1),[(0,0),(0,.030),(.10,.030),(.10,0)],16,1); mesh('ph_lamps',K,[gl,shine('ph_glow2',(1.,.92,.78),70.)]); lamp(p-C[:,1]*.12-C[:,0]*.04,(1.,.90,.75),620.,.04); lamp(times(C,(0,6.05,2.9)),(1.,.74,.45),120.,.04)
    person('w1',both(C,at(-1.30,6.02,.76,180.))); person('w3',rel(at(-212.10,2392.02,26.50,270.)))
    K=kit.MK(2); track(K,R(4500),-60,60,0,1); mesh('ph_track',K,[plain('ph_rail',(.10,.09,.08),.35),plain('ph_sleeper',(.030,.026,.022))])
    K=kit.MK(4); land(K,lambda X,Y:-.60+.05*fb(X,Y,.7,3),np.linspace(-110,25,180),np.linspace(-60,-4.9,120),0,1.4); mesh('ph_bed',K,[mat.stuff('ph_gravel','gravel_stones',1.,(.42,.40,.38),.4,.8,.1,.95)])
    # the real mountains of the valley behind it, as they stand there by day, very dark
    e=np.array((1.00,-2.50,1.62)); a,p_=math.radians(272.),math.radians(4.); f=np.array([math.sin(a)*math.cos(p_),math.cos(a)*math.cos(p_),math.sin(p_)]); r=np.array([math.cos(a),-math.sin(a),0]); u=np.cross(r,f); D=3000.; w=D*math.tan(math.radians(36.)); h=w*720/1280; m,t=material('ph_far'); g=t('TexImage'); g.image=bpy.data.images.load(os.environ.get('FAR',ROOT+'out/st_things_ph_far.png')); g.extension='EXTEND'; t.surf(t('Emission',{0:g.outputs[0],1:.085})); K=kit.MK(5); K.add([e+f*D-r*w-u*h,e+f*D+r*w-u*h,e+f*D+r*w+u*h,e+f*D-r*w+u*h],[[0,1,2,3]],-f,[(0,0),(1,0),(1,1),(0,1)],0); mesh('ph_far',K,[m])
    W=bpy.data.worlds.new('ph_night'); bpy.context.scene.world=W; W.use_nodes=True; W.node_tree.nodes['Background'].inputs[0].default_value=(.6,.7,1.,1); W.node_tree.nodes['Background'].inputs[1].default_value=.006
    y,q=math.radians(263.),math.radians(4.); shoot('night',e,e+10*np.array([math.sin(y)*math.cos(q),math.cos(y)*math.cos(q),math.sin(q)]),36.,1152,800,30)
def car():
    """the mail carriage on a side track, freshly painted"""
    load('st_mail'); carriage(at(0,0,0)); K=kit.MK(1); track(K,at(0,0,0),-60,60,0,1); mesh('t',K,[plain('ph_rail',(.20,.17,.14),.4),plain('ph_sleeper',(.10,.08,.06))]); K=kit.MK(2); land(K,lambda X,Y:-.24+.05*fb(X,Y,.6,3)-.10*np.clip((np.abs(X)-2.2)/2,0,1),np.linspace(-40,40,240),np.linspace(-60,40,240),0,1.2); mesh('g',K,[mat.stuff('ph_gravel','gravel_stones',1.,(.9,.87,.82),.5,1.,.1,.95)])
    K=kit.MK(3); g=np.random.default_rng(2); f=lambda X,Y:-3+150*np.clip((np.hypot(X,Y)-45)/200,0,1)**1.15*(.55+.9*fb(X,Y,.012,8)); a=np.linspace(-300,300,160); land(K,f,a,a-60,0,6.); mesh('hill',K,[soft('ph_hill','rocky_terrain_02',1.,(.55,.58,.50))]); K=kit.MK(6)
    for _ in range(900):
        x,y=g.uniform(-260,60),g.uniform(-280,60)
        if math.hypot(x,y)>62: spruce(K,np.array((x,y,float(f(np.array(x),np.array(y)))-.4)),g.uniform(9,19),0,g)
    None; shoot('carriage',(7.6,14.2,1.75),(-.15,1.1,1.75),43.,sky=(120.,1.))
def tunnel():
    """men in the mouth of the gallery"""
    y=np.linspace(-3,34,420); R=1.75; l=np.linspace(-1.6,np.pi*R+1.6,230); Q,Y=np.meshgrid(l,y); T=np.clip(Q/R,0,np.pi); low=np.maximum(-Q,0)+np.maximum(Q-np.pi*R,0); n=np.stack([np.cos(T),0*T,np.sin(T)],-1); d=(.55*(fb(Q,Y,.55,4,7,.56)-.5)+.30*np.abs(fb(Q,Y,.9,9,5)-.5))*(1-.45*np.clip(low/.6,0,1))
    P=np.stack([np.cos(T)*R,Y,np.sin(T)*R+1.35-low],-1)+n*(d+.10*np.sin(Y*.35))[...,None]; K=kit.MK(1); K.grid(P,np.stack([Q,Y],-1),0,flip=True)
    rock=mat.stuff('ph_rock','rock_face_03',2.6,(.55,.55,.56),.3,.7,.1,.7,.5,dirty=.2); mesh('tube',K,[rock]); K=kit.MK(2); land(K,lambda X,Y:-.06+.22*(fb(X,Y,.8,11)-.5)-.05*np.exp(-(X/.5)**2),np.linspace(-2.4,2.4,90),np.linspace(-3,46,500),0,1.); mesh('floor',K,[mat.stuff('ph_floor','rocky_trail',1.4,(.5,.5,.5),.3,.7,.1,.9)]); K=kit.MK(3); K.add([(-2.3,-3,-.075),(2.3,-3,-.075),(2.3,40,-.075),(-2.3,40,-.075)],[[0,1,2,3]],(0,0,1),None,0); mesh('water',K,[plain('ph_water',(.01,.01,.01),.04)]); K=kit.MK(5); [K.tube(kit.line([(s*.30,q,.045+.015*math.sin(q)) for q in np.linspace(-3,44,20)],80),.022,8,0) for s in(-1,1)]; mesh('rails',K,[plain('ph_rail',(.2,.18,.16),.35)])
    K=kit.MK(4); f=lambda X,Y:-.2-6*np.clip((Y-37)/12,0,1)+90*np.clip((Y-70)/120,0,1)**1.2*(.5+fb(X,Y,.02,5)); land(K,f,np.linspace(-120,120,140),np.linspace(33.5,230,140),0,5.); mesh('out',K,[soft('ph_out','rocky_terrain_02',1.,(.7,.7,.66))])
    for n,x,q,w in(('w1',-.62,24.6,176),('w3',.10,25.6,184),('w4',.74,24.2,188),('w1',-1.10,27.4,170),('w3',.52,28.0,182),('w4',-.28,29.2,175)): person(n,at(x,q,.0,w),'helmet')
    s=shoot('tunnel',(.38,1.2,1.42),(-.02,26,1.36),30.,sky=(200.,1.6))
def dam():
    """the wall grows: blocks of ten metres, each on its own height, planks, a crane, cables over the valley"""
    g=np.random.default_rng(5); R=92.; K=kit.MK(1); W=kit.MK(2); S=kit.MK(3); tops=[]
    for i in range(-8,8):
        a=(i+.5)*10./R; top=int(round(17-.10*abs(i+.5)**1.35+g.choice([0,1,2,3],p=[.3,.3,.25,.15]))); tops.append((a,top*2.5)); r=np.array([math.cos(a),-math.sin(a),0]); f=np.array([math.sin(a),math.cos(a),0])
        for j in range(top): z=j*2.5+1.25; lean=.055*(42-z)*(.6+.012*(42-z)); c=np.array([R*math.sin(a),R*math.cos(a)-R,0])-f*(2.5+lean*.5); K.box(c+[0,0,z],(9.94,5+lean,2.47),R=np.stack([r,f,(0,0,1)],1),m=0,r=.05,ins=.3)
        z=top*2.5; c=np.array([R*math.sin(a),R*math.cos(a)-R,0])
        for q in np.arange(-4.6,4.7,.92): W.box(c+r*q-f*5.12+[0,0,z+.2],(.88,.10,2.9),R=np.stack([r,f,(0,0,1)],1),m=0,r=.01)
        [S.tube([c+r*q-f*5.3+[0,0,z-2.6],c+r*q-f*6.6+[0,0,z-1.2],c+r*q-f*6.6+[0,0,z+.3]],.06,6,0) for q in(-4.,-1.4,1.4,4.)]; W.box(c-f*5.95+[0,0,z-1.15],(9.8,1.3,.06),R=np.stack([r,f,(0,0,1)],1),m=0); [S.tube([c-r*4.9-f*6.6+[0,0,z+h],c+r*4.9-f*6.6+[0,0,z+h]],.035,5,0) for h in(-.5,.1)]
    def lattice(p,h,w):
        for a,b in((-1,-1),(1,-1),(1,1),(-1,1)): S.tube([p+[a*w,b*w,0],p+[a*w,b*w,h]],.09,6,0)
        for z in np.arange(0,h-.1,2*w): [S.tube([p+[a*w,b*w,z],p+[c*w,d*w,z+2*w]],.045,5,0) for a,b,c,d in((-1,-1,1,-1),(1,-1,1,1),(1,1,-1,1),(-1,1,-1,-1))]
    lattice(np.array((-31.,-14.,18.)),47.,1.1); p=np.array((-31.,-14.,64.)); [S.tube([p+[-13,0,q],p+[34,0,q*(.4)]],.09,6,0) for q in(0,1.9)]; [S.tube([p+[x,0,0],p+[x+1.2,0,1.9*(1-.6*(x+13)/47)],p+[x+2.4,0,0]],.04,5,0) for x in np.arange(-13,31,2.4)]; S.tube([p+[21,0,0],p+[21,0,-13]],.03,5,0); S.lathe(p+[21,0,-15.2],(0,0,1),[(0,0),(0,.45),(1.5,.95),(2.2,.95),(2.2,0)],16,0); W.box(p+[-11.5,0,-.9],(3,2.2,2.),m=0)
    for y,h in((-6,72.),(6,75.)): S.tube([(x,y,h-9*(1-(x/120.)**2)) for x in np.linspace(-120,120,40)],.05,5,0)
    conc=mat.metal('ph_concrete',(.44,.43,.40),.92,0.,0.,.30,up=.3,film=.1,streak=.75,z0=0.,z1=48.,chips=.25,chip=(.30,.29,.27),chipm=0.,grain=.02,gs=6.,spec=.2,grime=.8); mesh('wall',K,[conc]); mesh('planks',W,[mat.stuff('ph_planks','rough_wood',2.2,(.75,.68,.60),.6,.9,.35,.9)]); mesh('steel',S,[plain('ph_steel',(.045,.042,.04),.6)])
    h=lambda X,Y:np.maximum(0,(np.abs(X+3*np.sin(Y*.05))-20-.10*np.clip(-Y,0,200))*1.02)*(.72+.75*fb(X,Y,.018,7))+5.5*(fb(X,Y,.07,3)-.5)*np.clip((np.abs(X)-12)/20,0,1)+1.6*(fb(X,Y,.35,6)-.5)-1.5+.35*np.clip(Y-4,0,400)*(.6+.9*fb(X,Y,.01,21)); K=kit.MK(6); land(K,h,np.linspace(-190,190,560),np.linspace(-150,330,620),0,7.); mesh('valley',K,[mat.stuff('ph_cliff','rock_face_04',1.,(.62,.61,.58),.4,.85,.2,.95)]); K=kit.MK(7)
    for _ in range(2600):
        x,y=g.uniform(-185,185),g.uniform(-120,320); z=float(h(np.array(x),np.array(y)))
        if abs(x)>38 and z>7 and fb(np.array(x),np.array(y),.03,33)>.46 and not(-8<y<4 and abs(x)<92): spruce(K,np.array((x,y,z-.5)),g.uniform(6,14),0,g)
    None; shoot('dam',(26.,-104.,13.),(-5.,0.,27.5),51.,sky=(250.,1.))
def camp():
    """huts of the workers in the snow, one path, one stove that smokes"""
    load('houses'); g=np.random.default_rng(9); f=lambda X,Y:2.4*(fb(X,Y,.035,3)-.5)+.35*(fb(X,Y,.3,5)-.5)-.22*np.exp(-((X-1.5-.12*Y-1.4*np.sin(Y*.13))/.55)**2)*(.6+.8*fb(X,Y,1.6,8))+.012*np.clip(np.hypot(X,Y)-30,0,900)**1.55*(.35+1.2*fb(X,Y,.010,12)); K=kit.MK(1); a=np.concatenate([-np.geomspace(16,420,110)[::-1],np.linspace(-15.8,15.8,200),np.geomspace(16,420,110)]); land(K,f,a,a+12,0,3.); snow=soft('ph_snow','snow_02',1.,(.92,.94,.98)); mesh('snow',K,[snow]); z=lambda x,y:float(f(np.array(float(x)),np.array(float(y))))
    for n,x,y,w in(('barn_a',-9.,10.,20.),('barn_b',10.5,16.,-24.),('barn_a',-11.,27.,14.),('barn_b',13.5,34.,-16.),('barn_a',0.5,47.,4.)): n in bpy.data.collections and show(n,at(x,y,z(x,y)-.35,w))
    snowy({s.material for n in('barn_a','barn_b') for o in bpy.data.collections[n].all_objects for s in o.material_slots}); K=kit.MK(2)
    for _ in range(1500):
        x,y=g.uniform(-240,240),g.uniform(-10,330)
        if math.hypot(x,y-20)>42 and fb(np.array(x),np.array(y),.02,31)>.44: spruce(K,np.array((x,y,z(x,y)-.4)),g.uniform(8,18),0,g)
    tr=plain('ph_tree',(.018,.024,.016)); snowy([tr]); None; K=kit.MK(3); Q=[np.array((x,y,z(x,y))) for x,y in((4.6,3.),(5.4,24.),(4.2,46.),(1.,70.))]
    for p in Q: K.tube([p-[0,0,.3],p+[.05,0,6.4]],.10,10,0); K.box(p+[.05,0,5.9],(1.5,.09,.09),m=0)
    for s in(-.6,0,.6): [K.tube([p+[s,0,6.0]+(q-p)*t-np.array((0,0,1.))*2.4*t*(1-t) for t in np.linspace(0,1,14)],.012,5,0) for p,q in zip(Q[:-1],Q[1:])]
    mesh('poles',K,[plain('ph_pole',(.05,.042,.035))]); person('w1',at(1.7,17.,z(1.7,17.)+.02,150.)); person('w4',at(2.9,18.2,z(2.9,18.2)+.02,200.)); shoot('camp',(2.2,-9.,z(2.2,-9)+1.75),(1.2,20.,z(1.2,20.)+2.2),50.,sky=(75.,.9))
if __name__=='__main__':
    for n in [q for q in arg if q!='small']: t0=time.time(); reset(); dict(night=night,carriage=car,tunnel=tunnel,dam=dam,camp=camp)[n](); print('PHOTO',n,round(time.time()-t0,1),'s',flush=True)
