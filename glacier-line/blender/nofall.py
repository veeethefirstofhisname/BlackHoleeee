# the rock behind the waterfall: the water casts its shadow and its light, but the camera does not see it
for o in [o for o in bpy.context.scene.objects if o.name.split('.')[0] in('fall','mist')]: o.visible_camera=False; print('behind the water:',o.name)
