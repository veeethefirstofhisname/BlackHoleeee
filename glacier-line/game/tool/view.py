"""a small stand-in for the game engine: draws the packed models with the translated materials, sun, shadow and sky. Everything the materials get has the form Unreal gives them"""
import sys; sys.dont_write_bytecode=True; T='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/'; sys.path.insert(0,T+'tool')
import json,time,os,numpy as np,slangpy as spy,hl_gen,hl_code,glm,water_hl,view_water,PIL.Image as I; I.MAX_IMAGE_PIXELS=None
from check import D,picture as _p,INV; import check
BU,TU,F=spy.BufferUsage,spy.TextureUsage,spy.Format; TEX={}
def picture(lib,name):
    """with all smaller sizes"""
    k=(lib,name)
    if k in TEX: return TEX[k]
    m=INV.setdefault(lib,json.load(open(T+'inv/'+lib+'.json')))['images'][name]; p=T+'packed/'+name if m['packed'] else (m['path'].replace('//','/tmp/claude-0/s/952884577171/scratchpad/b3d/lib/',1) if m['path'].startswith('//') else m['path'])
    if (p,) in TEX: TEX[k]=TEX[(p,)]; return TEX[k]
    if p.endswith('.exr'):
        import OpenEXR
        with OpenEXR.File(p) as f: c=f.channels(); a=next(iter(c.values())).pixels if len(c)==1 else np.dstack([c[q].pixels for q in 'RGB'])
        a=np.asarray(a,np.float32); a=a[:,:,:3] if a.ndim==3 else np.repeat(a[:,:,None],3,2); a=np.concatenate([a,np.ones_like(a[:,:,:1])],2); a=(np.clip(a,0,1)*65535).astype(np.uint16); fm=F.rgba16_unorm
    else:
        im=I.open(p)
        if im.mode in('I;16','I;16B','I'): a=np.asarray(im).astype(np.uint16); a=np.repeat(a[:,:,None],4,2); a[:,:,3]=65535; fm=F.rgba16_unorm
        else: a=np.asarray(im.convert('RGBA')).copy(); fm=F.rgba8_unorm_srgb if m['space']=='sRGB' else F.rgba8_unorm
    n=int(np.log2(max(a.shape[:2])))+1; t=D.create_texture(format=fm,width=a.shape[1],height=a.shape[0],mip_count=n,usage=TU.shader_resource|TU.render_target|(TU.unordered_access if fm!=F.rgba8_unorm_srgb else TU.none)); e=D.create_command_encoder(); e.upload_texture_data(t,0,0,a.copy(order='C')); e.generate_mips(t); D.submit_command_buffer(e.finish()); TEX[k]=TEX[(p,)]=t; return t
def own(name):
    """a picture made here, plain numbers"""
    if name not in TEX:
        a=np.asarray(I.open(T+'packed/'+name).convert('RGBA')).copy(); n=int(np.log2(max(a.shape[:2])))+1; t=D.create_texture(format=F.rgba8_unorm,width=a.shape[1],height=a.shape[0],mip_count=n,usage=TU.shader_resource|TU.render_target|TU.unordered_access); e=D.create_command_encoder(); e.upload_texture_data(t,0,0,a.copy(order='C')); e.generate_mips(t); D.submit_command_buffer(e.finish()); TEX[name]=t
    return TEX[name]
