"""try.py -- who kinds=tee,shirt [out=x.jpg] [shots=front,34,back,neck,shoulder] [px=520] [spp=24] [save=1] : builds only these garments with MY copy of the tailor, and draws them on a grey head, neck and hands (never the body)"""
import sys,os,time,pickle; sys.dont_write_bytecode=True; B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; W=B+'../work/tailor/'; sys.path.insert(0,B+'py')
import importlib.util
def own(n):
    sp=importlib.util.spec_from_file_location(n,W+os.environ.get('PYD','py')+'/'+n+'.py'); m=importlib.util.module_from_spec(sp); sys.modules[n]=m; sp.loader.exec_module(m); return m
gt=own('gp_tailor')
import hashlib,numpy as np; CA=W+'cache/'; os.makedirs(CA,exist_ok=True); hung=gt.cloth_sim          # the slow hanging of the cloth is remembered as long as the cut, its lengths and its pins are the same (NEWSIM=1: hang everything again)
def cloth_sim(p,P,R,pins,layers,form_o,cols,stuff,frames=45,ties=(),quality=7,off=.003,start=None):
    h=hashlib.md5(); [h.update(np.round(np.asarray(a,float),4).tobytes()) for a in (P,R,pins,*([start.X] if start is not None else []))]; f=CA+h.hexdigest()+f'_{stuff}_{len(ties)}.npy'
    if os.path.exists(f) and not os.environ.get('NEWSIM'): print('   hanging taken from the shelf',flush=True); return np.load(f)
    V=hung(p,P,R,pins,layers,form_o,cols,stuff,frames,ties,quality,off,start); np.save(f,V); return V
gt.cloth_sim=cloth_sim
import gp; from gp import *
gs=own('gp_sew'); gp.gp_tailor=gt
import gp_wear,gp_look,cv2; from mathutils import Vector,Matrix
o=dict(a.split('=',1) for a in args() if '=' in a); who=[a for a in args() if '=' not in a][0]; kinds=o.get('kinds','').split(','); t0=time.time()
s=gp.Person(who); s.D={**s.D,**gp_wear.WEAR[who]}; s.body(); print('body',round(time.time()-t0),'s',flush=True)
s.D['wear']=[q for q in s.D['wear'] if q['kind'] in kinds or not kinds[0]]; s.D['things']=[q for q in s.D.get('things',()) if q['kind'] in kinds]; s.clothes(); o.get('dump') and __import__('pickle').dump({k:dict(V=p.V,F=p.F,X=q.X,P=p.X,N=q.N,UVd=p.UVd,UV=p.UV,dom=p.dom,part=p.part,f_s=p.f_s,f_n=p.f_n,f_i=p.f_i,at=p.at,R0=p.R0,b=p.b,th=p.th,wa=p.wa,soft=(q.flat.X,q.flat.N)) for k,(p,q) in s.__dict__.get('pieces',{}).items()},open(o['dump'],'wb')); print('clothes',round(time.time()-t0),'s',flush=True)
if o.get('save'): bpy.ops.wm.save_as_mainfile(filepath=W+f'{who}.blend',compress=False,copy=True)
# the grey dummy: head and neck, forearms and hands
nm=s.names; hd=[i for i,n in enumerate(nm) if n.startswith(('neck','head','jaw','eye','tongue','levator','oris','oculi','orbicularis','risorius','temporalis','special'))]; ar=[i for i,n in enumerate(nm) if n.startswith(('lowerarm','wrist','finger','metacarpal'))]
k=(s.WB[:,hd].sum(1)>.45)|(s.WB[:,ar].sum(1)>.6); F=[f for f in s.faces if all(k[v] for v in f)]; ix=np.unique(np.concatenate(F)); re=np.full(len(s.Pc),-1); re[ix]=np.arange(len(ix)); me=bpy.data.meshes.new('dummy'); me.from_pydata(s.Pc[ix].tolist(),[],[[int(re[v]) for v in f] for f in F]); [setattr(p,'use_smooth',True) for p in me.polygons]
m=bpy.data.materials.new('grey'); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Base Color'].default_value=(.38,.30,.25,1); p.inputs['Roughness'].default_value=.6; me.materials.append(m); D=bpy.data.objects.new('dummy',me)
sc=bpy.context.scene; ks=set(s.gm)
for ob in list(sc.objects):
    if ob.type in('MESH','LIGHT','CAMERA'): ob.hide_render=ob not in ks and not ob.name.startswith('spec') and '_hat' not in ob.name
