import json,sys,numpy as np; T='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/'
sys.dont_write_bytecode=True; sys.path.insert(0,T+'tool'); import hl_graph
def used(lib):
    G,_=hl_graph.load([lib]); need={}
    for v in G.values():
        for l,m,g in v:
            s=set()
            for n in g.nodes:
                if n['t']=='Attribute': s.add(n['opt']['attribute_name'])
                if n['t']=='UVMap': s.add(n['opt'].get('uv_map') or 'UV')
                if n['t']=='VertexColor': s.add(n['opt'].get('layer_name') or 'Col')
                if n['t'] in('TexCoord',) and any(x[1]=='l' and g.nodes[x[2]] is n and x[3]=='UV' for q in g.nodes for x in q['i'].values()): s.add('UV')
                if n['t']=='NormalMap' or (n['t']=='TexImage' and n['i']['Vector'][1]!='l'): s.add('UV')
            need[m]=s
    return need
for lib in sys.argv[1:]:
    N=used(lib); I=json.load(open(T+'raw/'+lib+'/index.json')); R={}; comb={}
    for key,m in I['meshes'].items():
        if not m: continue
        want=set().union(*[N.get(x,set()) for x in m['mats'] if x]) if m['mats'] else set(); z=None; uvs=[a for a,d,t in m['layers'] if t=='FLOAT2']
        for j,(a,d,t) in enumerate(m['layers']):
            if a in want or (t=='FLOAT2' and ('UV' in want or a in want)):
                z=z or np.load(T+'raw/'+lib+'/'+m['file']); x=z['a_%d'%j].astype(np.float64); x=x.reshape(len(x),-1); r=R.setdefault((a,d,t),[9e9,-9e9,0,0]); r[0]=min(r[0],x.min()); r[1]=max(r[1],x.max()); r[2]+=1; r[3]=max(r[3],float(np.abs(x-np.round(x)).max()))
        miss=sorted(want-{a for a,_,_ in m['layers']}-{'UV'}); k=(tuple(sorted(want)),len(uvs),tuple(miss)); comb[k]=comb.get(k,0)+1
    print('==',lib); [print('  layer',k,'from %.3f to %.3f, meshes %d, farthest from whole numbers %.3f'%tuple(v)) for k,v in sorted(R.items())]; [print('  needs',k[0],'uv layers',k[1],'not in the mesh',k[2],':',n,'meshes') for k,n in sorted(comb.items(),key=lambda x:-x[1])[:12]]
