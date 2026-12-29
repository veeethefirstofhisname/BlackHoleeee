"""the looks of all models as data for Unreal: looks/materials.json, looks/pictures.json, the pictures that were made here, looks/CREDITS.md. The form of the files stands in unreal/DESIGN.md, section 5.
looks.py make            reads the headers of the models in the folder models, turns every material they use into a text and writes everything. To be run again when that folder gets new models. Asks Poly Haven only for pictures it does not know yet
         make fresh      asks for all pictures again
         make all        looks for every model that was ever packed, not only for those the game ships
looks.py check           every slot has a look, every picture an address, no name twice, no word in a text that comes from nowhere
looks.py prove [a b]     every text (or number a to b) as a shader with the arguments in the order of Unreal, with the numbers of the first and the last instance; needs slangpy, so the Python that view.py uses
looks.py sky FILE [hour day yaw pitch angle]     the night sky with the names of some stars
looks.py draw DIR [name ...]     draws real things with the texts and numbers of materials.json alone; needs slangpy"""
import sys,os; sys.dont_write_bytecode=True; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE); import json,re,glob,struct,hashlib,collections,urllib.request,urllib.error,io; import numpy as np,PIL.Image as I; I.MAX_IMAGE_PIXELS=None
B='/tmp/claude-0/s/952884577171/scratchpad/b3d/'; PK=B+'game/pkg/'; OUT=os.path.dirname(HERE)+'/looks/'; SHIP=os.path.dirname(HERE)+'/models/'
OLD=('water','x_land')                                                              # libraries of the film whose models are not in the game
WAVE=['Wave%d'%i for i in range(8)]; HULL=[p+str(i) for p in('HullA','HullB') for i in range(10)]; NOW=[*WAVE,'LakeEye',*HULL]; ORDER='WP WR WA LP WN LN TW BW MX MY MZ MXs OP Side PixelAngle UV0 UV1 UV2 UV3 Time Beat Near CR CU Air DiskA Wind WindHeading'.split()+NOW; SIZE=dict(Side=1,PixelAngle=1,Time=1,Beat=1,Near=1,Wind=1,WindHeading=1,UV0=2,UV1=2,UV2=2,UV3=2,**{w:4 for w in NOW})      # the raw inputs and how many numbers they have (3 if not named)
BASE='Metallic Roughness Specular NormalWS '; KEEP=dict(opaque=BASE+'Emissive',coat=BASE+'Emissive Coat CoatRoughness',foliage=BASE+'Emissive Through',masked=BASE+'Emissive Opacity Through',glass=BASE+'Opacity'); KEEP={k:v.split() for k,v in KEEP.items()}      # what each kind can use
WORD=re.compile(r'(?<![\w.])[A-Za-z_]\w*'); clean=lambda s:re.sub(r'[^A-Za-z0-9_]','_',s.replace('-','m')); instance=lambda lib,slot:'MI_%s__%s'%(clean(lib),'__'.join(clean(p) for p in slot.split('#')))
STORY={os.path.basename(f)[:-5]:json.load(open(f,encoding='utf-8')) for f in sorted(glob.glob(B+'game/place/st_*.json'))}          # one file for every library of the story, see MODELS.md
def story(what): return {(l,s) for l,q in STORY.items() for s in q.get(what,[])}
def heads(every=False):
    """name -> header of every model that the game ships, or of every one that was packed"""
    H={}; at=PK if every or not glob.glob(SHIP+'*.glm') else SHIP
    for f in sorted(glob.glob(at+'**/*.glm',recursive=True)):
        with open(f,'rb') as b: assert b.read(4)==b'GLM1',f; H[f[len(at):-4]]=json.loads(b.read(struct.unpack('<I',b.read(4))[0]))
    return H
def slots(H):
    """(library, slot) -> kinds of the models that use it"""
    S=collections.defaultdict(set); [S[h['lib'],s].add(h['kind']) for h in H.values() if h['lib'] not in OLD for s,_,_ in h['parts']]; return S
# ---- texts
def living(text,want):
    """the text without the lines whose result nobody uses, and all words in what is left. A line gives what it declares or sets and needs every other word in it"""
    a,b=text.split('\nGL G;\n'); keep=[]; need=set(want)
    for l in reversed(b.split('\n')):
        given={'return'} if l.startswith('return ') else set(re.findall(r'\b(\w+)=(?!=)',l))|{n for m in re.findall(r'\bfloat[234]? ([\w,]+);',l) for n in m.split(',')}
        if given&need: keep.append(l); need.update(WORD.findall(l))
    return a+'\nGL G;\n'+'\n'.join(reversed(keep)),need
def once(tex,text):
    """a picture that is the same as another one for every member comes in once, and the names count on without a gap"""
    seen={}; new={}; out=[]
    for t,ids in tex:
        k=tuple(ids)
        if k not in seen: seen[k]='T%d'%len(seen); out.append((seen[k],ids))
        new[t]=seen[k]
    return out,re.sub(r'(?<![\w.])T\d+\b',lambda m:new[m[0]],text)
NET='''// a mask cannot be a fifth: so that share of all points as small as a pixel stands, and each point keeps its place on the net when the eye moves
float hl=log2(max(length(WR)*0.01*PixelAngle*0.75,0.0004));float3 hp=LP*0.01,hc=floor(hp/exp2(floor(hl)));float hr=frac(sin(dot(hc,float3(12.9898,78.233,37.719)))*43758.547);hc=floor(hp/exp2(floor(hl)+(hr<frac(hl)?1.0:0.0)));
Opacity=frac(sin(dot(hc,float3(39.346,11.135,83.155)))*24634.635)<%s?1.0:0.0;'''
# Blender shows both sides of a face, Unreal only its front. Many models have faces that look the wrong way (rails, most stones of the great bridge, the lining of the tunnels) or single sheets (seats, trim of the cars, boards). The slots below show their back to somebody
# who walks, rides or drives through the valley (counted from 191 places in the valley and from inside and beside everything that moves): a parent with one of them draws both sides, and the text turns the normal. ONE: very large and right side out, these keep their single side
BACK=dict(cars='alloy_v bumper bus_roof bus_yellow chrome_v coupe_blue farm_cream farm_green frit ink_v plate_v red_v rubber_v seat_v steel_v trim_v under_v vinyl_v wheel_cream white_v wood_v',cliff='ashlar coping limestone limestone_cut lining mortar',coach='alu bellows ceiling_panel coach_red rubber seat_red_leather seat_shell seat_side table_top under wall_panel',
    game='ashlar_game lamp_glow lining_stone mortar_game rail_game road rust_game steel_game',houses='board flowerbox galvanised log logend room sandstone_trim shingle shutter_paint step_stone tile_h trim window_paint',loco='black_paint bulb cab_wall chrome collector desk galv_part grille loco_grey loco_red loco_roof roof_frame rubber tail under',
    table='book_cover cake_crust cake_nuts china cutlery napkin paper_edge strap sun_frame sun_lens',via='ashlar ballast_bed coping galvanised mortar rust sleeper',village='board hull0 hull1 shingle step_stone'); BACK={(l,s) for l,q in BACK.items() for s in q.split()}|story('both'); ONE={('game','ground_game'),('game','far_game'),('game','crag')}
