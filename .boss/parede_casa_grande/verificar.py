"""Blender background: build first, audit bmesh, then optionally export (--export)."""
import bpy, bmesh, hashlib, json, math, os, sys
from collections import defaultdict
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'Assets/Art/Models/Vilarejo')
TARGETS = ('SM_Casa_Grande', 'SM_Casa_Grande_Destruida')
before = '--before' in sys.argv
quick = '--quick' in sys.argv
do_export = '--export' in sys.argv
path = os.path.join(HERE, 'gerar_vilarejo_antes.py') if before else os.path.join(OUT, 'Fonte~/gerar_vilarejo.py')
source = open(path, encoding='utf-8').read()
marker = '# ---------------------------------------------------------------- organizar, salvar e exportar'
build, export = source.split(marker, 1)
sys.argv = [__file__, '--', OUT, '--so', ','.join(TARGETS)] + (['--render', HERE] if do_export else [])
ns = {'__name__': '__main__', '__file__': path}

def cross(a, b):
    return a[0]*b[1] - a[1]*b[0]

def signed_area(poly):
    return sum(cross(poly[i], poly[(i+1)%len(poly)]) for i in range(len(poly))) / 2

def overlap(a, b):
    # SAT on polygons contracted by 10%, so edge neighbours never count.
    def shrink(p):
        c = sum(p, Vector((0, 0))) / len(p)
        return [c + .9*(v-c) for v in p]
    sa, sb = shrink(a), shrink(b)
    for p in (sa, sb):
        for i, v in enumerate(p):
            e = p[(i+1)%len(p)]-v
            axis = Vector((-e.y, e.x))
            ap, bp = [v.dot(axis) for v in sa], [v.dot(axis) for v in sb]
            if min(max(ap), max(bp)) - max(min(ap), min(bp)) <= 1e-8:
                return 0.
    # True intersection area of the original triangles (Sutherland-Hodgman).
    result = list(a)
    if signed_area(b) < 0:
        b = list(reversed(b))
    for i, q in enumerate(b):
        edge = b[(i+1)%len(b)]-q
        old, result = result, []
        if not old:
            return 0.
        for j, p in enumerate(old):
            prev = old[j-1]
            dp, dq = cross(edge, p-q), cross(edge, prev-q)
            if (dp >= -1e-9) != (dq >= -1e-9):
                result.append(prev + (p-prev)*(dq/(dq-dp)))
            if dp >= -1e-9:
                result.append(p)
    return abs(signed_area(result)) if len(result) >= 3 else 0.

def audit(obj):
    bm = bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    bm.normal_update()
    faces, cells, pairs = [], defaultdict(list), set()
    for f in bm.faces:
        if abs(f.normal.z) > .01 or f.calc_area() < 1e-8:
            continue
        pts = [obj.matrix_world @ v.co for v in f.verts]
        normal = (obj.matrix_world.to_3x3() @ f.normal).normalized()
        center = sum(pts, Vector())/3
        bounds = [(min(p[k] for p in pts), max(p[k] for p in pts)) for k in range(3)]
        index = len(faces)
        faces.append((pts, normal, center, bounds, obj.data.materials[f.material_index].name))
        for x in range(math.floor(bounds[0][0]-.005), math.floor(bounds[0][1]+.005)+1):
            for y in range(math.floor(bounds[1][0]-.005), math.floor(bounds[1][1]+.005)+1):
                for z in range(math.floor(bounds[2][0]-.005), math.floor(bounds[2][1]+.005)+1):
                    key = x, y, z
                    for other in cells[key]:
                        pairs.add((other, index))
                    cells[key].append(index)
    total = boundary = 0.
    hits = boundary_hits = 0
    examples = []
    by_material = defaultdict(float)
    for i, j in pairs:
        a, b = faces[i], faces[j]
        if a[1].dot(b[1]) <= .999 or abs(a[1].dot(b[2]-a[2])) >= .005:
            continue
        if any(min(a[3][k][1], b[3][k][1]) < max(a[3][k][0], b[3][k][0])-.005 for k in range(3)):
            continue
        axis = max(range(3), key=lambda k: abs(a[1][k]))
        axes = [k for k in range(3) if k != axis]
        pa, pb = [[Vector((v[axes[0]], v[axes[1]])) for v in f[0]] for f in (a, b)]
        area = overlap(pa, pb) / abs(a[1][axis])
        if area <= 1e-7:
            continue
        total += area; hits += 1
        # Partition wall only: x=-3.25/-3.0, over the wing's footprint/height.
        in_boundary = (axis == 0 and abs(a[1].x) > .999 and
                       all(-3.31 <= f[2].x <= -2.94 for f in (a,b)) and
                       min(a[3][1][1], b[3][1][1]) > -1.9 and
                       max(a[3][1][0], b[3][1][0]) < 3.1 and
                       min(a[3][2][1], b[3][2][1]) > 0 and
                       max(a[3][2][0], b[3][2][0]) < 5.4)
        if in_boundary:
            boundary += area; boundary_hits += 1
            by_material[' / '.join(sorted((a[4],b[4])))] += area
            examples.append({'area':area,'centers':[list(a[2]),list(b[2])],'mats':[a[4],b[4]]})
    bm.free()
    result = dict(total_m2=total, total_pairs=hits, boundary_m2=boundary,
                  boundary_pairs=boundary_hits, boundary_materials=dict(by_material),
                  largest_boundary_pairs=sorted(examples,key=lambda x:-x['area'])[:12])
    print('OVERLAP', obj.name, json.dumps(result), flush=True)
    return result

