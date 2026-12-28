"""figure: one mesh with bones as an FBX file (binary, 7.4), and a small reader that proves what is in it.
Z up, front -y, right-handed, centimetres. That is the space Unreal takes over without turning anything; on the way in it only changes the sign of y.
A point (x right, y ahead, z up, metres) of person space stands in the file at (-100 x, -100 y, 100 z): the person looks along -y, like everything that leaves Blender. In Unreal that becomes (-100 x, 100 y, 100 z)."""
import struct,zlib,numpy as np
MAGIC=b'Kaydara FBX Binary\x20\x20\x00\x1a\x00'; ID=b'\x28\xb3\x2a\xeb\xb6\x24\xcc\xc2\xbf\xc8\xb0\x2a\xa9\x2b\xfc\xf1'; FOOT=b'\xfa\xbc\xab\x09\xd0\xc8\xd4\x66\xb1\x76\xfb\x83\x1c\xf7\x26\x7e'; LAST=b'\xf8\x5a\x8c\x6a\xde\xf5\xd9\x7e\xec\xe9\x0c\xe3\x75\x8f\x29\x0b'; AXES=np.array([-100.,-100.,100.])
class Big(int): """a number of 64 bits"""
class Sign(bytes): """one letter"""
class Node:
    def __init__(s,name,*p): s.name,s.p,s.kids=name,p,[]
    def add(s,name,*p): n=Node(name,*p); s.kids.append(n); return n
    def props(s,*rows): q=s.add('Properties70'); [q.add('P',*r) for r in rows]; return s
    def find(s,name): return [k for k in s.kids if k.name==name]
    def __getitem__(s,name): return s.find(name)[0]
def _value(p):
    if isinstance(p,Big): return b'L'+struct.pack('<q',p)
    if isinstance(p,Sign): return b'C'+bytes(p)
    if isinstance(p,(bool,int,np.integer)): return b'I'+struct.pack('<i',int(p))
    if isinstance(p,(float,np.floating)): return b'D'+struct.pack('<d',float(p))
    if isinstance(p,str): q=p.encode(); return b'S'+struct.pack('<I',len(q))+q
    if isinstance(p,bytes): return b'R'+struct.pack('<I',len(p))+p
    p=np.ascontiguousarray(p); t={'f8':b'd','f4':b'f','i4':b'i','i8':b'l'}[p.dtype.str[1:]]; raw=p.tobytes(); z=zlib.compress(raw,7) if len(raw)>128 else raw; return t+struct.pack('<III',p.size,int(len(raw)>128),len(z))+z
def _node(n,at):
    name=n.name.encode(); P=b''.join(_value(p) for p in n.p); at+=13+len(name)+len(P); K=[]; 
    for k in n.kids: b=_node(k,at); K.append(b); at+=len(b)
    if n.kids or not n.p: K.append(bytes(13)); at+=13
    return struct.pack('<IIIB',at,len(n.p),len(P),len(name))+name+P+b''.join(K)
def save(path,root):
    b=[MAGIC+struct.pack('<I',7400)]; at=27
    for k in root.kids: q=_node(k,at); b.append(q); at+=len(q)
    b.append(bytes(13)+FOOT+bytes(4)); at+=33; pad=-at%16 or 16; b.append(bytes(pad)+struct.pack('<I',7400)+bytes(120)+LAST); d=b''.join(b); open(path,'wb').write(d); return len(d)
