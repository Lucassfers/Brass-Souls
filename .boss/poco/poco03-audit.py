import bpy, json, math, re, hashlib
from pathlib import Path
from collections import Counter
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / '.boss/poco'
STONE = {'M_Vil_Pedra', 'M_Vil_PedraEscura'}

def clip_height(points):
    out = []
    for p,q in zip(points, points[1:]+points[:1]):
        pin, qin = p.z > .60001, q.z > .60001
        if pin: out.append(p)
        if pin != qin:
            out.append(p + (q-p) * ((.60001-p.z)/(q.z-p.z)))
    return out

def minimum_radius(poly):
    pts = [Vector((p.x,p.y)) for p in poly]
    cross = [a.x*b.y-a.y*b.x for a,b in zip(pts,pts[1:]+pts[:1])]
    if min(cross)>=-1e-9 or max(cross)<=1e-9:
        # Origin inside a nondegenerate convex polygon.
        area = abs(sum(cross))
        if area > 1e-10: return 0
    best = float('inf')
    for a,b in zip(pts,pts[1:]+pts[:1]):
        v=b-a
        t=max(0,min(1,-a.dot(v)/v.length_squared)) if v.length_squared>1e-15 else 0
        best=min(best,(a+t*v).length)
    return best

def audit(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_anim=False)
    objects, geom, blockers = [], Counter(), []
    min_stone_radius = float('inf')
    for o in sorted(bpy.context.scene.objects,key=lambda o:o.name):
        if o.type!='MESH': continue
        me=o.data; me.calc_loop_triangles()
        objects.append(dict(name=o.name, mesh=me.name,parent=o.parent.name if o.parent else None,
                            materials=[m.name for m in me.materials],tris=len(me.loop_triangles)))
        for tri in me.loop_triangles:
            material=me.materials[tri.material_index].name
            points=[o.matrix_world @ me.vertices[v].co for v in tri.vertices]
            key=(material,tuple(sorted(tuple(round(c,5) for c in p) for p in points)))
            geom[key]+=1
            if material in STONE:
                poly=clip_height(points)
                if len(poly)>2:
                    radius=minimum_radius(poly)
                    min_stone_radius=min(min_stone_radius,radius)
                    if radius < .84-1e-5: blockers.append(dict(material=material,points=[list(p) for p in points],radius=radius))
    return dict(objects=objects,materials=sorted(m.name for m in bpy.data.materials),
                tris=sum(o['tris'] for o in objects),stone_blockers=blockers,min_stone_radius_above_water=min_stone_radius),geom

a, ga = audit(D/'poco03-antes.fbx')
b, gb = audit(ROOT/'Assets/Art/Models/Vilarejo/Fonte~/_poco_build/SM_Poco.fbx')
for label,data in [('antes',a),('depois',b)]:
    (D/('poco03-'+label+'-audit.json')).write_text(json.dumps(data,indent=2),encoding='utf8')
    print(label,'tris',data['tris'],'blockers',len(data['stone_blockers']),'objects',data['objects'],'materials',data['materials'])
assert [{k:v for k,v in o.items() if k!='tris'} for o in a['objects']]==[{k:v for k,v in o.items() if k!='tris'} for o in b['objects']]
assert a['materials']==b['materials']
assert not b['stone_blockers']
removed, added=ga-gb,gb-ga
print('RAW DELTA REMOVED',Counter({m:sum(c for (mat,p),c in removed.items() if mat==m) for m in a['materials']}))
print('RAW DELTA ADDED',Counter({m:sum(c for (mat,p),c in added.items() if mat==m) for m in a['materials']}))
# The former first object had origin z=.45; the new wall has origin zero.
# FBX float transforms can differ by micrometers. Match that quantization noise.
from mathutils.kdtree import KDTree
keys=list(added)
tree=KDTree(len(keys))
for i,(mat,pts) in enumerate(keys):
    tree.insert(sum((Vector(p) for p in pts),Vector())/3,i)
