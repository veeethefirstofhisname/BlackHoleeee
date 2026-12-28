"""the old boathouse on the other shore (chapter 4): dark and forgotten, with the generator of 1951. The building stands around 96, 4247.5; all its large models share this zero point, the height is counted from the lake.
Modules: st_boathouse_kit.py (wood and iron), st_boathouse_stone.py (masonry), st_boathouse_shell.py (building), st_boathouse_engine.py (generator), st_boathouse_props.py (what stands and hangs in it)"""
import sys,struct; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_lib import *
WORK='/tmp/claude-0/s/952884577171/scratchpad/work/st_boathouse/'; O=(96.,4247.5,0.)
TX=B+'assets/tx/st_boathouse_'                                                     # drawn pictures: st_boathouse_pics.py
PART=os.environ.get('PART','all').split(',')                                       # only for trying things out
def build():
    import st_boathouse_shell as S
    on=lambda p:'all' in PART or p in PART; sto=WORK+'cache/'; os.makedirs(sto,exist_ok=True); src=H+'st_boathouse_stone.py'
    if not all(os.path.exists(TX+n+'.png') for n in('plates','signs','papers','webs','blur')): r=subprocess.run([B+'venv/bin/python','-W','ignore',H+'st_boathouse_pics.py',TX],capture_output=True,text=True); print(r.stdout[-900:],r.stderr[-900:])
    if not all(os.path.exists(sto+n+'.npz') and os.path.getmtime(sto+n+'.npz')>os.path.getmtime(src) for n in S.ST.walls()): r=subprocess.run([B+'venv/bin/python','-W','ignore',src,sto],capture_output=True,text=True,env={**{k:v for k,v in os.environ.items() if k in('PATH','HOME')},'OMP_NUM_THREADS':'1','NUMBA_NUM_THREADS':'2','NUMBA_CACHE_DIR':'/tmp/claude-0/s/952884577171/scratchpad/nbcache'}); print(r.stdout[-900:],r.stderr[-900:])
    if not os.path.exists(sto+'hill.npy'): r=subprocess.run([B+'venv/bin/python','-W','ignore',H+'st_boathouse_hill.py',sto],capture_output=True,text=True); print(r.stdout[-300:],r.stderr[-900:])
    W=S.woods(); iron=dict(nail=S.metal('bh_nail',(.10,.085,.07),.80,.6,.2,scale=.5),rust=S.metal('bh_iron_old',(.055,.050,.046),.62,.5,.4,dust=.3),rail=S.metal('bh_iron_worn',(.23,.215,.20),.34,.40,.85,scale=.8),new=S.metal('bh_steel_new',(.56,.57,.58),-.25,.26,1.,scale=.6))
    if on('stone'): c=model('boathouse_walls'); S.masonry(c,[S.stone('bh_stone',moss=.85,damp=.75,z0=-.25,line=1.3),S.stone('bh_stone_in',wash=1.,damp=.75,dirt=.62,soot=1.,joint=.38)],sto); S.ground_patch(model('boathouse_ground'),borrow('game','ground_game'))
    if on('frame'): c=model('boathouse_frame'); S.frame(c,W,iron)
    if on('boards'): c=model('boathouse_boards'); S.outside(c,W,iron); S.panes(c,borrow('houses','window_glass'))
    if on('roof'): c=model('boathouse_roof'); mo=S.shingles(c,W,None); S.cushions(c,mo,S.mossy('bh_moss'))
    if on('floor'): c=model('boathouse_floor'); S.floor(c,W,iron)
    if on('gate'):
        for left,n in((True,'boathouse_gate_w'),(False,'boathouse_gate_e')): S.wing(model(n),W,iron,left)
    if on('stage'): c=model('boathouse_stage'); S.stage(c,W,iron)
    if on('engine'):
        import st_boathouse_engine as E; M=E.hull_mats(); grip=S.wood('bh_grip','rough_wood',(.62,.42,.26),1.05,.62,dust=.2,dirt=.3,rough=(.42,.7)); plates=S.printed('bh_plates',TX+'plates.png',.42,.35,spec=.45)
        E.generator(model('boathouse_generator'),M,S.stone('bh_base',dirt=.7,damp=.3,soot=1.,z0=1.),S.metal('bh_belt',(.045,.030,.020),-1.,.62,dust=.45,grease=.30,chip=(.075,.050,.032),scale=.5,spec=.35),borrow('houses','window_glass'),dict(dials=plates),W[0])
        E.flywheel(model('boathouse_flywheel'),M); E.flywheel(model('boathouse_flywheel_runs'),M,S.veil('bh_blur',TX+'blur.png',(.040,.052,.042))); E.pulley(model('boathouse_pulley'),M); E.crank(model('boathouse_crank'),M,grip); E.tap_lever(model('boathouse_fuel_tap'),M); E.choke_knob(model('boathouse_choke'),M); E.needle(model('boathouse_needle'),M)
    if on('props'):
        import st_boathouse_props as Q; from st_boathouse_engine import hull_mats; M=hull_mats(); pr=lambda n,f,**k:S.printed('bh_'+n,TX+f+'.png',**k); signs=pr('signs','signs',rough=.38,stain=.25,spec=.5,coat=.25); paper=pr('papers','papers',rough=.9,stain=.4,spec=.2); plates=bpy.data.materials.get('bh_plates') or pr('plates','plates',rough=.42,stain=.35,spec=.45); Q.PAPER[:]=[paper,plates]; hemp=S.metal('bh_hemp',(.235,.180,.115),-1.,.95,dust=.5,chip=(.30,.24,.17),scale=.4,spec=.1); glass=borrow('houses','window_glass')
        Q.RINGW[0]=S.metal('bh_ring_white',(.50,.47,.40),.12,.62,dust=.5,chip=(.20,.13,.07),scale=.9); Q.RINGR[0]=S.metal('bh_ring_red',(.24,.030,.020),.10,.60,dust=.5,chip=(.42,.36,.28),scale=.9); Q.CORK[0]=S.metal('bh_cork',(.22,.125,.060),-1.,.95,dust=.5,chip=(.28,.17,.09),scale=.3,spec=.1); Q.BOXM[0]=S.metal('bh_tin_red',(.185,.030,.024),.22,.34,dust=.55,chip=(.42,.38,.30),scale=1.8,grease=0.); Q.GLASS[0]=glass; thread=S.metal('bh_thread',(.060,.050,.036),-1.,.95,dust=.3,spec=.1); white=S.metal('bh_enamel_white',(.68,.66,.59),-.02,.24,dust=.2,chip=(.05,.045,.04),scale=2.2,spec=.55); shine=glow('bh_glow',(1.,.70,.42),20.)
        boatw=[S.wood('bh_boat_green','green_rough_planks',(.50,.60,.56),1.05,.62,dust=.25,dirt=.55,tone=.12,worn=.8,wornc=(.30,.25,.19)),S.wood('bh_boat_low','wood_peeling_paint_weathered',(1.25,.62,.45),.9,.62,dust=.2,dirt=.5,tone=.12,worn=.7),W[2],W[0]]
        c=model('boathouse_boat'); Q.rowing_boat(c,boatw,M,None); [setattr(o,'location',Q.BOAT) for o in c.objects]; Q.slings(c,M,hemp)
        c=model('boathouse_winch'); Q.winch(c,W[0],M,hemp); Q.carriage(c,W[1],M)
        c=model('boathouse_bench'); Q.bench(c,[W[4],W[0],W[2]],M,paper); Q.things(c,Q.TOOLS)
        c=model('boathouse_shelves'); Q.shelves(c,[W[2],W[0]],M,paper)
        c=model('boathouse_gear'); Q.walls_west(c,[W[2],W[0],boatw[1]],M,hemp,thread); Q.nets(c,W,M,hemp,thread); Q.east(c,[W[2],W[0]],M,hemp); Q.things(c,Q.FLOOR)
        c=model('boathouse_loft'); Q.loft(c,[W[2],W[0],W[4]],M,hemp,borrow('props','p_fab_linen')); Q.things(c,Q.ONLOFT)
        c=model('boathouse_fuse_box'); Q.fuse_box(c,M,plates,signs,W[0]); Q.fuse_door(model('boathouse_fuse_door'),M,signs); Q.map_sheet(model('boathouse_map'),paper)
        c=model('boathouse_phone'); Q.phone(c,M,signs,W[4],paper); Q.fork(model('boathouse_fork'),M); Q.handset(model('boathouse_handset'),M)
        c=model('boathouse_shelf'); Q.tin_shelf(c,[W[2],W[0]],M); Q.things(c,Q.ONSHELF); c=model('boathouse_tin'); Q.tin_box(c,M,plates); Q.tin_papers(c,paper); Q.tin_lid(model('boathouse_tin_lid'),M)
        c=model('boathouse_lamps'); Q.lamps(c,M,white); Q.bulbs(model('boathouse_bulbs'),S.metal('bh_bulb',(.50,.49,.45),-1.,.30,dust=.6,chip=(.55,.54,.50),spec=.5),M); Q.bulbs(model('boathouse_bulbs_on'),glass,M,shine)
        Q.webs(model('boathouse_webs'),S.webbed('bh_webs',TX+'webs.png')); Q.padlock(model('boathouse_padlock'),M,S.metal('bh_brass_new',(.78,.56,.24),-.8,.20,1.,scale=.5))
        c=model('boathouse_signs'); so=pr('signs_out','signs',rough=.36,stain=.30,spec=.5,coat=.3); MO=hull_mats('_out'); Q.silencer(c,MO); Q.fenders(c,MO,S.metal('bh_hemp_out',(.235,.180,.115),-1.,.95,dust=.5,chip=(.30,.24,.17),scale=.4,spec=.1)); Q.enamel_sign(c,MO,so,(2.28,-5.700,2.42),(0,-1,0),.92,.404,'private',.012); Q.enamel_sign(c,MO,so,(-2.30,-5.700,2.52),(0,-1,0),.50,.333,'boats',-.05); Q.enamel_sign(c,M,plates,(-3.745,2.42,2.72),(1,0,0),.36,.158,'keep',.02); Q.enamel_sign(c,M,signs,(-3.745,.40,3.18),(1,0,0),.30,.20,'smoke',-.03)
        Q.plate(c,'plate_engine',(-3.06+.1195,1.90,1.22+.795),(1,0,0),(0,0,1),.110,.0605,plates,Q.uvs('engine')); Q.plate(c,'plate_dynamo',(-2.985,3.02+.1365*.64,1.418+.1365*.768),(0,.64,.768),(-1,0,0),.070,.044,plates,Q.uvs('dynamo'),-.0045) ; Q.plate(c,'plate_choke',(-3.7105,2.86,2.103),(1,0,0),(0,0,1),.112,.0373,plates,Q.uvs('choke')); Q.enamel_sign(c,M,plates,(-3.745,1.36,2.40),(1,0,0),.18,.060,'fuel',.01); Q.plate(c,'plate_fuses',(-3.6535,3.418,2.27-.172),(1,0,0),(0,0,1),.335,.0268,plates,Q.uvs('fuses')); Q.sheet_of(c,'calendar',(1.16,4.945,2.40),np.stack([(1,0,0),(0,0,1),(0,-1,0)],1),.26,.350,paper,Q.uvs('calendar'),lambda a,b:(0,0,.004+.030*(1-b)**2*(a*.8+.2)))
    if on('nature'):
        import st_boathouse_props as Q; Q.rocks(model('boathouse_rocks')); Q.plants(model('boathouse_plants'),model)
    if os.environ.get('TEST'): save('boathouse_t'); os._exit(0)