# never rained on: inside the coach, the cars, the cab, the tunnels and the houses (measured from above: 85 to 100 parts of 100 of their area that looks up lie under something, or they only exist in tunnels). gl_looks.py makes wet what looks up, but not where an instance says Outdoors 0. All of the library table belongs to it as well
DRY=dict(cars='floor_v lamp_v pole_v seat_v trim_v vinyl_v wheel_cream',coach='alu carpet_woven ceiling_panel seat_moquette seat_red_leather seat_shell seat_side table_edge table_top table_wood wall_panel',loco='blind cab_lamp cab_wall desk driver_seat loco_grey paper',game='concrete lamp_glow lining_stone tunnel_rock',cliff='lining',houses='room'); DRY={(l,s) for l,q in DRY.items() for s in q.split()}|story('dry')
# lamps. The film counts light in its own unit, the game in real ones (lumen, cd/m2): the number Glow is what one unit is worth. A tube of 10 units shines with 10000 cd/m2, as a real one does; Glow 0 switches it off. Rear lamps and indicators have only a trace of light of their own and stay without it
from same import SAME          # slots that got a name of their own after packing and look like another one
LENS={('cars','Tailight'),('loco','tail')}      # lamps that never burned in the film: they shine in their own colour as soon as the game sets Glow (cd/m2 for white), and are dark without it
LAMP={('coach','led'),('cars','lamp_v'),('cars','led_v'),('game','lamp_glow'),('loco','bulb'),('st_siding','weak_bulb')}|story('lamp'); GLOW=1000.
# a scan whose own name has the word metal in it: the builder took its photograph for the map of the metal
SWAP={(l,'ph_watering_can_metal_01_0','T1'):'watering_can_metal_01_metal.png' for l in('st_houses','st_quay','st_huts')}; LATER={'watering_can_metal_01_metal.png':dict(path='//../assets/models/watering_can_metal_01/textures/watering_can_metal_01_metal_1k.exr',space='Non-Color',packed=False)}
# wind: what grows in the meadow (data/cover.txt) leans with it, trees and bushes bend and rock, everything else stands still. Only slots of models whose foot is the foot of the plant, not the flower pots; GlMeadow.cpp switches the movement off beyond 70 m, GlWorld.cpp beyond 135 m, which saves the computer a lot.
# Beat is the clock of the engine: it knows its own time of the picture before, so moving leaves stay sharp when the engine puts several pictures together
SWING=['WP','WR','OP','MX','MY','MZ','Beat','Wind','WindHeading']
LEAN='''// wind: the foot stands still, the stalk turns around it as a whole to where the wind blows, and keeps its length. Gusts run down the valley (their way is fixed: if it followed the wind they would race over the meadow whenever the wind turns), and
// every plant swings in its own beat
float3 up=float3(MX.z,MY.z,MZ.z),o=WP-OP;up/=max(length(up),0.0001);float h=max(dot(o,up)*0.01,0.0),t=Beat*0.0015339808,near=saturate(6.6-length(WR)*0.001);float2 p=WP.xy*float2(0.01,-0.01);
float3 rq=frac(OP*float3(0.0010731,0.0011369,0.0009787)+0.137);rq+=dot(rq,rq.yzx+33.33);float own=frac((rq.x+rq.y)*rq.z)*6.2832+dot(o.xy,float2(0.017,0.023));
float gust=0.5+0.25*sin(dot(p,float2(0.47,0.17))-t*1303.0)+0.25*sin(dot(p,float2(0.22,-0.02))-t*521.0+1.0);
float lean=(Wind*(0.10+0.42*gust*gust)+(0.012+0.08*Wind)*(0.6*sin(t*1900.0+own)+0.4*sin(t*2810.0+own*1.7))+0.02*Wind*sin(t*8800.0+own*2.3))*h/(h+0.06)*near;
return (float3(cos(WindHeading),-sin(WindHeading),0)*(lean-lean*lean*lean/6.0)-up*(lean*lean*0.5))*h*100.0;'''
BOUGH='''// wind in trees and bushes: the trunk bends like a fishing rod, every tree in its own slow beat, and the boughs rock in waves that run through the crown. Gusts run down the valley as in the meadow. Fades out from 95 to 120 m
float3 up=float3(MX.z,MY.z,MZ.z),o=(WP-OP)*0.01;up/=max(length(up),0.0001);float h=max(dot(o,up),0.0),t=Beat,near=saturate(4.8-length(WR)*0.0004);float3 side=o-up*dot(o,up);float2 q=OP.xy*float2(0.01,-0.01);
float3 rq=frac(OP*float3(0.0010731,0.0011369,0.0009787)+0.137);rq+=dot(rq,rq.yzx+33.33);float own=frac((rq.x+rq.y)*rq.z)*6.2832,slow=%s+0.12*own;
float gust=0.5+0.25*sin(dot(q,float2(0.47,0.17))-t*2.0)+0.25*sin(dot(q,float2(0.22,-0.02))-t*0.8+1.0),rock=0.004+0.050*Wind*(0.35+0.65*gust);
float3 to=float3(cos(WindHeading),-sin(WindHeading),0),across=float3(to.y,-to.x,0);
float3 d=(to*(Wind*(0.005+0.022*gust*gust)+(0.0015+0.007*Wind)*sin(t*slow+own))+across*(0.0010+0.005*Wind)*sin(t*slow*1.13+own*2.0))*(h*h/(h+3.5));
d+=up*(length(side)*rock*sin(t*2.9+own+dot(o,float3(1.3,1.7,0.9))))+cross(up,side)*(0.6*rock*sin(t*2.3+own*1.7+dot(o,float3(1.1,-0.8,1.3))));
%sreturn d*(100.0*near);'''
HANG='''// wind in cloth that hangs from a line (along x of the model): it turns around the line, the lower the farther, and waves run through it. Fades out from 45 to 60 m
float3 up=float3(MX.z,MY.z,MZ.z),side=float3(MX.y,MY.y,MZ.y),o=(WP-OP)*0.01;up/=max(length(up),0.0001);side/=max(length(side),0.0001);float drop=max(%s-dot(o,up),0.0),t=Beat*%s,near=saturate(4.0-length(WR)*0.000667);
float2 q=OP.xy*float2(0.01,-0.01);float x=dot(o,float3(MX.x,MY.x,MZ.x)),gust=0.5+0.25*sin(dot(q,float2(0.47,0.17))-Beat*2.0+x*0.3)+0.25*sin(dot(q,float2(0.22,-0.02))-Beat*0.8+1.0);
float turn=dot(side,float3(cos(WindHeading),-sin(WindHeading),0))*Wind*(0.08+0.42*gust*gust)+(0.012+0.10*Wind*gust)*sin(t*2.7+x*1.3),wave=(0.004+0.055*Wind*gust)*sin(t*6.3+x*5.1+drop*4.0)*saturate(drop*2.5);
return (side*(turn*drop+wave)-up*(0.5*turn*turn*drop))*(100.0*near);'''
WIND=dict(cloth=(HANG%('1.86','1.0'),SWING),flags=(HANG%('2.88','1.9'),SWING),stalk=(LEAN,SWING),bark=(BOUGH%('1.45',''),SWING),stem=(BOUGH%('2.45',''),SWING),needles=(BOUGH%('1.45','// the twigs of a spruce hang and nod, most at their ends\nd+=up*(UV1.x*UV1.x*(0.003+0.028*Wind*gust)*sin(t*5.3+own*1.3+dot(o,float3(2.1,2.7,1.9))));\n'),['WP','WR','OP','MX','MY','MZ','UV1','Beat','Wind','WindHeading']),
    leaves=(BOUGH%('2.45','// every leaf trembles for itself\nfloat leaf=UV1.x+UV1.y;d+=WN*(saturate(8.0*leaf)*(0.0015+0.011*Wind*gust)*sin(t*(9.0+6.0*leaf)+leaf*60.0));\n'),['WP','WR','WN','OP','MX','MY','MZ','UV1','Beat','Wind','WindHeading']))
SWAY={('plants',s):'stalk' for s in 'blade celandine_01 dandelion_01 fern_02 lawn_blade lawn_green periwinkle_plant shrub_01 shrub_03 shrub_04 weed_plant_02'.split()}|{('props','p_fab_'+s):'cloth' for s in 'check denim denim2 green linen melange mustard navy rose rust sage sky stripe white'.split()}|{('st_station','st_flag_%d'%i):'flags' for i in range(4)}|{('trees','bark'):'bark',('broad','broadbark'):'stem',('plants','birch_bark'):'stem',('plants','twig_bark'):'stem',('trees','spruce_leaf'):'needles',('broad','broadleaf'):'leaves',('plants','leaf_birch'):'leaves',('plants','leaf_hazel'):'leaves',('plants','leaf_rose'):'leaves'}
# leaves shine like wax from close. From far away one pixel holds many of them, each turned another way: there the light is spread, and a single leaf must not flash like a mirror (it would glitter with every step)
SPREAD='float away=saturate((length(WR)-1200.0)/4800.0);Roughness=lerp(Roughness,max(Roughness,0.85),away);Specular*=1.0-0.45*away;'
def about(A,i): return A[i] if i in A else A[re.sub('_lit$','',i)]+', as they look when the lamps are on'
SOFT={('st_boathouse','bh_webs'),('st_boathouse','bh_blur'),('st_along','al_clay')}                      # cobwebs, dust in the light: thin as smoke, so their edges are sprinkled away instead of cut
def dry(l,s): return l=='table' or (l,re.sub(r'\.\d+$','',s.split('#')[0])) in DRY
def glows(part):
    """a material of the scans often shines with the colour black: that is no light"""
    v=lambda n,k:n['i'][k][1]=='l' or np.max(np.array(n['i'][k][2],float).reshape(-1)[:3])>0; return any(n['t']=='Emission' or n['t']=='BsdfPrincipled' and v(n,'Emission Strength') and v(n,'Emission Color') for m in part for n in m[2].nodes)
def looks(S,pic):
    """every graph of Blender becomes one master. Two if only some of its members have a coat of varnish: that way of shading costs more, so nothing gets it for a coat of zero. And two if only some of them are ONE, or move in the wind"""
    import hl_gen,hl_code; twin=[k for k in S if k in SAME]; S={**{SAME[k]:S[k] for k in twin},**{k:v for k,v in S.items() if k not in SAME}}; use=collections.defaultdict(set); [use[l,s.split('#')[0]].update(k) for (l,s),k in S.items()]; M=[]; N=[]
    for g in hl_gen.build()[0]:
        mem=[m for m in g.m if m[:2] in use]; w=g.par.get(g.S.get('coat')); coat={m[:2] for i,m in enumerate(g.m) if (w[1][i]>0 if w else 'coat' in g.S)}
        back=any((l,re.sub(r'\.\d+$','',s)) in BACK for l,s,_ in mem); how=lambda m:(m[:2] in coat,back and m[:2] not in ONE,m[:2] in LENS,SWAY.get(m[:2],'')); some={how(m) for m in mem}
        for shiny,both,lens,sway in sorted(some):
            part=[m for m in mem if how(m)==(shiny,both,lens,sway)]
            G=hl_gen.Gen(part,g.name).run(); E=G.S; name=clean(g.name)+'_coat'*(shiny and len({a[0] for a in some})>1)+'_both'*(both and len({a[1] for a in some})>1)+'_lens'*(lens and len({a[2] for a in some})>1)+('_'+sway)*(len({a[3] for a in some})>1 and sway!=''); glows(part) or E.pop('emis',0); glass={'glass' in use[m[:2]] for m in part}; hole=E['alpha']!='1.0' and 'emis' not in E          # the glowing wire of the bulb is thin in the film; here it is solid
            kind='glass' if True in glass else 'coat' if 'coat' in E else 'masked' if hole else 'foliage' if 'trans' in E else 'opaque'; miss=[a for a in G.attr if a not in hl_code.CH]; assert len(glass)==1 and not miss and not(kind=='coat' and hole),(name,glass,miss)
            text,raw,par,tex,out=hl_code.node(G); out=[(n,k) for n,k in out if n in KEEP[kind]]
            if sway in('leaves','needles') and {'Roughness','Specular'}<={n for n,_ in out}: cut=text.rindex('\nreturn '); text=text[:cut]+'\n'+SPREAD+text[cut:]          # the last return is the one of the material: helper functions have their own
            if kind=='masked' and not living(text,['Opacity'])[1]&{*raw,*tex,*(p for p,_ in par)}: text=re.sub(r'\nOpacity=(.*);',lambda m:'\n'+NET%m[1],text)
            if any(m[:2] in LAMP for m in part): assert all(m[:2] in LAMP for m in part),name; text=re.sub(r'\nEmissive=(.*);',r'\nEmissive=\1*Glow;',text); par.append(('Glow','F'))
            if lens: assert 'Emissive' not in dict(out) and text.count('\nreturn ')==1,name; text=re.sub(r'\nreturn (.*);\s*$',lambda m:'\nEmissive=(%s)*Glow;\nreturn %s;'%(m[1],m[1]),text); out.append(('Emissive',3)); par.append(('Glow','F'))
            text,need=living(text,['return']+[n for n,_ in out]); T,text=once([(t,[pic(m[0],SWAP.get((*m[:2],t),n)) for m,n in zip(part,ids)]) for t,_,ids in G.tex if t in need],text); par=[(p,t) for p,t in par if p in need]
            def val(p,i,tint):
                if p=='Glow': return [0. if lens else GLOW]
                if p=='Tint': return [round(int(tint[k:k+2],16)/255,7) for k in(0,2,4)] if tint else [1.,1.,1.]      # the colour of the object is linear, as Unreal wants it
                v=G.par[p][1][i]; return [round(float(x),7) for x in (v if isinstance(v,(list,tuple)) else [v])]
            at={m[:2]:i for i,m in enumerate(part)}; J=sorted((at[l,s.split('#')[0]],l,s) for l,s in S if (l,s.split('#')[0]) in at); V=[({p:val(p,i,s.partition('#')[2]) for p,_ in par},{t:ids[i] for t,ids in T}) for i,l,s in J]; v0,t0=V[0]
            if kind=='masked' and all(m[:2] in SOFT for m in part): kind='soft'
            M.append(dict(name=name,kind=kind,two_sided=both or kind in('masked','soft','foliage','glass') or 'BF' in G.geo,nanite=kind not in('glass','soft'),inputs=[r for r in ORDER if r in need],params=[[p,t,v0[p]] for p,t in par],textures=[[t,t0[t],None] for t,_ in T],outputs=[list(o) for o in out],code=text,**(dict(lift=WIND[sway][0],lift_inputs=WIND[sway][1],lift_textures=[]) if sway else dict(lift=''))))
            N+=[dict(name=instance(l,s),master=name,params={**{p:x for p,x in v.items() if x!=v0[p]},**(dict(Outdoors=[0.]) if kind in('opaque','coat') and dry(l,s) else {})},textures={k:x for k,x in t.items() if x!=t0[k]}) for (i,l,s),(v,t) in zip(J,V)]
    at={n['name']:n for n in N}; N+=[dict(at[instance(*SAME[k])],name=instance(*k)) for k in twin]; return M,N
