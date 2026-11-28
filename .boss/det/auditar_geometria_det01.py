"""Check added surfaces against the protected ivy leaf surfaces on intact houses."""
from pathlib import Path
import bpy
import json
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/_det_build'

def load(version, name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(BUILD / version / 'Fonte~/Vilarejo_Steampunk.blend')) as (source, target):
        target.objects = [n for n in source.objects if n in (name, name + '_Hera')]
    for obj in target.objects:
        bpy.context.collection.objects.link(obj)
    root = bpy.data.objects[name]
    root.location = (0, 0, 0)
    bpy.context.view_layer.update()
    meshes = {}
    for obj in target.objects:
        obj.data.calc_loop_triangles()
        matrix = root.matrix_world.inverted() @ obj.matrix_world
        meshes['ivy' if obj.name.endswith('_Hera') else 'static'] = [
            [tuple(matrix @ obj.data.vertices[i].co) for i in tri.vertices] for tri in obj.data.loop_triangles]
    return meshes

def key(tri):
    return tuple(sorted(tuple(round(x, 5) for x in v) for v in tri))

def tree(tris):
    return BVHTree.FromPolygons([v for tri in tris for v in tri],
                               [tuple(range(3*i, 3*i+3)) for i in range(len(tris))], all_triangles=True)

report = {}
footprints = {
    'SM_Casa_Pequena': [(0, 0, 2.5, 3, 1.2, 3.4)],
    'SM_Casa_Grande': [(0, 0, 3.25, 3.5, 1.4, 5.2), (-5, 0.6, 2, 2.5, 1.2, 3.2)],
    'SM_Casa_Roda_Dagua': [(0, 0, 3, 3, 1.6, 3.6)],
}
for name in ('SM_Casa_Pequena', 'SM_Casa_Grande', 'SM_Casa_Roda_Dagua'):
    before, after = load('antes', name), load('depois', name)
    existing = {key(tri) for tri in before['static']}
    added = [tri for tri in after['static'] if key(tri) not in existing]
    hits = tree(added).overlap(tree(after['ivy'])) if after.get('ivy') else []
    centers = [tuple(sum(v[i] for v in added[a])/3 for i in range(3)) for a,b in hits]
    def on_corner_plate(p):
        return any(abs(p[0]-(cx+sx*hw)) < 0.15 and abs(p[1]-(cy+sy*hd)) < 0.15 and abs(p[2]-zz) < 0.15
                   for cx,cy,hw,hd,base,top in footprints[name]
                   for sx in (-1,1) for sy in (-1,1) for zz in (base+0.05,top))
    other_contacts = [p for p in centers if not on_corner_plate(p)]
    report[name] = dict(added_triangles=len(added), ivy_card_intersections=len(hits),
                        corner_plate_contacts=sum(on_corner_plate(p) for p in centers),
                        contacts_outside_corner_plates=other_contacts)
    print(name, report[name], flush=True)
(ROOT / '.boss/det/encaixes-det01.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
assert all(not item['contacts_outside_corner_plates'] for item in report.values()), 'Inspect added geometry near ivy'
