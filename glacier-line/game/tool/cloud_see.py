"""looks at the clouds of the game (text of M_sky_cloud in looks/materials.json) with a small ray marcher, in 2 seconds; needs the slangpy python
cloud_see.py OUT.jpg cover storm sunheight sunway yaw pitch fov [W H]        cover, storm 0..1, the rest in degrees"""
import sys,os; sys.dont_write_bytecode=True; sys.path.insert(0,'/home/user/BlackHoleeee/glacier-line/game/tool'); import numpy as np,PIL.Image as I
D0=os.path.dirname(os.path.abspath(__file__))
import view,slangpy as spy
D=view.D; a=sys.argv; out=a[1]; cover,storm,high,way,yaw,pitch,fov=map(float,a[2:9]); W,H=(int(a[9]),int(a[10])) if len(a)>10 else (640,360); R=np.radians
import json,looks; J=next(m for m in json.load(open(D0+'/../looks/materials.json'))['masters'] if m['name']=='M_sky_cloud'); text=looks.frame(J)[0]
def tex3(p,w,h,d):
    q=np.asarray(I.open(p).convert('RGBA')); q=q.reshape(q.shape[0]//h,h,-1,w,4).transpose(0,2,1,3,4).reshape(d,h,w,4).copy(); t=D.create_texture(type=spy.TextureType.texture_3d,format=spy.Format.rgba8_unorm,width=w,height=h,depth=d,mip_count=1,usage=spy.TextureUsage.shader_resource); e=D.create_command_encoder(); e.upload_texture_data(t,0,0,q); D.submit_command_buffer(e.finish()); return t
def tex2(p):
    q=np.array(I.open(p).convert('RGBA')); t=D.create_texture(format=spy.Format.rgba8_unorm,width=q.shape[1],height=q.shape[0],mip_count=1,usage=spy.TextureUsage.shader_resource); e=D.create_command_encoder(); e.upload_texture_data(t,0,0,q); D.submit_command_buffer(e.finish()); return t
soft=lambda x,y,t:(lambda u:u*u*(3-2*u))(min(max((t-x)/(y-x),0),1)); lerp=lambda x,y,t:x+(y-x)*t
bottom=lerp(2.55,1.75,soft(.35,1,cover))-.35*(storm>0)-.564; tall=lerp(1.5,2.4,soft(.4,.9,cover))+2.6*storm
sun=np.array([np.sin(R(way))*np.cos(R(high)),np.cos(R(way))*np.cos(R(high)),np.sin(R(high))]); y,p=R(yaw),R(pitch); f=np.array([np.sin(y)*np.cos(p),np.cos(y)*np.cos(p),np.sin(p)]); r=np.array([np.cos(y),-np.sin(y),0]); u=np.cross(r,f); k=np.tan(R(fov/2)); v=lambda q:'float3(%.7g,%.7g,%.7g)'%(q[0],-q[1],q[2])
src='''struct MatU{SamplerState Wrap_WorldGroupSettings;};uniform MatU Material;SamplerState SW;Texture3D T_cloud;Texture2D T_weather;
%s
static const float3 SUN=%s;static const float3 LAY=float3(%g,%g,0);
float ext(float3 x){float3 t=0,e=0;MAT(x*100000.0,%g,0,float3(1300000,700000,%g),LAY,T_cloud,SW,T_weather,SW,t,e);return t.x*1000.0;}   // per km
float hg(float g,float c){return (1-g*g)/(12.566*pow(1+g*g-2*g*c,1.5));}
float shell(float3 o,float3 d,float h){float B=o.z+6360.0,R=6360.0+h;float b=d.z*B,c=B*B-R*R;return -b+sqrt(max(b*b-c,0.0));}
struct VO{float4 pos:SV_Position;float2 u:A0;};[shader("vertex")]VO vs(uint i:SV_VertexID){VO o;o.u=float2((i<<1)&2,i&2);o.pos=float4(o.u*float2(2,-2)+float2(-1,1),0,1);return o;}
[shader("fragment")]float4 ps(VO v):SV_Target0{float2 q=(v.u*2-1)*float2(%.9g,%.9g);float3 d=normalize(%s+%s*q.x-%s*q.y);float3 o=float3(0,0,0.02);
float s=max(SUN.z,0.0);float3 sunc=float3(1.0,0.96,0.90)*exp(-float3(0.08,0.14,0.30)*(1.0/max(s,0.06)-1.0)*0.6)*20.0,zen=lerp(float3(0.10,0.22,0.52),float3(0.05,0.09,0.2),1-saturate(s*3+.2))*3.0;float up=saturate(d.z);float3 hor=lerp(float3(0.62,0.74,0.90),sunc*0.055,0.35)*3.2*saturate(s*3+.25);float3 sky=lerp(hor,zen,pow(up,0.42));sky+=sunc*0.02*pow(saturate(dot(d,SUN)),12.0);
if(d.z<0.004)return float4(hor*0.35,1);
float t0=shell(o,d,LAY.x),t1=min(shell(o,d,LAY.x+LAY.y),t0+45.0);float n=110.0,dt=(t1-t0)/n;float3 L=0;float T=1;float j=frac(52.9829189*frac(dot(v.pos.xy,float2(0.06711056,0.00583715))));float mt=0,mw=0;
float c=dot(d,SUN);
for(float i=0;i<n;i++){float t=t0+(i+j)*dt;float3 x=o+d*t;float e=ext(x);if(e<=0.0001)continue;
float od=0,st=0.04;float3 y=x+SUN*st*(j-0.5);for(int k=0;k<8;k++){y+=SUN*st;od+=ext(y)*st;st*=1.6;}
float3 S=0;float a=1,b=1,g=1;for(int m=0;m<3;m++){S+=sunc*a*(hg(0.72*g,c)*0.65+hg(-0.25*g,c)*0.35)*exp(-od*b);a*=0.55;b*=0.38;g*=0.5;}
float h=saturate((x.z+dot(x.xy,x.xy)/12720.0-LAY.x)/LAY.y);S+=lerp(zen*0.45+hor*0.12,zen*0.9+hor*0.35,h)*0.16*lerp(1,0.25,%g);
float tr=exp(-e*dt);L+=T*S*(1-tr);mt+=t*T*(1-tr);mw+=T*(1-tr);T*=tr;if(T<0.004){T=0;break;}}
float dist=mw>0?mt/mw:0;float fog=1-exp(-dist*0.017);L=lerp(L,hor*(1-T),fog);return float4(sky*T+L,1-T);}
'''%(text,v(sun),bottom,tall,cover,storm,k,k*H/W,v(f),v(r),v(u),storm)
M=D.load_module_from_source('cl',src); pi=D.create_render_pipeline(program=D.link_program([M],[M.entry_point('vs'),M.entry_point('ps')]),input_layout=None,targets=[dict(format=spy.Format.rgba32_float)],rasterizer=dict(cull_mode=spy.CullMode.none)); X=D.create_texture(format=spy.Format.rgba32_float,width=W,height=H,usage=spy.TextureUsage.render_target|spy.TextureUsage.copy_source); sm=D.create_sampler(); A,B=tex3(D0+'/../looks/sky_cloud.png',128,128,128),tex2(D0+'/../looks/sky_weather.png'); e=D.create_command_encoder()
with e.begin_render_pass(dict(color_attachments=[dict(view=X.create_view({}),load_op=spy.LoadOp.clear,store_op=spy.StoreOp.store,clear_value=[0.]*4)])) as b:
    c=spy.ShaderCursor(b.bind_pipeline(pi)); c.SW=sm; c.Material.Wrap_WorldGroupSettings=sm; c.T_cloud=A; c.T_weather=B; b.set_render_state(dict(viewports=[spy.Viewport.from_size(W,H)],scissor_rects=[spy.ScissorRect.from_size(W,H)])); b.draw(dict(vertex_count=3))
D.submit_command_buffer(e.finish()); D.wait(); x=X.to_numpy().reshape(H,W,4); al=x[:,:,3]; x=x[:,:,:3]; assert np.isfinite(x).all()
g=x/ max(np.percentile(x.mean(2),75),.01)*.55; g=g*(1+g/6)/(1+g*.62); g=np.clip(g,0,1)**(1/2.2); I.fromarray((g*255).astype(np.uint8)).save(out,quality=92); print(out.split('/')[-1],'covered %.2f'%al.mean(),'bottom %.2f tall %.2f'%(bottom,tall))