# ---- water: the four texts of water_hl.py. The lake gets the waves of the rules
READ='''struct GL{
// the size of a pixel is told by hand: that also compiles for rays, where Sample does not exist
float4 S2(Texture2D T,SamplerState q,float2 c){return T.SampleGrad(q,c,DDX(c),DDY(c));}
float4 S3(Texture3D T,SamplerState q,float3 c){return T.SampleGrad(q,c,DDX(c),DDY(c));}
};
GL G;
'''
LONG='''// the long waves of the rules, the same numbers as the boats feel (core/gl_boat.h): x height now, y phase, z two pi through the length, w heading. The mountain lake lies higher and has none
float4 Wv[8]={Wave0,Wave1,Wave2,Wave3,Wave4,Wave5,Wave6,Wave7};float big=WP.z<10000.0?1.0:0.0;
'''
STORM=LONG+'''float up=0,all=0,seen=1;for(int j=0;j<8;j++){float a=Wv[j].w,k=Wv[j].z,z=Wv[j].x*big;float2 d=float2(cos(a),sin(a));float q=k*dot(p,d)-Wv[j].y,t=saturate(1.33-0.424*pix*k);s-=d*(z*k*sin(q)*(1.0+2.0*k*z*cos(q))*t);lost+=0.5*z*z*k*k*(1.0-t*t);up+=z*cos(q)*t;all+=z;if(j<3)seen=min(seen,t);}
// foam on the crests when it storms; where the waves are smaller than a pixel only their share of white is left
float cap=lerp(0.07,smoothstep(0.42,0.85,up/max(all,0.001)),seen)*saturate(all*2.6-0.5)*0.75,rk=T_foam.Sample(SS,p/7.3).r*0.6+T_foam.Sample(SS,p/2.1+0.4).r*0.4,sf=lerp(0.10,0.5,saturate(pix/0.4)),foam=lerp(smoothstep(1.0-cap-sf,1.0-cap+sf,rk),cap,saturate(pix/1.5))*saturate(cap*20.0);
'''
RISE=LONG+'''// centimetres. Only near the eye: far away the surface stays flat, and the waves are drawn by the normal alone
float2 p=WP.xy*float2(0.01,-0.01);float h=0;for(int j=0;j<8;j++){float k=Wv[j].z,z=Wv[j].x*big,c=cos(k*(p.x*cos(Wv[j].w)+p.y*sin(Wv[j].w))-Wv[j].y);h+=z*(c+0.5*k*z*(2.0*c*c-1.0));}
return float3(0,0,h*100.0*saturate(2.0-length(WR)/15000.0));'''
# lake_still is the same water without the square and without the waves that lift it: what stands in the bilge of a boat.
# the big lake exists twice. Far from the eye it is the coarse model, with a square cut out around the eye; in the square lies the fine one (lake/near), which the material moves with the eye. LakeEye: middle of the square and its half width, 0 while no game runs
FAR='Cut=WP.z<10000.0&&max(abs(WP.x-LakeEye.x),abs(WP.y-LakeEye.y))<LakeEye.w?0.0:1.0;\n'
SHIFT='WP.xy+=LakeEye.xy;WR.xy+=LakeEye.xy;\n'
def boats():
    """no lake inside the boats: a table for every model with half its width where the middle of its planks is, by length and height. HullA: x, y, z of the model in the world and its number (-1 none); HullB: the way its +y looks, and how much it rises along and across"""
    import glm; T=[]; E=[]
    for m in('boat_a','boat_b','sail_0','sail_1'):
        H,v,_,_,f=glm.read(PK+m+'.glm'); v=v.astype(float)+np.array(H.get('at',[0,0,0])); low=v[:,2]<.95; y0,y1=v[low][:,1].min()+.03,v[low][:,1].max()-.04; z0,z1=(-.45,.75) if m[0]=='s' else (0.,.72); t=v[f]; t=t[t[:,:,2].min(1)<1]; W=np.zeros((13,13))
        for j,z in enumerate(np.linspace(z0,z1,13)):
            # where every triangle crosses this height: pieces of lines, and the outermost and next outermost one at every place along the boat
            d=t[:,:,2]-z; hit=(d.min(1)<0)&(d.max(1)>=0); q=t[hit]; e=d[hit]; P=[]
            for a,b,h in zip(q,e,range(len(q))):
                k=[a[i]+(a[(i+1)%3]-a[i])*b[i]/(b[i]-b[(i+1)%3]) for i in range(3) if (b[i]<0)!=(b[(i+1)%3]<0)]; P.append(k)
            P=np.array(P).reshape(-1,2,3) if P else np.zeros((0,2,3))
            for i,y in enumerate(np.linspace(y0,y1,13)):
                a,b=P[:,0],P[:,1]; k=(np.minimum(a[:,1],b[:,1])<=y)&(np.maximum(a[:,1],b[:,1])>=y)&(np.abs(a[:,1]-b[:,1])>1e-9)
                if not k.any(): continue
                u=(y-a[k,1])/(b[k,1]-a[k,1]); x=np.sort(np.abs(a[k,0]+(b[k,0]-a[k,0])*u))[::-1]; x=x[x<1.4]; W[j,i]=max(x[0]-max(min((x[0]-x[min(1,len(x)-1)])/2,.03),.008),0) if len(x) else 0
            i=int((W[j]>0).argmax())
            if W[j,i]>0 and i: Y=np.linspace(y0,y1,13); tip=min(P[:,:,1].min(),Y[i]-.02); W[j,i-1]=max(W[j,i]*(Y[i-1]-tip)/(Y[i]-tip),-1)       # so that the width comes to zero exactly where the stem is
        T+=W.reshape(-1).tolist(); E.append((y0,y1,z0,z1))
    n=lambda x:('%.3f'%x).rstrip('0').rstrip('.') or '0'; return 'static const float HW[%d]={%s};static const float4 HE[4]={%s};\n'%(len(T),','.join(n(x) for x in T),','.join('float4(%s)'%','.join(n(x) for x in e) for e in E))+'''Cut=1.0;float4 HA[10]={HullA0,HullA1,HullA2,HullA3,HullA4,HullA5,HullA6,HullA7,HullA8,HullA9},HB[10]={HullB0,HullB1,HullB2,HullB3,HullB4,HullB5,HullB6,HullB7,HullB8,HullB9};
for(int bi=0;bi<10;bi++){float2 bd=(WP.xy-HA[bi].xy)*0.01;if(HA[bi].w<0.0||dot(bd,bd)>25.0)continue;int bt=int(HA[bi].w+0.5);float bl=dot(bd,HB[bi].xy),bs=dot(bd,float2(-HB[bi].y,HB[bi].x)),bh=(WA.z-HA[bi].z)*0.01-HB[bi].z*bl-HB[bi].w*bs;
float2 bc=float2((bl-HE[bt].x)/(HE[bt].y-HE[bt].x),(bh-HE[bt].z)/(HE[bt].w-HE[bt].z))*12.0;if(min(bc.x,bc.y)<0.0||max(bc.x,bc.y)>12.0)continue;int2 bq=min(int2(bc),11);float2 bf=bc-float2(bq);int bk=bt*169+bq.y*13+bq.x;
if(abs(bs)<lerp(lerp(HW[bk],HW[bk+1],bf.x),lerp(HW[bk+13],HW[bk+14],bf.x),bf.y))Cut=0.0;}
'''
def water(pic,used):
    import water_hl; M=[]; N=[]; samp='Material.Wrap_WorldGroupSettings'
    def swap(t,*pairs):
        for a,b in pairs: assert t.count(a)==1,a; t=t.replace(a,b)
        return t
    for n,g in water_hl.ALL.items():
        if n not in used: continue
        text,raw,_,tex,out=g.node(samp); lift,lr,lt=(g.lift[0].replace('SamplerState SS=%s','SamplerState SS='+samp),g.lift[1],g.lift[2]) if g.lift else ('',[],[])
        if n=='lake_game': raw=raw+WAVE; lift,lr,lt=RISE,['WP','WR']+WAVE,[]; text=swap(text,('s-=Vw.xy*sqrt(lost)*0.9;',STORM+'s-=Vw.xy*sqrt(lost)*0.9;'),('float wind=lerp(0.38,1.25,g);','float wind=lerp(0.38,1.25,g)*(1.0+saturate((Wave0.x+Wave1.x+Wave2.x)*2.5));'),('Specular=0.255;Opacity=0.0;','Roughness=lerp(Roughness,0.6,foam);Specular=0.255;Opacity=foam*0.9;'),('return float3(0.5,0.6,0.6);','return float3(0.80,0.86,0.87);'))
        wake=water_hl.with_wake(text) if n=='lake_game' else ''                    # only the fine water around the eye shows what the boats leave behind
        if n=='mist_game': lift=re.sub(r'\bMX\b','MXs',lift); lr=['MXs' if r=='MX' else r for r in lr]
        vol=[t for t in tex if t[0]=='V']; ready=lambda q:'\n'.join(l for l in READ.split('\n') if vol or ' S3(' not in l)+re.sub(r'\b(\w+)\.Sample\(SS,',lambda m:'G.S%d(%s,SS,'%(3 if m[1] in vol else 2,m[1]),re.sub(r'\bT0\b','along',q)); text=ready(text); kind=dict(stream_game='water',lake_game='water',fall_game='fall',mist_game='spray')[n]
        for name,text,lift,raw,lr,out in(((n,FAR+text,'',raw+['LakeEye'],[],[*out,('Cut',1)]),('lake_near',SHIFT+boats()+ready(wake),SHIFT+lift.replace('return float3(0,0,','SamplerState SS='+samp+';'+water_hl.WAKE_AT+'h+=T_wake.SampleLevel(SS,p/WakeSide,0.0).z*wf;\nreturn float3(LakeEye.xy,'),raw+['WA','LakeEye']+HULL,lr+['LakeEye'],[*out,('Cut',1)]),('lake_still',text,'',raw,[],out)) if n=='lake_game' else ((n,text,lift,raw,lr,out),)):
            if name not in used: continue
            near=name=='lake_near'; own_=['T_wake'] if near else lt if lift else []; par=[['WakeAt','V',[0.,0.,0.]],['WakeSide','F',[128.]]] if near else []
            M.append(dict(name='M_'+name,kind=kind,two_sided=kind!='water',nanite=False,inputs=[r for r in ORDER if r in raw or r in lr],params=par,textures=[[t,pic('water_game',water_hl.PIC[t]),None] for t in tex+(water_hl.WAKE_TEX if near else [])],outputs=[list(o) for o in out],code=text,lift=lift,lift_inputs=[r for r in ORDER if r in lr],lift_textures=own_)); N.append(dict(name=instance('water_game',name),master='M_'+name,params={},textures={}))
    if 'water_wake' in pic.P: pic.P['water_wake']['exact']=True                    # still water. While a game runs GlSky.cpp puts the living one in its place
    return M,N
