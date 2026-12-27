"""reads the lists of the materials, flattens node groups and gives every material a fixed order of its nodes, so that equal builds can share one Unreal material"""
import json,hashlib,glob,os
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/'; LIBS=['via','cliff','x_land','houses','village','loco','coach','cars','trees','broad','plants','props','table','fore','water','game']; LIBS+=sorted(os.path.basename(p)[:-5] for p in glob.glob(B+'inv/st_*.json'))          # st_...: the places of the story, one library for each
SKIP={'t','i','o','image','ramp','val','active','is_active_output','target','group','socket_idname'}
class Graph:
    """nodes: list of dict(t, opt, i={socket:(value) or (node index, output)}, image, ramp, val), 0 is the output"""
    def __init__(s,D,mat):
        s.D=D; s.nodes=[]; s.index={}; ns=D['materials'][mat]['nodes']; o=[n for n,d in ns.items() if d['t']=='ShaderNodeOutputMaterial' and d.get('active')] or [n for n,d in ns.items() if d['t']=='ShaderNodeOutputMaterial']
        s.visit((ns,None,None),o[0])
    def follow(s,ctx,l):
        """the real source behind a link: through reroutes, into groups and out of them"""
        ns,up,gn=ctx; n,sock=l; d=ns[n]
        if d['t']=='NodeReroute':
            v=d['i']['Input']; return s.follow(ctx,v['l']) if 'l' in v else ('v',v.get('v'))
        if d['t']=='ShaderNodeGroup':
            g=s.D['groups'][d['group']]; o=next(k for k,x in g.items() if x['t']=='NodeGroupOutput' and x.get('is_active_output')); v=g[o]['i'][sock]; c=(g,ctx,n); return s.follow(c,v['l']) if 'l' in v else ('v',v.get('v'))
        if d['t']=='NodeGroupInput':
            v=up[0][gn]['i'][sock]; return s.follow(up,v['l']) if 'l' in v else ('v',v.get('v'))
        if d.get('mute'): raise ValueError('muted node '+n)
        return ('n',ctx,n,sock)
    def path(s,ctx): return () if ctx[1] is None else s.path(ctx[1])+(ctx[2],)
    def visit(s,ctx,n):
        k=s.path(ctx)+(n,)
        if k in s.index: return s.index[k]
        d=ctx[0][n]; i=len(s.nodes); s.index[k]=i; q=dict(t=d['t'].replace('ShaderNode',''),name=n,path=k,opt={a:b for a,b in d.items() if a not in SKIP},i={},image=d.get('image'),ramp=d.get('ramp'),val=d.get('val')); s.nodes.append(q)
        for key,v in sorted(d['i'].items()):
            if q['t']=='OutputMaterial' and key!='Surface': continue
            if 'l' in v:
                r=s.follow(ctx,v['l']); q['i'][key]=(v['n'],'v',r[1]) if r[0]=='v' else (v['n'],'l',s.visit(r[1],r[2]),r[3])
            else: q['i'][key]=(v['n'],'v',v.get('v'))
        return i
    def shape(s):
        L=[(n['t'],sorted((a,str(b)) for a,b in n['opt'].items() if a not in('projection_blend',)),[(k,v[2:] if v[1]=='l' else '#') for k,v in sorted(n['i'].items())],(len(n['ramp']['stops']),n['ramp']['mode']) if n['ramp'] else None,bool(n['image'])) for n in s.nodes]
        return hashlib.md5(json.dumps(L).encode()).hexdigest()[:8]
def load(libs=LIBS):
    """{shape: [(library, material, Graph)]}"""
    G={}; Ds={}
    for l in libs:
        D=Ds[l]=json.load(open(B+'inv/'+l+'.json'))
        for m,v in D['materials'].items():
            if v['nodes'] and v['used']: g=Graph(D,m); G.setdefault(g.shape(),[]).append((l,m,g))
    return G,Ds
if __name__=='__main__':
    G,_=load(); print('materials',sum(map(len,G.values())),'builds',len(G),'nodes in the largest',max(len(v[0][2].nodes) for v in G.values()))
