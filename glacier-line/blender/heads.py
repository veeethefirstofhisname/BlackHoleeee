"""where the heads of the passengers are in the picture of a ride: turning point, chin and neck, the opening of each eye. alive.py turns heads and closes eyes with it.
args: view folder(in out/mo) [spp=72 only=0,3]   writes heads.npz there. Only positions are taken from the figures, no picture of them is made: the eyes come out white on black"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from scene import *; from train import *; from mathutils import Matrix,Vector
a=args(); name,tag=a[:2]; kv_=dict(x.split('=',1) for x in a[2:]); import time; V=dict(VIEWS[name]); Q=RIDES[name]; MO=OUT+f'mo/{tag}/'; W,H=1920,1074; UP=8; reset(); cycles(W,H,4,threads=1,adaptive=0.); s=bpy.context.scene; r=s.render
s.cycles.use_denoising=False; s.cycles.use_adaptive_sampling=False; s.cycles.max_bounces=0; s.world=bpy.data.worlds.new('dark') if s.world is None else s.world
s.world.use_nodes=True; t=s.world.node_tree; t.nodes.clear(); b_=t.nodes.new('ShaderNodeBackground'); b_.inputs[0].default_value=(0,0,0,1); t.links.new(b_.outputs[0],t.nodes.new('ShaderNodeOutputWorld').inputs[0])
e0,y0,p0,dc0=ridecam(name,Q['still']); c=camera(e0,(e0[0]+math.sin(math.radians(y0)),e0[1]+math.cos(math.radians(y0)),e0[2]),fov=V['fov'],fstop=V.get('fstop'),focus=V.get('focus')); y_,p_=math.radians(y0),math.radians(p0); F_=np.array([math.sin(y_)*math.cos(p_),math.cos(y_)*math.cos(p_),math.sin(p_)]); R_=np.array([math.cos(y_),-math.sin(y_),0.]); U_=np.cross(R_,F_); c.matrix_world=Matrix.Translation(Vector(e0))@Vector(F_).to_track_quat('-Z','Y').to_matrix().to_4x4()
FL_=W/2/math.tan(math.radians(V['fov']/2)); d0=V['d']-15.9-18.9*Q['k']; M=np.array(pose(d0,6.5)); print('coach middle',d0,'ride says',dc0)
def px(P): q=np.asarray(P)-np.asarray(e0); z=q@F_; return np.stack([W/2+FL_*(q@R_)/z,H/2-FL_*(q@U_)/z,z],-1)
mats=[]
for nm,col in(('white',(1,0,0,1)),('lash',(0,1,0,1)),('black',(0,0,0,1))): m,t=material('q_'+nm); t.surf(t('Emission',{'Color':col,'Strength':1.})); mats.append(m)
def group(o,*n):
    """weight of every point in these groups together"""
    g={v.name:v.index for v in o.vertex_groups}; ids={g[k] for k in n if k in g}; w=np.zeros(len(o.data.vertices),np.float32)
    for v in o.data.vertices:
        for q in v.groups:
            if q.group in ids: w[v.index]+=q.weight
    return w
def pts(o): v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',v); return v.reshape(-1,3).astype(np.float64)
rows=[]; masks=[]; mats_=[]
who_=[l.split() for l in open(MO+'who.txt')]; num={k:int(i) for i,k in who_}
for k,(who,p,rz) in enumerate(V['plan'][Q['k']]):
    w=M@np.array([*p,1.]); d=np.linalg.norm(w[:3]-np.asarray(e0)); u=px((w[:3]+[0,0,.25])[None])[0]
    if d>8.6 or u[2]<.4 or not(-200<u[0]<W+200): continue
    col=person(who,True); X=M@np.array(Matrix.Translation(Vector(p))@Matrix.Rotation(rz,4,'Z')); tr=lambda P:np.asarray(P)@X[:3,:3].T+X[:3,3]
    skin=[o for o in col.all_objects if o.type=='MESH' and '_skin' in o.name][0]; eyes=[o for o in col.all_objects if o.type=='MESH' and 'high-poly' in o.name]; lash=[o for o in col.all_objects if o.type=='MESH' and 'eyelash' in o.name]
    P=pts(skin); hd=group(skin,'head'); jw=group(skin,'jaw'); n1=group(skin,'neck01'); n3=group(skin,'neck03','neck02'); fa=sum(group(skin,g) for g in('head','jaw','orbicularis03.L','orbicularis04.L','orbicularis03.R','orbicularis04.R','levator05.L','levator05.R','levator06.L','levator06.R','oculi01.L','oculi01.R'))
    j=jw>.55; chin=P[j][np.argmin(P[j][:,2]+.35*P[j][:,1])]; h_=P[fa>.85]; lo,hi=h_.min(0),h_.max(0); base=P[n1>.3].mean(0); E=pts(eyes[0]) if eyes else None; ec=[E[group(eyes[0],'eye.'+q)>.5].mean(0) for q in 'LR'] if eyes else [P[hd>.9].mean(0)]*2; top=hi[2]
    f_=(ec[0]+ec[1])/2-(lo+hi)/2; f_[2]=0; f_/=np.linalg.norm(f_); q=h_@f_; pv=(lo+hi)/2+f_*((q.min()+.45*(q.max()-q.min()))-(lo+hi)@f_/2); pv[2]=chin[2]+.035                  # the head turns about the point where the skull sits on the spine: a little behind its middle, just above the chin
    lm=np.stack([pv,base,chin,ec[0],ec[1],[pv[0],pv[1],top],pv+f_*.1]); L3=tr(lm); L2=px(L3); rows.append(dict(who=who,id=num.get(who,-1),lm=L3,px=L2)); print(who,num.get(who),'dist',round(d,2),'local pivot',lm[0].round(3),'base',lm[1].round(3),'chin',lm[2].round(3),'eyes',lm[3].round(3),lm[4].round(3),'top',round(top,3),'| in the picture: pivot',L2[0].round(1),'chin',L2[2].round(1),'eyes',L2[3].round(1),L2[4].round(1),flush=True)
    I_=bpy.data.objects.new('one',None); I_.instance_type='COLLECTION'; I_.instance_collection=col; s.collection.objects.link(I_); I_.matrix_world=Matrix(X); A_=np.concatenate([px(tr(pts(o)))for o in col.all_objects if o.type=='MESH']); A_=A_[A_[:,2]>.3]; q=[max(int(A_[:,0].min())-16,0),max(int(A_[:,1].min())-16,0),min(int(A_[:,0].max())+17,W),min(int(A_[:,1].max())+17,H)]; mats_.append(None)
    if q[2]>q[0]+4 and q[3]>q[1]+4 and (kv_.get('only') is None or f'{len(rows)-1}' in kv_['only'].split(',')):                                             # the outline of this person alone, down to single hairs, with the same lens: how much of every pixel is person
        T0=time.time(); c.data.dof.use_dof=bool(V.get('fstop')); s.cycles.samples=int(kv_.get('spp',72)); s.cycles.use_adaptive_sampling=True; s.cycles.adaptive_threshold=.02; r.film_transparent=True; r.resolution_x,r.resolution_y=W,H; r.use_border=True; r.use_crop_to_border=True; e_=1e-7; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=q[0]/W+e_,q[2]/W+e_,1-q[3]/H+e_,1-q[1]/H+e_; r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'; r.filepath=MO+'tmp_out.exr'; bpy.ops.render.render(write_still=True)
        im=bpy.data.images.load(MO+'tmp_out.exr'); v=np.empty(im.size[0]*im.size[1]*im.channels,np.float32); im.pixels.foreach_get(v); v=v.reshape(im.size[1],im.size[0],im.channels)[::-1,:,3]; assert v.shape==(q[3]-q[1],q[2]-q[0]),(v.shape,q); mats_[-1]=(q,(np.clip(v,0,1)*65535+.5).astype(np.uint16)); bpy.data.images.remove(im); print('   outline',q,round(time.time()-T0,1),'s',flush=True)
    bpy.data.objects.remove(I_); c.data.dof.use_dof=False; s.cycles.samples=4; s.cycles.use_adaptive_sampling=False
    box=np.array([L2[3:5,0].min(),L2[3:5,1].min(),L2[3:5,0].max(),L2[3:5,1].max()]); g=.030*FL_/L2[3,2]+3; x0,y0_,x1,y1=max(int(box[0]-g),0),max(int(box[1]-g),0),min(int(box[2]+g)+1,W),min(int(box[3]+g)+1,H); rows[-1]['box']=(x0,y0_,x1,y1); masks.append(None)
    if not eyes or x1<=x0+2 or y1<=y0_+2: continue
    ob=[]
    for o,m in[(skin,mats[2])]+[(q,mats[0]) for q in eyes]+[(q,mats[1]) for q in lash]:
        q=o.copy(); q.data=o.data.copy(); q.data.materials.clear(); q.data.materials.append(m); q.data.polygons.foreach_set('material_index',np.zeros(len(q.data.polygons),np.int32)); q.parent=None; q.matrix_world=Matrix(X); s.collection.objects.link(q); ob.append(q)
    r.resolution_x,r.resolution_y=W*UP,H*UP; r.resolution_percentage=100; r.use_border=True; r.use_crop_to_border=True; e_=1e-7; r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=x0/W+e_,x1/W+e_,1-y1/H+e_,1-y0_/H+e_; r.film_transparent=False; r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'; r.filepath=MO+'tmp_eye.exr'; bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(MO+'tmp_eye.exr'); q=np.empty(im.size[0]*im.size[1]*im.channels,np.float32); im.pixels.foreach_get(q); masks[-1]=q.reshape(im.size[1],im.size[0],im.channels)[::-1,:,:2].astype(np.float16).copy(); bpy.data.images.remove(im); print('   eyes: part',(x0,y0_,x1,y1),'picture',masks[-1].shape,'white',int((masks[-1][...,0]>.5).sum()/UP**2),'pixels',flush=True)
    for q in ob: bpy.data.objects.remove(q)
np.savez_compressed(MO+'heads.npz',who=np.array([q['who'] for q in rows]),id=np.array([q['id'] for q in rows]),lm=np.stack([q['lm'] for q in rows]),px=np.stack([q['px'] for q in rows]),box=np.array([q['box'] for q in rows]),up=UP,cam=np.stack([np.asarray(e0),F_,R_,U_]),FL=FL_,**{f'eye{i}':m for i,m in enumerate(masks) if m is not None},**{f'out{i}':m[1] for i,m in enumerate(mats_) if m is not None},**{f'outbox{i}':np.array(m[0]) for i,m in enumerate(mats_) if m is not None}); [os.remove(MO+q) for q in('tmp_eye.exr','tmp_out.exr') if os.path.exists(MO+q)]; print('HEADS',len(rows)); sys.stdout.flush(); os._exit(0)
