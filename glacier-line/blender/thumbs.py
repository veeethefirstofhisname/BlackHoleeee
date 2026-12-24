"""hands on the lap: tucking the socks under the trousers had also pulled the upper side of some thumbs under the cloth. This puts the hands back as they were posed, lays the thumb on the cloth,
and sets a cup beside the hand that reaches for it instead of inside it. blender -b -t 1 -P py/thumbs.py -- names... [from=lib/pp] [out=lib/pp_new]"""
import sys,os; os.environ['NODRAPE']='1'; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import cast; from cast import *; from even import tris
from mathutils import Vector,Quaternion
class Got(Exception): pass
KEEP={}
def catch(b,gar,*a):
    if not b.name.endswith('_skin_f'): return 0
    f=sys._getframe(1).f_locals; KEEP.clear(); B=f['rig'].pose.bones; KEEP['v']=cov(b).copy(); KEEP['bones']={n:(np.array(B[n].head),np.array(B[n].tail)) for s in 'LR' for n in(f'finger1-1.{s}',f'finger1-2.{s}',f'finger1-3.{s}',f'finger2-1.{s}',f'finger2-2.{s}',f'wrist.{s}')}; raise Got
cast.tuck=catch
def groups(o,names):
    ix={g.index for g in o.vertex_groups if g.name in names}; return np.array([sum(g.weight for g in v.groups if g.group in ix) for v in o.data.vertices],np.float32)
def above(P,trees,reach=.045):
    """how thick the cover of cloth over every point is, straight up (0: nothing lies over it)"""
    h=np.zeros(len(P))
    for i,p in enumerate(P):
        for t in trees:
            d=t.ray_cast(Vector(p),Vector((0,0,1)),reach)[3]
            if d is not None: h[i]=max(h[i],d)
    return h
def lies(P,nz,trees):
    """a thumb lies well when no cloth covers its upper side and it sinks in at most a little: (how badly it lies, points of the upper side under cloth, share of all points under cloth)"""
    h=above(P,trees); up=(h>.0004)&(nz>.1); sh=float((h>.0004).mean()); return float(up.sum())+max(sh-.22,0)*400,int(up.sum()),sh
def turn(P,J,ax,w,th):
    """turns points about an axis through J, each by its share of the angle"""
    a=(th*w)[:,None]; q=P-J; ax=ax/np.linalg.norm(ax); return J+q*np.cos(a)+np.cross(np.broadcast_to(ax,q.shape),q)*np.sin(a)+np.outer(q@ax,ax)*(1-np.cos(a))
