import ast, bpy, hashlib, json, math, re
from collections import Counter
from pathlib import Path
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
DET = ROOT / '.boss/det'
ART = ROOT / 'Assets/Art/Models/Vilarejo'
BUILD = ART / 'Fonte~/_det_build'
NAMES = ['SM_Casa_' + n + s for n in ('Pequena', 'Grande', 'Roda_Dagua') for s in ('', '_Destruida')] + ['SM_Moinho_Vento', 'SM_Floreira']
states = {v: re.findall(r'RANDSTATE (\S+) ([a-f0-9]{12})', (DET / ('det02-' + v + '.log')).read_text(encoding='utf-8'))
          for v in ('head', 'antes', 'depois')}
assert len(states['head']) == 27 and states['head'] == states['antes'] == states['depois'], states
source_hash = hashlib.sha256((ART / 'Fonte~/gerar_vilarejo.py').read_bytes()).hexdigest()
assert 'SOURCE_SHA256 ' + source_hash in (DET / 'det02-depois.log').read_text(encoding='utf-8'), 'Generator changed since build'
print('PASS RANDSTATE: 27/27 HEAD = antes = depois', flush=True)

old = ast.parse((DET / 'det02_antes.py').read_text(encoding='utf-8'))
new = ast.parse((ART / 'Fonte~/gerar_vilarejo.py').read_text(encoding='utf-8'))
for name in ('ivy', '_open'):
    a = next(n for n in old.body if isinstance(n, ast.FunctionDef) and n.name == name)
    b = next(n for n in new.body if isinstance(n, ast.FunctionDef) and n.name == name)
    assert ast.dump(a) == ast.dump(b), name
def calls(tree):
    return [ast.dump(n) for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == '_open']
assert calls(old) == calls(new), 'OPEN registration changed'
def ruin_door(tree):
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'door_at')
    return next(n for n in fn.body if isinstance(n, ast.If) and isinstance(n.test, ast.Name) and n.test.id == 'RUIN')
assert ast.dump(ruin_door(old)) == ast.dump(ruin_door(new))
print('PASS protected ivy(), _open(), OPEN calls and ruined door', flush=True)

tris, cards = {}, {}
for version, folder in (('antes', BUILD / 'fbx-antes'), ('depois', BUILD / 'depois'), ('head', BUILD / 'head')):
    for name in NAMES:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(folder / (name + '.fbx')))
        counts = {}
        for obj in bpy.context.scene.objects:
            if obj.type != 'MESH': continue
            me = obj.data; me.calc_loop_triangles()
            counts[obj.name] = len(me.loop_triangles)
            if version == 'depois' and obj.name.endswith(('_Hera', '_Flores')):
                assert me.uv_layers.active is not None, obj.name
                assert me.color_attributes.get('LumpOcclusion') is not None, obj.name
                assert me.has_custom_normals, obj.name
                assert all(math.isfinite(c) for v in me.vertices for c in v.co)
                assert all(0 <= c <= 1 for uv in me.uv_layers.active.data for c in uv.uv)
                if obj.name.endswith('_Flores'):
                    assert {m.name for m in me.materials} == {'M_Vil_Flores'}
                    cards[name] = len(me.loop_triangles) // 2
        tris.setdefault(name, {})[version] = dict(total=sum(counts.values()), meshes=counts)
        print('TRIS', version, name, sum(counts.values()), flush=True)
assert len(cards) == 7, cards
assert cards == {'SM_Casa_Pequena': 20, 'SM_Casa_Pequena_Destruida': 6,
                 'SM_Casa_Grande': 60, 'SM_Casa_Grande_Destruida': 18,
                 'SM_Casa_Roda_Dagua': 110, 'SM_Casa_Roda_Dagua_Destruida': 33, 'SM_Floreira': 20}, cards
print('PASS FBX: flower children, atlas UV, custom normals and LumpOcclusion', flush=True)

