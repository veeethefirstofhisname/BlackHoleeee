import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *; from layout import *
def tex(t,name,kind,vec,scale=1.,box=False,blend=.35):
    import glob
    f=[p for p in glob.glob(f'{A}textures/{name}/{name}_*') if p.rsplit('_',1)[1].split('.')[0].lower() in {'diff':('diffuse','diff'),'rough':('rough',),'disp':('displacement','disp'),'ao':('ao',)}.get(kind,()) or (kind=='nor' and '_nor_gl.' in p)][0]
    n=t('TexImage'); n.image=bpy.data.images.load(f,check_existing=True); n.image.colorspace_settings.name='sRGB' if kind=='diff' else 'Non-Color'
    if box: n.projection='BOX'; n.projection_blend=blend
    mp=t('Mapping',{0:vec}); mp.inputs['Scale'].default_value=(scale,)*3; t.t.links.new(mp.outputs[0],n.inputs[0]); return n.outputs[0]
def tex4(t,name,kind,vec,scale=1.,blend=.35):
    """rock from the sharper 4k maps, mapped from three sides: kind diff (colour) or h (height)"""
    f=f'{A}textures4/{name}/{name}_'+dict(diff='diffuse.jpg',h='height.png')[kind]; n=t('TexImage'); n.image=bpy.data.images.load(f,check_existing=True); n.image.colorspace_settings.name='sRGB' if kind=='diff' else 'Non-Color'; n.projection='BOX'; n.projection_blend=blend
    mp=t('Mapping',{0:vec}); mp.inputs['Scale'].default_value=(scale,)*3; t.t.links.new(mp.outputs[0],n.inputs[0]); return n.outputs[0]
def ground_material(simple=False,vil=False):
    m,t=material('ground'+('_s' if simple else '_v' if vil else '')); g=t('NewGeometry'); P=g.outputs['Position']; nz=t('SeparateXYZ',{0:g.outputs['Normal']}).outputs[2]; at=lambda n:t('Attribute',attribute_name=n).outputs['Fac']; N=lambda s,d=5.,r=.55,v=None:t('TexNoise',{'Vector':P if v is None else v,'Scale':s,'Detail':d,'Roughness':r}).outputs[0]
    n1,n2,n3=N(.035),N(.35,4.),N(1.6,5.,.62)
    fl=t.mix(t.ramp(n2,[(.40,0),(.62,1)]),tex(t,'forrest_ground_01','diff',P,.42),tex(t,'forest_ground_04','diff',P,.5)); fl=t.mix(1,fl,t.ramp(n3,[(.3,(.26,.25,.13)),(.7,(.50,.50,.24))]),'MULTIPLY')
    gr=t.mix(t.ramp(n3,[(.35,0),(.65,1)]),tex(t,'leafy_grass','diff',P,.33),tex(t,'forrest_ground_01','diff',P,.21)); gr=t.mix(1,gr,t.ramp(n1,[(.3,(.36,.56,.18)),(.5,(.52,.68,.24)),(.7,(.74,.78,.32))]),'MULTIPLY'); gr=t.mix(t.ramp(N(.9,6.,.7),[(.56,0),(.72,.55)]),gr,(.16,.135,.06))
    if simple:
        c=t.mix(at('mead'),t.mix(t.ramp(n1,[(.35,0),(.7,.5)]),fl,gr),gr); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.95,'Specular IOR Level':.15})); return m
    k13=t.ramp(n1,[(.42,0),(.58,1)]); rk=t.mix(k13,tex4(t,'marble_cliff_03','diff',P,.12),tex4(t,'marble_cliff_01','diff',P,.155)); rk=t('HueSaturation',{'Saturation':.30,'Value':1.02,'Color':rk}).outputs[0]
    hr=t.mix(k13,tex4(t,'marble_cliff_03','h',P,.12),tex4(t,'marble_cliff_01','h',P,.155)); hf=tex4(t,'marble_cliff_03','h',t('Mapping',{0:P,2:(.4,.2,.9)}),.50)                                   # height of the scan: dark in the cracks, pale on the edges, once large and once fine
    rk=t.mix(1,rk,t.ramp(hr,[(.16,.30),(.38,.74),(.60,1.02),(.82,1.22)]),'MULTIPLY'); rk=t.mix(1,rk,t.ramp(hf,[(.18,.52),(.44,.90),(.64,1.06),(.88,1.26)]),'MULTIPLY')
    li=t.math('ADD',t('TexVoronoi',{'Vector':P,'Scale':5.2}).outputs[0],t.math('MULTIPLY',N(21.,4.,.65),.42)); rk=t.mix(t.math('MULTIPLY',t.ramp(li,[(.46,1),(.52,0)]),t.ramp(N(.33,4.),[(.50,0),(.60,.62)])),rk,t.mix(N(2.1,3.),(.095,.100,.080),(.46,.46,.38)))                                             # crusts of lichen, some dark, some pale
    rk=t.mix(1,rk,t.ramp(N(.06,5.,.6),[(.3,(.70,.72,.76)),(.5,(1,1,1)),(.72,(1.16,1.12,1.02))]),'MULTIPLY')
    oc=N(1.,6.,.62,t('Mapping',{0:P,3:(.11,.11,.05)})); rk=t.mix(t.ramp(oc,[(.55,0),(.68,.55)]),rk,(.36,.25,.13)); st=N(1.,6.,.62,t('Mapping',{0:P,3:(.42,.42,.028)})); rk=t.mix(t.ramp(st,[(.54,0),(.66,.40)]),rk,(.060,.061,.060))
    up=t.math('ADD',t.math('ADD',nz,t.math('MULTIPLY',t.math('SUBTRACT',N(.45,6.,.65),.5),1.0)),t.math('MULTIPLY',t.math('SUBTRACT',.55,hr),.55)); rk=t.mix(t.ramp(up,[(.58,0),(.68,.9)]),rk,t.mix(1,t.mix(n3,(.030,.050,.010),(.115,.150,.040)),t.ramp(N(14.,5.,.7),[(.32,.45),(.68,1.45)]),'MULTIPLY'))
    gv=t.mix(1,tex(t,'ganges_river_pebbles','diff',P,.5),(.80,.80,.78),'MULTIPLY'); pa=t.mix(.42,t.mix(1,tex(t,'rocky_trail','diff',P,.6),(1.30,1.20,1.05),'MULTIPLY'),(.40,.325,.235))
    c=t.mix(t.ramp(n1,[(.42,0),(.66,.8)]),fl,gr); md=t.mix(1,gr,t.mix(t.ramp(N(.022,3.),[(.42,0),(.58,1)]),(.70,1.02,.52),(1.02,1.12,.62)),'MULTIPLY'); c=t.mix(at('mead'),c,md); c=t.mix(at('rock'),c,rk); c=t.mix(at('gravel'),c,gv); c=t.mix(at('path'),c,pa)
    if vil:
        fine=N(9.,5.,.7); lawn=t.mix(1,tex(t,'leafy_grass','diff',P,.55),t.mix(t.ramp(N(.12,4.),[(.35,0),(.65,1)]),(.50,.78,.30),(.74,.92,.40)),'MULTIPLY'); lawn=t.mix(1,lawn,t.ramp(fine,[(.3,.78),(.7,1.18)]),'MULTIPLY'); c=t.mix(at('mead'),c,lawn); c=t.mix(at('rock'),c,rk); c=t.mix(at('gravel'),c,t.mix(1,tex(t,'ganges_river_pebbles','diff',P,.55),(1.25,1.22,1.15),'MULTIPLY')); c=t.mix(at('path'),c,pa)
        asp=t('HueSaturation',{'Saturation':.25,'Value':1.,'Color':tex(t,'asphalt_04','diff',P,.45)}).outputs[0]; asp=t.mix(.55,asp,t.mix(N(.6,6.,.65),(.105,.103,.10),(.215,.21,.20))); c=t.mix(t.ramp(at('edge'),[(.25,0),(.85,.80)]),c,t.mix(1,t('HueSaturation',{'Saturation':.45,'Value':1.,'Color':tex(t,'gravel_road','diff',P,.6)}).outputs[0],(1.05,1.05,.95),'MULTIPLY')); c=t.mix(at('lane'),c,asp); c=t.mix(at('quay'),c,t.mix(.35,t.mix(1,tex(t,'gravel_floor_02','diff',P,.5),(1.2,1.15,1.05),'MULTIPLY'),(.36,.32,.26))); c=t.mix(t.math('MULTIPLY',at('wet'),.62),c,t.mix(1,c,(.42,.44,.42),'MULTIPLY'))
    h=t.mix(at('rock'),tex(t,'forrest_ground_01','disp',P,.42),t.math('ADD',hr,t.math('MULTIPLY',hf,.16))); h=t.mix(at('gravel'),h,tex(t,'ganges_river_pebbles','disp',P,.5))
    b=t('Bump',{'Height':t.math('ADD',h,t.math('MULTIPLY',n3,.35)),'Strength':.9,'Distance':t.math('ADD',.18,t.math('MULTIPLY',at('rock'),.62))}); sf=t('BsdfPrincipled',{'Base Color':c,'Roughness':.92,'Specular IOR Level':.25,'Normal':b})
    if vil:                                                                             # asphalt of the lanes and the fine gravel of the promenade lie flat: a skin of their own
        ta=t('HueSaturation',{'Saturation':.30,'Value':1.,'Color':tex(t,'asphalt_02','diff',P,.30)}).outputs[0]; tb=t('HueSaturation',{'Saturation':.25,'Value':1.,'Color':tex(t,'asphalt_02','diff',t('Mapping',{0:P,2:(0,0,1.1)}),.83)}).outputs[0]; q=t.mix(.45,ta,tb); q=t.mix(1,q,t.ramp(N(.23,5.,.6),[(.32,(.80,.80,.80)),(.5,(1.02,1.01,1.)),(.70,(1.26,1.24,1.20))]),'MULTIPLY'); q=t.mix(t.ramp(N(2.6,6.,.7),[(.54,0),(.72,.35)]),q,(.30,.275,.235))      # worn, dusty where nobody drives
        w_=t('Mapping',{0:t('VectorMath',{0:P,1:t('VectorMath',{0:t('TexNoise',{'Vector':P,'Scale':.9,'Detail':4.}).outputs[1],3:1.2},operation='SCALE').outputs[0]}).outputs[0],3:(1.,1.,0.)}); cr=t('TexVoronoi',{'Vector':w_,'Scale':.17},feature='DISTANCE_TO_EDGE').outputs[0]; q=t.mix(t.math('MULTIPLY',t.ramp(cr,[(.0035,1),(.0065,0)]),t.ramp(N(.11,2.),[(.46,0),(.52,.85)])),q,(.040,.040,.041))      # cracks sealed with bitumen
        q=t.mix(t.math('MULTIPLY',at('edge'),.8),q,(.29,.27,.23)); ro=t.math('ADD',.62,t.math('MULTIPLY',t('SeparateColor',{0:tex(t,'asphalt_02','rough',P,.30)}).outputs[0],.30))
        ha=t.math('ADD',tex(t,'asphalt_02','disp',P,.30),t.math('MULTIPLY',tex(t,'asphalt_02','disp',P,.83),.6)); road=t('BsdfPrincipled',{'Base Color':q,'Roughness':ro,'Specular IOR Level':.35,'Normal':t('Bump',{'Height':ha,'Strength':.8,'Distance':.012})})
        gq=t.mix(.35,t.mix(1,tex(t,'gravel_floor_02','diff',P,.5),(1.2,1.15,1.05),'MULTIPLY'),(.36,.32,.26)); quay=t('BsdfPrincipled',{'Base Color':gq,'Roughness':.9,'Specular IOR Level':.25,'Normal':t('Bump',{'Height':tex(t,'gravel_floor_02','disp',P,.5),'Strength':.8,'Distance':.02})}); sf=t('MixShader',{0:at('quay'),1:sf,2:quay}); sf=t('MixShader',{0:t.ramp(at('lane'),[(.35,0),(.65,1)]),1:sf,2:road})
    t.surf(sf); return m