tree.balance()
for key,count in list(removed.items()):
    mat,pts=key
    center=sum((Vector(p) for p in pts),Vector())/3
    for _,idx,_ in tree.find_range(center,.00005):
        other=keys[idx]
        if not added[other] or other[0]!=mat: continue
        if all(max(abs(x-y) for x,y in zip(p,q))<=.000021 for p,q in zip(pts,other[1])):
            n=min(removed[key],added[other]);removed[key]-=n;added[other]-=n
            if not removed[key]: break
removed=+removed; added=+added
assert all(k[0] in STONE for k in list(removed)+list(added)), 'Changed geometry outside stone'
for (mat,pts),count in removed.items():
    r,zs = (1.1,(0,.9)) if mat=='M_Vil_Pedra' else (.85,(.01,.93))
    assert all(abs(math.hypot(p[0],p[1])-r)<.00003 and min(abs(p[2]-z) for z in zs)<.00003 for p in pts), (mat,pts)
print('ONLY OLD CLOSED CYLINDERS REMOVED',sum(removed.values()),'NEW TUBE TRIANGLES',sum(added.values()))
root=bpy.data.objects['SM_Poco']
normals_checked=Counter()
for tri in root.data.loop_triangles:
    pts=[root.matrix_world @ root.data.vertices[v].co for v in tri.vertices]
    rs=[math.hypot(p.x,p.y) for p in pts]
    material=root.data.materials[tri.material_index].name
    n=(pts[1]-pts[0]).cross(pts[2]-pts[0]).normalized()
    center=sum(pts,Vector())/3
    if material in STONE and max(p.z for p in pts)-min(p.z for p in pts)>.5:
        if all(abs(r-1.1)<1e-5 for r in rs):
            assert n.x*center.x+n.y*center.y>0
            normals_checked['external_out']+=1
        if all(abs(r-.85/math.cos(math.pi/16))<1e-5 for r in rs):
            assert n.x*center.x+n.y*center.y<0
            normals_checked['internal_in']+=1
assert normals_checked=={'external_out':32,'internal_in':32}, normals_checked
print('NORMALS',dict(normals_checked))
print('ALL OTHER GEOMETRY UNCHANGED. No forbidden triangles above water inside r<0.84.')
raw=(D/'poco03-build.log').read_bytes()
log=raw.decode('utf16') if raw.startswith(b'\xff\xfe') else raw.decode('utf8')
pattern=r'RANDSTATE (SM_\w+) ([a-f0-9]{12})'
states=re.findall(pattern,log)
ref=dict(re.findall(pattern,(ROOT/'.boss/det/head-randstate.txt').read_text()))
assert [n for n,s in states]==list(ref)[:list(ref).index('SM_Poco')+1]
assert all(ref[n]==s for n,s in states)
print('RANDSTATE',len(states),'/',len(states),'MATCH',states)
src=(ROOT/'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py').read_text(encoding='utf8')
old=(D/'poco03-gerador-antes.py').read_text(encoding='utf8')
assert src.split('# 5) Poço')[0]==old.split('# 5) Poço')[0]
assert src.split('# 6) Ponte de pedra em arco')[1]==old.split('# 6) Ponte de pedra em arco')[1]
assert hashlib.sha256((ROOT/'Assets/Art/Models/Vilarejo/SM_Poco.fbx.meta').read_bytes()).hexdigest()==(D/'poco03-meta.sha256').read_text()
print('SCOPE / RUIN / META / OBJECTS / HIERARCHY / MATERIAL SLOTS OK')
print('TRIS',a['tris'],'->',b['tris'])
(D/'poco03-validado.json').write_text(json.dumps(dict(
    before_tris=a['tris'],after_tris=b['tris'],randstate=states,
    fbx_sha256=hashlib.sha256((ROOT/'Assets/Art/Models/Vilarejo/Fonte~/_poco_build/SM_Poco.fbx').read_bytes()).hexdigest(),
    min_stone_radius=b['min_stone_radius_above_water'],normals=dict(normals_checked)),indent=2))
