"""people who really walk: each one is built standing, then moved by their own bones through one full double step (32 moments).
The planted foot stays where it is on the ground: heel first, flat, then over the ball of the foot; the knee comes out of the leg lengths."""
import sys; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import cast; from cast import *
NP=32; H_=dict(armL='free',armR='free'); cast.ARM['free']=((.34,.02,-1),(.20,-.14,-1),(.14,-.14,-1),(-1,.1,0),.55)
cast.EXTRA.update(
 w0=('p06','plain',S(**H_,yaw=.12,pitch=-.03),dict(pack=(.20,.03,.05),hair=('ponytail01',.36,.05,.13))),
 w1=('p14','plain',S(**H_,yaw=-.10,pitch=-.03),dict(clothes=[('male_casualsuit05',S(tex='s00b')),('shoes02',{})])),
 w2=('p12','plain',S(**H_,yaw=.05,pitch=-.05),dict(clothes=[('toigo_male_suit_3',S(hue=.5,sat=1.,val=.9)),('shoes03',{})])),
 w3=('p13','plain',S(**H_,yaw=.16,pitch=-.02),{}),
 w4=('p16','plain',S(**H_,yaw=-.16,pitch=-.02),dict(clothes=[('toigo_basic_tucked_t-shirt',S(col=(.36,.05,.07),k=.9)),('toigo_wool_pants',{}),('shoes05',{})])),
 w5=('p05','plain',S(**H_,yaw=.0,pitch=-.03),{}),
 w6=('p10','plain',S(**H_,yaw=-.05,pitch=-.03),dict(clothes=[('male_casualsuit03',S(tex='s02')),('shoes01',{})],pack=(.05,.09,.05))),
 w7=('p02','plain',S(**H_,yaw=.08,pitch=-.05),{}))
def track(S_,ha,k=1.):
    """ankle of one foot against the moving body: forward, height and foot pitch (toes up positive) for phase 0..1, heel strike at 0"""
    from scipy.interpolate import PchipInterpolator,CubicHermiteSpline
    hb,bb=.045*k,.130*k; c0=.27*S_; T3=.62
    def st(f):
        a=c0-S_*f
        if f<.09: p=math.radians(18)*(1-f/.09); return a-hb+hb*math.cos(p)-ha*math.sin(p),hb*math.sin(p)+ha*math.cos(p),p
        if f<.36: return a,ha,0.
        q=math.radians(54)*((f-.36)/(T3-.36))**1.6; return a+bb-bb*math.cos(q)+ha*math.sin(q),bb*math.sin(q)+ha*math.cos(q),-q
    e=1e-3; A,B_=np.array(st(T3)),np.array(st(0.)); dA,dB=(A-np.array(st(T3-e)))/e,(np.array(st(e))-B_)/e; ya=CubicHermiteSpline([T3,1.],[A[0],B_[0]],[dA[0],dB[0]]); yz=PchipInterpolator([T3,.70,.80,.90,1.],[A[1],ha+.090*k,ha+.062*k,ha+.030*k,B_[1]]); yp=PchipInterpolator([T3,.67,.76,.85,.95,1.],[A[2],-math.radians(58),-math.radians(30),-math.radians(2),math.radians(17),B_[2]])
    return lambda f:(lambda f:st(f) if f<T3 else (float(ya(f)),float(yz(f)),float(yp(f))))(f%1.)
def leg(rig,s,T):
    B=rig.pose.bones; S0,E,W=(B[b+s].head.copy() for b in('upperleg01.','lowerleg01.','foot.')); T=Vector(T); a,b=(E-S0).length,(W-E).length; d=min((T-S0).length,(a+b)*.9985); u=(T-S0).normalized(); x=(a*a-b*b+d*d)/(2*d); h=math.sqrt(max(a*a-x*x,0)); w=Vector((0,-1,0)); w=(w-u*w.dot(u)).normalized(); E2=S0+u*x+w*h; T2=S0+u*d
    turn(rig,'upperleg01.'+s,(E-S0).rotation_difference(E2-S0)); E,W=B['lowerleg01.'+s].head.copy(),B['foot.'+s].head.copy(); turn(rig,'lowerleg01.'+s,(W-E).rotation_difference(T2-E)); return (T2-T).length,math.degrees(math.pi-math.acos(max(-1,min(1,(a*a+b*b-d*d)/(2*a*b)))))