def land_material():
    """satellite colours, with the roughness of tree tops and crags added"""
    m,t=material('land'); im=bpy.data.images.load(G+'sat.png',check_existing=True); x=t('TexImage'); x.image=im; x.interpolation='Cubic'; P=t('NewGeometry').outputs['Position']
    n=t('TexNoise',{'Vector':P,'Scale':.045,'Detail':6.,'Roughness':.7}).outputs[0]; n2=t('TexNoise',{'Vector':P,'Scale':.012,'Detail':8.,'Roughness':.62}).outputs[0]
    lum=t('RGBToBW',{0:x}).outputs[0]; dark=t.ramp(lum,[(.05,1),(.16,0)]); c=t.mix(1,x,t.mix(dark,t.ramp(n2,[(.3,.72),(.7,1.25)]),t.ramp(n,[(.35,.45),(.62,1.35)])),'MULTIPLY')
    # a map picture smears on steep flanks: woodland floor there, and grey crag only on the real walls, below the snow line
    g=t('NewGeometry'); nz=t('SeparateXYZ',{0:g.outputs['Normal']}).outputs[2]; hz=t('SeparateXYZ',{0:P}).outputs[2]; low=t.ramp(t.math('DIVIDE',hz,3000.),[(.42,1),(.56,0)]); n4=t('TexNoise',{'Vector':P,'Scale':.0022,'Detail':9.,'Roughness':.62}).outputs[0]
    wd=t.mix(n2,(.016,.030,.010),(.038,.058,.018)); steep=t.math('MULTIPLY',t.ramp(nz,[(.72,1),(.93,0)]),low); c=t.mix(t.math('MULTIPLY',steep,.86),c,wd)
    wall=t.math('MULTIPLY',t.ramp(t.math('ADD',nz,t.math('MULTIPLY',t.math('SUBTRACT',n4,.5),.55)),[(.46,1),(.60,0)]),low); n5=t('TexNoise',{'Vector':t('Mapping',{0:P,3:(.02,.02,.05)}),'Scale':1.,'Detail':7.,'Roughness':.7}).outputs[0]; c=t.mix(t.math('MULTIPLY',wall,t.ramp(n5,[(.40,.15),(.62,.78)])),c,t.mix(n2,(.10,.105,.10),(.235,.23,.215)))
    pale=t.math('MULTIPLY',t.math('MULTIPLY',t.ramp(lum,[(.13,0),(.27,1)]),t.ramp(nz,[(.78,1),(.93,0)])),t.ramp(t.math('DIVIDE',hz,3000.),[(.38,0),(.46,1)])); led=t('TexNoise',{'Vector':t('Mapping',{0:P,3:(.0035,.0035,.034)}),'Scale':1.,'Detail':8.,'Roughness':.68}).outputs[0]; n6=t('TexNoise',{'Vector':P,'Scale':.02,'Detail':7.,'Roughness':.72}).outputs[0]; ro=t.mix(t.ramp(led,[(.36,0),(.62,1)]),(.095,.098,.102),(.250,.242,.226)); ro=t.mix(t.ramp(n6,[(.46,0),(.60,.8)]),ro,(.050,.066,.024)); c=t.mix(pale,c,ro)
    b=t('Bump',{'Height':t.math('ADD',t.mix(dark,n2,n),t.math('MULTIPLY',t.math('MULTIPLY',pale,led),1.6)),'Strength':.55,'Distance':14.}); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.95,'Specular IOR Level':.1,'Normal':b})); return m
def alps_material():
    """high range: blue grey rock, snow where it can lie, more of it higher up"""
    m,t=material('alps'); g=t('NewGeometry'); P=g.outputs['Position']; nz=t('SeparateXYZ',{0:g.outputs['Normal']}).outputs[2]; hz=t.math('DIVIDE',t('SeparateXYZ',{0:P}).outputs[2],3400.); N=lambda s,d=8.,r=.62,v=None:t('TexNoise',{'Vector':P if v is None else v,'Scale':s,'Detail':d,'Roughness':r}).outputs[0]
    n1,n2=N(.0012),N(.0065,8.,.68); im=bpy.data.images.load(G+'sat.png',check_existing=True); x=t('TexImage'); x.image=im; lum=t('RGBToBW',{0:x}).outputs[0]
    ro=t.mix(n2,(.070,.076,.088),(.235,.225,.215)); wp=t('VectorMath',{0:P,1:t('VectorMath',{0:t('TexNoise',{'Vector':P,'Scale':.0009,'Detail':5.,'Roughness':.6}).outputs[1],1:(900.,900.,900.)},operation='MULTIPLY').outputs[0]},operation='ADD').outputs[0]; ro=t.mix(t.ramp(N(1.,7.,.68,t('Mapping',{0:wp,2:(.16,.10,0.),3:(.0011,.0011,.0040)})),[(.46,0),(.68,.42)]),ro,(.32,.30,.275)); al=t.mix(n2,(.045,.060,.028),(.13,.135,.075)); ro=t.mix(t.ramp(t.math('ADD',hz,t.math('MULTIPLY',t.math('SUBTRACT',n1,.5),.25)),[(.36,1),(.50,0)]),ro,al)
    lie=t.math('ADD',t.math('ADD',nz,t.math('MULTIPLY',t.math('SUBTRACT',hz,.62),.95)),t.math('ADD',t.math('MULTIPLY',t.math('SUBTRACT',n2,.5),.55),t.math('MULTIPLY',t.math('SUBTRACT',lum,.5),.22))); sn=t.math('MULTIPLY',t.ramp(lie,[(.70,0),(.80,1)]),t.ramp(t.math('ADD',hz,t.math('MULTIPLY',t.math('SUBTRACT',n1,.5),.20)),[(.44,0),(.54,1)]))
    c=t.mix(sn,ro,t.mix(n1,(.80,.83,.87),(.90,.90,.90))); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':t.mix(sn,.95,.6),'Specular IOR Level':.15,'Normal':t('Bump',{'Height':n2,'Strength':.5,'Distance':45.})})); return m
