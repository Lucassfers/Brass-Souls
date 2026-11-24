"""Compare pre-change and current A/B mesh payloads without exporting either."""
from pathlib import Path
import hashlib
import json
import bpy

ROOT = Path('D:/Programacao/BrassSouls')
SOURCE = ROOT / 'ArtSource/Trees/build_genshin_tree.py'

def load(path):
    scope = {'__file__': str(SOURCE), '__name__': 'tree_comparison'}
    exec(compile(path.read_text(encoding='utf-8'), str(path), 'exec'), scope)
    return scope

def signature(obj):
    mesh = obj.data
    payload = {
        'vertices': [tuple(v.co) for v in mesh.vertices],
        'faces': [tuple(p.vertices) for p in mesh.polygons],
        'normals': [tuple(n.vector) for n in mesh.corner_normals],
        'uv': [[tuple(v.uv) for v in layer.data] for layer in mesh.uv_layers],
        'colors': [[tuple(v.color) for v in layer.data] for layer in mesh.color_attributes],
        'matrix': [tuple(row) for row in obj.matrix_world],
        'props': dict(obj.items()),
        'smooth': [p.use_smooth for p in mesh.polygons],
        'materials': [m.name for m in mesh.materials],
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()

def build(scope):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    leaf_mat, bark_mat = scope['materials']()
    result = {}
    for key in ('A', 'B'):
        cfg = scope['TREES'][key]
        leaves, _ = scope['build_leaves'](cfg, leaf_mat)
        _, centers, _ = scope['sample_cards'](
            dict(cfg, quads=cfg['trunk_layout_quads']),
            leaf_size=(1.10, 1.60), inward_depth=0., surface_padding=0.)
        trunk = scope['build_trunk'](cfg, centers, bark_mat)
        result[key] = dict(trunk=signature(trunk), leaves=signature(leaves))
    return result

old = load(ROOT / '.boss/tree_c_validation/build_genshin_tree_before.py')
new = load(SOURCE)
assert all(old['TREES'][k] == new['TREES'][k] for k in ('A', 'B'))
before, after = build(old), build(new)
assert before == after, (before, after)
print('AB_EQUIVALENCE ' + json.dumps(after), flush=True)
(ROOT / '.boss/tree_c_validation/ab_equivalence.json').write_text(json.dumps(after, indent=2))
