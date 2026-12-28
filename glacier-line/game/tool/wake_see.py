"""draws the lake with the wake of a boat, as the material of the near lake shows it (core/gl_wake.h, water_hl.WAKE):
wake_see.py OUT.jpg WAKE.bin "along,across,height,yaw,pitch,fov" ...     the eye in the frame of the boat: metres ahead, to its right, above the water; yaw 0 = where the boat goes. WAKE.bin comes from core/test/test_wake FILE KMH SECONDS TURN"""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np,os
from gate import gate; _g=gate('vg',2,2500); import water_hl,view,view_water
import slangpy as spy; from view import Scene,D,F,TU,T; import PIL.Image as I,PIL.ImageDraw as ID
out,f,*views=sys.argv[1:]; r=open(f,'rb').read(); n,cell,cx,cy,x,y,yaw,half=np.frombuffer(r[:64],'<f8'); n=int(n); a=np.frombuffer(r[64:],'<f4').reshape(n,n,4).copy(); side=n*cell
t=D.create_texture(format=F.rgba32_float,width=n,height=n,mip_count=1,usage=TU.shader_resource|TU.copy_destination); e=D.create_command_encoder(); e.upload_texture_data(t,0,0,a); D.submit_command_buffer(e.finish()); view.TEX['WAKE']=t; water_hl.PIC['T_wake']='WAKE'
fix=lambda s:s.replace('WakeSide','%.1f'%side).replace('WakeAt.xy','float2(%.4f,%.4f)'%(cx,cy)).replace('WakeAt.z','%.6f'%(1/half)); g=water_hl.ALL['lake_game']; NONE=os.environ.get('NOWAKE')
text=g.text if NONE else fix(water_hl.with_wake(g.text)); lift='float2 p=WP.xy*float2(0.01,-0.01);'+fix(water_hl.WAKE_AT)+'return float3(0,0,T_wake.SampleLevel(%s,'+('p/%.1f'%side)+',0.0).z*wf*100.0);'
S=Scene(); S.G['water_game','lake_near']=(water_hl.Own('lake_near',text,g.raw,g.tex+([] if NONE else water_hl.WAKE_TEX),None if NONE else (lift,['WP'],['T_wake'])),0)
q=8*np.round(np.array([x,y])/8); S.add('lake/near',[[[1,0,0,q[0]],[0,1,0,q[1]],[0,0,1,0]]]); S.add('lake/lake',[[[1,0,0,0],[0,1,0,0],[0,0,1,-.7]]])
fw=np.array([np.sin(yaw),np.cos(yaw)]); rt=np.array([fw[1],-fw[0]]); up=np.radians(float(os.environ.get('TRIM',4))); c,s=np.cos(up),np.sin(up)      # the bow (-y of the model) a little up
B=np.array([[-rt[0],-fw[0]*c,-fw[0]*s,x],[-rt[1],-fw[1]*c,-fw[1]*s,y],[0,-s,c,-.10]]); S.add('boat_b',[B]); P=[]
for w in views:
    u,v,h,turn,pit,fov=map(float,w.split(',')); eye=np.array([x+fw[0]*u+rt[0]*v,y+fw[1]*u+rt[1]*v,h]); o='%s_%d.jpg'%(out[:-4],len(P)); ya=np.degrees(yaw)+turn; k=np.radians(ya)
    S.draw(o,eye,ya,pit,fov,960,540,sun=(np.degrees(yaw)+float(os.environ.get('SUN',130)),38.),size=30.,centre=eye+12*np.array([np.sin(k),np.cos(k),-eye[2]/12]),now=3.); P.append(o)
m=[I.open(o) for o in P]; k=2 if len(m)>1 else 1; W=I.new('RGB',(960*k,540*((len(m)+k-1)//k)))
for i,q in enumerate(m): W.paste(q,(960*(i%k),540*(i//k)))
W.save(out,quality=90); [os.remove(o) for o in P]