def alps_material2():
    """high range from mk_alps.py: snow, ribs and beds come baked per point, the finest grain is added here"""
    m,t=material('alps2'); P=t('NewGeometry').outputs['Position']; at=lambda n:t('Attribute',attribute_name=n).outputs['Fac']; N=lambda s,d=8.,r=.62,v=None:t('TexNoise',{'Vector':P if v is None else v,'Scale':s,'Detail':d,'Roughness':r}).outputs[0]; hz=t.math('DIVIDE',t('SeparateXYZ',{0:P}).outputs[2],3400.)
    n1,n2,n3=N(.0011),N(.0075,9.,.70),N(.021,6.,.66); sn,rib,bed=at('snow'),at('rib'),at('bed')
    ro=t.mix(t.ramp(n2,[(.30,0),(.70,1)]),(.062,.064,.070),(.205,.192,.176)); ro=t.mix(t.math('MULTIPLY',t.ramp(n1,[(.42,0),(.62,1)]),.55),ro,(.255,.222,.180)); ro=t.mix(t.math('MULTIPLY',t.ramp(bed,[(.60,0),(.74,1),(.97,1),(1,0)]),.35),ro,(.30,.28,.255)); ro=t.mix(t.math('MULTIPLY',t.ramp(rib,[(.10,1),(.45,0)]),.45),ro,(.050,.053,.060))
    al=t.mix(n2,(.040,.056,.024),(.118,.125,.062)); ro=t.mix(t.math('MULTIPLY',t.ramp(t.math('ADD',hz,t.math('MULTIPLY',t.math('SUBTRACT',n1,.5),.25)),[(.34,1),(.50,0)]),t.ramp(rib,[(.35,1),(.80,.35)])),ro,al)
    e=t.math('ADD',sn,t.math('MULTIPLY',t.math('SUBTRACT',n3,.5),1.25)); k=t.math('MULTIPLY',t.ramp(e,[(.34,0),(.60,1)]),t.ramp(sn,[(.02,0),(.16,1)]))
    c=t.mix(k,ro,t.mix(n1,(.80,.83,.87),(.90,.90,.89))); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':t.mix(k,.95,.55),'Specular IOR Level':.18,'Normal':t('Bump',{'Height':t.math('ADD',t.math('MULTIPLY',n2,t.mix(k,1.,.25) if 0 else 1.),t.math('MULTIPLY',n3,.35)),'Strength':t.math('SUBTRACT',.62,t.math('MULTIPLY',k,.45)),'Distance':38.})})); return m
def lake_material(shore=False):
    """the glacier lake: one calm turquoise surface. Waves smaller than a pixel count as roughness, so clouds and snow never stand on the water as hard patches; wind lanes are soft; milky water hides the ground after about a metre.
    LAKE=old: the first version, still used by the pictures taken from the quay"""
    if os.environ.get('LAKE')=='old': return lake_first(shore)
    m,t=material('lake'+('_shore' if shore else '')); P=t('NewGeometry').outputs['Position']; cd=t('CameraData').outputs['View Distance']
    mp=t('Mapping',{0:P}); mp.inputs['Scale'].default_value=(1,.55,1)
    w1=t('TexNoise',{'Vector':mp,'Scale':.16,'Detail':6.,'Roughness':.62}).outputs[0]; w2=t('TexNoise',{'Vector':mp,'Scale':1.4,'Detail':4.,'Roughness':.6}).outputs[0]
    gust=t('TexNoise',{'Vector':t('Mapping',{0:P,3:(.0022,.0007,1)}),'Scale':1.,'Detail':6.,'Roughness':.6}).outputs[0]
    streak=t('TexNoise',{'Vector':t('Mapping',{0:P,3:(.021,.0045,1),2:(0,0,.35)}),'Scale':1.,'Detail':5.,'Roughness':.62}).outputs[0]
    g=t.ramp(t.math('ADD',t.math('MULTIPLY',gust,.62),t.math('MULTIPLY',streak,.38)),[(.36,0),(.64,1)])          # wind lanes: soft, never a hard edge
    far=t.ramp(t.math('DIVIDE',cd,9000.),[(0,0),(.12,.7),(1,1)]); near=t.math('SUBTRACT',1.,far); wind=t.math('ADD',.75,t.math('MULTIPLY',g,.60)); k=t.math('MULTIPLY',wind,t.math('ADD',.055,t.math('MULTIPLY',t.ramp(t.math('DIVIDE',cd,2500.),[(0,0),(.7,1)]),.085)))
    # seen at a low angle, water shows mostly the sides of its waves that lean towards the eye
    vw=t('VectorMath',{0:t('NewGeometry').outputs['Incoming'],1:(1.,1.,0.)},operation='MULTIPLY').outputs[0]; lean=t('VectorMath',{0:t('VectorMath',{0:vw,1:t('CombineXYZ',{0:k,1:k,2:0.})},operation='MULTIPLY').outputs[0],1:(0.,0.,1.)},operation='ADD').outputs[0]; lean=t('VectorMath',{0:lean},operation='NORMALIZE').outputs[0]
    b=t('Bump',{'Height':t.math('ADD',w1,t.math('MULTIPLY',w2,.12)),'Strength':t.math('MULTIPLY',near,.55),'Distance':.35,'Normal':lean})
    ro=t.math('MULTIPLY',t.ramp(t.math('DIVIDE',cd,2500.),[(0,(.06,)*3),(.16,(.17,)*3),(.6,(.27,)*3)]),t.math('ADD',.70,t.math('MULTIPLY',g,.60)))
    wa=t('BsdfPrincipled',{'Base Color':t.mix(g,(.004,.122,.154),(.006,.155,.190)),'Roughness':ro,'IOR':1.333,'Specular IOR Level':.14,'Normal':b})
    if shore:                                                                        # clear at the edge, the bed shows through, turquoise with depth
        dp=t('Attribute',attribute_name='dep').outputs['Fac']; clear=t('BsdfTransparent',{'Color':t.mix(t.ramp(t.math('DIVIDE',dp,3.),[(0,0),(1,1)]),(.93,.98,.97),(.40,.80,.80))}); gl=t('BsdfGlossy',{'Color':(1,1,1,1),'Roughness':ro,'Normal':b}); thin=t('MixShader',{0:t('Fresnel',{'IOR':1.333,'Normal':b}),1:clear,2:gl}); wa=t('MixShader',{0:t.ramp(t.math('DIVIDE',dp,6.),[(.0,.04),(.03,.30),(.08,.80),(.15,1)]),1:thin,2:wa})
    t.surf(wa); return m
