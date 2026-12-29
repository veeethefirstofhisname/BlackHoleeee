"""Klara's café on the quay: parasols, tables, chairs, what lies on them, and the front of the café (see MODELS.md). First: b3d/venv/bin/python st_terrace_art.py, then st_terrace_cloth.py"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_lib import *
T=[(-179.01,2741.20),(-181.68,2741.34),(-184.31,2741.38),(-184.28,2743.82),(-178.82,2743.99),(-181.56,2744.04)]          # the tables, as in the film
CH=[(2,-184.972,2741.186,-185.162,2741.124),(2,-184.884,2741.812,-185.049,2741.924),(2,-183.747,2740.932,-183.597,2740.800),(2,-183.573,2741.501,-183.375,2741.527),(3,-184.918,2743.576,-185.103,2743.501),(3,-184.764,2744.351,-184.907,2744.491),(3,-183.654,2743.443,-183.488,2743.332),(3,-183.536,2743.929,-183.337,2743.952),
    (1,-182.295,2741.032,-182.473,2740.941),(1,-182.115,2741.912,-182.243,2742.066),(1,-181.630,2740.640,-181.623,2740.440),(1,-181.257,2741.961,-181.147,2742.128),(5,-182.168,2743.723,-182.344,2743.628),(5,-181.854,2744.709,-181.943,2744.888),(5,-181.210,2743.421,-181.120,2743.243),(5,-180.948,2744.483,-180.786,2744.599),
    (0,-179.672,2741.004,-179.863,2740.945),(0,-179.380,2741.820,-179.490,2741.987),(0,-178.674,2740.569,-178.587,2740.389),(0,-178.462,2741.713,-178.316,2741.851),(4,-179.434,2743.692,-179.613,2743.603),(4,-179.086,2744.671,-179.168,2744.853),(4,-178.291,2743.496,-178.152,2743.352),(4,-178.121,2744.282,-177.936,2744.356)]          # table, middle of the seat, middle of the back
SAT={0,3,16,19}                                                                           # chairs on which people of the story sit
KIND='1021 0121 1201 2010 1020 0211'.replace(' ',''); CUSH={9,14}; SHAWL=11; BAG=17
PLANT=[(-186.80,2743.15,90.),(-176.55,2743.95,90.)]; HOUSE=(-182.,2726.5,2.35,-2.); WALL=5.900; ZERO=(-181.5,2742.5,1.40); ZP=(1.368,1.332)       # planters with the posts of the lamps; the house and its plaster; zero of the string, ground under the planters
def wall(x,z,y=0.): return both(at(*HOUSE),at(x,WALL+y,z))
def strung():
    """where the string of lamps goes, seen from ZERO"""
    A,D=(wall(-2.785,5.05,.082)[:,3]+[0,0,.02],wall(2.785,5.05,.082)[:,3]+[0,0,.02]); P=[np.array([x,y,z+3.90]) for (x,y,_),z in zip(PLANT,ZP)]; return [(np.asarray(a)-ZERO,np.asarray(b)-ZERO,s) for a,b,s in((A,P[0],.34),(P[0],P[1],.36),(P[1],D,.34))]
def models():
    import st_terrace_shape as S,st_terrace_small as Q
    M=dict(parasol_a=lambda c:S.parasol(c,'a',2.30),parasol_b=lambda c:S.parasol(c,'b',2.33,False,'canopy2'),parasol_c=lambda c:S.parasol(c,'c',2.28),parasol_d=lambda c:S.parasol(c,'d',2.42,False),parasol_shut=lambda c:S.parasol(c,'shut',2.31,True,'canopy2'),foot=S.foot,table_0=lambda c:S.table(c,0),table_1=lambda c:S.table(c,1))
    M.update({'cloth_%d'%i:lambda c,k=k:S.tablecloth(c,k) for i,k in enumerate(('cloth_a','cloth_b','cloth_c'))}); M.update({'chair_%d'%i:lambda c,k=k,i=i:S.chair(c,k,i) for i,k in enumerate(('new','old','grey'))}); M.update(cushion=lambda c:S.cushion(c,0),shawl=S.shawl)
    M.update(cup=Q.m_cup,cup_drunk=Q.m_cup_drunk,tea=Q.m_tea,tumbler=Q.m_glass,sugar=Q.m_sugar,vase_0=lambda c:Q.m_vase(c,0,'gedrg'),vase_1=lambda c:Q.m_vase(c,1,'dgrdre'),menu=Q.m_menu,ashtray=Q.m_ash,newspaper=Q.m_news,basket=Q.m_basket,crumbs=Q.m_crumbs,case=Q.m_case,bag=Q.m_bag,napkins=Q.m_napkins,tray=lambda c:Q.m_tray(c,1),jug=Q.m_jug); M.update({'number_%d'%n:lambda c,n=n:Q.m_number(c,n) for n in range(1,7)})
    M.update(sign=Q.m_sign,sign_door=lambda c:Q.m_sign(c,.225),swan=Q.m_swan,lantern=Q.m_lantern,menubox=Q.m_menubox,board=Q.m_board,mat=Q.m_mat,trolley=Q.m_side,planter_0=lambda c:Q.m_planter(c,0),planter_1=lambda c:Q.m_planter(c,1),post=Q.m_post,hook=Q.m_hook,lights=lambda c:Q.strings(c,strung())); return M
def build():
    import re,traceback,st_terrace_mat as TM,st_terrace_shape as S; S.names(TM.library()); only=os.environ.get('ONLY'); bad=[]
    for n,fn in models().items():
        if only and not re.fullmatch(only,n): continue
        c=model('terrace_'+n)
        if not os.environ.get('TRY'): fn(c); continue
        try: fn(c)
        except Exception as e: bad.append(n); print('BAD',n,repr(e)[:200],[(q.filename.rsplit('/',1)[1],q.lineno) for q in traceback.extract_tb(e.__traceback__)][-3:],flush=True)
    if bad: print('BAD models',bad)
def place(b):
    from cover import Tiles; g=np.random.default_rng(12); P={}; put=lambda n,M:P.setdefault('terrace_'+n,[]).append(M); T_=Tiles(); slabs=[]
    z=np.load(PL+'st_quay.npz'); [slabs.append((np.asarray(z[k],float).reshape(-1,3,4),(1.02,.86,1.18,.70,.95,1.10)[int(k[-1])])) for k in z.files if 'quay_slab_' in k]
    def gz(x,y):
        """height of what one stands on: the ground, or a slab of the quay on it"""
        h=float(np.asarray(T_(np.array([x],float),np.array([y],float))[0]).ravel()[0])
        for M,L in slabs:
            d=np.array([x,y])-M[:,:2,3]; u=(d*M[:,:2,0]).sum(1); v=(d*M[:,:2,1]).sum(1); k=(np.abs(u)<L/2)&(np.abs(v)<.2)
            if k.any(): i=int(np.flatnonzero(k)[0]); h=max(h,float(M[i,2,3]+u[i]*M[i,2,0]+v[i]*M[i,2,1]))
        return h
    def stand(x,y,yaw,feet,most=1.6):
        """stands on its feet: leans with the ground, but never much"""
        A=at(0,0,0,yaw); f=np.array([A[:2,:2]@np.array(q,float) for q in feet]); h=np.array([gz(x+a,y+c) for a,c in f]); k,*_=np.linalg.lstsq(np.c_[f,np.ones(len(f))],h,rcond=None); l=math.tan(math.radians(most)); s=np.hypot(*k[:2]); k[:2]*=min(1,l/max(s,1e-9)); z=float((h-f@k[:2]).max()) if s>l else float(k[2]); r=k[:2]@A[:2,0]; a=k[:2]@A[:2,1]; return at(x,y,z-.0005,yaw,math.degrees(math.atan(a)),-math.degrees(math.atan(r)))
    way=lambda dx,dy:math.degrees(math.atan2(dx,dy)); seats={i:[] for i in range(6)}
    for k,(t,x,y,bx,by) in enumerate(CH): seats[t].append((way(x-T[t][0],y-T[t][1]),3. if k in SAT else 1.))
    TB=[]
    for i,(x,y) in enumerate(T):                                                          # the legs of a table stand between the knees
        q=np.arange(0,120,1.); s=[min(min(abs((a+90-(w+120*j)+180)%360-180) for j in range(3))*(1 if k<2 else 1.0)+(0 if k>2 else 14) for w,k in seats[i]) for a in q]; yaw=float(q[int(np.argmax(s))]); M=stand(x,y,yaw,[(.33*math.cos(a),.33*math.sin(a)) for a in np.arange(3)*2.0944],.9); TB.append(M); put('table_%d'%(i%2),M)
        n,ya=(('a',2.),('b',47.),('c',-92.),('shut',20.),('d',1.),('a',133.))[i]; put('parasol_'+n,at(x,y,M[2,3],ya)); f=max((0.,60.,120.,180.,240.,300.),key=lambda a:min(abs((a+180-(yaw+90-120*j)+180)%360-180) for j in range(3))); put('foot',at(x,y,gz(x,y)-.001,yaw+60 if 0 else f))
    for i,k,ya in((0,0,58.9),(2,2,78.3),(4,1,20.)): put('cloth_%d'%k,at(*TB[i][:,3],ya))
    CP={}
    for k,(t,x,y,bx,by) in enumerate(CH):
        ya=way(x-bx,y-by)+(g.normal(0,1.2) if k in SAT else g.normal(0,2.2)); M=stand(x,y,ya,[(.2215,.2325),(-.2215,.2325),(.2075,-.2725),(-.2075,-.2725)]); CP[k]=M; put('chair_'+KIND[k],M)
        if k in CUSH: put('cushion',both(M,at(0,.002,.4595)))
        if k==SHAWL: put('shawl',M)
        if k==BAG: put('bag',both(M,at(.02,-.035,.4595,186)))
    def on_(i,n,a,r,ya,dz=0.):                                                            # on table i, in the direction a (degrees, 0 = north), r from the pole
        M=TB[i]; w=math.radians(a); x,y=T[i][0]+r*math.sin(w),T[i][1]+r*math.cos(w); s=-(M[0,2]*(x-T[i][0])+M[1,2]*(y-T[i][1]))/M[2,2]; h=.7443 if i in(0,2,4) else .7402; put(n,at(x,y,M[2,3]+s+h+dz,ya))
    A=[(0,'tea',46,.235,226),(0,'tumbler',14,.225,30),(0,'case',84,.265,150),(0,'cup',252,.255,72),(0,'sugar',146,.165,0),(0,'vase_0',196,.185,40),(0,'menu',318,.195,160),(0,'number_1',282,.315,250),(0,'crumbs',60,.27,0),
       (2,'cup',254,.255,74),(2,'cup',86,.255,264),(2,'basket',356,.225,86),(2,'sugar',166,.17,0),(2,'vase_1',208,.20,0),(2,'tumbler',112,.245,0),(2,'tumbler',282,.245,0),(2,'number_3',318,.325,200),(2,'crumbs',250,.215,0),(2,'crumbs',70,.21,90),(2,'crumbs',15,.21,30),
       (1,'newspaper',222,.186,222),(1,'cup_drunk',96,.235,255),(1,'menu',20,.205,100),(1,'number_2',52,.310,180),(1,'vase_0',340,.215,120),(1,'crumbs',110,.20,40),(1,'tumbler',128,.27,0),
       (3,'number_4',30,.21,200),(3,'ashtray',250,.19,20),(4,'ashtray',200,.20,0),(4,'menu',72,.20,150),(4,'number_5',40,.30,210),(4,'vase_1',310,.20,60),(5,'sugar',20,.18,0),(5,'menu',150,.20,250),(5,'vase_1',262,.19,200),(5,'number_6',178,.30,200)]
    [on_(*q) for q in A]
    for j,(x,y,ya) in enumerate(PLANT): M=stand(x,y,ya,[(.41,.16),(-.41,.16),(.41,-.16),(-.41,-.16)],.6); put('planter_%d'%j,M); put('post',at(x,y,ZP[j],way(PLANT[1-j][0]-x,PLANT[1-j][1]-y))); print('ground under planter %d: %.3f'%(j,M[2,3])); assert abs(M[2,3]-ZP[j])<.035
    x,y,ya=-186.95,2741.35,90.; S_=stand(x,y,ya,[(.36,.225),(-.36,.225),(.36,-.225),(-.36,-.225)],.6); put('trolley',S_); put('tray',both(S_,at(-.165,.0,.8005,20))); put('napkins',both(S_,at(.205,-.02,.8005,3))); put('jug',both(S_,at(.10,.03,.3255,60))); put('tray',both(S_,at(-.16,.0,.3255,75)))
    put('board',stand(-175.75,2739.45,118.,[(.29,.17),(-.29,.17),(.29,-.17),(-.29,-.17)]))
    W=lambda n,x,z:put(n,wall(x,z)); W('sign',0.,2.68); W('swan',0.,3.24); W('lantern',2.785,2.30); W('lantern',-2.785,2.30); W('menubox',-2.785,1.36); W('hook',-2.785,5.05); W('hook',2.785,5.05); put('lights',at(*ZERO))
    back=lambda x,z,y=0.:both(at(*HOUSE),at(x,-5.900-y,z,180)); put('sign_door',back(1.39,2.50)); put('swan',back(1.39,2.98)); put('mat',back(1.39,.001,.36))      # the door of the house is on the side of the street
    warm=(1.,.68,.36); w=lambda x,z,o,f=wall:f(x,z,o)[:,3]
    [b.lamp(q,(0,s*.18,-1),warm,420.,7.,(48.,70.),.03,1) for q,s in((w(0.,3.10,.372),-1),(back(1.39,2.84,.372)[:,3],1))]; [b.lamp(w(x,2.30-.165,.175),(0,0,-1),warm,260.,7.,(0.,0.),.03,1) for x in(2.785,-2.785)]
    for a,c,s in strung(): n=np.linalg.norm(c-a); p=np.array(ZERO)+(a+c)/2-[0,0,s+.10]; b.lamp(p,(0,0,-1),(1.,.62,.29),380.,9.,(0.,0.),.05,1)
    def prism(r,z0,z1,k,n=10,S=None): S=S or Solid(); a=np.arange(n)*2*np.pi/n; V=np.concatenate([np.c_[r*np.cos(a),r*np.sin(a),np.full(n,z)] for z in(z0,z1)]); i=np.arange(n); j=(i+1)%n; S.add(V,np.stack([i,j,n+j,n+i],1),k); S.add(V,[[n,n+q,n+q+1] for q in range(1,n-1)],k); return S
    def bx(*q): S=Solid(); [S.box(p[:3],p[3:6],p[6]) for p in q]; return S
    HARD={'terrace_table_0':('metal',prism(.375,0,.745,'metal')),'terrace_table_1':('metal',prism(.375,0,.745,'metal')),'terrace_post':('metal',prism(.035,.3,2.2,'metal',6)),'terrace_trolley':('metal',bx((-.38,-.24,0,.38,.24,.83,'metal'))),'terrace_board':('wood',bx((-.30,-.17,0,.30,.17,1.02,'wood')))}
    for n in('a','b','c','d','shut'): HARD['terrace_parasol_'+n]=('wood',prism(.035,.6,2.0,'wood',6))
    for n in range(3): HARD['terrace_chair_%d'%n]=('wood',bx((-.23,-.18,0,.23,.22,.46,'wood'),(-.23,-.26,0,.23,-.16,.84,'wood')))
    for n in range(2): HARD['terrace_planter_%d'%n]=('wood',bx((-.44,-.19,0,.44,.19,.43,'wood')))
    for n,M in sorted(P.items()): h=HARD.get(n); b.model(n,'thing',M,**(dict(solid=h[0],shape=h[1]) if h else {}))
    inv=B+'game/inv/st_terrace.json'; N=list(json.load(open(inv))['materials']) if os.path.exists(inv) else []
    b.slots(both=[m for m in N if m in('t_canopy','t_canopy_old','t_tape','t_check','t_linen','t_wool','t_coir','t_thread')],lamp=[m for m in N if m in('t_opal','t_bulb')],dry=[])
    b.J['pictures'].update({'st_terrace_sheet':'newspaper, menu, card and tag of the café, drawn for the game','st_terrace_board':'black board of the café, drawn for the game','st_terrace_gingham':'cloth of the tables, drawn thread by thread','st_terrace_weave_nor':'relief of the same cloth'})
if __name__=='__main__': run('terrace',build,place)
