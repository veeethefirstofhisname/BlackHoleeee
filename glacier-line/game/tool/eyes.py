"""eyes: walks through the finished valley and looks at what is really drawn (data/world.bin and models/*.glm), the way Unreal draws it: one sided surfaces only from their front.
eyes.py all [threads]          everything: 25 to 40 minutes with 2 threads, below 3 GB
eyes.py prep                   builds eyes.cpp, writes the list of models and coarse copies for the distance (again after every change of data/world.bin or models/)
eyes.py points                 the eye points: ways, railway, shore, places of story/places.txt, rooms
eyes.py see [part of names]    looks from the points; only those whose name contains one of the words, if given (result: see_part.tsv, the table is made with it)
eyes.py way | feet             what stands in the free space of the ways and of the train | what floats or lies too deep
eyes.py table [see file]       groups everything: findings.json, findings.md
eyes.py pic out.jpg x,y,z,yaw,pitch[,fov] ...    fast pictures without materials: grey = front, red = the back of a surface is in front here (a hole in Unreal), magenta = nothing drawn. z with + = above the drawn ground
All results go to $EYES (default: work/eyes of the scratchpad)."""
import sys; sys.dont_write_bytecode=True; sys.path.insert(0,__file__.rsplit('/',1)[0]); import numpy as np,json,os,re,struct,lzma,subprocess,time,collections,multiprocessing as mp
H=__file__.rsplit('/',2)[0]+'/'; W=os.environ.get('EYES','/tmp/claude-0/s/952884577171/scratchpad/work/eyes').rstrip('/')+'/'; WHAT='land rock farland road bridge track wall tunnel stone house thing tree bush wood farwood stream lake fall spray'.split(); EX=W+'eyes'
clean=lambda s:re.sub('[^A-Za-z0-9_]','_',s.replace('-','m'))
def header(p):
    b=open(p,'rb'); b.read(4); return json.loads(b.read(struct.unpack('<I',b.read(4))[0]))
def listed():
    """models of the list: name, kind, what, radius, far, at, copies; and the matrices"""
    d=lzma.decompress(open(H+'data/world.bin','rb').read()); o=8; M=[]; G=[]
    for _ in range(struct.unpack_from('<I',d,4)[0]):
        l,=struct.unpack_from('<H',d,o); n=d[o+2:o+2+l].decode(); o+=2+l; k,w,s,_=struct.unpack_from('<4B',d,o); r,f=struct.unpack_from('<2f',d,o+4); M.append([n,k,w,r,f,struct.unpack_from('<3d',d,o+12)]); o+=36
    n,=struct.unpack_from('<I',d,o); o+=4
    for _ in range(n): m,c=struct.unpack_from('<2I',d,o); G.append((m,np.frombuffer(d,'<f4',12*c,o+8).reshape(c,3,4))); o+=8+48*c
    return M,G
def coarse(job):
    """two copies with fewer corners, borders kept: 3 cm and 30 cm"""
    p,out=job
    if os.path.exists(out+'_2') and os.path.getmtime(out+'_2')>os.path.getmtime(p): return
    import glm,meshoptimizer as mo; q,v,n,c,f=glm.read(p); u,i=np.unique(np.round(v,5),axis=0,return_inverse=True); i=i.ravel(); u=u.astype(np.float32); F=[(a,i[f[a:a+b]]) for _,a,b in q['parts']]; last=sum(len(x) for _,x in F)
    opt=mo.SIMPLIFY_LOCK_BORDER|mo.SIMPLIFY_ERROR_ABSOLUTE; prune=getattr(mo,'SIMPLIFY_PRUNE',8)
    for k,e in((1,.03),(2,.3)):
        P=[]; tot=0; far_house=k==2 and p.split('/models/')[1].split('/')[0] not in('land','far','crag','water','road')
        for a,x in F:
            x=x[(x[:,0]!=x[:,1])&(x[:,1]!=x[:,2])&(x[:,0]!=x[:,2])]
            if len(x)>60:
                s=x.astype(np.uint32).ravel().copy(); o=np.empty(s.size,np.uint32); r=np.zeros(1,np.float32); m=mo.simplify(o,s,u,target_index_count=0,target_error=e,options=opt|(prune if far_house else 0),result_error=r); y=o[:m].reshape(-1,3).copy(); x=y if len(y) or far_house else x
            P.append((tot,len(x),x)); tot+=len(x)
        g=np.concatenate([x for _,_,x in P]) if tot else np.zeros((0,3),int); w,j=np.unique(g,return_inverse=True); 
        with open(out+'_%d'%k,'wb') as fo: fo.write(struct.pack('<3I',len(w),tot,len(P))+np.array([[a,b] for a,b,_ in P],'<u4').tobytes()+u[w].astype('<f4').tobytes()+j.reshape(-1,3).astype('<u4').tobytes())
