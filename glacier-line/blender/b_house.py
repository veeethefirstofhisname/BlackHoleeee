import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from house import *
import house
def AT(t,n): return t('Attribute',attribute_name=n).outputs['Vector']
def rnd(t): return t('ObjectInfo').outputs['Random']
def bw(t,c): return t('RGBToBW',{0:c}).outputs[0]
def wood_h(name,dark,light,rough=.72,grey=.0,contrast=1.,sun=0.,stain=.35,spec=.35):
    """timber with scanned grain running along every single piece"""
    m,t=material(name); T=AT(t,'tc'); a=ATT(t,'a'); P=OBJ(t); s=t('SeparateXYZ',{0:T}); al,ac=s.outputs[0],s.outputs[1]; sh=t.math('MULTIPLY',a,17.3)
    v=t('CombineXYZ',{0:t.math('ADD',t.math('MULTIPLY',ac,1.6),sh),1:t.math('ADD',t.math('MULTIPLY',al,.55),sh)}).outputs[0]; g1=bw(t,tex(t,'wood_table_001','diff',v,1.)); v2=t('CombineXYZ',{0:t.math('ADD',t.math('MULTIPLY',al,.50),sh),1:t.math('ADD',t.math('MULTIPLY',ac,.8),sh)}).outputs[0]; g2=bw(t,tex(t,'brown_planks_09','diff',v2,1.))
    st=noise(t,t('CombineXYZ',{0:t.math('MULTIPLY',al,.9),1:t.math('ADD',t.math('MULTIPLY',ac,26.),sh)}),1.,6.,.7); k=t.math('ADD',t.math('MULTIPLY',t.ramp(g1,[(.004,0),(.035,1)]),.30*contrast),t.math('ADD',t.math('MULTIPLY',t.ramp(g2,[(.10,0),(.42,1)]),.34*contrast),t.math('MULTIPLY',a,.30))); k=t.math('ADD',k,t.math('MULTIPLY',t.math('SUBTRACT',st,.5),.60*contrast),clamp=True)
    c=t.mix(k,dark,light); n=noise(t,P,.55,6.,.65); c=t.mix(t.math('MULTIPLY',t.ramp(n,[(.45,0),(.72,1)]),stain),c,tuple(x*.38 for x in dark)); 
    if grey: c=t.mix(t.math('MULTIPLY',t.ramp(st,[(.35,.2),(.65,1)]),grey),c,(.185,.170,.150))
    h=t.math('ADD',t.math('MULTIPLY',st,.7),t.math('MULTIPLY',g2,1.4)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':t.mix(k,rough+.12,rough-.06),'Specular IOR Level':spec,'Normal':t('Bump',{'Height':h,'Strength':.55,'Distance':.0045})})); return m
def plaster_h(name,cols):
    m,t=material(name); P=OBJ(t); r=rnd(t); base=t.ramp(r,[(i/max(len(cols)-1,1),c) for i,c in enumerate(cols)]); s=t('SeparateXYZ',{0:P}); z=s.outputs[2]
    st=noise(t,t('Mapping',{0:P,3:(2.6,2.6,.16)}),1.,7.,.64); n=noise(t,P,.8,7.,.62); c=t.mix(1,base,t.ramp(n,[(.3,.88),(.7,1.05)]),'MULTIPLY'); c=t.mix(t.math('MULTIPLY',t.ramp(st,[(.46,0),(.76,1)]),.48),c,(.33,.305,.25)); c=t.mix(t.math('MULTIPLY',t.ramp(noise(t,P,.35,5.,.6),[(.40,0),(.70,1)]),.22),c,(.46,.42,.33)); lo=t.math('MULTIPLY',t.ramp(t.math('ADD',z,t.math('MULTIPLY',t.math('SUBTRACT',n,.5),1.1)),[(.45,1),(1.05,0)]),.55); c=t.mix(lo,c,(.25,.225,.18))
    b=t.math('ADD',noise(t,P,38.,4.,.6),t.math('MULTIPLY',noise(t,P,5.,4.,.5),1.6)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.93,'Specular IOR Level':.2,'Normal':t('Bump',{'Height':b,'Strength':.42,'Distance':.007})})); return m
