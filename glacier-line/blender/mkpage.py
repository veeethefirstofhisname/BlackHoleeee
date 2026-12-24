"""fills the page with the finished pictures. args: out folder [test]"""
import sys,os,json,shutil
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/page/'; O=sys.argv[1]
P=[dict(id='bridge',name='Bridge',note='Out of the tunnel and over the stone viaduct, 60 metres above the stream.',alt='A red locomotive and eight panorama coaches on a curved stone viaduct above a gorge, with a turquoise lake and snow peaks behind',pivot=.16,x=.27,mix=dict(wind=.10,water=.05,fall=.10,roll=.10,joint=.05),mixRun=dict(roll=.46,hum=.26,joint=.17)),
 dict(id='loco',name='Locomotive',note='Engine 614 comes off the bridge and rushes past with its eight coaches.',alt='The red locomotive 614 seen from beside the track, with panorama coaches behind it and the lake on the left',pivot=.47,x=.34,mix=dict(wind=.07,birds=.10,roll=.35,hum=.30,joint=.16),mixRun=dict(roll=.60,hum=.40,joint=.24)),
 dict(id='fly',name='Flight',note='Flying along beside the train, high above the gorge.',alt='Red locomotive 614 with panorama coaches on the viaduct seen from the air, with a turquoise lake and snow peaks behind',pivot=.3,x=.36,mix=dict(wind=.14,water=.03),mixRun=dict(roll=.46,hum=.30,joint=.17)),
 dict(id='window',name='Passengers',note='Travellers at the panorama windows, halfway across the bridge.',alt='Passengers behind the large windows of a red and white panorama coach, with the rest of the train curving away along the viaduct',pivot=.45,x=.45,mix=dict(roll=.32,joint=.16,wind=.06)),
 dict(id='coach',name='Coach',note='Inside a panorama coach on the way over the bridge.',alt='Passengers in a panorama coach with mountains and the lake outside',pivot=.4,mix=dict(roll=.30,hum=.10,joint=.12)),
 dict(id='village',name='Village',note='The post bus drives down between the chalets to the lake.',alt='A Swiss village of wooden chalets with a white church at a turquoise lake below snow peaks, with hikers, cars and a yellow post bus',pivot=.4,x=.5,mix=dict(wind=.05,lap=.10,birds=.35,bells=.5)),
 dict(id='street',name='Street',note='The street down to the lake, with cars and people on foot.',alt='A village street between white houses with green shutters, with cars and people on foot, a lake and snow peaks behind',pivot=.46,x=.5,mix=dict(wind=.04,birds=.30,bells=.35)),
 dict(id='quay',name='Lakeside',note='The post bus comes along the quay.',alt='A road along a turquoise lake with a yellow post bus, people on foot and mountains behind',pivot=.55,x=.4,mix=dict(wind=.05,lap=.16,birds=.22,bells=.25)),
 dict(id='stream',name='Stream',note='Under the arches, where meltwater runs down to the lake.',alt='A red and white train on the tall arches of the viaduct, with a mountain stream between boulders and two hikers below',pivot=.3,mix=dict(water=.22,fall=.22,birds=.12),mixRun=dict(roll=.46,hum=.20,joint=.17))]
I=B+'img/'; L=[]; sz=lambda q:os.path.getsize(B+q)
for p in P:
    i=p['id']; f=I+i+'.jpg'
    if not os.path.exists(f): continue
    p.update(src=f'img/{i}.jpg',size=sz(f'img/{i}.jpg'))
    for k,e in(('depth','-near.jpg'),('flowSrc','-flow.png')):
        if os.path.exists(I+i+e): p[k]=f'img/{i}{e}'; p['size']+=sz(p[k])
    if os.path.exists(I+i+'-4k.jpg'): p.update(sharp=f'img/{i}-4k.jpg',sharpWidth=3840)
    for k,e in(('clip',''),('clipSmall','-small')):
        q=f'clip/{i}{e}.mp4'
        if os.path.exists(B+q) and 'noclips' not in sys.argv: p[k]=q; p[k+'Size']=sz(q)
    if os.path.exists(B+f'clip/{i}.json') and p.get('clip'):
        q=json.load(open(B+f'clip/{i}.json')); w=q.pop('path',None); st=q.pop('start',0); p.update(start=st) if st else 0; p.update(path=w) if w else 0
        if q: p['loud']=q; p['mix'].update(p.get('mixRun',{}))
    p.pop('mixRun',None)
    L.append(p)
FILM=None
if os.path.exists(B+'film/film.mp4') and 'nofilm' not in sys.argv:
    FILM=dict(src='film/film.mp4',size=sz('film/film.mp4'))
    if os.path.exists(B+'film/film-small.mp4'): FILM.update(small='film/film-small.mp4',smallSize=sz('film/film-small.mp4'))
    if os.path.exists(B+'film/film-fine.mp4'): FILM.update(fine=dict(src='film/film-fine.mp4',size=sz('film/film-fine.mp4')))
N_=['no','one','two','three','four','five','six','seven','eight','nine']; n_=N_[len(L)]; mv=[p['name'] for p in L if p.get('clip')]; ALL=len(mv)==len(L)
MOVES=f'In {n_} places the train, the cars, the boats and the people are on the move.' if ALL else 'The train runs over the bridge, and in the other places water, clouds and leaves move.' if mv==['Bridge'] else 'The train, cars, boats and people are on the move in '+N_[len(mv)]+f' of {n_} places.' if mv else 'Water, clouds and leaves move.'
HOW='The train, the cars, the boats and the people move in films that were rendered picture by picture. The depth you see when you move the pointer is added by this page.' if ALL else 'The train on the bridge runs in a film that was rendered picture by picture. In the other places this page moves the water, the clouds and the leaves. It also adds the depth you see when you move the pointer.' if mv==['Bridge'] else 'In '+', '.join(mv[:-1])+(' and ' if len(mv)>1 else '')+mv[-1]+' everything moves in films that were rendered picture by picture. In the other places this page moves the water, the clouds and the leaves. It also adds the depth you see when you move the pointer.' if mv else 'The water, the clouds and the depth you see when you move the pointer are added by this page.'
h=open(B+'index.html').read(); h=h.replace('/*PLACES*/','const PLACES = [\n'+',\n'.join('  '+json.dumps(p,ensure_ascii=False,separators=(', ',': ')).replace('], [','],[') for p in L)+'\n];\nconst FILM = '+json.dumps(FILM)+';').replace('<!--ABOUT-->',open(B+'about.html').read().strip().replace('\n','\n    ')).replace('1 to 6',f'1 to {len(L)}').replace('<!--MOVES-->',MOVES).replace('<!--HOW-->',HOW).replace('<!--ANDFILM-->',', and play a film with sound' if FILM else '').replace('<!--FILM-->',' '+open(B+'film/what.txt').read().strip() if FILM else ''); assert '<!--' not in h,h[h.index('<!--'):][:80]
os.makedirs(O+'/img',exist_ok=True); open(O+'/index.html','w').write(h)
for d in L+([FILM,FILM.get('fine',{})] if FILM else []):
    for k in('src','sharp','depth','flowSrc','clip','clipSmall','small'):
        if d.get(k): os.makedirs(os.path.dirname(f'{O}/{d[k]}'),exist_ok=True); shutil.copy(B+d[k],f'{O}/{d[k]}')
print('places',[(p['id'],'moving' if p.get('clip') else 'still') for p in L],'film',bool(FILM),'total',sum(os.path.getsize(os.path.join(d,f)) for d,_,fs in os.walk(O) for f in fs)//1024,'KB')