INSIDE=['beam','inside','floor','stone_in','base','grip','belt','green_paint','black','steel','brass','copper','alu','exhaust','lagging','rubber','slate','porcelain','drum','plates','signs','papers','hemp','ring_white','ring_red','cork','tin_red','thread','bulb','enamel_white','glow','boat_green','boat_low','webs','blur']; SCANS='bench_vice_01 hand_plane_no4 metal_toolbox small_oil_can_01 oil_tin brass_blowtorch screwdrivers_02 pliers handsaw_wood rusted_hacksaw vintage_hand_drill adjustable_wrench cross_pein_hammer wooden_hammer_01 hatchet pipe_wrench crowbar_01 wooden_crate_01 wooden_crate_02 can_rusted metal_jug sledgehammer_01 wine_barrel_01 metal_jerrycan wooden_stool_01 wicker_basket_01 wicker_basket_02 wooden_bucket_01 wooden_bucket_02 wooden_broom rusted_spade_01 hand_truck Lantern_01'.split()
def shapes():
    """what one can stand on and walk into, in the axes of the building"""
    import st_boathouse_hill as HL; slip=lambda y:float(np.interp(y,[-13.6,-5.6,1.5,9.],[-1.18,.42,1.0,1.0])); q={}
    w=q['walls']=Solid()
    for s in(-1,1):                                                                # sides, front beside the gate, above them the boards
        w.box((s*3.80,-5.60,-.8),(s*4.30,-.60,1.75),'stone').box((s*3.80,-.62,-.2),(s*4.30,5.60,3.40),'stone').box((s*4.06,-5.56,1.70),(s*4.32,5.56,4.95),'wood').box((s*1.36,-5.62,-.8),(s*4.30,-5.10,1.75),'stone').box((s*1.36,-5.60,1.70),(s*4.30,-5.38,4.95),'wood')
    w.box((-4.30,5.0,-.2),(4.30,5.60,3.40),'stone').box((-4.30,5.36,3.35),(4.30,5.58,4.95),'wood').box((-1.40,-5.60,3.14),(1.40,-5.38,4.95),'wood')
    for y0,y1 in((-5.60,-5.38),(5.36,5.58)): v=np.array([(x,y,z) for y in(y0,y1) for x,z in((-4.3,4.9),(4.3,4.9),(0,7.8))]); w.add(v,[[0,1,2],[3,5,4]],'wood')                   # gables
    r=q['roof']=Solid(); e=[(-5.02,4.20),(0,7.93),(5.02,4.20)]                     # the two sides of the roof, from above and from below
    for d,fl in((0.,0),(-.24,1)): r.grid([[(x,y,z+d) for y in(-6.2,6.2)] for x,z in e],'wood',not fl)
    f=q['floor']=Solid()
    for s in(-1,1): f.box((s*1.085,-5.12,-.3),(s*3.84,1.50,1.0),'wood').box((s*.83,-4.86,.30),(s*1.09,-4.04,.752),'wood')
    f.box((-3.84,1.50,.75),(3.84,5.05,1.0),'wood'); ys=[1.52,-5.6,-13.6]; f.grid([[(x,y,slip(y)) for x in(-1.08,1.08)] for y in ys],'wood',True)
    for s in(-1,1): f.grid([[(s*1.08,y,z) for z in(slip(y),slip(y)-.55)] for y in(-5.1,-9.,-13.6)],'wood',s>0)
    f.quad((-1.08,-13.6,-1.75),(1.08,-13.6,-1.75),(1.08,-13.6,-1.18),(-1.08,-13.6,-1.18),'wood')
    g=q['stage']=Solid().box((2.98,-14.30,.28),(4.27,-5.78,.52),'wood').box((1.10,-6.96,.20),(2.99,-5.78,.42),'wood')
    for y in np.linspace(-6.15,-14.0,5):
        for s,x in((-1,3.11),(1,4.13)): g.box((x-.09,y-.09,-2.),(x+.09,y+.09,.98 if round((y+6.15)/-1.9625) in(2,4) or (y>-6.2 and s>0) else .30),'wood')
    p0,p1=np.array([4.13,-6.99,.569]),np.array([6.66,-2.96,.615]); d=p1-p0; L=float(np.linalg.norm(d)); g.box((-.36,0,-.10),(.36,L+.03,0.),'wood',at(*p0,math.degrees(math.atan2(d[0],d[1])),math.degrees(math.asin(d[2]/L)))); g.box((.40,.92,-.2),(.47,3.62,.93),'wood',at(*p0,math.degrees(math.atan2(d[0],d[1])),0.))
    h=q['ground']=Solid(); P,N=HL.way(.7); h.grid([[(*(p+n*t),HL.strip(p,n,t)) for p,n in zip(P,N)] for t in(0,.36,.7,1.1,1.6,2.2)],'grass')                       # the strip between the walls and the hill
    m=q['generator']=Solid().box((-3.86,.52,.9),(-2.44,3.44,1.22),'stone').box((-3.36,1.52,1.2),(-2.60,2.30,2.34),'metal').box((-3.34,2.80,1.2),(-2.66,3.24,1.60),'metal').box((-3.74,-.14,1.0),(-3.10,.50,2.34),'metal').box((-3.68,.62,2.46),(-3.36,1.22,2.78),'metal').box((-3.80,3.18,1.90),(-3.62,3.82,2.64),'metal'); q['winch']=Solid().box((-.58,1.57,1.0),(.58,2.30,1.62),'metal').box((-.56,-1.88,.60),(.56,-.14,1.10),'wood')
    q['bench']=Solid().box((-3.44,4.32,1.0),(-.60,5.0,1.90),'wood').box((-3.32,4.86,1.9),(-.68,5.0,3.14),'wood'); q['shelves']=Solid().box((3.38,2.28,1.0),(3.80,4.64,3.16),'wood'); q['shelf']=Solid().box((3.48,-3.38,1.94),(3.90,-1.64,2.23),'wood'); q['fuse_box']=Solid().box((1.76,4.76,2.10),(2.24,5.0,2.76),'metal')
    a=q['gear']=Solid(); [a.box(lo,hi,'wood') for lo,hi in GEAR]; q['loft']=Solid().box((2.54,-1.98,1.0),(3.02,-1.58,2.1),'wood').box((2.54,-2.34,2.0),(3.02,-1.90,3.2),'wood'); return q