def lake_first(shore=False):
    m,t=material('lake'+('_shore' if shore else '')); P=t('NewGeometry').outputs['Position']; cd=t('CameraData').outputs['View Distance']
    mp=t('Mapping',{0:P}); mp.inputs['Scale'].default_value=(1,.55,1); 
    w1=t('TexNoise',{'Vector':mp,'Scale':.16,'Detail':6.,'Roughness':.62}).outputs[0]; w2=t('TexNoise',{'Vector':mp,'Scale':1.4,'Detail':4.,'Roughness':.6}).outputs[0]
    gust=t('TexNoise',{'Vector':t('Mapping',{0:P,3:(.0022,.0007,1)}),'Scale':1.,'Detail':6.,'Roughness':.6}).outputs[0]
    streak=t('TexNoise',{'Vector':t('Mapping',{0:P,3:(.021,.0045,1),2:(0,0,.35)}),'Scale':1.,'Detail':5.,'Roughness':.62}).outputs[0]      # cat's paws: wind roughens the water in long patches
    gust=t.math('ADD',t.math('MULTIPLY',gust,.62),t.math('MULTIPLY',streak,.38))
    far=t.ramp(t.math('DIVIDE',cd,9000.),[(0,0),(.12,.7),(1,1)]); near=t.math('SUBTRACT',1.,far); wind=t.math('ADD',.45,t.math('MULTIPLY',t.ramp(gust,[(.40,0),(.60,1)]),.92))      # calm water mirrors the far shore, ruffled water shows the sky above and its own colour
    # seen at a low angle, water shows mostly the sides of its waves that lean towards the eye: less mirror, higher sky
    vw=t('VectorMath',{0:t('NewGeometry').outputs['Incoming'],1:(1.,1.,0.)},operation='MULTIPLY').outputs[0]; lean=t('VectorMath',{0:t('VectorMath',{0:vw,1:t('CombineXYZ',{0:t.math('MULTIPLY',wind,t.math('ADD',.055,t.math('MULTIPLY',t.ramp(t.math('DIVIDE',cd,2500.),[(0,0),(.7,1)]),.085))),1:t.math('MULTIPLY',wind,t.math('ADD',.055,t.math('MULTIPLY',t.ramp(t.math('DIVIDE',cd,2500.),[(0,0),(.7,1)]),.085))),2:0.})},operation='MULTIPLY').outputs[0],1:(0.,0.,1.)},operation='ADD').outputs[0]; lean=t('VectorMath',{0:lean},operation='NORMALIZE').outputs[0]
    b=t('Bump',{'Height':t.math('ADD',w1,t.math('MULTIPLY',w2,.12)),'Strength':t.math('MULTIPLY',near,.55),'Distance':.35,'Normal':lean})
    ro=t.math('ADD',t.math('MULTIPLY',far,.07),t.math('MULTIPLY',t.ramp(gust,[(.42,0),(.50,.35),(.60,1)]),t.math('ADD',.05,t.math('MULTIPLY',far,.15)))); ro=t.math('ADD',ro,.045)
    col=t.mix(t.ramp(gust,[(.40,0),(.60,1)]),(.009,.128,.158),(.014,.166,.196))
    wa=t('BsdfPrincipled',{'Base Color':col,'Roughness':ro,'IOR':1.333,'Normal':b})
    if shore:                                                                        # clear at the edge, the bed shows through, turquoise with depth
        dp=t('Attribute',attribute_name='dep').outputs['Fac']; clear=t('BsdfTransparent',{'Color':t.mix(t.ramp(t.math('DIVIDE',dp,3.),[(0,0),(1,1)]),(.93,.98,.97),(.40,.80,.80))}); gl=t('BsdfGlossy',{'Color':(1,1,1,1),'Roughness':ro,'Normal':b}); thin=t('MixShader',{0:t('Fresnel',{'IOR':1.333,'Normal':b}),1:clear,2:gl}); wa=t('MixShader',{0:t.ramp(t.math('DIVIDE',dp,6.),[(.0,.03),(.10,.30),(.40,.82),(.85,1)]),1:thin,2:wa})
    t.surf(wa); return m
