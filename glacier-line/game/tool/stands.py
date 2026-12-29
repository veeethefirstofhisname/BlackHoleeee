"""who sits where and what stands where when the game begins: writes data/stands.txt from the finished scenes (python3 stands.py)
  ride NAME x y z yaw           a vehicle of core/gl_rides.h at its place. yaw in degrees: 0 looks to +y, grows towards +x
  boat MODEL x y yaw            a boat that only lies there
  sail MODEL x y yaw            a sailing boat, on a wide round over the lake
  In the rules every vehicle drives towards its +y, the pictures of the boats have the bow at -y (gl_stage.h turns them): ride gives the way of the bow, boat and sail the +y of the picture
  on VEHICLE MODEL x y z yaw    a person or a thing that is fixed in a vehicle: place and turning of the model"""
import json,random,glob,os
R='/home/user/BlackHoleeee/glacier-line/'; B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; T=json.load(open(B+'game/place/town.json')); S=json.load(open(R+'unreal/scene.json')); out=[__doc__.split('\n',1)[1]]; out=['# '+q.strip() for q in out[0].split('\n')]
n=lambda *a: ' '.join(('%.3f'%q).rstrip('0').rstrip('.') if isinstance(q,float) else str(q) for q in a)
cw=lambda a: float(round(((-a+180)%360)-180,1))
C=T['cars']; out+=[n('ride','blue_car',-148.,2741.,1.9,81.)]+[n('ride',k,float(c['x']),float(c['y']),float(c['z']),cw(c['yaw'])) for k,c in(('silver_car',C[3]),)]+[n('ride','green_car',-56.02,2774.64,2.85,-165.),n('ride','farm_car',-194.,437.3,259.62,-165.4)]          # green: where it stood in the film the ground falls towards a wall, nobody gets out of there again
out+=[n('ride','motor_boat',-161.9,2775.35,0.,77.),n('ride','lake_boat',-210.,3300.,0.,20.)]; b=T['boats']; own={0:'boat_1',4:'boat_2'}
for i,q in enumerate(b): out.append(n('ride',own[i],float(q['x']),float(q['y']),0.,cw(q['yaw']+180)) if i in own else n('boat','story/quay_sail_1',-174.498,2750.721,1.3) if q['model']=='sail_1' and q['y']<2800 else n('sail' if 'sail' in q['model'] and q['y']>2800 else 'boat',q['model'],float(q['x']),float(q['y']),cw(q['yaw'])))
out.append(n('boat','story/quay_sail_0',-212.147,2755.802,-67.9))                       # both moored with their sails down (st_quay)
FREE=[(1,-.52,1.855),(1,.52,2.945)]                                                  # the seat where the player wakes up, and the one of Mira
name=lambda k:'loco' if k==0 else 'coach_%d'%k; rows=[(w,k,x,y,z,cw(t+180)) for w,(k,x,y,z,t) in S['riders'] if k and not any(k==q[0] and abs(x-q[1])<.1 and abs(y-q[2])<.1 for q in FREE)]
for w,k,x,y,z,t in rows: out.append(n('on',name(k),'people/'+w,float(x),float(y),float(z),t))
P={os.path.basename(f)[:-4] for f in glob.glob(B+'game/pkg/table_*.glm')}; r=random.Random(41); last=[]
for k in range(1,5):
    for q in sorted(P):
        if q.startswith('table_wall') and not q.endswith('_glass'): out.append(n('on',name(k),q,0.,0.,0.,0.))
    for i in range(8):
        y0=5.60-1.60*i
        for sx in(-1,1):
            if not any(a[1]==k and abs(a[3]-y0)<.7 and a[2]*sx>0 for a in rows): continue
            j=r.choice([q for q in range(6) if q not in last[-3:]]); last.append(j)
            for q in sorted(P):
                if q.startswith('table_set%d_'%j) and not(q.endswith('_glass') and q[:-6] in P): out.append(n('on',name(k),q,sx*.80,y0,1.7592,0. if sx>0 else 180.))
open(R+'game/data/stands.txt','w').write('\n'.join(out)+'\n'); print(len(out),'lines',len(rows),'people')
