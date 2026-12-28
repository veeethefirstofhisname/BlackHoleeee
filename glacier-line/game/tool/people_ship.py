"""people_ship.py WHO ...|all [to FOLDER]     the finished figures (b3d/game/people, made by figure.sh) as the project hands them out: game/people/<who>.fbx, .json and the pictures, about a third as large and just as good to the eye.
fbx: without the stored tangents, because both importers of Unreal make them anew (gl_people.py).   normal, orm: jpg of the best quality without coarser colours.   hair: half as wide and high, which is still finer than a pixel from 25 cm away,
with what lies under the holes filled up so that no light edge comes in. Pictures with holes stay png.   The json tells the new names and sizes."""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import os,json,shutil,numpy as np,cv2,fg_fbx
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/people/'; OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'people','')
JPG=[cv2.IMWRITE_JPEG_QUALITY,95,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444,cv2.IMWRITE_JPEG_OPTIMIZE,1]
def slim(src,dst):
    """the same figure without tangents; read back and compared afterwards"""
    R=fg_fbx.load(src); G=[n for n in R['Objects'].kids if n.name=='Geometry'][0]; G.kids=[k for k in G.kids if k.name not in('LayerElementBinormal','LayerElementTangent')]; y=G['Layer']; y.kids=[k for k in y.kids if not(k.name=='LayerElement' and k['Type'].p[0] in('LayerElementBinormal','LayerElementTangent'))]
    fg_fbx.save(dst,R); a,b=[fg_fbx.load(p) for p in(src,dst)]; g=lambda r:[n for n in r['Objects'].kids if n.name=='Geometry'][0]
    for part,key in((None,'Vertices'),(None,'PolygonVertexIndex'),('LayerElementNormal','Normals'),('LayerElementUV','UV'),('LayerElementUV','UVIndex'),('LayerElementMaterial','Materials')):
        x,z=[(q if part is None else q[part])[key].p[0] for q in(g(a),g(b))]; assert np.array_equal(x,z),(src,key)
    fg_fbx.prove(dst)
def half(im):
    """half the size of a picture with holes: colours weighed by how much hair there is, and spread into the holes"""
    f=im.astype(np.float32); a=f[:,:,3:]/255; w=np.maximum(a,1e-3); size=(im.shape[1]//2,im.shape[0]//2); k=cv2.resize(w,size,interpolation=cv2.INTER_AREA)[:,:,None]; c=cv2.resize(f[:,:,:3]*w,size,interpolation=cv2.INTER_AREA)/k; a=cv2.resize(a,size,interpolation=cv2.INTER_AREA)
    hole=a<.02; m=(~hole).astype(np.float32); s,n=c*m[:,:,None],m.copy(); far=np.zeros_like(c); got=np.zeros(m.shape,bool)
    for r in(3,9,33,129): u=cv2.blur(s,(r,r)); q=cv2.blur(n,(r,r)); new=(q>1e-4)&~got; far[new]=u[new]/q[new][:,None]; got|=new
    c[hole]=np.where(got[hole][:,None],far[hole],c[~hole].mean(0)); return np.dstack([np.clip(np.round(c),0,255),np.round(a*255)]).astype(np.uint8)
def ship(who,out=OUT):
    os.makedirs(out,exist_ok=True); J=json.load(open(B+who+'.json')); [os.remove(out+f) for f in os.listdir(out) if f.split('.')[0]==who or f.startswith(who+'_')]; slim(B+who+'.fbx',out+who+'.fbx'); total=os.path.getsize(out+who+'.fbx'); before=os.path.getsize(B+who+'.fbx')
    for slot,s in J['slots'].items():
        for part,q in(s.get('pictures') or {}).items():
            f=q['file']; before+=os.path.getsize(B+f); im=cv2.imread(B+f,cv2.IMREAD_UNCHANGED); name=f
            if part=='colour':
                if slot=='hair' and im.shape[1]>2048: im=half(im); cv2.imwrite(out+f,im,[cv2.IMWRITE_PNG_COMPRESSION,9])
                else: shutil.copyfile(B+f,out+f)
            elif os.path.getsize(B+f)<60000 or im.ndim==3 and im.shape[2]==4: shutil.copyfile(B+f,out+f)
            else: name=f.rsplit('.',1)[0]+'.jpg'; assert cv2.imwrite(out+name,im,JPG if slot!='hair' else JPG[:1]+[90]+JPG[2:]); e=np.abs(cv2.imread(out+name).astype(int)-(im if im.ndim==3 else im[:,:,None])); assert e.mean()<4,(name,e.mean())
            q['file'],q['size'],q['bytes']=name,[im.shape[1],im.shape[0]],os.path.getsize(out+name); total+=q['bytes']
    json.dump(J,open(out+who+'.json','w'),indent=1); print('%-10s %5.1f MB, was %5.1f'%(who,total/1e6,before/1e6)); return total
if __name__=='__main__':
    a=sys.argv[1:]; out=OUT
    if 'to' in a: i=a.index('to'); out=os.path.join(a[i+1],''); a=a[:i]
    if a==['all']: import re; a=[w for w in re.findall(r"^GP\['?(\w+)|^ *(\w+)=dict\(sex",open(B.replace('game/people/','py/gp_cast.py')).read(),re.M) for w in w if w]; a=[w for w in dict.fromkeys(a) if os.path.isfile(B+w+'.fbx')]
    print('%.1f MB in %s'%(sum(ship(w,out) for w in a)/1e6,out))
