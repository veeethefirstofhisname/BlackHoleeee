"""the houses of the story: Ruedi's house with its living room, the house of the Demirs, the hotel by the lake, the bakery and the graves beside the church
st_houses_base.py numbers, _kit.py tools and materials, _stone.py all stones, _art.py all pictures, _ruedi.py _room.py _demir.py _hotel.py _small.py the models, _place.py where everything stands
quick look at a few models:   ONLY=ruedi_house,ruedi_room AS=t bl.sh -P st_houses.py   -> lib/st_houses_t.blend"""
from st_lib import *
from st_houses_base import *
def fresh():
    """pictures and stones are made anew when they are missing or older than their script"""
    import subprocess; o=lambda p:os.path.getmtime(p) if os.path.exists(p) else 0
    for f,L in(('st_houses_art.py',[B+'assets/tx/st_houses_%s.png'%n for n in('photos','dial','papers','rug')]),('st_houses_stone.py',[B+'geo/st_houses_stone_%s.npz'%n for n in('ruedi','grave','demir')])):
        if min(map(o,L))<o(H+f): print('making',f,flush=True); subprocess.run([B+'venv/bin/python',H+f],check=True,env={**os.environ,'OMP_NUM_THREADS':'1'})
def jobs():
    J={}
    for m in('ruedi','room','demir','hotel','small'):
        if os.path.exists(H+'st_houses_%s.py'%m): M=__import__('st_houses_'+m); J.update(M.JOBS)
    return J
def build():
    if not os.path.exists(B+'geo/st_houses_ground.npz'): import subprocess; subprocess.run([B+'venv/bin/python',H+'st_houses_ground.py'],check=True)
    fresh(); import st_houses_kit as Q; Q.materials(); only=os.environ.get('ONLY'); only=only.split(',') if only else None; t=0
    for n,f in jobs().items():
        if only and n not in only: continue
        Q.seed(sum(map(ord,n))); c=model(n); f(c); k=sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in c.objects); t+=k; print('MODEL %-22s %8d triangles'%(n,k),flush=True)
    print('ALL %d triangles, %d materials'%(t,len(bpy.data.materials)),flush=True)
def place(b): import st_houses_place as P; P.place(b)
run('houses'+('_'+os.environ.get('AS','t') if os.environ.get('ONLY') else ''),build,place)
