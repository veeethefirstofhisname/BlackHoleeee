import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from scene import *
# args: threads out width samples [view=hero libs=... d= ex= ... exr=1]
a=args(); th=int(a[0]); out=a[1]; W=int(a[2]); spp=int(a[3]); kv=dict(x.split('=') for x in a[4:]); name=kv.get('view','hero'); V=VIEWS[name]
reset(); cycles(W,W*716//1280,spp,threads=th,adaptive=float(kv.get('ad',.03))); daylight(az=float(kv.get('sun',V.get('sun',152))),el=float(kv.get('el',V.get('el',37))),view=float(kv.get('sky',V.get('sky',90))),up=V.get('up',(6.,1.6))); bpy.context.scene.view_settings.exposure=float(kv.get('ev',.35))
SKY=kv.get('only')=='sky'                                                             # a second run may draw the sky alone, from the sharper capture
t0=time.time(); SKY or landscape(near=V.get('ground',True) if V.get('ground')!='near' else True,vil='vil' in kv.get('libs',V.get('libs','')).split(',') and V.get('ground')!='vil'); print('land',round(time.time()-t0,1))
e=[float(kv.get('ex',V['eye'][0])),float(kv.get('ey',V['eye'][1])),RZ+float(kv.get('ez',V['eye'][2]-RZ))]; y,p=(math.radians(float(kv.get(k,V[k]))) for k in('yaw','pitch')); c=camera(e,(e[0]+math.sin(y)*math.cos(p),e[1]+math.cos(y)*math.cos(p),e[2]+math.sin(p)),fov=float(kv.get('fov',V['fov'])),fstop=V.get('fstop'),focus=V.get('focus'))
if not SKY and ('cover' not in kv or kv['cover']!='0'): cover(kv.get('cover',name))
print('forest',round(time.time()-t0,1))
for l in ([] if SKY else kv.get('libs',V.get('libs','via,cliff,water,train')).split(',')):
    if l=='train': from train import train; train(float(kv.get('d',V['d'])),eye=e,near=V.get('near',26.),plan=V.get('plan'))
    elif l=='water': place('water'); instancer('stream_stones',np.load(G+'water.npz')['stones'],load_coll('plants',('stones',))['stones'])
    elif l in('alp','vil'): houses(l)
    elif l: place(l); l=='cliff' and plugs()
if V.get('extra') and not SKY: exec(V['extra'])
if 'moment' in kv and not SKY:                                                       # moment=s2:65 puts everybody and everything that moves in this clip where it is in picture 65
    from mathutils import Matrix,Vector; kv['clip'],fm=kv['moment'].split(':'); fm=int(fm); MOV=[]; UPD=[]; exec(open(ROOT+'py/mv_village.py').read())
    for o_,fn_,_ in MOV: o_.rotation_mode='QUATERNION'; o_.matrix_world=fn_(fm)
    [u_(fm) for u_ in UPD]; bpy.context.view_layer.update(); print('moment',fm,'of',clip,[o_.name for o_,_,h_ in MOV if h_ is not None])
bpy.context.scene.cycles_curves.shape='RIBBONS'
if kv.get('guide')=='1': c_=bpy.context.scene.cycles; c_.use_guiding=True; c_.use_surface_guiding=True; c_.use_volume_guiding=False
SKY or light_images()
if 'crop' in kv:                                                                     # x0,y0,x1,y1 as parts of the picture, from the top left
    r_=bpy.context.scene.render; x0,y0,x1,y1=(float(v) for v in kv['crop'].split(',')); r_.use_border=True; r_.use_crop_to_border=True; r_.border_min_x,r_.border_max_x,r_.border_min_y,r_.border_max_y=x0,x1,1-y1,1-y0
if 'stat' in kv:                                                                     # what fills the memory
    rss=lambda:int([l for l in open('/proc/self/status') if l.startswith('VmRSS')][0].split()[1])//1024; print('RSS',rss(),'MB'); R_=[]
    for m_ in bpy.data.meshes: R_.append((len(m_.vertices),len(m_.polygons),'mesh',m_.name,m_.users,len(m_.attributes)))
    for m_ in bpy.data.hair_curves: R_.append((len(m_.points),len(m_.curves),'hair',m_.name,m_.users,len(m_.attributes)))
    R_.sort(reverse=True); print('points in all',sum(r[0] for r in R_)//1000,'k'); [print('BIG',r) for r in R_[:45]]; bpy.context.view_layer.update(); print('RSS after update',rss(),'MB'); sys.stdout.flush(); os._exit(0)
if SKY: sky_only(OUT+out+'_sky.exr')
elif 'exr' in kv:
    passes(OUT+out+'.exr',int(kv.get('strips',1)))
    if 'nosky' not in kv: sky_only(OUT+out+'_sky.exr')
else: render(OUT+out)
