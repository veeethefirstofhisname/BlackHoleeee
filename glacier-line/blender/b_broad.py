import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from scene import *; from mats import *
q=np.load(G+'broad.npz'); reset(); C=bpy.data.collections.new('broadleaf'); bpy.context.scene.collection.children.link(C)
def leafm():
    m,t=material('broadleaf'); a=t('Attribute',attribute_name='la').outputs['Fac']; r=t('ObjectInfo').outputs['Random']; c=t.ramp(a,[(0,(.022,.058,.010)),(.45,(.046,.102,.016)),(.8,(.085,.150,.026)),(1,(.130,.190,.040))]); hv=t('HueSaturation',{'Hue':t.math('ADD',.485,t.math('MULTIPLY',r,.03)),'Saturation':t.math('ADD',.82,t.math('MULTIPLY',r,.2)),'Value':t.math('ADD',.82,t.math('MULTIPLY',r,.42)),'Color':c}).outputs[0]; d=t('BsdfPrincipled',{'Base Color':hv,'Roughness':.42,'Specular IOR Level':.42}); t.surf(t('MixShader',{0:.38,1:d,2:t('BsdfTranslucent',{'Color':t.mix(1,hv,(1.25,1.55,.55),'MULTIPLY')})})); return m
def barkm():
    m,t=material('broadbark'); P=t('TexCoord').outputs['Object']; n=t('TexNoise',{'Vector':t('Mapping',{0:P,3:(9,9,1.6)}),'Scale':1.,'Detail':7.,'Roughness':.68}).outputs[0]; t.surf(t('BsdfPrincipled',{'Base Color':t.mix(n,(.036,.029,.022),(.165,.142,.112)),'Roughness':.9,'Normal':t('Bump',{'Height':n,'Strength':.9,'Distance':.03})})); return m
lm,bm=leafm(),barkm()
for i,n in enumerate(('lime','maple','apple','pear','young')):
    v=np.vstack([q[n+'_bv'],q[n+'_lv']]); f=np.vstack([q[n+'_bf'],q[n+'_lf']+len(q[n+'_bv'])]); mi=np.r_[np.zeros(len(q[n+'_bf']),int),np.ones(len(q[n+'_lf']),int)]; a=np.r_[np.zeros(len(q[n+'_bv'])),q[n+'_la']]; mesh(f'bl{i}_{n}',v,f,mats=[bm,lm],mi=mi,attrs={'la':a.astype(np.float32)},coll=C)
F=bpy.data.collections.new('broad_far'); bpy.context.scene.collection.children.link(F); g=np.random.default_rng(3)
for i,(n,nl,sz,sc) in enumerate((('lime',560,.62,1.75),('maple',520,.60,1.95),('pear',420,.52,2.1),('lime',420,.70,1.35),('maple',380,.72,1.5))):          # woodland seen from half a kilometre and more: leaf masses as small tilted cards
    lv=q[n+'_lv'].reshape(-1,6,3).mean(1); c0=lv[:,2].mean(); k=g.choice(len(lv),nl,replace=False); p=lv[k]; o=p-[0,0,c0-.6]; rr=np.linalg.norm(o,axis=1); nn=o/rr[:,None]+g.normal(0,.42,(nl,3)); nn/=np.linalg.norm(nn,axis=1,keepdims=True); u=np.cross(nn,g.normal(0,1,(nl,3))); u/=np.linalg.norm(u,axis=1,keepdims=True); w=np.cross(nn,u); s_=sz*g.uniform(.6,1.25,nl)[:,None]; v=np.stack([p-u*s_*.5-w*s_*.32,p+u*s_*.5-w*s_*.38,p+u*s_*.42+w*s_*.5,p-u*s_*.5+w*s_*.36],1).reshape(-1,3); f=np.arange(nl*4).reshape(-1,4); th=lv[:,2].min()+.6; tr=np.array([[x_,y_,z_] for z_ in(0,th) for x_,y_ in((-.13,-.13),(.13,-.13),(.13,.13),(-.13,.13))]); tf=np.array([[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]); a_=np.clip(.30+.55*(p[:,2]-p[:,2].min())/np.ptp(p[:,2])+g.normal(0,.14,nl),0,1); a_*=np.clip(rr/np.percentile(rr,70),.35,1)
    mesh(f'bf{i}',np.vstack([tr,v])*sc,np.vstack([tf,f+8]),mats=[bm,lm],mi=np.r_[np.zeros(4,int),np.ones(nl,int)],attrs={'la':np.r_[np.zeros(8),np.repeat(a_,4)].astype(np.float32)},coll=F,smooth=False)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/broad.blend'); print('SAVED broad')
if 'test' in args():
    for o,x in zip(sorted(F.objects,key=lambda o:o.name),(-26,-9,8,24,38)): o.location=(x,40,0)
    cycles(1300,560,16,threads=4); daylight(az=160,el=37,view=90); m,t=material('soil'); t.surf(t('BsdfPrincipled',{'Base Color':(.06,.10,.03,1),'Roughness':1.})); bpy.ops.mesh.primitive_plane_add(size=600); bpy.context.object.data.materials.append(m)
    for o,x in zip(sorted(C.objects,key=lambda o:o.name),(-13,-3.5,4.5,10.5,15)): o.location=(x,0,0)
    bpy.context.scene.view_settings.exposure=.5; camera((1,-27,3.6),(1,0,4.6),fov=62); render(OUT+'broad.jpg')