DATA={}
def bones(L):
    """weights of the undressed body and what every bone does during the step"""
    rig,o,sh,name=L['rig'],L['o'],np.array(L['sh']),L['name']; B=rig.pose.bones; b=whole(o); me=b.data; v=cov(b)+sh; gn=[g.name for g in o.vertex_groups]; bn=[p.name for p in B]; ix={n:i for i,n in enumerate(bn)}; W=np.zeros((len(v),len(bn)),np.float32)
    for q in me.vertices:
        for g in q.groups:
            n=gn[g.group]
            if n in ix: W[q.index,ix[n]]+=g.weight
    W/=np.maximum(W.sum(1,keepdims=True),1e-6); bpy.data.objects.remove(b,do_unlink=True); BS={p.name:p.matrix_basis.copy() for p in B}; M0={p.name:p.matrix.copy() for p in B}; z0=-sh[2]; lg=(B['upperleg01.L'].head-B['lowerleg01.L'].head).length+(B['lowerleg01.L'].head-B['foot.L'].head).length; S_=1.52*lg; ha=(B['foot.L'].head.z+B['foot.R'].head.z)/2-z0; TR=track(S_,ha,lg/.85); D=np.zeros((NP,len(bn),3,4)); rep=[]; c=np.cos; cx=(B['foot.L'].head.x+B['foot.R'].head.x)/2; cy=(B['foot.L'].head.y+B['foot.R'].head.y)/2
    for i in range(NP):
        ph=i/NP; w=2*math.pi*ph
        for p in B: p.matrix_basis=BS[p.name]
        upd(); yw=.085*c(w); ls=.045*math.sin(w+.35); rot(rig,'root',(0,0,1),yw); rot(rig,'root',(0,1,0),ls); pb=B['root']; pb.matrix=Matrix.Translation((-.017*c(w-2*math.pi*.31),0,-.030+.017*c(2*w-4*math.pi*.31)))@pb.matrix; upd()
        for q in('spine05','spine04','spine03','spine02','spine01'): rot(rig,q,(0,0,1),-yw*1.8/5); rot(rig,q,(0,1,0),-ls/5); rot(rig,q,(1,0,0),.045/5)
        for q in('neck01','neck02','head'): rot(rig,q,(0,0,1),yw*.8/3); rot(rig,q,(1,0,0),-.045/3)
        for s,x,f in(('R',-1,ph),('L',1,(ph+.5)%1.)):
            a,z,p=TR(f); F0=M0['foot.'+s]; rep.append(leg(rig,s,(cx+x*.052,cy-a,z0+z))); fb=B['foot.'+s]; fb.matrix=Matrix.Translation(fb.head)@(Matrix.Rotation(-p,3,'X')@F0.to_3x3()).to_4x4(); upd()
            if p<0: [rot(rig,q.name,(1,0,0),p*.85) for q in B if q.name.startswith('toe') and q.name.endswith('-1.'+s)]
            sw=(-.36 if s=='R' else .36)*c(w)+.03; rot(rig,'upperarm01.'+s,(0,1,0),x*.24); rot(rig,'upperarm01.'+s,(1,0,0),-sw); rot(rig,'lowerarm01.'+s,(1,0,0),-(.05+.17*max(0,sw/.36+.15)))
        for k,p in enumerate(B): m=p.matrix@M0[p.name].inverted(); D[i,k]=(Matrix.Translation(Vector(sh))@m@Matrix.Translation(-Vector(sh)))[:3] if False else np.array(Matrix.Translation(Vector(sh))@m@Matrix.Translation(-Vector(sh)))[:3]
    for p in B: p.matrix_basis=BS[p.name]
    upd(); print('  walk',name,'leg',round(lg,3),'step cycle',round(S_,3),'m, foot off its mark up to',round(max(r_[0] for r_ in rep)*1000,1),'mm, knee',round(min(r_[1] for r_ in rep)),'to',round(max(r_[1] for r_ in rep)),'deg'); DATA.clear(); DATA.update(v=v,W=W,bn=bn,D=D,S=S_,head=ix['head'],back=ix['spine02'],hz=float(M0['head'].translation.z+sh[2]),stiff=[q.name for q in L['W'].values()])
