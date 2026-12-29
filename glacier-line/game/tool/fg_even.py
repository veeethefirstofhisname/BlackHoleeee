"""fg_even.py WHO … : finished figures whose cloth still has small stains in its colour (a suit like felt, a cotton shirt like suede): takes them out of the pictures <who>_cloth_N_colour, as fg_worn.even() does for every new figure. Also the coarse glitter of leather in the normal pictures of shoes and belts (fg_worn.leather()). Marks <who>.json with "even": 1 and "leather": 1 and never does it twice.   PEOPLE=folder of the figures"""
import sys,os,glob,json,importlib.util,numpy as np,cv2
sys.dont_write_bytecode=True; T=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,T); B=os.environ.get('B3D','/tmp/claude-0/s/952884577171/scratchpad/b3d'); D=os.environ.get('PEOPLE',B+'/game/people').rstrip('/')+'/'
import fg_worn,fg_fbx as X; from fg_lib import spread
def wardrobe(who):
    d=dict(tee='jersey',shirt='linen',jacket='twill',pants='twill',knit='knit',fleece='fleece',blazer='suiting'); os.environ.setdefault('GP_WEAR','all'); q=importlib.util.spec_from_file_location('gp_wear',next(p for p in(B+'/py/gp_wear.py',T+'/gp/gp_wear.py') if os.path.exists(p))); m=importlib.util.module_from_spec(q); q.loader.exec_module(m)
    return {who+'_'+n:g.get('stuff',d[g['kind']]) for g in m.WEAR[who]['wear'] if g['kind'] in d for n in((g['kind'],'jacket') if g['kind'] in('blazer','fleece') else (g['kind'],))}
def mesh(who):
    R=X.load(D+who+'.fbx'); O=R['Objects']; g=[n for n in O.kids if n.name=='Geometry'][0]; nm=lambda n:n.p[1].split('\0')[0]; ids={n.p[0]:n for n in O.kids}; V=g['Vertices'].p[0].reshape(-1,3)/X.AXES; F=g['PolygonVertexIndex'].p[0].reshape(-1,3).copy(); F[:,2]=~F[:,2]; m=g['LayerElementMaterial']['Materials'].p[0]
    mats=[nm(ids[c.p[1]]) for c in R['Connections'].kids if c.p[1] in ids and ids[c.p[1]].name=='Material']; L=g['LayerElementUV']; U=L['UV'].p[0].reshape(-1,2); ui=L['UVIndex'].p[0].reshape(-1,3) if L.find('UVIndex') else np.arange(len(F)*3).reshape(-1,3); return V*(.01 if np.abs(V).max()>10 else 1.),F,m,mats,U,ui
for who in sys.argv[1:]:
    p=D+who+'.json'; J=json.load(open(p))
    raw=B+f'/out/raw21/{who}/raw.json'; raw=raw if os.path.exists(raw) else B+f'/out/fg_{who}/raw.json'
    if not os.path.exists(raw): print(who,'LEFT AS IT IS, no raw data that say which cloth it is'); continue
    names={k:s.get('names','') for k,s in json.load(open(raw))['slots'].items()}; stuff=wardrobe(who); V,F,m,mats,U,ui=mesh(who); told=[]
    if not J.get('leather'):
        for s in [k for k in J['slots'] if k.startswith('cloth_') and any(q in names.get(k,'') for q in('shoes','belt'))]:
            a=glob.glob(D+f'{who}_{s}_normal.*')[0]; o=cv2.imread(glob.glob(D+f'{who}_{s}_orm.*')[0])[...,1]; y=fg_worn.leather(cv2.imread(a),o); t=a.rsplit('.',1); n=t[0]+'.new.'+t[1]; assert cv2.imwrite(n,y,[cv2.IMWRITE_JPEG_QUALITY,96] if t[1]!='png' else [cv2.IMWRITE_PNG_COMPRESSION,7]); os.replace(n,a); told.append((names[s],'leather'))
        J['leather']=1; json.dump(J,open(p+'.new','w'),indent=1); os.replace(p+'.new',p)
    if J.get('even'): print(who,told,'is even already'); continue
    for s in [k for k in J['slots'] if k.startswith('cloth_')]:
        k=fg_worn.EVEN.get(stuff.get(names.get(s,''),''),0)
        if not k: continue
        j=[i for i,x in enumerate(mats) if x.endswith(s)][0]; q=np.nonzero(m==j)[0]; f=np.arange(3*len(q)).reshape(-1,3); v=V[F[q]].reshape(-1,3); uv=U[ui[q]].reshape(-1,2); a=glob.glob(D+f'{who}_{s}_colour.*')[0]; c=cv2.imread(a,cv2.IMREAD_UNCHANGED); S=len(c); im=c[...,2::-1].astype(np.float32)/255.; im=np.where(im<=.04045,im/12.92,((im+.055)/1.055)**2.4).astype(np.float32)
        a3=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1).sum(); e1,e2=uv[f[:,1]]-uv[f[:,0]],uv[f[:,2]]-uv[f[:,0]]; ppm=S*float(np.sqrt(np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]).sum()/a3)); mm=spread(uv,f,np.zeros((len(v),1),np.float32),S)[1]; on=mm>0
        o=fg_worn.even(im,on,np.where(on,np.float32(k),0),np.where(on,0,-1),ppm,lambda t,l:told.append((names[s],)+l[0][1:]),{0:s}); o=np.where(o<=.0031308,o*12.92,1.055*np.clip(o,1e-9,None)**(1/2.4)-.055); y=c.copy(); y[...,:3][on]=(np.clip(o[on],0,1)*255+.5).astype(np.uint8)[:,::-1]
        t=a.rsplit('.',1); n=t[0]+'.new.'+t[1]; assert cv2.imwrite(n,y,[cv2.IMWRITE_JPEG_QUALITY,96] if t[1]!='png' else [cv2.IMWRITE_PNG_COMPRESSION,7]); os.replace(n,a)
    J['even']=1; json.dump(J,open(p+'.new','w'),indent=1); os.replace(p+'.new',p); print(who,told,flush=True)
