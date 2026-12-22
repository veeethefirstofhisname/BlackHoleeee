"""checks import_glacier_line.py against the public description of Unreal's Python interface (read as text, never imported)"""
import ast,re,sys
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/'; T=open(B+'dl/uestub/x/unreal/unreal.py',encoding='utf-8',errors='replace').read(); print('interface',len(T)//1024,'KB')
T=T.lstrip('\ufeff'); C={}; top=set(); cur=None                      # line by line: parsing 25 MB as a tree would take gigabytes
for l in T.split('\n'):
    if l.startswith('class '):
        k=re.match(r'class (\w+)\s*(?:\(([^)]*)\))?',l); cur=C.setdefault(k[1],dict(bases=[b.strip() for b in (k[2] or '').split(',') if b.strip()],m={},props=set(),sig={})); top.add(k[1])
    elif l.startswith('def '): top.add(re.match(r'def (\w+)',l)[1]); cur=None
    elif cur is not None:
        k=re.match(r'    def (\w+)(\(.*)',l) or re.match(r'    (\w+)\s*[:=](.*)',l)
        if k: cur['m'].setdefault(k[1],k[2][:300])
        k=re.match(r'\s*-\s*``(\w+)``',l)
        if k: cur['props'].add(k[1])
def up(c):
    out=[]; st=[c]
    while st:
        x=st.pop(0)
        if x in C and x not in out: out.append(x); st+=[b.split('.')[-1] for b in C[x]['bases']]
    return out
def has(c,name): return any(name in C[x]['m'] for x in up(c))
def prop(c,name): return any(name in C[x]['props'] or name in C[x]['m'] for x in up(c))
S=open(B+'unreal/import_glacier_line.py').read(); A=ast.parse(S); bad=[]; n=0
for q in ast.walk(A):
    if isinstance(q,ast.Attribute) and isinstance(q.value,ast.Name) and q.value.id=='unreal':
        n+=1
        if q.attr not in top: bad.append(('missing',q.attr,q.lineno))
    if isinstance(q,ast.Attribute) and isinstance(q.value,ast.Attribute) and isinstance(q.value.value,ast.Name) and q.value.value.id=='unreal':
        n+=1; c=q.value.attr
        if c in C and not has(c,q.attr): bad.append(('no member',c+'.'+q.attr,q.lineno))
who=dict(tools='AssetTools',assets='EditorAssetLibrary',mel='MaterialEditingLibrary',actors='EditorActorSubsystem',levels='LevelEditorSubsystem',meshes='StaticMeshEditorSubsystem',seq='LevelSequence',m='Material',task='AssetImportTask',found='StaticMesh',settings='MeshNaniteSettings',c='DirectionalLightComponent',s='SkyLightComponent',f='ExponentialHeightFogComponent',post='PostProcessVolume',p='PostProcessSettings',a='Actor',section='MovieScene3DTransformSection',kind='FoliageType_InstancedStaticMesh',sun='DirectionalLight')
for q in ast.walk(A):
    if isinstance(q,ast.Call) and isinstance(q.func,ast.Attribute) and isinstance(q.func.value,ast.Name) and q.func.value.id in who:
        c=who[q.func.value.id]; f=q.func.attr; n+=1
        if q.func.value.id=='task' and f in('make_dialog','enter_progress_frame'): c='ScopedSlowTask'
        if f in('append',): continue
        if not has(c,f): bad.append(('no method',c+'.'+f,q.lineno)); continue
        if f in('set_editor_property','get_editor_property') and q.args and isinstance(q.args[0],ast.Constant):
            k=q.args[0].value
            if not prop(c,k): bad.append(('no property',c+'.'+k,q.lineno))
print('names checked',n,'problems',len(bad)); [print('  ',b) for b in bad]
if len(sys.argv)>1:
    for w in sys.argv[1:]:
        c,_,f=w.partition('.')
        for x in up(c):
            if f in C[x]['m']: print(w,'->',x,C[x]['m'][f]); break
        else: print(w,'not there; like:',[z for x in up(c) for z in C[x]['m'] if f[:6] in z][:12],[z for x in up(c) for z in C[x]['props'] if f[:6] in z][:12])
