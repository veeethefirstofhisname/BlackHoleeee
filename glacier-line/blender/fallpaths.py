"""the drops of the waterfall once more, exactly as in mk_fall.py, but with their whole way in time: geo/fallpaths.npz (way of every drop in steps of .03 s, number of steps, how hard it hits the rock)"""
import sys; sys.argv=sys.argv[:1]
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); _s=open(__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/py/mk_fall.py').read(); _k='# streaks: pieces of the paths'; assert _s.count(_k)==1; exec(_s.split(_k)[0])
# how far along the lip, and how far behind it, every drop started: neighbours at the lip stay neighbours on the way down
a=(H[:,0]-q0); np.savez(G+'fallpaths.npz',H=H.astype(np.float32),L=L.astype(np.int32),hits=hits.astype(np.float32),side=(a@sd).astype(np.float32),back=(a@O).astype(np.float32),end=end,lo=lo,hi=hi); print('SAVED',H.shape,'steps',np.percentile(L,[5,50,95]),round(time.time()-t0,1))
b=q['fall']; kk=np.linspace(0,1,80)[None]*(L[:4000,None]-1); a_=np.floor(kk).astype(int); p_=H[np.arange(4000)[:,None],a_]; print('same drops as in the scene: greatest distance',np.abs(p_-b).max().round(5),'m')