GEAR=[((.08,4.20,1.0),(.76,4.90,1.87)),((-2.86,.12,1.0),(-2.50,.36,1.45)),((-3.70,-4.32,1.0),(-3.14,-3.12,1.48)),((3.10,-.84,1.0),(3.54,-.40,1.30)),((-2.82,-4.60,1.0),(-2.44,-4.24,1.35)),((3.08,-4.84,1.0),(3.78,-4.06,2.2)),((-3.80,-5.10,1.0),(-3.30,-4.86,3.0)),((3.62,-5.06,1.7),(3.82,-3.58,3.3))]
def place(b):
    M=[at(*O)]; P=lambda x,y,z,yaw=0.:at(O[0]+x,O[1]+y,O[2]+z,yaw); S=shapes()
    for n in('walls','frame','boards','roof','floor','stage'): b.model('boathouse_'+n,'house',M,solid=None,shape=S.get(n))
    b.model('boathouse_ground','rock',M,shape=S['ground']); b.model('boathouse_rocks','rock',M,solid='rock',e=.05,least=.18); b.model('boathouse_plants','thing',M)
    for n in('generator','winch','bench','shelves','gear','loft','shelf','fuse_box'): b.model('boathouse_'+n,'thing',M,shape=S[n])
    for n in('boat','phone','lamps','webs','signs'): b.model('boathouse_'+n,'thing',M)
    b.model('boathouse_tin','thing',[P(3.60,-2.50,2.214)])
    t=b.thing; run='light boathouse'
    t('boathouse_gate_w','boathouse_gate_w',P(-1.47,-5.655,0),turn=(0,0,1,-158,3.4),when='open boathouse_gate',sound='gate',boxes=[(.0,-.06,.50,1.46,.05,3.17)]); t('boathouse_gate_e','boathouse_gate_e',P(1.47,-5.655,0),turn=(0,0,1,166,3.8),when='open boathouse_gate',boxes=[(-1.46,-.06,.50,.0,.05,3.17)])
    t('boathouse_padlock','boathouse_padlock',P(-.075,-5.654,1.405),gone='used boathouse_lock',sound='lever_click')
    t('boathouse_flywheel','boathouse_flywheel',P(-2.72,1.90,1.72),turn=(-1,0,0,1080,3.),when='used generator_crank',gone=run); t('boathouse_flywheel_runs','boathouse_flywheel_runs',P(-2.72,1.90,1.72),shown=run); t('boathouse_pulley','boathouse_pulley',P(-2.72,3.02,1.418),turn=(-1,0,0,1080*4.14,3.),when='used generator_crank')
    t('boathouse_crank','boathouse_crank',P(-2.618,1.90,1.72),slide=(.028,0,0,3.),turn=(-1,0,0,1080,3.),when='used generator_crank',sound='motor_starts'); t('boathouse_fuel_tap','boathouse_fuel_tap',P(-3.45,.92,2.375),turn=(1,0,0,-90,.6),when='used fuel_tap',sound='lever_click'); t('boathouse_choke','boathouse_choke',P(-3.702,2.86,2.03),slide=(.05,0,0,.4),when='used choke_lever',sound='lever_click')
    t('boathouse_volts','boathouse_needle',P(-3.612,3.35,2.446),turn=(-1,0,0,66,2.4),when=run); t('boathouse_amperes','boathouse_needle',P(-3.612,3.65,2.446),turn=(-1,0,0,27,1.8),when=run)
    t('boathouse_fuse_door','boathouse_fuse_door',P(1.786,4.774,2.40),turn=(0,0,1,-118,1.1),when='used fuse_box',sound='hatch'); t('boathouse_map','boathouse_map',P(2.0,4.94,2.40),gone='used fuse_box',sound='paper')
    t('boathouse_fork','boathouse_fork',P(3.665,1.5,2.285),turn=(0,1,0,9,.15),when='used boathouse_phone'); t('boathouse_handset','boathouse_handset',P(3.608,1.5,2.312),gone='used boathouse_phone',sound='pick_up'); t('boathouse_tin_lid','boathouse_tin_lid',P(3.6925,-2.5,2.319),turn=(0,1,0,108,.9),when='used tin_box',sound='hatch')
    t('boathouse_bulbs','boathouse_bulbs',P(0,0,0),gone=run); t('boathouse_bulbs_on','boathouse_bulbs_on',P(0,0,0),shown=run,sound='lamp_on')
    for i,(x,y,z,lm,re) in enumerate(((0,-1.08,3.74,700,11),(.55,-3.24,3.60,640,10),(-1.95,4.32,3.30,560,8),(2.55,3.24,3.36,560,9),(-2.45,1.08,3.36,560,8),(0,-6.06,3.86,680,13))): b.lamp((O[0]+x,O[1]+y,z+.004),(0,0,-1),(1.,.70,.42),lm,re,(74.,88.) if i else (0,0),.03,name='boathouse_lamp_%d'%(i+1),when=run)
    b.loop('boathouse_engine','boat_motor',(O[0]-3.06,O[1]+1.90,1.9),.85,26,.72,when=run); b.loop('boathouse_water','water_lap',(O[0]+.2,O[1]-6.5,.1),.5,16)
    have=set(); [have.update(m for m,_,_ in json.loads(q.read(struct.unpack('<I',q.read(8)[4:])[0]))['parts']) for f in sorted(glob.glob(PK+'story/boathouse_*.glm')) for q in[open(f,'rb')]]            # the names as the packed models have them
    b.slots(dry=['bh_'+n for n in INSIDE]+sorted(m for m in have if m.startswith(tuple('ph_%s_'%n for n in SCANS))),both=['bh_webs','bh_blur','bh_papers','bh_thread'],lamp=['bh_glow'])
    b.J['pictures'].update({'st_boathouse_plates':'dials, plates and small enamel signs of the generator, drawn for the game','st_boathouse_signs':'enamel signs of the boathouse, drawn for the game','st_boathouse_papers':'receipts with a paper band, labels of paint tins, a calendar of March 1974 and the back of a folded map, drawn for the game','st_boathouse_webs':'spider webs, drawn for the game','st_boathouse_blur':'how much of the space between hub and rim the turning spokes cover, computed for the game'})
    for l in('boathouse_lock 95.93,4241.85,1.40 2','boathouse_room 98.1,4249.0,1.0 4','fuel_tap 92.55,4248.42,2.38 1.5','generator_crank 93.55,4249.40,1.72 1.4','choke_lever 92.30,4250.36,2.03 1.7','boathouse_phone 99.64,4249.00,2.24 1.6'): b.spot(l)              # the room: free floor beside the slip, the generator: where its parts sit now
run('boathouse',build,place)
