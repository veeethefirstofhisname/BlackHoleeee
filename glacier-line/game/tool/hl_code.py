"""puts the parts of a material together: the text of the Custom node for Unreal, and the same text for the test program"""
import re,hl_lib
GEO=dict(P='V',N='V',UV='2',PW='V',NW='V',RND='F',OCOL='C',BF='F',VW='V',V='V',VD='F',TX='V',TY='V'); HL={'F':'float','C':'float3','V':'float3','2':'float2','4':'float4'}
def san(a): return re.sub('[^A-Za-z0-9]','_',a)
def inputs(g):
    """what the node needs from outside: (name, kind, where it comes from)"""
    out=[(n,GEO[n],('geo',n)) for n in GEO if n in g.geo]; t='\n'.join(g.code)+str(g.S)+str(g.probes)
    for a,ks in sorted(g.attr.items()):
        n='at_'+san(a)
        if re.search(r'(?<!fac_)\b%s\b'%n,t): out.append((n,'V',('attr',a,'V')))
        if re.search(r'\bfac_%s\b'%n,t): out.append(('fac_'+n,'F',('attr',a,'F')))
    for n,(ty,_) in g.par.items(): out.append((n,ty,('par',n)))
    return out
TOK=re.compile(r'\bGL_(FW|DX|DY|TEX|S|SPEC)\b')
FIXED={'fac_at_sid','fac_at_rnd','at_sid','at_rnd'}
def relief(lines,need):
    """text lines -> the same with every height computed at three points of the surface: here, one pixel along dX, one pixel along dY (names _x and _y). Nothing depends on neighbouring pixels any more"""
    L=[]; ID=re.compile(r'(?<![\w.])[A-Za-z_]\w*')
    for l in lines:                                                                     # 'type name=expression;' and every GL_FW on a line of its own
        ty,n,e=re.fullmatch(r'(float[234]?) (\w+)=(.*);',l,re.S).groups(); k=0
        while True:
            m=re.search(r'GL_FW\((\w+)\)',e)
            if not m or e==m[0]: break
            f='%sfw%d'%(n,k); k+=1; L.append(('float',f,m[0])); e=e.replace(m[0],f)
        L.append((ty,n,e))
    names={n for _,n,_ in L}; pos=lambda t:t in('PW','P','UV') or (t.startswith(('at_','fac_at_')) and t not in FIXED); mv=set(); dep={}
    for ty,n,e in L:
        i=set(ID.findall(e)); dep[n]={t for t in i if t in names or pos(t)}
        if not e.startswith(('GL_FW','bump(')) and any(pos(t) or t in mv for t in dep[n]): mv.add(n)
    want=set(); ext=set()
    def shift(n):
        if n in want or n not in mv: 
            if pos(n): ext.add(n)
            return
        want.add(n); [shift(t) for t in dep[n]]
    for ty,n,e in L:
        for m in re.finditer(r'GL_(?:FW|DX|DY)\((\w+)(?:\.xy)?\)',e):
            if m[1]!='PW' or not e.startswith('bump('): shift(m[1])
    mvx=lambda t:t in want or t in ext; out=[]; R=lambda e,q:ID.sub(lambda m:m[0]+q if mvx(m[0]) else m[0],e); d=lambda c,sw,q:'(%s_%s%s-%s%s)'%(c,q,sw,c,sw); gr=lambda c,sw:tuple('(%s*AN.%s+%s*AN.%s)'%(d(c,sw,'x'),u,d(c,sw,'y'),v) for u,v in('xy','zw'))
    for ty,n,e in L:
        m=re.fullmatch(r'GL_FW\((\w+)\)',e)
        if m: out.append('%s %s=%s;'%(ty,n,'FW(%s,%s)*MJ'%(d(m[1],'','x'),d(m[1],'','y')) if mvx(m[1]) else '0.0')); need.add('fw'); continue
        m=re.fullmatch(r'bump\((\w+),GL_DX\((\w+)\),GL_DY\(\2\),(.*),GL_DX\(PW\),GL_DY\(PW\)\)',e)
        if m: out.append('%s %s=%s;'%(ty,n,'bump(%s,%s,%s,%s,dX,dY)'%(m[1],d(m[2],'','x'),d(m[2],'','y'),m[3]) if mvx(m[2]) else m[1])); continue
        m=re.fullmatch(r'(box|flat)\((\w+),(GL_S\(\w+\)),(\w+)((?:\.xy)?),GL_DX\([^()]*\),GL_DY\([^()]*\)(.*)\)',e)
        if m:
            c,sw=m[4],m[5]; gx,gy=gr(c,sw)
            if n in want: need.add(m[1]+'3'); out.append('float4 %s_x,%s_y;%s %s=%s3(%s,%s,%s%s,%s,%s%s,%s,%s,%s_x,%s_y);'%(n,n,ty,n,m[1],m[2],m[3],c,sw,gx,gy,m[6],d(c,sw,'x'),d(c,sw,'y'),n,n))
            else: out.append('%s %s=%s(%s,%s,%s%s,%s,%s%s);'%(ty,n,m[1],m[2],m[3],c,sw,gx,gy,m[6]))
            continue
        assert 'GL_D' not in e and 'GL_FW' not in e,e
        out.append('%s %s=%s;'%(ty,n,e)); out+=['%s %s_%s=%s;'%(ty,n,q,R(e,'_'+q)) for q in 'xy'] if n in want else []
    return out,ext
