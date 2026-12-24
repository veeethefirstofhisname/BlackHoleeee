# a layer close to the camera does not need the far mountains (they would only cost memory)
for o in list(bpy.context.scene.objects):
    if o.name.split('.')[0] in('alps','far','back'): m_=o.data; print('left out:',o.name,len(m_.vertices)); bpy.data.objects.remove(o); bpy.data.meshes.remove(m_)
