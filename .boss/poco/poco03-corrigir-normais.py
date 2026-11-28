"""Aplica ao primeiro build a correcao de normais adicionada durante a geracao.
O gerador definitivo ja aplica esta mesma correcao antes de finish_model.
Nao altera vertices, materiais ou RNG.
"""
from pathlib import Path
import bpy, math
ROOT=Path(__file__).resolve().parents[2]
path=ROOT/'Assets/Art/Models/Vilarejo/Fonte~/_poco_build/SM_Poco.fbx'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(path),use_anim=False)
root=bpy.data.objects['SM_Poco']
fixed=0
for face in root.data.polygons:
    points=[root.matrix_world @ root.data.vertices[v].co for v in face.vertices]
    if root.data.materials[face.material_index].name!='M_Vil_PedraEscura': continue
    if max(p.z for p in points)-min(p.z for p in points)<.5: continue
    if not all(abs(math.hypot(p.x,p.y)-.85/math.cos(math.pi/16))<1e-5 for p in points): continue
    if face.normal.x*face.center.x+face.normal.y*face.center.y>0:
        face.flip(); fixed+=1
root.data.update()
assert fixed in (0,16), fixed
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.objects.active=root
# O gerador exporta com transforms aplicados. Reaplicar apos importar evita
# um transform de eixo FBX extra, que quebraria os overrides de rotacao da cena.
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,apply_unit_scale=True,
    apply_scale_options='FBX_SCALE_ALL',axis_forward='-Z',axis_up='Y',
    bake_space_transform=True,object_types={'MESH','EMPTY'},use_custom_props=True,
    mesh_smooth_type='FACE',use_mesh_modifiers=True,add_leaf_bones=False)
print('INNER NORMALS CORRECTED',fixed)