def prep():
    t=time.time(); os.makedirs(W+'lod',exist_ok=True); s=__file__.rsplit('/',1)[0]+'/eyes.cpp'
    if not os.path.exists(EX) or os.path.getmtime(EX)<os.path.getmtime(s): subprocess.check_call(['g++','-std=c++20','-O3','-march=native','-ffp-contract=off','-pthread',s,'-o',EX+'.new']); os.replace(EX+'.new',EX)
    if os.path.lexists(W+'world.bin'): os.remove(W+'world.bin')
    os.symlink(H+'data/world.bin',W+'world.bin'); M,G=listed(); mi=json.load(open(H+'looks/materials.json')); ma={m['name']:m for m in mi['masters']}; ins={i['name']:ma[i['master']] for i in mi['instances']}; J=[]; L=[]
    for n,k,w,r,f,at in M:
        p=H+'models/'+n+'.glm'; q=header(p); fl=''; big=q['nt']>3000 and WHAT[w] not in('tree','bush','wood','farwood'); o=W+'lod/'+clean(n.replace('/','__')); big and J.append((p,o))
        for a in q['parts']: m=ins.get('MI_%s__%s'%(clean(q['lib']),clean(a[0]))); fl+=str(0 if m is None else 1*m['two_sided']+2*(m['kind'] in('masked','foliage'))+4*(m['kind'] in('glass','spray','fall')))
        L.append('\t'.join([n,str(w),str(k),p,fl or '1','|'.join(a[0] for a in q['parts']) or '-',o+'_1' if big else '-',o+'_2' if big else '-']))
    open(W+'models.txt','w').write('\n'.join(L)+'\n'); J=list(dict.fromkeys(J))
    with mp.get_context('spawn').Pool(3) as p: [0 for _ in p.imap_unordered(coarse,J,4)]
    print('prep',len(M),'models',len(J),'coarse',round(time.time()-t),'s')
def line(n):
    b=open(H+'data/'+n+'.line','rb').read(); k,x0,st=struct.unpack_from('<Idd',b,4); return x0+st*np.arange(k),np.frombuffer(b,'<f8',3*k,24).reshape(-1,3),np.frombuffer(b,np.uint8,k,24+28*k)
LINES=sorted(f[:-5] for f in os.listdir(H+'data') if f.endswith('.line'))
def side(P):
    d=np.gradient(P,axis=0); h=np.hypot(d[:,0],d[:,1]); return d[:,:2]/h[:,None]
def places():
    """places of the story that lie in the world: name, x y z (z None + above ground), kind"""
    o={}; at={}
    for l in open(H+'story/places.txt',encoding='utf-8'):
        q=l.split('#')[0].split()
        if len(q)<4: continue
        n,k,w=q[:3]
        if w.startswith('at:'): at[n]=w[3:]; continue
        if w.startswith('in:') or w=='-': continue
        if re.match(r'^-?\d',w): c=w.split(','); o[n]=(float(c[0]),float(c[1]),float(c[2]),c[2].startswith('+'),k); continue
        a=w.split(':'); f=a[0] if a[0] in('rail','siding') else a[0]+'_'+a[1]; r=a[1:] if a[0] in('rail','siding') else a[2:]; x,P,_=line(f); s=float(r[0]); u=[float(v) for v in r[1].split(',')] if len(r)>1 else [0,0]; i=int(np.clip(round(s-x[0]),0,len(x)-1)); t=side(P)[i]; p=P[i]; o[n]=(p[0]+t[1]*u[0],p[1]-t[0]*u[0],p[2]+u[1],False,k)
    return o
def built(P):
    """the ledge was built beside its line, where the cliff allows it: the middle of its steps"""
    import glm; V=[]; M,G=listed(); at={M[m][0]:g[0] for m,g in G if len(g)}
    for f in sorted(os.listdir(H+'models/story')):
        if f.startswith('gallery_ledge_'): h,v,n,c,g=glm.read(H+'models/story/'+f); [V.append(v[np.unique(g[a:a+k])]@at['story/'+f[:-4]][:,:3].T+at['story/'+f[:-4]][:,3]) for s,a,k in h['parts'] if s in('gallery_floor_out','gallery_timber_out')]
    V=np.concatenate(V); t=side(P); O=[]
    for p,q in zip(P,t):
        d=V-p; m=(abs(d[:,:2]@q)<.35)&(np.hypot(d[:,0],d[:,1])<4)&(abs(d[:,2])<1.6); O.append([*V[m,:2].mean(0),np.percentile(V[m,2],80)] if m.sum()>8 else [np.nan]*3)
    O=np.array(O); return O[~np.isnan(O[:,0])]