def body(g,target):
    """library and code; the GL_ words mean something else in the test program than in Unreal"""
    m=dict(unreal=dict(TEX='TEX',SPEC='G.SPEC'),test=dict(FW='G.FW',DX='G.Z',DY='G.Z',TEX='TEX',SPEC='G.SPEC'))[target]; need=set(g.need); ext=set(); lines=g.code
    if target=='unreal': lines,ext=relief(lines,need); need.discard('fw')
    lib=hl_lib.library(need); code='\n'.join(lines)
    own={'unreal':'float FW(float3 a,float3 b){return sqrt(max(dot(a,a),dot(b,b)));}\nfloat4 TEX(Texture2D T,SamplerState S,float2 c,float2 dx,float2 dy){return T.SampleGrad(S,c,dx,dy);}',
         'test':'float FW(float3 p){return 0.0;}\nfloat Z(float p){return 0.0;}\nfloat2 Z(float2 p){return float2(0,0);}\nfloat3 Z(float3 p){return float3(0,0,0);}\nfloat4 TEX(Texture2D T,SamplerState S,float2 c,float2 dx,float2 dy){return T.SampleLevel(S,c,0);}'}[target]+'\nfloat SPEC(float i){float r=(i-1.0)/(i+1.0);return r*r/0.08;}'
    fn=[n for n in hl_lib.F]+['FW']; call=re.compile(r'(?<![\w.])(%s)\('%'|'.join(fn))
    def sub(t,inside): t=re.sub(r'GL_S\((\w+)\)',r'SS',t); t=TOK.sub(lambda x:m[x[1]].replace('G.','') if inside else m[x[1]],t); return t if inside else call.sub(r'G.\1(',t)
    g.ext=ext; return own+'\n'+sub(lib,True),sub(code,False),lambda e:sub(e,False)