def load(path):
    b=open(path,'rb').read(); assert b[:23]==MAGIC; v,=struct.unpack_from('<I',b,23); assert v==7400
    def value(p):
        t=chr(b[p]); p+=1
        if t in 'CYIFDL': f=dict(C='c',Y='<h',I='<i',F='<f',D='<d',L='<q')[t]; return struct.unpack_from(f,b,p)[0],p+struct.calcsize(f)
        if t in 'SR': n,=struct.unpack_from('<I',b,p); q=b[p+4:p+4+n]; return (q.decode() if t=='S' else q),p+4+n
        n,e,z=struct.unpack_from('<III',b,p); q=b[p+12:p+12+z]; q=zlib.decompress(q) if e else q; return np.frombuffer(q,dict(d='<f8',f='<f4',i='<i4',l='<i8')[t]),p+12+z
    def node(p):
        end,n,l,k=struct.unpack_from('<IIIB',b,p)
        if end==0: return None,p+13
        q=Node(b[p+13:p+13+k].decode()); p+=13+k; v=[]
        for _ in range(n): x,p=value(p); v.append(x)
        q.p=tuple(v)
        while p<end:
            c,p=node(p)
            if c is None: break
            q.kids.append(c)
        return q,end
    r=Node(''); p=27
    while True:
        n,p=node(p)
        if n is None: return r
        r.kids.append(n)