def points():
    E=[]; add=lambda n,x,y,z,d:E.append('%s %.3f %.3f %.3f %.2f'%(n,x,y,z,d)); near=[]; ways=[]; STEP=dict(road=30,lane=22,path=20); from roads import height; hg=height()
    for f in LINES:
        x,P,fl=line(f); P=built(P) if f=='path_ledge' else P; t=side(P); kind=f.split('_')[0]
        for i in range(0,len(P),25): near.append(P[i])
        for i in range(len(P)):
            if kind in STEP: ways.append('%s %d %.3f %.3f %.3f %.5f %.5f %.2f %.2f %.2f'%(f,x[i],*P[i],*t[i],.5 if kind=='path' else 1.2,.40,1.95 if kind=='path' else 2.6))
            else: ways.append('%s %d %.3f %.3f %.3f %.5f %.5f 1.50 .20 3.90'%(f,x[i],*P[i],*t[i]))
        if kind in STEP:
            g=f in('path_gallery','path_ledge')
            for i in range(0,len(P),8 if g else STEP[kind]): add(('!' if f=='path_gallery' and 14<i<len(P)-3 else '')+f+':%d'%x[i],*P[i],1.5)
        else:
            for i in range(0,len(P),60):
                if f=='siding' and x[i]<240: continue
                tun=fl[i]&1; m=min(i+30,len(P)-1)
                if tun:
                    inside=all(fl[max(0,i-20):i+21]&1); n=('!' if inside else '')+f+':%d'%x[i]; add(n+'_train',P[i,0],P[i,1],P[i,2]+2.7,0); add(n+'_foot',P[i,0]+1.1*t[i,1],P[i,1]-1.1*t[i,0],P[i,2]+1.5,0)
                else:
                    for s in(-1,1):
                        add(f+':%d_train%+d'%(x[i],s),P[i,0]+s*.9*t[i,1],P[i,1]-s*.9*t[i,0],P[i,2]+2.7,0)
                        if not fl[m]&3: add(f+':%d_foot%+d'%(x[m],s),P[m,0]+s*2.7*t[m,1],P[m,1]-s*2.7*t[m,0],P[m,2],3)
                    if fl[i]&2: add(f+':%d_deck'%x[i],P[i,0]+2.1*t[i,1],P[i,1]-2.1*t[i,0],P[i,2]+1.5,0)
    # shore of the lake: where the ground goes through zero, 14 m outside
    import cv2; step=16; X,Y=np.meshgrid(np.arange(-3900,3900,step),np.arange(1500,6200,step)); Z=np.asarray(hg(X.ravel().astype(float),Y.ravel().astype(float))).reshape(X.shape); w=(Z<-.2).astype(np.uint8); n,lab,st,_=cv2.connectedComponentsWithStats(w); k=1+np.argmax(st[1:,4]); w=cv2.erode((lab==k).astype(np.uint8),np.ones((3,3),np.uint8)); c=max(cv2.findContours(w,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0]
    for i in range(0,len(c),300//step): add('shore:%d'%i,X[0,c[i,0]],Y[c[i,1],0],1.75,0)
    for n,(x,y,z,up,k) in places().items():
        z=float(np.asarray(hg(np.array([x]),np.array([y])))[0])+z if up else z
        if k in('thing',): add('place_'+n,x+.0,y,z+.02,0)
        else: add('place_'+n,x,y,z+.05,1.0)
    R=[]
    for n,(x,y,z,up,k) in places().items():
        if not up and k!='vehicle': R.append('%s %.3f %.3f %.3f %.2f'%(n,x,y,z+(.0 if k=='thing' else .3),1.3))
    open(W+'seeds.txt','w').write('\n'.join(R)+'\n'); open(W+'near.txt','w').write('\n'.join('%.2f %.2f %.2f'%tuple(p) for p in near)); open(W+'ways.txt','w').write('\n'.join(ways)); r=subprocess.run([EX,W[:-1],'room',W+'seeds.txt',W+'rooms.txt'],check=True)
    seen=set(); m=0
    for l in open(W+'rooms.txt'):
        q=l.split()
        if q[0]=='#': continue
        p=tuple(int(np.floor(float(a)/1.2)) for a in q[1:4])
        if p in seen: continue
        seen.add(p); E.append(('!' if re.match('!(siding_|gate_|rock_|drain|beat_gate|iron|door_wheel|tunnel_m)',q[0]) else '')+'room_'+l.strip()[1:]); m+=1
    open(W+'eyes.txt','w').write('\n'.join(E)+'\n'); print('eye points',len(E),'of these in rooms',m,collections.Counter(re.sub('[:].*','',e.split()[0].lstrip('!')) if ':' in e else e.split('_')[0] for e in E))
def see(words,threads):
    if words: E=[l for l in open(W+'eyes.txt') if any(w in l.split()[0] for w in words)]; open(W+'eyes_part.txt','w').writelines(E); print(len(E),'points')
    subprocess.check_call([EX,W[:-1],'see',W+('eyes_part.txt' if words else 'eyes.txt'),W+('see_part.tsv' if words else 'see.tsv'),str(threads)])
def fam(n):
    n=re.sub(r'(land/g|far/f|crag/c|track/[a-z]+|water/[a-z]+)[-_\d]+.*',lambda m:m.group(1)+'*',n); return re.sub(r'(tube_rock|tube_lining|tube_niche|tube_rib|ballast|panel_open|panel_via|gallery_tube|siding_tunnel|road_\w+?|pier_road|pier_rail|wall|parapet|coping|stones|rock_face)_\d+(_\d+)?$',r'\1*',n)
def table(f='see.tsv',most='30'):
    """findings of one cause together, the largest first"""
    A={}; inside={l.split('\t')[1] for l in open(W+f) if l.startswith('inside')}
    def put(k,key,share,dist,eye,at,extra=''):
        q=A.setdefault((k,)+key,dict(kind=k,what=' / '.join(key),share=0.,times=0,near=1e9,most=0.,at=None,eye=None,extra='',places=[])); q['share']+=share; q['times']+=1; q['near']=min(q['near'],round(dist,2))
        if share>q['most']: q['most']=share; q['at']=at; q['eye']=eye; q['extra']=extra
        q['places'].append((round(share,6),eye[0],at))
    for l in open(W+f):
        q=l.rstrip('\n').split('\t'); k=q[0]; e=(q[1],)+tuple(float(a) for a in q[2:5])
        if q[1] in inside and k!='inside': continue
        if k in('back','near'): put(k,(fam(q[5]),re.sub(r'\.\d+$','',q[6])),float(q[9]),float(q[10]),e,[float(a) for a in q[11:14]],q[5]+', nothing behind it %s of %s px'%(q[14],q[8]))
        elif k=='hole': put('hole '+q[5],('+'.join(sorted({fam(a) for a in q[6].split('+')[:2]})),),float(q[8]),float(q[9]),e,[float(a) for a in q[10:13]],q[6]+' px '+q[7]+' backs '+q[13]+' dir '+q[14])
        elif k=='same': put(k,(fam(q[5].split(':')[0])+':'+q[5].split(':')[1],fam(q[6].split(':')[0])+':'+q[6].split(':')[1]),float(q[9]),float(q[10]),e,[float(a) for a in q[11:14]],'gap mm %.1f'%(1000*float(q[15])))
        elif k=='ground':
            if abs(float(q[5]))>.08 and not q[1].startswith(('rail','siding','place','shore')): put('step',(q[1].split(':')[0].lstrip('!'),),abs(float(q[5]))/100,0,e,[*e[1:]],'drawn ground is %s m above the line'%q[5])
        elif k=='noground' and not q[1].startswith(('rail','siding')): put(k,(q[1],),.01,1,e,[*e[1:]])
        elif k=='inside': put(k,(q[1].split(':')[0],),float(q[5]),1,e,[*e[1:]])
    O=sorted(A.values(),key=lambda q:-q['share']); 
    for q in O: q['places']=sorted(q['places'],reverse=True)[:12]
    tag='' if f=='see.tsv' else '_part'
    for n in('feet','way'):
        if not tag and os.path.exists(W+n+'.tsv'): O+=[dict(kind=n,row=l.rstrip('\n').split('\t')) for l in open(W+n+'.tsv')]
    json.dump(O,open(W+'findings%s.json'%tag,'w'),indent=0)
    with open(W+'findings%s.md'%tag,'w') as o:
        for k in dict.fromkeys(q['kind'] for q in O):
            Q=[q for q in O if q['kind']==k]; o.write('\n## %s (%d)\n\n'%(k,len(Q)))
            if k in('feet','way'): o.writelines('| '+' | '.join(q['row'])+' |\n' for q in Q[:400]); continue
            o.write('| what | seen | sum %% of picture | most %% | nearest m | at | eye | note |\n|---|---|---|---|---|---|---|---|\n'.replace('%%','%'))
            for q in Q[:200]: o.write('| %s | %d | %.3f | %.3f | %.1f | %s | %s | %s |\n'%(q['what'],q['times'],100*q['share'],100*q['most'],q['near'],','.join('%.1f'%a for a in q['at']),q['eye'][0],q['extra'][:110]))
    for k in dict.fromkeys(q['kind'] for q in O):
        if k in('feet','way'): continue
        Q=[q for q in O if q['kind']==k]; print('##',k,len(Q)); [print(' %s|%d|%.3f|%.3f|%.1fm|%s|%s|%s'%(q['what'][:70],q['times'],100*q['share'],100*q['most'],q['near'],','.join('%.0f'%a for a in q['at']),q['eye'][0][:24],q['extra'][:60])) for q in Q[:int(most)]]
def pic(out,views):
    import cv2; I=[]; N=768
    for s in views:
        x,y,z,yaw,pit,*r=s.split(','); fov=float(r[0]) if r else 70.; x,y=float(x),float(y)
        if z[0]=='+': from roads import height; z=float(np.asarray(height()(np.array([x]),np.array([y])))[0])+float(z)
        subprocess.check_call([EX,W[:-1],'pic',str(x),str(y),str(z),W+'pic.bin',str(N)]); a=np.fromfile(W+'pic.bin','<f4').reshape(6,N,N,8); yaw,pit=np.radians(float(yaw)),np.radians(float(pit)); w,h=960,540; u=np.tan(np.radians(fov/2)); F=np.array([np.sin(yaw)*np.cos(pit),np.cos(yaw)*np.cos(pit),np.sin(pit)]); R=np.array([np.cos(yaw),-np.sin(yaw),0]); U=np.cross(R,F); i,j=np.meshgrid((np.arange(w)+.5)/w*2-1,(1-(np.arange(h)+.5)/h*2)*h/w); d=F+R*(i*u)[...,None]+U*(j*u)[...,None]
        B=np.array([[[1,0,0],[0,0,1],[0,1,0]],[[0,-1,0],[0,0,1],[1,0,0]],[[-1,0,0],[0,0,1],[0,-1,0]],[[0,1,0],[0,0,1],[-1,0,0]],[[1,0,0],[0,-1,0],[0,0,1]],[[1,0,0],[0,1,0],[0,0,-1]]],float); f=np.argmax(d@B[:,2].T,-1); q=np.einsum('hwij,hwj->hwi',B[f],d); a_=a[f,np.clip(((1-q[...,1]/q[...,2])*N/2).astype(int),0,N-1),np.clip(((1+q[...,0]/q[...,2])*N/2).astype(int),0,N-1)]
        L=np.array([.45,-.35,.82]); s_=.35+.6*np.clip(a_[...,1:4]@L,0,1); hue=(a_[...,4]*47)%180; g=np.stack([hue,np.full_like(hue,60),np.clip(s_*230,0,255)],-1).astype(np.uint8); g=cv2.cvtColor(g,cv2.COLOR_HSV2BGR); fog=np.clip(a_[...,0]/3000,0,1)[...,None]*.6; g=g*(1-fog)+np.array([235,215,190])*fog; e=a_[...,0]>1e29; g[e]=(240,225,205); g[e&(d[...,2]<0)]=(255,0,255); b=a_[...,5]*1.0005+.004<a_[...,0]; g[b]=g[b]*.35+np.array([30,30,255])*.65; I.append(g.astype(np.uint8))
    c=2 if len(I)>1 else 1; I+=[I[0]*0]*(-len(I)%c); cv2.imwrite(out,np.vstack([np.hstack(I[k:k+c]) for k in range(0,len(I),c)]),[1,88])
if __name__=='__main__':
    a=sys.argv[1:] or ['']; T=int(os.environ.get('T','2'))
    if a[0]=='all': T=int(a[1]) if len(a)>1 else T; prep(); points(); see([],T); [subprocess.check_call([EX,W[:-1],k,W+k+'.tsv']) for k in('way','feet')]; table()
    elif a[0]=='prep': prep()
    elif a[0]=='points': points()
    elif a[0]=='see': see(a[1:],T); table('see_part.tsv' if a[1:] else 'see.tsv')
    elif a[0] in('way','feet'): subprocess.check_call([EX,W[:-1],a[0],W+a[0]+'.tsv'])
    elif a[0]=='table': table(*a[1:])
    elif a[0]=='pic': pic(a[1],a[2:])
    else: print(__doc__)
