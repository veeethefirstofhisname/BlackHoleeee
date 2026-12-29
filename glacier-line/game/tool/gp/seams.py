"""(test) where the colour of the skin jumps at a seam of the picture, after each step of figure.py:  stages.py WHO [figure=FILE]"""
import sys,os,numpy as np
who=sys.argv[1]; o=dict(x.split('=',1) for x in sys.argv[2:]); H='/home/user/BlackHoleeee/glacier-line/game'; F=o.get('figure',H+'/tool/figure.py'); src=open(F).read()
def put(a,b,n=1):
    global src
    assert src.count(a)>=1,a[:60]; src=src.replace(a,b,n)
put("if cloth:                                                                                # the simple meshes lie","PAIRS=[]\nif 0:                                                                                # the simple meshes lie")
i=src.index("for k in ORDER:\n    if k not in T: continue\n    G=T[k]\n"); j=src.index("say('light and tangents done')")
src=src[:i]+"G=T['skin']; occ['skin']=np.ones(len(G['v'])); G['t']=tangents(G['v'],G['n'],G['uv'],G['f'])\n"+src[j:]
put("    if k not in T or k in('eyes','hair','brows','lashes'): continue\n","    if k!='skin': continue\n")
put("M=source('skin'); on=fh.Onskin(M['v'],M['f'],M['uv'],S)\n","M=source('skin'); on=fh.Onskin(M['v'],M['f'],M['uv'],S); STAGE('raw',im,M,S)\n")
a=src.index("        dark_=bool(RIG) and complexion(im,M,on)") if 'dark_=bool(RIG)' in src else src.index("        if RIG: complexion(im,M,on)"); b=src.index("\n",a); src=src[:b]+"; STAGE('cleaned',im,M,S)"+src[b:]
put("            if kd=='hair':","            STAGE('before '+kd,im,M,S)\n            if kd=='hair':")
i=src.index("; del im\n")+len("; del im\n"); src=src[:i]+"        STAGE('end',c.astype(np.float32)/255,M,S); raise SystemExit\n"
pair=None
def STAGE(n,im,M,S):
    global pair
    v,f,uv=M['v'],M['f'],M['uv']
    if pair is None:
        _,w=np.unique(np.round(v*1e5),axis=0,return_inverse=True); w=w.reshape(-1); E={}; P=g['P']; e=(P['eye_l']+P['eye_r'])/2; mid=v[f].mean(1); L=[]
        for t in np.nonzero(mid[:,2]>e[2]-.16)[0]:
            for a in range(3):
                i,j=f[t,a],f[t,(a+1)%3]; k=(min(w[i],w[j]),max(w[i],w[j])); u=(uv[i],uv[j]) if w[i]<w[j] else (uv[j],uv[i])
                if k in E: t2,u2=E[k]; (np.abs(np.array(u)-np.array(u2)).max()>2/S) and L.append((t,t2,v[i]-e))
                else: E[k]=(t,u)
        T2=np.array([q[:2] for q in L]); at=np.array([q[2] for q in L]); vis=~((np.abs(np.abs(at[:,0])-.031)<.019)&(np.abs(at[:,2])<.016)&(at[:,1]>-.05))&~((np.abs(at[:,0])<.03)&(at[:,2]<-.055)&(at[:,2]>-.095)&(at[:,1]<.045))&~((np.abs(at[:,0])<.018)&(at[:,2]<-.036)&(at[:,2]>-.055)); T2,at=T2[vis],at[vis]; X=[]
        for t,t2 in T2:                                                                   # the common edge, a little inside of each of the two triangles
            r=[]
            for q in(t,t2):
                o=t2 if q==t else t; s_=np.isin(w[f[q]],w[f[o]]); m=uv[f[q][s_]].mean(0); r.append(m+(uv[f[q]].mean(0)-m)*.35)
            X.append(r)
        pair=(np.array(X),at); print('seam edges on the head',len(L),'visible',len(at))
    X,at=pair; c=lambda u:im[np.clip(((1-u[:,1])*S).astype(int),0,S-1),np.clip((u[:,0]*S).astype(int),0,S-1)]@np.array([.3,.59,.11],np.float32)
    a,b=c(X[:,0]),c(X[:,1]); d=np.abs(np.log(np.maximum(a,.02)/np.maximum(b,.02))); w_=[]
    for i in np.argsort(-d):
        if all(np.linalg.norm(at[i]-at[j])>.012 for j in w_): w_.append(i)
        if len(w_)==9: break
    print('%-14s jumps over 12 %%: %4d, over 25 %%: %4d  worst '%(n,(d>.12).sum(),(d>.25).sum()),[((at[i]*1000).round().astype(int).tolist(),round(float(a[i]),2),round(float(b[i]),2)) for i in w_],flush=True)
sys.argv=['figure.py',who,'/tmp/claude-0/s/952884577171/scratchpad/b3d/out/raw21/'+who,'skin=2048','cloth=1024','data=/tmp/claude-0/s/952884577171/scratchpad/work/tailor/skintest.json','look=0','poses=0','out=/tmp/claude-0/s/952884577171/scratchpad/work/tailor/skintest_out','pkg=/tmp/claude-0/s/952884577171/scratchpad/work/tailor/skintest_out']; os.makedirs(sys.argv[-1][4:],exist_ok=True); sys.path.insert(0,H+'/tool')
g=dict(__name__='figure',__file__=H+'/tool/figure.py',STAGE=STAGE)
exec(compile(src,F,'exec'),g)
