"""Rebuild both targets with their original RNG states; retain verified other meshes."""
import ast, bpy, bmesh, hashlib, json, math, os, pickle, re, sys
from collections import defaultdict
from mathutils import Vector

HERE=os.path.dirname(os.path.abspath(__file__))
ROOT=os.path.dirname(os.path.dirname(HERE))
OUT=os.path.join(ROOT,'Assets/Art/Models/Vilarejo')
TARGETS=('SM_Casa_Grande','SM_Casa_Grande_Destruida')
module=ast.parse(open(os.path.join(HERE,'verificar.py'),encoding='utf-8').read())
module.body=[n for n in module.body if isinstance(n,ast.FunctionDef) and n.name in ('cross','signed_area','overlap','audit','fingerprint')]
exec(compile(module,'verificar.py','exec'))
path=os.path.join(OUT,'Fonte~/gerar_vilarejo.py')
source=open(path,encoding='utf-8').read()
marker='# ---------------------------------------------------------------- organizar, salvar e exportar'
build,export=source.split(marker,1)
definitions=build.split('for _ruin in (False, True):')[0]
sys.argv=[__file__,'--',OUT,'--so',','.join(TARGETS),'--render',HERE]
ns={'__name__':'__main__','__file__':path}
exec(compile(definitions,path,'exec'),ns)
for ruin in (False,True):
    with open(os.path.join(HERE,'rng_'+str(ruin)+'.pickle'),'rb') as f:
        ns['random'].setstate(pickle.load(f))
    ns['build_casa_grande'](ruin)
    result=audit(ns['MODELS'][-1])
    with open(os.path.join(HERE,ns['MODELS'][-1].name+'_final.json'),'w') as f:
        json.dump(result,f,indent=2)
    bpy.data.libraries.write(os.path.join(HERE,ns['MODELS'][-1].name+'_final.blend'),
                             set([ns['MODELS'][-1]]+list(ns['MODELS'][-1].children)))
    assert result['boundary_m2']<1e-7,result

current_scene=bpy.context.scene
checkpoint=os.path.join(HERE,'checkpoint.blend')
with bpy.data.libraries.load(checkpoint,link=False) as (data_from,data_to):
    data_to.scenes=list(data_from.scenes)
cached_scene=data_to.scenes[0]
loaded_roots=[o for o in cached_scene.objects if o.type=='MESH' and o.name.startswith('SM_') and not o.parent]
for root in loaded_roots:
    name=re.sub(r'\.\d{3}$','',root.name)
    group=[root]+list(root.children_recursive)
    if name in TARGETS:
        for o in reversed(group):
            bpy.data.objects.remove(o,do_unlink=True)
        continue
    for o in group:
        current_scene.collection.objects.link(o)
        if o.type=='MESH':
            for i,mat in enumerate(o.data.materials):
                if mat:
                    canonical=re.sub(r'\.\d{3}$','',mat.name)
                    if canonical in bpy.data.materials:
                        o.data.materials[i]=bpy.data.materials[canonical]
    root.location=(0,0,0)
    ns['MODELS'].append(root)
    if root.name.startswith('SM_Estrada_'):
        ns['EXPORT_SUB'][root.name]='Estrada'
bpy.data.scenes.remove(cached_scene)
bpy.context.view_layer.update()
report={'overlap':{o.name:audit(o) for o in ns['MODELS'] if o.name in TARGETS},
        'fingerprints':{o.name:fingerprint(o) for o in ns['MODELS']}}
before=json.load(open(os.path.join(HERE,'verificacao_antes.json')))
changed=[name for name,digest in report['fingerprints'].items() if name not in TARGETS and digest!=before['fingerprints'][name]]
print('OTHER_MODELS_CHANGED',changed,flush=True)
with open(os.path.join(HERE,'verificacao_depois.json'),'w') as f:
    json.dump(report,f,indent=2)
assert not changed,changed
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE,'final_antes_export.blend'))
exec(compile(marker+export,path,'exec'),ns)
