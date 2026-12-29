"""The voices of the story: every line and every answer spoken, with the moods of moods.txt and the exact time of every sound for the lips.

  voices.py model               once: cuts the speech model in two passes (Kokoro 82M v1.0, Apache 2.0; folder in KOKORO: kokoro-fp32.onnx and voices/*.bin)
  voices.py say WHAT ...        records: all, a chapter (c1), a conversation (c1_wake), a line (c1_wake.003) or a person (who:nelly); PART=0/2 only every second one
  voices.py table               story/voices.txt, the entries in sounds/sounds.json, sums
  voices.py check [WHAT ...]    a speech recogniser listens (Whisper small, MIT; folder in WHISPER) and DNSMOS measures how clean it sounds
  voices.py list WHAT ...       shows what would be said, with the direction

How it works: pass 1 gives the length of every sound and the curves of pitch and loudness. Here they are directed (role, age, mood, manner), pass 2 makes the voice from them.
Nobody's voice is imitated: the speakers are mixtures of the model's own synthetic voices, changed in pitch, size of the throat and age.
"""
import os,sys,re,json,time,zlib
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); GAME=os.path.dirname(HERE); WORK=os.environ.get('VOICES',os.path.join(os.environ.get('TMPDIR','/tmp'),'voices')); KOKORO=os.environ.get('KOKORO',os.path.join(WORK,'kokoro'))+'/'; OUT=os.path.join(GAME,'sounds','voices')
RATE,STEP=24000,600; F0,EN='/encoder/F0_proj/Conv_output_0','/encoder/N_proj/Conv_output_0'

# ---------------------------------------------------------------------------------------------------------------- the cast
def R(timbre,prosody=None,gb=False,pitch=1.,lively=1.,pace=1.,body=1.,old=0.,breath=0.,pause=1.,loud=0.): return dict(timbre=timbre,prosody=prosody or timbre,gb=gb,pitch=pitch,lively=lively,pace=pace,body=body,old=old,breath=breath,pause=pause,loud=loud)
# timbre: whose sound; prosody: whose way of speaking; gb: British pronunciation; pitch, lively (range of the pitch), pace, pause: times; body: below 1 a larger throat; old: how much the voice trembles; breath: air in it
ROLE=dict(
 you=R('am_puck*.75+am_fenrir*.25','am_puck*.7+am_fenrir*.3',pitch=1.09,pace=.92,body=1.03),
 mira=R('af_heart',pitch=1.03,lively=1.08,pace=.98),
 tomas=R('am_michael',pitch=.97,lively=1.12,body=.99),
 aylin=R('af_bella',pitch=.93,lively=1.15,pace=.97,body=.985),
 klara=R('bf_emma','bf_emma*.8+bf_isabella*.2',True,pitch=.97,lively=1.35,pace=1.0,body=.985),
 nelly=R('bf_isabella*.7+bf_emma*.3','bf_isabella',True,pitch=.90,lively=1.35,pace=.92,body=.97,old=.9,breath=.35,pause=1.2),
 conductor=R('af_kore','af_kore*.6+bf_emma*.4',True,pitch=1.10,lively=.95,pace=.86),
 luca=R('af_sky*.6+af_heart*.4','af_sky',True,pitch=1.80,lively=.80,pace=.90,body=1.17),
 beat=R('bm_george',None,True,pitch=.86,lively=1.05,body=.965,breath=.1),
 martin=R('bm_fable','bm_fable*.6+bm_george*.4',True,pitch=.98,pace=.94,body=.98),
 ruedi=R('bm_lewis*.55+bm_george*.45','bm_lewis*.4+bm_george*.6',True,pitch=1.14,pace=.88,old=1.,breath=.45,pause=1.3),
 sepp=R('am_onyx*.45+bm_lewis*.55','bm_lewis',True,pitch=1.14,lively=1.12,pace=.96,body=.985,old=.45,breath=.25),
 kobel=R('am_onyx','am_onyx*.7+bm_lewis*.3',True,pitch=.95,pace=.90,body=.92,pause=1.1),
 radio=R('bm_daniel',None,True,lively=.9,pace=.89))
