"""the boats of the lake, as one sees them when one sits in them: two hulls plank by plank, the outboard motor with its screw, oars, everything that lies in a boat, the water in the bilge.
Shapes: st_boat_hull.py, st_boat_motor.py, st_boat_things.py; what they are made of: st_boat_mat.py; the water inside: st_boat_bilge.py (made in the step `place`, without Blender).
The hulls are not story models: `place` moves them to pkg/boat_a.glm and pkg/boat_b.glm, bow to -y, where they always were. BOAT=boat_b,... builds only these"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_lib import *
PART=tuple(filter(None,os.environ.get('BOAT','').split(','))); HULLS=('boat_a','boat_a_green','boat_b','sail_0','sail_1')
def shapes():
    import st_boat_hull as h; S=dict(boat_b=h.boat_b,boat_a=h.boat_a,boat_a_green=lambda:h.boat_a(True))
    try: import st_boat_motor as o; S.update(o.MODELS)
    except ImportError as e: print('no motor',e)
    try: import st_boat_things as t; S.update(t.MODELS)
    except ImportError as e: print('no things',e)
    try: import st_boat_sail as y; S.update(y.MODELS)
    except ImportError as e: print('no sails',e)
    return {k:f for k,f in S.items() if not PART or k in PART}
def build():
    import st_boat_hull as h,st_things_kit as kit,st_boat_mat as mat,time; t0=time.time(); wrong=[]; M=mat.library(); turn=kit.rot((0,0,1),180)
    for n,f in shapes().items():
        try: K=f(); bad=h.orient(K)
        except Exception: import traceback; traceback.print_exc(); wrong.append(n); continue
        if n in HULLS: J=kit.MK(1); J.copy(K,turn); K=J
        tri=sum(int((l[1][:,2]!=l[1][:,3]).sum())+len(l[1]) for l in K.L); kit.put(model(n),n,K,M); print('  %-18s %8d triangles, turned %d, %6.1f s'%(n,tri,bad,time.time()-t0),flush=True)
    assert not wrong,wrong
def place(b):
    import glm,json,struct
    for n in HULLS:                                                                        # the hulls go to where the film had them
        f=PK_+'story/%s.glm'%n
        if not os.path.exists(f): continue
        d=open(f,'rb').read(); k,=struct.unpack('<I',d[4:8]); J=json.loads(d[8:8+k]); J['name']=n; q=json.dumps(J,separators=(',',':')).encode(); open(PK_+n+'.glm','wb').write(d[:4]+struct.pack('<I',len(q))+q+d[8+k:]); os.remove(f); print(n,J['nt'],'triangles',np.round(J['lo'],3).tolist())
    for f in sorted(glob_('story/boat_*.glm')):
        n=f.split('/')[-1][:-4]; h=json.loads(open(f,'rb').read(1<<20)[8:8+struct.unpack('<I',open(f,'rb').read(8)[4:8])[0]])
        if h['lib']=='st_boat' and not n.endswith('_glass'): b.model(n,'thing')
    try: import st_boat_bilge as w; w.write(b)
    except ImportError: print('no bilge yet')
PK_='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/pkg/'
def glob_(p): import glob; return glob.glob(PK_+p)
run('boat',build,place)
