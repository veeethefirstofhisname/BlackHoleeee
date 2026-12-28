"""joins what the builders of the story models handed over (b3d/game/place/st_*.things and st_*.places):
  python3 things.py            writes data/things.txt and puts the finished places into story/places.txt
  python3 things.py look       only says what it would do and what is wrong
  python3 things.py to FOLDER  writes both files there, for a test while the builders are still at work (GL_WORLD=FOLDER for the test player)
A line of a .places file is either whole (name kind where reach text | hint) or short (name where reach): then kind and text stay as they are.
A place whose model is there loses its marks new and planned. Hands of clocks (models *_clock_hour, *_clock_minute) get the word clock, so that they show the time of the game."""
import glob,os,re,sys
R='/home/user/BlackHoleeee/glacier-line/game/'; B='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/'
look=len(sys.argv)>1 and sys.argv[1]=='look'; bad=[]; say=bad.append
sounds={os.path.basename(f).rsplit('.',1)[0] for f in glob.glob(R+'sounds/*.wav')+glob.glob(R+'sounds/*.ogg')}|set(re.findall(r'"name":\s*"([^"]+)"',open(R+'sounds/sounds.json').read()))
rides=set(re.findall(r'"((?:loco|coach_|mail_1974|\w+_car|post_bus|\w+_boat|boat_\d)\w*)"',open(R+'core/gl_rides.h').read()))|{'loco','coach_1','coach_2','coach_3','coach_4','mail_1974'}
story=open(R+'story/story.txt').read()+''.join(open(f).read() for f in glob.glob(R+'story/*.talk')); letters=open(R+'story/letters.txt').read(); names=set(re.findall(r'\b(?:use|look|match) (\w+)',story))|{'rope_ring_1','rope_ring_2'}; cues={'open '+w for w in re.findall(r'\bopen (\w+)',story)}|{'light '+w for w in re.findall(r'\blight (\w+)',story)}|{'water rise','water slow','other_light','other_light on','phone','concrete','band stops','beat mast_telephone','open bridge_signal'}
MOVE={'tunnel_plan':'-222.25,2397.76,28.27'}      # a place on a wall has to lie a hand's breadth in front of it, or nobody can see it
KEEP={'rock_gate':'30'}                                                       # these places keep their reach: the train driver has to see the painted gate in time to stop
MORE={'boat_motor_cord':['  pull 0 .27 .08 .9','  when used motor_cord']}        # what is added to a thing here
OTHER={'used boathouse_phone':'talk c4_phone'}                               # a handset hangs on its fork again when the talk is over
ROOMS={'ruedi_room','demir_kitchen','hotel_hall'}                              # rooms that the builders named for themselves
have=lambda m: os.path.exists(B+'pkg/'+m+'.glm') or os.path.exists(R+'models/'+m+'.glm')
def word(w,where):
    if w.startswith('used '):
        if w[5:] not in names: say('%s: nothing in the story uses %s'%(where,w[5:]))
    elif w.startswith('talk '):
        if '== '+w[5:]+'\n' not in story: say('%s: there is no conversation %s'%(where,w[5:]))
    elif w.startswith('gift '):
        if not re.search(r'(?m)^gift\s+%s\s*$'%re.escape(w[5:]),letters): say('%s: no letter gives %s'%(where,w[5:]))
    elif w not in cues: say('%s: the story never says "%s"'%(where,w))