HEAD='''
StructuredBuffer<float4> U;StructuredBuffer<float> VB;StructuredBuffer<uint> IB;StructuredBuffer<float4> IN_;StructuredBuffer<float4> Q;Texture2D<float> SH;SamplerComparisonState SC;SamplerState SW;uniform uint first;uniform uint mid;
struct VO{float4 pos:SV_Position;float3 wr:A0;float3 lp:A1;float3 wn:A2;float3 ln:A3;float4 c0:A4;float4 c1:A5;nointerpolation float3 op:A6;nointerpolation float3 m0:A7;nointerpolation float3 m1:A8;nointerpolation float3 m2:A9;};
#define DDX ddx
#define DDY ddy
VO vert(uint id,uint inst,uint base){uint i=IB[first+id]*14;float3 p=float3(VB[i],VB[i+1],VB[i+2]),n=float3(VB[i+3],VB[i+4],VB[i+5]);float4 a=IN_[inst*3],b=IN_[inst*3+1],c=IN_[inst*3+2];
VO o;o.lp=p;o.ln=n;float3 t0=float3(a.w,b.w,c.w)-U[8].xyz;o.wr=float3(dot(a.xyz,p),dot(b.xyz,p),dot(c.xyz,p))+t0;float3 cx=float3(a.x,b.x,c.x),cy=float3(a.y,b.y,c.y),cz=float3(a.z,b.z,c.z);o.wn=normalize(cross(cy,cz)*n.x+cross(cz,cx)*n.y+cross(cx,cy)*n.z)*sign(dot(cross(cx,cy),cz));o.op=float3(a.w,b.w,c.w);{float3 r0=cross(cy,cz),r1=cross(cz,cx),r2=cross(cx,cy);float id=1.0/dot(cx,r0);o.m0=float3(r0.x,r1.x,r2.x)*id;o.m1=float3(r0.y,r1.y,r2.y)*id;o.m2=float3(r0.z,r1.z,r2.z)*id;}o.c0=float4(VB[i+6],VB[i+7],VB[i+8],VB[i+9]);o.c1=float4(VB[i+10],VB[i+11],VB[i+12],VB[i+13]);float4 w=float4(o.wr,1);
o.pos=float4(dot(U[base],w),dot(U[base+1],w),dot(U[base+2],w),dot(U[base+3],w));return o;}
[shader("vertex")]VO vs(uint id:SV_VertexID,uint inst:SV_InstanceID){return vert(id,inst,0);}
[shader("vertex")]VO vsh(uint id:SV_VertexID,uint inst:SV_InstanceID){return vert(id,inst,4);}
[shader("fragment")]void pz(VO v){}
float shade(float3 wr){float4 w=float4(wr,1);float3 s=float3(dot(U[4],w),dot(U[5],w),dot(U[6],w));if(any(abs(s.xy)>0.999))return 1.0;float2 u=float2(s.x*0.5+0.5,0.5-s.y*0.5);float r=0;for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++)r+=SH.SampleCmpLevelZero(SC,u+float2(i,j)*U[11].xy,s.z-U[11].z);return r/25.0;}
float3 sky(float3 d){float t=saturate(d.z);float3 up=float3(0.20,0.36,0.72)*1.05,ho=float3(0.72,0.84,0.95)*1.1,gr=float3(0.16,0.17,0.13);return d.z>0?lerp(ho,up,pow(t,0.45)):lerp(ho*0.55,gr,saturate(-d.z*4.0));}
float3 amb(float3 n){return lerp(float3(0.17,0.18,0.14),float3(0.42,0.55,0.80)*1.05,n.z*0.5+0.5);}
float3 spec(float3 N,float3 V,float3 L,float3 f0,float ro,float sh,float3 sun){float a=max(ro*ro,0.002);float3 H=normalize(V+L);float nl=saturate(dot(N,L)),nv=saturate(dot(N,V))+1e-4,nh=saturate(dot(N,H)),vh=saturate(dot(V,H));float d=nh*nh*(a*a-1)+1;float D_=a*a/(3.14159*d*d);float vis=0.5/(nl*sqrt(nv*nv*(1-a*a)+a*a)+nv*sqrt(nl*nl*(1-a*a)+a*a)+1e-5);float3 Fr=f0+(1-f0)*pow(1-vh,5);float3 r=reflect(-V,N);float4 c0=float4(-1,-0.0275,-0.572,0.022),c1=float4(1,0.0425,1.04,-0.04);float4 q=ro*c0+c1;float a4=min(q.x*q.x,exp2(-9.28*nv))*q.x+q.y;float2 ab=float2(-1.04,1.04)*a4+q.zw;float3 env=lerp(sky(r),amb(r),saturate(ro*1.3));return D_*vis*Fr*nl*sun*sh+env*(f0*ab.x+ab.y);}
'''
PS='''
[shader("fragment")]float4 ps(VO v,bool front:SV_IsFrontFace):SV_Target{%s
float3 wp=v.wr+U[8].xyz;float3 WP=wp*float3(100,-100,100),WR=v.wr*float3(100,-100,100),LP=v.lp*float3(100,-100,100),WN=normalize(v.wn)*float3(1,-1,1),LN=normalize(v.ln)*float3(1,-1,1),OP=v.op*float3(100,-100,100);float3 V=normalize(-v.wr);float Side=front?1.0:-1.0;float PixelAngle=U[12].y;float3 MX=float3(v.m0.x,-v.m0.y,v.m0.z),MY=float3(-v.m1.x,v.m1.y,-v.m1.z),MZ=float3(v.m2.x,-v.m2.y,v.m2.z);float3 TW,BW;{float3 e1=ddx(v.wr),e2=ddy(v.wr);float2 u1=ddx(v.c0.xy),u2=ddy(v.c0.xy);float ud=u1.x*u2.y-u2.x*u1.y;float us=ud<0.0?-1.0:1.0;float3 nn=normalize(v.wn)*Side;float3 a=(e1*u2.y-e2*u1.y)*us;float3 b=(e2*u1.x-e1*u2.x)*us;a-=nn*dot(nn,a);b-=nn*dot(nn,b);TW=(dot(a,a)>0.0?normalize(a):float3(1,0,0))*float3(1,-1,1);BW=(dot(b,b)>0.0?normalize(b):float3(0,1,0))*float3(1,-1,1);}float2 UV0=float2(v.c0.x,1.0-v.c0.y),UV1=v.c0.zw,UV2=v.c1.xy,UV3=v.c1.zw;
float Metallic=0,Roughness=0.5,Specular=0.5,Opacity=1,Coat=0,CoatRoughness=0.1;float3 NormalWS=WN,Emissive=0,Through=0,CoatNormalWS=WN;
float3 base=MAT(%s);%s
float3 N=normalize(NormalWS*float3(1,-1,1)),L=U[9].xyz,sun=U[10].xyz;float sh=shade(v.wr+N*0.02);float3 f0=lerp(0.08*Specular,base,Metallic);float3 dif=base*(1-Metallic);float nl=dot(N,L);
float3 c=dif*(sun*saturate(nl)*sh/3.14159+amb(N))+Through*(sun*saturate(-nl)*sh/3.14159+amb(-N)*0.6)+spec(N,V,L,f0,max(Roughness,0.03),sh,sun)+Emissive;
if(Coat>0){float3 Nc=normalize(CoatNormalWS*float3(1,-1,1));float fc=(0.04+0.96*pow(1-saturate(dot(Nc,V)),5))*Coat;c=c*(1-fc)+spec(Nc,V,L,(float3)0.04,max(CoatRoughness,0.03),sh,sun)*Coat;}
%s if(U[12].x>3.5)return float4(float(mid),0,0,1);if(U[12].x>2.5)return float4(wp,1);if(U[12].x>1.5)return float4(base*(1-Metallic),1);if(U[12].x>0.5)return float4(N,1); return float4(c,%s);}
'''
def shader(g,kind):
    t,raw,par,tex,out=hl_code.node(g,'SW'); n={1:'float',2:'float2',3:'float3'}; ty=hl_code.HL
    a=['%s %s'%(n[hl_code.RAW[r]],r) for r in raw]+['%s %s'%(ty[k],p) for p,k in par]+['Texture2D %s,SamplerState %sSampler'%(x,x) for x in tex]+['inout %s %s'%(n[w],o) for o,w in out]
    call=[*raw,*[p for p,_ in par],*['%s_,SW'%x for x in tex],*[o for o,_ in out]]; pr=''.join('%s %s=Q[%d].%s;'%(ty[k],p,j,'x' if k=='F' else 'xyz') for j,(p,k) in enumerate(par)); mask=any(o=='Opacity' for o,_ in out) and g.S['alpha']!='1.0'
    body=PS%(pr,','.join(call),'if(Opacity<0.5)discard;' if mask and kind!='glass' else '','' if kind!='glass' else 'c*=1;','Opacity' if kind=='glass' else '1.0')
    return HEAD+''.join('Texture2D %s_;'%x for x in tex)+'\nfloat3 MAT(%s){\n%s\n}\n'%(','.join(a),t)+body,[p for p,_ in par],tex,mask