MOODS=['calm','glad','sad','worried','angry','surprised','tired']
# pitch, lively, pace, loudness (in the measure of the model), pauses
MOOD=dict(calm=(1,1,1,0,1),glad=(1.045,1.14,1.02,.15,.95),sad=(.955,.82,.90,-.45,1.25),worried=(1.03,1.05,1.05,-.05,1.0),angry=(1.02,1.18,1.04,.45,.9),surprised=(1.085,1.22,1.0,.25,1.05),tired=(.95,.80,.92,-.35,1.2))
# how it is said besides: pitch, lively, pace, loudness, pauses, air, decibel on the finished line
MANNER={'':(1,1,1,0,1,0,0),'shout':(1.20,1.08,.95,1.0,.9,0,3.0),'raise':(1.08,1.08,.98,.55,.95,0,1.5),'hush':(.955,.88,.95,-.75,1.1,.35,-3.5),'read':(.985,.86,.94,-.1,1.15,0,-.5),'speech':(1.02,1.0,.93,.35,1.25,0,1.0),'clear':(1.0,1.06,.86,.3,1.1,0,.5),'clear_raise':(1.08,1.08,.88,.5,1.05,0,1.5)}
WHOLE=dict(c4_bucket='raise',c4_follows='raise',c4_dark='hush',c4_rope='hush',c4_chain='raise',c4_middle='raise',c4_land='raise',c5_behind='raise',c7_couple='raise',call_hook_5='raise',hello_sign_point_1='raise',hello_sign_wave_1='raise',hello_sign_wave_2='raise',hello_sign_wave_3='raise',hello_sign_come_1='raise',hello_sign_come_3='raise',hello_sign_wait_1='raise',hello_sign_wait_3='raise',hello_sign_good_1='raise',call_hook_2='raise',call_hard_1='raise',call_hard_2='raise',call_start='raise',call_wire='raise',call_sand_1='shout',call_sand_2='raise',call_lever='raise',call_roll_1='shout',call_roll_2='shout',call_good_2='raise')                     # storm, waves, waterfall, engine
LINE={'c1_watch.006':'clear','c1_watch.007':'clear','c2_nelly.008':'clear','c1_conductor.003':'clear','c4_sheet.001':'clear','c7_kobel.002':'clear','c6_wall.005':'clear','c7_couple.001':'clear_raise','c3_anna.001':'shout','c1_wall.001':'raise','c1_beat.010':'hush','c3_anna.006':'hush','c3_anna.007':'hush','c3_anna.008':'hush','c2_nelly.012':'hush','c2_nelly.009':'hush','c6_gallery.004':'hush','c6_there.001':'hush','c6_wall.001':'read','c6_wall.002':'read','c6_wall.003':'read','c6_wall.010':'hush','c6_wall.011':'hush','c1_watch.009':'read','c2_bells.001':'read','c4_sheet.003':'read','c2_photo.004':'hush',
 'c6_radio.004':'raise','c7_bridge.002':'raise','c7_bridge.003':'hush','c7_decide.012':'raise','c7_decide.013':'raise','c7_decide.017':'raise','c7_decide.018':'hush','c7_decide.027':'speech','c7_decide.028':'speech','c7_decide.029':'speech','c7_decide.030':'speech','c7_decide.031':'speech','c7_decide.032':'hush','c7_kobel.001':'raise','c7_kobel.007':'hush','c3_asked.003':'hush','c5_drinks.006':'hush','c7_oil.002':'hush','c7_back.002':'hush','c7_back.004':'hush','c7_decide.041':'hush','c7_decide.042':'hush','c7_decide.043':'hush','c7_kobel.008':'hush','c7_beat.008':'hush','c7_beat.006':'hush','c3_chase2.004':'hush','c3_chase1.004':'hush','c1_conductor.007':'hush','c1_wall.008':'hush','c7_watch.001':'hush','c1_watch.010':'hush'}
ANSWER={'hello_bieri_1.002':'surprised','hello_villager_8_1.003':'glad','hello_egli_2.004':'worried','hello_lauber_1.002':'glad','c1_beat.007':'worried','c1_beat.008':'calm','c1_conductor.004':'calm','c1_conductor.005':'surprised','c2_martin.005':'calm','c2_map.008':'worried','c2_match.008':'worried','c2_nelly.004':'worried','c2_nelly.006':'worried','c3_chase2.005':'angry','c3_chase2.006':'sad','c4_phone.006':'angry','c4_phone.007':'angry','c5_farm.003':'worried','c5_farm.004':'glad','c6_wall.013':'surprised','c6_wall.014':'surprised','c6_wall.015':'worried','c7_decide.008':'angry','c7_decide.010':'surprised','c7_kobel.003':'worried','c1_wake.005':'glad'}
# said in another way than written: pieces with their own mood and manner ('-': as the line)
SAY={'c2_klara.010':[("The blue one, behind the house. If you scratch it, you will be washing dishes until Christmas.",'-','-'),("Mother! Somebody for you!",'calm','shout')],
 'c1_timetable.003':[("There is a strip of paper in it.",'-','-'),("Cantonal Bank. One hundred notes of one hundred francs. The thirteenth of February, nineteen seventy four.",'calm','read')],
 'c2_bells.003':[("Look at the frame.",'-','-'),("The first banknote, for luck, with its paper band. The thirteenth of February, nineteen seventy four.",'surprised','')],
 'c2_deed.002':[("Bought by Viktor Grauholz, the fourth of March, nineteen seventy four. Paid in cash.",'calm','read'),("The clip that holds it together is a paper band. The thirteenth of February.",'surprised','')],
 'c2_photo.001':[("Here.",'-','-'),("The night train before departure, the fourteenth of February, nineteen seventy four.",'calm','read'),("That is it. That is the very night.",'-','hush')],
 'c2_photo.006':[("There is something on the back.",'-','-'),("Twenty past five, platform.",'calm','read')],
 'c7_decide.039':[("The story is written. One finger, and the whole country reads it. This morning I would not have asked. But he was your grandfather, before he was my story.",'-','-'),("What do I do?",'worried','hush')],
 'c4_chain.002':[("By order of the harbour office, M Grauholz.",'calm','read'),("Since when do we have a harbour office?",'-','raise')],
 'c4_receipt.001':[("A tin full of receipts.",'-','-'),("Four boats. Paid in cash, the ninth of March, nineteen seventy four.",'calm','read'),("And round it a paper band, because why should one throw away a good band.",'-','-')],
 'c6_lunchbox.001':[("A lunch box. O Kobel. And a crossword puzzle, with a paper band for a bookmark. The thirteenth of February.",'-','-')],
 'c1_watch.003':[("J S. Nineteen sixty one.",'-','-')],'c6_wall.001':[("The fourteenth of February. I am alive. The door does not open from here. A R.",'-','-')],'c6_wall.002':[("The fifteenth of February. Grauholz came himself. He says that I can choose.",'-','-')],
 'c3_envelope.004':[("The bands are still on the money. The thirteenth of February.",'-','-')],'c4_sheet.003':[("Siding F. Built in nineteen forty three. Secret.",'-','-')],
 'c2_martin.005':[("Steiner.",'-','-')],'c5_farm.002':[("Everybody on the rope. I go first. You go last and look after the knots.",'-','-')],'c7_decide.006':[("The story is written. One finger, and the whole country reads it. Her name, his name, everything. He is finished. Say something!",'-','-')],
 'c1_wall.001':[("Stop!",'surprised','raise'),("There, on the wall.",'-','')],'c1_order.005':[("Me?",'surprised','')]}
