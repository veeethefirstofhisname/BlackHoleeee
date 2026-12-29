"""armtest.py WHO OUT.jpg [figure=FILE] : the meshes and weights of figure.py (before the check in motion), clothes in plain colours, arms lifted, knee bent"""
import sys,os,time,json,subprocess; sys.dont_write_bytecode=True; H='/home/user/BlackHoleeee/glacier-line/game'; B='/tmp/claude-0/s/952884577171/scratchpad/b3d'; os.environ.setdefault('NUMBA_CACHE_DIR',B+'/out/numba'); sys.path.insert(0,H+'/tool')
import numpy as np
who,out=sys.argv[1:3]; o=dict(a.split('=',1) for a in sys.argv[3:]); src=B+'/out/raw21/'+who; code=open(o.get('figure',H+'/tool/figure.py')).read().split('# ------------------------------------------------------------------ eyes: both show')[0]; t=time.time()
W='/tmp/claude-0/s/952884577171/scratchpad/work/tailor'; os.makedirs(W+'/simp_out',exist_ok=True); sys.argv=['figure.py',who,src,f'out={W}/simp_out',f'pkg={W}/simp_out',f'proof={W}/simp_out']; g={'__name__':'x','__file__':H+'/tool/figure.py'}; exec(compile(code,'figure.py','exec'),g); print('%.0f s'%(time.time()-t),flush=True)
T,P,render,unit,rg=[g[k] for k in('T','P','render','unit','rg')]
def moving(n,sec):
    r=subprocess.run([B+'/out/fg_pose',H+'/data/people.json',who,n,str(sec)],env=dict(os.environ,GL_DATA=H+'/data/'),capture_output=True,text=True); assert r.returncode==0,(n,r.stderr[-300:]); X={}
    for l in r.stdout.split('\n'):
        q=l.split()
        if len(q)==8: a=list(map(float,q[1:])); X[q[0]]=(np.array(a[:3]),rg.matrix([a[4],a[5],a[6],a[3]]))
    return X
col=dict(cloth_1=(80,110,150),cloth_2=(236,236,232),cloth_3=(150,120,90),cloth_4=(120,70,50),skin=(224,176,150),things=(90,90,90)); R=[]; names=[]
for n,sec,how in(('phone',3,'armpit'),('phone',3,'armback'),('wave',1.2,'armpit'),('photo',2.5,'armpit'),('photo',2.5,'armback'),('sit',6,'knee')):
    X=moving(n,sec); parts=[]
    for k in T:
        if k not in col: continue
        v,_=rg.bend(T[k]['v'],T[k]['n'],T[k]['I'],T[k]['Q'],P,X); f=T[k]['f']; q=np.unique(np.round(T[k]['v']*1e5).astype(np.int64),axis=0,return_inverse=True)[1].reshape(-1); fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]); N=np.zeros((q.max()+1,3)); [np.add.at(N,q[f[:,c]],fn) for c in range(3)]; parts.append(dict(v=v,n=unit(N)[q],uv=T[k]['uv'],f=f,colour=np.full((8,8,3),col[k],np.uint8),kind=0))
    ah=np.cross([0,0,1],X['thigh_r'][0]-X['thigh_l'][0]); ah/=max(np.linalg.norm(ah),1e-6); rt=np.array([ah[1],-ah[0],0.]); c=X['upperarm_r'][0]-[0,0,.07]+rt*.01; s=1 if how=='armpit' else -1; e=c+ah*.62*s+rt*.22-[0,0,.10]
    if how=='knee': c=X['calf_r'][0]; e=c+ah*.62+rt*.18+[0,0,.22]
    R.append(render(parts,e,c,34,480,440,5)); names.append(n+' '+how)
g['sheet'](R,out,cols=3,wide=1440,names=names); print('SHEET',out,{k:len(T[k]['f']) for k in T})
