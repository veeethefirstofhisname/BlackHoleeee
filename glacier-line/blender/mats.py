from scene import *
def kitmesh(name,d,mats,coll=None,sharp=38,attr='a',uv=None):
    v,q,mi,a=d['v'],d['q'],d['m'],d['a']; tri=q[:,3]==q[:,2]; cnt=np.where(tri,3,4).astype(np.int32); keep=np.ones(q.shape,bool); keep[tri,3]=False; lp=q[keep].astype(np.int32)
    me=bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.astype(np.float32).ravel()); me.loops.add(len(lp)); me.loops.foreach_set('vertex_index',lp); me.polygons.add(len(q)); st=np.r_[0,np.cumsum(cnt)[:-1]].astype(np.int32); me.polygons.foreach_set('loop_start',st); me.polygons.foreach_set('material_index',mi.astype(np.int32)); me.update(calc_edges=True)
    at=me.attributes.new(attr,'FLOAT','POINT'); at.data.foreach_set('value',a.astype(np.float32)); me.validate(); me.shade_smooth()
    if sharp: me.set_sharp_from_angle(angle=math.radians(sharp))
    for m in mats: me.materials.append(m)
    o=bpy.data.objects.new(name,me); (coll or bpy.context.scene.collection).objects.link(o); return o
def kit_from(path,k): z=np.load(path); return {q:z[f'{k}_{q}'] for q in('v','q','m','a')}
def ATT(t,n): return t('Attribute',attribute_name=n).outputs['Fac']
def POS(t): return t('NewGeometry').outputs['Position']
def OBJ(t): return t('TexCoord').outputs['Object']
def noise(t,v,s,d=4.,r=.55): return t('TexNoise',{'Vector':v,'Scale':s,'Detail':d,'Roughness':r}).outputs[0]
def stone_mat():
    m,t=material('ashlar'); P=POS(t); sid=ATT(t,'sid'); tn=ATT(t,'tone'); c=t('CombineXYZ',{0:t.math('MULTIPLY',sid,1.37),1:t.math('MULTIPLY',sid,.73),2:t.math('MULTIPLY',sid,.41)}); v=t('VectorMath',{0:P,1:c},operation='ADD').outputs[0]
    a=tex(t,'rock_boulder_dry','diff',v,.55,True); b=tex(t,'worn_rock_natural_01','diff',v,.7,True); d=tex(t,'rock_surface','diff',v,.6,True)
    pick=t.math('FRACT',t.math('MULTIPLY',sid,.61803)); c0=t.mix(t.ramp(pick,[(.35,0),(.75,1)]),a,b); c0=t.mix(t.ramp(t.math('FRACT',t.math('MULTIPLY',sid,.2763)),[(.72,0),(.9,.55)]),c0,d)
    h=t('HueSaturation',{'Saturation':.50,'Value':1.,'Color':c0}); br=t.math('MAXIMUM',.34,t.math('ADD',.84,t.math('MULTIPLY',tn,.205))); tint=t.ramp(t.math('FRACT',t.math('MULTIPLY',sid,.447)),[(0,(.84,.93,1.04)),(.30,(.93,.98,1.02)),(.55,(1.00,.99,.94)),(.72,(1.08,.98,.82)),(.86,(1.17,.95,.70)),(.94,(.80,.73,.64)),(1,(.70,.74,.79))]); c1=t.mix(1,h,tint,'MULTIPLY'); hv=t('HueSaturation',{'Value':br,'Color':c1}).outputs[0]; bl=noise(t,v,.9,6.,.62); hv=t.mix(t.math('MULTIPLY',t.ramp(bl,[(.48,0),(.72,1)]),.45),hv,(.115,.105,.090))
    # weather: dark run-off under the coping, lime streaks, moss low down
    st=noise(t,t('Mapping',{0:P,3:(1.6,1.6,.07)}),1.,6.,.6); z=t('SeparateXYZ',{0:P}).outputs[2]; topd=t.ramp(t.math('DIVIDE',t.math('SUBTRACT',RZ-.98,z),14.),[(0,1),(.12,.55),(1,.12)]); dk=t.math('MULTIPLY',t.ramp(st,[(.46,0),(.66,1)]),topd); c2=t.mix(t.math('MULTIPLY',dk,.72),hv,(.070,.064,.055))
    pa=noise(t,P,.62,8.,.68); pb=noise(t,P,3.6,7.,.70); c2=t.mix(t.math('MULTIPLY',t.ramp(pa,[(.36,.20),(.50,.62),(.62,.95)]),t.ramp(pb,[(.34,.30),(.54,.95)])),c2,(.105,.094,.082)); c2=t.mix(t.ramp(noise(t,v,5.2,7.,.72),[(.42,0),(.56,.45),(.66,.70)]),c2,(.090,.080,.070)); c2=t.mix(t.math('MULTIPLY',t.ramp(noise(t,P,1.9,6.,.66),[(.55,0),(.68,.55)]),t.ramp(pb,[(.40,1),(.60,.2)])),c2,(.36,.235,.115)); c2=t.mix(t.ramp(noise(t,P,15.,5.,.7),[(.50,0),(.62,.55)]),c2,(.070,.063,.055)); c2=t.mix(t.ramp(noise(t,P,11.,5.,.66),[(.56,0),(.66,.60)]),c2,(.60,.565,.50))
    li=noise(t,t('Mapping',{0:P,3:(2.4,2.4,.10),1:(7,3,1)}),1.,5.,.6); c2=t.mix(t.math('MULTIPLY',t.ramp(li,[(.62,0),(.74,1)]),.40),c2,(.62,.60,.55))
    ms=noise(t,P,.55,6.,.65); low=t.ramp(t.math('DIVIDE',t.math('SUBTRACT',z,RZ-66),45.),[(0,1),(1,0)]); c2=t.mix(t.math('MULTIPLY',t.math('MULTIPLY',t.ramp(ms,[(.5,0),(.68,1)]),low),.6),c2,(.055,.070,.022))
    hgt=t.mix(.5,tex(t,'rock_boulder_dry','disp',v,.55,True),tex(t,'worn_rock_natural_01','disp',v,.7,True)); b=t('Bump',{'Height':t.math('ADD',hgt,t.math('MULTIPLY',noise(t,v,7.,6.,.62),.55)),'Strength':1.,'Distance':.060}); t.surf(t('BsdfPrincipled',{'Base Color':c2,'Roughness':.88,'Specular IOR Level':.3,'Normal':b})); return m
