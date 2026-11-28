"""Exercise actual ivy() in isolation: RNG state, outward normals, bounds, UVs."""
import bpy, ast, pathlib, random, math, json
from mathutils import Vector

root = pathlib.Path(__file__).resolve().parents[2]
src = (root / 'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py').read_text(encoding='utf-8')
tree = ast.parse(src)
bpy.ops.wm.read_factory_settings(use_empty=True)
MATS = {n: bpy.data.materials.new(n) for n in ('Tronco', 'Hera', 'Folha', 'Folha2')}
source = bpy.data.meshes.new('source_uv')
source.uv_layers.new(name='UVMap')
def veg_src(*args): return source, []
for name in ('face_pt', 'ivy'):
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    exec(compile(ast.Module(body=[fn], type_ignores=[]), '<actual generator>', 'exec'))
VEG, HOUSE_FP, results = [], [(0, 0, 3.25, 3.5, 1.4)], []
for face in 'FBRL':
    for u in (-3.1, -1.0, 0.8):
        hw, hd, z0, z1 = 3.25, 3.5, 0.2, 4.6
        random.seed(919)
        expected = random.Random(); expected.setstate(random.getstate())
        z = z0
        while z < z1:
            for _ in range(4): expected.random()
            expected.choice('abcd'); expected.choice('abc')
            z += 0.3
        ivy(face, hw, hd, u, z0, z1)
        assert random.getstate() == expected.getstate(), 'global random changed'
        o = VEG[-1]; me = o.data
        n = Vector({'F': (0,-1,0), 'B': (0,1,0), 'R': (1,0,0), 'L': (-1,0,0)}[face])
        assert min(p.normal.dot(n) for p in me.polygons) > 0, 'inward/degenerate face'
        assert not any(p.use_smooth for p in me.polygons)
        assert len(me.uv_layers.active.data) == len(me.loops)
        assert min(v.co.z for v in me.vertices) >= z0 - 0.050001
        assert max(v.co.z for v in me.vertices) <= z1 + 0.100001
        digest = [(tuple(v.co)) for v in me.vertices]
        first_faces = [tuple(p.vertices) for p in me.polygons]
        ivy(face, hw, hd, u, z0, z1)
        assert digest == [tuple(v.co) for v in VEG[-1].data.vertices]
        assert first_faces == [tuple(p.vertices) for p in VEG[-1].data.polygons]
        results.append(dict(face=face, u=u, vertices=len(me.vertices), tris=len(me.polygons),
                            min_outward_dot=min(p.normal.dot(n) for p in me.polygons)))
        print('AUDIT PASS', results[-1], flush=True)
(root / '.boss/hera/auditoria.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
print('AUDIT ALL PASS', flush=True)