def stone_h():
    m,t=material('hstone'); P=OBJ(t); c=t('HueSaturation',{'Saturation':.62,'Value':.92,'Color':tex(t,'castle_wall_slates','diff',P,.55,True,.12)}).outputs[0]; n=noise(t,P,.9,6.); c=t.mix(t.math('MULTIPLY',t.ramp(n,[(.5,0),(.72,1)]),.45),c,(.075,.085,.045)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.92,'Normal':t('Bump',{'Height':tex(t,'castle_wall_slates','disp',P,.55,True,.12),'Strength':1.,'Distance':.06})})); return m
def tile_h(name,cols,moss=.5):
    m,t=material(name); P=OBJ(t); T=AT(t,'tc'); a=ATT(t,'a'); c=t.ramp(a,[(i/(len(cols)-1),q) for i,q in enumerate(cols)]); f=noise(t,P,24.,5.,.65); c=t.mix(1,c,t.ramp(f,[(.3,.72),(.7,1.18)]),'MULTIPLY'); n=noise(t,P,.9,7.,.68); n2=noise(t,P,9.,5.,.7); s=t('SeparateXYZ',{0:T}).outputs[1]
    run=noise(t,t('Mapping',{0:P,3:(.30,5.5,.30)}),1.,6.,.66); c=t.mix(1,c,t.ramp(run,[(.34,.62),(.52,1.),(.72,1.16)]),'MULTIPLY'); c=t.mix(t.math('MULTIPLY',t.ramp(noise(t,P,.42,5.,.6),[(.40,0),(.66,1)]),.38),c,(.150,.118,.092))      # rain runs down the slope, old roofs go grey
    c=t.mix(t.math('MULTIPLY',t.ramp(n,[(.42,0),(.68,1)]),.55),c,(.045,.040,.034)); li=t.math('MULTIPLY',t.ramp(n2,[(.58,0),(.68,1)]),t.ramp(n,[(.38,0),(.60,1)])); c=t.mix(t.math('MULTIPLY',li,.60*moss*1.4),c,(.26,.27,.18)); mn=noise(t,P,1.7,7.,.72); mo=t.math('MULTIPLY',t.ramp(mn,[(.52,0),(.62,1)]),min(moss*1.25,.95)); c=t.mix(mo,c,t.mix(n2,(.050,.062,.018),(.165,.160,.050))); vo=t('TexVoronoi',{'Vector':t('Mapping',{0:P,3:(1.,1.,1.),}),'Scale':15.,'Randomness':1.}); sp=t.math('MULTIPLY',t.ramp(t.math('ADD',vo.outputs[0],t.math('MULTIPLY',f,.22)),[(.30,1),(.40,0)]),t.ramp(noise(t,P,1.1,5.,.65),[(.40,0),(.58,1)])); c=t.mix(t.math('MULTIPLY',sp,min(.25+moss*.6,.8)),c,t.mix(n2,(.30,.30,.24),(.46,.45,.36))); hv=t('HueSaturation',{'Value':t.math('ADD',.82,t.math('MULTIPLY',rnd(t),.36)),'Color':c}).outputs[0]
    t.surf(t('BsdfPrincipled',{'Base Color':hv,'Roughness':.84,'Specular IOR Level':.3,'Normal':t('Bump',{'Height':t.math('ADD',f,t.math('MULTIPLY',mo,2.)),'Strength':.5,'Distance':.006})})); return m
