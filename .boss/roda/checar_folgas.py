"""Blender -b --factory-startup --python checar_folgas.py -- arquivo.blend|pasta-FBX.
Vértices do mesh estático, no referencial Blender original. Águas e móveis excluídos.
"""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector

source=Path(sys.argv[sys.argv.index('--')+1])
names=['SM_Casa_Roda_Dagua','SM_Casa_Roda_Dagua_Destruida']
result={}
if source.suffix=='.blend':
    bpy.ops.wm.open_mainfile(filepath=str(source))
for name in names:
    if source.suffix!='.blend':
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(source/(name+'.fbx')),use_anim=False)
    root=bpy.data.objects[name]
    origin=root.matrix_world.translation.copy()
    wheel_bad=[]; pump_bad=[]
    # Root é o único mesh estático; raízes no .blend têm deslocamento de vitrine.
    for v in root.data.vertices:
        # O FBX usa Y-up local e o importador repõe Z-up via rotação da raiz.
        # Remover só o deslocamento da vitrine, preservando essa conversão de eixos.
        p=root.matrix_world @ v.co - origin
        r=math.hypot(p.y-.9,p.z-2.4)
        if -5.3-1e-5<=p.x<=-4.3+1e-5 and .45<=r<=2.27:
            wheel_bad.append(tuple(p))
        # Volante plano XZ, espessura .064; eixo/cubo estacionário r < .11 permitidos.
        r=math.hypot(p.x+3.45,p.z-.70)
        if abs(p.y-4.07)<=.052+1e-5 and .11<=r<=.40:
            pump_bad.append(tuple(p))
    result[name]={'roda':len(wheel_bad),'bomba':len(pump_bad),
                  'exemplos_roda':wheel_bad[:12],'exemplos_bomba':pump_bad[:12]}
    print(('OK' if not wheel_bad and not pump_bad else 'FALHA'),name,
          'roda:',len(wheel_bad),'bomba:',len(pump_bad),flush=True)
dest=Path(__file__).with_name('folgas-'+('blend' if source.suffix=='.blend' else 'fbx')+'.json')
dest.write_text(json.dumps(result,indent=2))
assert all(not r['roda'] and not r['bomba'] for r in result.values()), 'FALHA: interferência estática'
