"""what lies on the way of the talks: the prints of rubber boots on the slip of the boathouse (up to the gate and back to the water) and the wet rope beside them, both there after the telephone has rung (chapter 4, talk c4_rope).
The prints are thin sheets on the planks, drawn by st_along_pics.py"""
import sys; sys.path.insert(0,__file__.rsplit('/',1)[0]); from st_lib import *
O=(96.,4247.5,0.); TX=B+'assets/tx/st_along_boots.png'          # the frame of the boathouse
slip=lambda y: np.interp(y,[-13.6,-5.6,1.5,9.],[-1.18,.42,1.0,1.0])                    # upper side of the planks (st_boathouse_shell.py)
# right (metres), ahead (metres, the gate stands at -5.65, the water ends at about -7.7), direction (degrees to the right of the way up), which of the four prints
STEPS=[(.62,-7.62,4,0),(.40,-7.02,-5,1),(.66,-6.44,7,0),(.42,-5.99,-4,1),(.71,-5.93,9,2),          # up, and he stands before the gate
       (.33,-6.62,176,2),(.12,-7.10,186,3),(.35,-7.66,174,0)]                                       # and down again
def clay():
    m,t=material('al_clay'); uv=t('UVMap',uv_map='UVMap').outputs[0]; i=t('TexImage',{0:uv}); i.image=bpy.data.images.load(TX,check_existing=True); i.image.colorspace_settings.name='Non-Color'; q=t('SeparateColor',{0:i.outputs[0]})
    c=t.mix(q.outputs[1],(.085,.064,.040,1.),(.250,.195,.125,1.)); r=t.math('SUBTRACT',.80,t.math('MULTIPLY',q.outputs[2],.45)); t.surf(t('BsdfPrincipled',{'Base Color':c,'Roughness':r,'Specular IOR Level':.45,'Alpha':q.outputs[0]})); return m
def build():
    r=subprocess.run([B+'venv/bin/python','-W','ignore',H+'st_along_pics.py',TX],capture_output=True,text=True); print(r.stdout[-300:],r.stderr[-300:]); c=model('along_boots'); mat=clay(); V,F,U=[],[],[]
    for x,y,turn,k in STEPS:
        a=math.radians(turn); n=len(V); ax,ay=np.array([math.cos(a),-math.sin(a)]),np.array([math.sin(a),math.cos(a)])          # right and ahead of the boot, seen from above
        for j in range(5):
            for i in range(2): p=np.array([x,y])+ax*(i-.5)*.18+ay*(j/4-.5)*.36; V.append((p[0],p[1],float(slip(p[1]))+.0025)); U.append(((k+i)/4,j/4))
        F+=[(n+2*j,n+2*j+1,n+2*j+3,n+2*j+2) for j in range(4)]
    me=bpy.data.meshes.new('along_boots'); me.from_pydata(V,[],F); u=me.uv_layers.new(name='UVMap'); u.data.foreach_set('uv',np.array([U[l.vertex_index] for l in me.loops]).ravel()); me.materials.append(mat); me.shade_smooth(); o=bpy.data.objects.new('along_boots',me); c.objects.link(o)
def place(b):
    b.model('along_boots','thing'); b.thing('boathouse_boots','along_boots',at(*O),shown='used boathouse_phone')
    b.thing('slip_rope','quay_coil_0',at(95.48,4241.12,.27,11.3,0.,40.),shown='used boathouse_phone'); b.J['models'].pop('story/quay_coil_0',None)          # the rope is a model of the quay
    b.slots(both=['al_clay']); b.J['pictures'].update({'st_along_boots':'prints of rubber boots in clay, drawn for the game'})
run('along',build,place)