def paint_h(name,cols,rough=.42,dirt=.25):
    m,t=material(name); P=OBJ(t); c=t.ramp(rnd(t),[(i/max(len(cols)-1,1),q) for i,q in enumerate(cols)]) if len(cols)>1 else (*cols[0],1); r=t.n[-1]; 
    if len(cols)>1: [setattr(x.color_ramp,'interpolation','CONSTANT') for x in t.n if x.bl_idname=='ShaderNodeValToRGB']
    n=noise(t,P,5.,6.,.65); a=ATT(t,'a'); c=t.mix(1,c,t.ramp(a,[(0,.90),(1,1.06)]),'MULTIPLY'); c=t.mix(t.math('MULTIPLY',t.ramp(n,[(.5,0),(.78,1)]),dirt),c,(.16,.145,.12)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':rough,'Specular IOR Level':.45,'Normal':t('Bump',{'Height':noise(t,P,60.,3.),'Strength':.08,'Distance':.004})})); return m
def lace_h():
    m,t=material('lace'); T=AT(t,'tc'); n=t('TexVoronoi',{'Vector':T,'Scale':150.}).outputs[0]; s=t('MixShader',{0:.45,1:t('BsdfDiffuse',{'Color':(.82,.80,.75,1)}),2:t('BsdfTranslucent',{'Color':(.85,.83,.78,1)})}); t.surf(t('MixShader',{0:t.ramp(n,[(.18,.30),(.42,.94)]),1:t('BsdfTransparent'),2:s})); return m
def room_h():
    m,t=material('room'); r=ATT(t,'a'); c=t.ramp(r,[(0,(.10,.075,.05)),(.35,(.24,.19,.13)),(.7,(.16,.12,.085)),(1,(.32,.27,.20))]); t.surf(t('BsdfDiffuse',{'Color':c})); return m
def leaf_h():
    m,t=material('gleaf'); a=ATT(t,'a'); c=t.ramp(a,[(0,(.018,.060,.010)),(.5,(.040,.115,.018)),(1,(.085,.18,.035))]); d=t('BsdfPrincipled',{'Base Color':c,'Roughness':.5,'Specular IOR Level':.35}); t.surf(t('MixShader',{0:.32,1:d,2:t('BsdfTranslucent',{'Color':t.mix(1,c,(1.4,1.7,.8),'MULTIPLY')})})); return m
def petal_h(name,c0,c1):
    m,t=material(name); a=ATT(t,'a'); c=t.mix(a,c0,c1); d=t('BsdfPrincipled',{'Base Color':c,'Roughness':.55,'Specular IOR Level':.2,'Sheen Weight':.2}); t.surf(t('MixShader',{0:.35,1:d,2:t('BsdfTranslucent',{'Color':c})})); return m
def cut_h():
    m,t=material('logend'); T=AT(t,'tc'); a=ATT(t,'a'); w=t('TexWave',{'Vector':T,'Scale':26.,'Distortion':2.2,'Detail':3.},wave_type='RINGS',rings_direction='Z').outputs[1]; c=t.mix(w,(.42,.27,.13),(.60,.43,.24)); c=t.mix(t.math('MULTIPLY',a,.65),c,(.24,.19,.14)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.85})); return m
def clock_h():
    m,t=material('clock'); t.surf(t('BsdfPrincipled',{'Base Color':(.02,.05,.14,1),'Roughness':.4})); return m
