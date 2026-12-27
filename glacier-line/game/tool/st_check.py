"""is a library of the story ready for the game?
st_check.py NAME                        every material can be told to Unreal, every layer has its place, what st_NAME.json and st_NAME.npz say fits to the models
st_check.py see NAME DIR [what ...]     pictures with the shaders of the game (Python of view.py). what: model[,model...][@x,y,z,yaw,pitch,angle]; without it every model of the library from in front and from behind"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import os,json,glob,struct,numpy as np
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; PK=B+'game/pkg/'; PL=B+'game/place/'
def head(p):
    with open(p,'rb') as b: assert b.read(4)==b'GLM1',p; return json.loads(b.read(struct.unpack('<I',b.read(4))[0]))
def mine(lib): return {f[len(PK):-4]:h for f in sorted(glob.glob(PK+'story/*.glm')) for h in [head(f)] if h['lib']==lib}
def check(n):
    import hl_gen,hl_code; lib='st_'+n; bad=[]; G,_=hl_gen.build([lib]); old={g.name[-4:] for g in hl_gen.build([l for l in __import__('hl_graph').LIBS if not l.startswith('st_')])[0]}; new=[g for g in G if g.name[-4:] not in old]
    for g in G:
        miss=[a for a in g.attr if a not in hl_code.CH]; miss and bad.append('%s asks for the layers %s, which have no place. Known: %s'%([m[1] for m in g.m],miss,' '.join(hl_code.CH)))
        try: hl_code.node(g,'SW')
        except Exception as e: bad.append('%s cannot be told to Unreal: %r'%([m[1] for m in g.m],e))
    print('materials',sum(len(g.m) for g in G),'in',len(G),'graphs,',len(new),'of them new:',[(g.m[0][1],len(g.m)) for g in new])
    H=mine(lib); f=PL+lib+'.json'; J=json.load(open(f,encoding='utf-8')) if os.path.exists(f) else {}; S={s for h in H.values() for s,_,_ in h['parts']}; f=PL+lib+'.npz'; Q=np.load(f) if os.path.exists(f) else None
    if H:
        for k in('both','dry','lamp'): [bad.append('%s.json names the slot %s under "%s", but no model has it'%(lib,s,k)) for s in J.get(k,[]) if s not in S]
        for k in(Q.files if Q is not None else ()):
            m=k.replace('__','/'); os.path.exists(PK+m+'.glm') or bad.append('%s.npz places %s, but there is no such model'%(lib,m)); M=np.asarray(Q[k],float).reshape(-1,3,4); s=np.linalg.norm(M[:,:,:3],axis=1); R=M[:,:,:3]/s[:,None]; np.abs(np.einsum('nki,nkj->nij',R,R)-np.eye(3)).max()<1e-3 or bad.append('%s stands askew: only turn, move and scale are allowed'%m)
            m.endswith('_glass') or m in J.get('models',{}) or bad.append('%s.json says nothing about %s'%(lib,m))
        for m in J.get('models',{}): os.path.exists(PK+m+'.glm') or bad.append('%s.json speaks of %s, but there is no such model'%(lib,m))
        print('models',len(H),'triangles',sum(h['nt'] for h in H.values()),'MB %.1f'%(sum(os.path.getsize(PK+m+'.glm') for m in H)/1e6)); [print('  %-34s %8d triangles  %s .. %s  %s'%(m,h['nt'],np.round(h['lo'],2).tolist(),(h.get('at') if any(h.get('at',[0])) else ''),' '.join(s for s,_,_ in h['parts'])[:120])) for m,h in H.items()]
    [print('WRONG:',b) for b in bad]; return not bad
def see(n,to,*what):
    import view; H=mine('st_'+n) if n!='-' else {}; what=what or [m for m in H if not m.endswith('_glass')]; S=view.Scene()
    for w in what:
        names,_,at=w.partition('@'); L=names.split(','); L+=[m+'_glass' for m in L if os.path.exists(PK+m+'_glass.glm') and m+'_glass' not in L]; S.items=[]; [S.add(m) for m in L]; X=[np.array(S.mesh[m][0].get('at',[0,0,0]))+S.mesh[m][k] for m in L for k in(3,4)]; lo,hi=np.min(X,0),np.max(X,0); c=(lo+hi)/2; r=np.linalg.norm(hi-lo)/2; o=os.path.join(to,L[0].split('/')[-1]); v=[float(x) for x in at.split(',')] if at else None
        for k,a in enumerate((205.,25.) if v is None else (0.,)):
            eye,yaw,pitch,fov=(v[:3],*v[3:6]) if v else (c+r*2.9*np.array([np.sin(np.radians(a))*.95,np.cos(np.radians(a))*.95,.3]),a-180.,-17.5,40.); p=o+('' if v is None else '_at')+('_b' if k else '')+'.jpg'; S.draw(p,eye,yaw,pitch,fov,960,540,size=min(r*1.1,80.) if v is None else 40.,centre=c if v is None else np.array(eye)+[0,0,-1],near=max(r*.01,.05) if v is None else .05,now=12.3); print(p,'box',np.round(lo,2).tolist(),np.round(hi,2).tolist(),flush=True)
if __name__=='__main__':
    if len(sys.argv)<2: sys.exit(__doc__)
    if sys.argv[1]=='see': see(*sys.argv[2:])
    else: sys.exit(0 if check(sys.argv[1]) else 1)