def shift(t): m=np.eye(4); m[3,:3]=t; return m.ravel()
def write(path,name,parts,bones,parent,rest):
    """parts: [(slot, dict(v n t uv f I Q col))] in person space; I, Q: numbers of at most four bones and their weights; bones: names, parents first; rest: {name: place}. Every bone stands unturned at its place."""
    R=Node(''); uid=lambda k=[1000]:(k.__setitem__(0,k[0]+1),Big(k[0]))[1]; num=lambda n,v:(n,'int','Integer','',int(v)); real=lambda n,v:(n,'double','Number','',float(v)); d=lambda x:np.asarray(x,np.float64); i4=lambda x:np.asarray(x,np.int32)
    h=R.add('FBXHeaderExtension'); h.add('FBXHeaderVersion',1003); h.add('FBXVersion',7400); h.add('EncryptionType',0); c=h.add('CreationTimeStamp'); c.add('Version',1000); [c.add(k,v) for k,v in dict(Year=2026,Month=12,Day=28,Hour=12,Minute=0,Second=0,Millisecond=0).items()]; h.add('Creator','Glacier Line figure.py'); R.add('FileId',ID); R.add('CreationTime','1970-01-01 10:00:00:000'); R.add('Creator','Glacier Line figure.py')
    g=R.add('GlobalSettings'); g.add('Version',1000); g.props(num('UpAxis',2),num('UpAxisSign',1),num('FrontAxis',1),num('FrontAxisSign',-1),num('CoordAxis',0),num('CoordAxisSign',1),num('OriginalUpAxis',2),num('OriginalUpAxisSign',1),real('UnitScaleFactor',1),real('OriginalUnitScaleFactor',1),('TimeMode','enum','','',11))
    o=R.add('Documents'); o.add('Count',1); o=o.add('Document',uid(),'Scene','Scene'); o.props(('SourceObject','object','','')); o.add('RootNode',Big(0)); R.add('References')
    V=np.concatenate([p['v'] for _,p in parts]); I=np.concatenate([p['I'] for _,p in parts]); Q=np.concatenate([p['Q'] for _,p in parts]); first=np.cumsum([0]+[len(p['v']) for _,p in parts]); slot=np.concatenate([np.full(len(p['v']),i) for i,(_,p) in enumerate(parts)])
    key=np.c_[np.round(V*2e5).astype(np.int64),slot,I,np.round(Q*4096).astype(np.int64)]; _,first_of,place=np.unique(key,axis=0,return_index=True,return_inverse=True); place=place.reshape(-1); F=np.concatenate([p['f']+a for (_,p),a in zip(parts,first)]).astype(np.int64); X=np.round(V[first_of]*AXES*2048)/2048
    turned=np.sign(AXES); fine=lambda x:np.round(x*8192)/8192; N=fine(np.concatenate([p['n'] for _,p in parts])*turned); T4=np.concatenate([p['t'] for _,p in parts]); T=fine(T4[:,:3]*turned); B=fine(np.cross(N,T)*T4[:,3:]); uv=np.round(np.concatenate([p['uv'] for _,p in parts])*65536)/65536; col=np.concatenate([np.c_[np.round(p['col']*255)/255,np.ones(len(p['v']))] if 'col' in p else np.ones((len(p['v']),4)) for _,p in parts]); c=F.ravel(); pv=place[F].copy(); pv[:,2]=~pv[:,2]
    df=R.add('Definitions'); df.add('Version',100); nb=len(bones); kinds=dict(GlobalSettings=1,Model=nb+1,Geometry=1,NodeAttribute=nb,Material=len(parts),Deformer=nb+1,Pose=1); df.add('Count',sum(kinds.values())); [df.add('ObjectType',k).add('Count',n) for k,n in kinds.items()]
    O=R.add('Objects'); L=[]; link=lambda a,b:L.append((a,b)); ge=uid(); G=O.add('Geometry',ge,name+'\0\1Geometry','Mesh'); G.add('Properties70'); G.add('GeometryVersion',124); G.add('Vertices',d(X).ravel()); G.add('PolygonVertexIndex',i4(pv).ravel())
    def layer(kind,ver,title,by,how,**data): e=G.add('LayerElement'+kind,0); e.add('Version',ver); e.add('Name',title); e.add('MappingInformationType',by); e.add('ReferenceInformationType',how); [e.add(k,v) for k,v in data.items()]
    layer('Normal',101,'','ByPolygonVertex','Direct',Normals=d(N[c]).ravel()); layer('Binormal',101,'UVMap','ByPolygonVertex','Direct',Binormals=d(B[c]).ravel()); layer('Tangent',101,'UVMap','ByPolygonVertex','Direct',Tangents=d(T[c]).ravel()); layer('Smoothing',102,'','ByPolygon','Direct',Smoothing=np.ones(len(F),np.int32))
    cu,ci=np.unique(col,axis=0,return_inverse=True); layer('Color',101,'Col','ByPolygonVertex','IndexToDirect',Colors=d(cu).ravel(),ColorIndex=i4(ci.reshape(-1)[c])); uu,ui=np.unique(uv,axis=0,return_inverse=True); layer('UV',101,'UVMap','ByPolygonVertex','IndexToDirect',UV=d(uu).ravel(),UVIndex=i4(ui.reshape(-1)[c]))
    layer('Material',101,'','ByPolygon','IndexToDirect',Materials=i4(np.concatenate([np.full(len(p['f']),i) for i,(_,p) in enumerate(parts)]))); y=G.add('Layer',0); y.add('Version',100)
    for k in('Normal','Binormal','Tangent','Smoothing','Color','UV','Material'): e=y.add('LayerElement'); e.add('Type','LayerElement'+k); e.add('TypedIndex',0)
    def model(i,n,kind,at): m=O.add('Model',i,n+'\0\1Model',kind); m.add('Version',232); m.props(('InheritType','enum','','',1),('DefaultAttributeIndex','int','Integer','',0),('Lcl Translation','Lcl Translation','','A',*[float(x) for x in at]),('Lcl Rotation','Lcl Rotation','','A',0.,0.,0.),('Lcl Scaling','Lcl Scaling','','A',1.,1.,1.)); m.add('MultiLayer',0); m.add('MultiTake',0); m.add('Shading',Sign(b'T')); m.add('Culling','CullingOff')
    at={b:np.round(np.asarray(rest[b])*AXES*2048)/2048 for b in bones}; mi={b:uid() for b in bones}
    for b in bones: model(mi[b],b,'LimbNode',at[b]-(at[parent[b]] if parent[b] else 0)); a=uid(); n=O.add('NodeAttribute',a,b+'\0\1NodeAttribute','LimbNode'); n.props(real('Size',1)); n.add('TypeFlags','Skeleton'); link(a,mi[b]); link(mi[b],mi[parent[b]] if parent[b] else Big(0))
    me=uid(); model(me,name,'Mesh',(0,0,0)); link(me,Big(0)); link(ge,me)
    for s,_ in parts: a=uid(); m=O.add('Material',a,s+'\0\1Material',''); m.add('Version',102); m.add('ShadingModel','phong'); m.add('MultiLayer',0); m.props(('DiffuseColor','Color','','A',.8,.8,.8),('SpecularColor','Color','','A',.2,.2,.2)); link(a,me)
    sk=uid(); s=O.add('Deformer',sk,name+'\0\1Deformer','Skin'); s.add('Version',101); s.add('Link_DeformAcuracy',50.); link(sk,ge); Iu,Qu=I[first_of],Q[first_of]
    for k,b in enumerate(bones):
        a=uid(); q=O.add('Deformer',a,b+'\0\1SubDeformer','Cluster'); q.add('Version',100); q.add('UserData','',''); r,c_=np.nonzero((Iu==k)&(Qu>0))
        if len(r): q.add('Indexes',i4(r)); q.add('Weights',d(Qu[r,c_]))
        q.add('Transform',shift(-at[b])); q.add('TransformLink',shift(at[b])); link(a,sk); link(mi[b],a)
    p=O.add('Pose',uid(),name+'\0\1Pose','BindPose'); p.add('Type','BindPose'); p.add('Version',100); p.add('NbPoseNodes',nb+1)
    for i,t in [(me,(0,0,0))]+[(mi[b],at[b]) for b in bones]: n=p.add('PoseNode'); n.add('Node',i); n.add('Matrix',shift(t))
    C=R.add('Connections'); [C.add('C','OO',a,b) for a,b in L]; return save(path,R)
