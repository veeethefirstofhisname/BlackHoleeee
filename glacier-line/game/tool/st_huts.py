"""the lonely houses: the guard hut at the mountain lake, the chapel and the farm on the other shore, the bee house, the boat yard, the bench at the lookout
st_huts_base.py numbers and ground, _kit.py tools and materials, _stone.py stones, _art.py pictures, _fort.py _chapel.py _bee.py _farm.py _yard.py _look.py the models, _place.py where everything stands
quick look at a few models:   ONLY=hut_fort_house AS=t bl.sh -P st_huts.py   -> lib/st_huts_t.blend"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit("/",1)[0]); from st_lib import *
from st_huts_base import *
import re
def fresh():
    """measures, pictures and stones are made anew when they are missing or older than their script"""
    import subprocess; o=lambda p:os.path.getmtime(p) if os.path.exists(p) else 0
    for f,L in(('st_huts_ground.py',['geo/st_huts_ground.npz']),('st_huts_art.py',['assets/tx/st_huts_papers.png','geo/st_huts_cards.json']),('st_huts_stone.py',['geo/st_huts_stone_%s.npz'%n for n in STONED])):
        if min(o(B+q) for q in L)<(o(H+f) if 'ground' not in f else 1): print('making',f,flush=True); subprocess.run([B+'venv/bin/python','-W','ignore',H+f],check=True,env={**os.environ,'OMP_NUM_THREADS':'1'})
STONED=[n for n in('fort','chapel','bee','farm','yard','look') if '\ndef %s('%n in open(H+'st_huts_stone.py').read()]
def jobs():
    J={}
    for m in('fort','chapel','bee','farm','yard','look'):
        if os.path.exists(H+'st_huts_%s.py'%m): J.update(__import__('st_huts_'+m).JOBS)
    return J
def build():
    fresh(); import st_huts_kit as Q; Q.materials(); only=os.environ.get('ONLY'); only=only.split(',') if only else None; t=0
    for n,f in jobs().items():
        if only and not any(n.startswith(o) for o in only): continue
        Q.seed(sum(map(ord,n))); c=model(n)
        try: f(c)
        except Exception:
            if not os.environ.get('AS'): raise
            import traceback; print('FAILED',n,'\n'.join(traceback.format_exc().split('\n')[-9:])[-900:],flush=True)
        k=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in c.objects); t+=k; print('MODEL %-22s %8d triangles'%(n,k),flush=True)
    first={}; n0=len(bpy.data.materials)                                                 # the same scan used in several models keeps one material
    for m in sorted((m for m in bpy.data.materials if m.name.startswith('ph_') and m.use_nodes),key=lambda m:m.name):
        k=(re.sub(r'(_\d+)?(\.\d+)?$','',m.name),tuple(sorted(q.image.filepath for q in m.node_tree.nodes if q.type=='TEX_IMAGE' and q.image)),tuple((q.bl_idname,q.label) for q in m.node_tree.nodes),tuple(repr([getattr(i,'default_value',None) if not hasattr(getattr(i,'default_value',None),'__len__') or isinstance(i.default_value,str) else tuple(i.default_value) for i in q.inputs]) for q in m.node_tree.nodes if q.type!='TEX_IMAGE'))
        if k in first: m.user_remap(first[k]); bpy.data.materials.remove(m)
        else: first[k]=m
    print('materials of scans: %d are the same as others'%(n0-len(bpy.data.materials)))
    print('ALL %d triangles, %d materials'%(t,len(bpy.data.materials)),flush=True)
def place(b): import st_huts_place as P; P.place(b)
if __name__=='__main__': run('huts'+('_'+os.environ['AS'] if os.environ.get('AS') and bpy else ''),build,place)
