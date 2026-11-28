import bpy, sys, json
from pathlib import Path

root = Path(sys.argv[sys.argv.index('--') + 1])
names = ['SM_Casa_Pequena', 'SM_Casa_Pequena_Destruida', 'SM_Casa_Grande', 'SM_Casa_Grande_Destruida', 'SM_Casa_Roda_Dagua', 'SM_Casa_Roda_Dagua_Destruida', 'SM_Floreira']
counts = {}
for group, folder in [('antes', root), ('depois', root / 'Fonte~/_det_build/depois')]:
    counts[group] = {}
    for name in names:
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete(use_global=False)
        bpy.ops.import_scene.fbx(filepath=str(folder / (name + '.fbx')))
        total = 0
        for obj in bpy.context.scene.objects:
            if obj.type == 'MESH':
                obj.data.calc_loop_triangles()
                total += len(obj.data.loop_triangles)
        counts[group][name] = total
print('TRIRESULT', json.dumps(counts))
