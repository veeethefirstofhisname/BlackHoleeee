"""pictures that prove a person of the game, several in one sheet:
    H/tool/bl.sh -P py/gp_look.py -- <who> out.jpg shot[:light] ... [px=400] [spp=48] [cols=4] [from=other.blend]
or look(who,out,[...]) from another script.  Shots: face 34 side other back brow (forehead and hairline) eyes mouth ear neck hand palm thumb half whole 3q behind feet chest hem.
A pose of gp.POSES can follow: whole@stride, 3q:sun@sit.  Light: day (soft daylight, the usual one), sun (evening sun), lamp (a bulb in a dark room). One only ever sees what the finished, dressed person shows."""
import sys,os; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/py')
from lib import *
from mathutils import Vector,Matrix
import cv2,time
# what is looked at, moved by (right, ahead, up), distance, azimuth (0: from ahead, 90: from the right of the person), degrees from above, width of the view, height of the picture against its width
SHOT={'face':('eyes',(0,0,-.030),.60,0,0,.225,1.25),'mug':('eyes',(0,0,-.020),.75,-14,1,.198,1.15),'34':('eyes',(0,-.02,-.030),.60,-38,2,.235,1.25),'side':('eyes',(0,-.06,-.020),.75,-90,0,.29,1.25),'other':('eyes',(0,-.05,-.030),.65,55,4,.25,1.25),'back':('eyes',(0,-.10,-.02),.80,180,8,.32,1.25),'top':('eyes',(0,-.06,.05),.80,-20,45,.30,1.),
'brow':('eyes',(0,0,.045),.45,-14,8,.15,.8),'eyes':('eyes',(0,0,0),.40,-8,2,.115,.5),'mouth':('eyes',(0,0,-.062),.36,-16,-4,.085,.8),'ear':('eyes',(-.07,-.09,-.005),.45,-80,0,.12,1.),'neck':('neck',(0,.03,.005),.60,-20,4,.24,1.),
'hand':('hand_r',(0,0,0),.42,72,6,.21,1.25),'palm':('hand_r',(0,0,0),.42,-28,4,.21,1.25),'thumb':('hand_l',(0,0,0),.40,-10,14,.19,1.25),'half':('chest',(0,0,-.02),1.5,-24,3,.80,1.25),'chest':('chest',(0,0,.04),.8,-18,5,.42,1.25),'whole':('mid',(0,0,0),3.2,-22,3,1.55,1.32),'front':('mid',(0,0,0),3.2,0,3,1.55,1.32),'3q':('mid',(0,0,0),3.2,48,3,1.55,1.32),'behind':('mid',(0,0,0),3.2,160,4,1.55,1.32),'feet':('feet',(0,.04,.12),1.1,-32,16,.52,1.),'hem':('hips',(0,0,0),.9,-30,6,.50,1.)}
def light(kind,c):
    """c: place of the eyes"""
    s=bpy.context.scene; w=bpy.data.worlds.new('w'); s.world=w; w.use_nodes=True; n=w.node_tree.nodes; bg=n['Background']; tc=n.new('ShaderNodeTexCoord'); sx=n.new('ShaderNodeSeparateXYZ'); mr=n.new('ShaderNodeMapRange'); r=n.new('ShaderNodeValToRGB'); l=w.node_tree.links.new; l(tc.outputs['Generated'],sx.inputs[0]); mr.inputs['From Min'].default_value=-1; l(sx.outputs[2],mr.inputs[0]); l(mr.outputs[0],r.inputs[0]); l(r.outputs[0],bg.inputs[0])
    sky={'day':((.20,.185,.16),(.34,.33,.30),(.92,.96,1.),(.50,.66,1.),.85),'sun':((.10,.09,.07),(.22,.18,.13),(.60,.52,.50),(.16,.26,.52),.62),'lamp':((.05,.04,.03),(.05,.04,.03),(.05,.045,.04),(.05,.045,.04),.30)}[kind]; cr=r.color_ramp; cr.elements[0].position=.0; cr.elements[0].color=(*sky[0],1); cr.elements[1].position=1.; cr.elements[1].color=(*sky[3],1)
    for p,q in((.485,1),(.515,2)): e=cr.elements.new(p); e.color=(*sky[q],1)
    bg.inputs[1].default_value=sky[4]; L=[]
    def lamp(ty,at,e,col,**k):
        d=bpy.data.lights.new('l',ty); d.energy=e; d.color=col; [setattr(d,a,b) for a,b in k.items()]; o=bpy.data.objects.new('l',d); s.collection.objects.link(o); o.location=at; o.rotation_euler=(Vector(c)-Vector(at)).to_track_quat('-Z','Y').to_euler(); L.append(o)
    P=lambda az,el,d:tuple(np.array(c)+d*np.array([math.sin(math.radians(az))*math.cos(math.radians(el)),math.cos(math.radians(az))*math.cos(math.radians(el)),math.sin(math.radians(el))]))
    if kind=='day': lamp('AREA',P(-48,42,3.2),95,(1.,.975,.94),shape='RECTANGLE',size=2.2,size_y=2.2)
    if kind=='sun': lamp('SUN',P(-58,15,5.),4.6,(1.,.66,.38),angle=.012)
    if kind=='lamp': lamp('POINT',P(-42,34,1.15),21,(1.,.70,.40),shadow_soft_size=.045); lamp('POINT',P(150,20,2.6),16,(1.,.74,.48),shadow_soft_size=.06)
    s.view_settings.view_transform='AgX'; s.view_settings.look='AgX - Base Contrast' if kind=='lamp' else 'AgX - Medium High Contrast'; s.view_settings.exposure={'day':.05,'sun':-.05,'lamp':.75}[kind]; return [w]+L