def dress(L):
    """give every piece its bones; pieces with many points get thinned first"""
    from scipy.spatial import cKDTree; name,CF=L['name'],L['CF']; T=cKDTree(DATA['v']); W=DATA['W']; out={}; N=0; dg=bpy.context.evaluated_depsgraph_get(); keep=[o for o in CF.objects]; tot=sum(len(o.data.vertices) for o in keep if o.type=='MESH'); q_=min(1.,float(os.environ.get('POINTS','70000'))/tot)
    for k,o in enumerate(keep):
        stiff=any(o.name.startswith(q) for q in DATA['stiff']) or 'cap' in o.name.split('.')[-1]; o.name=f'{name}_{k:02d}_'+o.name.split('.')[-1][:24]
        if o.type!='MESH' and 'armhair' in o.name: CF.objects.unlink(o); continue            # too fine to be seen from where people walk
        if o.type!='MESH': n=len(o.data.points); out[o.name+'|i']=np.full((n,1),DATA['head'],np.int16); out[o.name+'|w']=np.ones((n,1),np.float32); continue
        me=o.data; at='trunk' in me.attributes; rigid=DATA['back'] if o.name.endswith('_props') else None
        if len(me.vertices)>6000 and rigid is None and q_<1:
            m=o.modifiers.new('thin','DECIMATE'); m.ratio=q_; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); nm=bpy.data.meshes.new_from_object(e,preserve_all_data_layers=True,depsgraph=dg); assert len(nm.vertices),o.name; ms=list(me.materials); o.modifiers.clear(); o.data=nm; nm.materials.clear(); [nm.materials.append(x) for x in ms]; nm.polygons.foreach_set('use_smooth',np.ones(len(nm.polygons),bool)); me=nm
            if at and any(x.name.startswith('underlayer') for x in ms): print('  underlayer faces',underlayer(me))
        v=cov(o); N+=len(v)
        if not len(v): print('  empty',o.name); CF.objects.unlink(o); continue
        if rigid is None and (stiff or v[:,2].min()>DATA['hz']-.03): rigid=DATA['head']                       # eyes, brows, hair, spectacles go with the head
        if rigid is not None: I,Q=np.full((len(v),1),rigid),np.ones((len(v),1))
        else:
            d,j=T.query(v,k=8); g=1/np.maximum(d,.0015)**2; g/=g.sum(1,keepdims=True); A=np.zeros((len(v),W.shape[1]),np.float32)
            for m_ in range(8): A+=W[j[:,m_]]*g[:,m_,None]
            if 'skin' not in o.name:                                                    # cloth never sticks to a hand that swings past it
                from scipy.sparse import coo_matrix as cm_; from scipy.sparse.csgraph import connected_components as cc_; e_=np.empty(len(me.edges)*2,np.int64); me.edges.foreach_get('vertices',e_); e_=e_.reshape(-1,2)
                lb=cc_(cm_((np.ones(len(e_)),(e_[:,0],e_[:,1])),shape=(len(v),)*2),directed=False)[1]; bz,tz=np.full(lb.max()+1,9.),np.full(lb.max()+1,-9.); np.minimum.at(bz,lb,v[:,2]); np.maximum.at(tz,lb,v[:,2]); low=((bz<.45)&(tz<.80*v[:,2].max()+.12))[lb]      # a suit is one mesh of trousers and jacket: only the trousers never follow an arm
                nm_=DATA['bn']; A[:,[i for i,n in enumerate(nm_) if n.startswith(('finger','metacarpal'))]]=0; A[np.ix_(np.nonzero(low)[0],[i for i,n in enumerate(nm_) if n.startswith(('upperarm','lowerarm','wrist','clavicle','shoulder'))])]=0; z_=A.sum(1)<.15; print('  cloth',o.name,'pieces',[(int((lb==c_).sum()),round(float(bz[c_]),2),round(float(tz[c_]),2),bool(low[lb==c_][0])) for c_ in np.argsort(-np.bincount(lb))[:5]])
                if z_.any(): ok_=np.nonzero(~z_)[0]; A[z_]=A[ok_[cKDTree(v[ok_]).query(v[z_])[1]]]
                A/=np.maximum(A.sum(1,keepdims=True),1e-6)
            e=np.empty(len(me.edges)*2,np.int64); me.edges.foreach_get('vertices',e); e=e.reshape(-1,2); dg_=np.maximum(np.bincount(e.ravel(),minlength=len(v)),1)[:,None]; at_=me.attributes.get('free')
            from scipy.sparse import coo_matrix; M=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(v),)*2).tocsr(); skin_='skin' in o.name
            for _ in range(2 if skin_ else 14): A=.5*A+.5*(M@A)/dg_
            I=np.argsort(-A,1)[:,:4]; Q=np.take_along_axis(A,I,1); Q/=np.maximum(Q.sum(1,keepdims=True),1e-6)
        out[o.name+'|i']=I.astype(np.int16); out[o.name+'|w']=Q.astype(np.float32)
    full=[o for o in keep if o.type=='MESH' and any(m and m.name.startswith('underlayer') for m in o.data.materials)]; assert full,'no underlayer'
    for o in full: mi_=np.empty(len(o.data.polygons),np.int32); o.data.polygons.foreach_get('material_index',mi_); u=[i for i,m in enumerate(o.data.materials) if m and m.name.startswith('underlayer')][0]; print('  underlayer',(mi_==u).sum(),'of',len(mi_)); assert (mi_==u).sum()>200
    os.makedirs(ROOT+'lib/walk',exist_ok=True); np.savez(f'{ROOT}lib/walk/{name}.npz',D=DATA['D'].astype(np.float32),S=DATA['S'],bn=np.array(DATA['bn']),**out); CF.name=name; L['C'].name=name+'_full'; CF.name=name; bpy.data.libraries.write(f'{ROOT}lib/walk/{name}.blend',{CF},fake_user=True); print('WALKER',name,N,'points',flush=True)
if __name__=='__main__':
    cast.HOOK=(bones,dress); log=io.StringIO()
    with contextlib.redirect_stdout(log): start()
    for n in args():
        try: make(n)
        except Exception: traceback.print_exc()
