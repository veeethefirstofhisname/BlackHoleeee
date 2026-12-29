"""the box of every single model (its own axes, with its place 'at'), for shot.py: what is smaller than a pixel or hidden behind a mountain need not be read at all.   boxes.py -> b3d/game/boxes.json, only files that are new"""
import os,sys,json,numpy as np; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import glm
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/'; F=B+'boxes.json'; O=json.load(open(F)) if os.path.exists(F) else {}
L=[f[:-4] for f in sorted(os.listdir(B+'pkg')) if f.endswith('.glm')]+[d+'/'+f[:-4] for d in('story','mod') for f in sorted(os.listdir(B+'pkg/'+d)) if f.endswith('.glm')]; n=0
for k in L:
    t=os.path.getmtime(B+'pkg/'+k+'.glm')
    if k in O and O[k][0]==t: continue
    H,v,*_=glm.read(B+'pkg/'+k+'.glm'); v=v+np.array(H.get('at',[0,0,0]),float); O[k]=[t,[round(float(a),3) for a in v.min(0)],[round(float(a),3) for a in v.max(0)],H['nt']]; n+=1
    if n%50==0: json.dump(O,open(F+'.new','w')); os.replace(F+'.new',F); print(n,k,flush=True)
O={k:O[k] for k in L}; json.dump(O,open(F+'.new','w')); os.replace(F+'.new',F); print(len(O),'models,',n,'new')
