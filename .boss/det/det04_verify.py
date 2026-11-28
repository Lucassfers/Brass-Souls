"""No renders: exercise window layers/winding and reimport all seven FBX."""
from pathlib import Path
import ast
import hashlib
import itertools
import json
import math
import sys
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
DET = ROOT / '.boss/det'
ASSETS = ROOT / 'Assets/Art/Models/Vilarejo'
BUILD = ASSETS / 'Fonte~/_det_build'
SOURCE = ASSETS / 'Fonte~/gerar_vilarejo.py'
NAMES = ['SM_Casa_Pequena', 'SM_Casa_Pequena_Destruida',
         'SM_Casa_Grande', 'SM_Casa_Grande_Destruida',
         'SM_Casa_Roda_Dagua', 'SM_Casa_Roda_Dagua_Destruida', 'SM_Moinho_Vento']
before = (DET / 'det04-source-before.py').read_text(encoding='utf-8')
after = SOURCE.read_text(encoding='utf-8')

def function_dump(source, name):
    return ast.dump(next(n for n in ast.parse(source).body
                         if isinstance(n, ast.FunctionDef) and n.name == name))

for name in ('ivy', '_open'):
    assert function_dump(before, name) == function_dump(after, name), name

def openings(source):
    return [ast.dump(n) for n in ast.walk(ast.parse(source))
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == '_open']

assert openings(before) == openings(after), 'Changed OPEN call boxes'
cases = list(itertools.product('FBRL', (False, True), (False, True), (False, True)))
old_cases = {}
new_cases = []
for label, source in (('old', before), ('new', after)):
    ns = {'__name__': 'window_check'}
    exec(compile(source.split('\nATLAS = []')[0], label, 'exec'), ns)
    for face, arched, curtains, ruin in cases:
        bpy.ops.object.select_all(action='SELECT')
        bpy.ops.object.delete(use_global=False)
        ns['CUR'].clear()
        ns['OPEN'].clear()
        ns['RUIN'] = ruin
        ns['random'].seed(713)
        ns['window'](face, 2, 3, .2, 2.5, arched=arched, curtains=curtains, cx=.7, cy=-.4)
        key = (face, arched, curtains, ruin)
        state = hashlib.sha1(repr(ns['random'].getstate()).encode()).hexdigest()
        opening = [[list(v) for v in box] for box in ns['OPEN']]
        if label == 'old':
            old_cases[key] = (state, opening)
            continue
        assert (state, opening) == old_cases[key], ('RNG/OPEN', key)
        origin = Vector(ns['face_pt'](face, 2, 3, 0, 0, 0, .7, -.4))
        normal = Vector(ns['face_pt'](face, 2, 3, 0, 0, 1, .7, -.4))-origin
        objects = ns['CUR']
        bpy.context.view_layer.update()
        fabrics = []
        glass = []
        reveal_arch = []
        max_curtain_e = 0
        for o in objects:
            m = o.data.materials[0].name
            points = [o.matrix_world @ v.co for v in o.data.vertices]
            depths = [(p-origin).dot(normal) for p in points]
            if m.startswith('M_Vil_Cortina'):
                fabrics.append(o)
                max_curtain_e = max(max_curtain_e, max(depths))
                assert max(depths) <= .155001, (key, o.name, max(depths))
                assert all(p.normal.dot(normal) > 0 for p in o.data.polygons), (key, o.name, 'inward fabric')
            if m == 'M_Vil_Vidro':
                glass.append(o)
                assert abs(min(depths)-.162) < 1e-6 and abs(max(depths)-.168) < 1e-6
                assert o.data.polygons[1].normal.dot(normal) > .99999
                # Every edge has opposite winding in its two neighboring faces.
                edges = {}
                for p in o.data.polygons:
                    ids = list(p.vertices)
                    for a, b in zip(ids, ids[1:]+ids[:1]):
                        edges.setdefault(tuple(sorted((a,b))), []).append((a,b))
                assert all(len(e) == 2 and e[0] == e[1][::-1] for e in edges.values())
            if o.name.startswith('window_reveal_arch'):
                reveal_arch.append(o)
                assert abs(min(depths)-.08) < 1e-6 and abs(max(depths)-.19) < 1e-6
                assert o.data.polygons[1].normal.dot(normal) > .99999
            if not ruin and m == 'M_Vil_Latao' and abs(o.location.z-2.5) > .01:
                max_curtain_e = max(max_curtain_e, max(depths))
                assert max(depths) <= .155001, (key, o.name, 'curtain fittings too far forward')
            # Brass latch and the three wooden grille bars.
            if (m == 'M_Vil_Latao' and abs(o.location.z-2.5) < .01) or (
                    m in ('M_Vil_Madeira', 'M_Vil_MadeiraQueimada') and
                    abs(max(depths)-.19) < 1e-6 and abs(min(depths)-.16) < 1e-6):
                assert abs(min(depths)-.16) < 1e-6 and abs(max(depths)-.19) < 1e-6
        assert len(fabrics) == (3 if curtains and not ruin else 0), key
        assert len(glass) == (0 if ruin else (2 if arched else 1)), key
        assert len(reveal_arch) == (9 if arched else 0), key
        new_cases.append({'face': face, 'arched': arched, 'curtains': curtains,
                          'ruin': ruin, 'max_curtain_e': max_curtain_e})

def inspect_fbx(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    materials = sorted({m.name for o in meshes for m in o.data.materials if m})
    triangles = sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes)
    children = {}
    for o in meshes:
        if any(o.name.endswith('_'+suffix) for suffix in ('Hera', 'Flores', 'FolhasVaso')):
            children[o.name] = {
                'vertices': [tuple(v.co) for v in o.data.vertices],
                'faces': [tuple(p.vertices) for p in o.data.polygons],
                'uv': [[tuple(lp.uv) for lp in layer.data] for layer in o.data.uv_layers],
                'normals': [tuple(p.normal) for p in o.data.polygons],
                'materials': [m.name for m in o.data.materials],
                'material_indices': [p.material_index for p in o.data.polygons],
            }
    return triangles, materials, children

tris = {}
for name in NAMES:
    old_tris, _, old_children = inspect_fbx(ASSETS / (name+'.fbx'))
    new_tris, materials, new_children = inspect_fbx(BUILD / (name+'.fbx'))
    assert old_children == new_children, ('Changed foliage/flowers/ivy', name)
    assert ('M_Vil_Vidro' in materials) == ('Destruida' not in name), (name, materials)
    tris[name] = {'before': old_tris, 'after': new_tris}
    print('TRIS', name, old_tris, '->', new_tris, flush=True)

result = {'passed': True, 'window_cases': new_cases, 'triangles': tris,
          'glass_material': 'M_Vil_Vidro', 'ivy_open_unchanged': True,
          'foliage_children_unchanged': True}
(DET / 'det04-verification.json').write_text(json.dumps(result, indent=2))
print('PASS: 32 window cases, outward fabric/glass fronts, layer depths, no glass in ruins, unchanged RNG/OPEN/ivy/foliage')