# the same with the name that the player has if nobody has changed it
NAMED={'c7_decide.039':[("The story is written. One finger, and the whole country reads it. This morning I would not have asked. But he was your grandfather, before he was my story.",'-','-'),("Jonas. What do I do?",'worried','hush')],'c2_martin.005':[("Jonas Steiner.",'-','-')],'c5_farm.002':[("Everybody on the rope. I go first. Jonas goes last and looks after the knots.",'-','-')],'c7_decide.006':[("The story is written. One finger, and the whole country reads it. Her name, his name, everything. He is finished. Jonas, say something!",'-','-')]}
# ---- the twenty four letters: who gets them today, and the voices of 1974 that read them aloud
ROLE.update(
 hess=R('am_adam*.5+bm_lewis*.5','bm_lewis',True,pitch=1.08,lively=1.1,pace=.92,old=.8,breath=.35,pause=1.2),
 gina=R('af_sarah','af_sarah*.6+bf_emma*.4',True,pitch=.96,lively=1.3),
 frei=R('bm_daniel*.5+bm_lewis*.5','bm_daniel',True,pitch=1.06,lively=.88,pace=.90,old=.8,breath=.3,pause=1.2),
 amsler=R('am_eric',pace=.96,body=.985),
 vreni=R('bf_alice*.6+bf_lily*.4','bf_alice',True,pitch=.95,lively=1.15,pace=.90,old=.75,breath=.3,pause=1.15),
 vogt=R('am_echo*.4+bm_george*.6','bm_george',True,pitch=1.12,lively=.85,pace=.86,old=1.,breath=.4,pause=1.3),
 bieri=R('am_onyx*.4+bm_fable*.6','bm_fable',True,pitch=1.10,lively=1.25,pace=.96,old=.85,breath=.3),
 lauber=R('am_adam*.6+bm_george*.4','am_adam',True,pitch=1.10,lively=1.1,pace=.90,old=.95,breath=.35,pause=1.2),
 aldo=R('am_fenrir*.6+am_onyx*.4','am_fenrir',pitch=1.08,lively=1.3,old=.55,breath=.25),
 demir=R('am_liam*.5+am_onyx*.5','am_liam',pitch=.95,lively=.95,pace=.90,body=.97,pause=1.15),
 bus_driver=R('am_echo','am_echo*.6+am_michael*.4',pitch=.95,pace=.93,body=.975),
 marta=R('bf_lily*.7+af_river*.3','bf_lily',True,pitch=.93,lively=1.3,pace=.94,old=.7,breath=.25),
 old_man=R('bm_lewis*.5+am_echo*.5','bm_lewis',True,pitch=1.10,lively=.95,pace=.86,old=.95,breath=.45,pause=1.3),
 rosa=R('af_aoede*.6+af_sarah*.4','af_aoede',pitch=.98,lively=1.1,pace=.97),
 ueli=R('bm_george*.5+am_santa*.5','bm_george',True,lively=1.2,pace=.98,old=.5,breath=.2),
 egli=R('am_onyx*.6+bm_lewis*.4','bm_lewis',True,pitch=1.02,lively=.85,pace=.86,body=.96,old=.85,breath=.35,pause=1.3),
 rosmarie=R('bf_lily*.5+bf_isabella*.5','bf_lily',True,pitch=.92,pace=.88,old=.8,breath=.4,pause=1.25),
 lena=R('af_sky*.4+af_jessica*.6','af_sky',True,pitch=1.86,lively=.85,pace=.86,body=1.19),
 lukas=R('af_jessica*.4+af_sky*.6','af_jessica',True,pitch=1.55,lively=.90,pace=.94,body=1.13),
 peter=R('af_sky*.7+af_kore*.3','af_sky',True,pitch=1.70,lively=.85,pace=.90,body=1.15),
 fund=R('bm_daniel','bm_daniel*.7+bm_george*.3',True,pace=.91),
 school=R('bm_george','bm_fable*.4+bm_george*.6',True,pitch=.95,pace=.90),
 hospital=R('af_kore*.6+bf_emma*.4','bf_emma',True,pace=.93),
 lucia=R('if_sara*.5+af_bella*.5','if_sara*.4+af_bella*.6',lively=1.2,pace=.96),
 army=R('am_onyx*.6+bm_daniel*.4','bm_daniel',True,pitch=.92,lively=.85,pace=.95,body=.95),
 heinrich=R('am_puck*.5+bm_fable*.5','bm_fable',True,pitch=1.02,pace=.88,breath=.12,pause=1.2),
 young_vreni=R('bf_alice*.7+bf_lily*.3','bf_alice',True,pitch=1.06,lively=1.15,pace=.96),
 young_ernst=R('am_adam*.6+bm_george*.4','am_adam',True,pitch=.98,lively=1.15,pace=.96),
 club=R('am_fenrir*.5+bm_george*.5','bm_george',True,pitch=.95,lively=1.2,pace=.94,body=.97),
 well=R('am_onyx*.5+am_liam*.5','am_liam',pitch=.98,pace=.86,body=.97,old=.6,breath=.25,pause=1.25),
 clock=R('bm_lewis*.6+bm_fable*.4','bm_fable',True,pitch=1.05,pace=.92,old=.4,breath=.15),
 sister=R('if_sara*.5+bf_emma*.5','if_sara*.4+bf_emma*.6',True,pitch=.92,lively=1.25,pace=.97),
 passenger=R('am_michael*.5+am_liam*.5','am_liam',pitch=1.02,pace=.90,breath=.1),
 bees=R('bm_george*.6+am_onyx*.4','bm_george',True,pitch=.93,pace=.88,body=.97,old=.25),
 march=R('bm_fable*.5+am_santa*.5','bm_fable',True,pitch=.98,lively=1.25),
 bank=R('bm_daniel*.6+bm_fable*.4','bm_daniel',True,pitch=.97,lively=.85,pace=.89),
 mother=R('bf_isabella*.6+af_sarah*.4','bf_isabella',True,pitch=.93,lively=1.15,pace=.93),
 bride=R('bf_lily*.7+af_heart*.3','bf_lily',True,pitch=1.05,pace=.93,breath=.15,pause=1.15))
