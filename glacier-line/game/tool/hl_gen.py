"""a material graph from Blender -> shader code for one Unreal material. Numbers and pictures that differ between materials of the same build become parameters"""
import hl_graph,hl_lib,json,math,re
lum=lambda v:v if not isinstance(v,(list,tuple)) else .2126729*v[0]+.7151522*v[1]+.0721750*v[2]
def num(x):
    x=float(x); r=repr(round(x,7)); return r if '.' in r or 'e' in r else r+'.0'
def lit(v): return num(v) if not isinstance(v,(list,tuple)) else 'float3(%s)'%','.join(num(x) for x in v[:3])
class Gen:
    def __init__(s,members,name):
        s.m=members; s.g=members[0][2]; s.N=s.g.nodes; s.name=name; s.code=[]; s.memo={}; s.need=set(); s.par={}; s.tex=[]; s.geo=set(); s.attr={}; s.probes=[]
    # ---- numbers
    def shared(s,vals,name,ty):
        """equal for all members: part of the code. Otherwise a parameter with one value for each member"""
        def cv(v):
            if v is None: v=0.
            if isinstance(v,bool): v=float(v)
            if ty=='F': return float(lum(v))
            return [float(x) for x in v[:3]] if isinstance(v,(list,tuple)) else [float(v)]*3
        v=[cv(x) for x in vals]
        if all(x==v[0] for x in v): return lit(v[0])
        s.par[name]=(ty,v); return name
    def const(s,i,key,ty): return s.shared([m[2].nodes[i]['i'][key][2] for m in s.m],'p%d_%s'%(i,re.sub('[^A-Za-z0-9]','',key)),ty)
    def value(s,i,key):
        v=[m[2].nodes[i]['i'][key][2] for m in s.m]; return v[0] if all(x==v[0] for x in v) else None
    def inp(s,i,key,ty):
        q=s.N[i]['i'].get(key)
        if q is None: raise KeyError((s.N[i]['t'],key))
        if q[1]=='v': return s.const(i,key,ty)
        e,t=s.out(q[2],q[3]); return s.conv(e,t,ty)
    def conv(s,e,t,ty):
        if t==ty or (t in'CV' and ty in'CV'): return e
        if ty=='F':
            if t=='C': s.need.add('lum'); return 'lum(%s)'%e
            return 'dot(%s,float3(0.3333333,0.3333333,0.3333333))'%e
        return '((float3)(%s))'%e
    def linked(s,i,key): q=s.N[i]['i'].get(key); return bool(q) and q[1]=='l'
    def let(s,i,suffix,ty,e): n='n%d%s'%(i,suffix); s.code.append('%s %s=%s;'%({'F':'float','C':'float3','V':'float3','4':'float4'}[ty],n,e)); return n
    # ---- nodes
    def out(s,i,sock):
        k=(i,sock)
        if k not in s.memo: s.memo[k]=getattr(s,'n_'+s.N[i]['t'])(i,sock)
        return s.memo[k]
    def geom(s,n): s.geo.add(n); return n
    def attribute(s,n,sock):
        """layers of the model: named colours, masks and picture coordinates"""
        s.attr.setdefault(n,set()).add({'Fac':'F','Alpha':'F'}.get(sock,'V')); return ('at_%s'%re.sub('[^A-Za-z0-9]','_',n)),'V'
    def n_TexCoord(s,i,k): return (s.geom('P'),'V') if k=='Object' else ('float3(%s,0.0)'%s.geom('UV'),'V')
    def n_UVMap(s,i,k): u=s.N[i]['opt'].get('uv_map'); return ('float3(%s,0.0)'%s.geom('UV'),'V') if not u else s.attribute(u,'Vector')
    def n_Attribute(s,i,k):
        e,t=s.attribute(s.N[i]['opt']['attribute_name'],k); return (e,'V') if k in('Vector','Color') else (s.fac(s.N[i]['opt']['attribute_name'],e),'F')
    def fac(s,n,e): return 'fac_'+e        # one number of a layer; a colour layer gives its brightness, a vector its mean, a number itself: the frame around the code decides
    def n_VertexColor(s,i,k): return s.attribute(s.N[i]['opt'].get('layer_name') or 'Col',k)
    def n_NewGeometry(s,i,k): g,t={'Position':('PW','V'),'Normal':('NW','V'),'True Normal':('NW','V'),'Backfacing':('BF','F'),'Incoming':('VW','V')}[k]; return s.geom(g),t
    def n_ObjectInfo(s,i,k): return (s.geom('RND'),'F') if k=='Random' else (s.geom('OCOL'),'C')
    def n_CameraData(s,i,k): return s.geom('VD'),'F'
    def n_LightPath(s,i,k): return '0.0','F'
    def n_RGB(s,i,k): return s.shared([m[2].nodes[i]['val'] for m in s.m],'p%d_rgb'%i,'C'),'C'
    def n_Value(s,i,k): return s.shared([m[2].nodes[i]['val'] for m in s.m],'p%d_val'%i,'F'),'F'
    def n_Mapping(s,i,k):
        v=s.inp(i,'Vector','V'); L,R,S=(s.value(i,a) for a in('Location','Rotation','Scale'))
        if R is None or any(s.linked(i,a) for a in('Location','Rotation','Scale')): raise ValueError('mapping with changing rotation')
        sc=s.const(i,'Scale','V'); lo=s.const(i,'Location','V'); e=v
        if S is None or any(abs(x-1)>1e-7 for x in S): e='%s*%s'%(e,num(S[0]) if S and S[0]==S[1]==S[2] else sc)
        if any(R):
            cx,cy,cz=map(math.cos,R); sx,sy,sz=map(math.sin,R); m=[[cy*cz,sy*sx*cz-cx*sz,sy*cx*cz+sx*sz],[cy*sz,sy*sx*sz+cx*cz,sy*cx*sz-sx*cz],[-sy,cy*sx,cy*cx]]; t=s.let(i,'r','V',e); e='float3(%s)'%','.join('dot(%s,%s)'%(t,lit(r)) for r in m)
        if L is None or any(L): e='%s+%s'%(e,lo)
        return s.let(i,'','V',e),'V'
    def n_TexNoise(s,i,k):
        o=s.N[i]['opt']; assert o['noise_dimensions']=='3D' and o['noise_type']=='FBM' and o['normalize'],o; assert s.value(i,'Lacunarity')==2 and s.value(i,'Distortion')==0
        s.need.add('fbm'); p=s.memo.get((i,'p'))
        if p is None: p=s.memo[(i,'p')]=s.let(i,'p','V','(%s)*%s'%(s.vec(i),s.inp(i,'Scale','F'))); s.memo[(i,'w')]=s.let(i,'w','F','GL_FW(%s)'%p)
        a=(s.inp(i,'Detail','F'),s.inp(i,'Roughness','F'),s.memo[(i,'w')])
        if (i,'f') not in s.memo: s.memo[(i,'f')]=s.let(i,'','F','fbm(%s,%s,%s,%s)'%(p,*a))
        f=s.memo[(i,'f')]
        if k in('Fac',): return f,'F'
        return s.let(i,'c','C','float3(%s,%s,%s)'%(f,*('fbm(%s+%s,%s,%s,%s)'%(p,lit(hl_lib.offset(q)),*a) for q in(3,4)))),'C'
    def vec(s,i):
        if s.linked(i,'Vector'): return s.inp(i,'Vector','V')
        return 'float3(%s,0.0)'%s.geom('UV') if s.N[i]['t']=='TexImage' else s.geom('P')
    def n_TexVoronoi(s,i,k):
        o=s.N[i]['opt']; assert o['voronoi_dimensions']=='3D' and o['distance'] in('EUCLIDEAN','CHEBYCHEV') and s.value(i,'Detail')==0 and not o['normalize'],o; p='(%s)*%s'%(s.vec(i),s.inp(i,'Scale','F')); r='saturate(%s)'%s.inp(i,'Randomness','F')
        if o['feature']=='DISTANCE_TO_EDGE': s.need.add('ved'); return s.let(i,'','F','ved(%s,%s)'%(p,r)),'F'
        f_='vf1' if o['distance']=='EUCLIDEAN' else 'vfc'; assert o['feature']=='F1'; s.need.add(f_)
        if (i,'v') not in s.memo: s.memo[(i,'v')]=s.let(i,'v','4','%s(%s,%s)'%(f_,p,r))
        return (s.memo[(i,'v')]+'.xyz','C') if k=='Color' else (s.memo[(i,'v')]+'.w','F')
    def n_TexWave(s,i,k):
        o=s.N[i]['opt']; assert o['wave_profile']=='SIN'; s.need.add('wave'); p=s.let(i,'p','V','((%s)*%s+0.000001)*0.999999'%(s.vec(i),s.inp(i,'Scale','F')))
        if o['wave_type']=='BANDS': n={'X':'%s.x*20.0','Y':'%s.y*20.0','Z':'%s.z*20.0','DIAGONAL':'dot(%s,float3(10,10,10))'}[o['bands_direction']]%p
        else: n='length(%s)*20.0'%({'X':'%s.yz','Y':'%s.xz','Z':'%s.xy','SPHERICAL':'%s'}[o['rings_direction']]%p)
        return s.let(i,'','F','wave(%s,%s,%s,%s,%s,%s,%s,GL_FW(%s))'%(n,p,*(s.inp(i,a,'F') for a in('Distortion','Detail','Detail Scale','Detail Roughness','Phase Offset')),p)),'F'
    def n_TexImage(s,i,k):
        o=s.N[i]['opt']; assert o['extension']=='REPEAT',o
        if (i,'t') not in s.memo:
            T='T%d'%len(s.tex); s.tex.append((T,i,[m[2].nodes[i]['image'] for m in s.m])); c=s.let(i,'c','V',s.vec(i))
            if o['projection']=='BOX':
                b=[m[2].nodes[i]['opt']['projection_blend'] for m in s.m]; s.need.add('box'); s.memo[(i,'t')]=s.let(i,'t','4','box(%s,GL_S(%s),%s,GL_DX(%s),GL_DY(%s),%s,%s)'%(T,T,c,c,c,s.geom('N'),s.shared(b,'p%d_blend'%i,'F')))
            else: assert o['projection']=='FLAT'; s.need.add('flat'); s.memo[(i,'t')]=s.let(i,'t','4','flat(%s,GL_S(%s),%s.xy,GL_DX(%s.xy),GL_DY(%s.xy))'%(T,T,c,c,c))
        return (s.memo[(i,'t')]+'.xyz','C') if k=='Color' else (s.memo[(i,'t')]+'.w','F')
    def n_ValToRGB(s,i,k):
        r=[m[2].nodes[i]['ramp'] for m in s.m]; n=len(r[0]['stops']); mode=r[0]['mode']; assert mode in('LINEAR','CONSTANT') and k=='Color'; x=s.let(i,'x','F','saturate(%s)'%s.inp(i,'Fac','F'))
        grey=all(abs(c[0]-c[1])<1e-6 and abs(c[1]-c[2])<1e-6 for q in r for _,c in q['stops']); ty='F' if grey else 'C'
        P=[s.shared([q['stops'][j][0] for q in r],'p%d_at%d'%(i,j),'F') for j in range(n)]; C=[s.shared([q['stops'][j][1][0] if grey else q['stops'][j][1] for q in r],'p%d_c%d'%(i,j),ty) for j in range(n)]; e=C[0]
        for j in range(1,n):
            if mode=='CONSTANT': e='(%s>=%s?%s:%s)'%(x,P[j],C[j],e)
            else: e='lerp(%s,%s,saturate((%s-%s)/max(%s-%s,0.000001)))'%(e,C[j],x,P[j-1],P[j],P[j-1])
        return s.let(i,'',ty,e),ty
    def n_Math(s,i,k):
        o=s.N[i]['opt']['operation']; a=s.inp(i,'Value','F'); b=s.inp(i,'Value_001','F') if 'Value_001' in s.N[i]['i'] else None
        e={'ADD':'(%s+%s)','SUBTRACT':'(%s-%s)','MULTIPLY':'(%s*%s)','MAXIMUM':'max(%s,%s)','MINIMUM':'min(%s,%s)','LESS_THAN':'(%s<%s?1.0:0.0)','GREATER_THAN':'(%s>%s?1.0:0.0)','POWER':'pow(max(%s,0.0),%s)'}.get(o)
        if e: e=e%(a,'(%s)'%b if b.startswith('-') else b)                      # z-(-0.25): two signs in a row are something else in a shader
        elif o=='DIVIDE': d=s.let(i,'d','F',b); e='(%s!=0.0?%s/%s:0.0)'%(d,a,d)
        elif o=='ABSOLUTE': e='abs(%s)'%a
        elif o=='FRACT': e='frac(%s)'%a
        else: raise ValueError(o)
        return s.let(i,'','F','saturate(%s)'%e if s.N[i]['opt'].get('use_clamp') else e),'F'
    def n_VectorMath(s,i,k):
        o=s.N[i]['opt']['operation']; a=s.inp(i,'Vector','V'); b=s.inp(i,'Vector_001','V') if 'Vector_001' in s.N[i]['i'] else None
        if o=='DISTANCE': return s.let(i,'','F','distance(%s,%s)'%(a,b)),'F'
        if o=='DOT_PRODUCT': return s.let(i,'','F','dot(%s,%s)'%(a,b)),'F'
        if o=='SCALE': return s.let(i,'','V','(%s)*%s'%(a,s.inp(i,'Scale','F'))),'V'
        return s.let(i,'','V',{'ADD':'%s+%s','SUBTRACT':'%s-%s','MULTIPLY':'%s*%s'}[o]%(a,'(%s)'%b if b.startswith('-') else b) if o!='NORMALIZE' else 'normalize(%s)'%a),'V'
    def n_CombineXYZ(s,i,k): return s.let(i,'','V','float3(%s,%s,%s)'%tuple(s.inp(i,a,'F') for a in'XYZ')),'V'
    def n_SeparateXYZ(s,i,k):
        if (i,'v') not in s.memo: s.memo[(i,'v')]=s.let(i,'v','V',s.inp(i,'Vector','V'))
        return s.memo[(i,'v')]+'.'+k.lower(),'F'
    def n_SeparateColor(s,i,k):
        assert s.N[i]['opt']['mode']=='RGB'
        if (i,'v') not in s.memo: s.memo[(i,'v')]=s.let(i,'v','C',s.inp(i,'Color','C'))
        return s.memo[(i,'v')]+'.'+{'Red':'x','Green':'y','Blue':'z'}[k],'F'
    def n_RGBToBW(s,i,k): s.need.add('lum'); return s.let(i,'','F','lum(%s)'%s.inp(i,'Color','C')),'F'
    def n_HueSaturation(s,i,k): s.need.add('hsv'); return s.let(i,'','C','hsv(%s,%s,%s,%s,%s)'%(s.inp(i,'Color','C'),*(s.inp(i,a,'F') for a in('Hue','Saturation','Value','Fac')))),'C'
    def n_Mix(s,i,k):
        o=s.N[i]['opt']; assert o['data_type']=='RGBA' and o['clamp_factor'] and o['factor_mode']=='UNIFORM'; t='saturate(%s)'%s.inp(i,'Factor_Float','F'); a,b=s.inp(i,'A_Color','C'),s.inp(i,'B_Color','C')
        if o['blend_type']=='MIX': e='lerp(%s,%s,%s)'%(a,b,t)
        elif o['blend_type']=='MULTIPLY': a=s.let(i,'a','C',a); e='%s*lerp(float3(1,1,1),%s,%s)'%(a,b,t)
        elif o['blend_type']=='SOFT_LIGHT': s.need.add('soft'); e='soft(%s,%s,%s)'%(t,a,b)
        else: raise ValueError(o['blend_type'])
        return s.let(i,'','C','saturate(%s)'%e if o['clamp_result'] else e),'C'
    def n_Fresnel(s,i,k): s.need.add('fres'); e=s.let(i,'e','F','max(%s,0.00001)'%s.inp(i,'IOR','F')); return s.let(i,'','F','fres(dot(%s,%s),%s>0.5?1.0/%s:%s)'%(s.geom('VW'),s.normal(i),s.geom('BF'),e,e)),'F'
    def normal(s,i,key='Normal'): return s.out(s.N[i]['i'][key][2],s.N[i]['i'][key][3])[0] if s.linked(i,key) else s.geom('NW')
    def n_Bump(s,i,k):
        s.need.add('bump'); h=s.let(i,'h','F',s.inp(i,'Height','F')); st,d=s.inp(i,'Strength','F'),s.inp(i,'Distance','F'); s.probes.append((i,'Height','F',h)); P=s.geom('PW')
        if s.N[i]['opt'].get('invert'): d='-(%s)'%d
        return s.let(i,'','V','bump(%s,GL_DX(%s),GL_DY(%s),%s,%s,GL_DX(%s),GL_DY(%s))'%(s.normal(i),h,h,st,d,P,P)),'V'
    def n_NormalMap(s,i,k):
        assert s.N[i]['opt']['space']=='TANGENT'; s.need.add('nmap'); c=s.inp(i,'Color','C'); s.probes.append((i,'Color','C',c)); return s.let(i,'','V','nmap(%s,%s,%s,%s,%s)'%(c,s.inp(i,'Strength','F'),s.geom('TX'),s.geom('TY'),s.geom('NW'))),'V'
    # ---- light: every closure becomes the few numbers Unreal knows
    FIELDS=dict(base='C',metal='F',rough='F',spec='F',nrm='V',emis='C',alpha='F',trans='C',coat='F',coatr='F',coatn='V',sheen='F',glass='F',sss='F')
    def probe(s,i,key,ty,e):
        if s.linked(i,key): s.probes.append((i,key,ty,e))
        return e
    def surf(s,i):
        """{field: expression} for a closure; weight: how much of it is a real surface with roughness and normal"""
        n=s.N[i]; t=n['t']; g=lambda k,ty:s.probe(i,k,ty,s.inp(i,k,ty)); Z='float3(0,0,0)'
        if t=='BsdfPrincipled':
            ior=s.inp(i,'IOR','F'); sl=g('Specular IOR Level','F'); r=dict(base=g('Base Color','C'),metal=g('Metallic','F'),rough=g('Roughness','F'),nrm=s.normal(i),alpha=g('Alpha','F'),spec='GL_SPEC(%s)*2.0*%s'%(ior,sl),solid=1)
            for f,k in(('coat','Coat Weight'),('sheen','Sheen Weight'),('glass','Transmission Weight'),('sss','Subsurface Weight')):
                if s.linked(i,k) or any(m[2].nodes[i]['i'][k][2] for m in s.m): r[f]=g(k,'F')
            if 'coat' in r: r['coatr']=g('Coat Roughness','F'); r['coatn']=s.normal(i,'Coat Normal')
            es=n['i']['Emission Strength']
            if es[1]=='l' or any(m[2].nodes[i]['i']['Emission Strength'][2] for m in s.m): r['emis']='%s*%s'%(g('Emission Color','C'),g('Emission Strength','F'))
            return r
        if t=='BsdfDiffuse': return dict(base=g('Color','C'),rough='1.0',spec='0.0',metal='0.0',nrm=s.normal(i),alpha='1.0',solid=1)
        if t=='BsdfTranslucent': return dict(base=Z,trans=g('Color','C'),alpha='1.0',solid=0)
        if t=='BsdfTransparent': return dict(alpha='0.0',solid=0)
        if t=='BsdfAnisotropic': return dict(base=g('Color','C'),rough=g('Roughness','F'),metal='1.0',spec='0.5',nrm=s.normal(i),alpha='1.0',solid=1)
        if t=='Emission': return dict(emis='%s*%s'%(g('Color','C'),g('Strength','F')),base=Z,spec='0.0',rough='1.0',metal='0.0',nrm=s.geom('NW'),alpha='1.0',solid=0)
        if t=='BsdfGlass': return dict(base=g('Color','C'),rough=g('Roughness','F'),metal='0.0',spec='0.5',nrm=s.normal(i),alpha='1.0',glass='1.0',solid=1)
        if t=='AddShader':
            A,B=(s.surf(n['i'][k][2]) for k in('Shader','Shader_001')); r=dict(A if A['solid']>=B['solid'] else B); o=B if A['solid']>=B['solid'] else A
            for f in('emis','trans'):
                e=[x[f] for x in(A,B) if f in x]
                if e: r[f]='(%s)'%'+'.join(e)
            if o.get('solid') and r.get('solid'): r['spec']='1.0'
            return r
        if t=='MixShader':
            f=s.let(i,'f','F','saturate(%s)'%s.probe(i,'Fac','F',s.inp(i,'Fac','F'))); A,B=(s.surf(n['i'][k][2]) if n['i'].get(k) and n['i'][k][1]=='l' else dict(base=Z,alpha='1.0',solid=0) for k in('Shader','Shader_001')); r=dict(solid=max(A['solid'],B['solid']))
            if set(A)=={'alpha','solid'} or set(B)=={'alpha','solid'}:                       # one side is only a hole: the other keeps its look and gets thinner
                hole,X,w=(A,B,f) if set(A)=={'alpha','solid'} else (B,A,'(1.0-%s)'%f); r=dict(X); r['alpha']='(%s*%s)'%(X['alpha'],w) if X['alpha']!='1.0' else w; return r
            for k,ty in s.FIELDS.items():
                a,b=A.get(k),B.get(k)
                if a is None and b is None: continue
                if k in('rough','nrm','spec','metal','coatr','coatn'):                        # only what has a surface counts here
                    if a is None or not A['solid']: r[k]=b if b is not None and B['solid'] else a; continue
                    if b is None or not B['solid']: r[k]=a; continue
                zero='float3(0,0,0)' if ty!='F' else '0.0'; a=a if a is not None else zero; b=b if b is not None else zero; r[k]=a if a==b else s.let(i,k,ty,'lerp(%s,%s,%s)'%(a,b,f))
            return r
        raise ValueError(t)
    def run(s):
        q=s.N[0]['i']['Surface']; s.S=s.surf(q[2]) if q[1]=='l' else dict(base='float3(0,0,0)',alpha='1.0',solid=1); return s
def build(libs=hl_graph.LIBS):
    G,D=hl_graph.load(libs); out=[]
    for sh,mem in sorted(G.items(),key=lambda x:-len(x[1])): out.append(Gen(mem,'M_'+re.sub('[^A-Za-z0-9]','_',re.sub(r'\.\d+$','',mem[0][1]))+'_'+sh[:4]).run())
    return out,D
