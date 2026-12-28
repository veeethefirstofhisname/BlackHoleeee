"""the mail carriage of 14 February 1974, as it was left. Outside st_mail_out.py, inside st_mail_in.py, materials st_mail_mat.py, drawn pictures st_mail_pic.py, shapes st_mail_kit.py.
MAIL=out,bogie,wheels ... builds only these parts (for looking), into the library named by MAIL_AS"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_lib import *
PART=set(filter(None,os.environ.get('MAIL','').split(',')))
def build():
    import st_mail_kit as kit,st_mail_out as out,st_mail_in as ins,st_mail_little as lit,st_mail_soft as sof,st_mail_mat as mat,time; t0=time.time(); want=lambda p:not PART or p in PART
    M=mat.library(); M['window_glass']=borrow('houses','window_glass'); M['lamp_glow']=borrow('game','lamp_glow'); print('materials',len(M),round(time.time()-t0,1),flush=True)
    def store(c,name,K,sharp=38):
        if K.L: kit.put(c,name,K,[M[n] for n in out.NAMES],sharp); print('  %-12s %8d faces %6.1f s'%(name,sum(len(l[1]) for l in K.L),time.time()-t0),flush=True)
    new=lambda seed:kit.MK(seed)
    if want('out'):
        c=model('mail_1974'); G=new(9)
        for i,(n,f) in enumerate((('shell',lambda K:out.shell(K,G)),('roof',out.roof),('leaf',lambda K:out.leaf(K,G)),('rails',out.rails),('platform',lambda K:out.platform(K,G)),('under',out.under),('back',out.back),('letters',out.lettering))): K=new(20+i); f(K); store(c,n,K)
        store(c,'glass',G)
    if want('in'):
        c=model('mail_inside'); K=new(60); i0=0; S=None; ins.boards(K); ins.ink(K,i0,ins.wallink); store(c,'boards',K)
        for i,(n,f) in enumerate((('floor',ins.floor),('ceiling',ins.ceiling),('doorframe',ins.doorframe),('sills',ins.sills),('sorting',ins.sorting),('cage',ins.cage),('bench',ins.bench),('desk',ins.desk),('stool',ins.stool),('locker',ins.locker),('frames',ins.frames),('shelves',ins.shelves),('emergency',ins.emergency))): K=new(61+i); r=f(K); S=r if n=='sorting' else S; store(c,n,K)
    if want('little') or want('soft'): c=model('mail_goods')
    if want('little'):
        S=ins.sorting(new(1)); K=new(80); G=new(81); lit.dress(K,G,S); store(c,'little',K); store(c,'glass2',G); lit.scans(c)
    if want('soft'): K=new(85); sof.cloths(K); store(c,'soft',K)
    if want('bag'): K=new(86); sof.mailbag(K); store(model('mail_bag'),'mail_bag',K)
    if want('things'):
        for i,(n,f) in enumerate((('lunch_box',lit.lunchbox),('mail_crossword',lit.crossword),('mail_paylist',lit.paylist),('mail_strongbox_lid',lit.strongbox_lid),('mail_lamp_glow',lit.glow))): K=new(90+i); f(K); store(model(n),n,K)
    if want('bogie'): K=new(40); out.bogie(K); store(model('mail_bogie'),'bogie',K)
    if want('wheels'): K=new(41); out.wheels(K); store(model('mail_wheels'),'wheels',K)
def solid(slope=(1.22,2.34,-.20)):
    """what one stands on and walks into, in the axes of the carriage"""
    import st_mail_out as out,st_mail_in as ins,st_mail_little as lit; S=Solid(); X=1.30; XI=1.199; YB,YF=-6.399,5.499; FL=1.05; B_=S.box
    # floor and frame, one block down to the axles: nobody fits below it. At the steps the floor begins to fall a little inside the door
    e=slope[0]; B_((-XI,-6.45,.93),(e,6.48,FL),'wood'); B_((-X,-6.50,.80),(e,6.50,.93),'metal'); B_((-1.00,-6.42,.34),(1.00,6.42,.80),'metal')
    for y0,y1 in((-6.45,-.05),(1.45,5.61),(6.41,6.48)): B_((e,y0,.93),(XI,y1,FL),'wood'); B_((e,y0,.80),(X,y1,.93),'metal')
    for s in(1,-1): B_((-.22,s*6.50 if s>0 else -6.86,.52),(.22,6.86 if s>0 else -6.50,.93),'metal')
    # walls: the opening of the sliding door is on the right, y -.05 to 1.45
    zt=3.16; B_((-X,-6.50,FL),(-XI,5.60,zt),'wood'); B_((XI,-6.50,FL),(X,-.05,zt),'wood'); B_((XI,1.45,FL),(X,5.60,zt),'wood'); B_((XI,-.05,3.05),(X,1.45,zt),'wood')
    for y0,y1 in((-6.50,YB),(YF,5.60)): B_((-XI,y0,FL),(XI,y1,zt),'wood'); B_((-.95,y0,zt),(.95,y1,3.36),'wood')
    # the arch of the roof with its boards
    x=np.r_[-1.33,-1.24,np.linspace(-1.1,1.1,11),1.24,1.33]
    for y0,y1 in((-6.62,6.62),):
        T=np.array([[(a,y,float(out.roofz(a,.006))) for a in x] for y in(y0,y1)]); U=T-np.array([0,0,.075]); S.grid(T,'metal'); S.grid(U,'wood',True); k=len(x)
        for r in(0,1): [S.quad(*((U[r,i],U[r,i+1],T[r,i+1],T[r,i]) if r==0 else (U[r,i+1],U[r,i],T[r,i],T[r,i+1])),'metal') for i in range(k-1)]
        S.quad(U[0,0],T[0,0],T[1,0],U[1,0],'metal'); S.quad(U[0,-1],U[1,-1],T[1,-1],T[0,-1],'metal')
    # the platform uphill: dash, posts, column of the handbrake, wall towards the inside is there already
    B_((-1.26,6.43,FL),(1.26,6.48,1.97),'metal'); B_((.53,6.18,FL),(.71,6.36,2.08),'metal'); [B_((s*1.21 if s>0 else -1.27,6.41,FL),(1.27 if s>0 else -1.21,6.48,3.2),'metal') for s in(1,-1)]
    # the steps under the sliding door and at the platform: too steep for the walking rules (31 cm up on 12 cm), so a slope of 48 degrees lies over them
    x0,x1,z1=slope
    for y0,y1 in((-.05,1.45),(5.61,6.41)): S.quad((x0,y0,FL),(x1,y0,z1),(x1,y1,z1),(x0,y1,FL),'wood'); S.quad((x0,y0,FL),(x0,y0,-.7),(x1,y0,-.7),(x1,y0,z1),'wood'); S.quad((x0,y1,FL),(x1,y1,z1),(x1,y1,-.7),(x0,y1,-.7),'wood'); S.quad((x1,y0,z1),(x1,y0,-.7),(x1,y1,-.7),(x1,y1,z1),'wood')
    for a,b_,z in((1.10,1.36,.750),(1.13,1.40,.440),(1.16,1.43,.130)): B_((-b_,5.72,z-.05),(-a,6.30,z),'wood')
    B_((-1.275,5.60,FL),(-1.25,6.42,1.60),'metal')                                        # the chain on the left side of the platform is closed, the one on the right hangs down
    B_((X,-1.62,1.02),(1.405,-.07,3.10),'metal')                                          # the leaf of the door, pushed open
    # furniture, from uphill to the end
    B_((-XI,-3.15,FL),(-.622,-.65,1.85),'wood'); B_((-XI,-3.15,1.95),(-.905,-.65,3.05),'wood'); B_((.795,2.95,FL),(XI,4.75,1.50),'wood'); B_((-XI,3.50,FL),(-.705,4.62,1.842),'wood'); B_((-.655,3.865,FL),(-.345,4.175,1.565),'wood'); B_((-XI,4.98,FL),(-.74,YF,2.144),'wood'); B_((.49,5.35,2.235),(1.11,YF,2.255),'wood')
    B_((-.985,1.915,FL),(-.615,2.285,1.79),'metal'); B_((-.86,2.03,1.79),(-.74,2.17,3.40),'metal'); B_((-XI,2.59,FL),(-.79,3.17,1.44),'wood'); B_((-1.13,1.59,FL),(-.87,1.84,1.30),'metal')
    B_((-1.17,.18,FL),(-.56,1.33,1.085),'wood'); B_((-1.19,-.49,FL),(-1.02,.06,1.42),'wood')
    # the partition of wire, its door stands open inside
    for a,b in((-XI,-.28),(.66,XI)): B_((a,-3.37,FL),(b,-3.33,3.05),'metal')
    B_((-XI,-3.37,3.01),(XI,-3.33,3.40),'wood'); a=math.radians(118.); R=np.array([[math.cos(a),-math.sin(a),0,.658],[math.sin(a),math.cos(a),0,-3.354],[0,0,1,0]]); B_((-.93,-.015,1.06),(0,.015,3.0),'metal',R)
    x0,x1,y0,y1,z0,z1=lit.BOX; B_((x0,y0,FL),(x1,y1,z1),'metal'); B_((-.62,-6.399,FL),(.86,-5.80,1.98),'wood'); B_((.66,-5.54,FL),(1.19,-4.94,1.92),'wood'); B_((.80,-4.92,FL),(1.19,-4.48,1.45),'wood'); B_((-1.19,-5.50,FL),(-.40,-4.80,1.52),'wood'); B_((-1.19,-6.30,FL),(-.90,-5.70,2.3),'wood')
    B_((.955,-3.27,1.46),(XI,-2.33,2.20),'wood')                                          # the sacks on their hooks
    return S
def place(b):
    import st_mail_in as ins,st_mail_little as lit; C='mail_1974'; b.model(C,'thing',[],shape=solid())
    [b.thing(n,n,at(0,0,0),on=C) for n in('mail_inside','mail_goods')]                     # always there: furniture, and what lies about
    [b.model(n,'thing',[]) for n in('mail_bogie','mail_wheels')]
    b.thing('mail_bag','mail_bag',at(*BAG,90.),on=C,gone='used mail_bag',sound='pick_up')
    x0,x1,y0,y1,z0,z1=lit.BOX; b.thing('mail_strongbox_lid','mail_strongbox_lid',at(x0,(y0+y1)/2,z1),on=C,turn=(0,1,0,-97.,1.6),when='used strongbox',sound='hatch'); b.thing('mail_paylist','mail_paylist',at(-.905,-4.27,z0+.0075,84.),on=C,gone='used pencil_wall')
    b.thing('mail_lunch_box','lunch_box',at(.985,3.80,1.5005,97.),on=C,gone='used lunch_box',sound='pick_up'); b.thing('mail_crossword','mail_crossword',at(.975,4.125,1.5005,79.),on=C,gone='used lunch_box')
    for i,y in enumerate(lit.LAMPS): z=float(ins.ceilz(0)); b.thing('mail_lamp_glow_%d'%i,'mail_lamp_glow',at(0,y,z-.098),on=C,shown='light mail_1974'); b.lamp((0,y,z-.150),(0,0,-1),(1.,.70,.42),700.,7.,(62.,86.),.03,0,'mail_night_%d'%i,C,when='light mail_1974')
    b.slots(dry=['mail_'+n for n in DRY],both=['mail_'+n for n in('paper','sheet','canvas','blanket','tarp','wool','rag','dry','tick','kraft')],lamp=['lamp_glow']); b.J['pictures'].update(PICT)
    for l in SPOTS: b.spot(l)
BAG=(1.10,-2.10,2.118)                                                                    # where the hook holds the leather bag
DRY='floor varnish oak pine raw leather wool blanket tarp strap paper sheet kraft card pages cover cover2 tick rag board canvas crate post tin tinb coal wax seal enamelg hammer bark sand dry goldb lead lacq lino grey'.split()
PICT={'st_mail_pencil':'what Anna Rieder wrote on the boards beside the stove on 14 and 15 February 1974, drawn stroke by stroke','st_mail_papers':'50 labels, 20 envelopes and cards of 14 February 1974 with stamps of our own drawing','st_mail_sheets':'calendar, list of the pay, newspaper with the crossword, railway pass, rules, ledger','st_mail_stencil':'printing on sacks and crates','st_mail_kraft':'brown wrapping paper','st_mail_tick':'striped ticking of the straw sack','st_mail_flat':'a normal map without any relief, for the drawn pictures'}
SPOTS=['# the carriage: x right, y uphill, z above the rails. Numbers that are different from the plan stand here',
 'brake_tap in:mail_1974:-0.55,6.56,0.75 1.6','mail_inside in:mail_1974:0,0,1.05 3','mail_bag in:mail_1974:0.98,-2.10,1.80 1.4','strongbox in:mail_1974:-0.92,-4.30,1.60 1.4','lunch_box in:mail_1974:0.97,3.90,1.55 1.4','pencil_wall in:mail_1974:-1.19,1.20,2.15 1.6']
run(os.environ.get('MAIL_AS','mail'),build,place)
