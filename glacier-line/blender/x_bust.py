"""somebody behind a car door for Unreal: only what can be seen above it. Takes an exported person apart and drops everything below a height.
args: person.glb out.glb [height=.52]"""
import sys,json,struct,numpy as np
src,out=sys.argv[1:3]; cut=float(dict(x.split('=') for x in sys.argv[3:]).get('height',.52)); b=open(src,'rb').read(); n=struct.unpack_from('<I',b,12)[0]; J=json.loads(b[20:20+n]); D=b[20+n+8:]; T={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}; C={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def read(i):
    a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; o=v.get('byteOffset',0)+a.get('byteOffset',0); c=C[a['type']]; w=np.dtype(T[a['componentType']]).itemsize*c; s=v.get('byteStride',w)
    return np.frombuffer(D,T[a['componentType']],a['count']*c,o).reshape(-1,c) if s==w else np.stack([np.frombuffer(D,T[a['componentType']],c,o+k*s) for k in range(a['count'])])
B=bytearray(); V=[]; A=[]
def add(raw,target=None):
    while len(B)%4: B.append(0)
    v=dict(buffer=0,byteOffset=len(B),byteLength=len(raw)); target and v.update(target=target); B.extend(raw); V.append(v); return len(V)-1
def write(x,old,target):
    a=J['accessors'][old]; q=dict(bufferView=add(x.astype(T[a['componentType']]).tobytes(),target),componentType=a['componentType'],count=len(x),type=a['type'])
    if a.get('normalized'): q['normalized']=True
    if 'min' in a and len(x): q.update(min=[float(k) for k in x.min(0)],max=[float(k) for k in x.max(0)])
    A.append(q); return len(A)-1
keep=[]; was=now=0
for m in J['meshes']:
    P=[]
    for p in m['primitives']:
        i=read(p['indices']).ravel().reshape(-1,3); y=read(p['attributes']['POSITION'])[:,1]; k=(y[i]>cut).any(1); was+=len(i); now+=int(k.sum())
        if not k.any(): continue
        u,r=np.unique(i[k],return_inverse=True); q=dict(p); q['attributes']={n_:write(read(j)[u],j,34962) for n_,j in p['attributes'].items()}; ty=5123 if len(u)<65536 else 5125; q['indices']=len(A); A.append(dict(bufferView=add(r.ravel().astype(T[ty]).tobytes(),34963),componentType=ty,count=r.size,type='SCALAR')); P.append(q)
    m['primitives']=P
used=sorted({p['material'] for m in J['meshes'] for p in m['primitives'] if 'material' in p}); tex=set()
def seek(x):
    if isinstance(x,dict):
        for k,v in x.items(): (tex.add(v['index']) if k.endswith('Texture') and isinstance(v,dict) and 'index' in v else seek(v))
    elif isinstance(x,list): [seek(v) for v in x]
seek([J['materials'][i] for i in used]); im={J['textures'][t]['source'] for t in tex}
for i,g in enumerate(J.get('images',[])):
    v=J['bufferViews'][g['bufferView']]; o=v.get('byteOffset',0); g['bufferView']=add(D[o:o+v['byteLength']] if i in im else b'\0\0\0\0')          # pictures nobody needs any more stay as empty entries
if len(im)<len(J.get('images',[])):                                                    # and are taken out of the lists
    mi={o:k for k,o in enumerate(sorted(im))}; mt={o:k for k,o in enumerate(sorted(tex))}; J['images']=[J['images'][o] for o in sorted(im)]; J['textures']=[dict(J['textures'][o],source=mi[J['textures'][o]['source']]) for o in sorted(tex)]; mm={o:k for k,o in enumerate(used)}; J['materials']=[J['materials'][o] for o in used]
    def turn(x):
        if isinstance(x,dict):
            for k,v in x.items():
                if k.endswith('Texture') and isinstance(v,dict) and 'index' in v: v['index']=mt[v['index']]
                else: turn(v)
        elif isinstance(x,list): [turn(v) for v in x]
    turn(J['materials'])
    for m in J['meshes']:
        for p in m['primitives']:
            if 'material' in p: p['material']=mm[p['material']]
J['accessors']=A; J['bufferViews']=V
while len(B)%4: B.append(0)
J['buffers']=[dict(byteLength=len(B))]; h=json.dumps(J,separators=(',',':')).encode(); h+=b' '*((4-len(h)%4)%4); open(out,'wb').write(struct.pack('<4sII',b'glTF',2,20+len(h)+8+len(B))+struct.pack('<I4s',len(h),b'JSON')+h+struct.pack('<I4s',len(B),b'BIN\0')+bytes(B)); print(out.split('/')[-1],'triangles',was,'->',now,'pictures',len(im),'KB',(20+len(h)+8+len(B))//1024)
