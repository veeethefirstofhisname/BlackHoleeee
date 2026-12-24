"""living eyes: natural rims of the lids instead of the painted make-up in the skin pictures (assets/eyeskin, see lidpaint.py), the white of the eye as bright and moist as real ones, a clear cornea that mirrors the light of the windows, finer lashes.
Changes only colours of the face around the eyes, the eyeballs and the lashes, never the figure"""
import os,numpy as np
from mats import *
def eye_new(col,p,white=1.36,wet=.14,mirror=1.):
    m,t=material('eyes_'+col); im=t('TexImage'); im.image=bpy.data.images.load(p,check_existing=True); im.interpolation='Cubic'; c=im.outputs[0]; h=t('SeparateColor',{0:c}); lum=t.math('MAXIMUM',h.outputs[0],h.outputs[2])
    w=t.ramp(lum,[(.30,0),(.44,1)]); c=t.mix(w,t.mix(1,c,(1.16,1.16,1.16),'MULTIPLY'),t.mix(1,c,(white*1.01,white,white*.99),'MULTIPLY'))                   # iris a little clearer, the white brighter
    a=t('BsdfPrincipled',{'Base Color':c,'Roughness':wet,'Specular IOR Level':t.math('MULTIPLY',w,.40),'Subsurface Weight':.25,'Subsurface Radius':(1,.45,.32),'Subsurface Scale':.0012})
    clear=t('MixShader',{0:t.math('MULTIPLY',t('Fresnel',{0:1.376}).outputs[0],mirror,clamp=True),1:t('BsdfTransparent',{'Color':(1,1,1,1)}),2:t('BsdfGlossy',{'Color':(1,1,1,1),'Roughness':.02})}); t.surf(t('MixShader',{0:im.outputs[1],1:clear,2:a})); return m
def living(c,lash=1.,low=.5,lids=.45,**k):
    n=[0,0,0]
    for o in list(c.all_objects):
        if o.type!='MESH': continue
        base=o.name.split('.')[0]
        if 'high-poly' in o.name:
            for i,q in enumerate(o.data.materials):
                if q and q.name.startswith('eye_'): o.data.materials[i]=eye_new(q.name[4:].split('.')[0],bpy.path.abspath([d.image.filepath for d in q.node_tree.nodes if d.type=='TEX_IMAGE' and d.image][0]),**k); n[0]+=1
        elif 'eyelash' in o.name and o.data.materials and o.data.materials[0] and not o.data.materials[0].get('fine'):
            M=np.array(o.matrix_world); v=np.empty(len(o.data.vertices)*3,np.float32); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]; lo=np.zeros(len(v),np.float32); half=v[:,0]>v[:,0].mean()
            for g in(half,~half): lo[g]=v[g,2]<(np.percentile(v[g,2],97)+np.percentile(v[g,2],3))/2                                                 # the lashes below the eye: fewer and finer than above
            A=o.data.attributes.get('low') or o.data.attributes.new('low','FLOAT','POINT'); A.data.foreach_set('value',lo)
            for q in o.data.materials:
                q['fine']=1; T=q.node_tree; pr=[d for d in T.nodes if d.type=='BSDF_PRINCIPLED'][0]; src=pr.inputs['Alpha'].links[0].from_socket; at=T.nodes.new('ShaderNodeAttribute'); at.attribute_name='low'; r=T.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value=lash; r.inputs['To Max'].default_value=lash*low; T.links.new(at.outputs['Fac'],r.inputs['Value']); u=T.nodes.new('ShaderNodeMath'); u.operation='MULTIPLY'; T.links.new(src,u.inputs[0]); T.links.new(r.outputs['Result'],u.inputs[1]); T.links.new(u.outputs[0],pr.inputs['Alpha']); n[1]+=1
        elif '_skin' in o.name and o.data.materials and o.data.materials[0] and not o.data.materials[0].get('fine'):
            q=o.data.materials[0]; q['fine']=1
            for d in q.node_tree.nodes:
                if d.type!='TEX_IMAGE' or not d.image: continue
                f=ROOT+'assets/eyeskin/'+os.path.basename(bpy.path.abspath(d.image.filepath))
                if os.path.exists(f): d.image=bpy.data.images.load(f,check_existing=True); n[2]+=1
                if 'zones.png' in d.image.filepath:
                    for l in d.outputs[0].links:
                        if l.to_node.type=='SEPARATE_COLOR':
                            for g in l.to_node.outputs[2].links:
                                if g.to_node.type=='MATH' and not g.to_node.inputs[1].is_linked: g.to_node.inputs[1].default_value*=lids
    return n
