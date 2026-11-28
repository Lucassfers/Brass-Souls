import bpy, os
root = r'D:\Programacao\BrassSouls\Assets\Art\Models\Vilarejo'
names = ['SM_Casa_Pequena', 'SM_Casa_Grande', 'SM_Casa_Roda_Dagua', 'SM_Casa_Pequena_Destruida', 'SM_Casa_Grande_Destruida', 'SM_Casa_Roda_Dagua_Destruida']
for name in names:
    counts = []
    for folder in [root, os.path.join(root, 'Fonte~', '_det_build')]:
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete(use_global=False)
        bpy.ops.import_scene.fbx(filepath=os.path.join(folder, name + '.fbx'))
        total = 0
        for obj in bpy.context.scene.objects:
            if obj.type == 'MESH':
                obj.data.calc_loop_triangles()
                total += len(obj.data.loop_triangles)
        counts.append(total)
    print('TRICOUNT', name, *counts, flush=True)
