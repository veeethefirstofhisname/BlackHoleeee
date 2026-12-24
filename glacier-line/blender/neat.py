"""all finished people once more: small points on the front of a top lie plain, and no face of the underlayer crosses the clothes anywhere (exact test).
blender -b -t 1 -P py/neat.py -- p00 p03 ... [from=lib/pp] [out=folder] [look=1: only measure] [cloth=0: leave the cloth as it is, only the underlayer]"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from jacket import *
TOPS=('sweater','suit','shirt','polo','dress','blouse','jacket','coat')
def points(o,limit=1.2):
    """places on the front, left and right, that stand out of the cloth around them by more than the limit (mm, against the cloth smoothed over 2 cm)"""
    v,n,e=cov(o),nor(o),edges(o.data); N=len(v); A=(graph(v,e)>0).astype(float).tocsr(); d=np.maximum(np.asarray(A.sum(1)).ravel(),1)[:,None]; q=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1); z=(n[:,1]<-.35)&(v[:,2]>.86)&(v[:,2]<.97)&(np.abs(v[:,0])>.05)&(np.abs(v[:,0])<.117); ed=np.median(q[z[e].all(1)]) if z[e].all(1).any() else .01; k=int(np.clip((.020/ed)**2,2,60)); w=v.copy()
    for _ in range(k): w=(A@w)/d
    h=((v-w)*n).sum(1)*1000; h[~z]=0; r=[]
    lp=np.empty(len(o.data.loops),np.int64); o.data.loops.foreach_get('edge_index',lp); op=np.zeros(N,bool); op[e[np.bincount(lp,minlength=len(e))<2].ravel()]=True
    for _ in range(3): op=op|(A@op>0)
    h[op]=0
    for s in(-1,1):
        i=int(np.argmax(np.where(v[:,0]*s>0,h,0)))
        # a point: high in the middle and low all around within 3 cm
        near=(np.linalg.norm(v-v[i],axis=1)<.034)&(np.linalg.norm(v-v[i],axis=1)>.024)&(n@n[i]>0); r.append((v[i],float(h[i]),float(h[i]-(np.median(h[near]) if near.any() else 0))))
    return r,ed,limit
def neat(name,src,out,look=False,cloth=True):
    reset(); P=ROOT+src+f'/{name}.blend'
    with bpy.data.libraries.load(P,link=False) as (s,d): d.collections=[c for c in(name,name+'f') if c in s.collections]
    C=d.collections[0]; CF=d.collections[-1]; body=next(q for q in C.objects if q.name.startswith(name+'_skin_f')); G=[q for q in C.objects if q.type=='MESH' and q.name.startswith(name+'.') and not any(t in q.name for t in('hair','brow','lash','eye','teeth','tongue','bob','bun','long0','short0','afro','ponytail','glasses','hat','cap','fedora','shoes','boots'))]; tops=[q for q in G if any(t in q.name for t in TOPS) and '_welt' not in q.name and '_button' not in q.name and '_hole' not in q.name and '_placket' not in q.name]; print('==',name,[q.name.split('.')[-1][:26] for q in G],flush=True); done=0
    for o in tops:
        r,ed,lim=points(o); print('   ',o.name.split('.')[-1][:26],'cells',round(ed*1000,1),'mm; stands out',[(p.round(3).tolist(),round(h,1),round(g,1)) for p,h,g in r])
        if look: continue
        old=tris(o); pl=[(p,h) for p,h,g in r if cloth and h>lim and g>2.5 and name not in("p07","p12","p15")]
        for p,h in pl: way(o,p,.062)
        if pl: follow(body,o,old,[[*p,.062] for p,_ in pl]); done+=len(pl)
    v=cov(body); tk=np.empty(len(v),np.float32); body.data.attributes['trunk'].data.foreach_get('value',tk); mi=np.empty(len(body.data.polygons),np.int32); body.data.polygons.foreach_get('material_index',mi); ls=np.zeros(len(v),bool); lt=np.empty(len(body.data.polygons),np.int64); body.data.polygons.foreach_get('loop_total',lt); lv=np.empty(len(body.data.loops),np.int64); body.data.loops.foreach_get('vertex_index',lv); ls[lv[np.repeat(mi==1,lt)]]=True; un=np.zeros(len(v),bool); un[lv[np.repeat(mi!=1,lt)]]=True
    if look: return
    left=clear(body,[q for q in G if '_button' not in q.name and '_hole' not in q.name],ls&~un); r=sticks_out(body,G); print('   underlayer outside the clothes',r,'crossing',left); assert r[0]<=12,'the body comes through the clothes of '+name
    assert (mi==1).sum()>1500 and body.data.materials[1].name.startswith('underlayer'),'underlayer missing on '+name
    t=ROOT+out+f'/{name}.blend'; os.makedirs(os.path.dirname(t),exist_ok=True); bpy.data.libraries.write(t+'.new',set(d.collections),fake_user=True); os.replace(t+'.new',t); print('SAVED',name,flush=True)
if __name__=='__main__':
    kv=dict(q.split('=') for q in args() if '=' in q)
    for name in [q for q in args() if '=' not in q]:
        try: neat(name,kv.get('from','lib/pp'),kv.get('out','lib/pp_new'),kv.get('look')=='1',kv.get('cloth','1')=='1')
        except Exception as x: import traceback; traceback.print_exc(); print('FAILED',name,x,flush=True)