def mortar_mat():
    m,t=material('mortar'); P=POS(t); n=noise(t,P,6.,5.); st=noise(t,t('Mapping',{0:P,3:(1.6,1.6,.07)}),1.,6.,.6); c=t.mix(t.ramp(n,[(.3,0),(.7,1)]),(.23,.215,.185),(.36,.34,.30)); c=t.mix(t.ramp(st,[(.45,0),(.7,.7)]),c,(.08,.075,.065)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.95,'Normal':t('Bump',{'Height':noise(t,P,60.,3.),'Strength':.6,'Distance':.008})})); return m
def wood_mat():
    m,t=material('sleeper'); P=POS(t); a=ATT(t,'a'); v=t('VectorMath',{0:P,1:t('CombineXYZ',{0:t.math('MULTIPLY',a,91.),1:t.math('MULTIPLY',a,37.)})},operation='ADD').outputs[0]; c=tex(t,'brown_planks_09','diff',v,.8,True); c=t('HueSaturation',{'Saturation':.75,'Value':t.math('ADD',.34,t.math('MULTIPLY',a,.34)),'Color':c}).outputs[0]
    n=noise(t,P,3.,5.); c=t.mix(t.ramp(n,[(.5,0),(.75,.7)]),c,(.045,.030,.020)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.85,'Normal':t('Bump',{'Height':tex(t,'brown_planks_09','disp',v,.8,True),'Strength':.8,'Distance':.02})})); return m
def rail_mat():
    m,t=material('rail'); P=POS(t); a=ATT(t,'a'); n=noise(t,P,14.,5.); r=t.mix(t.ramp(n,[(.35,0),(.7,1)]),(.050,.031,.021),(.108,.060,.036)); h=t.math('MULTIPLY',t.math('SUBTRACT',RZ,t('SeparateXYZ',{0:P}).outputs[2]),100.)          # centimetres below the running surface: wheels keep the head bright, rust begins below its corner
    n2=noise(t,P,38.,4.,.6); s=t.ramp(t.math('ADD',h,t.math('MULTIPLY',t.math('SUBTRACT',n2,.5),.5)),[(.42,1),(.88,0)])
    b1=t('BsdfPrincipled',{'Base Color':r,'Roughness':.85}); b2=t('BsdfPrincipled',{'Base Color':t.mix(t.ramp(n,[(.40,0),(.75,1)]),(.66,.655,.65),(.50,.475,.45)),'Metallic':1.,'Roughness':t.math('ADD',.17,t.math('MULTIPLY',n2,.16))}); t.surf(t('MixShader',{0:s,1:b1,2:b2})); return m