def house_mats(style):
    log={'brown':((.040,.0165,.0075),(.205,.090,.036)),'dark':((.016,.0085,.005),(.092,.045,.022)),'honey':((.115,.050,.018),(.40,.205,.082)),'grey':((.030,.024,.018),(.150,.118,.088))}[style['log']]
    M=dict(log=wood_h('log',*log,grey=style.get('grey',.12)),trim=wood_h('trim',tuple(x*style.get('trim',.8) for x in log[0]),tuple(x*style.get('trim',.8) for x in log[1]),grey=style.get('grey',.12)*.6),plaster=plaster_h('plaster_h',style.get('plaster',[(.72,.70,.64),(.70,.66,.56),(.74,.73,.70)])),stone=stone_h(),tile=tile_h('tile_h',style.get('tile',[(.060,.026,.017),(.115,.045,.026),(.165,.066,.036),(.105,.052,.034),(.21,.095,.052)]),style.get('moss',.5)),
      paint=paint_h('window_paint',[(.74,.73,.69)],.38,.18),glass=pane('window_glass',(.86,.92,.90),1.05,.035),lace=lace_h(),room=room_h(),shutter=paint_h('shutter_paint',style.get('shutter',[(.018,.085,.042),(.022,.070,.050),(.105,.022,.014),(.030,.095,.040)]),.46,.22),zinc=galv_mat() if not style.get('cu') else plain('copper_gutter',(.115,.066,.042),.5,.75,var=.4),cap=plaster_h('chimney_plaster',[(.46,.43,.38),(.52,.50,.45)]),box=wood_h('flowerbox',(.040,.018,.009),(.16,.075,.032)),leaf=leaf_h(),petal=petal_h('petal',(.46,.006,.010),(.80,.030,.022)),stem=plain('stem',(.06,.10,.03),.7),
      door=wood_h('door_wood',(.050,.022,.010),(.22,.105,.045),.5,spec=.45),cut=cut_h(),bark=wood_h('bark_side',(.045,.030,.020),(.21,.15,.095)),iron=plain('wrought_iron',(.018,.018,.018),.5,.6),step=plain('step_stone',(.31,.30,.275),.85,bump=.4,scale=24.,var=.25),board=wood_h('board',tuple(x*1.25 for x in log[0]),tuple(x*1.15 for x in log[1]),grey=style.get('grey',.12)*.5),brass=plain('brass_h',(.52,.38,.16),.35,.9),sand=plain('sandstone_trim',(.40,.375,.32),.85,bump=.3,scale=30.,var=.12),text=plain('white_letters',(.62,.58,.48),.8),shingle=wood_h('shingle',(.045,.038,.030),(.21,.185,.155),grey=.5),copper=plain('copper_green',(.13,.25,.20),.6,.3,var=.35),clock=clock_h())
    return [M[n] for n in HN]
def hmesh(name,K,mats,coll,sharp=34):
    d=K.arrays(); o=kitmesh(name,d,mats,coll,sharp=sharp); at=o.data.attributes.new('tc','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',d['t'].ravel()); return o