# ---- pictures
def named(f):
    """how the game calls a picture: Poly Haven's own name without the size"""
    n=re.sub(r'(_[1248]k)?\.\w+$','',os.path.basename(f))
    for a,b in(('_[Dd]iffuse$','_diff'),('_Displacement$','_disp'),('_Rough$','_rough')): n=re.sub(a,b,n)
    return clean(n)
# ---- the sky: two texts that no model asks for. AGlSky (GlSky.cpp) looks for them by their names and gives them their numbers
DOME='''// everything behind the air: the light of the atmosphere, the sun, the moon with its true phase, the stars of the Hipparcos catalogue where they really stand. All in cd/m2
float3 d=normalize(WR),far=exp(-float3(0.11,0.18,0.34)/(max(d.z,0.0)+0.05)),c=Air+DiskA;
float3 m=MoonWay/max(length(MoonWay),0.0001),mx=normalize(cross(float3(0,0,1),m)),my=cross(m,mx);float2 x=float2(dot(d,mx),dot(d,my))/0.00451;float rr=dot(x,x);
if(dot(d,m)>0.0&&rr<1.3){float3 n=mx*x.x+my*x.y-m*sqrt(max(1.0-rr,0.0));float seas=0.5+0.5*sin(x.x*3.1+1.3*sin(x.y*2.3+0.6))*sin(x.y*2.7+x.x*1.7+2.1),edge=saturate((1.0-sqrt(rr))*0.00451/PixelAngle+0.5);
c=lerp(c,c+far*Moon*float3(1.0,0.965,0.90)*lerp(1.0,0.62,seas*seas)*saturate(dot(n,SunWay)*7.0+0.15),edge);}
if(Stars>0.0&&d.z>-0.05){
float3 q=float3(dot(d,StarX),dot(d,StarY),dot(d,StarZ)),st=0;float2 p=q.xy/(abs(q.x)+abs(q.y)+abs(q.z));if(q.z<0.0)p=(1.0-abs(p.yx))*float2(p.x>=0.0?1.0:-1.0,p.y>=0.0?1.0:-1.0);
float2 u=(p*0.5+0.5)*512.0;int2 k0=int2(floor(u));float r=max(PixelAngle*0.85,0.0002),dark=rr<1.0&&dot(d,m)>0.0?0.0:1.0;
for(int j=-1;j<2;j++)for(int i=-1;i<2;i++){int2 k=k0+int2(i,j);if(min(k.x,k.y)<0||max(k.x,k.y)>511)continue;float4 a=T_stars.Load(int3(k,0));if(a.z<=0.0)continue;
float2 w=(float2(k)+a.xy)/256.0-1.0;float z=1.0-abs(w.x)-abs(w.y);if(z<0.0)w=(1.0-abs(w.yx))*float2(w.x>=0.0?1.0:-1.0,w.y>=0.0?1.0:-1.0);float3 e=normalize(float3(w,z))-q;float far2=dot(e,e)/(r*r);if(far2>6.0)continue;
float bv=a.w*2.4-0.4,lux=0.00000254*exp2(-1.3287712*(7.0-(a.z*255.0-1.0)/254.0*8.6));float3 h=bv<0.4?lerp(float3(0.66,0.77,1.0),float3(1.0,0.98,0.96),saturate((bv+0.4)/0.8)):lerp(float3(1.0,0.98,0.96),float3(1.0,0.72,0.45),saturate((bv-0.4)/1.5));
st+=h*lux/(1.5707963*r*r)*exp(-2.0*far2)*(1.0+0.4*exp(-3.0*max(d.z,0.0))*sin(Time*9.7+dot(float2(k),float2(1.7,2.9)))*sin(Time*6.1+dot(float2(k),float2(3.1,0.7))));}
c+=(st+float3(0.90,0.95,1.0)*0.011*T_milky.SampleLevel(Material.Wrap_WorldGroupSettings,u/512.0,0).x)*far*(Stars*dark);}
return c;'''
DROP='Opacity=0.11*Strength*saturate(1.0-LP.z*LP.z*0.0004);Roughness=0.2;\nreturn float3(0.80,0.85,0.90);'
CLOUD='''// clouds: T_weather says where they stand and how high they grow, T_cloud gives them their billows. Everything in kilometres, over a round earth; Drift is what the wind has done
float3 p=float3((WA.xy-Drift.xy)*0.00001,WA.z*0.00001+dot(WA.xy,WA.xy)*7.86e-15);float h=(p.z-Layer.x)/Layer.y;Through=0;Emissive=0;
if(h>0.0&&h<1.0){
float3 w=T_weather.SampleLevel(Material.Wrap_WorldGroupSettings,p.xy/48.0,0).xyz;float full=saturate(Cover*2.2-1.2),c=saturate((w.x-1.0+Cover)/lerp(0.30,0.5,full)+full*0.5);
if(c>0.0){
float3 n=T_cloud.SampleLevel(Material.Wrap_WorldGroupSettings,p/6.0,0).xyz;
float low=full*(0.03+0.20*n.y*w.z),tall=lerp((0.30+0.70*w.y)*sqrt(c),0.66+0.34*w.z,full),shape=saturate((h-low)/lerp(0.045,0.12,full))*saturate((tall-h)/(0.55*tall));
float d=(n.x+1.0-n.y)/(2.0-n.y)*shape-1.0+lerp(c,0.5+0.5*c,full);
if(d>0.0){
float2 e=T_cloud.SampleLevel(Material.Wrap_WorldGroupSettings,p.yzx*0.5+n.zxy*0.05,0).yz;float3 f=T_cloud.SampleLevel(Material.Wrap_WorldGroupSettings,p.zxy*2.0,0).xyz;
float q=saturate((e.x*0.55+e.y*0.27+f.y*0.18)*2.1-0.62);q=lerp(q*0.6,1.0-q,saturate((h-low)*7.0))*0.55*(1.0-0.7*d);d=saturate((d-q)/(1.0-q));
d=saturate(d*1.6)*(0.45+h)*lerp(0.070,0.036,full)*(1.0+0.6*Drift.z);Through=d;Emissive=d*Flash*0.3*saturate(w.z*3.0-1.4);}}}
return lerp(float3(0.995,0.995,0.995),float3(0.93,0.94,0.955),Drift.z);'''
def sky(P):
    for n,more in(('sky_cloud',dict(volume=[128,128,128],order='layer k stands in column k mod 16 and row k div 16, counted from the upper left corner; the third coordinate is height')),('sky_weather',{})): P.P[n]=dict(id=n,srgb=False,**{'from':'own'},file=OUT+n+'.png',exact=True,**more)
    for n,exact in(('sky_stars',True),('sky_milky',False)): P.P[n]=dict(id=n,srgb=False,**{'from':'own'},file=OUT+n+'.png',**(dict(exact=True) if exact else {}))
    N=[['Stars','F',[0.]],['Moon','F',[0.]],['StarX','V',[1.,0.,0.]],['StarY','V',[0.,1.,0.]],['StarZ','V',[0.,0.,1.]],['SunWay','V',[0.,0.,-1.]],['MoonWay','V',[0.,0.,-1.]]]
    return [dict(name='M_sky_dome',kind='sky',two_sided=True,nanite=False,inputs=['WR','PixelAngle','Time','Air','DiskA'],params=N,textures=[['T_stars','sky_stars',None],['T_milky','sky_milky',None]],outputs=[],code=DOME,lift=''),
            dict(name='M_sky_rain',kind='spray',two_sided=True,nanite=False,inputs=['LP'],params=[['Strength','F',[1.]]],textures=[],outputs=[['Opacity',1],['Roughness',1]],code=DROP,lift=''),
            dict(name='M_sky_cloud',kind='cloud',two_sided=False,nanite=False,inputs=['WA'],params=[['Cover','F',[.3]],['Flash','F',[0.]],['Drift','V',[0.,0.,0.]],['Layer','V',[2.,1.5,0.]]],textures=[['T_cloud','sky_cloud',None],['T_weather','sky_weather',None]],outputs=[['Through',3],['Emissive',3]],code=CLOUD,lift='')]
