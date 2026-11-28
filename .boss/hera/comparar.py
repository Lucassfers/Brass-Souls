"""Blender headless: compare imported FBX data; never writes project assets."""
import bpy, sys, json, pathlib, numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'Assets/Art/Models/Vilarejo'
BEFORE = ASSETS / 'Fonte~/_hera_antes'
AFTER = ASSETS / 'Fonte~/_hera_depois'
NAMES = ['SM_Casa_' + n + s for s in ('', '_Destruida')
         for n in ('Pequena', 'Grande', 'Roda_Dagua')]
ATOL = 1e-5  # metres / UV units; FBX float32 round-trip tolerance

def snapshot(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True)
    result = {}
    for o in sorted(bpy.context.scene.objects, key=lambda o: o.name):
        d = dict(type=o.type, parent=o.parent.name if o.parent else None,
                 transform=[list(row) for row in o.matrix_local],
                 props={k: o[k] for k in o.keys() if k != '_RNA_UI'})
        if o.type == 'MESH':
            me = o.data
            me.calc_loop_triangles()
            d.update(vertices=[list(v.co) for v in me.vertices],
                     normals=[list(n.vector) for n in me.corner_normals],
                     polygons=[list(p.vertices) for p in me.polygons],
                     smooth=[p.use_smooth for p in me.polygons],
                     tris=len(me.loop_triangles),
                     material_faces=[me.materials[p.material_index].name
                                     if me.materials[p.material_index] else None
                                     for p in me.polygons],
                     materials=[m.name if m else None for m in me.materials],
                     uv={uv.name: [list(v.uv) for v in uv.data] for uv in me.uv_layers},
                     bbox=[[min(v.co[i] for v in me.vertices) for i in range(3)],
                           [max(v.co[i] for v in me.vertices) for i in range(3)]])
        result[o.name] = d
        summary = {k: d[k] for k in ('type', 'tris', 'bbox', 'materials') if k in d}
        if 'vertices' in d: summary['vertices'] = len(d['vertices'])
        print('OBJECT', path.parent.name, path.name, o.name, json.dumps(summary), flush=True)
    return result

def compare(a, b, skip_vegetation=False):
    differences = []
    if set(a) != set(b): differences.append('object names: ' + str(set(a) ^ set(b)))
    for name in sorted(set(a) & set(b)):
        if skip_vegetation and name.endswith('_Vegetacao'): continue
        for key in a[name]:
            av, bv = a[name][key], b[name].get(key)
            if key in ('vertices', 'normals', 'transform', 'bbox'):
                aa, bb = np.asarray(av), np.asarray(bv)
                if aa.shape != bb.shape:
                    differences.append(f'{name}.{key}: shape {aa.shape} != {bb.shape}')
                elif not np.allclose(aa, bb, atol=ATOL, rtol=0):
                    differences.append(f'{name}.{key}: max delta {np.max(np.abs(aa-bb)):.9g}')
            elif key == 'uv':
                if set(av) != set(bv): differences.append(f'{name}.uv: layer names differ')
                for layer in set(av) & set(bv):
                    aa, bb = np.asarray(av[layer]), np.asarray(bv[layer])
                    if aa.shape != bb.shape or not np.allclose(aa, bb, atol=ATOL, rtol=0):
                        differences.append(f'{name}.uv.{layer}: coordinates differ')
            elif av != bv:
                differences.append(f'{name}.{key}: differs')
    return differences

mode = sys.argv[sys.argv.index('--') + 1]
report = {'tolerance': ATOL, 'mode': mode, 'houses': {}, 'passed': True}
for name in NAMES:
    old = snapshot(BEFORE / (name + '.fbx'))
    # O projeto ja recebeu hera-01: a referencia de (a) e sempre o FBX do HEAD.
    other = snapshot((ROOT / '.boss/hera/head-fbx' if mode == 'a' else AFTER) / (name + '.fbx'))
    diff = compare(old, other, skip_vegetation=(mode == 'b'))
    vg = name + '_Vegetacao'
    counts = {side: snap.get(vg, {}).get('tris', 0)
              for side, snap in [('before', old), ('other', other)]}
    report['houses'][name] = dict(differences=diff, vegetation_tris=counts)
    report['passed'] &= not diff
    print('RESULT', name, 'PASS' if not diff else 'FAIL', json.dumps(diff), counts, flush=True)
path = ROOT / f'.boss/hera/comparacao-{mode}.json'
path.write_text(json.dumps(report, indent=2), encoding='utf-8')
print('ALL_PASS', report['passed'], flush=True)
if not report['passed']: sys.exit(2)
