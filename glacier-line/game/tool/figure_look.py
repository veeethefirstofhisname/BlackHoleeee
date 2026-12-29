"""figure_look.py: looks at a finished figure again without making it anew: python figure_look.py <file from figure.py save=...> <picture.jpg> [views ...] [without=slot,slot] [plain=1] [size=360x620]
views: front back side left sit sitside sitback drive bent chest collar seat hem shoes shoeside cuff backtop   (a sheet with all of them)
act:NAME[:seconds[:front|back|side|low|knee|armpit|armback]] = any movement of data/moves.bin (phone, photo, wave, read, crank, talk_1 ...) or walk, run, crouch; the bones come from data/people.json"""
import sys,os,pickle,math; sys.dont_write_bytecode=True; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); B=os.environ.get('GL_B','/tmp/claude-0/s/952884577171/scratchpad/b3d'); os.environ.setdefault('NUMBA_CACHE_DIR',B+'/out/numba')
import numpy as np,cv2; import fg_lib as L; from fg_lib import *; import fg_rig as rg
a=[x for x in sys.argv[1:] if '=' not in x]; o=dict(x.split('=',1) for x in sys.argv[1:] if '=' in x); S=pickle.load(open(a[0],'rb')); T,PIC,P,POSES,h=[S[k] for k in('T','PIC','P','POSES','height')]; w_,h_=map(int,o.get('size','360x620').split('x')); L.LIGHTS['back']=(0,150,40,(1.55,1.50,1.42)); L.LIGHTS['side']=(0,60,36,(1.55,1.50,1.42))
getattr(L,'SOFT',{}).update(back=getattr(L,'SOFT',{}).get('day',0),side=getattr(L,'SOFT',{}).get('day',0))
without=set(o.get('without','').split(','))
def posed(X): return {k:dict(G,**dict(zip(('v','n'),rg.bend(G['v'],G['n'],G['I'],G['Q'],P,X)))) for k,G in T.items() if k not in without}
def look(Y,eye,at,fov,light='day',w=w_,hh=h_,spp=6):
    D=[]
    for k,G in Y.items():
        c,n,m=PIC[k]['colour'],PIC[k].get('normal'),PIC[k].get('orm')
        if o.get('plain') and k.startswith('cloth'): c=np.full((64,64,3),dict(cloth_1=(200,120,120),cloth_2=(120,200,120),cloth_3=(120,120,200),cloth_4=(200,200,90))[k],np.uint8); n=None
        if o.get('noao') and m is not None: m=m.copy(); m[...,0]=255
        if o.get('nonormal'): n=None
        D.append(dict(v=G['v'],n=G['n'],uv=G['uv'],f=G['f'],colour=c,normal=n,orm=m,kind=S['KIND'].get(k,0),cut=k in('hair','brows','lashes','glasses')))
    return render(D,eye,at,fov,w,hh,spp,light)
C={}
def moving(n,sec):
    import subprocess,tempfile,json
    H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); r=subprocess.run([B+'/out/fg_pose',o.get('people',H+'/data/people.json'),S['who'],n,str(sec)],env=dict(os.environ,GL_DATA=H+'/data/'),capture_output=True,text=True); assert r.returncode==0,(n,r.stderr[-300:]); X={}
    for l in r.stdout.split('\n'):
        q=l.split()
        if len(q)==8: w,x,y,z=map(float,q[4:]); X[q[0]]=(np.array([float(k) for k in q[1:4]]),np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]]))
    return X
def pose(n):
    if n.startswith('act:') and n not in C: q=(n.split(':')+['2'])[1:3]; POSES[n]=moving(q[0],float(q[1])); C[n]=posed(POSES[n]); return C[n]
    if n not in C:
        if n=='bent':
            X={}; bx=lambda b,ax,g:X.__setitem__(b,rg.about(ax,g)); up=lambda b,c:unit(P[c]-P[b]); el=np.cross(up('upperarm_r','lowerarm_r'),up('lowerarm_r','hand_r')); bx('lowerarm_r',el,1.9); bx('upperarm_r',[1,0,0],.7); bx('upperarm_l',[0,1,0],1.15); bx('thigh_r',[1,0,0],1.35); bx('calf_r',[1,0,0],-1.7); C[n]=posed(rg.move(P,X))
        else: C[n]=posed(POSES[n])
    return C[n]