sc.collection.objects.link(D); J=lambda n:np.array((s.T[nm.index(n)]@np.r_[s.J[n],1.])[:3]); neck=J('neck02'); sh=J('upperarm01.L'); el=J('lowerarm01.L'); mid=(J('spine01')+J('spine02'))/2; low=J('upperleg01.L'); mid[0]=0; neck[0]=0
hd_=(s.eye['L']+s.eye['R'])/2+[0,.06,.045]
SH=dict(hf=(hd_,.9,0,2,.34,1.),hq=(hd_,.9,38,4,.34,1.),hs=(hd_,.9,90,3,.34,1.),hb=(hd_,.9,150,14,.34,1.),front=(mid+[0,0,-.06],1.35,0,4,.80,1.15),q=(mid+[0,0,-.06],1.35,32,6,.80,1.15),back=(mid+[0,0,-.06],1.35,180,6,.80,1.15),side=(mid+[0,0,-.06],1.35,90,4,.80,1.15),neck=(neck+[0,0,-.055],.75,18,8,.30,1.),chest=(neck+[0,0,-.19],1.0,14,2,.44,1.15),chestl=(neck+[0,0,-.19],1.0,-32,2,.44,1.15),low=(mid+[0,0,-.20],1.1,16,2,.56,1.),nfront=(neck+[0,0,-.055],.75,0,2,.30,1.),nback=(neck+[0,0,-.055],.75,165,12,.30,1.),shoulder=((sh+el)/2+[.0,0,.03],.8,28,6,.36,1.15),sback=((sh+el)/2+[.0,0,.03],.8,150,8,.36,1.15),hem=(low+[-low[0],0,.02],1.1,20,4,.60,.8),hemb=(low+[-low[0],0,.02],1.1,170,4,.60,.8),hems=(low+[-low[0]*.3,0,.04],1.0,66,4,.42,.9),cuff=(J('hand.L')+[0,0,.05] if 'hand.L' in nm else el,.7,20,4,.30,1.),foot=(J('foot.L')+[0,-.03,.02],.9,30,8,.34,1.),footb=(J('foot.L')+[0,-.01,.02],.9,150,8,.34,1.))
sc.render.engine='CYCLES'; sc.cycles.samples=int(o.get('spp',24)); sc.cycles.use_denoising=True; sc.render.threads_mode='FIXED'; sc.render.threads=int(o.get('t',2)); sc.cycles.max_bounces=4; px=int(o.get('px',520)); T=[]; cd=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',cd); sc.collection.objects.link(cam); sc.camera=cam
for n in o.get('shots','front,q,neck,shoulder').split(','):
    c,d,az,elv,wd,asp=SH[n]; a,b=math.radians(az),math.radians(elv); eye=np.array(c)+d*np.array([math.sin(a)*math.cos(b),-math.cos(a)*math.cos(b),math.sin(b)]); L=gp_look.light('day',tuple(np.array(neck)+[0,-.08,.08]))
    # the light of gp_look looks at people turned to +y: turned round here
    for l in L[1:]: l.matrix_world=Matrix.Translation(Vector(neck))@Matrix.Rotation(math.pi,4,'Z')@Matrix.Translation(-Vector(neck))@l.matrix_basis; 
    cam.matrix_world=Matrix.LocRotScale(Vector(eye),(Vector(c)-Vector(eye)).to_track_quat('-Z','Y'),None); cd.angle=2*math.atan(wd/2/d) if asp<=1 else 2*math.atan(wd*asp/2/d); sc.render.resolution_x=px; sc.render.resolution_y=int(px*asp); f=W+f'_{who}_{n}.png'; sc.render.filepath=f; bpy.ops.render.render(write_still=True); im=cv2.imread(f); os.remove(f); cv2.putText(im,f'{who} {n}',(6,16),cv2.FONT_HERSHEY_SIMPLEX,.45,(255,255,255),1,cv2.LINE_AA); T.append(im)
    for l in L[1:]: bpy.data.objects.remove(l,do_unlink=True)
hh=max(t.shape[0] for t in T); im=np.hstack([cv2.copyMakeBorder(t,0,hh-t.shape[0],0,4,cv2.BORDER_CONSTANT,value=(60,60,60)) for t in T]); cv2.imwrite(o.get('out',W+f'{who}.jpg'),im,[1,90]); print('TRIED',who,round(time.time()-t0),'s',im.shape,flush=True)