def plain(name,col,rough=.5,metal=0.,bump=0.,scale=20.,spec=.5,coat=0.,var=0.):
    m,t=material(name); P=OBJ(t); c=(*col,1) if len(col)==3 else col; kw={'Base Color':c,'Roughness':rough,'Metallic':metal,'Specular IOR Level':spec,'Coat Weight':coat,'Coat Roughness':.06}
    if var: n=noise(t,P,scale*.12,5.); kw['Base Color']=t.mix(t.ramp(n,[(.3,0),(.75,1)]),tuple(x*(1-var) for x in col[:3]),tuple(min(x*(1+var),1) for x in col[:3]))
    if bump: kw['Normal']=t('Bump',{'Height':noise(t,P,scale,4.),'Strength':bump,'Distance':.01})
    t.surf(t('BsdfPrincipled',kw)); return m
def rust_mat(): 
    m,t=material('rust'); P=POS(t); n=noise(t,P,9.,6.,.65); t.surf(t('BsdfPrincipled',{'Base Color':t.mix(t.ramp(n,[(.3,0),(.7,1)]),(.040,.026,.019),(.112,.060,.034)),'Roughness':.9,'Normal':t('Bump',{'Height':n,'Strength':.4,'Distance':.01})})); return m
def galv_mat():
    m,t=material('galvanised'); P=POS(t); v=t('SeparateColor',{0:t('TexVoronoi',{'Vector':P,'Scale':26.}).outputs[1]}).outputs[0]; n=noise(t,P,2.,5.); c=t.mix(.25,t.mix(t.ramp(n,[(.3,0),(.7,1)]),(.30,.31,.31),(.46,.47,.47)),v,'SOFT_LIGHT'); t.surf(t('BsdfPrincipled',{'Base Color':c,'Metallic':.55,'Roughness':.52})); return m
def coping_mat():
    m,t=material('coping'); P=POS(t); a=ATT(t,'a'); v=t('VectorMath',{0:P,1:t('CombineXYZ',{0:t.math('MULTIPLY',a,91.),1:t.math('MULTIPLY',a,37.)})},operation='ADD').outputs[0]; c=t('HueSaturation',{'Saturation':.50,'Value':t.math('ADD',.86,t.math('MULTIPLY',a,.62)),'Color':tex(t,'rock_boulder_dry','diff',v,.5,True)}).outputs[0]
    n=noise(t,P,1.1,7.,.66); c=t.mix(t.ramp(n,[(.42,.04),(.55,.30),(.70,.62)]),c,(.120,.104,.082)); c=t.mix(t.ramp(noise(t,P,9.,7.,.7),[(.53,0),(.66,.42)]),c,(.085,.076,.064)); li=noise(t,P,5.,4.); c=t.mix(t.ramp(li,[(.60,0),(.70,.6)]),c,(.30,.28,.17)); c=t.mix(t.ramp(noise(t,P,13.,5.),[(.58,0),(.64,.75)]),c,(.50,.48,.43)); c=t.mix(t.ramp(noise(t,P,31.,3.),[(.62,0),(.67,.7)]),c,(.56,.54,.49)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.9,'Normal':t('Bump',{'Height':tex(t,'rock_boulder_dry','disp',v,.5,True),'Strength':.6,'Distance':.03})})); return m
def ballast_mat(base=False):
    m,t=material('ballast'+('_bed' if base else '')); P=POS(t)
    if base: c=t.mix(1,tex(t,'ganges_river_pebbles','diff',P,1.9),(.16,.145,.125),'MULTIPLY'); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.95})); return m
    a=ATT(t,'a'); c=t.ramp(a,[(0,(.045,.042,.040)),(.18,(.092,.084,.079)),(.40,(.180,.163,.151)),(.55,(.150,.110,.080)),(.70,(.255,.232,.212)),(.86,(.36,.325,.288)),(1,(.55,.525,.495))]); n=noise(t,P,1.4,5.); c=t.mix(t.ramp(n,[(.46,0),(.72,.42)]),c,(.105,.066,.040)); lx=t.math('ABSOLUTE',t('SeparateXYZ',{0:OBJ(t)}).outputs[0]); nr=t.ramp(t.math('ABSOLUTE',t.math('SUBTRACT',lx,.532)),[(.06,1),(.62,0)]); c=t.mix(t.math('MULTIPLY',nr,t.ramp(noise(t,P,6.,5.,.62),[(.30,.25),(.66,.78)])),c,(.112,.062,.034));      # rust and brake dust beside the rails
    c=t.mix(1,c,t.ramp(noise(t,P,70.,3.),[(.3,.75),(.7,1.15)]),'MULTIPLY'); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.9})); return m
def glazed(name,col): return plain(name,col,.18,spec=.6,coat=.6)
def glow(name,col,e): m,t=material(name); t.surf(t('Emission',{'Color':(*col,1),'Strength':e})); return m
