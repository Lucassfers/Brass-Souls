import bpy
from pathlib import Path
path=Path(__file__).with_name('antes-SM_Casa_Roda_Dagua.fbx')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(path),use_anim=False)
root=bpy.data.objects['SM_Casa_Roda_Dagua']
print('ROOT_MATRIX',root.matrix_world)
for obj in root.children:
    if obj.name.endswith('_Giratorio'):
        print('WHEEL_PIVOT',tuple(obj.location),tuple(obj.matrix_world.translation))
