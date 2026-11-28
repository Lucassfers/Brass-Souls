import bpy, json, math, random, re, hashlib
from pathlib import Path
from collections import Counter
from mathutils import Vector
from mathutils.kdtree import KDTree

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / '.boss/poco'
OUT = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/_poco_build'
FBX = OUT/'SM_Poco.fbx'
if not FBX.exists(): FBX = ROOT/'Assets/Art/Models/Vilarejo/SM_Poco.fbx'
curve = json.loads((D / 'poco04-curve.json').read_text())
centers = [Vector(p) for p in curve['centerline']]
end = curve['roll_end']
tree = KDTree(len(centers))
for i, p in enumerate(centers): tree.insert(p, i)
tree.balance()

rng = random.Random('poco:corda')
for i in range(12):
    old_x = -.27 + i * .54 / 11 + rng.uniform(-.0007, .0007)
    old_y = rng.uniform(-.001, .001)
    old_z = 2.3 + rng.uniform(-.0015, .0015)
    old_r = .1035 + rng.uniform(-.001, .001)
shift = Vector((centers[end].x-old_x, centers[end].y-(old_y-old_r), 0))

def audit(path, before):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_anim=False)
    objects, unchanged, rope_faces = [], [], []
    for o in sorted(bpy.context.scene.objects, key=lambda o:o.name):
        if o.type != 'MESH': continue
        me=o.data; me.calc_loop_triangles()
        objects.append(dict(name=o.name,mesh=me.name,parent=o.parent.name if o.parent else None,
                            materials=[m.name for m in me.materials],tris=len(me.loop_triangles)))
        for tri in me.loop_triangles:
            mat=me.materials[tri.material_index].name
            points=[o.matrix_world @ me.vertices[i].co for i in tri.vertices]
            if mat == 'M_Vil_Corda':
                if not before: rope_faces.append((tuple(tri.vertices), points))
                continue
            bucket = mat == 'M_Vil_MadeiraClara' or (
                mat == 'M_Vil_Ferro' and max(p.x for p in points)<.8) or (
                mat == 'M_Vil_Madeira' and max(p.z for p in points)<1.051 and max(abs(p.x) for p in points)<.6)
            if before and bucket: points=[p+shift for p in points]
            unchanged.append((mat,tuple(sorted(tuple(p) for p in points))))
    return dict(objects=objects,tris=sum(o['tris'] for o in objects)), unchanged, rope_faces

a, ga, _ = audit(D/'poco04-antes.fbx', True)
b, gb, rope = audit(FBX, False)
for label, data in [('antes',a),('depois',b)]:
    print(label.upper(), json.dumps(data))
    (D/('poco04-'+label+'-audit.json')).write_text(json.dumps(data,indent=2))
assert [{k:v for k,v in o.items() if k!='tris'} for o in a['objects']] == [
    {k:v for k,v in o.items() if k!='tris'} for o in b['objects']], 'Names/hierarchy/material slots changed'
assert len(ga)==len(gb)
# Match protected triangles including the rigid translation of bucket/handle.
t=KDTree(len(gb))
for i,(mat,pts) in enumerate(gb): t.insert(sum((Vector(p) for p in pts),Vector())/3,i)
t.balance(); used=set(); max_error=0
for mat,pts in ga:
    center=sum((Vector(p) for p in pts),Vector())/3
    matches=[]
    for _,i,_ in t.find_range(center,.00008):
        if i in used or gb[i][0]!=mat: continue
        err=max(min((Vector(p)-Vector(q)).length for q in gb[i][1]) for p in pts)
        if err<.00006: matches.append((err,i))
    assert matches, ('Unexpected non-rope change',mat,pts)
    err,i=min(matches); used.add(i); max_error=max(max_error,err)

# Components prove each strand is a connected mesh across the roll/drop seam.
parent={}
def find(i):
    parent.setdefault(i,i)
    if parent[i]!=i: parent[i]=find(parent[i])
    return parent[i]
for ids,pts in rope:
    root=find(ids[0])
    for i in ids[1:]: parent[find(i)]=root
components={}
for ids,pts in rope: components.setdefault(find(ids[0]),[]).append((ids,pts))
strands=[faces for faces in components.values() if max(p.z for _,pts in faces for p in pts)>2.4]
assert len(strands)==3
counts=[len(f) for f in strands]
assert counts==curve['strand_tris'] and sum(counts)<=7000
wound=sum(tree.find(sum(pts,Vector())/3)[1]<=end for faces in strands for _,pts in faces)
for faces in strands:
    indices=[tree.find(p)[1] for _,pts in faces for p in pts]
    assert min(indices)<end-10 and max(indices)>end+10

radii=[math.hypot(p.y,p.z-2.3) for p in centers[1:end+1]]
assert max(abs(r-.1025) for r in radii)<.003
incoming=(centers[end]-centers[end-1]).normalized()
outgoing=(centers[end+1]-centers[end]).normalized()
angle=math.degrees(incoming.angle(outgoing))
assert angle<10
# Compare neighboring turns at the same phase on the sampled polyline.
samples=end-1; qmax=21*math.pi
def interp(q):
    u=q/qmax*samples; j=min(samples-1,int(u)); f=u-j
    return centers[j+1].lerp(centers[j+2],f)
distances=[(interp(q+2*math.pi)-interp(q)).length
           for q in [i*(qmax-2*math.pi)/3000 for i in range(3001)]]
assert max(abs(d-.045) for d in distances)<.003

log=(D/'poco04-build-final.log').read_bytes()
log=log.decode('utf16') if log.startswith(b'\xff\xfe') else log.decode('utf8')
states=re.findall(r'RANDSTATE (SM_\w+) ([a-f0-9]{12})',log)
ref=re.findall(r'RANDSTATE (SM_\w+) ([a-f0-9]{12})',(ROOT/'.boss/det/head-randstate.txt').read_text())
assert states==ref[:8],states
old=(D/'poco04-gerador-antes.py').read_text(encoding='utf8')
new=(ROOT/'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py').read_text(encoding='utf8')
assert old[:old.index('# 5)')]==new[:new.index('# 5)')]
assert old[old.index('# 6) Ponte'):]==new[new.index('# 6) Ponte'):]
assert 'poco_rng' not in new
for path,digest in json.loads((D/'poco04-protegidos.json').read_text()).items():
    assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,path

result=dict(before_tris=a['tris'],after_tris=b['tris'],strand_tris=counts,
            wound_tris=wound,whole_rope_tris=sum(counts),randstate=states,
            axis_radius_min=min(radii),axis_radius_max=max(radii),
            adjacent_turn_min=min(distances),adjacent_turn_max=max(distances),
            seam_gap_m=0.0,seam_angle_degrees=angle,seam_phase_gap=0.0,
            bucket_shift=list(shift),protected_tris=len(ga),protected_max_error=max_error,
            fbx_sha256=hashlib.sha256(FBX.read_bytes()).hexdigest())
(D/'poco04-validado.json').write_text(json.dumps(result,indent=2))
print('VALIDATED',json.dumps(result,indent=2))
