"""Resume export from audited target meshes without repeating their build."""
import os, time
HERE=os.path.dirname(os.path.abspath(__file__))
pipeline=open(os.path.join(HERE,'exportar_final.py'),encoding='utf-8').read()
pipeline=pipeline.replace("checkpoint.blend", "original.blend")
prefix=pipeline.split('for ruin in (False,True):')[0]
exec(compile(prefix,'exportar_final.py','exec'))
for name in TARGETS:
    with bpy.data.libraries.load(os.path.join(HERE,name+'_final.blend'),link=False) as (data_from,data_to):
        data_to.objects=list(data_from.objects)
    for o in data_to.objects:
        bpy.context.scene.collection.objects.link(o)
        if o.type=='MESH':
            for i,mat in enumerate(o.data.materials):
                if mat:
                    canonical=re.sub(r'\.\d{3}$','',mat.name)
                    if canonical in bpy.data.materials:
                        o.data.materials[i]=bpy.data.materials[canonical]
    root=next(o for o in data_to.objects if o.name==name)
    ns['MODELS'].append(root)
checkpoint=os.path.join(HERE,'checkpoint.blend')
for attempt in range(180):
    if os.path.exists(checkpoint):
        time.sleep(3)
        break
    time.sleep(1)
assert os.path.exists(checkpoint),'Waiting for complete comparison build'
tail='current_scene=bpy.context.scene'+pipeline.split('current_scene=bpy.context.scene',1)[1]
exec(compile(tail,'exportar_final.py','exec'))