class Pictures:
    """gives every picture its name and collects where it comes from"""
    def __init__(s,fresh=False): f=OUT+'pictures.json'; s.P={}; s.path={}; s.inv={}; s.lists={}; s.old={p['id']:p for p in json.load(open(f))['pictures'] if p['from']=='polyhaven'} if os.path.exists(f) and not fresh else {}
    def file(s,lib,name):
        """(file, is it a colour) of a picture, as the material calls it"""
        if lib=='water_game': return B+'game/packed/'+name,False
        if lib not in s.inv: s.inv[lib]=json.load(open(B+'game/inv/%s.json'%lib))['images']
        i=s.inv[lib].get(name) or LATER[name]; p=B+'game/packed/'+name if i['packed'] else os.path.normpath(i['path'].replace('//',B+'lib/',1) if i['path'].startswith('//') else i['path']); return p,(i['space']=='sRGB' or bool(re.search(r'(?i)_diff(use)?(_[1-8]k)?\.\w+$',p))) and not re.search('_(alpha|mask|opacity)',p)      # a mask is a number, whatever the film called it; the photograph of a surface is a colour, even where a builder forgot to say so
    def __call__(s,lib,name):
        p,colour=s.file(lib,name)
        if p not in s.path: a=re.match(r'assets/(?:models|textures4?)/([^/]+)/',os.path.relpath(p,B)); s.path[p]=(a and s.haven(a[1],p)) or {'id':named(p),'from':'own','file':p}
        d=dict(id=s.path[p]['id'],srgb=colour,**{k:v for k,v in s.path[p].items() if k not in('id','srgb')}); assert s.P.setdefault(d['id'],d)==d,(d,s.P[d['id']]); return d['id']
    def haven(s,asset,p):
        """the 4k version of exactly the same map. The file here is an untouched download, so its checksum finds the map in the list of the asset. A picture that is not in the list was made here"""
        if named(p) in s.old: return s.old[named(p)]
        asset=dict(hand_football='dirty_football').get(asset,asset)                          # our repainted ball: normals and roughness are still those of the scan
        if asset not in s.lists:
            try:
                with urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/'+asset,headers={'User-Agent':'glacier-line-setup'}),timeout=60) as r: s.lists[asset]=json.loads(r.read())
            except urllib.error.HTTPError as e:
                if e.code!=404: raise
                s.lists[asset]={}; print('   not from the library, made here:',asset,flush=True)          # a folder that a builder of ours has put beside the downloads
        with open(p,'rb') as f: md=hashlib.md5(f.read()).hexdigest()
        for m,v in sorted(s.lists[asset].items(),key=lambda q:q[0].lower() not in os.path.basename(p).lower()):                 # two maps may be the same file: the one with the right name first
            if not isinstance(v,dict) or not any(f.get('md5')==md for r in v.values() if isinstance(r,dict) for f in r.values() if isinstance(f,dict)): continue
            q=v['4k']; k=next(x for x in(('jpg','png','exr') if re.search('(?i)diff|translucency',m) else ('png','exr','jpg')) if x in q); return {'id':named(q[k]['url']),'from':'polyhaven','asset':asset,'map':m,'size':'4k','format':k,'url':q[k]['url'],'md5':q[k]['md5']}
    def own(s):
        """the pictures made here go into the repo. Sides become powers of two, because only those surely get smaller sizes for the distance"""
        os.makedirs(OUT,exist_ok=True); have=set()
        for d in s.P.values():
            if d['from']!='own': continue
            p=d['file']; e=os.path.splitext(p)[1]; b=io.BytesIO()
            if e=='.npz':                                                           # a loop of waves in 96 steps becomes one of 128: the same waves, between the steps every point swings as its frequencies say
                f=np.fft.rfft(np.load(p)['a'].astype(np.float32),axis=0); f[-1]*=.5; a=np.fft.irfft(np.concatenate([f,np.zeros((65-len(f),)+f.shape[1:],f.dtype)]),n=128,axis=0)*(128/96); a=(np.clip(a,0,255)+.5).astype(np.uint8); n,h,w,_=a.shape; I.fromarray(a.reshape(8,16,h,w,3).transpose(0,2,1,3,4).reshape(8*h,16*w,3)).save(b,'PNG',compress_level=9); e='.png'; d.update(volume=[w,h,n],order='slice k stands in column k mod 16 and row k div 16, counted from the upper left corner; the third coordinate is time')
            else:
                im=I.open(p); q=tuple(2**int(np.ceil(np.log2(x))) for x in im.size)
                if q==im.size: b.write(open(p,'rb').read())
                else: im.resize(q,I.LANCZOS).save(b,'JPEG' if e=='.jpg' else 'PNG',**dict(quality=95,subsampling=0) if e=='.jpg' else {})
            d['file']=d['id']+e; have.add(d['file']); f=OUT+d['file']
            if not os.path.exists(f) or open(f,'rb').read()!=b.getvalue(): open(f,'wb').write(b.getvalue())
        [os.remove(f) for f in glob.glob(OUT+'*') if f.endswith(('.png','.jpg')) and os.path.basename(f) not in have]
ABOUT=dict(dirty_football_diff='a used football, scan of Poly Haven (CC0), painted black and white',water_wake='still water, the place where the game puts the waves and the foam behind the boats',st_siding_signs='stencilled letters, numbers and old signs of the hidden siding, drawn for the game',sky_cloud='billows of the clouds in three sizes, a volume in 128 layers, calculated',sky_weather='where the clouds stand over 48 km of land and how high they grow, calculated',marble_cliff_03_height='heights of the scan marble_cliff_03 of Poly Haven, stretched to the full range',moquette='cloth of the seats, drawn by a program',moquette_h='the same cloth as heights',table_book='cover of the book on the table, drawn by a program',table_card='card on the table, with a picture from the film of this project',table_label='label of the bottle, drawn by a program',table_map='printed map, drawn by a program from the heights of the Copernicus DEM',table_photo='a picture from the film of this project',tailight='rear lamp of the coupe. It belongs to the car model from a Blender demo file that the README of the project names',water_foam='foam, bubbles and choppy water, calculated',water_relief='slopes to the same water, calculated',water_fall='falling water, calculated',water_puff='four puffs of spray, calculated',water_wave='a loop of lake waves (slopes and heights), calculated',sky_stars='places, brightness and colours of 13 166 stars, from the Hipparcos catalogue (ESA 1997) as prepared by d3-celestial',sky_milky='light of the Milky Way, from the outlines of d3-celestial')
def credits(P):
    A=collections.defaultdict(list); [A[d['asset']].append(d['map']) for d in P.values() if d['from']=='polyhaven']; o=sorted((d['id'],d['file']) for d in P.values() if d['from']=='own')
    return '''# Where the pictures come from

## Scans from Poly Haven

%d pictures of %d assets, licence CC0 1.0: Poly Haven gives all its assets to the public domain (https://polyhaven.com/license).
They are not in this folder. The PC loads the 4k versions from Poly Haven, `pictures.json` holds the addresses.

| asset | maps |
| --- | --- |
%s

## Pictures of this project

| file | what it shows |
| --- | --- |
%s

## People, movements and the car

The people begin with the body, skins, teeth and shoes of MakeHuman and its community (http://www.makehumancommunity.org), all under CC0 1.0. `tool/people_credits.py` lists every single one with its author. Faces, hair, clothes and carried things were made for this game. Nobody of them is a real person.

How they move was recorded from real people. The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. The movements in `data/moves.bin` were cut, cleaned, joined and in parts laid by hand for this game.

The coupe begins with the free demo car by Mike Pan from the Blender project.

The voices of the story were made with the speech model Kokoro 82M v1.0 by hexgrad (https://github.com/hexgrad/kokoro, Apache License 2.0), taken from the npm packages kokoro-fp32a-shards, kokoro-fp32b-shards, kokoro-fp32c-shards and kokoro-js. The speakers are mixtures of the model's own synthetic voices, changed in pitch, size of the throat, age and mood by `tool/voices.py`. Nobody's voice is imitated.

The music was composed, arranged, played by the computer and mixed for this game (`tool/music.py`). The instruments are recordings of real ones:

* VSCO 2 Community Edition by Versilian Studios (Sam Gossner, Simon Dalzell, Elan Hickler), CC0 1.0, https://github.com/sgossner/VSCO-2-CE, taken from the npm packages @minicut/music-samples-1, @minicut/music-samples-2, tiny-orchestra and @nice2dev/assets-audio: horn, trombone, tuba, trumpet, clarinet, flute, harp, violin, cellos, timpani, bass drum, snare drum, cymbal
* Versilian Community Sample Library by Sam Gossner, CC0 1.0: tubular bells, zither (npm package @kition/resource-instruments-zither)
* Karoryfer x bigcat cello by Karoryfer Samples and bigcat, played by Kamila Borowiak, CC0 1.0: solo cello
* MuseScore General by S. Christian Collins and Fluid R3 GM by Frank Wen and others, MIT license (`sounds/LICENSE-soundfonts.txt`): piano, string sections, celesta, dulcimer, accordion

## Data

Height data: USGS 3DEP.
Contains modified Copernicus Sentinel data 2020 and 2022.

The printed map and the two pictures from the film show land from the Copernicus DEM, © DLR e.V. 2010 to 2014 and © Airbus Defence and Space GmbH 2014 to 2018, provided under Copernicus by the European Union and ESA, all rights reserved.

The stars and the outlines of the Milky Way come from d3-celestial 0.7.35 (https://www.npmjs.com/package/d3-celestial), under this licence:

%s
'''%(sum(map(len,A.values())),len(A),'\n'.join('| %s | %s |'%(a,', '.join(sorted(m))) for a,m in sorted(A.items())),'\n'.join('| %s | %s |'%(f,about({**ABOUT,**{clean(k):v for q in STORY.values() for k,v in q.get('pictures',{}).items()}},i)) for i,f in o),open(OUT+'LICENSE-d3-celestial.txt',encoding='utf-8').read().strip())
def make(fresh=False,every=False):
    H=heads(every); S=slots(H); P=Pictures(fresh); a,b=looks({k:v for k,v in S.items() if k[0]!='water_game'},P); c,d=water(P,{s for l,s in S if l=='water_game'}); M,N=a+c+sky(P),b+d; P.own()
    for m in M: m['textures']=[[t,i,'volume' if 'volume' in P.P[i] else 'color' if P.P[i]['srgb'] else 'linear'] for t,i,_ in m['textures']]
    rows=lambda r:',\n'.join('  '+json.dumps(x,ensure_ascii=False) for x in r); w=lambda n,t:open(OUT+n,'w',encoding='utf-8').write(t)
    w('materials.json','{ "masters": [\n%s\n],\n"instances": [\n%s\n] }\n'%(rows(M),rows(N))); w('pictures.json','{ "pictures": [\n%s\n] }\n'%rows(P.P[k] for k in sorted(P.P))); w('CREDITS.md',credits(P.P)); print('models',len(H),'slots',len(S),'masters',len(M),'instances',len(N),'pictures',len(P.P))