def geranium(seed):
    """window box with hanging geraniums, 1 m long, outer side +Y"""
    r=np.random.default_rng(seed); K=HK(); K.box((0,0,.0),(.98,.175,.155),None,.008,'box'); n=90 if LIGHT else 330; x=r.uniform(-.50,.50,n); an=r.uniform(-.5,1.25,n); rad=r.uniform(.05,.20,n)*(1+.25*np.sin(x*9+seed)); y=.02+np.sin(an)*rad*1.0; z=.07+np.cos(an)*rad*1.05-np.maximum(np.sin(an),0)*r.uniform(0,.20,n); C=np.stack([x,y,z],1)
    N=np.stack([r.normal(0,.5,n),np.sin(an)*1.0+r.normal(0,.4,n),np.cos(an)*.9+.3+r.normal(0,.3,n)],1); N/=np.linalg.norm(N,axis=1,keepdims=True); U=np.cross(N,r.normal(0,1,(n,3))); U/=np.linalg.norm(U,axis=1,keepdims=True); W=np.cross(N,U); R=r.uniform(.020,.040,n)*(1.7 if LIGHT else 1.); k=4 if LIGHT else 9; a=np.arange(k)*2*np.pi/k; rr=1+.10*np.cos(a*4.5); ring=C[:,None]+(np.cos(a)[None,:,None]*U[:,None]+np.sin(a)[None,:,None]*W[:,None])*(R[:,None]*rr[None])[...,None]+N[:,None]*(.18*R)[:,None,None]*(1+.5*np.cos(a*3))[None,:,None]; v=np.concatenate([ring,C[:,None]],1).reshape(-1,3); b=np.arange(n)[:,None]*(k+1); i=np.arange(k); q=np.stack(np.broadcast_arrays(b+i,b+(i+1)%k,b+k,b+k),-1).reshape(-1,4); K.add(v,q,'leaf',np.repeat(r.random(n),k+1))
    n=int(r.integers(38,52))//(2 if LIGHT else 1); x=r.uniform(-.49,.49,n); an=r.uniform(-.55,1.45,n); rad=r.uniform(.15,.27,n); C=np.stack([x,.02+np.sin(an)*rad,.08+np.cos(an)*rad-np.maximum(np.sin(an),0)*r.uniform(0,.20,n)],1)
    for c in C:
        o=np.array([c[0]*.92,.0,.06]); None if LIGHT else K.tube(spl([o,(o+c)/2+[0,0,.03],c],5),.0016,4,m=hi['stem'],cap=False); f=5 if LIGHT else int(r.integers(12,22)); d=r.normal(0,1,(f,3))+[0,.5,.5]; d/=np.linalg.norm(d,axis=1,keepdims=True); p=c+d*r.uniform(.022,.034); U=np.cross(d,r.normal(0,1,(f,3))); U/=np.linalg.norm(U,axis=1,keepdims=True); W=np.cross(d,U); a=np.arange(10)*np.pi/5; rr=np.where(np.arange(10)%2,.0060,.0145)*(2. if LIGHT else 1.); ring=p[:,None]+(np.cos(a)[None,:,None]*U[:,None]+np.sin(a)[None,:,None]*W[:,None])*rr[None,:,None]+d[:,None]*np.where(np.arange(10)%2,-.001,.003)[None,:,None]; v=np.concatenate([ring,(p-d*.002)[:,None]],1).reshape(-1,3); b=np.arange(f)[:,None]*11; i=np.arange(10); K.add(v,np.stack(np.broadcast_arrays(b+i,b+(i+1)%10,b+10,b+10),-1).reshape(-1,4),'petal',np.repeat(np.clip(r.random()*.7+r.random(f)*.3,0,1),11))
    return K
