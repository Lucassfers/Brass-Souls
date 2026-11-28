"""(b) HEAD x nova: tudo igual exceto *_Vegetacao e *_Hera; e confere normais/cores da hera."""
import bpy, json, pathlib, numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[2]
HEAD = ROOT / '.boss/hera/head-fbx'
AFTER = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/_hera_depois'
NAMES = ['SM_Casa_' + n + s for s in ('', '_Destruida') for n in ('Pequena', 'Grande', 'Roda_Dagua')]
def snap(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_custom_normals=True)
    out = {}
    for o in bpy.context.scene.objects:
        d = {'parent': o.parent.name if o.parent else None, 'transform': np.array(o.matrix_local)}
        if o.type == 'MESH':
            me = o.data; me.calc_loop_triangles()
            d.update(v=np.array([v.co[:] for v in me.vertices]), nrm=np.array([c.vector[:] for c in me.corner_normals]),
                     polys=[tuple(p.vertices) for p in me.polygons], mats=[m.name if m else None for m in me.materials],
                     tris=len(me.loop_triangles))
            if o.name.endswith('_Hera'):
                fn = np.array([me.polygons[l.polygon_index].normal[:] if False else (0,0,0) for l in []])
                dev = sum(1 for p in me.polygons for li in p.loop_indices if (me.corner_normals[li].vector - p.normal).length > 0.05)
                d['hera'] = dict(cards=len(me.polygons), tris=len(me.loop_triangles), custom_normal_loops=dev, loops=len(me.loops),
                                 colors=[c.name for c in me.color_attributes], uv=[u.name for u in me.uv_layers], mats=d['mats'])
        out[o.name] = d
    return out
ok = True
for name in NAMES:
    a, b = snap(HEAD / (name + '.fbx')), snap(AFTER / (name + '.fbx'))
    diffs = []
    extra = set(b) - set(a)
    if set(a) - set(b) or any(not x.endswith('_Hera') for x in extra): diffs.append('nomes: %s' % (set(a) ^ set(b)))
    for o in set(a) & set(b):
        if o.endswith('_Vegetacao'): continue
        for k, va in a[o].items():
            vb = b[o].get(k)
            if isinstance(va, np.ndarray):
                if va.shape != vb.shape or not np.allclose(va, vb, atol=1e-5): diffs.append(f'{o}.{k}')
            elif va != vb: diffs.append(f'{o}.{k}')
    ok &= not diffs
    veg = name + '_Vegetacao'
    print('RESULT', name, 'PASS' if not diffs else 'FAIL', diffs, 'veg tris', a.get(veg, {}).get('tris'), '->', b.get(veg, {}).get('tris'),
          'hera', json.dumps(b.get(name + '_Hera', {}).get('hera')), flush=True)
print('ALL_PASS', ok)
