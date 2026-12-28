"""what stands along roads and railway: the closed upper end of the line, signs of the railway, guard posts, road signs, bus stops, hiking signs, fences and the trough on the farm shelf.
Shapes: st_signs_end.py (upper end, railing of the bridge), st_signs_rail.py, st_signs_road.py, st_signs_farm.py; materials st_signs_mat.py; kit st_signs_kit.py; drawn sheet st_signs_art.py; places st_signs_place.py
SIGNS=end_,post_ ... builds only the models whose names begin like this, into the library named by SIGNS_AS (for looking)"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_lib import *
PART=tuple(filter(None,os.environ.get('SIGNS','').split(',')))
def shapes():
    """name of the model (without signs_) -> what draws it"""
    import st_signs_end as en
    S=dict(end_wall=en.wall,end_gate=en.gate,end_buffer=en.buffer,end_lamp_red=en.lamp_red,end_lamp_red_glow=en.lamp_red_glow,end_lamp=en.lamp_wall,end_lamp_glow=en.lamp_wall_glow,end_board=en.end_board,end_phone=en.phone,end_sleepers=en.sleepers,railing_end=en.rail_end)
    for m in('rail','road','farm'):
        try: S.update(__import__('st_signs_'+m).models())
        except ModuleNotFoundError as e:
            if 'st_signs_'+m not in str(e): raise
    return {k:f for k,f in S.items() if not PART or k.startswith(PART)}
def build():
    import st_signs_kit as kit,st_signs_mat as mat,time; t0=time.time(); M=mat.library(); tot=0
    for i,(n,f) in enumerate(shapes().items()):
        K=kit.MK(40+i)
        try: r=f(K)
        except Exception:
            if not os.environ.get('SIGNS_TRY'): raise                                 # while drawing: go on with the others
            import traceback; print('BROKEN',n,traceback.format_exc()[-420:],flush=True); continue
        c=model('signs_'+n)
        if K.L: kit.put(c,n,K,M,mat.STONY); q=sum(int((l[1][:,2]!=l[1][:,3]).sum())+len(l[1]) for l in K.L); tot+=q; print('  %-22s %8d triangles %6.1f s'%(n,q,time.time()-t0),flush=True)
        if callable(r): r(c)
    print('all',tot,'triangles')
def place(b):
    import st_signs_place as P; P.place(b)
if __name__=='__main__': run(os.environ.get('SIGNS_AS','signs'),build,place)
