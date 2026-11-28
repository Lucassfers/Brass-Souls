import bpy, json
from pathlib import Path
from collections import defaultdict, Counter

root = Path(__file__).resolve().parents[2]
assets = root / 'Assets/Art/Models/Vilarejo'
build = assets / 'Fonte~/_det_build'
report = {}

def inspect(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    bpy.context.view_layer.update()
    groups = defaultdict(Counter)
    tris = 0
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH':
            continue
        for poly in obj.data.polygons:
            tris += len(poly.vertices) - 2
            mat = obj.data.materials[poly.material_index]
            name = mat.name.split('.')[0] if mat else '<none>'
            for i in poly.vertices:
                p = obj.matrix_world @ obj.data.vertices[i].co
                groups[name][tuple(round(x, 5) for x in p)] += 1
    return groups, tris

for f in sorted(build.rglob('*.fbx')):
    old = assets / f.relative_to(build)
    if not old.exists():
        print('NO CURRENT FILE', f.name, flush=True)
        continue
    a, ta = inspect(old)
    b, tb = inspect(f)
    changed = sorted(k for k in set(a) | set(b) if a[k] != b[k])
    report[f.name] = {'changed_materials': changed, 'tris': [ta, tb]}
    print(f.name, 'changed=', changed, 'tris=', ta, '->', tb, flush=True)
    if changed:
        assert f.stem.endswith('_Destruida') and changed == ['M_Vil_Porta'], (f.name, changed)
        zs = [p[2] for p in b['M_Vil_Porta']]
        print('PORTA z=', min(zs), max(zs), flush=True)
        assert abs(min(zs) + .03) < .01 and max(zs) <= .25
        report[f.name]['door_z'] = [min(zs), max(zs)]

(root / '.boss/props/props-02-verificacao.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('ALL VERIFIED', len(report), flush=True)
