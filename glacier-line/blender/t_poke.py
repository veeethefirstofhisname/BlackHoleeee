"""does the body come through the clothes of anybody? blender -b -t 1 -P py/t_poke.py -- folder [names]"""
import sys,glob,os; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import bpy
from cast import *
a=sys.argv[sys.argv.index('--')+1:]
for q in sorted(glob.glob(a[0]+'/*.blend')):
    n=os.path.basename(q)[:-6]
    if len(a)>1 and n not in a[1:]: continue
    with bpy.data.libraries.load(q,link=False) as (A,B): B.collections=[c for c in A.collections if c==n]
    if not B.collections: print(n,'no such collection',A.collections); continue
    O=[o for o in B.collections[0].all_objects if o.type=='MESH']; b=[o for o in O if o.name.split('.')[0].endswith('_skin_f')]
    if not b: print(n,'no body',[o.name for o in O][:12]); continue
    b=b[0]; g=[o for o in O if o is not b and any(k in o.name for k in('suit','polo','shirt','sweater','pants','jacket','dress'))]
    print('OUT',n,sticks_out(b,g),[o.name for o in g] or [o.name for o in O],flush=True)
    for c in B.collections: bpy.data.collections.remove(c)
    bpy.data.orphans_purge(do_recursive=True)
sys.stdout.flush(); os._exit(0)
