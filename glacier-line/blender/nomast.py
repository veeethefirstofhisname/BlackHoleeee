"""the layer with masts and wires without the one mast that stands blurred in the middle of the still. args: in.exr out.exr x0 x1 (pixels)"""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import numpy as np,OpenEXR; from dark import rd,pick
a,b,x0,x1=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); P=rd(a); O={}
for k,v in P.items():
    if 'Noisy' in k: continue
    v=np.array(v,np.float32); v[:,x0:x1]=1e10 if k.endswith('Depth.Z') else 0.; O[k]=v
OpenEXR.File({'compression':OpenEXR.ZIP_COMPRESSION,'type':OpenEXR.scanlineimage},O).write(b); Q=rd(b); print({k:v.shape for k,v in Q.items()},float(Q[pick(Q,'Combined.A')][:,x0:x1].max()))