# ---- people of the village and guests, who only answer when somebody says hello (story/village.talk)
ROLE.update(
 villager_1=R('am_michael*.45+am_eric*.55','am_eric*.6+am_michael*.4',pitch=1.05,lively=1.15,pace=1.02),
 villager_2=R('af_nova*.55+af_sarah*.45','af_nova',pitch=1.02,lively=1.15,pace=1.02),
 villager_3=R('am_adam*.5+bm_daniel*.5','bm_daniel',True,pitch=.97,lively=.95,pace=.93,body=.975,breath=.12),
 villager_4=R('bf_emma*.4+af_alloy*.6','bf_emma',True,pitch=1.02,lively=1.15,pace=1.05),
 villager_5=R('af_jessica*.8+af_sky*.2','af_jessica',pitch=1.12,lively=.72,pace=.95,body=1.05),
 villager_6=R('am_echo*.4+am_puck*.6','am_puck',pitch=.99,lively=1.15,pace=1.04,breath=.55,pause=.95),
 villager_7=R('am_onyx*.55+am_fenrir*.45','am_onyx',True,pitch=.93,pace=.95,body=.95,breath=.08),
 villager_8=R('bf_isabella*.45+bf_alice*.55','bf_alice*.5+bf_isabella*.5',True,pitch=1.02,lively=1.3,pace=.93,body=.99,old=.45,breath=.15),
 crowd_1=R('af_alloy*.4+af_heart*.6','af_alloy',pitch=.95,lively=1.0,pace=.98,body=.985),
 crowd_2=R('am_liam*.65+am_puck*.35','am_liam',pitch=1.06,lively=1.2,pace=1.0),
 crowd_3=R('af_river*.6+bf_lily*.4','af_river*.5+bf_emma*.5',True,pitch=.95,lively=1.1,pace=.93,body=.985),
 cafe_1=R('af_sky*.45+af_bella*.55','af_bella',pitch=1.08,lively=1.2,pace=1.0,body=1.01),
 cafe_2=R('bm_fable*.55+am_michael*.45','bm_fable',True,pitch=.95,lively=1.05,pace=.95,body=.98))
LETTER_MOOD=dict(l01='glad',l02='glad',l05='calm',l06='glad',l08='glad',l09='worried',l10='glad',l11='angry',l12='calm',l13='glad',l14='glad',l16='worried',l17='glad',l18='worried',l19='worried',l22='angry',l23='glad',l24='sad')
# names: American, British
LEX={'Anna':('ˈænə','ˈænə'),'Beat':('bˈAɑt','bˈAat'),'Ruedi':('ɹˈuədi','ɹˈuːədi'),'Grauholz':('ɡɹˈWhˌOlts','ɡɹˈWhˌɒlts'),'Steiner':('ʃtˈInəɹ','ʃtˈInə'),'Jakob':('jˈɑkˌɑb','jˈɑːkɒb'),'Aylin':('ˈIlɪn','ˈIlɪn'),'Mira':('mˈiɹə','mˈiːɹə'),'Tomas':('tˈOmɑs','tˈQmas'),'Zaugg':('tsˈWk','tsˈWk'),'Kobel':('kˈObᵊl','kˈQbᵊl'),'Jonas':('ʤˈOnəs','ʤˈQnəs'),'Rieder':('ɹˈidəɹ','ɹˈiːdə'),'Viktor':('vˈɪktəɹ','vˈɪktə'),'A R':('ˈA ˈɑɹ','ˈA ˈɑː'),'J S':('ʤˈA ˈɛs','ʤˈA ˈɛs'),'O Kobel':('ˈO kˈObᵊl','ˈQ kˈQbᵊl'),'Vreni':('fɹˈɛni','fɹˈɛni'),'Vogt':('fˈOkt','fˈQkt'),'Kunz':('kˈʊnts','kˈʊnts'),'Frei':('fɹˈI','fɹˈI'),'Imhof':('ˈɪmhOf','ˈɪmhQf'),'Amsler':('ˈɑmzləɹ','ˈamzlə'),'Ueli':('ˈuəli','ˈuːəli'),'Hans':('hˈɑns','hˈans'),'Paolo':('pˈWlO','pˈWlQ'),'Gina':('ʤˈinə','ʤˈiːnə'),'Aldo':('ˈɑldO','ˈaldQ'),'Egli':('ˈɛɡli','ˈɛɡli'),'Demir':('dəmˈɪɹ','dəmˈɪə'),'Lauber':('lˈWbəɹ','lˈWbə'),'Luca':('lˈukə','lˈuːkə')}
FILTER_PLACE=('_radio','_phone')

# ---------------------------------------------------------------------------------------------------------------- the lines
def lines():
    """id -> (who, text, mood)"""
    o={}; moods={}
    for l in open(GAME+'/story/moods.txt',encoding='utf-8'):
        w=l.split('#')[0].split()
        for i in range(1,len(w)-1,2): moods[w[0]+'.'+w[i]]=w[i+1]
    for c in [f'c{k}' for k in range(1,8)]+['village']:
        t=None; n=0
        for l in open(f'{GAME}/story/{c}.talk',encoding='utf-8'):
            l=l.strip()
            if not l or l[0]=='#' or (t is None and l.startswith('person ')): continue
            if l.startswith('== '): t=l[3:].strip(); n=0; continue
            if l=='all' or l.startswith(('= ','-> ','if ','do ')): continue
            n+=1; i=f'{t}.{n:03d}'
            if l[0]=='*': x=re.sub(r'^\*\s*(\[[^\]]*\]\s*)?','',l); x=x[:x.rindex('->')].strip(); o[i]=('you',x,ANSWER.get(i,'calm'))
            else: who,x=l.split(': ',1); o[i]=(who,x.strip(),moods.get(i,'calm'))
    q=None                                                                                                               # the letters, numbered as in read_letters() of core/gl_story.h
    for l in open(GAME+'/story/letters.txt',encoding='utf-8'):
        k,_,x=l.strip().partition(' '); x=x.strip()
        if not k or k[0]=='#': continue
        if k=='letter': q=dict(id=x.split()[0],who='',mood='calm',voice='',n=1); i='letter_'+q['id']
        elif k in('who','mood','voice'): q[k]=x
        elif k=='text': a=o.get(i+'.001'); o[i+'.001']=(q['voice'],(a[1]+' \n ' if a else '')+x,LETTER_MOOD.get(q['id'],'calm'))
        elif k=='says': q['n']+=1; o[f"{i}.{q['n']:03d}"]=(q['who'],x,q['mood'])
    return o
