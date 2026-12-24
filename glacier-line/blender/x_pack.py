"""the models for Unreal as one zip. Positions, normals and colours are rounded a little (never visibly), so that they pack well.
args: models folder, out.zip"""
import sys,os,json,struct,zipfile,numpy as np
D,out=sys.argv[1:3]; STEP=dict(snow_peaks=2.,ground_far=.25,ground_near=.03125,cliff=.015625,stream=.015625,viaduct=.00390625,track=.00390625); import re
def fine(n):
    """(step of the positions in metres, steps of the normals): people and vehicles are seen from close by, they keep their full shape"""
    if re.match(r'(half_)?p[0-9][0-9]$|driver$',n): return 1/16384,256
    if re.match(r'locomotive|coach|coupe|bus|jeep|boat|sail',n): return 1/4096,256
    return STEP.get(n,1/1024),32 if n in STEP else 64
tot=0
z=zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9)
for fn in sorted(os.listdir(D)):
    if not fn.endswith('.glb'): continue
    b=bytearray(open(os.path.join(D,fn),'rb').read()); n=struct.unpack_from('<I',b,12)[0]; J=json.loads(b[20:20+n]); o=20+n+8; seen=set(); st,sn=fine(fn[:-4])
    for m in J['meshes']:
        for p in m['primitives']:
            for k,i in p['attributes'].items():
                if i in seen: continue
                seen.add(i); a=J['accessors'][i]; v=J['bufferViews'][a['bufferView']]; assert 'byteStride' not in v or v['byteStride'] in(12,8,4); c={'VEC3':3,'VEC4':4,'VEC2':2}[a['type']]; t={5126:'<f4',5123:'<u2',5121:'u1'}[a['componentType']]
                q=np.frombuffer(b,t,a['count']*c,o+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c)
                if k=='POSITION': w=(np.round(q/st)*st).astype(np.float32); a['min'],a['max']=[float(x) for x in w.min(0)],[float(x) for x in w.max(0)]
                elif k=='NORMAL': w=np.round(q*sn)/sn; e=np.abs(w).sum(1)==0; w[e]=(0,1,0); w=w.astype(np.float32)
                elif k.startswith('COLOR') and t=='<u2': w=(np.round(q/65535*85)/85*65535).round().astype(np.uint16)
                elif k.startswith('COLOR') and t=='u1': w=(np.round(q/255*85)/85*255).round().astype(np.uint8)
                else: continue
                q.flags.writeable or None; s=o+v.get('byteOffset',0)+a.get('byteOffset',0); r=w.astype(t).tobytes(); b[s:s+len(r)]=r
    h=json.dumps(J,separators=(',',':')).encode(); h+=b' '*((4-len(h)%4)%4); body=bytes(b[20+n:]); f=struct.pack('<4sII',b'glTF',2,12+8+len(h)+len(body))+struct.pack('<I4s',len(h),b'JSON')+h+body; z.writestr(zipfile.ZipInfo('models/'+fn),f,zipfile.ZIP_DEFLATED,9); tot+=len(f)
z.close(); L=sorted(zipfile.ZipFile(out).infolist(),key=lambda i:-i.compress_size); print('models',len(L),'unpacked MB',round(tot/1e6,1),'zip MB',round(os.path.getsize(out)/1e6,1)); print([(i.filename[7:-4],round(i.compress_size/1e6,2)) for i in L[:18]])
