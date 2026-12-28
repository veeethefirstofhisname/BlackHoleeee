"""the small things of the story: two light signals, the line telephone, the pictures at the church, the frames, the nail, the chain of the jetty, the motor of the boat, and everything that one is given.
Shapes: st_things_rail.py, _wall.py, _boat.py, _items.py; materials _mat.py; drawn pictures _pic.py (with _ink.py); old photographs out of our own models: _photo.py.
THINGS=signal_bridge,letter_ ... builds only the models whose names begin like this, into the library named by THINGS_AS (for looking)"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_lib import *
PART=tuple(filter(None,os.environ.get('THINGS','').split(',')))
# the five rowing boats at the jetty: where the ring of their chain sits on the boards, how it is turned, and where the edge of the boat is, seen from the ring (x along the jetty, y to the boat, z up)
_R=(0,.30,0); BOATS=[((-158.84,2755.02,.745),-97.4,_R,(0,.80,-.262)),((-159.74,2762.45,.745),-97.4,_R,(0,.89,-.245)),((-160.46,2768.41,.745),-97.4,_R,(0,.88,-.262)),((-157.62,2757.04,.745),82.6,_R,(0,1.00,-.245)),((-158.70,2765.97,.745),82.6,_R,(0,1.00,-.262))]
def shapes():
    """name of the model -> what draws it"""
    import st_things_rail as ra,st_things_wall as wa,st_things_boat as bo,st_things_items as it
    S=dict(signal_bridge=lambda K:ra.signal(K,'console'),signal_station=lambda K:ra.signal(K,'ground'),signal_glow_red=lambda K:ra.glow(K,'red'),signal_glow_green=lambda K:ra.glow(K,'green'),
      mast_telephone=lambda K:(ra.phone_box(K),ra.cord(K)),mast_telephone_door=ra.phone_door,mast_handset=ra.handset,
      photo_wall=wa.photo_wall,photo_frame_night=lambda K:wa.night_frame(K,False),photo_frame_empty=lambda K:wa.night_frame(K,True),bell_frame=wa.bell_frame,house_deed=wa.house_deed,barn_strip=wa.barn_nail,
      jetty_posts=wa.posts,jetty_chain=wa.chain_closed,jetty_chain_open=wa.chain_fallen,jetty_sign=wa.sign,
      boat_motor=bo.motor,boat_motor_cover=bo.cover,boat_motor_cord=bo.pull,
      bee_box=it.bee_box,car_key=it.car_key,jeep_key=it.jeep_key,siding_key=it.siding_key,map_sheet=it.map_sheet,photo_1974=it.photo_1974,pay_list=it.pay_list,paper_band=it.paper_band,money_bundle=it.bundle,hand_lamp=it.hand_lamp,hand_lamp_glow=it.hand_lamp_glow)
    for i,(p,yaw,e,g) in enumerate(BOATS): S['jetty_boat_chain_%d'%(i+1)]=lambda K,e=e,g=g,i=i:wa.boat_chain(K,e,g,31+i)
    for i in range(1,25): S['letter_%02d'%i]=lambda K,i=i:it.letter(K,i); S['envelope_%02d'%i]=lambda K,i=i:it.envelope(K,i)
    return {k:f for k,f in S.items() if not PART or k.startswith(PART)}
def build():
    import st_things_kit as kit,st_things_mat as mat,time; t0=time.time(); M=mat.library()
    for i,(n,f) in enumerate(shapes().items()):
        K=kit.MK(20+i); f(K); kit.put(model(n),n,K,M); print('  %-22s %8d faces %6.1f s'%(n,sum(len(l[1]) for l in K.L),time.time()-t0),flush=True)
# ---- where they are
CHURCH,CAFE,BARN=('church',(-132,2700)),('town_b',(-182,2726.5)),('barn_a',(-155,489))
def house(w):
    """the place of the house nearest to a point"""
    q=np.load(PL+'town.npz')[w[0]].reshape(-1,3,4).astype(float); return q[np.argmin(np.linalg.norm(q[:,:2,3]-w[1],axis=1))]
JET=(-160.27,2772.40,.745,172.6)                                                          # the last metres of the jetty: middle, height of the boards, front to the shore
def place(b):
    B_=lambda *q:(lambda S:([S.box(*x) for x in q],S)[1])(Solid())
    # the signals: at the lower end of the bridge, and where the station begins
    s1=on('rail',-30,2.10,0,180,level=True); s2=on('rail',4438,2.10,0,180,level=True); mast=((-.47,-.06,-1.0),(-.33,.06,4.32),'metal'); cab=((-.52,-.21,.24),(-.28,-.06,.60),'metal')
    b.model('signal_bridge','track',[s1],shape=B_(mast,cab)); b.model('signal_station','track',[s2],shape=B_(mast,cab,((-.71,-.31,-1.2),(-.09,.31,-.70),'stone'),((-.59,-.38,-.40),(-.21,-.06,4.05),'metal')))
    lens=lambda M,z:times(M,(0,.16,3.20+z)); fwd=lambda M:M[:,1]-[0,0,.10]
    for n,M,red,green in(('bridge',s1,dict(gone='open bridge_signal'),dict(shown='open bridge_signal')),('station',s2,None,{})):
        for c,z,k in(('red',.0,red),('green',.30,green)):
            if k is None: continue
            b.thing('signal_%s_%s'%(n,c),'signal_glow_'+c,M,**k); sw=dict(gone=k.get('gone'),when=k.get('shown')); b.lamp(lens(M,z),fwd(M),(1.,.06,.03) if c=='red' else (.10,1.,.45),45.,22.,(10.,58.),.08,0,'signal_%s_%s_light'%(n,c),**{a:v for a,v in sw.items() if v})
    # the telephone on the outside of the railing
    t=on('rail',-52,2.20,.70,-90,level=True); b.model('mast_telephone','thing',[t],shape=B_(((-.15,-.10,-.23),(.15,.10,.24),'metal'),((-.035,-.24,-2.24),(.035,-.17,.41),'metal')))
    b.thing('mast_telephone_door','mast_telephone_door',both(t,at(.154,.0765,0)),turn=(0,0,1,-112.,1.1),when='beat mast_telephone',sound='hatch'); b.thing('mast_handset','mast_handset',both(t,at(.090,.010,.020,180.)))
    # the church, the house of the cafe, the barn
    ch=house(CHURCH); w=both(ch,at(-1.60,-2.75,1.66,180.)); b.model('photo_wall','thing',[w],shape=B_(((-.70,0,-.63),(.70,.075,.74),'wood'))); f=both(w,at(0,.054,-.060)); b.thing('photo_night','photo_frame_night',f,gone='used photo_wall'); b.thing('photo_empty','photo_frame_empty',f,shown='used photo_wall')
    b.model('bell_frame','thing',[both(ch,at(-2.75,-.54,1.58,-90.))]); b.model('house_deed','thing',[both(house(CAFE),at(0,5.90,1.52,0))]); b.model('barn_strip','thing',[both(house(BARN),at(-1.0,-3.80,.95,180.))])
    # the jetty: two posts, between them the chain with its lock and the new sign; everything falls when the lock is opened
    j=at(*JET); p=.885; b.model('jetty_posts','thing',[j],shape=B_(*[((s*p-.065,-.065,0),(s*p+.065,.065,1.09),'wood') for s in(-1,1)]))
    b.thing('jetty_chain','jetty_chain',j,gone='used jetty_chain',boxes=[(-p+.06,-.04,0,p-.06,.04,1.0)]); b.thing('jetty_chain_open','jetty_chain_open',j,shown='used jetty_chain')
    b.thing('jetty_sign','jetty_sign',both(j,at(0,0,.834)),slide=(0,.02,-.814,.45),turn=(1,0,0,88.,.55),when='used jetty_chain')
    for i,(q,yaw,e,g) in enumerate(BOATS): b.model('jetty_boat_chain_%d'%(i+1),'thing',[at(*q,yaw)])
    # the motor hangs on the motor boat and goes with it
    b.thing('boat_motor','boat_motor',at(0,0,0),on='motor_boat'); b.thing('boat_motor_cover','boat_motor_cover',at(0,0,0),on='motor_boat'); b.thing('boat_motor_cord','boat_motor_cord',at(0,-2.312,.800),on='motor_boat')
    # what one is given: models without a place
    for n in ['letter_%02d'%i for i in range(1,25)]+['envelope_%02d'%i for i in range(1,25)]+['bee_box','car_key','jeep_key','siding_key','map_sheet','photo_1974','pay_list','paper_band','money_bundle','hand_lamp','hand_lamp_glow']: b.model(n,'thing',[])
    b.slots(dry=['th_'+n for n in DRY],lamp=['th_glow_red','th_glow_green','th_glow_lamp']); b.J['pictures'].update(PICT)
    for l in SPOTS: b.spot(l)
DRY='letters_1 letters_2 letters_3 letters_4 letters_5 envelopes_1 envelopes_2 photos night map pay felt kraft leather'.split()
PICT={'st_things_letters_%d'%i:'letters of the 24 people, written by hand or typed for this game, stroke by stroke' for i in range(1,6)}
PICT.update({'st_things_envelopes_%d'%i:'24 envelopes with addresses, stamps and postmarks of our own drawing' for i in(1,2)})
PICT.update({'st_things_docs':'certificate of the bells, contract of the house, paper bands, sign of the jetty, plates of telephone, signal and motor, bank note: all drawn for this game, no real bank, no real money','st_things_photos':'ten old photographs made from our own pictures of the valley, with their captions','st_things_night':'the night train before departure, 14 February 1974: made from our own models','st_things_flat':'a normal map without any relief, for the drawn pictures'})
SPOTS=['# bridge_signal, mast_telephone, bell_frame and motor_cord stay where the plan has them. The others moved to where the wall is free',
 'photo_wall -132.87,2696.80,6.70 2.0','house_deed -182.20,2732.50,3.87 1.6','jetty_chain -160.30,2772.20,1.60 2','barn_nail -152.50,485.80,254.70 2']
if __name__=='__main__': run(os.environ.get('THINGS_AS','things'),build,place)
