"""the station by the lake (chapters 2 and 6): platform, house with a hall to walk into, roof over the platform, goods shed, clock, the plan of the tunnel in nine sheets
st.sh station   builds, packs, places and checks it.   Parts: st_station_base.py (numbers), _stone.py (masonry), _art.py (pictures), _kit.py (tools, materials), _house.py, _ground.py, _things.py, _office.py (models), _place.py (where, solid, lamps)
ONLY=house,roof AS=t bl.sh -P st_station.py   builds only these models into lib/st_station_t.blend, to look at them"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_lib import *
def fresh(out,*src): return os.path.exists(out) and all(os.path.getmtime(out)>=os.path.getmtime(H+s) for s in src)
def prepare():
    """pictures and masonry are made by two scripts of their own, only when they are older than their script"""
    py=B+'venv/bin/python'; env=dict(os.environ,OMP_NUM_THREADS='2')
    if not fresh(B+'assets/tx/st_station_board.png','st_station_art.py'): subprocess.run([py,'-W','ignore',H+'st_station_art.py'],check=True,env=env)
    if not all(fresh(B+'geo/st_station_stone_%s.npz'%n,'st_station_stone.py','st_station_base.py') for n in('west','face','deck','edge','dock','house','posts')): subprocess.run([py,'-W','ignore',H+'st_station_stone.py'],check=True,env=env)
def build():
    prepare(); import st_station_kit as k,st_station_house as h; k.materials(); J=dict(house=(h.walls,'station_house'),roof=(h.roof,'station_roof'),shelter=(h.shelter,'station_shelter'),hall=(h.hall,'station_hall'))
    import st_station_ground as g,st_station_things as t,st_station_office as o; [J.update(x.JOBS) for x in(g,t,o)]
    only=[x for x in os.environ.get('ONLY','').split(',') if x]
    for n,(fn,mod) in J.items():
        if not only or n in only: print('MODEL',mod,flush=True); fn(model(mod))
def place(b): import st_station_place as p; p.place(b)
run('station'+('_'+os.environ.get('AS','t') if os.environ.get('ONLY') else ''),build,place)