OWN=('mira','tomas','aylin')
def plan():
    """id -> dict(who, pieces, filter): everything that is recorded"""
    o={}
    for i,(who,x,mood) in lines().items():
        if i.startswith('letter_'):                                                                                     # what stands in brackets is done and not said: a pause
            if not who: continue
            x=re.sub(r'\be5\b','e five',re.sub(r'\bf8\b','f eight',x)).replace('VRENI','Vreni').replace('Mr ','Mister '); page=i.endswith('.001'); parts=[a.strip() for a in re.split(r'\([^)]*\)|\n',x)]; parts=[a for a in parts if a]
            assert parts,i; o[i]=dict(who=who,pieces=[(a,mood,'') for a in parts],filter='page' if page else '',gap=.55 if page else .9); continue
        if x.startswith('('): continue
        talk=i.split('.')[0]; manner=LINE.get(i,WHOLE.get(talk,'')); radio='radio' if who=='radio' or (talk.endswith('_radio') and who=='beat') else 'phone' if talk.endswith('_phone') and who!='you' else ''
        piece=lambda L: [(a,mood if b=='-' else b,manner if c=='-' else c) for a,b,c in L]
        o[i]=dict(who=who,pieces=piece(SAY.get(i,[(x,'-','-')])),filter=radio)
        if who=='you' and i.startswith('hello_'):                                                                         # small talk is said by whoever walks up: the friends say it with their own voices
            for k in OWN: o[f'{i}.{k}']=dict(o[i],who=k)
        if i in NAMED: o[i+'.jonas']=dict(who=who,pieces=piece(NAMED[i]),filter=radio)
        assert all('{' not in p[0] for p in o[i]['pieces']),i
    return o
def wanted(P,words):
    k=[i for i in P if any(w=='all' or i==w or i.startswith(w+'.') or i.split('_')[0]==w or (w[:4]=='who:' and P[i]['who']==w[4:]) for w in words)]; a,b=map(int,os.environ.get('PART','0/1').split('/')); return k[a::b]
def sound_name(i): return 'voice_'+i.replace('.','_')

# ---------------------------------------------------------------------------------------------------------------- the model
def cut_model():
    import onnx; from onnx import helper,TensorProto as T
    m=onnx.load(KOKORO+'kokoro-fp32.onnx'); g=m.graph; div='/encoder/Div_output_0'
    for n in g.node:
        if n.op_type=='Round' and n.input[0]==div: n.input[0]='stretched'
    k=[i for i,n in enumerate(g.node) if n.op_type=='Round' and n.input[0]=='stretched'][0]; g.node.insert(k,helper.make_node('Mul',[div,'stretch'],['stretched'],name='stretch_it')); v=lambda n,s: helper.make_tensor_value_info(n,T.FLOAT,s); g.input.append(v('stretch',[1,'sequence_length']))
    def prune(outs,drop=()):
        p=onnx.ModelProto(); p.CopyFrom(m); q=p.graph; del q.output[:]; q.output.extend(outs); need={o.name for o in outs}; keep=[]
        for n in reversed(q.node):
            if any(o in need for o in n.output) and not all(o in drop for o in n.output): keep.append(n); need.update(n.input)
        keep.reverse(); del q.node[:]; q.node.extend(keep); ini=[x for x in q.initializer if x.name in need]; del q.initializer[:]; q.initializer.extend(ini); inp=[x for x in q.input if x.name in need]; del q.input[:]; q.input.extend(inp); return p
    onnx.save(prune([v('/encoder/Clip_output_0',[1,'sequence_length']),v(F0,[1,1,'f']),v(EN,[1,1,'f'])]),WORK+'/pass1.onnx'); g.input.extend([v(F0,[1,1,'f']),v(EN,[1,1,'f'])]); onnx.save(prune([g.output[0]],(F0,EN)),WORK+'/pass2.onnx')
_ses={}; _pack={}; _g2p={}; _voc={}
def session(n):
    if n not in _ses:
        import onnxruntime as ort; o=ort.SessionOptions(); o.intra_op_num_threads=int(os.environ.get('T','2')); o.inter_op_num_threads=1; o.log_severity_level=3; _ses[n]=ort.InferenceSession(f'{WORK}/{n}.onnx',o,providers=['CPUExecutionProvider'])
    return _ses[n]
def style(spec,row):
    o=0
    for p in spec.split('+'):
        n,_,k=p.partition('*')
        if n not in _pack: _pack[n]=np.fromfile(f'{KOKORO}voices/{n}.bin','f4').reshape(510,256)
        o=o+_pack[n][row]*float(k or 1)
    return o