def look(who,out,shots,px=400,spp=48,cols=4,path=None,threads=3,extra=None,live=None,hide=()):
    """live: a Person of gp.py that is still being made, hide: its objects that stay out of the picture"""
    if live: return look_live(live,out,shots,px,spp,cols,threads,hide)
    t0=time.time(); reset(); s=bpy.context.scene
    with bpy.data.libraries.load(path or f'{ROOT}lib/gp/{who}.blend',link=False) as (a,b): b.collections=[c for c in a.collections if c==who]
    C=b.collections[0]; s.collection.children.link(C); rig=next(o for o in C.objects if o.type=='ARMATURE'); J=rig.data.bones; h=lambda n,t=False:np.array(J[n].tail_local if t else J[n].head_local); extra and extra(C)
    skin=next(o for o in C.objects if o.name.startswith(who+'_skin')); assert any(m and m.name.startswith('underlayer') for m in skin.data.materials),'nobody is shown without what is worn underneath'
    A=anchors(h); A['rig']=rig; sheet(out,shots,A,px,spp,cols,threads)
def pose_(rig,name): import gp; gp.posed(rig,name)
def anchors(h): return {'eyes':(h('eye.L')+h('eye.R'))/2,'neck':h('neck02'),'chest':(h('spine01')+h('spine02'))/2,'hips':h('spine05'),'feet':(h('foot.L')+h('foot.R'))/2*np.array([1,1,0]),'mid':np.array([0,0,h('eye.L')[2]*.52]),'hand_r':(h('wrist.R')+h('metacarpal2.R',True)+h('finger3-2.R'))/3,'hand_l':(h('wrist.L')+h('metacarpal2.L',True)+h('finger3-2.L'))/3}
def sheet(out,shots,A,px,spp,cols,threads,M=None):
    t0=time.time(); s=bpy.context.scene; move=lambda o:setattr(o,'matrix_world',M@o.matrix_basis) if M is not None else None
    m=bpy.data.materials.new('floor'); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(.21,.205,.195,1); p.inputs['Roughness'].default_value=.9; g=mesh('floor',[(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)],[(0,1,2,3)],mat=m); move(g)
    tiles=[]; rows={}
    for q in shots:
        q0=q; q,po=(q.split('@')+[None])[:2]; n,l=(q.split(':')+['day'])[:2]; q=q0; T,mv,d,az,el,wd,asp=SHOT[n]; c=A[T]+np.array(mv); a,b_=math.radians(az),math.radians(el); eye=c+d*np.array([math.sin(a)*math.cos(b_),math.cos(a)*math.cos(b_),math.sin(b_)]); eye[2]=max(eye[2],.05); 'rig' in A and pose_(A['rig'],po); cycles(px,int(px*asp),spp,threads=threads,adaptive=.02,clamp=4.); L=light(l,A['eyes']); cam=camera(tuple(eye),tuple(c),fov=2*math.degrees(math.atan(wd*max(1.,asp)/2/d)),clip=(.02,100)); [move(o) for o in [cam]+L[1:]]; f=out+f'.{len(tiles)}.png'
        s.render.image_settings.file_format='PNG'; s.render.filepath=f; bpy.ops.render.render(write_still=True); im=cv2.imread(f); os.remove(f); cv2.putText(im,q,(6,16),cv2.FONT_HERSHEY_SIMPLEX,.42,(255,255,255),1,cv2.LINE_AA); tiles.append(im); bpy.data.objects.remove(cam); bpy.data.worlds.remove(L[0]); [bpy.data.objects.remove(o) for o in L[1:]]
    bpy.data.objects.remove(g,do_unlink=True); R=[]
    for i in range(0,len(tiles),cols): r=tiles[i:i+cols]; hh=max(t.shape[0] for t in r); r=[cv2.copyMakeBorder(t,0,hh-t.shape[0],0,4,cv2.BORDER_CONSTANT,value=(60,60,60)) for t in r]; R.append(np.hstack(r))
    wmax=max(r.shape[1] for r in R); im=np.vstack([cv2.copyMakeBorder(r,0,4,0,wmax-r.shape[1],cv2.BORDER_CONSTANT,value=(60,60,60)) for r in R]); k=min(1.,1600/im.shape[1]); im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_AREA) if k<1 else im; cv2.imwrite(out,im,[1,93]); print('LOOK',out,im.shape,round(time.time()-t0),'s',flush=True)
def look_live(p,out,shots,px,spp,cols,threads,hide):
    J=lambda n:(p.T[p.names.index(n)]@np.r_[p.J[n],1.])[:3]; fm=(J('foot.L')+J('foot.R'))/2; M=Matrix.Rotation(math.pi,4,'Z')@Matrix.Translation((-fm[0],-fm[1]+.045,-p.low)); K=np.array(M); up={'metacarpal2.R':'finger2-1.R','metacarpal2.L':'finger2-1.L'}; h=lambda n,t=False:K[:3,:3]@J(up[n] if t else n)+K[:3,3]
    st=[(o,o.hide_render) for o in bpy.data.objects]; skin=p.full; assert skin in hide or any(m and m.name.startswith('underlayer') for m in skin.data.materials),'nobody is shown without what is worn underneath'
    for o,_ in st: o.hide_render=o in hide or o.name not in p.C.objects
    sheet(out,shots,anchors(h),px,spp,cols,threads,M.inverted()); [setattr(o,'hide_render',q) for o,q in st]
if __name__=='__main__':
    a=[q for q in args() if '=' not in q]; kv=dict(q.split('=',1) for q in args() if '=' in q); look(a[0],a[1],a[2:] or ['face','34','hand','whole'],int(kv.get('px',400)),int(kv.get('spp',48)),int(kv.get('cols',4)),kv.get('from'),int(kv.get('t',2)))