# ---- tests
FACE=re.compile(r'p\d+_\w+|T\d+|T_\w+|V_\w+|Tint|Glow|Star[sXYZ]|SunWay|MoonWay|Moon|Strength|Cover|Flash|Drift|Layer|WakeAt|WakeSide|'+'|'.join(ORDER))         # words in a text that can only come from outside
def load(): return json.load(open(OUT+'materials.json')),{p['id']:p for p in json.load(open(OUT+'pictures.json'))['pictures']}
def check():
    D,P=load(); S=slots(heads()); bad=[]; no=lambda ok,*t:ok or bad.append(' '.join(map(str,t))); M={m['name']:m for m in D['masters']}; N={n['name']:n for n in D['instances']}; used=set(); C=collections.Counter(); G={}
    for t,L in(('look',[*(m['name'] for m in D['masters']),*(n['name'] for n in D['instances'])]),('picture',['T_'+clean(i) for i in P])): [no(k==1,'two names that differ only in capitals or not at all:',t,n) for n,k in collections.Counter(n.lower() for n in L).items()]; [no(re.fullmatch(r'\w+',n) and len(n)<90,'name',n) for n in L]
    for l,s in S:
        n=N.get(instance(l,s)); no(n,'slot without a look',l,s); C[(n or {}).get('master')]+=1
        if n and '#' in s: t=next(p for p in M[n['master']]['params'] if p[0]=='Tint'); no(n['params'].get('Tint',t[2])==[round(int(s.split('#')[1][k:k+2],16)/255,7) for k in(0,2,4)],'colour',s)
    more=sorted(set(N)-{instance(l,s) for l,s in S}); more and print('looks that no shipped model needs',len(more),more[:12]); kind=lambda i:'volume' if 'volume' in P[i] else 'color' if P[i]['srgb'] else 'linear'
    for n in N.values():
        m=M.get(n['master']); no(m,'no master for',n['name']); pt={**(dict(Outdoors='F') if m['kind'] in('opaque','coat') else {}),**{p[0]:p[1] for p in m['params']}}; tt={t[0]:t[2] for t in m['textures']}
        for p,v in n['params'].items(): no(p in pt and len(v)==(1 if pt[p]=='F' else 3) and all(np.isfinite(v)),'number',n['name'],p,v)
        for t,i in n['textures'].items(): no(t in tt and i in P and kind(i)==tt[t],'picture',n['name'],t,i); used.add(i)
    for m in M.values():
        no(C[m['name']] or more or m['name'].startswith('M_sky_'),'master without a slot',m['name']); args=[*m['inputs'],*(p[0] for p in m['params']),*(t[0] for t in m['textures'])]; low=[a.lower() for a in args+[o for o,_ in m['outputs']]]; no(len(set(low))==len(low),'the same name twice, for Unreal capitals do not count:',m['name'],[a for a in low if low.count(a)>1]); [no(i in ORDER,'input',m['name'],i) for i in m['inputs']]
        for _,i,k in m['textures']: no(i in P and kind(i)==k,'picture',m['name'],i); used.add(i)
        said=lambda c:{w for w in WORD.findall(re.sub(r'//.*','',c)) if FACE.fullmatch(w)}; a,b=said(m['code']),said(m['lift']); no(a<=set(args),'word from nowhere',m['name'],a-set(args)); no(b==set(m.get('lift_inputs',[])+m.get('lift_textures',[])+[p for p,_,_ in m['params'] if p in b]),'words of the lift',m['name'],b); no(set(args)<=a|b and (m['kind'] in('water','fall','spray') or set(args)<=a),'argument that nobody reads',m['name'],set(args)-a-b); no((m['code']+m['lift']).isascii(),'letters',m['name'])
        [no(re.search(r'(?<!\w)%s='%o,m['code']),'output never set',m['name'],o) for o,_ in m['outputs']]
        no(m['nanite']==(m['kind'] not in('glass','soft','water','fall','spray','sky','cloud')),'nanite',m['name'])
    [no(i in used,'picture that nobody needs',i) for i in P]
    for p in P.values(): no(p['from']=='own' and os.path.exists(OUT+p['file']) or p['from']=='polyhaven' and re.fullmatch(r'[0-9a-f]{32}',p['md5']) and p['url'].endswith('_4k.'+p['format']),'picture',p)
    K=collections.Counter(m['kind'] for m in M.values()); L=sorted(M.values(),key=lambda m:-len(m['code'])); T=sorted(M.values(),key=lambda m:-len(m['textures'])); print('masters',len(M),dict(K),'two sided',sum(m['two_sided'] for m in M.values()),'| instances',len(N),'| slots',len(S)); print('longest text',[(m['name'],len(m['code'])) for m in L[:4]]); print('most pictures',[(m['name'],len(m['textures'])) for m in T[:4]],'more than 14:',[m['name'] for m in T if len(m['textures'])>14]); print('most numbers',max((len(m['params']),m['name']) for m in M.values())); print('pictures',collections.Counter(p['from'] for p in P.values()),'formats',collections.Counter(p.get('format','own') for p in P.values())); [print('BAD',b) for b in bad[:60]]; print('mistakes',len(bad)); return not bad
# ---- the same data in the test renderer (view.py)
NUM=dict(F='float',C='float3',V='float3'); VEC={1:'float',2:'float2',3:'float3',4:'float4'}
def frame(m,name='MAT',lift=False):
    """what Unreal makes of a Custom node: a function whose arguments are the inputs, the numbers, the pictures (each with its sampler) and the additional outputs. Gives the function and the names for the call"""
    a=[(VEC[SIZE.get(r,3)],r) for r in m['lift_inputs' if lift else 'inputs']]+[(NUM[t],p) for p,t,_ in m['params'] if not lift or re.search(r'\b%s\b'%p,m['lift'])]; a+=[q for t,_,k in m['textures'] if not lift or t in m['lift_textures'] for q in(('Texture3D' if k=='volume' else 'Texture2D',t),('SamplerState',t+'Sampler'))]
    a+=[] if lift else [('inout '+VEC[w],o) for o,w in m['outputs']]; return 'float3 %s(%s){\n%s\n}\n'%(name,','.join(map(' '.join,a)),m['lift' if lift else 'code']),[n for _,n in a]
