"""the insides of the coupe, the farm jeep and the post bus, as models story/car_*. The shapes are made by st_cars_coupe.py, st_cars_jeep.py, st_cars_bus.py (outside of Blender, distance functions),
the pictures by st_cars_art.py, the materials by st_cars_mat.py; st_cars_cut.py takes the old simple insides out of the packed cars. Where every model stands in its car says core/gl_cabin.h.
st.sh cars: the whole chain. FAST=1: takes the shapes as they are in geo/. ONLY=car_coupe,car_klara: only these models (to look at them)"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_lib import *
ALL=['car_mirror','car_mirror_glass','car_klara']+['car_coupe'+x for x in('','_seat','_wheel','_needle','_needle_small','_clutch','_brake','_gas','_lever','_dials','_dials_lit','_wiper_left','_wiper_right')]+['car_jeep'+x for x in('','_seat','_wheel','_needle','_needle_small','_clutch','_brake','_gas','_lever','_transfer','_dials','_dials_lit','_things')]+['car_bus'+x for x in('','_seat','_driver','_wheel','_needle','_needle_small','_brake','_gas','_dials','_dials_lit','_lamps','_lamps_lit',*('_next_%d'%i for i in range(7)))]+['car_digit_%s_%d'%(c,i) for c in 'obg' for i in range(11)]
def shapes():
    import subprocess; env={k:v for k,v in os.environ.items() if not k.startswith('PYTHON')}; env.update(OMP_NUM_THREADS='1',NUMBA_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    for s in('st_cars_art.py','st_cars_coupe.py','st_cars_jeep.py','st_cars_bus.py'): print('shapes',s,flush=True); r=subprocess.run([B+'venv/bin/python','-W','ignore',H+s],env=env,capture_output=True,text=True); print(r.stdout[-3000:],flush=True); assert r.returncode==0,(s,r.stderr[-900:])
def build():
    if not os.environ.get('FAST'): shapes()
    import st_cars_mat as MA; only=os.environ.get('ONLY'); 
    for n in(only.split(',') if only else ALL):
        z=np.load(B+'geo/cars_%s.npz'%n); c=model(n); M=[MA.mat(str(x)) for x in z['mats']]; tri=0
        def used(mi): u=np.unique(mi); return [M[i] for i in u],np.searchsorted(u,mi)
        def layer(me,k,v): (me.attributes.get(k) or me.attributes.new(k,'FLOAT','POINT')).data.foreach_set('value',np.asarray(v,np.float32))
        if 'sv' in z:
            v,t=z['sv'],z['st']; mm,mi=used(z['sm']); me=bpy.data.meshes.new(n+'_skin'); me.vertices.add(len(v)); me.vertices.foreach_set('co',v.ravel()); me.loops.add(t.size); me.loops.foreach_set('vertex_index',t.ravel()); me.polygons.add(len(t)); me.polygons.foreach_set('loop_start',np.arange(len(t),dtype=np.int32)*3); me.polygons.foreach_set('material_index',mi.astype(np.int32)); me.update(calc_edges=True); layer(me,'a',z['sa']); layer(me,'cav',z['sc']); me.uv_layers.new(name='UVMap'); [me.materials.append(m) for m in mm]; me.shade_smooth(); me.normals_split_custom_set_from_vertices(z['sn']); c.objects.link(bpy.data.objects.new(n+'_skin',me)); tri+=len(t)
        if 'kv' in z: mm,mi=used(z['km']); o=kitmesh(n+'_kit',dict(v=z['kv'],q=z['kq'],m=mi,a=z['ka']),mm,c,sharp=36); layer(o.data,'cav',np.zeros(len(o.data.vertices))); o.data.uv_layers.new(name='UVMap'); tri+=2*len(z['kq'])
        if 'fv' in z: mm,mi=used(z['fm']); o=kitmesh(n+'_flat',dict(v=z['fv'],q=z['fq'],m=mi,a=np.zeros(len(z['fv']))),mm,c,sharp=0); layer(o.data,'cav',np.zeros(len(o.data.vertices))); u=o.data.uv_layers.new(name='UVMap'); li=np.zeros(len(o.data.loops),np.int32); o.data.loops.foreach_get('vertex_index',li); u.data.foreach_set('uv',z['fu'][li].astype(np.float32).ravel()); tri+=2*len(z['fq'])
        print('model',n,tri,'materials',len(M),flush=True)
def place(b):
    import glm
    for n in ALL: b.model(n,'thing')
    S={s for n in ALL for s,_,_ in glm.read(PK+'story/%s.glm'%n)[0]['parts']}; b.slots(dry=sorted(S),lamp=sorted(s for s in S if s.endswith('_lit') or s.startswith(('cr_print','cr_needle')))); b.J['pictures'].update({'st_cars_coupe':'instruments, radio and signs of the coupe, drawn for the game','st_cars_jeep':'instruments of the farm jeep, drawn for the game','st_cars_bus':'instruments of the post bus, drawn for the game','st_cars_show':'digits of the clocks and display of the post bus, drawn for the game','st_cars_paper':'newspaper, delivery slip and line map, drawn for the game','st_cars_grain':'grain of moulded plastic, calculated','st_cars_holes':'holes of a loudspeaker cover, calculated'})
run('cars',build,place)
