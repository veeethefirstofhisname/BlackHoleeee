"""the pictures for what people hold: four pages of the newspaper "Valley Post", cover and pages of a paperback, the lit screen of a telephone, and the football in black and white (from a scan of a brown one).
Run outside of Blender by st_hand.py when a picture is missing. Everything is written and drawn for this game; the photographs are our own pictures of the valley"""
import os,sys,math,glob,shutil,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; TX=B+'assets/tx/st_hand_'; IMG=os.path.abspath(os.path.dirname(os.path.abspath(__file__))+'/../../img')+'/'; FD='/usr/share/fonts/truetype/liberation/Liberation'
F=lambda k,s:ImageFont.truetype(FD+dict(r='Serif-Regular',b='Serif-Bold',i='Serif-Italic',s='Sans-Regular',S='Sans-Bold',n='SansNarrow-Bold')[k]+'.ttf',int(round(s)))
W,H=1414,2048; MM=H/420.                                                             # one page of the newspaper: 290 x 420 mm
INK=(38,36,36); PAPER=(214,208,193)
FRONT=("The 19.40 will be the last. When train 614 has crossed the great bridge this evening, the old line through the mountain is history. At sunset the gates of the upper tunnel are shut, and before the night is over the first concrete will run. "
"\nHalf the village wants to be at the station this morning. The bakery opens an hour earlier, the brass band plays at eight, and the school begins at ten. Whoever has no ticket may wave from the platform. "
"\nFor ninety years the line has carried milk, mail, hay and visitors. Three generations have gone to school on it, and more than one couple has met in the second coach. From tomorrow the post bus drives in its place, eleven times a day, by the lake road. "
"\nThe reason is the tunnel. The lining is old, water comes through, and nobody wants to pay for a new one. A firm from the valley will close it. The work was given out in spring; the council agreed with five votes to two. "
"\nBeat Gerber, who has driven the engine for twenty four years, does not want to make a speech. \"She will run as she always runs,\" he says. \"On time, if they let us.\" "
"\nVisitors are asked not to walk on the rails, not on the bridge either. The view from the lookout above the stream is better anyway, and one lives longer.")
WINTER=("Older people still speak about it when the first snow falls. In the winter of 1974 the night train went into the mountain with three carriages and came out with two. The mail carriage was never found, nor the money that was in it, nor the young clerk who watched over it. "
"\nThe search took three weeks. Soldiers and railwaymen went through the tunnel with lamps and found nothing. The driver was dismissed. He always said that he had seen a light in the mountain. "
"\nWhat happened that night will probably never be known now. After today nobody will look any more.")
STORM=("A quiet morning with thin mist on the lake. Clouds from the west before noon. In the afternoon wind and thunder over the water, with waves that small boats should not go out in. Clear again towards evening, with a fine sunset.")
SMALL=("FOUND at the landing stage: one brown glove, left. The other one is still wanted. Ask at the kiosk.|FOR SALE: hay, first cut, dry. Also a rowing boat that needs paint and patience. Farm above the village.|LOST on the shore path: spectacles in a green case. A reward and a coffee.|WANTED: strong hands for the potato harvest, two weeks, food and bed.|TO GIVE AWAY: four kittens, grey, very awake.|PIANO lessons for beginners of every age. School house, Tuesday.|HONEY of this summer, dark and light, at the garden gate. Please bring back the jars.|MEN'S CHOIR looks for two basses. Whoever can hold a note may come on Thursday.")
CHEESE=("The cows are up on the high meadows since the second week of June, and the first wheels lie in the cellar. It will be a good year, says the dairy: enough rain in May, and since then warm nights. A hundred and eighty wheels should come down in September. "
"\nThe path to the alp is open again. The two bridges that the melting snow had taken away were rebuilt by the volunteers in four evenings. They ask everybody to close the gates.")
LAKE=("The lake has reached seventeen degrees at the bathing place, one more than last week. The perch bite in the early morning off the old jetty, the whitefish stand deep. Three boats have come back with full boxes. "
"\nThe boathouse on the other shore is locked and not safe. The roof has suffered in the spring storms. Please keep off with children.")
BAND=("Forty years with the same tuba: the band thanked its oldest member with a new mouthpiece. The next rehearsal is on Wednesday, the summer concert on the last Sunday of the month on the meadow by the lake. If it rains, in the church. "
"\nOn Saturday the boys of the lower village play against those from the upper village. The upper village has lost four times in a row and says that this proves nothing.")
LETTER=("To the editor. I have read that eleven buses a day are better than nine trains. Perhaps. But nobody has ever stood at a window with a cup of tea to see the bus go over the bridge. I am seventy eight and I shall miss the light of the evening train on the snow. That is all I wanted to say. "
"\nTo the editor. The new benches on the quay are very good. Could one of them be turned to the lake?")
TRACK=("The first train came up in a summer of rain. The mayor stood under an umbrella and the school sang so loud that the engine driver took off his cap. The great bridge had taken three years. Every stone of it was cut within sight of the place where it lies now. "
"\nIn the first winters men with shovels walked before the train. Later came the snow plough, and with it the first skiers, who were thought to be mad. In the hot summer of the great drought the train brought water for the cattle. "
"\nThe signal box still has its old levers. The station clock goes two minutes fast, so that nobody comes too late, and everybody knows it and therefore comes two minutes later. "
"\nWhat becomes of the station is not decided. There are three proposals: a museum, a kindergarten, or nothing at all.")
MORE=("The council meets on Monday about the footpath to the lookout. The railing has to be painted, and nobody agrees on the colour. "
"\nThe summer school for swimming begins next week at the bathing place. Bring a towel and somebody who can carry you home. "
"\nAt the farm above the village a calf was born with a white heart on its forehead. It is well, and so is the farmer. "
"\nThe library has new books for the holidays, among them two about the sea. "
"\nWhoever has old photographs of the railway is asked to bring them to the café by the lake. They will be copied and given back.")
BATH=("The bathing place is open from nine until the bell rings at seven. Children under ten only with somebody who can swim. The raft has been repaired and carries eight, not twelve, as was tried on Sunday.")
RECIPE=("Take half a kilo of old bread, half a litre of milk, three eggs, a piece of mountain cheese as large as two fists and one onion. Soak, stir, wait an hour. Bake it in butter until the edge is brown. Eat it at once and with company.")
def noise(w,h,s,seed): g=np.random.default_rng(seed); return np.asarray(Image.fromarray((g.random((max(2,h//s),max(2,w//s)))*255).astype(np.uint8)).resize((w,h),Image.BICUBIC),float)/255-.5
ADS='BREAD AND NUT CAKE|warm from the oven at half past five, on Sundays too||HAY RAKES, ROPE, BELLS|everything a farm needs, by the church||CLOCKS REPAIRED|the old ones gladly, the new ones too||BOATS FOR HIRE|by the hour, with oars or with motor, at the quay||GOOD SHOES|for people who still walk||COFFEE BY THE LAKE|and plum tart as long as there is any'.split('||')
WIPE=((168,402,246,424,32),(76,426,107,464,0),(209,322,233,352,8))
class Page:
    n=0
    def __init__(s): s.k=2; s.im=Image.new('L',(W,H),255); s.d=ImageDraw.Draw(s.im); s.ph=[]; s.ad=Page.n*3; Page.n+=1
    def flow(s,txt,x,y,w,h,size=15.5,lead=1.16,kind='r'):
        """fills a column with set text; gives what is left"""
        f=F(kind,size); y0=y; sp=f.getlength(' '); pars=txt.split('\n') if isinstance(txt,str) else txt; pars=list(pars)
        while pars:
            ws=pars[0].split(); first=True
            while ws:
                if y+size>y0+h: pars[0]=' '.join(ws); return pars
                ind=size*1.1 if first else 0; L=[]; l=ind
                while ws and l+f.getlength(ws[0])<=w: L.append(ws.pop(0)); l+=f.getlength(L[-1])+sp
                if not L: L=[ws.pop(0)]
                gap=sp if not ws or len(L)<2 else (w-ind-sum(f.getlength(q) for q in L))/(len(L)-1); q=x+ind
                for t in L: s.d.text((q,y),t,font=f,fill=30); q+=f.getlength(t)+gap
                y+=size*lead; first=False
            pars.pop(0)
        return []
    def cols(s,txt,x,y,w,h,n,gap=16,size=16.,most=21.5):
        """columns: the type grows until they are full; what is still empty then is filled with the text once more"""
        cw=(w-gap*(n-1))/n; k=dict(size=size)
        def fits(t,z,d=Image.new('L',(4,4))):
            a=s.im,s.d; s.im=d; s.d=ImageDraw.Draw(d); q=t.split('\n')
            for i in range(n): q=s.flow(q,0,0,cw,h,size=z)
            s.im,s.d=a; return not q
        while fits(txt,k['size']) and k['size']<most: k['size']+=.5
        full=h; free=0
        if fits(txt,k['size']):                                                      # still room: the columns end evenly, and an advertisement stands below
            while h>60 and fits(txt,k['size']): h-=8
            h+=8; free=full-h
        rest=txt.split('\n')
        for i in range(n):
            if i: s.d.line([(x+i*(cw+gap)-gap/2,y),(x+i*(cw+gap)-gap/2,y+h)],fill=150,width=1)
            rest=s.flow(rest,x+i*(cw+gap),y,cw,h,**k)
        if free>46: s.advert(x,y+h+14,w,free-14)
        return rest
    def advert(s,x,y,w,h):
        """an advertisement of the village in a frame, as large as the place that is left"""
        t=ADS[s.ad%len(ADS)]; s.ad+=1; s.d.rectangle([x,y,x+w,y+h],outline=50,width=3); s.d.rectangle([x+6,y+6,x+w-6,y+h-6],outline=90,width=1); a,b=t.split('|'); q=min(h*.36,w*.12); f=F('b',q)
        while f.getlength(a)>w-36: q-=1; f=F('b',q)
        g=q*.5; e=F('i',g)
        while e.getlength(b)>w-36: g-=.5; e=F('i',g)
        y0=y+(h-q*1.15-g*1.1)/2; s.d.text((x+(w-f.getlength(a))/2,y0),a,font=f,fill=25); s.d.text((x+(w-e.getlength(b))/2,y0+q*1.18),b,font=e,fill=45)
    def head(s,t,x,y,w,size,kind='b',align='l'):
        f=F(kind,size)
        while f.getlength(t)>w: size-=.5; f=F(kind,size)
        s.d.text((x if align=='l' else x+(w-f.getlength(t))/2,y),t,font=f,fill=18); return y+size*1.12
    def rule(s,x,y,w,t=2): s.d.line([(x,y),(x+w,y)],fill=60,width=t)
    def photo(s,name,box,x,y,w,h,wipe=()):
        """wipe: writing in the picture that has no business in the game (signs of a real railway): painted over with the colour above and below it"""
        im=Image.open(IMG+name); a,b=im.size; im=im.crop((int(a*box[0]),int(b*box[1]),int(a*box[2]),int(b*box[3]))).convert('RGB'); q=w/h; a,b=im.size; im=im.crop((0,0,int(b*q),b)) if a/b>q else im.crop((0,0,a,int(a/q))); im=im.resize((int(w),int(h)),Image.LANCZOS); a=np.asarray(im,float).copy()
        for x0,y0,x1,y1,sl in wipe:                                                  # sl: how far the writing climbs from left to right
            for i in range(x0,x1): o=int(round(-sl*(i-x0)/(x1-x0))); t=np.linspace(0,1,y1-y0)[:,None]; a[y0+o:y1+o,i]=a[y0+o-3:y0+o,i].mean(0)*(1-t)+a[y1+o:y1+o+3,i].mean(0)*t
        s.ph.append((Image.fromarray(a.astype(np.uint8)),int(x),int(y)))
    def save(s,name,seed):
        ink=np.asarray(s.im.filter(ImageFilter.GaussianBlur(.45)),float)/255; n=noise(W,H,3,seed)*.10+noise(W,H,40,seed+1)*.05+noise(W,H,400,seed+2)*.05; c=np.array(PAPER)/255.*(1+n[...,None]*.5)*np.array([1,1-.02,1-.06]); show=np.roll(ink[:,::-1],3,0); c*=(.955+.045*np.asarray(Image.fromarray((show*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2)),float)/255)[...,None]       # the other side shines through
        k=np.clip((1-ink)*(.90+noise(W,H,2,seed+3)*.35),0,1)[...,None]; c=c*(1-k)+np.array(INK)/255*k
        for im,x,y in s.ph:
            a=np.asarray(im,float)/255; g=a.mean(-1,keepdims=True); a=np.clip((g+(a-g)*.72)*.93+.02,0,1); hh,ww=a.shape[:2]; yy,xx=np.mgrid[0:hh,0:ww]; dot=(np.sin((xx+yy)*1.55)*np.sin((xx-yy)*1.55))[...,None]*.045; c[y:y+hh,x:x+ww]=np.clip(a+dot,.05,1)*c[y:y+hh,x:x+ww]*1.02
        Image.fromarray((np.clip(c,0,1)*255).astype(np.uint8)).save(TX+name+'.png')
def newspaper():
    m=64; w=W-2*m
    p=Page(); y=52; p.d.text((m,y),'No. 212',font=F('i',20),fill=40); t='Morning edition'; p.d.text((W-m-F('i',20).getlength(t),y),t,font=F('i',20),fill=40); y=p.head('Valley Post',m,58,w,176,'b','c'); p.rule(m,y+22,w,4); p.rule(m,y+29,w,1); t='News from the lake, the village and the mountains'; p.d.text((m+(w-F('i',22).getlength(t))/2,y+36),t,font=F('i',22),fill=40); p.rule(m,y+68,w,1); y+=86
    y=p.head('LAST TRAIN TODAY',m,y,w,150,'b','c')+14; y=p.head('Old line closes at sunset. Tunnel will be sealed for ever',m,y,w,46,'i','c')+16; p.photo('bridge-4k.jpg',(.10,.08,.92,.92),m,y,w,590,WIPE); y+=598; p.d.text((m,y),'Train 614 on the great bridge. This evening it crosses it for the last time.',font=F('i',19),fill=40); y+=36; p.rule(m,y,w,1); y+=14
    c3=(w-2*18)/3; h=H-y-54; p.cols(FRONT,m,y,2*c3+18,h-330,2,18,size=17.5,most=20.5); p.photo('stream-4k.jpg',(.03,.30,.97,.97),m,y+h-312,2*c3+18,280); p.d.text((m,y+h-28),'The stream below the bridge. From here one sees the train best.',font=F('i',18),fill=40); x=m+2*(c3+18); p.d.line([(x-9,y),(x-9,y+h)],fill=60,width=2); a=p.head('The night of 1974',x,y,c3,37)+8; p.cols(WINTER,x,a,c3,470,1,size=16.5,most=21); a+=486; p.rule(x,a,c3,1); a=p.head('Today',x,a+10,c3,37)+8; p.cols('8.00 The band plays at the station.\n10.00 School begins.\n12.00 The bells ring for the line.\n15.00 Coffee and cake for all who worked on it, in the hall.\n19.40 The last train.\n21.00 The tunnel is shut.',x,a,c3,H-54-a,1,size=17,most=23); p.save('front',1)
    p=Page(); y=p.head('LAKE AND WEATHER',m,52,w,30,'S')+4; p.rule(m,y,w,3); y+=16; p.photo('quay-4k.jpg',(.05,.05,.95,.95),m,y,w*.60,430); x=m+w*.60+24; a=p.head('Storm in the afternoon',x,y,w*.4-24,40)+8; p.cols(STORM,x,a,w*.4-24,215,1,size=19,most=26); 
    for i,(t,q,r) in enumerate((('Morning','mist','11'),('Noon','clouds','19'),('Afternoon','thunder','16'),('Evening','clear','14'))): yy=y+290+i*35; p.d.text((x,yy),t,font=F('s',21),fill=40); p.d.text((x+150,yy),q,font=F('s',21),fill=40); p.d.text((x+w*.4-80,yy),r+' C',font=F('S',21),fill=30)
    y+=452; p.rule(m,y,w,1); y+=14; a=p.head('The perch bite before seven',m,y,w*.62,44)+8; p.cols(LAKE+'\n'+BATH,m,a,w*.62,430,2,size=17); x=m+w*.62+22; q=p.head('Small notices',x,y,w*.38-22,36)+6; [None]
    for t in SMALL.split('|'):
        k=p.flow(t,x,q,w*.38-22,200,size=16); f=F('r',16); n=0; l=16*1.1
        for g in t.split():
            if l+f.getlength(g)>w*.38-22: n+=1; l=0
            l+=f.getlength(g)+f.getlength(' ')
        q+=(n+1)*16*1.16+7; p.rule(x,q,w*.38-22,1); q+=7
    y=a+452; p.rule(m,y,w*.62,1); y+=12; g=34; n=13; a=p.head('Crossword',m,y,300,34)+8; rng=np.random.default_rng(5); 
    for i in range(n):
        for j in range(n):
            o=(m+j*g,a+i*g); bl=(i*7+j*3+i*j)%5==0 and (i+j)%2==1; p.d.rectangle([o,(o[0]+g,o[1]+g)],outline=60,fill=40 if bl else None,width=1)
            if not bl and rng.random()<.2: p.d.text((o[0]+3,o[1]+1),str(1+(i*n+j)//6),font=F('s',10),fill=60)
    x=m+n*g+20; p.flow('Across: 1 Goes over water and stands in it. 4 Red and always on time. 6 Falls all day and is never hurt. 9 What a farmer closes behind him. 11 Yellow, comes eleven times a day. 14 Has a tongue but never talks.\nDown: 2 Holds a boat. 3 Grandmother of the ice. 5 White in June and in December. 7 A room inside a mountain. 8 Rings at six. 10 Is found on Sundays only.',x,a+4,m+w*.62-x,500,size=17); p.photo('village-4k.jpg',(.05,.05,.95,.95),m+w*.62+22,q+12,w*.38-22,max(60,a+n*g-q-12)); y=a+n*g+16; q=0
    p.rule(m,max(y,q)+4,w,2); y=max(y,q)+20; a=p.head('What the band says, and the football',m,y,w,38)+8; p.cols(BAND+'\n'+RECIPE,m,a,w,H-54-a,4,size=16); p.save('back',11)
    for name,head,one,ph,box,two,h2,seed in (('inside_l','Ninety years on two rails',FRONT,'street-4k.jpg',(.05,.05,.95,.95),LETTER+'\n'+WINTER,'Letters',21),('inside_r','A good summer on the alp',CHEESE+'\n'+LAKE,'village-4k.jpg',(.1,.1,.95,.95),RECIPE+'\n'+BAND,'Bread soup of the week',31)):
        p=Page(); y=p.head('IN THE VALLEY' if seed==21 else 'VILLAGE AND ALP',m,52,w,28,'S')+4; p.rule(m,y,w,3); y=p.head(head,m,y+14,w,78)+12; a=y; p.photo(ph,box,m,y,w*.66,500); x=m+w*.66+20; p.cols(one,x,y,w*.34-20,H*.44-20,1,size=17,most=20.5); y+=514; p.cols(TRACK if seed==21 else LAKE,m,y,w*.66,a+H*.44-y,2,size=17); y=a+H*.44+10; p.rule(m,y,w,2); y=p.head(h2,m,y+12,w,46)+10; p.cols(two+'\n'+(MORE if seed==21 else STORM+'\n'+SMALL.replace('|','\n')),m,y,w,H-54-y,4,size=16); p.save(name,seed)
def book():
    w,h=1024,1600; g=np.random.default_rng(3); im=Image.open(IMG+'village-4k.jpg').convert('RGB'); a,b=im.size; im=im.crop((int(a*.30),0,int(a*.30)+int(b*w/h),b)).resize((w,h),Image.LANCZOS).filter(ImageFilter.ModeFilter(9)); q=np.asarray(im.filter(ImageFilter.GaussianBlur(2)),float)/255; l=q.mean(-1,keepdims=True); q=np.clip(l*np.array([.42,.62,.80])*1.15+.05,0,1); q=np.round(q*7)/7; im=Image.fromarray((q*255).astype(np.uint8)); d=ImageDraw.Draw(im); d.rectangle([0,90,w,470],fill=(228,216,190))      # a print in few colours
    for t,y,s in(('A Lamp at',120,128),('Elm Pass',262,150)): f=F('b',s); d.text(((w-f.getlength(t))/2,y),t,font=f,fill=(32,48,66))
    f=F('s',46); t='R. HALDEN'; d.text(((w-f.getlength(t))/2,1490),t,font=f,fill=(238,230,212)); im.save(TX+'cover.png')
    bk=Image.new('RGB',(w,h),(228,216,190)); d=ImageDraw.Draw(bk); f=F('r',34); y=300
    for l in('The road over the pass has been','closed since the first snow. But','every night somebody lights the','lamp in the empty inn.','','A novel'): d.text((150,y),l,font=f,fill=(50,60,72)); y+=52
    bk.save(TX+'cover_back.png')
    for n in(0,1):                                                                   # two pages with set lines that only look like text: words as bars with rises, no letters
        k=2; im=Image.new('L',(w,h),255); d=ImageDraw.Draw(im); y=170; X0,X1=(130,900) if n==0 else (124,894)
        while y<1440:
            x=X0+(46 if g.random()<.16 else 0); end=X1 if g.random()>.13 else X0+g.uniform(.3,.8)*(X1-X0)
            while x<end:
                L=g.integers(2,10)
                for c in range(L):
                    if x>end: break
                    r=g.random(); up=13 if r<.25 else 0; dn=7 if r>.90 else 0; cw=g.uniform(8,12); d.line([(x+2,y-up),(x+2,y+15+dn)],fill=70,width=2); 
                    if r<.7: d.arc([x+1,y,x+cw-1,y+15],0,360 if r>.3 else 200,fill=80,width=2)
                    x+=cw
                x+=11
            y+=37
        f=F('r',26); d.text(((w-30)/2,1500),str(148+n),font=f,fill=70); a=np.asarray(im.filter(ImageFilter.GaussianBlur(.7)),float)/255; c=np.array([.80,.755,.655])*(1+noise(w,h,3,50+n)[...,None]*.05+noise(w,h,300,60+n)[...,None]*.05); u=np.linspace(0,1,w); e=np.minimum(u,1-u)*w; c*=(1-.10*np.exp(-np.minimum(np.linspace(0,h,h),np.linspace(h,0,h))/40))[:,None,None]*(1-.08*np.exp(-e/35))[None,:,None]; c=c*a[...,None]+np.array([.13,.12,.11])*(1-a[...,None]); Image.fromarray((np.clip(c,0,1)*255).astype(np.uint8)).save(TX+'page_%d.png'%n)
def screen():
    """what the camera of a telephone shows: the lake, with a round button and nothing written"""
    w,h=1480,684; im=Image.open(IMG+'quay-4k.jpg').convert('RGB'); a,b=im.size; q=im.crop((int(a*.08),int(b*.10),int(a*.92),int(b*.10)+int(a*.84*.75*h/w*1.33))).resize((int(h*4/3),h),Image.LANCZOS) if False else im.crop((int(a*.1),int(b*.02),int(a*.1)+int(b*.96*4/3),int(b*.98))).resize((int(h*4/3),h),Image.LANCZOS)
    o=Image.new('RGB',(w,h),(3,3,4)); o.paste(q,(170,0)); d=ImageDraw.Draw(o); x=170+q.size[0]; cx=(x+w)//2; cy=h//2; d.ellipse([cx-62,cy-62,cx+62,cy+62],outline=(235,235,235),width=7); d.ellipse([cx-50,cy-50,cx+50,cy+50],fill=(240,240,240)); d.rounded_rectangle([cx-36,h-140,cx+36,h-68],14,fill=(70,90,96)); d.ellipse([cx-26,80,cx+26,132],outline=(200,200,200),width=5); d.ellipse([60,cy-24,108,cy+24],outline=(200,200,200),width=5)
    for t in(1/3,2/3): d.line([(170+q.size[0]*t,0),(170+q.size[0]*t,h)],fill=(190,200,205),width=1); d.line([(170,h*t),(x,h*t)],fill=(190,200,205),width=1)
    g=(np.asarray(o,float)/255)**1.0; Image.fromarray((g*255).astype(np.uint8)).transpose(Image.ROTATE_90).save(TX+'screen.png')
def football(mesh):
    """black pentagons and white hexagons instead of the brown leather: where the seams of the scan lie tells how the ball is turned. mesh: npz with p (corner places), uv"""
    d=np.load(mesh); P=d['p'].reshape(-1,3,3).astype(float); U=d['uv'].reshape(-1,3,2).astype(float); src=B+'assets/models/dirty_football/'; im=np.asarray(Image.open(src+'textures/dirty_football_diff_2k.jpg').convert('RGB'),float)/255; N=im.shape[0]; c0=(P.reshape(-1,3).min(0)+P.reshape(-1,3).max(0))/2; P=P-c0
    ph=(1+5**.5)/2; V=np.array([p for a in(-1,1) for b in(-ph,ph) for p in((0,a,b),(a,b,0),(b,0,a))]); V/=np.linalg.norm(V,axis=1)[:,None]; T=[]; e=V@V.T; near=1/5**.5-1e-3
    for i in range(12):
        for j in range(i):
            for k in range(j):
                if e[i,j]>near and e[j,k]>near and e[i,k]>near: q=V[i]+V[j]+V[k]; T.append(q/np.linalg.norm(q))
    C=np.r_[V,np.array(T)]; assert len(C)==32; pw=math.cos(math.radians(20.90)),math.cos(math.radians(23.80)); wt=np.r_[np.full(12,1/pw[0]),np.full(20,1/pw[1])]                                    # planes of the faces: the seam is where two of them are equally far away
    lum=im.mean(-1); lo=np.asarray(Image.fromarray((lum*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(28)),float)/255; det=lum/np.maximum(lo,.05); g=np.random.default_rng(1); f=g.integers(0,len(P),24000); r=g.random((24000,2)); r=np.where(r.sum(1)[:,None]>1,1-r,r); bc=np.c_[1-r.sum(1),r]; X=np.einsum('ij,ijk->ik',bc,P[f]); X/=np.linalg.norm(X,axis=1)[:,None]; uv=np.einsum('ij,ijk->ik',bc,U[f]); px=lambda uv:(np.clip(((1-uv[:,1])%1*N).astype(int),0,N-1),np.clip((uv[:,0]%1*N).astype(int),0,N-1)); D=1-det[px(uv)]
    def rot(q): q=q/np.linalg.norm(q); w,x,y,z=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    def score(q,s,m=None): Y=X[:m]@rot(q)@C.T*wt; o=np.partition(Y,-2,axis=1); gap=o[:,-1]-o[:,-2]; k=np.exp(-(gap/s)**2); return (k*D[:m]).sum()/np.maximum(k.sum(),1)-D[:m].mean()
    best=max(((score(q,.03,5000),tuple(q)) for q in g.normal(size=(1500,4))),key=lambda t:t[0]); q=np.array(best[1]); q/=np.linalg.norm(q); v=score(q,.03)
    for s,w_ in((.12,.03),(.05,.02),(.02,.012),(.008,.010)):
        v=score(q,w_)
        for i in range(220):
            n=q+g.normal(size=4)*s; k=score(n,w_)
            if k>v: v,q=k,n/np.linalg.norm(n)
    print('football: seams found, contrast %.3f'%v); R=rot(q); cls=np.full((N,N),-1.,np.float32); gapm=np.ones((N,N),np.float32)
    for t,u in zip(P,U):
        a=np.c_[(u[:,0]%1)*N,(1-u[:,1]%1)*N]; x0,y0=np.maximum(np.floor(a.min(0)).astype(int)-2,0); x1,y1=np.minimum(np.ceil(a.max(0)).astype(int)+2,N-1); xx,yy=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); den=(a[1,1]-a[2,1])*(a[0,0]-a[2,0])+(a[2,0]-a[1,0])*(a[0,1]-a[2,1])
        if abs(den)<1e-9 or (x1-x0)>400: continue
        l0=((a[1,1]-a[2,1])*(xx+.5-a[2,0])+(a[2,0]-a[1,0])*(yy+.5-a[2,1]))/den; l1=((a[2,1]-a[0,1])*(xx+.5-a[2,0])+(a[0,0]-a[2,0])*(yy+.5-a[2,1]))/den; l2=1-l0-l1; ok=(l0>-.35)&(l1>-.35)&(l2>-.35)&((np.minimum(np.minimum(l0,l1),l2)>-1e-6)|(cls[y0:y1+1,x0:x1+1]<0)); p=l0[...,None]*t[0]+l1[...,None]*t[1]+l2[...,None]*t[2]; p/=np.linalg.norm(p,axis=-1,keepdims=True); Y=p@R@C.T*wt; o=np.partition(Y,-2,axis=-1); b=(Y.argmax(-1)<12).astype(np.float32); s=cls[y0:y1+1,x0:x1+1]; s[ok]=b[ok]; gapm[y0:y1+1,x0:x1+1][ok]=(o[...,-1]-o[...,-2])[ok]
    k=np.clip(cls,0,1); k=np.asarray(Image.fromarray((k*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)),float)/255; seam=np.exp(-(gapm/.012)**2)[...,None]; dt=np.clip(det,.35,1.5)[...,None]; br=im/np.maximum(im.mean(-1,keepdims=True),.05); mud=np.clip((noise(N,N,90,7)+noise(N,N,22,8)*.7+noise(N,N,6,9)*.3)*1.5+.10,0,1)[...,None]*.55
    white=np.array([.80,.785,.735])*dt**.9; white=white*(1-mud)+np.array([.50,.40,.29])*dt*mud; black=np.array([.085,.085,.088])*dt**1.6+np.clip(dt-1.06,0,1)*.9*np.array([.5,.47,.42]); black=black*(1-mud*.45)+np.array([.36,.29,.21])*dt*mud*.45; c=white*(1-k[...,None])+black*k[...,None]; c*=1-.55*seam
    out=B+'assets/models/hand_football/'; shutil.rmtree(out,ignore_errors=True); shutil.copytree(src,out); os.rename(out+'dirty_football.blend',out+'hand_football.blend'); Image.fromarray((np.clip(c,0,1)*255).astype(np.uint8)).save(out+'textures/dirty_football_diff_2k.jpg',quality=93)
if __name__=='__main__':
    want=sys.argv[1:] or ['newspaper','book','screen']
    for w in want: football(w[9:]) if w.startswith('football:') else dict(newspaper=newspaper,book=book,screen=screen)[w]()