def values(m,n): return [(([1.] if p=='Glow' else n['params'].get(p,v))+[0.]*4)[:4] for p,_,v in m['params']],[(t,n['textures'].get(t,i)) for t,i,_ in m['textures']]          # the test renderer counts light as the film does
def here(P):
    """the viewer finds the pictures by the names of pictures.json: the small version that lies here instead of 4k. The loop of waves comes out of its big picture, with all smaller sizes"""
    import view,view_water,slangpy as spy; view.open=lambda f,*a:io.StringIO('{}') if f.endswith('/looks.json') else open(f,*a)          # the viewer opens the list of a library even if it knows it already
    F={(os.path.relpath(f,B).split('/')[2],named(f)):f for f in sorted(glob.glob(B+'assets/[mt][oe]*/*/**',recursive=True),reverse=True) if f.endswith(('.jpg','.png','.exr'))}; sums={}; [sums.setdefault(k[0],{}).setdefault(k[1].lower(),f) for k,f in F.items()]
    local=lambda p:F.get((p['asset'],p['id'])) or next((f for n,f in sorted(sums[p['asset']].items()) if n.endswith(p['map'].lower().replace('diffuse','diff'))),None) or sys.exit('no local picture for %s'%p['id'])        # two maps of an asset may be the same file under two names
    view.INV['looks']=dict(images={i:dict(packed=False,space='sRGB' if p['srgb'] else 'plain',path=OUT+p['file'] if p['from']=='own' else local(p)) for i,p in P.items()})
    for i,p in P.items():
        if 'volume' in p:
            w,h,d=p['volume']; a=np.asarray(I.open(OUT+p['file']).convert('RGBA')); a=np.ascontiguousarray(a.reshape(a.shape[0]//h,h,-1,w,4).transpose(0,2,1,3,4).reshape(d,h,w,4)); n=int(np.log2(min(w,h,d)))+1; t=view.D.create_texture(type=spy.TextureType.texture_3d,format=spy.Format.rgba8_unorm,width=w,height=h,depth=d,mip_count=n,usage=spy.TextureUsage.shader_resource); e=view.D.create_command_encoder()
            for k in range(n): e.upload_texture_data(t,0,k,np.ascontiguousarray(a)); b=a.astype(np.float32); b=(b[::2]+b[1::2])/2 if len(b)>1 else b; b=(b[:,::2]+b[:,1::2])/2; b=(b[:,:,::2]+b[:,:,1::2])/2; a=(b+.5).astype(np.uint8)
            view.D.submit_command_buffer(e.finish()); view.TEX['looks',i]=t
            if i!='sky_cloud': view_water.VOL['v']=t
    return view
# the thing stands on the middle point of the old bridge (hl_code.PIVOT): there its place in the model plus that point has to be its place in the world, whichever of the two a text reads
TEST='''struct MatU{SamplerState Wrap_WorldGroupSettings;};uniform MatU Material;SamplerState SW;StructuredBuffer<float4> QA;StructuredBuffer<float4> QB;uniform float4 how;
#define DDX ddx
#define DDY ddy
%s
struct VO{float4 pos:SV_Position;float2 u:A0;nointerpolation float3 up:A1;};struct PO{float4 a:SV_Target0;float4 b:SV_Target1;float4 c:SV_Target2;};
#define PLACE(u) float th=u.y*2.9+0.1,ph=u.x*6.1;float3 n=float3(sin(th)*cos(ph),sin(th)*sin(ph),cos(th)),lp=n*1.3,wr=lp-float3(0.4,-3.1,0.9);float3 LP=lp*float3(100,-100,100),WR=wr*float3(100,-100,100),OP=float3(3200,-9600,25600),WP=OP+LP,WN=n*float3(1,-1,1),LN=WN,MX=float3(1,0,0),MY=float3(0,1,0),MZ=float3(0,0,1),MXs=MX,CR=float3(1,0,0),CU=float3(0,0,1),TW=float3(-sin(ph),-cos(ph),0),BW=float3(cos(th)*cos(ph),-cos(th)*sin(ph),-sin(th));float Side=frac(u.x*3.0)<0.8?1.0:-1.0,PixelAngle=0.0016,Time=how.x,Beat=how.x,Near=150,Wind=0.6,WindHeading=2.1;float2 UV0=float2(ph*0.4,th*0.7),UV1=0.5+0.5*float2(sin(3*ph),cos(5*ph+th)),UV2=0.5+0.5*float2(sin(2*ph+1),cos(ph+2*th)),UV3=0.5+0.5*float2(cos(ph),sin(4*th));float3 WA=WP;float4 LakeEye=0,HullA0=float4(3200,-9600,25570,0),HullB0=float4(0.8,0.6,0.02,-0.03)'''+''.join(',%s=-1'%h for h in HULL if h not in('HullA0','HullB0'))+''';float4 Wave0=float4(0.15,1,0.33,0.4)*how.y,Wave1=float4(0.12,2,0.416,0.7)*how.y,Wave2=float4(0.1,3,0.51,0.2)*how.y,Wave3=float4(0.08,4,0.65,0.9)*how.y,Wave4=float4(0.06,5,0.83,0.1)*how.y,Wave5=float4(0.05,6,1.06,1.1)*how.y,Wave6=float4(0.035,7,1.37,0.5)*how.y,Wave7=float4(0.025,8,1.7,0.6)*how.y;
[shader("vertex")]VO vs(uint i:SV_VertexID){VO o;o.u=float2((i<<1)&2,i&2);o.pos=float4(o.u*float2(2,-2)+float2(-1,1),0,1);PLACE(o.u) o.up=%s;return o;}
[shader("fragment")]PO ps(VO v){PLACE(v.u) PO r;float3 A,B;float d=0;bool ok=all(isfinite(v.up));%s r.a=float4(A,d);r.b=float4(B,ok?1.0:0.0);r.c=float4(v.up,1);return r;}
'''
def prove(a=0,b=10**6):
    """every master, every instance: the text of the file must be a valid shader, give finite numbers everywhere, and the same numbers as the text that comes straight from Blender"""
    J,P=load(); view=here(P); import hl_gen,hl_code,water_hl,slangpy as spy; D=view.D; N=collections.defaultdict(list); [N[n['master']].append(n) for n in J['instances']]; whose={instance(l,s):(l,s) for l,s in slots({**{'p/'+n:h for n,h in heads(True).items()},**heads()})}; old={m[:2]:(g,k) for g in hl_gen.build()[0] for k,m in enumerate(g.m)}; SM=[D.create_sampler(max_anisotropy=k) for k in(8,1)]; bad=0
    buf=lambda q:D.create_buffer(element_count=max(len(q),1),struct_size=16,usage=spy.BufferUsage.shader_resource,data=np.array(q or [[0]*4],np.float32)); T=[D.create_texture(format=spy.Format.rgba32_float,width=96,height=64,usage=spy.TextureUsage.render_target|spy.TextureUsage.copy_source) for _ in range(3)]
    for m in J['masters'][int(a):int(b)]:
        sm=SM[m['kind'] in('water','fall','spray')]; fa,ca=frame(m,'NEW'); groups=collections.defaultdict(list); worst=[]
        for n in N[m['name']]: l,s=whose[n['name']]; g,k=old.get((l,s.split('#')[0]),(water_hl.ALL.get({'lake_near':'lake_game','lake_still':'lake_game'}.get(s,s)),0)); groups[g.name].append((n,g,k,s))
        for gn,L in groups.items():
            g=L[0][1]; t,raw,par,tex,out=hl_code.node(g,'SW') if g.par or hasattr(g,'geo') else g.node('SW'); o_=[o for o,_ in m['outputs']]; dim=lambda x:'Texture3D' if x[0]=='V' else 'Texture2D'; ar=['%s %s'%(VEC[SIZE.get(r,3)],r) for r in raw]+['%s %s'%(NUM[k],p) for p,k in par]+['%s %s'%(dim(x),x) for x in tex]+['inout %s %s'%(VEC[w],o) for o,w in out]; same=[o for o,_ in out if o in o_ and not(m['name'].startswith('M_p_net') and o=='Opacity')]
            fn=''.join('%s A_%s;'%('Texture3D' if k=='volume' else 'Texture2D',x) for x,_,k in m['textures'])+''.join('%s B_%s;'%(dim(x),x) for x in tex)+'\n'+fa+(frame(m,'LIFT',True)[0] if m['lift'] else '')+'float3 OLD(%s){\n%s\n}\n'%(','.join(ar),t); ta={x for x,_,_ in m['textures']}; pa={p:'QA[%d].%s'%(j,'x' if k=='F' else 'xyz') for j,(p,k,_) in enumerate(m['params'])}; pb={p:'QB[%d].%s'%(j,'x' if k=='F' else 'xyz') for j,(p,k) in enumerate(par)}
            arg=lambda c,pre:','.join('SW' if x.endswith('Sampler') else pre+'_'+x if x in ta or x in tex else (pa if pre=='A' else pb).get(x,pre+'o_'+x if x in o_ or x in dict(out) else x) for x in c); body=''.join('%s Ao_%s=0;'%(VEC[w],o) for o,w in m['outputs'])+''.join('%s Bo_%s=0;'%(VEC[w],o) for o,w in out)+'A=NEW(%s);B=OLD(%s);ok=ok&&all(isfinite(A));float3 e=abs(A-B);d=%s;'%(arg(ca,'A'),arg([*raw,*[p for p,_ in par],*tex,*[o for o,_ in out]],'B'),'0' if m['name'] in('M_lake_game','M_lake_near','M_lake_still') else 'max(e.x,max(e.y,e.z))')+''.join('ok=ok&&all(isfinite(Ao_%s));'%o for o in o_)+''.join('{%s e=abs(Ao_%s-Bo_%s);d=max(d,%s);}'%(VEC[dict(out)[o]],o,o,'e' if dict(out)[o]==1 else 'max(e.x,max(e.y,e.z))') for o in same)
            src=TEST%(fn,'LIFT(%s)'%arg(frame(m,lift=True)[1],'A') if m['lift'] else '0',body); M=D.load_module_from_source('p_%s_%s'%(m['name'],clean(gn)),src); pi=D.create_render_pipeline(program=D.link_program([M],[M.entry_point('vs'),M.entry_point('ps')]),input_layout=None,targets=[dict(format=spy.Format.rgba32_float)]*3,rasterizer=dict(cull_mode=spy.CullMode.none))
            for n,g,k,s in L:
                q,tx=values(m,n); tint=s.partition('#')[2]; qb=[([int(tint[i:i+2],16)/255 for i in(0,2,4)] if tint else [1.]*3) if p=='Tint' else g.par[p][1][k] for p,_ in par]; qb=[(list(np.atleast_1d(v))+[0.]*4)[:4] for v in qb]
                for how in((12.3,0,0,0),(412.7,1,0,0)) if m['name'] in('M_lake_game','M_lake_near','M_lake_still') else ((12.3,0,0,0),):
                    e=D.create_command_encoder()
                    with e.begin_render_pass(dict(color_attachments=[dict(view=x.create_view({}),load_op=spy.LoadOp.clear,store_op=spy.StoreOp.store,clear_value=[9.]*4) for x in T])) as r:
                        c=spy.ShaderCursor(r.bind_pipeline(pi)); c.Material.Wrap_WorldGroupSettings=sm; c.SW=sm; c.how=spy.float4(*how); par and setattr(c,'QB',buf(qb)); m['params'] and setattr(c,'QA',buf(q))
                        for x,i in tx: c['A_'+x]=view.picture('looks',i)
                        for x in tex: c['B_'+x]=view.picture(whose[n['name']][0],next(y[2][k] for y in g.tex if y[0]==x)) if g.par or hasattr(g,'geo') else view.TEX['looks','water_wave'] if x[0]=='V' else view.own(water_hl.PIC[x])
                        r.set_render_state(dict(viewports=[spy.Viewport.from_size(96,64)],scissor_rects=[spy.ScissorRect.from_size(96,64)])); r.draw(dict(vertex_count=3))
                    D.submit_command_buffer(e.finish()); D.wait(); x,y,z=[t.to_numpy().reshape(64,96,4) for t in T]; ok=(y[:,:,3]==1).all() and np.isfinite(x).all(); off=float(np.nanpercentile(x[:,:,3],99)); worst.append((off,n['name'],ok,bool(how[1]))); bad+=not ok
        if not worst: print(m['name'],'belongs to no model, see looks.py sky'); continue
        w=max(q for q in worst if not q[3]); print('%-34s %3d looks  finite %s  largest difference %.5f %s'%(m['name'],len(N[m['name']]),all(q[2] for q in worst),w[0],w[1] if w[0]>.002 else ''),flush=True)
    print('not finite',bad)
def see_sky(to,hour=21.4,day=0,yaw=0,pitch=35,fov=80):
    """looks.py sky FILE hour day yaw pitch angle: the night sky of the material, as it stands over Lake Brienz (the same formulas as in GlSky.cpp), with rings around some stars that everybody knows"""
    J,P=load(); view=here(P); import slangpy as spy,PIL.ImageDraw as ID; D=view.D; hour,day,yaw,pitch,fov=map(float,(hour,day,yaw,pitch,fov)); m=next(m for m in J['masters'] if m['name']=='M_sky_dome'); W,H=1600,900; R=np.radians; n=9735.5-2/24+day+hour/24; lat=R(46.7); T=R((18.697374558+24.06570982441908*n)*15+8); g=R(357.528+.9856003*n); tilt=R(23.439); t=n/36525; S=lambda a:np.sin(R(a%360))
    sun=R((280.46+.9856474*n+1.915*np.sin(g)+.02*np.sin(2*g))%360); mo=R((218.32+481267.881*t+6.29*S(135+477198.87*t)-1.27*S(259.3-413335.36*t)+.66*S(235.7+890534.22*t)+.21*S(269.9+954397.74*t)-.19*S(357.5+35999.05*t)-.11*S(186.5+966404.03*t))%360); wide=R(5.13*S(93.3+483202.02*t)+.28*S(228.2+960400.89*t)-.28*S(318.3+6003.15*t)-.17*S(217.6-407332.21*t))
    row=np.array([[-np.sin(T),-np.sin(lat)*np.cos(T),np.cos(lat)*np.cos(T)],[np.cos(T),-np.sin(lat)*np.sin(T),np.cos(lat)*np.sin(T)],[0,np.cos(lat),np.sin(lat)]]); ecl=lambda l,b:np.array([np.cos(b)*np.cos(l),np.cos(b)*np.sin(l)*np.cos(tilt)-np.sin(b)*np.sin(tilt),np.cos(b)*np.sin(l)*np.sin(tilt)+np.sin(b)*np.cos(tilt)]); s,o=ecl(sun,0)@row,ecl(mo,wide)@row
    y,p=R(yaw),R(pitch); f=np.array([np.sin(y)*np.cos(p),np.cos(y)*np.cos(p),np.sin(p)]); r=np.array([np.cos(y),-np.sin(y),0]); u=np.cross(r,f); k=np.tan(R(fov/2)); v3=lambda a:'float3(%.9g,%.9g,%.9g)'%(a[0],-a[1],a[2]); fa,ca=frame(m); night=np.degrees(np.arcsin(s[2])); val=dict(WR='WR',PixelAngle='%.9g'%(2*k/W),Time='7.0',Air='float3(0.010,0.013,0.020)',DiskA='float3(0,0,0)',Stars='1.0',Moon='14.0',StarX=v3(row[0]),StarY=v3(row[1]),StarZ=v3(row[2]),SunWay=v3(s),MoonWay=v3(o))
    arg=','.join('SW' if c.endswith('Sampler') else 'A_'+c if c.startswith('T_') else val[c] for c in ca); src='struct MatU{SamplerState Wrap_WorldGroupSettings;};uniform MatU Material;SamplerState SW;Texture2D A_T_stars;Texture2D A_T_milky;\n'+fa+'struct VO{float4 pos:SV_Position;float2 u:A0;};[shader("vertex")]VO vs(uint i:SV_VertexID){VO o;o.u=float2((i<<1)&2,i&2);o.pos=float4(o.u*float2(2,-2)+float2(-1,1),0,1);return o;}\n[shader("fragment")]float4 ps(VO v):SV_Target0{float2 q=(v.u*2-1)*float2(%.9g,%.9g);float3 WR=(%s+%s*q.x-%s*q.y)*1000;return float4(MAT(%s),1);}'%(k,k*H/W,v3(f),v3(r),v3(u),arg)
    M=D.load_module_from_source('sky',src); pi=D.create_render_pipeline(program=D.link_program([M],[M.entry_point('vs'),M.entry_point('ps')]),input_layout=None,targets=[dict(format=spy.Format.rgba32_float)],rasterizer=dict(cull_mode=spy.CullMode.none)); X=D.create_texture(format=spy.Format.rgba32_float,width=W,height=H,usage=spy.TextureUsage.render_target|spy.TextureUsage.copy_source); sm=D.create_sampler(); e=D.create_command_encoder()
    with e.begin_render_pass(dict(color_attachments=[dict(view=X.create_view({}),load_op=spy.LoadOp.clear,store_op=spy.StoreOp.store,clear_value=[0.]*4)])) as b:
        c=spy.ShaderCursor(b.bind_pipeline(pi)); c.Material.Wrap_WorldGroupSettings=sm; [setattr(c,'A_'+x,view.picture('looks',i)) for x,i,_ in m['textures']]; b.set_render_state(dict(viewports=[spy.Viewport.from_size(W,H)],scissor_rects=[spy.ScissorRect.from_size(W,H)])); b.draw(dict(vertex_count=3))
    D.submit_command_buffer(e.finish()); D.wait(); a=X.to_numpy().reshape(H,W,4)[:,:,:3]; assert np.isfinite(a).all(); a=a/.69; a=np.clip(a/(1+a*.6),0,1)**(1/2.2); im=I.fromarray((a*255).astype(np.uint8)); d=ID.Draw(im)
    for name,ra,de in(('Vega',279.23,38.78),('Arcturus',213.92,19.18),('Polaris',37.95,89.26),('Deneb',310.36,45.28),('Altair',297.70,8.87),('Dubhe',165.93,61.75),('Alkaid',206.89,49.31),('Capella',79.17,46.0),('Antares',247.35,-26.43),('Moon',0,0)):
        w=o if name=='Moon' else np.array([np.cos(R(de))*np.cos(R(ra)),np.cos(R(de))*np.sin(R(ra)),np.sin(R(de))])@row; z=w@f; h=np.degrees(np.arcsin(w[2])); print('%-9s height %5.1f way %5.1f'%(name,h,np.degrees(np.arctan2(w[0],w[1]))%360))
        if z>.1: px,py=(w@r/z/k+1)*W/2,(1-w@u/z/(k*H/W))*H/2; 0<px<W and 0<py<H and (d.ellipse([px-9,py-9,px+9,py+9],outline=(90,160,90)),d.text((px+12,py-5),name,fill=(120,190,120)))
    im.save(to); print('sun %.1f degrees over the horizon'%night)
class Look:
    """one master of the file, dressed as a translated material, so that the viewer takes it for one"""
    def __init__(s,m,N): s.src=m; s.name='J_'+m['name']; s.m=[('looks',n['name']) for n in N]; q=[dict(zip((p[0] for p in m['params']),values(m,n)[0])) for n in N]; s.par={p+'_':(t,[v[p][:3] for v in q]) for p,t,_ in m['params']}; s.tex=[(t,0,[n['textures'].get(t,i) for n in N]) for t,i,_ in m['textures']]; s.out=[tuple(o) for o in m['outputs']]; s.S=dict(alpha='1.0'); t=re.sub(r'\bMXs\b','MX',m['lift']); s.lift=(t.replace('%','%%').replace('Material.Wrap_WorldGroupSettings','%s') if m['lift_textures'] else '//%s\n'+t,[r.replace('MXs','MX') for r in m['lift_inputs'] if r not in NOW],m['lift_textures']) if t else None
    def node(s,q): return s.src['code'].replace('Material.Wrap_WorldGroupSettings',q),[r for r in s.src['inputs'] if r not in [*NOW,'WA'] and re.search(r'\b%s\b'%r,s.src['code'])],[],[t for t,_,_ in s.src['textures']],s.out          # the viewer sets the waves by itself and calls the axis of a card MX
def draw(to,*what):
    """looks.py draw DIR model,model ... [storm]: every word is one picture of these models, once with the texts straight from Blender (name_film.jpg) and once with materials.json (name.jpg). The eye stands in front, or where the word says: model@x,y,z,yaw,pitch,angle"""
    J,P=load(); view=here(P); import view_water,water_hl; storm='storm' in what; N=collections.defaultdict(list); [N[n['master']].append(n) for n in J['instances']]; L=[Look(m,N[m['name']]) for m in J['masters']]; A=view.Scene(); Z=view.Scene(); lakes=[(.15,1,.33,.4),(.12,2,.416,.7),(.1,3,.51,.2),(.08,4,.65,.9),(.06,5,.83,.1),(.05,6,1.06,1.1),(.035,7,1.37,.5),(.025,8,1.7,.6)]
    def shader(g,kind):
        """as Unreal does it: the varnish lies on the same relief as the paint under it, and a face with one side is not there for an eye behind it"""
        if not isinstance(g,Look): return first(g,kind)
        m=g.src; f,call=frame(m); T=[t[0] for t in m['textures']]; mask='Opacity' in dict(g.out); num=''.join('%s %s=Q[%d].%s;'%(NUM[t],p,j,'x' if t=='F' else 'xyz') for j,(p,t,_) in enumerate(m['params']))
        return view.HEAD+''.join('Texture2D %s_;'%t for t in T)+'\n'+f.replace('Material.Wrap_WorldGroupSettings','SW')+view.PS%(num,','.join('SW' if c.endswith('Sampler') else c+'_' if c in T else c for c in call),'CoatNormalWS=NormalWS;'+('' if m['two_sided'] else 'if(!front)discard;')+('if(Opacity<0.5)discard;' if mask and kind!='glass' else ''),'c*=1;' if kind=='glass' else '','Opacity' if kind=='glass' else '1.0'),list(g.par),T,mask
    first=view.shader; view.shader=shader; Z.G={('looks',n):(g,k) for g in L for k,(_,n) in enumerate(g.m)}
    for w in what:
        if w=='storm': continue
        names,_,at=w.partition('@'); out=os.path.join(to,clean(names.split(',')[0]).replace('/','_'))
        for S in(A,Z):
            S.items=[]; [S.add(n) for n in names.split(',')]
            if S is Z:
                for n in names.split(','):
                    h=S.mesh[n][0]
                    if h['lib']!='looks': h['parts']=[(instance(h['lib'],s),a,k) for s,a,k in h['parts']]; h['lib']='looks'
            box=[np.array(S.mesh[n][0].get('at',[0,0,0]))+S.mesh[n][k] for n in names.split(',') for k in(3,4)]; lo,hi=np.min(box,0),np.max(box,0); c=(lo+hi)/2; r=np.linalg.norm(hi-lo)/2; v=[float(x) for x in at.split(',')] if at else None
            eye,yaw,pitch,fov=(v[:3],v[3],v[4],v[5]) if v else (c+r*2.9*np.array([np.sin(np.radians(205))*.95,np.cos(np.radians(205))*.95,.3]),25.,-17.5,40.); near=max(r*.01,.05) if v is None else .05
            if S is Z:                                                              # the names of the pictures and the inputs that only this file has
                keep=(view.own,dict(water_hl.PIC),view_water.PSW); view.own=lambda i:view.picture('looks',i); water_hl.PIC.update({t:i for m in J['masters'] if m['kind'] in('water','fall','spray') for t,i,_ in m['textures']}); view_water.PSW=''.join('static const float4 Wave%d=float4(%g,%g,%g,%g);\n'%(i,q[0]*storm,*q[1:]) for i,q in enumerate(lakes))+'static const float4 LakeEye=0;'+''.join('static const float4 %s=-1;'%h for h in HULL)+view_water.PSW.replace('VO o=vert(id,inst,0);','VO o=vert(id,inst,0);float3 WP=(o.wr+U[8].xyz)*float3(100,-100,100),WR=o.wr*float3(100,-100,100);')
            S.draw(out+('_film.jpg' if S is A else '.jpg'),eye,yaw,pitch,fov,640,360,size=min(r*1.1,80.) if v is None else 40.,centre=c if v is None else np.array(eye)+[0,0,-1],near=near,now=12.3)
            if S is Z: view.own,q,view_water.PSW=keep; water_hl.PIC.update(q)
        a,b=[np.asarray(I.open(out+e).convert('RGB'),float) for e in('_film.jpg','.jpg')]; print('%-30s mean difference %.3f of 255, share of points that differ by more than 8: %.4f'%(names,abs(a-b).mean(),(abs(a-b).max(2)>8).mean()),flush=True)
if __name__=='__main__':
    a=sys.argv[1:]+['']
    if a[0]=='make': make('fresh' in a,'all' in a)
    elif a[0]=='check': sys.exit(0 if check() else 1)
    elif a[0]=='prove': prove(*a[1:-1])
    elif a[0]=='draw': draw(*a[1:-1])
    elif a[0]=='sky': see_sky(*a[1:-1])
    else: sys.exit(__doc__)
