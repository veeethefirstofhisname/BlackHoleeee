"""sides.py WHO …: points of one arm or leg that hang on bones of the other side"""
import sys,numpy as np,collections; from jumps import read
for w in sys.argv[1:]:
    V,T,m,W,names,mats=read(w); L=np.array([s.endswith('_l') for s in names]); R=np.array([s.endswith('_r') for s in names]); s=1 if V[W[:,names.index('hand_l')]>.5,0].mean()>0 else -1
    x=V[:,0]*s; wrong=((x>.06)&(W[:,R].sum(1)>.3))|((x<-.06)&(W[:,L].sum(1)>.3)); slot=np.zeros(len(V),int); slot[T.ravel()]=np.repeat(m,3)
    print(w,'on the wrong side',int(wrong.sum()),collections.Counter((mats[slot[i]],names[W[i].argmax()]) for i in np.where(wrong)[0]).most_common(8),np.round(V[wrong].min(0),2).tolist() if wrong.any() else '',np.round(V[wrong].max(0),2).tolist() if wrong.any() else '')
