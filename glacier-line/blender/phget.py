# fetch Poly Haven assets (CC0) with md5 check.  usage: phget.py kind res asset...
import json,subprocess,sys,os,hashlib
from concurrent.futures import ThreadPoolExecutor
ROOT=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/assets'
kind,res,names=sys.argv[1],sys.argv[2],sys.argv[3:]
UA=['-A','asset-fetch/1.0']
def api(a):
    r=subprocess.run(['curl','-sS','-m','60','--retry','3',*UA,f'https://api.polyhaven.com/files/{a}'],capture_output=True,text=True); return json.loads(r.stdout)
jobs=[]
def add(url,md5,dst): jobs.append((url,md5,dst))
def plan(a):
    j=api(a); d=f'{ROOT}/{kind}/{a}'; out=[]
    if kind=='models':
        r=res if res in j['blend'] else sorted(j['blend'])[0]
        b=j['blend'][r]['blend']; out.append((b['url'],b['md5'],f'{d}/{a}.blend'))
        for p,i in b.get('include',{}).items():
            p=os.path.normpath(p); assert not p.startswith(('..','/'))
            out.append((i['url'],i['md5'],f'{d}/{p}'))
    elif kind=='hdris':
        h=j['hdri'][res]; f='hdr' if len(sys.argv)<0 else 'exr'
        out.append((h[f]['url'],h[f]['md5'],f'{d}/{a}_{res}.{f}'))
    elif kind=='textures':
        for m,exts in j.items():
            if m in('Diffuse','nor_gl','Rough','Displacement','AO','diff','rough','disp'):
                e=exts.get(res) or {}
                f='jpg' if m in('Diffuse','AO','Rough','diff','rough') else ('png' if 'png' in e else 'exr')
                if f not in e: f=next(iter(e),None)
                if f: out.append((e[f]['url'],e[f]['md5'],f'{d}/{a}_{m}.{f}'))
    return out
with ThreadPoolExecutor(8) as ex:
    for o in ex.map(plan,names): jobs+=o
def md(p):
    h=hashlib.md5()
    with open(p,'rb') as f:
        for c in iter(lambda:f.read(1<<20),b''): h.update(c)
    return h.hexdigest()
def dl(t):
    u,m,d=t; os.makedirs(os.path.dirname(d),exist_ok=True)
    if os.path.exists(d) and md(d)==m: return 0
    for _ in range(3):
        subprocess.run(['curl','-sS','-m','300','--retry','3',*UA,'-o',d,u])
        if os.path.exists(d) and md(d)==m: return os.path.getsize(d)
    return -1
with ThreadPoolExecutor(10) as ex: R=list(ex.map(dl,jobs))
bad=[j[2] for j,r in zip(jobs,R) if r==-1]
print(kind,len(names),'assets',len(jobs),'files',round(sum(r for r in R if r>0)/1e6),'MB; bad:',bad)