def view(v):
    if v.startswith('act:'):
        q=v.split(':')+['2','front']; k=':'.join(q[:3]) if len(v.split(':'))>2 else f'{q[0]}:{q[1]}:2'; how=v.split(':')[3] if v.count(':')>2 else 'front'; Y=pose(k); X=POSES[k]; g=X['pelvis'][0]*[1,1,0]; c=(X['spine_04'][0] if 'spine_04' in X else g+[0,0,1.2]); ah=np.cross([0,0,1],X['thigh_r'][0]-X['thigh_l'][0]); ah=ah/max(np.linalg.norm(ah),1e-6); rt=np.array([ah[1],-ah[0],0.])
        if how=='low': c=X['pelvis'][0]; return look(Y,c+ah*1.3+rt*.55+[0,0,.25],c-[0,0,.12],40)
        if how=='knee': c=X['calf_r'][0]; return look(Y,c+ah*.62+rt*.18+[0,0,.22],c,36,spp=10)
        if how in('armpit','armback'): c=X['upperarm_r'][0]-[0,0,.07]+rt*.01; s_=1 if how=='armpit' else -1; return look(Y,c+ah*.62*s_+rt*.22-[0,0,.10],c,34,'back' if s_<0 else 'day',spp=10)
        return look(Y,c+{'front':ah*1.35-rt*.45,'back':-ah*1.35+rt*.5,'side':rt*1.4+ah*.2}[how]+[0,0,.12],c+[0,0,.05],46,'back' if how=='back' else 'side' if how=='side' else 'day')
    st=POSES['']; mid=np.array([0,0,h*.50]); d=h*1.55; s=np.array([0,.20,.50]); sh=(P['neck_01']+0)*[0,1,1]; hip=P['pelvis']*[0,1,1]; near=.75
    if v=='front': return look(pose(''),mid+[-.25*d,d,.1],mid,38)
    if v=='back': return look(pose(''),mid+[-.4*d,-.9*d,.2],mid,38,'back')
    if v=='side': return look(pose(''),mid+[d,.12*d,.1],mid,38,'side')
    if v=='sit': return look(pose('_sit'),s+[.95,1.75,.45],s,38)
    if v=='lap': return look(pose('_sit'),s+[.35,1.25,.85],s+[-.05,.40,-.02],26)
    if v in('hipsit','hipdrive','hipback','hipbent'): q=np.array([0,.02,.50]) if v!='hipbent' else hip; return look(pose(dict(hipsit='_sit',hipdrive='_drive',hipback='_sit',hipbent='bent')[v]),q+([.75,.95,.05] if v!='hipback' else [.55,-1.05,.12]),q+[.08,.06,.0],32,'side' if v!='hipback' else 'back')      # where the hems of shirts and jackets meet the legs
    if v=='sitside': return look(pose('_sit'),s+[2.0,.1,.25],s,38,'side')
    if v=='sitback': return look(pose('_sit'),s+[.9,-1.9,.35],s,38,'back')
    if v=='drive': return look(pose('_drive'),s+[1.3,1.7,.35],s,40)
    if v=='bent': return look(pose('bent'),mid+[.8,2.4,.1],mid,42)
    c=sh-[0,0,.20*h/1.75]
    if v=='chest': return look(pose(''),c+[-.18,1.0,.05],c,36)
    if v=='backtop': return look(pose(''),c+[.2,-1.0,.1],c,36,'back')
    if v=='collar': c=sh+[0,.03,.03]; return look(pose(''),c+[-.2,.55,.06],c,34)
    if v=='seat': c=hip-[0,0,.02]; return look(pose(''),c+[.15,-.95,.0],c,38,'back')
    if v=='hem': c=hip+[0,0,.05]; return look(pose(''),c+[-.12,.95,.0],c,38)
    f=(P['foot_l']+P['foot_r'])/2*[1,1,0]+[0,.06,.10]
    if v=='shoes': return look(pose(''),f+[-.35,.80,.42],f,36)
    if v=='shoeside': return look(pose(''),f+[.85,.05,.18],f+[.0,0,0],36,'side')
    if v=='shoeback': return look(pose(''),f+[.25,-.85,.25],f,36,'back')
    if v=='wrist': c=st['hand_r'][0]+[0,0,.01]; return look(pose(''),c+[.30,.24,.08],c,20,spp=10)
    if v=='shoulder': c=st['upperarm_r'][0]+[-.03,.02,.02]; return look(pose(''),c+[.12,.50,.28],c,26)
    if v=='fly': c=hip+[0,.05,.01]; return look(pose(''),c+[.0,.60,.05],c,18,spp=10)
    if v=='cuff': c=st['hand_r'][0]+[0,0,.03]; return look(pose(''),c+[.35,.28,.06],c,34)
    if v in('face','face34','facesun','eye','top'):
        e=(st['eye_l'][0]+st['eye_r'][0])/2; c=e+[0,-.03,-.030]
        if v=='face': return look(pose(''),c+[.06,.60,.02],c,27,spp=10)
        if v=='face34': return look(pose(''),c+[-.40,.47,.02],c+[0,-.02,0],27,spp=10)
        if v=='facesun': return look(pose(''),c+[.38,.48,.03],c+[0,-.02,0],27,'sun',spp=10)
        if v=='top': return look(pose(''),c+[-.35,.35,.40],c+[0,-.04,.05],27,'sun',spp=10)
        q=e; return look(pose(''),q+[.03,.32,.01],q+[0,0,-.005],15,spp=12,hh=round(w_*.55))
    if v=='head': c=P['head']*[0,1,1]+[0,.05,.08]; return look(pose(''),c+[-.35,.75,.08],c,30)
    raise SystemExit('no view '+v)
V=a[2:] or 'front side back sit sitside bent'.split(); fit=lambda x:x if x.shape[0]==h_ else cv2.copyMakeBorder(x,0,h_-x.shape[0],0,0,cv2.BORDER_CONSTANT); sheet([fit(view(v)) for v in V],a[1],int(o.get('cols',min(len(V),6))),1600,V); print(S['who'],a[1],{k:len(G['f']) for k,G in T.items()})
