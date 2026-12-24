# the waterfall as a loop of 72 pictures (fallrun.py): the still strands go, falling ones come for every picture
import fallrun
OLD_=[o for o in s.objects if o.name.split('.')[0] in('fall','mist')]; MF_=OLD_[0].data.materials[0]; [setattr(o,'hide_render',True) for o in OLD_]; print('still strands off:',[o.name for o in OLD_]); FO_={}
def falls(f):
    for n,(P,R_,A_) in(('fallrun',fallrun.water(int(f))),('sprayrun',fallrun.spray(int(f)))):
        d=bpy.data.hair_curves.new(n); d.add_curves([P.shape[1]]*len(P)); d.points.foreach_set('position',P.ravel()); d.points.foreach_set('radius',R_.ravel()); x=d.attributes.new('al','FLOAT','CURVE'); x.data.foreach_set('value',A_); d.materials.append(MF_)
        if n not in FO_: o=FO_[n]=bpy.data.objects.new(n,d); s.collection.objects.link(o)
        else: q_=FO_[n].data; FO_[n].data=d; bpy.data.hair_curves.remove(q_)
falls(f0); UPD.append(falls)
W_=np.concatenate([fallrun.water(0)[0].reshape(-1,3),fallrun.spray(0)[0].reshape(-1,3)]); a_,b_=np.percentile(W_,.05,axis=0)-.3,np.percentile(W_,99.95,axis=0)+.3; E_=bpy.data.objects.new('fallbox',None); s.collection.objects.link(E_); MOV.append((E_,(lambda f:Matrix.Translation(tuple((a_+b_)/2))),((b_-a_)[0]/2,(b_-a_)[1]/2,-(b_-a_)[2]/2,(b_-a_)[2]/2)))
