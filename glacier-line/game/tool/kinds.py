import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/game/tool')
import hl_gen,re
L,_=hl_gen.build(); isnum=lambda e:bool(re.fullmatch(r'-?[\d.e-]+',str(e)))
for g in L:
    S=g.S; f=[k+('='+S[k] if isnum(S[k]) else '') for k in('alpha','trans','coat','emis','glass','sheen','sss','metal') if k in S and S[k] not in('1.0' if k=='alpha' else '0.0',)]
    if f!=[] : print(len(g.m),g.name,'|',' '.join(f),'|',' '.join(sorted({m[0]+':'+m[1] for m in g.m}))[:230])
print('plain:',' '.join('%s(%d)'%(g.name,len(g.m)) for g in L if not any(k in g.S for k in('trans','coat','emis','glass','sheen','sss')) and g.S['alpha']=='1.0'))
