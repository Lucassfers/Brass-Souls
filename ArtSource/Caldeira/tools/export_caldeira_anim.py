"""Export the edited armature action, without the boiler or scene props.
blender.exe -b ArtSource/Caldeira/Activate_Caldeira_Da_Ordem_01.blend --python-exit-code 1 --python ArtSource/Caldeira/tools/export_caldeira_anim.py
"""
from pathlib import Path
from array import array
import bpy
from io_scene_fbx import parse_fbx, encode_bin

ROOT = Path(__file__).resolve().parents[3]
NAME = 'Activate_Caldeira_Da_Ordem_01'
OUT = ROOT / 'Assets/Art/Animations/Humanoid/_Core/Interaction' / (NAME + '.fbx')

def flatten_wrapper():
    """Fold Blender's static .01 wrapper into Root, preserving animated units.
    Synty's avatar requires Root directly below the imported asset root.
    """
    document, version = parse_fbx.parse(str(OUT))
    records = next(e for e in document.elems if e.id == b'Objects')
    connections = next(e for e in document.elems if e.id == b'Connections')
    models = {e.props[1].split(b'\x00')[0]: e for e in records.elems if e.id == b'Model'}
    wrapper, root = models[b'ModularCharacters'], models[b'Root']
    wrapper_id, root_id = wrapper.props[0], root.props[0]
    props = next(e for e in wrapper.elems if e.id == b'Properties70')
    values = {p.props[0]: p.props[-3:] for p in props.elems}
    assert max(abs(v) for v in values[b'Lcl Translation']) < 1e-6
    assert max(abs(v) for v in values[b'Lcl Rotation']) < 1e-5
    scale = values[b'Lcl Scaling'][0]
    assert max(abs(v-scale) for v in values[b'Lcl Scaling']) < 1e-7
    for p in next(e for e in root.elems if e.id == b'Properties70').elems:
        if p.props[0] in (b'Lcl Translation', b'Lcl Scaling'):
            p.props[-3:] = [v*scale for v in p.props[-3:]]
    nodes = {e.props[1] for e in connections.elems if e.props[0] == b'OP' and e.props[2] == root_id and e.props[3] in (b'Lcl Translation', b'Lcl Scaling')}
    curves = {e.props[1] for e in connections.elems if e.props[0] == b'OP' and e.props[2] in nodes}
    for record in records.elems:
        if record.id == b'AnimationCurve' and record.props[0] in curves:
            for prop in record.elems:
                if prop.id == b'KeyValueFloat':
                    prop.props[0] = array('f', (v*scale for v in prop.props[0]))
    for connection in connections.elems:
        if connection.props[:3] == [b'OO', root_id, wrapper_id]:
            connection.props[2] = 0
    connections.elems[:] = [e for e in connections.elems if wrapper_id not in e.props[1:3]]
    records.elems[:] = [e for e in records.elems if e is not wrapper]
    def writable(element):
        out = encode_bin.FBXElem(element.id)
        methods = {'Y':'int16', 'C':'char', 'B':'bool', 'Z':'int8', 'I':'int32', 'L':'int64', 'F':'float32', 'D':'float64', 'S':'string', 'R':'bytes', 'f':'float32_array', 'd':'float64_array', 'i':'int32_array', 'l':'int64_array', 'b':'bool_array', 'c':'byte_array'}
        for kind, value in zip(element.props_type, element.props):
            getattr(out, 'add_' + methods[chr(kind)])(value)
        out.elems = [writable(e) for e in element.elems]
        return out
    encode_bin.write(str(OUT), writable(document), version)

def export():
    if not bpy.data.filepath:
        bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'ArtSource/Caldeira' / (NAME + '.blend')))
    scene = bpy.context.scene
    arm = bpy.data.objects['Personagem_Synty']
    # Match the source avatar's root wrapper; no mesh is needed for animation.
    arm.name = 'ModularCharacters'
    assert arm.animation_data and arm.animation_data.action, 'Select the edited action on the armature'
    # Só os ossos originais (deform) vão para o FBX; controles do rig ficam no .blend.
    originais = [b for b in arm.data.bones if not b.name.startswith(('CTRL_', 'FK_', 'IK_', 'MCH_', 'RES_', 'H_', 'Polo_'))]
    assert len(originais) == 63 and all(b.use_deform for b in originais), 'ossos originais devem ser deform'
    assert not any(b.use_deform for b in arm.data.bones if b not in originais), 'controle marcado como deform'
    scene.render.fps = 30
    scene.frame_start = 0  # fim = o da cena (a v2 tem 0..136)
    scene.frame_set(0)
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')   # o .blend pode ter sido salvo em Pose Mode
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.export_scene.fbx(filepath=str(OUT), use_selection=True, object_types={'ARMATURE', 'MESH'},
        global_scale=1, apply_unit_scale=True, apply_scale_options='FBX_SCALE_ALL',
        axis_forward='-Z', axis_up='Y', use_space_transform=True, bake_space_transform=False,
        add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X',
        use_armature_deform_only=True, armature_nodetype='NULL',
        bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True,
        bake_anim_step=1, bake_anim_simplify_factor=0, use_mesh_modifiers=False,
        path_mode='STRIP', embed_textures=False)
    flatten_wrapper()
    assert OUT.is_file() and OUT.stat().st_size > 1000
    print('EXPORT OK', OUT, f'root_motion=Root frames=0..{scene.frame_end} fps=30', flush=True)

if __name__ == '__main__':
    export()