# ---- the text of the Custom node itself. What comes in has the axes and units of Unreal (centimetres, Y the other way), what goes out too
CH=dict(lane=(0,),quay=(1,),a=(2,),rock=(2,),c=(2,),la=(2,),tip=(2,),h=(2,),snow=(2,),sid=(3,),gravel=(3,),rnd=(3,),rib=(3,),tone=(4,),mead=(4,),foam=(4,),bed=(4,),cr=(5,),path=(5,),dep=(5,),wood=(5,),cav=(6,),edge=(6,),bare=(6,),spd=(6,),wet=(7,),green=(7,),lake=(7,),tc=(3,4,5),Attribute=(3,4,5),flow=(2,3),UVMap=(0,1),UVTex=(0,1),UV=(0,1))
RAW=dict(WP=3,WR=3,LP=3,WN=3,LN=3,TW=3,BW=3,MX=3,MY=3,MZ=3,OP=3,Side=1,PixelAngle=1,UV0=2,UV1=2,UV2=2,UV3=2)
# world place, place seen from the camera, place in the model, direction of the surface (world, model), the two directions of the picture coordinates (world), the three axes of the world seen from the model, foot of the model, front or back, angle of one pixel, coordinates
OUTS=dict(metal=('Metallic',1),rough=('Roughness',1),spec=('Specular',1),nrm=('NormalWS',3),emis=('Emissive',3),alpha=('Opacity',1),trans=('Through',3),coat=('Coat',1),coatr=('CoatRoughness',1),coatn=('CoatNormalWS',3))
PIVOT=dict(via=(32.,96.,256.),cliff=(32.,96.,256.),lakeside=(-128.,2240.,0.))          # the middle point that all parts of one place share: small numbers stay exact
WORLD=set('ground_game far_game road bed_game crag crag_cut ashlar_game coping_game mortar_game lining_stone lining_game tunnel_rock concrete'.split())      # of the library game: patterns that run on from one model into the next, and walls made of many copies of a few pieces
def runs_on(l,m): return l in('x_land','water','water_game') or l=='game' and m in WORLD or l=='cliff' and m.startswith('limestone') or l=='plants' and m in('blade','lawn_blade')          # the old cliff goes on in the new crags; the meadow has patches of colour some metres wide. Never for a thing that moves: the pattern would swim over it
def ch(k): return '(1.0-UV0.y)' if k==1 else 'UV%d.%s'%(k//2,'xy'[k%2])          # the first set lies upside down in the file, as Unreal wants it
def node(g,sampler='Material.Wrap_WorldGroupSettings'):
    """(text, raw inputs, parameters, textures, outputs). The first value the text returns is the colour"""
    ins=inputs(g); lib,code,sub=body(g,'unreal'); names={n for n,_,_ in ins}; pre=[]; raw=set(); E=g.S; t=lib+'\n'+code
    full=code+' '+' '.join(str(x) for x in E.values()); has=lambda w:re.search(r'\b%s\b'%w,full) is not None
    def need(*r): raw.update(r)
    # places far from the middle of the world are too coarse for fine grain: single things use the place in their own model (all parts of the bridge share one middle), only what is made of many pieces needs the real one
    far=any(runs_on(l,m) for l,m,_ in g.m); z0=PIVOT.get(g.m[0][0],(0,0,0))[2]
    if 'PW' in names: need('WP' if far else 'LP'); pre.append('float3 PW=%s*float3(0.01,-0.01,0.01);'%('WP' if far else 'LP'))
    if z0 and not far: code=re.sub(r'(float3 n\d+v)=PW;',r'\1=PW+float3(%.1f,%.1f,%.1f);'%PIVOT[g.m[0][0]],code); code=code.replace('distance(PW,','distance(PW+float3(%.1f,%.1f,%.1f),'%PIVOT[g.m[0][0]])
    code=re.sub(r'\((fac_at_sid)\*(1\.37|0\.73|0\.41)\)',lambda m:'(frac(%s*%.6f)*31.0)'%(m[1],float(m[2])/31.),code)              # stone numbers go up to 16000: a shift of 31 m at most is enough
    if 'P' in names: need('LP'); pre.append('float3 P=LP*float3(0.01,-0.01,0.01);')
    need('WN','Side'); pre.append('float3 NW=normalize(WN*float3(1,-1,1))*Side;')
    if 'N' in names: need('LN'); pre.append('float3 N=normalize(LN*float3(1,-1,1))*Side;')
    need('WR'); pre.append('float3 PR=WR*float3(0.01,-0.01,0.01);float dist=length(PR);float3 VW=-PR/max(dist,0.000001);')
    if 'BF' in names: pre.append('float BF=Side<0.0?1.0:0.0;')
    if 'VD' in names: pre.append('float VD=dist;')
    if 'RND' in names: need('OP'); pre.append('float3 rq=frac(OP*float3(0.0010731,0.0011369,0.0009787)+0.137);rq+=dot(rq,rq.yzx+33.33);float RND=frac((rq.x+rq.y)*rq.z);')
    if 'OCOL' in names: pre.append('float3 OCOL=Tint;')
    ext=g.ext
    if 'UV' in names or 'TX' in names: need('UV0'); pre.append('float2 UV=float2(UV0.x,1.0-UV0.y);')
    if 'TX' in names: need('TW','BW'); pre.append('float3 TX=normalize(TW*float3(1,-1,1)),TY=normalize(BW*float3(1,-1,1));')
    if re.search(r'\b(dX|MJ|AN)\b',code) or ext:                                       # one step along the surface as large as a pixel, in two directions, and the shape of the pixel on the surface
        need('PixelAngle'); pre.append('float px=max(dist*PixelAngle,0.00005);float3 t1=normalize(cross(NW,abs(NW.z)<0.9?float3(0,0,1):float3(1,0,0)));float3 t2=cross(NW,t1);float3 dX=t1*px,dY=t2*px;float cs=max(abs(dot(NW,VW)),0.0625);float MJ=rsqrt(cs);float4 AN=float4(1,0,0,1);float3 a1=cross(NW,VW);if(dot(a1,a1)>0.0001){a1=normalize(a1);float3 a2=cross(NW,a1)/cs;AN=float4(dot(a1,t1),dot(a1,t2),dot(a2,t1),dot(a2,t2));}')
    for q in('PW','P'):                                                               # a step along the surface, seen from the model if the place is one in the model
        if q in ext: own=q=='P' or not far; own and need('MX','MY','MZ'); pre.append('float3 %s;'%','.join('%s_%s=%s+%s'%(q,s.lower(),q,('(MX*d%s.x-MY*d%s.y+MZ*d%s.z)*float3(1,-1,1)'%(s,s,s)) if own else 'd'+s) for s in 'XY'))
    late=[]
    if any(t not in('PW','P') for t in ext): late.append('float3 e1=DDX(PR),e2=DDY(PR);float g11=dot(e1,e1),g12=dot(e1,e2),g22=dot(e2,e2);float gd=g11*g22-g12*g12;gd=gd>1e-22?1.0/gd:0.0;float4 GQ=float4(dot(dX,e1)*g22-dot(dX,e2)*g12,dot(dX,e2)*g11-dot(dX,e1)*g12,dot(dY,e1)*g22-dot(dY,e2)*g12,dot(dY,e2)*g11-dot(dY,e1)*g12)*gd;')
    if 'UV' in ext: late.append('float2 UV_x=UV+DDX(UV)*GQ.x+DDY(UV)*GQ.y,UV_y=UV+DDX(UV)*GQ.z+DDY(UV)*GQ.w;')
    for n,ty,src in ins:
        if src[0]!='attr': continue
        c=CH.get(src[1]) or (2,); need(*['UV%d'%(k//2) for k in c]); v=[ch(k) for k in c]
        if src[1] in('UVMap','UVTex','UV'): v=['UV0.x','(1.0-UV0.y)','0.0']
        if ty=='F': pre.append('float %s=%s;'%(n,v[0] if len(c)==1 else '(%s)/3.0'%'+'.join((v+['0.0'])[:3])))
        else: pre.append('float3 %s=%s;'%(n,'(float3)(%s)'%v[0] if len(c)==1 else 'float3(%s)'%','.join((v+['0.0'])[:3])))
    for n,ty,src in ins:
        if src[0]=='attr' and n in ext: t_=HL[ty]; late.append('%s %s_x=%s+DDX(%s)*GQ.x+DDY(%s)*GQ.y,%s_y=%s+DDX(%s)*GQ.z+DDY(%s)*GQ.w;'%(t_,n,n,n,n,n,n,n,n))
    pre+=late; out=[]
    for k,(n,w) in OUTS.items():
        if k in E and not (k in('emis','trans','coat','coatr','coatn') and re.fullmatch(r'0\.0|float3\(0,0,0\)',str(E[k]))): e=sub(E[k]); out.append((n,w)); code+='\n%s=%s;'%(n,'normalize(%s)*float3(1,-1,1)'%e if n.endswith('WS') else e)
    code+='\nreturn %s;'%sub(E['base']); t='struct GL{\n%s\n};\nGL G;\nSamplerState SS=%s;\n%s\n%s'%(lib,sampler,'\n'.join(pre),code)
    return t,[r for r in RAW if r in raw],[(n,ty) for n,(ty,_) in g.par.items()]+([('Tint','C')] if 'OCOL' in names else []),[t_[0] for t_ in g.tex],out
