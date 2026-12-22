import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from limestone import *
q=np.load(G+'water.npz')
def stream_mat():
    """torrent: glassy green chutes, torn white water behind every jump, lacy foam drifting off into the pools"""
    m,t=material('stream'); at=lambda n:t('Attribute',attribute_name=n).outputs['Fac']; fl=t('Attribute',attribute_name='flow').outputs['Vector']; fo,dp=at('foam'),at('dep'); P=t('NewGeometry').outputs['Position']
    wn=t('TexNoise',{'Vector':t('Mapping',{0:fl,3:(.8,1.5,1.)}),'Scale':1.,'Detail':5.}).outputs[1]; wp=t('VectorMath',{0:fl,1:t('VectorMath',{0:t('VectorMath',{0:wn,1:(.5,.5,.5)},operation='SUBTRACT').outputs[0],1:(.95,.62,0.)},operation='MULTIPLY').outputs[0]},operation='ADD').outputs[0]
    r1=noise(t,t('Mapping',{0:wp,3:(.62,2.5,1.)}),1.,9.,.66); r2=noise(t,t('Mapping',{0:wp,3:(2.6,7.,1.)}),1.,7.,.68); r3=noise(t,P,22.,4.,.65)
    v1=t('TexVoronoi',{'Vector':t('Mapping',{0:wp,3:(1.5,3.0,1.)}),'Scale':1.},feature='DISTANCE_TO_EDGE').outputs['Distance']; v2=t('TexVoronoi',{'Vector':t('Mapping',{0:wp,3:(4.6,8.0,1.)}),'Scale':1.},feature='DISTANCE_TO_EDGE').outputs['Distance']; lace=t.math('MAXIMUM',t.ramp(v1,[(.0,1),(.16,0)]),t.math('MULTIPLY',t.ramp(v2,[(.0,1),(.20,0)]),.75))
    k=t.math('ADD',t.math('MULTIPLY',t.math('SUBTRACT',r1,.5),1.70),t.math('ADD',t.math('MULTIPLY',t.math('SUBTRACT',r2,.5),1.05),t.math('MULTIPLY',t.math('SUBTRACT',r3,.5),.45))); a=t.math('MULTIPLY',t.math('SUBTRACT',fo,.27),1.05); f=t.math('ADD',t.math('ADD',a,t.math('MULTIPLY',k,t.math('ADD',.10,t.math('MULTIPLY',t.ramp(fo,[(.0,0),(.35,1)]),.52)))),t.math('MULTIPLY',lace,t.ramp(fo,[(.06,0),(.30,.22),(.8,.16)]))); f=t.ramp(f,[(.30,0),(.50,.26),(.74,.70),(1.05,.95)])
    deep=t.ramp(dp,[(.0,0),(.95,1)]); body=t.mix(deep,(.085,.105,.085),(.026,.072,.072)); body=t.mix(t.math('MULTIPLY',t.ramp(fo,[(.15,0),(.9,1)]),.40),body,(.13,.22,.225)); bp=t('Bump',{'Height':t.math('ADD',t.math('ADD',r1,t.math('MULTIPLY',r2,.5)),t.math('MULTIPLY',r3,.10)),'Strength':.60,'Distance':.13})
    w=t('BsdfPrincipled',{'Base Color':body,'Roughness':.06,'IOR':1.333,'Normal':bp}); clear=t('BsdfTransparent',{'Color':(.80,.93,.90,1)}); gl=t('BsdfGlossy',{'Color':(1,1,1,1),'Roughness':.06,'Normal':bp}); thin=t('MixShader',{0:t('Fresnel',{'IOR':1.333,'Normal':bp}),1:clear,2:gl}); wa=t('MixShader',{0:t.ramp(dp,[(.02,.10),(.70,.93)]),1:thin,2:w})
    fm=t('BsdfPrincipled',{'Base Color':t.mix(t.ramp(t.math('ADD',t.math('MULTIPLY',r2,.6),t.math('MULTIPLY',r3,.4)),[(.34,0),(.62,1)]),(.34,.44,.46),(.80,.85,.87)),'Roughness':.55,'Subsurface Weight':.35,'Subsurface Radius':(.05,.06,.07),'Subsurface Scale':.5,'Normal':t('Bump',{'Height':t.math('ADD',t.math('MULTIPLY',r1,1.3),t.math('ADD',t.math('MULTIPLY',r2,1.2),t.math('MULTIPLY',r3,.35))),'Strength':1.,'Distance':.30})}); t.surf(t('MixShader',{0:f,1:wa,2:fm})); return m
def fall_mat():
    """white water: each streak lets some light through, many together turn opaque"""
    m,t=material('fall'); a=t('Attribute',attribute_name='al').outputs['Fac']; c=(.86,.90,.92,1); d=t('MixShader',{0:.45,1:t('BsdfDiffuse',{'Color':c}),2:t('BsdfTranslucent',{'Color':c})}); t.surf(t('MixShader',{0:a,1:t('BsdfTransparent'),2:d})); return m
def strands(name,V,rad,mat,coll):
    n,k=V.shape[:2]; c=bpy.data.hair_curves.new(name); c.add_curves([k]*n); c.points.foreach_set('position',V.astype(np.float32).ravel()); c.points.foreach_set('radius',np.broadcast_to(rad,(n,k)).astype(np.float32).ravel()); c.materials.append(mat); o=bpy.data.objects.new(name,c); coll.objects.link(o); return o
def build():
    C=bpy.data.collections.new('water'); bpy.context.scene.collection.children.link(C); mesh('stream',q['v'],q['f'],mat=stream_mat(),coll=C,attrs={'foam':q['foam'],'dep':q['dep'],'flow':np.c_[q['flow'],np.zeros(len(q['flow']))]})
    m=fall_mat()
    for n,P,r,al in(('fall',q['streak'],q['streak_r'],q['streak_a']),('mist',q['mist'],q['mist_r'][:,None],np.full(len(q['mist']),.30,np.float32))): o=strands(n,P,r,m,C); x=o.data.attributes.new('al','FLOAT','CURVE'); x.data.foreach_set('value',al.astype(np.float32))
    return C
def ss_(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
if __name__=='__main__':
    reset(); C=build(); bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/water.blend'); print('SAVED water')