out=[]; n=dict(thing=0,lamp=0,loop=0); seen=set()
for f in sorted(glob.glob(B+'place/st_*.things')):
    t=open(f).read().strip()
    if not t: continue
    who=os.path.basename(f)[:-7]; out.append('# --- '+who[3:])
    for block in re.split(r'\n\s*\n',t):
        L=[q.rstrip() for q in block.split('\n') if q.strip() and not q.strip().startswith('#')]
        if not L: continue
        kind,name=(L[0].split()+['',''])[:2]; where='%s %s'%(who,name); n[kind]=n.get(kind,0)+1
        if (kind,name) in seen: say('%s: this name is there twice'%where)
        seen.add((kind,name)); model=''
        for i,q in enumerate(L): L[i]=re.sub(r'^(\s+(?:when|gone|shown) )(.+)$',lambda m:m[1]+OTHER.get(m[2],m[2]),q)
        for q in L[1:]:
            w=q.split(); k,rest=w[0],' '.join(w[1:])
            if k=='model':
                model=rest
                if not have(rest): say('%s: no model %s'%(where,rest))
            elif k=='on' and rest!='world' and rest not in rides: say('%s: what is the vehicle %s'%(where,rest))
            elif k in('when','gone','shown'): word(rest,where)
            elif k=='sound' and rest not in sounds: say('%s: no sound %s'%(where,rest))
            elif k=='play' and w[1] not in sounds: say('%s: no sound %s'%(where,w[1]))
        for a in('hour','minute'):
            if model.endswith(('_clock_'+a,'_clock_'+a[0])) and not any(q.split()[0]=='clock' for q in L): L.append('  clock '+a+(' 4' if who=='st_station' else ''))        # letter l15: the clock of the station runs four minutes fast
        out+=L+MORE.get(name,[])+['']
head='# the things of the story that move, come and go, their lamps and sounds (format: core/gl_things.h). Put together by tool/things.py from what the builders of the models wrote\n'
# ---- places
P=open(R+'story/places.txt').read().split('\n'); at={}
for i,l in enumerate(P):
    if l.strip() and not l.strip().startswith('#'): at[l.split()[0]]=i
def cut(l):
    m=re.match(r'^(\S+)\s+(\S+)\s+(\S+)\s+(\S+)(?:\s+(.*))?$',l.strip())
    if not m: return None
    q=re.split(r'\s{2,}',re.sub(r'\s+\|\s*',' | ',m.group(5) or '')); marks=[a for a in q[1:]]; return list(m.group(1,2,3,4))+[q[0],marks]
number=re.compile(r'^-?\d+(\.\d+)?$'); changed=[]
for f in sorted(glob.glob(B+'place/st_*.places')):
    for l in open(f).read().split('\n'):
        if not l.strip() or l.strip().startswith('#'): continue
        w=l.split(); name=w[0]
        if name in ROOMS: continue
        if name not in at: say('%s: %s is no place of the story'%(os.path.basename(f),name)); continue
        old=cut(P[at[name]]); whole=len(w)>3 and w[1] in('thing','spot','person','vehicle','item')
        new=cut(l) if whole else [name,old[1],w[1],w[2] if len(w)>2 and number.match(w[2]) else old[3],old[4],[]]
        if new is None: say('%s: cannot read %s'%(os.path.basename(f),l)); continue
        if whole and not new[4]: new[4]=old[4]
        if name in KEEP: new[3]=KEEP[name]
        if name in MOVE: new[2]=MOVE[name]
        if old[4].startswith('[') and not new[4].startswith('['): new[4]=old[4][:old[4].index(']')+1]+' '+new[4]
        marks=[a for a in old[5] if a=='stop']; line=('%-19s %-8s %-38s %-5s %s'%(new[0],new[1],new[2],new[3],new[4])+(('  '+'  '.join(marks)) if marks else '')).rstrip()
        if line!=P[at[name]].rstrip(): changed.append((P[at[name]].rstrip(),line)); P[at[name]]=line
print('%d things, %d lamps, %d loops; %d places change'%(n['thing'],n['lamp'],n['loop'],len(changed)))
for a,b in changed: print('  was',a[:150]); print('  now',b[:150])
for b in bad: print('  !!',b)
a,b=(R+'data/',R+'story/') if not(len(sys.argv)>2 and sys.argv[1]=='to') else (sys.argv[2]+'/',)*2
if not look: os.makedirs(a,exist_ok=True); open(a+'things.txt','w').write(head+'\n'+'\n'.join(out)+'\n'); open(b+'places.txt','w').write('\n'.join(P))
