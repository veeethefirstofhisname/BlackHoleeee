"""how every bone of a seated passenger lies against the standing figure (builds the person only up to the pose, nothing is saved in lib).
blender -b --disable-autoexec -P py/sitbones.py -- p09 p04   ->  geo/cloth/pose_p09.npz: D (bone, 3 x 4, standing to seated in the coordinates of lib/pp), bn, rest (body standing), body (body seated), i, w"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import cast; from cast import *
class Enough(Exception): pass
def grab(o,*a,**k):
    L=sys._getframe(1).f_locals; rig,name,sh=L['rig'],L['name'],np.array(L['ctx']['sh']); B=rig.pose.bones; bn=[p.name for p in B]; ix={n:i for i,n in enumerate(bn)}; T=Matrix.Translation(Vector(sh)); D=np.array([np.array(T@p.matrix@p.bone.matrix_local.inverted())[:3] for p in B])
    f=whole(o); v=cov(f)+sh; gn=[g.name for g in o.vertex_groups]; W=np.zeros((len(v),len(bn)),np.float32)
    for q in f.data.vertices:
        for g in q.groups:
            n=gn[g.group]
            if n in ix: W[q.index,ix[n]]+=g.weight
    W/=np.maximum(W.sum(1,keepdims=True),1e-6); I=np.argsort(-W,1)[:,:6]; Q=np.take_along_axis(W,I,1); Q/=np.maximum(Q.sum(1,keepdims=True),1e-6); R_=np.asarray(L['RS_'],float); y=np.einsum('nk,nkij,nj->ni',Q,D[I],np.c_[R_,np.ones(len(R_))]); d=np.linalg.norm(y-v,axis=1)
    os.makedirs(ROOT+'geo/cloth',exist_ok=True); np.savez(ROOT+f'geo/cloth/pose_{name}.npz',D=D,bn=np.array(bn),rest=R_.astype(np.float32),body=v.astype(np.float32),i=I.astype(np.int16),w=Q.astype(np.float32),**{'rest_'+k_:np.asarray(q,np.float32) for k_,q in L['REST'].items()}); print('POSE',name,'points',len(v),'my bones against the figure mm',np.percentile(d*1000,[50,95,100]).round(2),'clothes',list(L['REST']),flush=True); raise Enough
cast.skin_mat=grab; log=io.StringIO()
with contextlib.redirect_stdout(log): start()
for n in args():
    t=time.time()
    try: make(n)
    except Enough: print('  seconds',round(time.time()-t,1),flush=True)
    except Exception: traceback.print_exc()
sys.stdout.flush(); os._exit(0)
