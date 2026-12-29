"""the skin of the head alone (never lower than the neck, no hair, no eyes) as figure.py paints it:  headtest.py WHO OUT.jpg FIGURE.py [FIGURE2.py]          side by side, seen from three quarters and from the side"""
import sys,os,numpy as np
who,out=sys.argv[1:3]; files=sys.argv[3:]; H='/home/user/BlackHoleeee/glacier-line/game'; W='/tmp/claude-0/s/952884577171/scratchpad/work/tailor/'; sys.path.insert(0,H+'/tool'); rows=[]
class Stop(Exception): pass
for F in files:
    src=open(F).read()
    def put(a,b):
        global src
        assert src.count(a)>=1,a[:60]; src=src.replace(a,b,1)
    put("if cloth:                                                                                # the simple meshes lie","PAIRS=[]\nif 0:                                                                                # the simple meshes lie")
    i=src.index("for k in ORDER:\n    if k not in T: continue\n    G=T[k]\n"); j=src.index("say('light and tangents done')")
    src=src[:i]+"G=T['skin']; occ['skin']=np.ones(len(G['v'])); G['t']=tangents(G['v'],G['n'],G['uv'],G['f'])\n"+src[j:]
    put("    if k not in T or k in('eyes','hair','brows','lashes'): continue\n","    if k!='skin': continue\n"); i=src.index("; del im\n")+len("; del im\n"); src=src[:i]+"        DONE(c)\n"; got=[]
    def DONE(c): got.append(c.copy()); raise Stop
    sys.argv=['figure.py',who,'/tmp/claude-0/s/952884577171/scratchpad/b3d/out/raw21/'+who,'skin=2048','cloth=1024','data='+W+'skintest.json','look=0','poses=0','out='+W+'skintest_out','pkg='+W+'skintest_out']; g=dict(__name__='figure',__file__=H+'/tool/figure.py',DONE=DONE)
    try: exec(compile(src,F,'exec'),g)
    except Stop: pass
    import cv2; from fg_lib import render
    c=g['margin'](got[0],g['okc'],12); G=g['T']['skin']; P=g['P']; e=(P['eye_l']+P['eye_r'])/2; f=G['f'][(G['v'][G['f']][...,2]>e[2]-.15).all(1)]; p=dict(v=G['v'],n=G['n'],uv=G['uv'],f=f,t=G['t'],colour=c,kind=1,cut=False); at=e+np.array([0,-.05,0])
    rows.append(np.hstack([render([p],e+np.array(d),at,27,520,560,6,'day') for d in((-.40,.47,.02),(-.62,-.03,.02))]))
cv2.imwrite(out,np.vstack(rows)[:,:,::-1]); print('ready',out,rows[0].shape)
