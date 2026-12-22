"""fetch the 4k maps of a Poly Haven texture. args: names"""
import sys,json,urllib.request,os,hashlib
O=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/assets/textures4/'; UA={'User-Agent':'asset-fetch/1.0'}
g=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=120).read()
for n in sys.argv[1:]:
    d=json.loads(g('https://api.polyhaven.com/files/'+n)); os.makedirs(O+n,exist_ok=True)
    for k,out in(('Diffuse','diffuse.jpg'),('Displacement','disp.png'),('nor_gl','nor_gl.jpg'),('Rough','rough.jpg')):
        if k not in d: print('no',k,list(d)); continue
        e=d[k].get('4k') or d[k][sorted(d[k])[-1]]; f=e.get(out.rsplit('.',1)[1]) or e.get('jpg') or e.get('png'); u=f['url']; assert u.startswith('https://dl.polyhaven.org/'); b=g(u); assert hashlib.md5(b).hexdigest()==f['md5']; open(O+n+'/'+n+'_'+out,'wb').write(b); print(n,k,len(b)//1024,'KB',u.rsplit('/',1)[1])
