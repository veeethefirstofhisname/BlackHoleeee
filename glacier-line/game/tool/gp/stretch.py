"""stretch.py WHO [pose:sec ...] : which edges of the raw figure (and after the first steps of figure.py) grow far too long in motion; per slot and part"""
import sys,os,json,subprocess; sys.dont_write_bytecode=True; H='/home/user/BlackHoleeee/glacier-line/game'; B='/tmp/claude-0/s/952884577171/scratchpad/b3d'; os.environ.setdefault('NUMBA_CACHE_DIR',B+'/out/numba'); sys.path.insert(0,H+'/tool')
import numpy as np
W='/tmp/claude-0/s/952884577171/scratchpad/work/tailor'
who=sys.argv[1]; poses=sys.argv[2:] or ['drive:5','sit:5']; src=B+'/out/raw21/'+who
code=open(H+'/tool/figure.py').read().split('# ------------------------------------------------------------------ eyes: both show')[0]
sys.argv=['figure.py',who,src,f'out={W}/simp_out',f'pkg={W}/simp_out',f'proof={W}/simp_out']; g={'__name__':'x','__file__':H+'/tool/figure.py'}; exec(compile(code,'figure','exec'),g)
T,P,rg=[g[k] for k in('T','P','rg')]; D=np.load(src+'/raw.npz'); J=json.load(open(src+'/raw.json'))
def moving(n,sec):
    r=subprocess.run([B+'/out/fg_pose',H+'/data/people.json',who,n,str(sec)],env=dict(os.environ,GL_DATA=H+'/data/'),capture_output=True,text=True); assert r.returncode==0,(n,r.stderr[-300:]); X={}
    for l in r.stdout.split('\n'):
        q=l.split()
        if len(q)==8: a=list(map(float,q[1:])); X[q[0]]=(np.array(a[:3]),rg.matrix([a[4],a[5],a[6],a[3]]))
    return X
for p in poses:
    n,s=(p.split(':')+['5'])[:2]; X=moving(n,float(s))
    for k in T:
        if k in('hair','eyes','lashes','brows','mouth'): continue
        M=T[k]; v,_=rg.bend(M['v'],M['n'],M['I'],M['Q'],P,X); f=M['f']; e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); a=np.linalg.norm(M['v'][e[:,0]]-M['v'][e[:,1]],axis=1); b=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1); q=(b>.05)&(b>3*a)
        if not q.any(): continue
        i=np.unique(e[q]); part=D[k+'|part'][M['at']][i] if 'at' in M and len(D[k+'|part']) else np.zeros(len(i)); c=M['v'][i]; print(p,k,'edges',int(q.sum()),'longest %.2f m'%b.max(),'parts',{J['parts'].get(str(int(x)),x):int((part==x).sum()) for x in np.unique(part)},'at rest',c.min(0).round(2),c.max(0).round(2))
        w=np.zeros((len(i),len(rg.NAMES))); [np.add.at(w,(np.arange(len(i)),M['I'][i,z]),M['Q'][i,z]) for z in range(M['I'].shape[1])]; m=w.sum(0); print('      bones',{rg.NAMES[z]:round(float(m[z]),1) for z in np.argsort(-m)[:8]})