def sounds_of(text,gb):
    """text -> the sounds of the language"""
    if gb not in _g2p:
        from misaki import en,espeak; _g2p[gb]=en.G2P(trf=False,british=gb,fallback=espeak.EspeakFallback(british=gb))
    if not _voc:
        import kokoro_onnx; _voc.update(json.load(open(os.path.join(os.path.dirname(kokoro_onnx.__file__),'config.json')))['vocab'])
    for n in sorted(LEX,key=len,reverse=True):
        p=LEX[n][gb]; text=re.sub(rf"(?<![\w\[/]){n}('s)?(?![\w\]])(?![^\[]*\])",lambda q: f"[{q.group(0)}](/{p}{('s' if p[-1] in 'ptkf' else 'z') if q.group(1) else ''}/)",text)
    ps,_=_g2p[gb](text); return [c for c in ps if c in _voc],[c for c in ps if c not in _voc]
PAUSE=set('.,;:!?—…')
def soft_noise(n,rng,cut):
    from scipy.signal import butter,sosfiltfilt; x=rng.standard_normal(n+200); y=sosfiltfilt(butter(2,cut,output='sos'),x)[100:-100]; return y/(y.std()+1e-9)
def perform(text,role,mood,manner,seed):
    """one piece: the voice, and (sound, from, seconds) of every sound"""
    from scipy.signal import resample_poly,butter,sosfilt,sosfiltfilt; from fractions import Fraction
    r=ROLE[role]; m=MOOD[mood]; q=MANNER[manner]; rng=np.random.default_rng(zlib.crc32(seed.encode())); body=r['body']; pace=r['pace']*m[2]*q[2]; gap=r['pause']*m[4]*q[4]; keep,lost=sounds_of(text,r['gb']); assert keep and not lost,(text,lost)
    n=len(keep); assert n<509,(text,n); x=np.array([[0]+[_voc[c] for c in keep]+[0]],dtype=np.int64); st=np.concatenate([style(r['timbre'],n)[:128],style(r['prosody'],n)[128:]])[None].astype('f4'); s=np.full((1,n+2),body/pace,'f4')
    for i,c in enumerate(keep):
        if c in PAUSE or (c==' ' and i and keep[i-1] in PAUSE): s[0,i+1]*=gap*pace
    a=dict(input_ids=x,style=st,speed=np.array([1.],'f4'),stretch=s); d,f,e=session('pass1').run(None,a); v=f[0,0].astype('f8'); on=v>45; e=e.astype('f8')
    if on.any():
        c=np.exp(np.log(v[on]).mean()); t=np.where(on,c*(np.maximum(v,1)/c)**(r['lively']*m[1]*q[1])*r['pitch']*m[0]*q[0]/body,v); k=len(v); hz=80.*body                      # two values for each frame of 25 ms
        wob=1+.0035*soft_noise(k,rng,.18)                                                                                                                                       # nobody holds a tone quite still
        if r['old']: ph=2*np.pi*np.cumsum(4.6+.7*soft_noise(k,rng,.02))/hz; wob+=r['old']*(.017*np.sin(ph)*(1+.5*soft_noise(k,rng,.02))+.006*soft_noise(k,rng,.35)); e[0,0]+=r['old']*.16*np.sin(ph+.9)*on
        f=np.where(on,np.clip(t*wob,50,520),v)[None,None]; e[0,0]+=(m[3]+q[3]+r['loud'])*on
    w=session('pass2').run(None,{**a,F0:f.astype('f4'),EN:e.astype('f4')})[0].reshape(-1).astype('f8'); t=np.concatenate([[0],np.cumsum(d[0])])*STEP/RATE; marks=[(c,t[i+1],t[i+2]-t[i+1]) for i,c in enumerate(keep)]; air=r['breath']+q[5]
    if air: b=sosfilt(butter(2,[2200/(RATE/2),7800/(RATE/2)],'band',output='sos'),rng.standard_normal(len(w))); w=w+b*np.sqrt(np.maximum(sosfiltfilt(butter(1,18/(RATE/2),output='sos'),w**2),0))*.16*air
    if abs(body-1)>1e-3: z=Fraction(body).limit_denominator(60); w=resample_poly(w,z.denominator,z.numerator); marks=[(c,a/float(z),l/float(z)) for c,a,l in marks]              # made longer and lower, played back faster: the whole throat becomes smaller
    first=max(marks[0][1]-.05,0); last=marks[-1][1]+marks[-1][2]*(.35 if marks[-1][0] in PAUSE else 1)+.09; A,B=int(first*RATE),min(int(last*RATE),len(w)); w=w[A:B].copy(); k=int(.008*RATE); w[:k]*=np.linspace(0,1,k); k=min(int(.05*RATE),len(w)//4); w[-k:]*=np.linspace(1,0,k)**2
    return level(w,-20+q[6]),[(c,a-A/RATE,l) for c,a,l in marks]
def level(w,db):
    """the loudness of the parts in which somebody really speaks"""
    n=int(.02*RATE); p=(w[:len(w)//n*n].reshape(-1,n)**2).mean(1) if len(w)>=n else np.array([(w**2).mean()]); top=np.percentile(p,95); a=p[p>top*10**-2.5].mean(); return w*10**(db/20)/np.sqrt(a+1e-12)
def finish(w,kind,seed):
    """no rumble, no peaks; radio and telephone"""
    from scipy.signal import butter,sosfilt; rng=np.random.default_rng(zlib.crc32(seed.encode())+1); w=sosfilt(butter(2,65/(RATE/2),'high',output='sos'),w)
    if kind=='page':                                                                                                    # a voice that one hears while reading: a little warm, a little far away
        from scipy.signal import fftconvolve; n=int(.62*RATE); t=np.arange(n)/RATE; tail=sosfilt(butter(2,[180/(RATE/2),3600/(RATE/2)],'band',output='sos'),rng.standard_normal(n))*np.exp(-t/.13); tail[:int(.017*RATE)]=0; tail/=np.sqrt((tail**2).sum()); w=np.concatenate([w,np.zeros(int(.5*RATE))]); w=sosfilt(butter(1,6200/(RATE/2),output='sos'),w); w=w+.30*fftconvolve(w,tail)[:len(w)]; k=int(.12*RATE); w[-k:]*=np.linspace(1,0,k); return limit(level(w,-20.5)),0.
    if kind:
        lo,hi,drive,hiss=(380,2900,3.2,.012) if kind=='radio' else (300,3400,1.8,.0035); s=butter(4,[lo/(RATE/2),hi/(RATE/2)],'band',output='sos'); w=np.tanh(sosfilt(s,w)*drive*3)/(drive*1.6); pad=int(.09*RATE); w=np.concatenate([np.zeros(pad),w,np.zeros(pad)]) if kind=='radio' else w; h=sosfilt(s,rng.standard_normal(len(w)))
        g=np.full(len(w),hiss*3)
        if kind=='radio': g[:pad]=.055; g[-pad:]=.07
        w=w+h*g; w=level(w,-21); return limit(w),(pad/RATE if kind=='radio' else 0.)
    return limit(w),0.
def limit(w,top=.89):
    a=np.abs(w); k=.70; return np.where(a>k,np.sign(w)*(k+(top-k)*np.tanh((a-k)/(top-k))),w)
MOUTH={}
for k,s in dict(A='aæɑʌɐ',E='ɛəɜɚ',I='iɪᵻj',O='ɔɒo',U='uʊ',M='mbp',F='fv',T='tdnlɾT',S='sz',R='ɹr',H='ʃʒʤʧ',K='kɡhŋʔ',D='θð',W='w').items():
    for c in s: MOUTH[c]=k
MOUTH.update({'ᵊ':'E'}); PAIR={'A':'EI','I':'AI','O':'OU','Q':'OU','W':'AU','Y':'OI'}
def mouth(marks):
    """(sound, from, seconds) -> what the mouth does, for Speech::play in core/gl_body.h: letter and number of frames of 25 ms"""
    bits=[]; strong=False                                                                                                        # (letter or '.', from, to)
    for c,a,l in marks:
        if c=='ˈ': strong=True; hold=a; continue
        if c in 'ˌː':
            if bits: bits[-1][2]=a+l
            continue
        if strong: a,l=hold,a+l-hold
        up=(lambda x: x.upper() if strong else x.lower())
        if c in PAIR: bits+=[[up(PAIR[c][0]),a,a+l*.6],[PAIR[c][1].lower(),a+l*.6,a+l]]; strong=False
        elif c in MOUTH: bits.append([up(MOUTH[c]),a,a+l]); strong=strong and MOUTH[c] not in 'AEIOU'
        else: bits.append(['.',a,a+l])
        if strong and c in MOUTH: hold=a+l
    o='';now=0
    if bits and round(bits[0][1]/.025)>0: now=round(bits[0][1]/.025); o=f'.{now}'
    for k,a,b in bits:
        n=max(round(b/.025)-now,0)
        if n: o+=k+(str(n) if n>1 else ''); now+=n
    return re.sub(r'\.(\d*)\.(\d*)',lambda m: '.'+str(int(m[1] or 1)+int(m[2] or 1)),re.sub(r'\.(\d*)\.(\d*)',lambda m: '.'+str(int(m[1] or 1)+int(m[2] or 1)),o))
def record(i,p):
    W=[]; M=[]; t=0.
    for k,(text,mood,manner) in enumerate(p['pieces']):
        w,m=perform(text,p['who'],mood,manner,f'{i}/{k}'); M+=[(c,a+t,l) for c,a,l in m]; W.append(w); t+=len(w)/RATE
        if k+1<len(p['pieces']): z=int(p.get('gap',.22)*RATE); W.append(np.zeros(z)); t+=z/RATE
    w,late=finish(np.concatenate(W),p['filter'],i); return w,[(c,a+late,l) for c,a,l in M]

# ---------------------------------------------------------------------------------------------------------------- commands
def say(words):
    import soundfile as sf; P=plan(); os.makedirs(OUT,exist_ok=True); os.makedirs(WORK+'/marks',exist_ok=True); T0=time.time(); total=0.
    for i in wanted(P,words):
        f=f'{OUT}/{sound_name(i)}.wav'; key=json.dumps([P[i],ROLE[P[i]['who']],[MOOD[p[1]] for p in P[i]['pieces']],[MANNER[p[2]] for p in P[i]['pieces']],VERSION]); m=f'{WORK}/marks/{i}.json'
        if os.path.exists(f) and os.path.exists(m) and json.load(open(m))['key']==key and 'again' not in words: continue
        w,marks=record(i,P[i]); sf.write(f+'.new',w,RATE,subtype='PCM_16',format='WAV'); os.replace(f+'.new',f); json.dump(dict(key=key,seconds=len(w)/RATE,mouth=mouth(marks),marks=[(c,round(float(a),3),round(float(l),3)) for c,a,l in marks]),open(m,'w'),ensure_ascii=False); total+=len(w)/RATE; print(f'{i:22s} {P[i]["who"]:9s} {len(w)/RATE:5.2f} s  {time.time()-T0:6.0f} s',flush=True)
    print(f'done: {total:.0f} s of speech in {time.time()-T0:.0f} s')
VERSION=1
def table():
    P=plan(); T={}; missing=[]; seconds=0
    for i in P:
        m=f'{WORK}/marks/{i}.json'
        if not (os.path.exists(m) and os.path.exists(f'{OUT}/{sound_name(i)}.wav')): missing.append(i); continue
        q=json.load(open(m)); T[i]=(q['seconds'],q['mouth']); seconds+=q['seconds']
    for f in os.listdir(OUT):
        if f.endswith('.wav') and f[:-4] not in {sound_name(i) for i in P}: os.remove(f'{OUT}/{f}'); print('no longer needed:',f)
    head='# the recorded voices (made by tool/voices.py): number of the line, seconds, what the mouth does (Speech::play in core/gl_body.h)\n# .jonas: the same line with the name that the player has if nobody has changed it\n'
    with open(GAME+'/story/voices.txt.new','w') as o: o.write(head+''.join(f'{i} {s:.3f} {m}\n' for i,(s,m) in T.items()))
    os.replace(GAME+'/story/voices.txt.new',GAME+'/story/voices.txt'); J=[s for s in json.load(open(GAME+'/sounds/sounds.json'))['sounds'] if not s['name'].startswith('voice_')]; J+=[dict(name=sound_name(i),file=f'voices/{sound_name(i)}.wav',loop=False,gain=1.0,about=P[i]['who']) for i in T]
    with open(GAME+'/sounds/sounds.json.new','w') as o: o.write('{ "sounds": [\n'+',\n'.join('  '+json.dumps(j) for j in J)+'\n] }\n')
    os.replace(GAME+'/sounds/sounds.json.new',GAME+'/sounds/sounds.json'); by={}
    for i,(s,_) in T.items(): by.setdefault(P[i]['who'],[]).append((s,sum(len(p[0]) for p in P[i]['pieces'])))
    print(f'{len(T)} voices of {len(P)}, {seconds/60:.1f} minutes; missing: {len(missing)} {missing[:6]}'); print('  '.join(f'{w} {len(v)}: {sum(b for _,b in v)/sum(a for a,_ in v):.1f} letters/s' for w,v in by.items()))
def check(words):
    import soundfile as sf,onnxruntime as ort; from scipy.signal import resample_poly; from faster_whisper import WhisperModel; import speechmos
    ear=WhisperModel(os.environ.get('WHISPER',WORK+'/whisper'),device='cpu',compute_type='int8',cpu_threads=int(os.environ.get('T','2'))); o=ort.SessionOptions(); o.intra_op_num_threads=1; o.log_severity_level=3; mos=ort.InferenceSession(os.path.dirname(speechmos.__file__)+'/dnsmos_models/sig_bak_ovr.onnx',o,providers=['CPUExecutionProvider']); P=plan(); out={}
    from num2words import num2words
    def clean(t):
        t=t.lower().replace('’',"'").replace(',000','000').replace('é','e').replace('-',' ').replace('614','six one four').replace('mr.','mr').replace('mister','mr').replace('gray','grey').replace('onto','on to').replace('okay','ok').replace('alright','all right'); t=re.sub(r'\b(1[89]\d\d)\b',lambda m: num2words(int(m[0]),to='year').replace('-',' '),t); t=re.sub(r'(\d+)(st|nd|rd|th)\b',lambda m: num2words(int(m[1]),to='ordinal').replace('-',' '),t); t=re.sub(r'\d+',lambda m: num2words(int(m[0])).replace('-',' ').replace(',',''),t); return [re.sub("'",'',x) for x in re.findall(r"[a-z']+",t)]
    names={'beat','ruedi','grauholz','steiner','jakob','aylin','mira','tomas','zaugg','kobel','jonas','rieder','viktor','sepp','nelly','klara','anna','m','a','r','j','s','o','f'}
    def far(a,b):
        d=list(range(len(b)+1))
        for i,x in enumerate(a,1):
            p=d[:]; d[0]=i
            for j,y in enumerate(b,1): d[j]=min(p[j]+(x not in names),d[j-1]+1,p[j-1]+(x!=y and x not in names))
        return d[-1]
    f=WORK+f'/check_{os.environ.get("PART","0/1").replace("/","_")}.json'; old=json.load(open(f)) if os.path.exists(f) else {}
    for i in wanted(P,words):
        a,r=sf.read(f'{OUT}/{sound_name(i)}.wav',dtype='float32'); stamp=f'{len(a)}/{float(np.abs(a).sum()):.3f}'
        if i in old and old[i]['stamp']==stamp: out[i]=old[i]; continue
        b=resample_poly(a,2,3).astype('f4'); seg,_=ear.transcribe(np.concatenate([np.zeros(4000,'f4'),b,np.zeros(6000,'f4')]),language='en',beam_size=5,condition_on_previous_text=False); heard=' '.join(s.text.strip() for s in seg); want=' '.join(p[0] for p in P[i]['pieces']); x,y=clean(want),clean(heard); n=int(9.01*16000); c=np.clip(b,-1,1)
        while len(c)<n: c=np.append(c,c)
        s,q,v=np.mean([mos.run(None,{'input_1':c[k*16000:k*16000+n][None]})[0][0] for k in range(int(len(c)/16000-9.01)+1)],0); out[i]=dict(stamp=stamp,wrong=far(x,y),words=len(x),heard=heard,want=want,speech=float(np.poly1d([-.08397278,1.22083953,.0052439])(s)),quiet=float(np.poly1d([-.13166888,1.60915514,-.39604546])(q)),all=float(np.poly1d([-.06766283,1.11546468,.04602535])(v)))
        e=out[i]; print(f'{i:22s} {P[i]["who"]:9s} wrong {e["wrong"]:2d} of {e["words"]:2d}  speech {e["speech"]:.2f} all {e["all"]:.2f}'+(f'\n      want  {want}\n      heard {heard}' if e['wrong'] else ''),flush=True); json.dump(out,open(f,'w'))
    json.dump(out,open(f,'w')); W=sum(e['words'] for e in out.values()); print(f'{len(out)} lines, {W} words, {sum(e["wrong"] for e in out.values())} heard differently; clean speech {np.mean([e["speech"] for e in out.values()]):.2f} of 5')
if __name__=='__main__':
    os.makedirs(WORK,exist_ok=True); c,a=(sys.argv[1] if len(sys.argv)>1 else ''),sys.argv[2:]
    if c=='model': cut_model()
    elif c=='say': say(a)
    elif c=='table': table()
    elif c=='check': check(a or ['all'])
    elif c=='list':
        P=plan()
        for i in wanted(P,a or ['all']): print(i,P[i]['who'],P[i]['filter'],P[i]['pieces'])
        print(len(P),'recordings')
    else: print(__doc__)