def load(version, name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    names = (name, name + '_Hera', name + '_Flores')
    with bpy.data.libraries.load(str(BUILD / version / 'Fonte~/Vilarejo_Steampunk.blend')) as (src, dst):
        dst.objects = [n for n in src.objects if n in names]
    for obj in dst.objects:
        bpy.context.collection.objects.link(obj)
    root = bpy.data.objects[name]; root.location = (0, 0, 0)
    bpy.context.view_layer.update()
    result = {}
    for obj in dst.objects:
        me = obj.data; me.calc_loop_triangles()
        matrix = root.matrix_world.inverted() @ obj.matrix_world
        label = 'ivy' if obj.name.endswith('_Hera') else ('flowers' if obj.name.endswith('_Flores') else 'static')
        result[label] = [[tuple(matrix @ me.vertices[i].co) for i in tri.vertices] for tri in me.loop_triangles]
        if label == 'ivy':
            result['ivy_cards'] = Counter(tuple(sorted(
                (tuple(round(c, 5) for c in matrix @ me.vertices[me.loops[i].vertex_index].co),
                 tuple(round(c, 5) for c in me.uv_layers.active.data[i].uv),
                 tuple(round(c, 4) for c in me.corner_normals[i].vector),
                 tuple(round(c, 5) for c in me.color_attributes['LumpOcclusion'].data[i].color))
                for i in p.loop_indices)) for p in me.polygons)
        if name == 'SM_Casa_Grande' and label == 'static':
            result['internal_copper'] = sum(
                all(-2.75 < (matrix @ me.vertices[i].co).x < -2.5 and
                    -2.4 < (matrix @ me.vertices[i].co).y < 3.6 and
                    0 < (matrix @ me.vertices[i].co).z < 3.05 for i in tri.vertices)
                for tri in me.loop_triangles if me.materials[tri.material_index].name == 'M_Vil_Cobre')
    return result

def key(tri):
    return tuple(sorted(tuple(round(c, 5) for c in v) for v in tri))
def tree(tris):
    return BVHTree.FromPolygons([v for t in tris for v in t],
                               [tuple(range(3*i, 3*i+3)) for i in range(len(tris))], all_triangles=True)

ivy_report, contacts = {}, {}
for name in NAMES[:6]:
    before, after = load('antes', name), load('depois', name)
    if 'ivy_cards' in before:
        missing = before['ivy_cards'] - after['ivy_cards']
        assert not missing, (name, 'Existing ivy cards moved', len(missing))
        ivy_report[name] = sum(before['ivy_cards'].values())
    if name.endswith('_Destruida'):
        continue
    existing = {key(t) for t in before['static']}
    added = [t for t in after['static'] if key(t) not in existing]
    added_leaves = Counter(key(t) for t in after.get('ivy', [])) - Counter(key(t) for t in before.get('ivy', []))
    new_leaves = [list(t) for t in added_leaves.elements()] + after.get('flowers', [])
    protected = before.get('ivy', [])
    hits = tree(added).overlap(tree(protected)) if protected and added else []
    leaf_hits = tree(new_leaves).overlap(tree(protected)) if protected and new_leaves else []
    contacts[name] = dict(static_vs_existing_ivy=len(hits), plants_vs_existing_ivy=len(leaf_hits),
                          contact_centers=[tuple(round(sum(v[i] for v in added[a])/3, 4) for i in range(3)) for a, _ in hits])
    if name == 'SM_Casa_Grande':
        assert before['internal_copper'] > 0 and after['internal_copper'] == 0
    print('CONTACTS', name, contacts[name], flush=True)
(DET / 'det02-contatos.json').write_text(json.dumps(contacts, indent=2), encoding='utf-8')
assert all(v['static_vs_existing_ivy'] == 0 and v['plants_vs_existing_ivy'] == 0 for v in contacts.values()), contacts
print('PASS original ivy geometry/UV/normals/AO preserved, no new intersections; internal gutter absent', flush=True)
report = dict(randstate=dict(count=27, identical=True, values=states['head']), tris=tris, flowers=cards,
              source_sha256=source_hash, protected_functions=True, open_registrations=True, ivy_original_cards=ivy_report, contacts=contacts)
(DET / 'det02-verificacao.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
