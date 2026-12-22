"""fills the page with the finished pictures. args: out folder [test]"""
import sys,os,json,shutil
B=__import__('os').path.dirname(__import__('os').path.dirname(__import__('os').path.abspath(__file__)))+'/page/'; O=sys.argv[1]
P=[dict(id='bridge',name='Bridge',note='Out of the tunnel and over the stone viaduct, 60 metres above the stream.',alt='A red locomotive and eight panorama coaches on a curved stone viaduct above a gorge, with a turquoise lake and snow peaks behind',pivot=.16,x=.27,mix=dict(wind=.10,water=.05,fall=.10,roll=.10,joint=.05)),
 dict(id='loco',name='Locomotive',note='Engine 614 comes off the bridge. Zoom in on the corner window to find the driver.',alt='The red locomotive 614 seen from beside the track, with panorama coaches behind it and the lake on the left',pivot=.47,x=.34,mix=dict(wind=.05,roll=.35,hum=.30,joint=.16)),
 dict(id='window',name='Passengers',note='Travellers at the panorama windows, halfway across the bridge.',alt='Passengers behind the large windows of a red and white panorama coach, with the rest of the train curving away along the viaduct',pivot=.45,x=.45,mix=dict(roll=.32,joint=.16,wind=.06)),
 dict(id='coach',name='Coach',note='Inside a panorama coach on the way over the bridge.',alt='Passengers in a panorama coach with mountains and the lake outside',pivot=.4,mix=dict(roll=.30,hum=.10,joint=.12)),
 dict(id='village',name='Village',note='Chalets, the church and the landing stage by the lake.',alt='A Swiss village of wooden chalets with a white church at a turquoise lake below snow peaks',pivot=.32,x=.5,mix=dict(wind=.05,lap=.10,birds=.35,bells=.5)),
 dict(id='stream',name='Stream',note='Under the arches, where meltwater runs down to the lake.',alt='A mountain stream running between boulders under the tall arches of the viaduct',pivot=.3,mix=dict(water=.22,fall=.22,birds=.12))]
I=B+'img/'; L=[]
for p in P:
    i=p['id']; f=I+i+'.jpg'
    if not os.path.exists(f): continue
    p.update(src=f'img/{i}.jpg',depth=f'img/{i}-near.jpg',flowSrc=f'img/{i}-flow.png',size=sum(os.path.getsize(I+i+s) for s in('.jpg','-near.jpg','-flow.png')))
    if os.path.exists(I+i+'-4k.jpg'): p.update(sharp=f'img/{i}-4k.jpg',sharpWidth=3840)
    L.append(p)
if os.path.exists(B+'film/crossing.mp4') and 'nofilm' not in sys.argv: L[0].update(film='film/crossing.mp4',filmSize=os.path.getsize(B+'film/crossing.mp4'))
h=open(B+'index.html').read(); h=h.replace('/*PLACES*/','const PLACES = [\n'+',\n'.join('  '+json.dumps(p,ensure_ascii=False) for p in L)+'\n];').replace('<!--ABOUT-->',open(B+'about.html').read().strip().replace('\n','\n    ')).replace('<!--FILM-->',' The film of the crossing was rendered frame by frame.' if L[0].get('film') else '')
h=h.replace('1 to 6',f'1 to {len(L)}'); n_={3:'three',4:'four',5:'five',6:'six'}[len(L)]; h=h.replace('five places',n_+' places')
if not any(p.get('film') for p in L): h=h.replace(' and play a film of the train crossing','').replace('stonework, watch','stonework and watch')
os.makedirs(O+'/img',exist_ok=True); open(O+'/index.html','w').write(h)
for p in L:
    for k in('src','sharp','depth','flowSrc','film'):
        if p.get(k): os.makedirs(os.path.dirname(f'{O}/{p[k]}'),exist_ok=True); shutil.copy(B+p[k],f'{O}/{p[k]}')
print('places',[p['id'] for p in L],'total',sum(os.path.getsize(os.path.join(d,f)) for d,_,fs in os.walk(O) for f in fs)//1024,'KB')
