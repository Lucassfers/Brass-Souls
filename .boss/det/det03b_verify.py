"""Geometry/FBX inspection only. No render or Unity access."""
import ast
import bpy
import json
import math
import sys
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
DET = ROOT / '.boss/det'
ASSETS = ROOT / 'Assets/Art/Models/Vilarejo'
BUILD = Path(sys.argv[sys.argv.index('--') + 1])
NAMES = ['SM_Casa_Pequena', 'SM_Casa_Pequena_Destruida', 'SM_Casa_Grande',
         'SM_Casa_Grande_Destruida', 'SM_Casa_Roda_Dagua',
         'SM_Casa_Roda_Dagua_Destruida', 'SM_Floreira']
source = (ASSETS / 'Fonte~/gerar_vilarejo.py').read_text(encoding='utf-8')
previous = (DET / 'det03_antes.py').read_text(encoding='utf-8')

def tree_function(text, name):
    return next(n for n in ast.parse(text).body if isinstance(n, ast.FunctionDef) and n.name == name)

for name in ['ivy', '_open']:
    assert ast.dump(tree_function(source, name)) == ast.dump(tree_function(previous, name)), name
for name in ['window', 'door_at']:
    def open_calls(text):
        return [ast.dump(n) for n in ast.walk(tree_function(text, name))
                if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == '_open']
    assert open_calls(source) == open_calls(previous), name

result = {'passed': False, 'preserved': ['ivy', '_open', 'opening boxes'], 'models': {}}

# Exercise the real helpers before assembly, including rotated wall planters.
ns = {'__name__': '__audit__'}
exec(compile(source.split('# ================================================================= MODELOS')[0], '<generator helpers>', 'exec'), ns)
original_uv = ns['uv_box']
uv_checks = []
def checked_uv(obj, tile_m):
    original_uv(obj, tile_m)
    me = obj.data
    for face in me.polygons:
        axis = max(range(3), key=lambda i: abs(face.normal[i]))
        projection = ((1, 2), (0, 2), (0, 1))[axis]
        for li in face.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            expected = Vector((v[projection[0]], v[projection[1]])) / tile_m
            assert (me.uv_layers.active.data[li].uv - expected).length < 1e-5
    uv_checks.append({'material': me.materials[0].name, 'tile_m': tile_m, 'faces': len(me.polygons)})
    return obj
ns['uv_box'] = checked_uv
state = ns['random'].getstate()
ns['planter']((3, 4, 2), 1.2, .35, .28, 90, wall=True)
assert state == ns['random'].getstate(), 'Planter changed global RNG'
assert len([c for c in uv_checks if c['material'] == 'M_Vil_TerraVaso']) == 1
assert all(c['tile_m'] == (.4 if c['material'] == 'M_Vil_TerraVaso' else .5) for c in uv_checks)
result['helper_uv_checks'] = uv_checks

def mesh_info(obj):
    me = obj.data
    me.calc_loop_triangles()
    info = {'tris': len(me.loop_triangles), 'custom_normals': me.has_custom_normals,
            'colors': list(me.color_attributes.keys()), 'materials': [m.name for m in me.materials if m]}
    if obj.name.endswith('_FolhasVaso'):
        assert me.has_custom_normals, obj.name
        attr = me.color_attributes.get('LumpOcclusion')
        assert attr and attr.domain == 'CORNER' and len(attr.data) == len(me.loops), obj.name
        values = [v.color[0] for v in attr.data]
        assert min(values) < .8 and max(values) > .99, obj.name
        info['occlusion_range'] = [min(values), max(values)]
        differing = sum((me.corner_normals[li].vector - face.normal).length > .05
                        for face in me.polygons for li in face.loop_indices)
        assert differing > len(me.loops) * .2, (obj.name, differing)
        info['custom_shaded_corners'] = differing
    return info

# Check final Blender meshes before FBX roundtrip.
bpy.ops.wm.open_mainfile(filepath=str(BUILD / 'Fonte~/Vilarejo_Steampunk.blend'))
result['blend_foliage'] = {n: mesh_info(bpy.data.objects[n + '_FolhasVaso']) for n in NAMES}

def uv_scale(obj):
    me = obj.data
    uv = me.uv_layers.active
    stats = {'wood_edges': 0, 'wood_good': 0, 'soil_edges': 0, 'soil_good': 0}
    for face in me.polygons:
        mat = me.materials[face.material_index].name
        if mat not in ('M_Vil_MadeiraVaso', 'M_Vil_TerraVaso'):
            continue
        assert uv, (obj.name, mat)
        # Ignore small bevel strips; broad board faces retain metric projection.
        if mat == 'M_Vil_MadeiraVaso' and face.area < .001:
            continue
        indices = list(face.loop_indices)
        for a, b in zip(indices, indices[1:] + indices[:1]):
            p = obj.matrix_world @ me.vertices[me.loops[a].vertex_index].co
            q = obj.matrix_world @ me.vertices[me.loops[b].vertex_index].co
            duv = (uv.data[a].uv - uv.data[b].uv).length
            if mat == 'M_Vil_TerraVaso':
                length = Vector((p.x-q.x, p.y-q.y)).length
                key, expected = 'soil', .4
            else:
                length = (p-q).length
                key, expected = 'wood', .5
            if length < .04 or duv < 1e-6:
                continue
            stats[key + '_edges'] += 1
            stats[key + '_good'] += abs(length / duv - expected) < .004
    return stats

for group, folder in [('before', ASSETS), ('after', BUILD)]:
    for name in NAMES:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(folder / (name + '.fbx')), use_custom_normals=True)
        meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        objects = {o.name: mesh_info(o) for o in meshes}
        info = {'tris': sum(v['tris'] for v in objects.values()), 'objects': objects,
                'materials': sorted({m.name for o in meshes for m in o.data.materials if m})}
        if group == 'after':
            leaf = bpy.data.objects.get(name + '_FolhasVaso')
            assert leaf and leaf.parent and leaf.parent.name == name, name
            total = {k: 0 for k in ['wood_edges', 'wood_good', 'soil_edges', 'soil_good']}
            for obj in meshes:
                for k, v in uv_scale(obj).items():
                    total[k] += v
            for key in ['wood', 'soil']:
                assert total[key + '_edges'] > 20, (name, total)
                assert total[key + '_good'] / total[key + '_edges'] > .95, (name, total)
            info['metric_uv'] = total
        result['models'].setdefault(name, {})[group] = info
        print(group, name, info['tris'], flush=True)

result['passed'] = True
(DET / 'det03b-verification.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
print('VERIFICATION PASSED', flush=True)
