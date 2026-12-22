import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from limestone import *
reset(); C=bpy.data.collections.new('cliff'); bpy.context.scene.collection.children.link(C)
q=np.load(G+'rock.npz'); m=dict(face=limestone_mat(lush=.22),cut=limestone_mat('limestone_cut',lush=.95))
from scipy.spatial import cKDTree
W=cKDTree(np.load(G+'water.npz')['fall'][::3,::2].reshape(-1,3)) if os.path.exists(G+'water.npz') else None
def wet_at(v):
    if W is None: return np.zeros(len(v),np.float32)
    d,_=W.query(v,distance_upper_bound=4.,workers=-1); d=np.minimum(d,4.); return np.clip(1.45-d/1.55,0,1).astype(np.float32)
for k in('face','cut'): mesh('rock_'+k,q[k+'_v'],q[k+'_f'],mat=m[k],coll=C,attrs={'cr':q[k+'_cr'],'tone':q[k+'_tone'],'cav':q[k+'_cav'],'wet':wet_at(q[k+'_v'])})
# rock behind the edge of the portal, where one could look into the hollow mountain
from scipy.ndimage import gaussian_filter as _gf
_r=np.random.default_rng(61); _fb=lambda sh:sum(k*(lambda q:q/q.std())(_gf(_r.normal(0,1,sh),z)) for z,k in((16,.52),(8,.27),(4,.15),(2,.08),(1,.05)))
u_,w_=np.meshgrid(np.linspace(-9.5,-4.4,52),np.linspace(-1.6,11.5,132)); p_,t_,n_=[np.asarray(a[0],float) for a in rail([0.])[:3]]; t3=np.array([t_[0],t_[1],0.])/np.hypot(t_[0],t_[1]); n3=np.array([n_[0],n_[1],0.])/np.hypot(n_[0],n_[1]); dd_=-.55+.26*_fb(u_.shape)-.35*np.clip(-5.2-u_,0,9)*.35; PV=np.array([p_[0],p_[1],RZ])+t3*dd_[...,None]+n3*u_[...,None]+np.array([0,0,1.])*w_[...,None]
for sg in(1,): one=np.ones(u_.size,np.float32); mesh('rock_plug',PV.reshape(-1,3),None,grid=u_.shape,mat=m['face'],coll=C,attrs={'cr':one*0,'tone':one*.45,'cav':one*0,'wet':one*0})
# portal
b=np.load(G+'portal.npz'); sm=stone_mat(); o=mesh('portal_stones',b['v'],b['f'],mat=sm,coll=C,attrs={'sid':b['sid'].astype(np.float32),'tone':b['tone']}); o.data.set_sharp_from_angle(angle=math.radians(50)); mesh('portal_mortar',b['cv'],b['cf'],mat=mortar_mat(),smooth=False,coll=C)
def lining():
    m,t=material('lining'); P=POS(t); c=tex(t,'medieval_blocks_02','diff',P,.35,True); z=t('SeparateXYZ',{0:P}).outputs[2]; so=t.ramp(t.math('DIVIDE',t.math('SUBTRACT',z,RZ),5.6),[(.35,.55),(.95,.10)]); c=t.mix(1,c,so,'MULTIPLY'); p0=[float(q) for q in np.asarray(rail([0.])[0][0])[:2]]; far=t('VectorMath',{0:P,1:(p0[0],p0[1],RZ+2.)},operation='DISTANCE').outputs['Value']; c=t.mix(1,c,t.ramp(t.math('DIVIDE',far,16.),[(.10,1.),(.40,.42),(1.,.07)]),'MULTIPLY')      # soot gets thicker further in
    t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':.95,'Normal':t('Bump',{'Height':tex(t,'medieval_blocks_02','disp',P,.35,True),'Strength':.8,'Distance':.06})})); return m
kitmesh('portal_kit',kit_from(G+'portal_kit.npz','w'),[None,None,None,None,coping_mat(),None,None,None,lining()],C)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/cliff.blend'); print('SAVED cliff')
