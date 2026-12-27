import sys; sys.dont_write_bytecode=True; sys.path.insert(0,'/tmp/claude-0/s/952884577171/scratchpad/b3d/game/tool'); from view import *
which=sys.argv[1]; O='/tmp/claude-0/s/952884577171/scratchpad/b3d/game/look/'; os.makedirs(O,exist_ok=True); S=Scene()
if which=='loco': S.add('loco'); S.add('loco_glass'); S.draw(O+'loco.jpg',(-7.5,13.,2.6),148.,-3.,46.,sun=(250.,38.),size=14.,centre=(0,0,2),ss=2)
if which=='chalet': S.add('chalet_a'); S.add('chalet_a_glass'); S.draw(O+'chalet.jpg',(-8.5,-15.5,2.2),28.,8.,58.,sun=(215.,40.),size=16.,centre=(0,0,4),ss=2)
if which=='car': S.add('coupe_blue'); S.add('coupe_blue_glass'); S.draw(O+'car.jpg',(-3.4,4.6,1.5),143.,-8.,48.,sun=(250.,45.),size=6.,centre=(0,0,1),ss=2)
if which=='coach': S.add('coach'); S.add('coach_glass'); S.draw(O+'coach.jpg',(-.36,6.2,2.52),165.,-8.,76.,sun=(200.,35.),size=14.,centre=(0,0,2),ss=2)
if which=='bridge':
    for n in [f[:-4] for f in os.listdir(T+'pkg') if f.startswith(('stones_','mortar','track_','railing','rock_face','rock_cut','portal'))]: S.add(n)
    S.draw(O+'bridge.jpg',(3.,7.,299.2),-4.,-12.6,70.,sun=(148.,36.),size=130.,centre=(30,90,270))
if which=='stone':
    for n in [f[:-4] for f in os.listdir(T+'pkg') if f.startswith(('stones_','mortar','track_','railing','rock_face','rock_cut','portal'))]: S.add(n)
    J=json.load(open(T+'look/q_via.json'))['cams'][1][1:]; S.draw(O+'stone.jpg',J[:3],J[3],J[4],60.,sun=(250.,30.),size=30.,centre=J[:3],ss=2,near=.02)