def prove(path):
    """reads a file back: names, places of the bones, slots, points in person space, weights. Everything that has to fit together is checked"""
    R=load(path); O=R['Objects']; ids={}; [ids.__setitem__(n.p[0],n) for n in O.kids]; up={}; [up.setdefault(c.p[1],[]).append(c.p[2]) for c in R['Connections'].kids]; nm=lambda n:n.p[1].split('\0')[0]; tr=lambda n:np.array([r.p[4:7] for r in n['Properties70'].kids if r.p[0]=='Lcl Translation'][0]); B={}; par={}
    def place(i): n=ids[i]; q=[u for u in up.get(i,[]) if u in ids and ids[u].name=='Model']; return tr(n)+(place(q[0]) if q else 0)
    for i,n in ids.items():
        if n.name=='Model' and n.p[2]=='LimbNode': B[nm(n)]=place(i)/AXES; q=[u for u in up[i] if u in ids and ids[u].name=='Model']; par[nm(n)]=nm(ids[q[0]]) if q else None
    g=[n for n in O.kids if n.name=='Geometry'][0]; V=g['Vertices'].p[0].reshape(-1,3)/AXES; F=g['PolygonVertexIndex'].p[0].reshape(-1,3).copy(); F[:,2]=~F[:,2]; m=g['LayerElementMaterial']['Materials'].p[0]; mats=[nm(ids[c.p[1]]) for c in R['Connections'].kids if c.p[1] in ids and ids[c.p[1]].name=='Material']; w=np.zeros(len(V)); cnt=np.zeros(len(V),int); bind=0.
    for n in O.kids:
        if n.name=='Deformer' and n.p[2]=='Cluster':
            bind=max(bind,np.abs(n['TransformLink'].p[0].reshape(4,4)[3,:3]/AXES-B[nm(n)]).max())
            if n.find('Indexes'): np.add.at(w,n['Indexes'].p[0],n['Weights'].p[0]); np.add.at(cnt,n['Indexes'].p[0],1)
    N=g['LayerElementNormal']['Normals'].p[0].reshape(-1,3,3)/np.sign(AXES); q=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); same=float(((N.mean(1)*q).sum(1)>0).mean()); meshes=[nm(n) for n in O.kids if n.name=='Model' and n.p[2]=='Mesh']
    return dict(mesh=meshes,bones=B,parent=par,points=len(V),triangles=len(F),slots={mats[i]:int((m==i).sum()) for i in range(len(mats))},v=V,f=F,weight=(float(w.min()),float(w.max())),most=int(cnt.max()),bind=bind,outward=same)