TYPES={
 'chalet_a':(lambda:chalet(),dict(log='brown',trim=.85)),
 'chalet_b':(lambda:chalet(W=9.0,D=9.4,fl=1,hb=2.55,pitch=25,ovF=1.8,wins=((1,2),(3,3)),balk=1,balz=2,side=False,txt=None,attic=2,chim=(-.22,.12)),dict(log='dark',trim=.9,grey=.18,moss=.8)),
 'chalet_c':(lambda:chalet(W=12.6,D=11.4,fl=2,hb=2.7,pitch=22.5,ovF=2.3,ovE=1.5,wins=((2,3),(3,3),(3,3)),balk=2,balz=1,side=True,txt='Anno 1824',attic=3,chim=(.18,-.12)),dict(log='honey',trim=.62,grey=.05,moss=.25,tile=[(.10,.040,.024),(.17,.066,.036),(.23,.095,.050),(.15,.068,.040)])),
 'barn_a':(lambda:barn(),dict(log='grey',trim=.9,grey=.45,moss=.95,tile=[(.040,.032,.026),(.075,.050,.036),(.105,.062,.040),(.060,.045,.036)])),
 'barn_b':(lambda:barn(8.4,9.6,3.7,24.),dict(log='dark',trim=1.,grey=.30,moss=.7)),
 'town_a':(lambda:townhouse(),dict(log='brown',plaster=[(.70,.66,.55),(.72,.70,.64),(.66,.56,.40),(.70,.62,.48)])),
 'town_b':(lambda:townhouse(11.4,11.8,3,30.,bal=False),dict(log='brown',plaster=[(.74,.72,.67),(.62,.55,.42),(.70,.64,.52),(.60,.62,.58)],tile=[(.10,.040,.024),(.17,.066,.036),(.23,.095,.050),(.15,.068,.040)])),
 'church':(lambda:church(),dict(log='grey',plaster=[(.74,.725,.68),(.74,.725,.68)],tile=[(.050,.030,.022),(.085,.045,.030),(.125,.062,.040),(.075,.045,.034)])),
 'boathouse':(lambda:boathouse(),dict(log='grey',grey=.4,moss=.8)),
 'boat_a':(lambda:rowboat(),dict(log='honey',shutter=[(.02,.07,.16),(.02,.07,.16)])),
 'boat_b':(lambda:rowboat(4.8,1.55,.55),dict(log='honey',shutter=[(.16,.02,.015),(.16,.02,.015)])),
}
def build(names=None):
    reset(); t0=time.time(); GC=bpy.data.collections.new('_ger'); bpy.context.scene.collection.children.link(GC); ms=house_mats(dict(log='brown')); gm=[hmesh(f'ger{i}',geranium(40+i),ms,GC).data for i in range(5)]; pk=petal_h('petal_pink',(.62,.05,.16),(.85,.22,.36)); 
    for i in(3,): gm[i].materials[hi['petal']]=pk
    for n,(fn,st) in TYPES.items():
        if names and n not in names: continue
        house.g=np.random.default_rng(sum(map(ord,n))); K,G_=fn(); C=bpy.data.collections.new(n); bpy.context.scene.collection.children.link(C); o=hmesh(n+'_parts',K,house_mats(st),C)
        for j,(x,y,z,rz,L,k) in enumerate(G_): q=bpy.data.objects.new(f'{n}_ger{j}',gm[k]); q.location=(x,y,z); q.rotation_euler=(0,0,rz+math.pi*0); q.scale=(L,1,1); C.objects.link(q)
        print('HOUSE',n,len(o.data.vertices),'boxes',len(G_),round(time.time()-t0,1),flush=True)
if __name__=='__main__':
    a=args(); names=[x for x in a[0].split(',')] if a and a[0]!='all' else None; build(names)
    if len(a)>1:
        # test picture: name, camera
        bpy.data.collections['_ger'].hide_render=True; n=a[0].split(',')[0]; cycles(int(a[2]) if len(a)>2 else 1000,int((int(a[2]) if len(a)>2 else 1000)*.66),int(a[3]) if len(a)>3 else 24,threads=4); daylight(az=float(a[4]) if len(a)>4 else 152,el=40,view=90); bpy.context.scene.view_settings.exposure=.45
        mt,t=material('lawn'); P=POS(t); t.surf(t('BsdfPrincipled',{'Base Color':t.mix(1,tex(t,'leafy_grass','diff',P,.4),(.5,.75,.25),'MULTIPLY'),'Roughness':1.})); bpy.ops.mesh.primitive_plane_add(size=400,location=(0,0,-.05)); bpy.context.object.data.materials.append(mt)
        V={'g':((26.,-36.,9.),(0,4.,13.),52),'o':((3.6,-4.4,2.3),(0,0,.3),42),'f':((7.5,-21.,2.2),(-.4,-3.,4.4),44),'c':((7.6,-10.2,4.9),(4.6,-5.6,5.1),46),'w':((1.5,-8.3,4.1),(2.35,-5.1,4.15),46),'s':((14.,-9.,3.2),(3.5,-2.,3.0),46),'r':((9.5,-9,10.8),(2.5,-1,8.2),40),'e':((-5.0,-10.2,1.7),(-3.2,-3.,6.2),60)}
        for k in a[1]: e,at_,fv=V[k]; camera(e,at_,fov=fv); render(OUT+f'house_{n}_{k}.jpg')
    else: bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/houses'+('_light' if os.environ.get('LIGHT') else '')+'.blend'); print('SAVED houses')
