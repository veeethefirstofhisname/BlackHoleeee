import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from mats import *
reset(); C=bpy.data.collections.new('viaduct'); bpy.context.scene.collection.children.link(C)
q=np.load(G+'via.npz'); o=mesh('stones',q['v'],q['f'],mat=stone_mat(),coll=C,attrs={'sid':q['sid'].astype(np.float32),'tone':q['tone']}); o.data.set_sharp_from_angle(angle=math.radians(50)); mesh('mortar',q['cv'],q['cf'],mat=mortar_mat(),smooth=False,coll=C)
M=[wood_mat(),rail_mat(),rust_mat(),galv_mat(),coping_mat(),ballast_mat(True),glazed('porcelain',(.13,.055,.03)),plain('copper_wire',(.16,.13,.11),.45,.8)]
kitmesh('track',kit_from(G+'track.npz','w'),M,C)
kitmesh('railing_in',kit_from(G+'track.npz','ri'),M,C); kitmesh('railing_out',kit_from(G+'track.npz','ro'),M,C)
b=np.load(G+'ballast.npz'); BC=bpy.data.collections.new('_ballast'); bm=ballast_mat()
for i,k in enumerate(['via0','via1','via2','open0','open1','open2','wall0','wall1','wall2']): mesh(f'bal_{i}',b[k+'_v'],b[k+'_f'],mat=bm,coll=BC,smooth=False,attrs={'a':b[k+'_a']})
p=b['inst'].astype(np.float32); o=instancer('ballast',p,BC); bpy.context.scene.collection.objects.unlink(o); C.objects.link(o)
bpy.ops.wm.save_as_mainfile(filepath=ROOT+'lib/via'+('_light' if os.environ.get('LIGHT') else '')+'.blend')
if 'test' in args():
    cycles(1000,640,28,threads=4); world(az=150); m,t=material('g'); t.surf(t('BsdfPrincipled',{'Base Color':(.05,.07,.02,1),'Roughness':1.}))
    bpy.ops.mesh.primitive_plane_add(size=900,location=(0,0,RZ-60)); bpy.context.object.data.materials.append(m)
    camera((4,56,RZ+2.2),(-13,75,RZ-1.2),fov=48); render(OUT+'via_a.jpg')
    camera((18,20,RZ-8),(14,140,RZ-22),fov=62); render(OUT+'via_b.jpg')
