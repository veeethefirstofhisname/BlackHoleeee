"""the quay, the harbour and the streets of the village: the edge of granite above the water, kerbs, paving, and what people have put there (see MODELS.md). First: venv/bin/python st_quay_stone.py"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_lib import *
def attempt(n,fn,c):
    import traceback
    try: fn(c)
    except Exception as e: t=traceback.extract_tb(e.__traceback__); print('BAD',n,repr(e)[:160],[(q.filename.rsplit('/',1)[1],q.lineno) for q in t][-3:])
def build():
    from st_quay_mat import quay_materials,laid; import st_quay_things as TH; quay_materials(); seen=TH.models(); only=os.environ.get('ONLY')
    import re; Z=sorted({k.split('__')[0] for k in np.load(B+'geo/st_quay_stone.npz').files}); KIND_=(('wall_',('q_wall',)),('block',('q_block',)),('kerb',('q_kerb',)),('slab',('q_block','q_joint')),('rim',('q_sett','q_joint')),('gutter',('q_sett','q_joint')),('runnel',('q_sett','q_joint')),('sett',('q_sett','q_joint')),('pebble',('q_peb','q_joint')),('back',('q_joint',)),('stairs',('q_block',)),('lowwall',('q_wall',)),('doorstep',('q_block',)))
    for n in Z:
        q=next((m for k,m in KIND_ if n.startswith(k)),None)
        if q and (not only or re.match(only,n)): laid(model('quay_'+n),n,q)
    for n,fn in seen.items():
        if not only or re.match(only,n): c=model('quay_'+n); fn(c) if not os.environ.get('TRY') else attempt(n,fn,c)
def place(b): import st_quay_place; st_quay_place.place(b)
if __name__=='__main__': run('quay',build,place)
