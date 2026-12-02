import ast, bpy, bmesh, hashlib, json, math, os
from collections import defaultdict
from mathutils import Vector

HERE=os.path.dirname(os.path.abspath(__file__))
module=ast.parse(open(os.path.join(HERE,'verificar.py'),encoding='utf-8').read())
module.body=[n for n in module.body if isinstance(n,ast.FunctionDef) and n.name in ('cross','signed_area','overlap','audit','fingerprint')]
exec(compile(module,'verificar.py','exec'))
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE,'original.blend'))
models=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('SM_') and not o.parent]
for o in models:
    o.location=(0,0,0)
bpy.context.view_layer.update()
report={'overlap':json.load(open(os.path.join(HERE,'areas_antes.json'))),
        'fingerprints':{o.name:fingerprint(o) for o in models}}
with open(os.path.join(HERE,'verificacao_antes.json'),'w') as f:
    json.dump(report,f,indent=2)
print('BASELINE_MODELS',len(models),flush=True)