def look(eye,yaw,pitch,fov,W,H,near=.05,far=6000.):
    y,p=np.radians(yaw),np.radians(pitch); f=np.array([np.sin(y)*np.cos(p),np.cos(y)*np.cos(p),np.sin(p)]); r=np.array([np.cos(y),-np.sin(y),0.]); u=np.cross(r,f); s=1/np.tan(np.radians(fov)/2); return np.array([[*r*s,0],[*u*s*W/H,0],[*f*(-near/(far-near)),near*far/(far-near)],[*f,0]],np.float32)         # nearest = 1, far away = 0
class Scene:
    FMT=F.rgba16_float
    def __init__(s): s.items=[]; s.mesh={}; s.ids={}; L,_=hl_gen.build(); s.G={(l,m):(g,k) for g in L for k,(l,m,_) in enumerate(g.m)}; s.G.update({('water_game',n):(g,0) for n,g in water_hl.ALL.items()}); s.G['water_game','lake_still']=s.G['water_game','lake_game']; s.pipe={}
    def add(s,name,places=None):
        """places: list of 3x4 matrices"""
        if name not in s.mesh:
            H,v,n,c,f=glm.read(T+'pkg/'+name+'.glm'); C=np.zeros((len(v),8),np.float32); C[:,:c.shape[1]]=c; s.mesh[name]=(H,D.create_buffer(element_count=len(v)*14,struct_size=4,usage=BU.shader_resource,data=np.concatenate([v,n,C],1).astype(np.float32).reshape(-1).copy()),D.create_buffer(element_count=f.size,struct_size=4,usage=BU.shader_resource,data=f.reshape(-1).astype(np.uint32).copy()),v.min(0),v.max(0))
        P=np.array(places if places is not None else [np.eye(4)[:3]],np.float64).reshape(-1,3,4); at=np.array(s.mesh[name][0].get('at',[0,0,0]),float); P=P.copy(); P[:,:,3]+=P[:,:,:3]@at; P=P.astype(np.float32); s.items.append((name,P,D.create_buffer(element_count=len(P)*3,struct_size=16,usage=BU.shader_resource,data=P.reshape(-1,4).copy())))
    def pipeline(s,g,kind):
        k=(g.name,kind)
        if k in s.pipe: return s.pipe[k]
        src,par,tex,mask=shader(g,kind); M=D.load_module_from_source('v_'+g.name+kind,src); pr=D.link_program([M],[M.entry_point('vs'),M.entry_point('ps')]); tg=dict(format=s.FMT)
        if kind=='glass': b=dict(src_factor=spy.BlendFactor.src_alpha,dst_factor=spy.BlendFactor.inv_src_alpha,op=spy.BlendOp.add); tg=dict(format=s.FMT,enable_blend=True,color=b,alpha=b)
        s.pipe[k]=(D.create_render_pipeline(program=pr,input_layout=None,targets=[tg],depth_stencil=dict(format=F.d32_float,depth_test_enable=True,depth_write_enable=kind!='glass',depth_func=spy.ComparisonFunc.greater),rasterizer=dict(cull_mode=spy.CullMode.none,front_face=spy.FrontFaceMode.counter_clockwise)),par,tex,mask); return s.pipe[k]
    def draw(s,path,eye,yaw,pitch,fov,W=1280,H=720,sun=(148.,36.),size=60.,centre=None,strength=4.6,expo=1.,near=.05,ss=1,mode=0,now=0.):
        t0=time.time(); W0,H0=W,H; W,H=W*ss,H*ss; az,el=map(np.radians,sun); Ld=np.array([np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el)]); eye=np.array(eye,float); VP=look(eye,yaw,pitch,fov,W,H,near); c=np.array(centre,float)-eye if centre is not None else np.zeros(3); r=np.cross([0,0,1.],Ld); r/=np.linalg.norm(r); u=np.cross(Ld,r); R=size*6; SVP=np.array([[*r/size,-(r@c)/size],[*u/size,-(u@c)/size],[*(-Ld/(2*R)),.5+(Ld@c)/(2*R)],[0,0,0,1]],np.float32); S=4096
        U=np.zeros((16,4),np.float32); U[:4]=VP; U[4:8]=SVP; U[8,:3]=eye; U[9,:3]=Ld; U[10,:3]=np.array([1.,.93,.82])*strength; U[11,:3]=(1/S,1/S,.0006); U[12,0]=mode; U[12,1]=2*np.tan(np.radians(fov)/2)/W; U[12,2:]=(now,near); U[13]=(W,H,6000.,float(os.environ.get('WDBG',0))); UB=D.create_buffer(element_count=16,struct_size=16,usage=BU.shader_resource,data=U)
        M=D.load_module_from_source('zonly',HEAD); dp=lambda e,fn,bias=0:D.create_render_pipeline(program=D.link_program([M],[M.entry_point(e),M.entry_point('pz')]),input_layout=None,targets=[],depth_stencil=dict(format=F.d32_float,depth_test_enable=True,depth_write_enable=True,depth_func=fn),rasterizer=dict(cull_mode=spy.CullMode.none,front_face=spy.FrontFaceMode.counter_clockwise)); s.zs=getattr(s,'zs',None) or (dp('vsh',spy.ComparisonFunc.less),dp('vs',spy.ComparisonFunc.greater))
        shm=D.create_texture(format=F.d32_float,width=S,height=S,usage=TU.depth_stencil|TU.shader_resource); dep=D.create_texture(format=F.d32_float,width=W,height=H,usage=TU.depth_stencil|TU.shader_resource); col=D.create_texture(format=s.FMT,width=W,height=H,usage=TU.render_target|TU.shader_resource|TU.copy_source); sc=D.create_sampler(comparison_func=spy.ComparisonFunc.less_equal,reduction_op=spy.TextureReductionOp.comparison,address_u=spy.TextureAddressingMode.clamp_to_edge,address_v=spy.TextureAddressingMode.clamp_to_edge); sw=D.create_sampler(max_anisotropy=8)
        def bind(e,p,name,first,ib,extra=None):
            H_,vb,xb,_,_=s.mesh[name]; cu=spy.ShaderCursor(e.bind_pipeline(p)); cu.U=UB; cu.VB=vb; cu.IB=xb; cu.IN_=ib; cu.first=first
            for k,v in (extra or {}).items(): cu[k]=v
        st=lambda w,h:dict(viewports=[spy.Viewport.from_size(w,h)],scissor_rects=[spy.ScissorRect.from_size(w,h)]); solid=[]; late=[]; wat=[]; spr=[]
        for name,P,ib in s.items:
            H_=s.mesh[name][0]
            for slot,a,n in H_['parts']:
                b,_,tint=slot.partition('#'); q=s.G.get((H_['lib'],b))
                if q is None: continue
                g,k=q; kd=H_['kind']
                if kd=='water': wat.append((name,ib,len(P),a,n,g)); continue
                if kd=='spray': spr.append((name,ib,len(P),a,n,g)); continue
                pi=s.pipeline(g,kd); (late if kd=='glass' else solid).append((name,ib,len(P),a,n,g,k,pi,tint))
        print('ready',len(solid)+len(late),'parts',len(s.pipe),'materials',round(time.time()-t0,1),'s',flush=True); enc=D.create_command_encoder()
        with enc.begin_render_pass(dict(color_attachments=[],depth_stencil_attachment=dict(view=shm.create_view({}),depth_load_op=spy.LoadOp.clear,depth_store_op=spy.StoreOp.store,depth_clear_value=1.))) as e:
            for name,ib,ni,a,n,g,k,pi,_ in solid: bind(e,s.zs[0],name,a*3,ib); e.set_render_state(st(S,S)); e.draw(dict(vertex_count=n*3,instance_count=ni))
        D.submit_command_buffer(enc.finish()); D.wait(); print('depth',round(time.time()-t0,1),'s',flush=True); enc=D.create_command_encoder(); h=(U[0]*0,)
        with enc.begin_render_pass(dict(color_attachments=[dict(view=col.create_view({}),load_op=spy.LoadOp.clear,store_op=spy.StoreOp.store,clear_value=[.55,.70,.92,0.])],depth_stencil_attachment=dict(view=dep.create_view({}),depth_load_op=spy.LoadOp.clear,depth_store_op=spy.StoreOp.store,depth_clear_value=0.))) as e:
            for name,ib,ni,a,n,g,k,pi,tint in solid+late:
                Q=np.zeros((max(len(pi[1]),1),4),np.float32)
                for j,p in enumerate(pi[1]): Q[j,:3]=[int(tint[i:i+2],16)/255 for i in(0,2,4)] if p=='Tint' and tint else 1. if p=='Tint' else g.par[p][1][k]
                ex=dict(mid=s.ids.setdefault((s.mesh[name][0]['lib'],g.m[k][1]),len(s.ids)+1),SH=shm,SC=sc,SW=sw,Q=D.create_buffer(element_count=len(Q),struct_size=16,usage=BU.shader_resource,data=Q))
                for tn,_,im in g.tex: ex[tn+'_']=picture(g.m[k][0],im[k])
                bind(e,pi[0],name,a*3,ib,ex); e.set_render_state(st(W,H)); e.draw(dict(vertex_count=n*3,instance_count=ni))
        D.submit_command_buffer(enc.finish()); D.wait(); im=col.to_numpy().astype(np.float32).reshape(H,W,4)[:,:,:3] if not wat else view_water.draw(s,D,wat,HEAD,UB,W,H,col,dep,shm,sc,sw,st,T,own)
        if spr and not mode: im=view_water.spray(s,D,spr,HEAD,UB,W,H,dep,shm,sc,sw,st,T,own,im,U)
        if mode:
            if mode<3: q=im[::ss,::ss]; I.fromarray((np.clip(q*.5+.5 if mode==1 else np.maximum(q,0)**(1/2.2),0,1)*255).astype(np.uint8)).save(path,quality=92); print('VIEW',path,flush=True)
            return im
        im=im*expo; im=im.reshape(H0,ss,W0,ss,3).mean((1,3)); im=np.clip((im*(2.51*im+.03))/(im*(2.43*im+.59)+.14),0,1)**(1/2.2); I.fromarray((im*255+.5).astype(np.uint8)).save(path,quality=92); print('VIEW',path,round(time.time()-t0,1),'s',flush=True)
def turn(x,y,z,deg,scale=1.): a=np.radians(deg); c,s=np.cos(a)*scale,np.sin(a)*scale; return [[c,-s,0,x],[s,c,0,y],[0,0,scale,z]]