def instancer(name,pts,coll,seed=0):
    """pts: x,y,z,index,scale,turn"""
    me=bpy.data.meshes.new(name); n=len(pts); me.vertices.add(n); me.vertices.foreach_set('co',pts[:,:3].astype(np.float32).ravel())
    for k,a,ty in (('idx',pts[:,3].astype(np.int32),'INT'),('scl',pts[:,4].astype(np.float32),'FLOAT')): at=me.attributes.new(k,ty,'POINT'); at.data.foreach_set('value',a)
    rz=np.zeros((n,3),np.float32); rz[:,2]=pts[:,5]
    if pts.shape[1]>7: rz[:,0]=pts[:,6]; rz[:,1]=pts[:,7]
    at=me.attributes.new('rot','FLOAT_VECTOR','POINT'); at.data.foreach_set('vector',rz.ravel()); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    ng=bpy.data.node_groups.new('inst_'+name,'GeometryNodeTree'); ng.interface.new_socket('G',in_out='INPUT',socket_type='NodeSocketGeometry'); ng.interface.new_socket('G',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    N=ng.nodes; L=ng.links.new; i=N.new('NodeGroupInput'); u=N.new('NodeGroupOutput'); ip=N.new('GeometryNodeInstanceOnPoints'); ci=N.new('GeometryNodeCollectionInfo'); ci.inputs[0].default_value=coll; ci.inputs[1].default_value=True; ci.inputs[2].default_value=True
    ip.inputs['Pick Instance'].default_value=True
    def attr(nm,ty): a=N.new('GeometryNodeInputNamedAttribute'); a.data_type=ty; a.inputs[0].default_value=nm; return a.outputs[0]
    L(i.outputs[0],ip.inputs['Points']); L(ci.outputs[0],ip.inputs['Instance']); L(attr('idx','INT'),ip.inputs['Instance Index']); L(attr('scl','FLOAT'),ip.inputs['Scale']); L(attr('rot','FLOAT_VECTOR'),ip.inputs['Rotation']); L(ip.outputs[0],u.inputs[0])
    md=o.modifiers.new('inst','NODES'); md.node_group=ng; return o
def load_coll(lib,names):
    with bpy.data.libraries.load(ROOT+f'lib/{lib}.blend',link=False) as (a,b): want=[str(c) for c in a.collections if c in names]; b.collections=list(want)
    if lib in('trees','broad','plants','fore'):                                          # leaves: the finished picture lets them sway
        for c in b.collections:
            for o in(() if 'stone' in c.name else c.all_objects): o.pass_index=9
    return dict(zip(want,b.collections))
def place(lib,names=None):
    p=ROOT+f'lib/{lib}.blend'
    if not os.path.exists(p): print('no',lib); return []
    with bpy.data.libraries.load(p,link=False) as (a,b): b.collections=[c for c in a.collections if (names is None and not c.startswith('_')) or (names and c in names)]
    for c in b.collections: bpy.context.scene.collection.children.link(c)
    return b.collections
def landscape(near=True,back=False,alps=True,vil=False):
    q=np.load(G+'far.npz'); ml,mg,ms=land_material(),ground_material(),ground_material(True); B=(-255,295,-155,633)
    if near=='vil': v_=np.load(G+'vil.npz')['v']; B=(v_[0,0,0]+7,v_[0,-1,0]-7,v_[0,0,1]+7,v_[-1,0,1]-7)
    grp='village' if near=='vil' else 'hero'; fine=os.path.exists(G+f'alps_{grp}.npz')
    if fine: w=np.load(G+f'alps_{grp}.npz'); v=w['v']; mesh('alps',v,None,grid=v.shape[:2],mats=[alps_material2()],uv=w['uv'].reshape(-1,2),attrs={k_:w[k_].ravel() for k_ in('snow','rib','bed')})
    for k in ['front']+([] if fine else ['alps'])+(['back'] if back else []):
        v=q[k+'_v'].copy(); ny,nx,_=v.shape; i=np.arange((ny-1)*(nx-1)); r,c=divmod(i,nx-1); mi=None
        z=v[...,2]; z[z<1.2]=-6-(1.2-z[z<1.2])*2 if k!='alps' else z[z<1.2]
        if k!='alps':
            mi=q[k+'_ins'][r,c].astype(int); x,y=v[...,0],v[...,1]
            if near: e=np.minimum.reduce([x-B[0],B[1]-x,y-B[2],B[3]-y]); z-=np.clip(e*.35,0,5)*(e>0)
            if vil and near!='vil': e_=np.minimum.reduce([x+462,142-x,y-2064,2462-y]); z-=np.clip(e_*.35,0,7)*(e_>0)
        f=None
        if k!='alps' and near:
            f=np.stack([r*nx+c,r*nx+c+1,(r+1)*nx+c+1,(r+1)*nx+c],1); kp=~((e[r,c]>12)&(e[r+1,c+1]>12)&(e[r,c+1]>12)&(e[r+1,c]>12)); f=f[kp]; mi=mi[kp]           # nothing underneath the detailed ground
        if k=='front' and os.path.exists(G+f'far_{grp}.npz'):                          # beyond 2.6 km a finer mesh made for this viewpoint takes over
            w=np.load(G+f'far_{grp}.npz'); mesh('far',w['v'],None,grid=w['v'].shape[:2],mats=[ml],uv=w['uv'].reshape(-1,2)); cx,cy,_,ya,hw={'hero':(3.,7.,0,1.,49.),'village':(-205.2,2080.,0,1.5,38.)}[grp]
            if f is None: f=np.stack([r*nx+c,r*nx+c+1,(r+1)*nx+c+1,(r+1)*nx+c],1)
            m_=v[r,c][:,:2]; d_=np.hypot(m_[:,0]-cx,m_[:,1]-cy); a_=np.abs((np.degrees(np.arctan2(m_[:,0]-cx,m_[:,1]-cy))-ya+180)%360-180); kp=np.ones(len(r),bool); kp=~((d_>2620)&(a_<hw-.15))
            if len(f)!=len(r): i_=f[:,0]; r2,c2=divmod(i_,nx); q_=np.zeros((ny,nx),bool); q_[r,c]=kp; kp=q_[r2,c2]
            f=f[kp]; mi=mi[kp] if mi is not None else None
        o=mesh(k,v,f,grid=None if f is not None else (ny,nx),mats=[alps_material()] if k=='alps' else [ml,ms],mi=mi,uv=q[k+'_uv'].reshape(-1,2))
    if near=='vil':
        q=np.load(G+'vil.npz'); v=q['v'][::1,::1]; ny,nx=v.shape[:2]; mesh('near',v.reshape(-1,3),None,grid=(ny,nx),mats=[ground_material(vil=True)],attrs={k_:q[k_].ravel() for k_ in('rock','gravel','mead','path','wet','lane','edge','quay')}); w=v[::2,::2]; ny,nx=w.shape[:2]; i=np.arange((ny-1)*(nx-1)); r,c=divmod(i,nx-1); f=np.stack([r*nx+c,r*nx+c+1,(r+1)*nx+c+1,(r+1)*nx+c],1); f=f[(w[...,2].ravel()[f]<.12).any(1)]; p=w.reshape(-1,3).copy(); d=-p[:,2].copy(); e_=np.clip(np.minimum.reduce([p[:,0]-p[:,0].min(),p[:,0].max()-p[:,0],p[:,1].max()-p[:,1]])/55.,0,1); e_=e_*e_*(3-2*e_); d=np.where(d>0,d*e_+7.*(1-e_),d); p[:,2]=0; mesh('shore',p,f,mat=lake_material(True),attrs={'dep':d}); lm=lake_material(); x0,x1,y0,y1=w[0,0,0],w[0,-1,0],w[0,0,1],w[-1,0,1]; Z=30000.
        for a_,b_,c_,d_ in((-Z,Z,y1,Z+9000),(-Z,Z,-Z,y0),(-Z,x0,y0,y1),(x1,Z,y0,y1)): mesh('lake',np.array([(a_,c_,0),(b_,c_,0),(b_,d_,0),(a_,d_,0)],float),np.array([[0,1,2,3]]),mat=lm)
        return
    if near:
        q=np.load(G+'near.npz'); v=q['v']; ny,nx=v.shape[:2]; i=np.arange((ny-1)*(nx-1)); r,c=divmod(i,nx-1); hl=q['hole']; k=~(hl[r,c]|hl[r,c+1]|hl[r+1,c]|hl[r+1,c+1]); f0=(r*nx+c)[k]; mesh('near',v.reshape(-1,3),np.stack([f0,f0+1,f0+nx+1,f0+nx],1),mat=mg,attrs={k_:q[k_].ravel() for k_ in('rock','gravel','mead','path','wet')})
    if vil:                                                                          # ground of the lake village, coarse, seen from the bridge
        q=np.load(G+'vil.npz'); v=q['v'][::4,::4]; ny,nx=v.shape[:2]; iy,ix=np.arange(0,q['v'].shape[0],4),np.arange(0,q['v'].shape[1],4); sm=lambda A:np.mean([A[np.clip(iy+o,0,A.shape[0]-1)][:,np.clip(ix+p,0,A.shape[1]-1)] for o in(-2,0,2) for p in(-2,0,2)],0).ravel(); mesh('vilfar',v.reshape(-1,3),None,grid=(ny,nx),mats=[ground_material(vil=True)],attrs={k_:sm(q[k_]) for k_ in('rock','gravel','mead','path','wet','lane','edge','quay')})
        q=np.load(G+'apron.npz'); v=q['v']; ny,nx=v.shape[:2]; one=np.ones(ny*nx,np.float32); mesh('apron',v.reshape(-1,3),None,grid=(ny,nx),mats=[ground_material(vil=True)],attrs={k_:one*(k_=='mead') for k_ in('rock','gravel','mead','path','wet','lane','edge','quay')})
    bpy.ops.mesh.primitive_plane_add(size=1); o=bpy.context.object; o.name='lake'; o.scale=(60000,60000,1); o.location=(0,9000,0); o.data.materials.append(lake_material())
def forest(eye,a0,a1,rnear=520,rmax=9000):
    T=np.load(G+'trees.npz'); C=load_coll('trees',('spruce_near','spruce_far')); al=np.concatenate([T['near'],T['mid'],T['far']]); dx,dy=al[:,0]-eye[0],al[:,1]-eye[1]; r=np.hypot(dx,dy); a=np.degrees(np.arctan2(dx,dy))
    if a1-a0<359: k=((a>a0)&(a<a1))|(r<60); al,r=al[k],r[k]
    n=r<rnear; p=al[n]; q=al[(~n)&(r<rmax)].copy(); q[:,3]=np.minimum(q[:,3],5); instancer('trees_near',p,C['spruce_near']); instancer('trees_far',q,C['spruce_far']); print('trees',len(p),len(q))
def cam_main(kv={}):
    e=[float(kv.get('ex',CAM['eye'][0])),float(kv.get('ey',CAM['eye'][1])),RZ+float(kv.get('ez',CAM['eye'][2]-RZ))]; y,p=math.radians(float(kv.get('yaw',CAM['yaw']))),math.radians(float(kv.get('pitch',CAM['pitch'])))
    return camera(e,(e[0]+math.sin(y)*math.cos(p),e[1]+math.cos(y)*math.cos(p),e[2]+math.sin(p)),fov=float(kv.get('fov',CAM['fov']))),e
def mark_water():
    """object numbers that the darkroom and the living picture use: 7 running water, 8 lake"""
    c=bpy.data.collections.get('water')
    for o in(c.all_objects if c else []): o.pass_index=7
    for o in bpy.data.objects:
        if o.name.split('.')[0] in('lake','shore'): o.pass_index=8
def passes(path,strips=1,over=32):
    """linear picture plus depth for the darkroom; strips: large pictures are saved in overlapping parts (join.py puts them together), so nothing is lost if one fails"""
    s=bpy.context.scene; v=s.view_layers[0]; v.use_pass_mist=True; v.use_pass_z=True; v.use_pass_object_index=True; mark_water(); s.world.mist_settings.start=0; s.world.mist_settings.depth=60000; s.world.mist_settings.falloff='LINEAR'; s.render.film_transparent=True
    im=s.render.image_settings
    if hasattr(im,'media_type'): im.media_type='MULTI_LAYER_IMAGE'
    im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='32'; im.exr_codec='ZIP'
    if strips<2: s.render.filepath=path; t=time.time(); bpy.ops.render.render(write_still=True); print(f'RENDERED {path} {time.time()-t:.1f}s',flush=True); return
    r=s.render; H=r.resolution_y; r.use_border=True; r.use_crop_to_border=True; r.border_min_x,r.border_max_x=0,1
    for i in range(strips):
        f=path[:-4]+f'_s{i}.exr'
        if os.environ.get('RESUME') and os.path.exists(f): continue
        a,b=max(H*i//strips-over,0),min(H*(i+1)//strips+over,H); r.border_max_y,r.border_min_y=1-a/H,1-b/H; r.filepath=f; t=time.time(); bpy.ops.render.render(write_still=True); print(f'RENDERED {f} rows {a}-{b} {time.time()-t:.1f}s',flush=True)
        if os.environ.get('ONE'): return                                             # one part per process keeps the memory low (big.sh)
    r.use_border=False; r.use_crop_to_border=False

def daylight(az=165.,el=37.,view=80.,up=(8.,1.5),sun=4.6,warm=(1.,.925,.80),sky=1.,hdri='kloofendal_48d_partly_cloudy_puresky',tint=(.90,1.0,1.06)):
    """sun lamp plus sky light from the capture without its sun; the visible sky is the capture's bank of cumulus, turned to where the camera looks.
    az: bearing of the sun (0 = +Y, 90 = +X). view: picture bearing that shows straight ahead"""
    p=f'{A}hdris/{hdri}/{hdri}_{os.environ.get("SKYRES","8k")}.exr'; w=bpy.data.worlds.new('day'); bpy.context.scene.world=w; w.use_nodes=True; t=NT.__new__(NT); t.t=w.node_tree; t.n=w.node_tree.nodes; t.n.clear(); out=t.n.new('ShaderNodeOutputWorld')
    im=bpy.data.images.load(p,check_existing=True); d=t('TexCoord').outputs['Generated']; q=t('SeparateXYZ',{0:d}); e=t.math('ARCSINE',q.outputs[2],clamp=False); az_=t.math('ARCTAN2',q.outputs[0],q.outputs[1])     # bearing, clockwise from +Y
    def look(bearing,elev):
        # picture columns run clockwise seen from inside: u=bearing/360
        a=t.math('SUBTRACT',t.math('DIVIDE',bearing,2*math.pi),0.); v=t.math('ADD',t.math('DIVIDE',elev,math.pi),.5); im_=t('TexImage'); im_.image=im; im_.extension='EXTEND'; im_.interpolation='Cubic'; t.t.links.new(t('CombineXYZ',{0:t.math('FRACT',a),1:v}).outputs[0],im_.inputs[0]); return im_.outputs[0]
    sx=212.8                                                                                    # the capture's own sun
    li=look(t.math('ADD',az_,math.radians(sx-az)),e); mx=t.mix(1,li,(1,1,1),'MULTIPLY'); cl=t.n.new('ShaderNodeVectorMath'); cl.operation='MINIMUM'; t.t.links.new(mx,cl.inputs[0]); cl.inputs[1].default_value=(2.2,2.2,2.2)
    ev=t.math('ADD',math.radians(up[0]),t.math('MULTIPLY',t.math('MAXIMUM',e,math.radians(-3.)),up[1])); vi=look(t.math('ADD',az_,math.radians(view)),ev); vi=t.mix(1,vi,tint,'MULTIPLY'); vm=t.n.new('ShaderNodeVectorMath'); vm.operation='MINIMUM'; t.t.links.new(vi,vm.inputs[0]); vm.inputs[1].default_value=(6,6,6)
    lp=t('LightPath'); dif=lp.outputs['Is Diffuse Ray']; b1=t('Background',{0:vm.outputs[0],1:1.0}); b2=t('Background',{0:cl.outputs[0],1:sky}); mxs=t('MixShader',{0:dif,1:b1,2:b2}); t.t.links.new(mxs.outputs[0],out.inputs[0]); w.cycles.sampling_method='MANUAL'; w.cycles.sample_map_resolution=1024
    L=bpy.data.lights.new('sun','SUN'); L.energy=sun; L.color=warm; L.angle=math.radians(.6); o=bpy.data.objects.new('sun',L); bpy.context.scene.collection.objects.link(o); from mathutils import Vector
    a,b=math.radians(az),math.radians(el); o.rotation_euler=Vector((math.sin(a)*math.cos(b),math.cos(a)*math.cos(b),math.sin(b))).to_track_quat('Z','Y').to_euler(); return o

def cover(view,trees=True):
    """trees, bushes, grass, ferns, flowers and stones scattered for one camera position (mk_view.py)"""
    q=np.load(G+f'view_{view}.npz'); C=load_coll('trees',('spruce_near','spruce_far')); P=load_coll('plants',('grass','grass_far','bush','fern','herbs','flowers','tall','stones')); P['broad']=load_coll('broad',('broadleaf',))['broadleaf']
    if trees: T=q['near_trees']; instancer('trees_near',np.concatenate([T,q['ledge_trees']]),C['spruce_near']); f=q['trees'].copy(); f[:,3]=np.minimum(f[:,3],5); instancer('trees_far',f,C['spruce_far'])
    if trees and 'broad_far' in q.files: instancer('woodland',q['broad_far'],load_coll('broad',('broad_far',))['broad_far'])
    n=0
    for k,c in P.items():
        a=q[k]
        if len(a): instancer('c_'+k,a,c); n+=len(a)
    print('cover',n,'trees',len(T),len(q['trees']))

def sky_only(path):
    """the same camera with nothing but sky, for the darkroom"""
    s=bpy.context.scene; im=s.render.image_settings
    if hasattr(im,'media_type'): im.media_type='MULTI_LAYER_IMAGE'
    im.file_format='OPEN_EXR_MULTILAYER'; im.color_depth='32'; im.exr_codec='ZIP'
    for o in s.objects:
        if o.type not in('CAMERA','LIGHT'): o.hide_render=True
    for c in s.collection.children_recursive: c.hide_render=True
    s.render.film_transparent=False; s.cycles.samples=8; s.cycles.use_denoising=False; s.cycles.use_adaptive_sampling=False; s.render.filepath=path; bpy.ops.render.render(write_still=True); print('sky',path)

def houses(which='alp',hf=None):
    """collection instances of lib/houses.blend"""
    import village
    if which=='vil': q_=np.load(G+'vil.npz',allow_pickle=True); lst=[(str(t_),float(p_[1]),float(p_[2]),float(p_[3]),float(p_[4])) for t_,p_ in zip(q_['types'],q_['pads'])]
    else: lst=village.stand(getattr(village,which.upper()+'H'),hf or village.height)
    C=load_coll('houses',tuple({q[0] for q in lst})); H=bpy.data.collections.new('houses_'+which); bpy.context.scene.collection.children.link(H)
    for i,(t,x,y,z,a) in enumerate(lst): e=bpy.data.objects.new(f'{which}_{i}_{t}',None); e.instance_type='COLLECTION'; e.instance_collection=C[t]; e.location=(x,y,z); e.rotation_euler=(0,0,a); H.objects.link(e)
    print('houses',which,len(lst)); return H
def leantree(x,y,ztop,idx,scl,turn,lib='trees'):
    """one spruce close to the lens; ztop = height of its tip"""
    C=bpy.data.collections.get('spruce_near') or load_coll('trees',('spruce_near',))['spruce_near']; o=sorted(C.objects,key=lambda q:q.name)[idx]; h=max(v.co.z for v in o.data.vertices)*scl; q=bpy.data.objects.new('lens_tree',o.data); q.pass_index=9; q.location=(x,y,ztop-h); q.scale=(scl,)*3; q.rotation_euler=(0,0,turn); bpy.context.scene.collection.objects.link(q); return q

def folk(lst,eye,near=30.,ground='near'):
    """people on foot: name, x, y, turn (0 looks to -Y), height of the ground from the near mesh unless given"""
    q=np.load(G+ground+'.npz')['v']; X0,Y0=q[0,0,0],q[0,0,1]; st=.5 if ground=='vil' else .6; H=bpy.data.collections.new('folk'); bpy.context.scene.collection.children.link(H); PC={}
    for p in lst:
        n,x,y,a=p[:4]; i,j=(y-Y0)/st,(x-X0)/st; i0,j0=int(i),int(j); fi,fj=i-i0,j-j0; Z=q[...,2]; z=p[4] if len(p)>4 else (Z[i0,j0]*(1-fi)*(1-fj)+Z[i0+1,j0]*fi*(1-fj)+Z[i0,j0+1]*(1-fi)*fj+Z[i0+1,j0+1]*fi*fj); k=n+('' if np.linalg.norm(np.array([x,y,z])-np.asarray(eye))<near else 'f')
        if k not in PC: from train import thin_skin; PC[k]=load_coll('pp/'+n,(k,))[k]; thin_skin(PC[k])
        e=bpy.data.objects.new('folk_'+n,None); e.instance_type='COLLECTION'; e.instance_collection=PC[k]; e.location=(x,y,z+.01); e.rotation_euler=(0,0,math.radians(a)); H.objects.link(e)
    print('folk',len(lst)); return H

def village_life(sail=True):
    """boats at the jetty and out on the lake"""
    q=np.load(G+'moor.npz'); H=bpy.data.collections.new('boats'); bpy.context.scene.collection.children.link(H); C=load_coll('houses',('boat_a','boat_b')); S=load_coll('village',('sail_0','sail_1')); u=(q['tip']-q['root'])[:2]; u/=np.linalg.norm(u); v=np.array([-u[1],u[0]]); a=math.atan2(u[1],u[0])-math.pi/2; R=q['root'][:2]
    def put(c,x,y,z,t,tilt=0.): e=bpy.data.objects.new('boat',None); e.instance_type='COLLECTION'; e.instance_collection=c; e.location=(x,y,z); e.rotation_euler=(tilt*.3,tilt,t); H.objects.link(e)
    for n,l,s_,t in(('boat_a',8.,2.35,.10),('boat_b',15.5,2.4,-.05),('boat_a',21.5,2.3,.04),('boat_b',9.5,-2.4,3.05),('boat_a',18.5,-2.45,3.2)): p=R+u*l+v*s_; put(C[n],p[0],p[1],-.13,a+t,.02)
    p=R+u*22+v*7.6; sail and put(S['sail_1'],p[0],p[1],0,a+.35,.03)
    for n,x,y,t in() if not sail else(('sail_0',-60,2520,2.0),('sail_1',-335,2760,2.5),('sail_0',150,3060,1.7),('sail_1',-120,3500,2.2),('sail_0',-560,3900,2.4)): put(S[n],x,y,0,t,.07)
    for n,x,y,t in(('boat_a',-160,2292,2.2),('boat_b',-262,2310,.9)): put(C[n],x,y,-.13,t)

def cafe_guests():
    """people at the tables by the lake; the chairs come from b_village.py"""
    from train import thin_skin
    c={tuple(int(v) for v in r[:3]):r[3:] for r in np.load(G+'cafe.npz')['c']}; H=bpy.data.collections.new('guests'); bpy.context.scene.collection.children.link(H)
    for n,k in(('p15',(2,0,0)),('p08',(2,0,2)),('p10',(1,0,1)),('p00',(1,0,0)),('p01',(1,0,3)),('p06',(2,1,1))):
        x,y,z,ox,oy=c[k]; C=load_coll('pp/'+n,(n+'f',))[n+'f']; thin_skin(C); e=bpy.data.objects.new('guest_'+n,None); e.instance_type='COLLECTION'; e.instance_collection=C; e.location=(x-.03*ox,y-.03*oy,z+.012); e.rotation_euler=(0,0,math.atan2(-ox,oy)); H.objects.link(e)
    print('guests',len(H.objects))

def village_props():
    """gardens, washing, bicycles and cars around the houses. house number, metres along its front, metres out from the wall, turn - or plain x, y, turn"""
    import village as VV
    q=np.load(G+'vil.npz')['v']; X0,Y0=q[0,0,0],q[0,0,1]; Z=q[...,2]
    def gz(x,y): i,j=(y-Y0)/.5,(x-X0)/.5; i0,j0=int(i),int(j); fi,fj=i-i0,j-j0; return float(Z[i0,j0]*(1-fi)*(1-fj)+Z[i0+1,j0]*fi*(1-fj)+Z[i0,j0+1]*(1-fi)*fj+Z[i0+1,j0+1]*fi*fj)
    def at(h,u,o): t,x,y,a=VV.VILH[h]; w,d=VV.SIZE[t]; r=math.radians(a); lx,ly=u,-(d/2+o); return x+lx*math.cos(r)-ly*math.sin(r),y+lx*math.sin(r)+ly*math.cos(r),a
    P=[]; put=lambda n,x,y,t,s=1.,c=(1,1,1): P.append((n,x,y,t,s,c)); H_=lambda h,n,u,o,t=0.,s=1.,c=(1,1,1): (lambda p:put(n,p[0],p[1],p[2]+t,s,c))(at(h,u,o))
    grey,navy,green=(1,1,1),(.34,.42,.62),(.50,.62,.46); chairs=lambda x,y,r=1.0,t0=20:[put('plastic_monobloc_chair_01',x+r*math.sin(math.radians(t0+k*90)),y-r*math.cos(math.radians(t0+k*90)),t0+k*90+180+8*(-1)**k) for k in range(4)]
    H_(7,'planter_box_03',-1.7,.55); H_(7,'planter_box_03',1.7,.55); H_(7,'painted_wooden_bench',-3.3,.55,180); H_(7,'bike_red',3.4,.45,3); H_(7,'metal_trash_can',5.6,-1.5,90)
    put('washing_0',-213.2,2163.0,14); put('trampoline',-215.4,2168.4,0); [put('bed',-209.6+.16*k,2163.9+1.75*k,7) for k in range(3)]; put('poles',-211.6,2170.6,8); put('watering_can_metal_01',-211.3,2165.4,40); put('wooden_picnic_table',-212.0,2155.9,28); put('wooden_ladder_02',-217.6,2172.6,30); put('compost_bags',-216.9,2174.3,10,.35)
    put('tree_stump_02',-213.6,2144.6,0,.55); put('wooden_axe',-213.6,2144.6,50); put('wooden_crate_02',-215.3,2145.0,24); put('wooden_crate_01',-215.9,2144.4,70); put('covered_car',-198.7,2147.3,13); put('covered_car',-196.6,2159.6,7,1.,navy); put('utility_box_02',-202.2,2171.3,-70); put('water_manhole_cover',-203.6,2148.6,0); put('water_manhole_cover',-196.5,2184.0,0); put('wooden_barrels_01',-195.6,2154.4,60,.6)
    put('bike_teal',-206.5,2186.4,64); put('bike_black',-206.2,2187.4,58); put('bike_red',-197.6,2241.6,20); put('wooden_picnic_table',-199.0,2217.6,22); put('wooden_picnic_table',-196.4,2222.9,-14); H_(12,'round_wooden_table_01',-2.6,2.9); (lambda p:chairs(p[0],p[1],1.05))(at(12,-2.6,2.9))
    H_(0,'wine_barrel_01',-4.7,.6); H_(0,'planter_box_01',3.6,.45); H_(1,'wine_barrel_01',5.9,.6); H_(1,'outdoor_table_chair_set_01',3.6,2.3,90); H_(3,'planter_box_02',-2.4,.5); H_(3,'planter_box_02',2.4,.5); H_(3,'bike_black',-4.6,.45); H_(6,'outdoor_table_chair_set_01',0.,2.6,80); H_(6,'wine_barrel_01',4.9,.6)
    [put('bale_a',x,y,t) for x,y,t in((-252.2,2159.4,30),(-253.6,2160.8,34),(-250.8,2157.9,24),(-265.8,2140.2,60),(-267.4,2141.3,62))]; put('bale_b',-266.2,2142.2,58); put('washing_1',-270.4,2200.4,10); put('trampoline',-104.2,2270.6,0); put('wooden_picnic_table',-107.6,2275.8,40); put('washing_1',-111.5,2281.0,34); put('covered_car',-96.6,2280.0,14,1.,green); put('covered_car',-236.2,2217.6,-52); put('garden_gnome',-208.7,2175.6,20)
    cars=[p for p in P if p[0]=='covered_car']; P=[p for p in P if p[0]!='covered_car']; import traffic; [traffic.park(c_,p[1],p[2],p[3]+f_) for p,c_,f_ in zip(cars,('coupe_red','coupe_white','jeep_body','coupe_silver'),(180,0,0,0))]
    C=load_coll('props',tuple({'pr_'+p[0] for p in P})); H=bpy.data.collections.new('props'); bpy.context.scene.collection.children.link(H); n=0
    for k,x,y,t,s_,c in P:
        z=gz(x,y)
        for o in C['pr_'+k].objects:
            e=bpy.data.objects.new('prop_'+k,o.data); e.location=(x,y,z+(.23 if k=='wooden_axe' else -.012)); e.rotation_euler=(math.radians(62) if k=='wooden_axe' else 0,0,math.radians(t)); e.scale=(s_,)*3; e.color=(*c,1); e.pass_index=60+o['cloth'] if k=='washing_0' and 'cloth' in o else 0; H.objects.link(e); n+=1
            if k=='water_manhole_cover':
                from mathutils import Vector; N_=Vector((gz(x-.4,y)-gz(x+.4,y),gz(x,y-.4)-gz(x,y+.4),.8)).normalized(); e.rotation_mode='QUATERNION'; e.rotation_quaternion=Vector((0,0,1)).rotation_difference(N_); e.location=Vector((x,y,z))-N_*.060
    print('village things',len(P),n)
def light_images():
    """swap texture files for smaller copies where the originals are finer than any picture shows"""
    import json; p=ROOT+'assets/small/map.json'; M=json.load(open(p)) if os.path.exists(p) else {}; n=0
    for im in bpy.data.images:
        q=os.path.normpath(bpy.path.abspath(im.filepath)) if im.filepath else ''
        if q in M: im.filepath=M[q]; n+=1
    print('smaller textures',n,'of',len(bpy.data.images))
def plugs():
    """boulders where the scanned cliff leaves a gap to the valley behind it: x, y, z of the middle, which stone, size in metres, turns"""
    from mathutils import Vector
    C=load_coll('plants',('stones',))['stones']; O_=sorted(C.objects,key=lambda q:q.name)
    for x,y,z,k,m,rx,ry,rz in((47.75,124.1,252.2,7,2.6,.9,.1,1.9),(49.0,123.2,251.9,9,2.0,-.3,.4,2.9),(46.9,123.0,251.3,2,2.4,.5,-.2,5.0),(43.1,199.2,248.4,3,8.6,.3,.2,.7),(45.0,200.4,251.9,7,6.4,-.4,.5,2.1),(41.0,198.8,245.6,11,6.6,.1,-.3,4.0)):
        o=O_[k%len(O_)]; v=np.array([p.co for p in o.data.vertices]); s_=m/np.ptp(v,0).max(); c=(v.max(0)+v.min(0))/2*s_; q=bpy.data.objects.new('plug',o.data); q.scale=(s_,)*3; q.rotation_euler=(rx,ry,rz); q.location=Vector((x,y,z))-(q.rotation_euler.to_matrix()@Vector(c)); bpy.context.scene.collection.objects.link(q)
def mirror_wood(x,y,az0,az1,r0,r1,n,base,seed=3,names=('spruce_near',),wide=1.):
    """trees behind the photographer: never in the picture, only mirrored in glass and lacquer; bearings as seen from x,y"""
    C=bpy.data.collections.get('spruce_near') or load_coll('trees',('spruce_near',))['spruce_near']; O_=sorted(C.objects,key=lambda q:q.name); g=np.random.default_rng(seed); H=[max(v.co.z for v in o.data.vertices) for o in O_]
    for i in range(n):
        a=math.radians(az0+(az1-az0)*(i+g.random())/n); r=g.uniform(r0,r1); k=int(g.integers(len(O_))); s=g.uniform(.80,1.18)*19./H[k]; q=bpy.data.objects.new('mirror_tree',O_[k].data); q.location=(x+math.sin(a)*r,y+math.cos(a)*r,base+g.uniform(-2.5,1.)); q.scale=(s*wide,s*wide,s); q.rotation_euler=(0,0,g.uniform(0,6.28)); q.visible_camera=False; q.visible_shadow=False; q.visible_diffuse=False; bpy.context.scene.collection.objects.link(q)

def open_sky_mirror():
    """the hillside behind the camera is not mirrored: glass and lacquer show open sky above the row of trees set by mirror_wood"""
    n=0
    for o in bpy.context.scene.objects:
        if o.name.split('.')[0] in('near','mid','far','alps','apron','moor','trees_far','trees_near','woodland','ledge') or o.name.startswith(('c_','trees')): o.visible_glossy=False; n+=1
    print('NOT MIRRORED',n)
def cab_windows(refl,tint,mirror=(1.,1.,1.)):
    """darker cab, clearer mirror image: for the view from beside the line, where the windscreens show the sky and the trees behind the camera"""
    n=0
    for m in bpy.data.materials:
        if m.name.split('.')[0]!='cab_glass': continue
        for q in m.node_tree.nodes:
            if q.type=='MATH' and q.operation=='MULTIPLY' and abs(q.inputs[1].default_value-1.85*1.25)<1e-3 and not q.inputs[1].is_linked: q.inputs[1].default_value=1.85*refl; n+=1
            if q.type=='BSDF_TRANSPARENT': q.inputs['Color'].default_value=(*tint,1); n+=1
            if q.type in('BSDF_GLOSSY','BSDF_ANISOTROPIC'): q.inputs['Color'].default_value=(*mirror,1); n+=1
    print('CAB WINDOWS changed',n)
def bank(eye,yaw,pitch,fov,asp=716/1280):
    """grassy hump in front of the photographer, as in the locomotive photo: green on the left, straw on the right, flowers between; no railing here"""
    for o in list(bpy.data.objects):
        if o.name.startswith('railing'): bpy.data.objects.remove(o,do_unlink=True)
    noise=lambda t,v,s,d=4.,r=.55:t('TexNoise',{'Vector':v,'Scale':s,'Detail':d,'Roughness':r}).outputs[0]
    g=np.random.default_rng(12); E=np.array(eye,float); f=np.array([math.sin(math.radians(yaw)),math.cos(math.radians(yaw))]); r=np.array([f[1],-f[0]]); tp=np.tan(np.radians(pitch)); K=np.tan(np.radians(fov/2)); xs=lambda px:(px-640)/640*K
    def hw(u,v): c=.105*v; return -1.60+.05*np.sin(u*2.1+v)*np.cos(v*1.7)+.035*np.sin(u*6.3+2.*v)*np.cos(v*4.1-u*2.)+1.00*np.exp(-np.abs((u-c)/(.66+.10*(u>c)))**2.6)*np.exp(-((v-3.3)/1.25)**2)-.55*np.clip(v-3.9,0,9)**1.3-.35*np.clip(1.7-v,0,2)
    W=lambda u,v,h=0.:np.stack([E[0]+r[0]*u+f[0]*v,E[1]+r[1]*u+f[1]*v,E[2]+hw(u,v)+tp*v+h],-1)
    U,V_=np.meshgrid(np.linspace(-2.0,2.6,121),np.linspace(.9,5.6,111)); m,t=material('bank'); P=t('NewGeometry').outputs['Position']; c=t.mix(noise(t,P,3.,6.),(.040,.036,.018),(.120,.100,.050)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.95,'Normal':t('Bump',{'Height':noise(t,P,22.,8.,.7),'Strength':1.,'Distance':.03})})); mesh('bank',W(U,V_).reshape(-1,3),None,grid=U.shape,mat=m)
    C=load_coll('fore',('dry','green','fire','hawk')); n=7600; u,v=g.uniform(-1.6,2.2,n),g.uniform(1.2,5.0,n); w=(np.sin(u*3.1+1)*np.cos(v*2.7)+.6*np.sin(u*7.3-v*5.1)); side_=np.clip((u-.105*v)/.55,-1,1); k=g.random(n)<np.clip(.46+.20*w+.34*side_,.04,.96); a=lambda u,v,s:np.concatenate([W(u,v,-.02),np.stack([np.zeros(len(u)),s,g.uniform(0,6.283,len(u))],-1)],-1)
    def put(nm,u,v,s,cnt,c=None): q=a(u,v,s); q[:,3]=g.integers(0,cnt,len(u)); instancer('fg_'+nm,q.astype(np.float32),C[nm] if c is None else c)
    tuft=.62+.38*np.clip(np.sin(u*9.1+1.7*v)*np.cos(v*8.3-1.1*u)+.55*np.sin(u*17.3+v*11.),-1,1); tall_=g.random(n)<.10; sz=np.where(tall_,g.uniform(.46,.62,n),g.uniform(.20,.42,n)*(.62+.62*tuft)); put('dry',u[k],v[k],sz[k],6); put('green',u[~k],v[~k],sz[~k]*1.05,5)
    H_=load_coll('plants',('herbs','fern'))['herbs']; q=g.random((460,2)); uu,vv=-.62+q[:,0]*1.45,2.0+q[:,1]*2.1; keep=g.random(460)<np.where(uu<.05,.95,.42); uu,vv=uu[keep],vv[keep]; put('herbs',uu+.105*vv,vv,g.uniform(.45,.95,len(uu)),max(len(H_.objects),1),H_)
    F=np.array([(698,3.9,.34),(712,4.0,.30),(724,3.8,.27),(806,3.4,.36),(822,3.5,.33),(836,3.7,.30),(790,3.8,.28),(936,3.6,.30),(952,3.6,.34),(966,3.4,.38),(980,3.7,.31),(994,3.5,.28),(1012,3.6,.25),(1090,3.0,.34),(1102,3.1,.30),(1120,3.0,.26),(860,3.2,.30),(872,3.3,.27),(900,3.1,.31),(1034,3.2,.29),(1048,3.3,.27),(1062,3.1,.30),(660,3.3,.27),(746,3.2,.28),(1006,2.9,.27),(918,3.4,.26)]); put('fire',xs(F[:,0])*F[:,1],F[:,1],F[:,2],5)
    H=np.array([(808,2.6,.8),(736,2.7,.7),(880,2.5,.9),(700,2.9,.7),(930,2.7,.8),(765,2.5,.8),(772,3.1,.75),(850,2.9,.8),(664,2.8,.7),(905,3.0,.7),(640,2.6,.6),(690,2.4,.65),(720,2.3,.7),(752,2.35,.6),(782,2.3,.7),(820,2.25,.65),(842,2.4,.6),(868,2.3,.7),(892,2.35,.65),(955,2.5,.7),(985,2.6,.65),(1010,2.45,.6),(676,3.2,.7),(794,3.3,.7)]); put('hawk',xs(H[:,0])*H[:,1],H[:,1],H[:,2]*1.1,4)
def quiet_glass(refl=.5,still=.35,roof=None):
    """seen from inside in daylight a pane mirrors the room only faintly, and evenly"""
    for m in bpy.data.materials:
        if m.name.split('.')[0] not in('side_glass','roof_glass') or not m.node_tree: continue
        for n in m.node_tree.nodes:
            if n.type=='BUMP': n.inputs['Distance'].default_value*=still
            if n.type=='MATH' and n.operation=='MULTIPLY' and n.use_clamp:
                for i in n.inputs:
                    if not i.is_linked and 1.2<i.default_value<2.6: i.default_value*=refl if roof is None or m.name.startswith('side') else roof