def mend(name,src,out,V0):
    P=ROOT+src+f'/{name}.blend'; reset()
    with bpy.data.libraries.load(P,link=False) as (s,d): d.collections=[c for c in(name,name+'f') if c in s.collections]
    C=d.collections[0]; body=next(q for q in C.objects if q.name.startswith(name+'_skin_f')); G=[q for q in C.objects if q.type=='MESH' and q.name.startswith(name+'.') and not any(t in q.name for t in('high-poly','hair','brow','lash','eye','teeth','tongue','bob','bun','long0','short0','afro','ponytail','glasses','hat','cap','fedora','shoes','boots','button','hole','welt','placket'))]; print('==',name,[q.name.split('.')[-1][:26] for q in G],flush=True)
    v=cov(body); assert len(v)==len(V0['v']),f'other number of points {len(v)} {len(V0["v"])}'; mi=np.empty(len(body.data.polygons),np.int32); body.data.polygons.foreach_get('material_index',mi); under=(mi==1).sum(); T=[bvh_of([g]) for g in G]; done=0
    for s in 'LR':
        hand=groups(body,{g.name for g in body.vertex_groups if g.name.endswith('.'+s) and g.name.startswith(('finger','metacarpal','wrist'))})>.6; th=groups(body,{f'finger1-1.{s}',f'finger1-2.{s}',f'finger1-3.{s}'}); sh=np.median(v[hand]-V0['v'][hand],0); off=np.linalg.norm(v-V0['v']-sh,axis=1); far=hand&(off>2e-4); same=float(np.median(off[hand]))
        assert same<2e-5,f'{name} {s}: the hand was posed differently ({same*1000:.2f} mm)'
        if not far.any(): print('   hand',s,'untouched'); continue
        w=v.copy(); w[far]=V0['v'][far]+sh; J=V0['bones'][f'finger1-1.{s}'][0]+sh; tip=V0['bones'][f'finger1-3.{s}'][1]+sh; t=groups(body,{f'finger1-2.{s}',f'finger1-3.{s}'})>.5; ang=0; how=''
        def nz(q): body.data.vertices.foreach_set('co',q.ravel()); body.data.update(); a=np.empty(len(q)*3,np.float32); body.data.vertices.foreach_get('normal',a); return a.reshape(-1,3)[t,2]
        l0=now=lies(w[t],nz(w),T)
        if l0[0]>0:
            ix=V0['bones'][f'finger2-2.{s}'][0]+sh-J; ix/=np.linalg.norm(ix); up=np.array([0,0,1.]); W=np.clip(th,0,1); W=W*W*(3-2*W); base=w.copy(); best=None          # up from the cloth, or closer to the index finger, or half of each: whichever needs less
            for h_,ax in(('up',np.cross(tip-J,up)),('to the index finger',np.cross(tip-J,ix)),('up and to the index finger',np.cross(tip-J,up+ix))):
                for a_ in range(2,31,2):
                    q_=base.copy(); q_[W>0]=turn(base[W>0],J,ax,W[W>0],math.radians(a_)); l=lies(q_[t],nz(q_),T)
                    if best is None or l[0]*3+a_<best[0]: best=(l[0]*3+a_,h_,a_,q_,l)
                    if l[0]==0: break
            _,how,ang,w,now=best
        body.data.vertices.foreach_set('co',w.ravel()); body.data.update(); v=w; done+=1
        print('   hand',s,'points put back',int(far.sum()),'at most mm',round(float(off[far].max()*1000),1),'thumb under cloth',l0[1:],'-> turned',how,ang,'deg, now',now[1:],flush=True)
    pr=[q for q in C.objects if q.name.startswith(name+'_props')]
    for o in pr:
        ch=[i for i,m in enumerate(o.data.materials) if m and 'china' in m.name]
        if not ch: continue
        ids=np.array(sorted({x for p in o.data.polygons if p.material_index in ch or p.material_index==0 for x in p.vertices})); c=cov(o); q=c[ids]; b=np.array([*q[:,:2].mean(0),q[:,2].min()]); H=np.concatenate([v]+[cov(g) for g in G]); z=H[:,2]-b[2]; H=H[(z>-.01)&(z<.10)&(np.hypot(*(H[:,:2]-b[:2]).T)<.30)]; R_=np.interp(H[:,2]-b[2],[0,.004,.05,.082,.084],[.026,.029,.038,.041,.041]); sx=np.sign(b[0]); best=None
        for r in np.arange(0,.16,.004):
            for a in np.radians(np.arange(-180,180,10)):
                dx,dy=r*np.array([math.sin(a),-math.cos(a)]); g=float((np.hypot(H[:,0]-b[0]-dx,H[:,1]-b[1]-dy)-R_).min())
                if g>.006 and b[1]+dy>-.62: k=r+.03*(1-math.cos(a))+(.02 if dx*sx>0 else 0); best=min(best,(k,dx,dy,g)) if best else (k,dx,dy,g)
        if best: c[ids]+=[best[1],best[2],0]; o.data.vertices.foreach_set('co',c.ravel()); o.data.update(); done+=1; print('   cup moved by mm',round(best[1]*1000),round(best[2]*1000),'free of the hand by',round(best[3]*1000,1),flush=True)
        else: print('   no free place for the cup',flush=True)
    if not done: print('NOTHING',name); return
    body.data.polygons.foreach_get('material_index',mi); assert (mi==1).sum()==under and under>1500 and body.data.materials[1].name.startswith('underlayer'),'underlayer missing on '+name
    r=sticks_out(body,G); assert r[0]<=12,'the body comes through the clothes of '+name
    t=ROOT+out+f'/{name}.blend'; os.makedirs(os.path.dirname(t),exist_ok=True); bpy.data.libraries.write(t+'.new',set(d.collections),fake_user=True); os.replace(t+'.new',t); print('SAVED',name,flush=True)
if __name__=='__main__':
    kv=dict(q.split('=') for q in args() if '=' in q); log=io.StringIO()
    with contextlib.redirect_stdout(log): start()
    for name in [q for q in args() if '=' not in q]:
        t=time.time()
        try:
            try:
                with contextlib.redirect_stdout(log): make(name)
            except Got: pass
            print('posed',name,round(time.time()-t,1),'s',flush=True); mend(name,kv.get('from','lib/pp'),kv.get('out','lib/pp_new'),dict(KEEP))
        except Exception as x: traceback.print_exc(); print('FAILED',name,x,flush=True)
