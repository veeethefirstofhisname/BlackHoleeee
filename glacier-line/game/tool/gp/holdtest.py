"""holdtest.py WHO [figure=FILE]: the weights as figure.py leaves them after its last step (hold, skin_moves), without pictures; says which edges grow far too long in motion"""
import sys,os,json; sys.dont_write_bytecode=True; H='/home/user/BlackHoleeee/glacier-line/game'; B='/tmp/claude-0/s/952884577171/scratchpad/b3d'; os.environ.setdefault('NUMBA_CACHE_DIR',B+'/out/numba'); sys.path.insert(0,H+'/tool')
import numpy as np
W_='/tmp/claude-0/s/952884577171/scratchpad/work/tailor'; who=sys.argv[1]; WORDS=sys.argv[2:]; src=B+'/out/raw21/'+who; F=next((x[7:] for x in sys.argv if x.startswith('figure=')),H+'/tool/figure.py'); code=open(F).read()
i=code.index('# ------------------------------------------------------------------ the file for Unreal, and the numbers'); j=code.index("# ------------------------------------------------------------------ light that reaches every place"); code=code[:j]+code[i:]
m="    if UNDER and cloth:                                                                  # what is worn underneath moves exactly"; assert code.count(m)==1; code=code[:code.index(m)]
sys.argv=['figure.py',who,src,f'out={W_}/simp_out',f'pkg={W_}/simp_out',f'proof={W_}/simp_out','sewn=110000','data='+W_+'/holdtest.json']; g={'__name__':'x','__file__':H+'/tool/figure.py','SAVED':{}}; exec(compile(code,'figure','exec'),g)
T,P,rg,pose,D=[g[k] for k in('T','P','rg','pose','D')]; J=json.load(open(src+'/raw.json')); bad=0
for n,s in(('sit',5),('drive',5),('stand',4),('walk',6),('phone',3)):
    X=pose(n,s)
    for k in T:
        if k in('hair','eyes','lashes','brows','mouth','glasses'): continue
        M=T[k]; v,_=rg.bend(M['v'],M['n'],M['I'],M['Q'],P,X); f=M['f']; e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); a=np.linalg.norm(M['v'][e[:,0]]-M['v'][e[:,1]],axis=1); b=np.linalg.norm(v[e[:,0]]-v[e[:,1]],axis=1); q=(b>.05)&(b>3*a); bad+=int(q.sum())
        A=(np.isin(M['I'],np.nonzero(rg.ARM)[0])*M['Q']).sum(1); hand=np.minimum(np.linalg.norm(M['v']-P['hand_l'],axis=1),np.linalg.norm(M['v']-P['hand_r'],axis=1))<.075; lost=int((hand&(A<.5)).sum()); bad+=lost if k!='cloth_3' else 0
        if q.sum()>15 and 'where' in WORDS:
            i=np.unique(e[q]); c=M['v'][i]; w=np.zeros((len(i),100)); [np.add.at(w,(np.arange(len(i)),M['I'][i,z]),M['Q'][i,z]) for z in range(4)]; m=w.sum(0); print('     ',n,k,'at rest',c.min(0).round(2),c.max(0).round(2),'median',np.median(np.abs(c),0).round(2),{rg.NAMES[z]:round(float(m[z]/len(i)),2) for z in np.argsort(-m)[:7]})
        if q.any() or lost: print(n,k,'edges far too long',int(q.sum()),'longest %.2f m'%b.max(),'points at the wrists that do not belong to the arm',lost,{J['parts'].get(str(int(x)),x) for x in np.unique(D[k+'|part'][M['at']][hand&(A<.5)])} if lost else '')
print(who,'WRONG' if bad else 'right',bad)

