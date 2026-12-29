"""only the picture of the skin of a person, made by figure.py (or another version of it) out of raw21/<who>, put into the .pkl of the finished figure
    skintest.py WHO FIGURE.pkl NEW.pkl [figure=FILE]"""
import sys,re,pickle,os
who,old,new=sys.argv[1:4]; o=dict(x.split('=',1) for x in sys.argv[4:]); H='/home/user/BlackHoleeee/glacier-line/game'; F=o.get('figure',H+'/tool/figure.py'); src=open(F).read()
def put(a,b,n=1):
    global src
    assert src.count(a)>=1,a[:60]; src=src.replace(a,b,n)
put("if cloth:                                                                                # the simple meshes lie","PAIRS=[]\nif 0:                                                                                # the simple meshes lie")
i=src.index("for k in ORDER:\n    if k not in T: continue\n    G=T[k]\n"); j=src.index("say('light and tangents done')")
src=src[:i]+"G=T['skin']; occ['skin']=np.ones(len(G['v'])); G['t']=tangents(G['v'],G['n'],G['uv'],G['f'])\n"+src[j:]
put("    if k not in T or k in('eyes','hair','brows','lashes'): continue\n","    if k!='skin': continue\n")
i=src.index("; del im\n")+len("; del im\n"); src=src[:i]+"        DONE(c)\n"
class Stop(Exception): pass
got=[]
def DONE(c): got.append(c.copy()); raise Stop
sys.argv=['figure.py',who,'/tmp/claude-0/s/952884577171/scratchpad/b3d/out/raw21/'+who,'skin=2048','cloth=1024','data=/tmp/claude-0/s/952884577171/scratchpad/work/tailor/skintest.json','look=0','poses=0','out=/tmp/claude-0/s/952884577171/scratchpad/work/tailor/skintest_out','pkg=/tmp/claude-0/s/952884577171/scratchpad/work/tailor/skintest_out']; os.makedirs(sys.argv[-1][4:],exist_ok=True); sys.path.insert(0,H+'/tool')
g=dict(__name__='figure',__file__=H+'/tool/figure.py',DONE=DONE)
try: exec(compile(src,F,'exec'),g)
except Stop: pass
D=pickle.load(open(old,'rb')); p=D['PIC']['skin']; print({k:getattr(v,'shape',type(v)) for k,v in p.items()}); c=got[0]; assert c.shape==p['colour'].shape,(c.shape,p['colour'].shape)
import cv2,numpy as np
ok=g['okc'] if 'okc' in g else None; c=g['margin'](c,g['okc'],12); p['colour']=c; pickle.dump(D,open(new,'wb'),protocol=4); print('ready',new)