def fingerprint(obj):
    h = hashlib.sha256()
    for o in [obj] + sorted(obj.children, key=lambda o:o.name):
        h.update(str(tuple(o.matrix_world)).encode())
        if o.type != 'MESH':
            h.update(str(sorted(o.items())).encode()); continue
        h.update(str([m.name if m else None for m in o.data.materials]).encode())
        for seq, attr, width, dtype in ((o.data.vertices,'co',3,'f'),(o.data.loops,'vertex_index',1,'i'),(o.data.polygons,'material_index',1,'i')):
            import array
            values = array.array(dtype, [0])*(len(seq)*width)
            seq.foreach_get(attr, values); h.update(values.tobytes())
        for uv in o.data.uv_layers:
            values = array.array('f', [0])*(len(uv.data)*2)
            uv.data.foreach_get('uv', values); h.update(values.tobytes())
    return h.hexdigest()

if quick:
    build = build.split('for _ruin in (False, True):')[0] + '\nbuild_casa_grande(False)\nbuild_casa_grande(True)\n'
else:
    def remember_main(ruin):
        import pickle
        with open(os.path.join(HERE, 'rng_'+str(ruin)+'.pickle'), 'wb') as f:
            pickle.dump(ns['random'].getstate(), f)
    def audit_main():
        obj = ns['MODELS'][-1]
        result = audit(obj)
        with open(os.path.join(HERE, obj.name+'_parcial.json'), 'w') as f:
            json.dump(result, f, indent=2)
    ns['_remember_main'], ns['_audit_main'] = remember_main, audit_main
    build = build.replace('for _ruin in (False, True):', '''
_original_casa_grande = build_casa_grande
def build_casa_grande(ruin):
    _remember_main(ruin)
    _original_casa_grande(ruin)
    _audit_main()
for _ruin in (False, True):''', 1)
exec(compile(build, path, 'exec'), ns)
if not before:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE,'checkpoint'+('_quick' if quick else '')+'.blend'))
report = {'overlap':{o.name:audit(o) for o in ns['MODELS'] if o.name in TARGETS},
          'fingerprints':{o.name:fingerprint(o) for o in ns['MODELS']}}
label = 'quick' if quick else ('antes' if before else 'depois')
with open(os.path.join(HERE, 'verificacao_'+label+'.json'),'w',encoding='utf-8') as f:
    json.dump(report,f,indent=2)
if not before and not quick:
    original = json.load(open(os.path.join(HERE,'verificacao_antes.json')))
    changed = [n for n, h in report['fingerprints'].items() if n not in TARGETS and h != original['fingerprints'][n]]
    print('OTHER_MODELS_CHANGED', changed, flush=True)
    assert not changed, changed
    assert all(v['boundary_m2'] < 1e-7 for v in report['overlap'].values()), 'Partition still overlaps'
    if '--render' in sys.argv:
        exec(compile(marker+export, path, 'exec'), ns)
