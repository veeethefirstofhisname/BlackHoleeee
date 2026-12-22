"""everyday things that make the village look lived in: scanned garden objects, washing lines, raised beds, bicycles, a trampoline, wrapped hay -> lib/props.blend"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from mats import *
from geo import Kit
import glob
SC='wooden_picnic_table outdoor_table_chair_set_01 covered_car planter_box_01 planter_box_02 planter_box_03 planter_pot_clay potted_plant_02 potted_plant_04 metal_trash_can compost_bags hand_truck wooden_ladder_02 wooden_barrels_01 wine_barrel_01 wooden_crate_01 wooden_crate_02 watering_can_metal_01 wooden_bucket_02 tree_stump_02 wooden_axe utility_box_02 garden_gnome old_tyre plastic_monobloc_chair_01 painted_wooden_bench round_wooden_table_01 water_manhole_cover'.split()
g=np.random.default_rng(31)
def coll(n): c=bpy.data.collections.new('pr_'+n); bpy.context.scene.collection.children.link(c); return c
def skin(n,k,src):
    """colour picture of the scan, simple shading; keeps leaves cut out"""
    im=[x.image for x in src.node_tree.nodes if x.bl_idname=='ShaderNodeTexImage' and x.image] if src and src.use_nodes else []; fs=[os.path.basename(bpy.path.abspath(i.filepath).replace('\\','/')) for i in im]; d=[f for f in fs if 'diff' in f.lower() or 'col' in f.lower()]; al=[f for f in fs if 'alpha' in f.lower() or 'opacity' in f.lower()]; nr=[f for f in fs if 'nor' in f.lower()]
    m,t=material(f'pr_{n}_{k}'); F=lambda f:next(iter(glob.glob(f'{A}models/{n}/**/{f}',recursive=True)),None); T=lambda f,cs:(lambda x:(setattr(x,'image',bpy.data.images.load(F(f),check_existing=True)),setattr(x.image.colorspace_settings,'name',cs),x)[2])(t('TexImage'))
    if not d: t.surf(t('BsdfPrincipled',{'Base Color':(.12,.13,.13,1),'Roughness':.35})); return m
    c=T(d[0],'sRGB'); kw={'Base Color':t.mix(1,c.outputs[0],t('ObjectInfo').outputs['Color'],'MULTIPLY'),'Roughness':.62 if n!='covered_car' else .55,'Specular IOR Level':.35}
    if nr: kw['Normal']=t('NormalMap',{'Color':T(nr[0],'Non-Color').outputs[0]})
    if al: kw['Alpha']=T(al[0],'Non-Color').outputs[0]
    elif any(w in n for w in('plant',)): kw['Alpha']=c.outputs[1]
    t.surf(t('BsdfPrincipled',kw)); return m
def scan(n):
    before=set(bpy.data.objects); p=f'{A}models/{n}/{n}.blend'
    with bpy.data.libraries.load(p,link=False) as (a,b): b.objects=list(a.objects)
    obs=[o for o in b.objects if o and o.type=='MESH' and not any(f'LOD{i}' in o.name for i in range(1,6))]; [bpy.context.scene.collection.objects.link(o) for o in b.objects if o]; bpy.context.view_layer.update(); V,L,S,U,M,ms,off=[],[],[],[],[],[],0
    if n=='planter_pot_clay' : obs=obs[:1]
    for o in obs:
        me=o.data; v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); W=np.array(o.matrix_world); v=v@W[:3,:3].T+W[:3,3]; l=np.empty(len(me.loops),int); me.loops.foreach_get('vertex_index',l); s=np.empty(len(me.polygons),int); me.polygons.foreach_get('loop_total',s); u=np.zeros(len(me.loops)*2); me.uv_layers.active.data.foreach_get('uv',u) if me.uv_layers.active else None; q=np.empty(len(me.polygons),int); me.polygons.foreach_get('material_index',q)
        V.append(v); L.append(l+off); S.append(s); U.append(u.reshape(-1,2)); M.append(q+len(ms)); ms+= [skin(n,len(ms)+i,x.material) for i,x in enumerate(o.material_slots)] or [skin(n,len(ms),None)]; off+=len(v)
    v,l,s,u,q=(np.concatenate(x) for x in(V,L,S,U,M)); lo,hi=v.min(0),v.max(0); v-=np.array([(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]]); me=bpy.data.meshes.new('pr_'+n); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(len(l)); me.loops.foreach_set('vertex_index',l); me.polygons.add(len(s)); me.polygons.foreach_set('loop_start',np.r_[0,np.cumsum(s)[:-1]]); me.polygons.foreach_set('material_index',q); me.update(calc_edges=True); uv=me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv',u.ravel().astype(np.float32)); [me.materials.append(m) for m in ms]; me.polygons.foreach_set('use_smooth',np.ones(len(s),bool)); me.validate(); o=bpy.data.objects.new('pr_'+n,me); 
    for x in list(bpy.data.objects):
        if x not in before and x is not o: bpy.data.objects.remove(x,do_unlink=True)
    coll(n).objects.link(o); print(n,len(s),(hi-lo).round(2).tolist(),len(ms))
def own():
    M=dict(steel=plain('p_steel',(.42,.43,.44),.35,1.),black=plain('p_black',(.018,.018,.020),.55),rubber=plain('p_rubber',(.02,.02,.021),.8),wood=wood_mat(),soil=plain('p_soil',(.030,.020,.013),.98,bump=1.,scale=30.,var=.3),blue=plain('p_pad',(.012,.070,.24),.5,var=.1),film=plain('p_film',(.66,.69,.66),.30,bump=.35,scale=22.,spec=.6,coat=.3,var=.06),filmg=plain('p_filmg',(.22,.36,.23),.32,bump=.35,scale=22.,coat=.3,var=.08),red=plain('p_red',(.30,.018,.016),.35,coat=.5),teal=plain('p_teal',(.02,.16,.17),.35,coat=.5),cream=plain('p_cream',(.60,.55,.42),.4,coat=.4),leather=plain('p_leather',(.07,.03,.014),.5)); names=list(M); ix={k:i for i,k in enumerate(names)}; ms=[M[k] for k in names]
    def cloth(n,cols,kind):
        m,t=material('p_cloth_'+n); P=OBJ(t); x=t('SeparateXYZ',{0:P}).outputs; b=cols[0]
        if kind=='stripe': b=t.mix(t.ramp(t.math('FRACT',t.math('MULTIPLY',x[0],9.),0),[(0,0),(.70,0),(.72,1),(1,1)]),cols[0],cols[1])
        if kind=='check': f=lambda q:t.ramp(t.math('FRACT',t.math('MULTIPLY',q,14.),0),[(0,0),(.48,0),(.52,1),(1,1)]); b=t.mix(t.math('MULTIPLY',f(x[0]),.5),t.mix(t.math('MULTIPLY',f(x[2]),.5),cols[0],cols[1]),cols[1])
        d=t('MixShader',{0:.35,1:t('BsdfDiffuse',{'Color':b if not isinstance(b,tuple) else (*b,1)}),2:t('BsdfTranslucent',{'Color':b if not isinstance(b,tuple) else (*b,1)})}); t.surf(d); return m
    CL=[cloth('white',[(.80,.80,.78)],''),cloth('stripe',[(.78,.79,.80),(.10,.22,.48)],'stripe'),cloth('check',[(.78,.76,.74),(.45,.03,.03)],'check'),cloth('lemon',[(.72,.62,.28)],''),cloth('sky',[(.22,.40,.56)],'')]
    for n in range(2):                                                                # washing line
        K=Kit(); L=5.4
        for s in(-1,1): K.cyl((s*L/2,0,-.3),(s*L/2,0,1.95),.028,10,m=ix['steel']); K.cyl((s*L/2,-.55,1.92),(s*L/2,.55,1.92),.018,8,m=ix['steel'])
        x=np.linspace(-L/2,L/2,41); sag=lambda x:1.93-.10*(1-(2*x/L)**2)
        for y in(-.5,0.,.5): K.tube(np.stack([x,np.full(41,y),sag(x)],-1),.0035,5,m=ix['cream'])
        C=[]
        for y in(-.5,0.,.5):
            a=-L/2+.25+g.uniform(0,.4)
            while a<L/2-.7:
                w,h,m=[(1.45,1.35,0),(1.3,1.2,1),(.50,.95,2),(.50,.95,3),(.62,.72,0),(.9,1.1,4),(.36,.62,1)][int(g.integers(7))]; w=min(w,L/2-.2-a); u,v=np.linspace(0,1,int(w*22)+4),np.linspace(0,1,int(h*16)+4); U,V_=np.meshgrid(u,v); ph=g.uniform(0,6.28); f=int(max(2,round(w*g.uniform(3.2,5.)))); X=a+w*(.5+(U-.5)*(1-.05*V_)); Y=y+(.035*np.sin(U*f*6.283+ph)+.015*np.sin(U*f*13.+ph*2))*(V_**.7)+.10*V_**1.5*np.sin(ph); Z=sag(X)-h*V_-.015*np.abs(np.sin(U*f*3.14+ph))*V_; k=Kit(); k.grid(np.stack([X,Y,Z],-1),m=0); C.append((k,m)); a+=w+g.uniform(.03,.35)
        c=coll(f'washing_{n}'); kitmesh(f'washing_{n}',K.arrays(),ms,c)
        for i,(k,m) in enumerate(C): kitmesh(f'washing_{n}_{i}',k.arrays(),[CL[m]],c,sharp=180)
    K=Kit()                                                                           # raised bed 2.6 x 1.1
    for z in(.09,.26): [K.box((0,s*.55,z),(2.6,.045,.155),None,.006,ix['wood'],g.random()) for s in(-1,1)]; [K.box((s*1.30,0,z),(.045,1.06,.155),None,.006,ix['wood'],g.random()) for s in(-1,1)]
    X,Y=np.meshgrid(np.linspace(-1.28,1.28,60),np.linspace(-.53,.53,26)); K.grid(np.stack([X,Y,.27+.02*np.sin(X*9)*np.sin(Y*11)+g.normal(0,.008,X.shape)],-1),m=ix['soil']); kitmesh('bed',K.arrays(),ms,coll('bed'))
    K=Kit()                                                                           # bean poles
    for i in range(5):
        for s in(-1,1): K.cyl((i*.45-.9,s*.35,-.1),(i*.45-.9+g.normal(0,.03),-s*.06,2.05+g.normal(0,.06)),.011,6,m=ix['wood'],a=g.random())
    K.cyl((-1.1,0,1.80),(1.1,0,1.84),.010,6,m=ix['wood']); kitmesh('poles',K.arrays(),ms,coll('poles'))
    for n,fm in(('red','red'),('teal','teal'),('black','black')):                     # bicycle, wheels in the X-Z plane, on its stand
        K=Kit(); r=.335; f=ix[fm]; W=[np.array([-.52,0,r]),np.array([.53,0,r])]; a=np.linspace(0,2*np.pi,41)[:-1]
        for w in W:
            c=lambda q:np.stack([w[0]+q*np.cos(a),np.zeros(40),w[2]+q*np.sin(a)],-1); K.tube(c(r-.012),.018,8,m=ix['rubber'],close=True); K.tube(c(r-.040),.011,6,m=ix['steel'],close=True); K.cyl(w-[0,.04,0],w+[0,.04,0],.020,8,m=ix['steel']); [K.cyl(w+[0,.02*(-1)**i,0],w+np.array([math.cos(q),0,math.sin(q)])*(r-.045),.0014,3,m=ix['steel'],cap=False) for i,q in enumerate(np.arange(24)*2*np.pi/24)]
            b=np.linspace(.35,2.7,14); K.grid(np.stack([np.stack([w[0]+(r+.030)*np.cos(b),np.full(14,s),w[2]+(r+.030)*np.sin(b)],-1) for s in(-.030,0,.030)]),m=ix['black'])
        bb=np.array([-.09,0,.28]); st=np.array([-.24,0,.72]); hd=np.array([.36,0,.78]); hl=np.array([.40,0,.62])
        for p,q,R in((bb,st,.016),(bb,hl,.018),(st+[.02,0,-.06],hd,.016),(st+[.02,0,-.06],W[0],.009),(bb,W[0],.010),(hl,W[1]+[0,.045,0],.012),(hl,W[1]-[0,.045,0],.012),(hl,hd+[-.02,0,.10],.018)): K.cyl(p,q,R,8,m=f)
        K.cyl(st,st+[-.035,0,.16],.013,8,m=ix['steel']); K.box(st+[-.05,0,.19],(.26,.15,.055),None,.02,ix['leather']); h=hd+[-.03,0,.24]; K.cyl(hd+[-.02,0,.09],h,.012,8,m=ix['steel']); K.tube([h+[-.16,-.29,-.02],h+[-.05,-.26,0],h+[.03,-.10,0],h+[.03,.10,0],h+[-.05,.26,0],h+[-.16,.29,-.02]],.011,8,m=ix['steel']); [K.cyl(h+[-.17,s*.29,-.02],h+[-.06,s*.265,0],.016,8,m=ix['black']) for s in(-1,1)]; K.cyl(bb-[0,.05,0],bb+[0,.05,0],.022,10,m=ix['steel']); K.lathe(bb-[0,.055,0],(0,-1,0),[(0,.0),(0,.088),(.004,.088),(.004,0)],28,m=ix['steel']); [K.cyl(bb+[0,s*.06,0],bb+[s*.12,s*.07,-s*.12],.009,6,m=ix['steel']) for s in(-1,1)]; K.box(W[0]+[0,0,.40],(.36,.13,.012),None,.004,ix['black'])
        if n!='black': c=h+[.20,0,-.06]; [K.tube(np.array([c+[x*.15,y*.11,z] for x,y in((-1,-1),(1,-1),(1,1),(-1,1),(-1,-1))]),.004,5,m=ix['steel']) for z in(-.10,-.03,.05)]; [K.cyl(c+[x*.15,y*.11,-.10],c+[x*.15,y*.11,.05],.0035,5,m=ix['steel']) for x in np.linspace(-1,1,7) for y in(-1,1)]
        kitmesh('bike_'+n,K.arrays(),ms,coll('bike_'+n))
    K=Kit(); a=np.linspace(0,2*np.pi,49); r=1.52; ring=lambda q,z:np.stack([q*np.cos(a),q*np.sin(a),np.full(49,z)],-1)    # trampoline with its net
    K.grid(np.stack([ring(0.,.77),ring(.7,.765),ring(1.26,.79)]),m=ix['black'],flip=True); K.grid(np.stack([ring(1.24,.815),ring(1.38,.835),ring(1.56,.815),ring(1.575,.76)]),m=ix['blue'],flip=True); K.tube(ring(r,.78)[:-1],.022,8,m=ix['steel'],close=True)
    for i in range(6):
        t=i*np.pi/3; c,s=math.cos(t),math.sin(t); K.tube([(r*c-.35*s,r*s+.35*c,.76),(r*c*1.02-.33*s,r*s*1.02+.33*c,.03),(r*c*1.02+.33*s,r*s*1.02-.33*c,.03),(r*c+.35*s,r*s-.35*c,.76)],.02,7,m=ix['steel']); K.cyl((1.62*c,1.62*s,.10),(1.62*c,1.62*s,2.55),.030,9,m=ix['black'])
    c=coll('trampoline'); kitmesh('trampoline',K.arrays(),ms,c); m,t=material('p_net'); t.surf(t('MixShader',{0:.80,1:t('BsdfDiffuse',{'Color':(.012,.013,.014,1)}),2:t('BsdfTransparent')})); K=Kit(); K.grid(np.stack([ring(1.45,.82),ring(1.49,1.6),ring(1.56,2.5)]),m=0); kitmesh('trampoline_net',K.arrays(),[m],c)
    for n,fm in(('a','film'),('b','filmg')):                                          # wrapped round bales
        u=np.linspace(0,2*np.pi,49); prof=[(-.60,0),(-.60,.35),(-.585,.52),(-.52,.60),(-.40,.625),(0,.632),(.40,.625),(.52,.60),(.585,.52),(.60,.35),(.60,0)]; X=np.array([[(p+g.normal(0,.006),q*math.cos(w)*(1+.012*math.sin(w*5+p*7)),max(q*math.sin(w)*(1+.012*math.sin(w*7-p*5)),-.60)+.60) for w in u] for p,q in prof]); X[:,-1]=X[:,0]; K=Kit(); K.grid(X,m=ix[fm]); kitmesh('bale_'+n,K.arrays(),ms,coll('bale_'+n),sharp=70)
if __name__=='__main__':
    reset(); own(); [scan(n) for n in SC]
    for l in list(bpy.data.libraries): bpy.data.libraries.remove(l)
    bpy.data.orphans_purge(do_recursive=True)
    for i in bpy.data.images: i.filepath=bpy.path.abspath(i.filepath)
    bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/props.blend'); print('SAVED props',len(bpy.data.collections),'images',len(bpy.data.images))
