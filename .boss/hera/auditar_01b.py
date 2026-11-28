"""Blender headless: audit the actual function, including each whole leaf."""
import ast, bpy, pathlib, random, math, json, sys
import numpy as np
from mathutils import Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]
PATH = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'
source_text = PATH.read_text(encoding='utf-8')
tree = ast.parse(source_text)
bpy.ops.wm.read_factory_settings(use_empty=True)
MATS = {n: bpy.data.materials.new(n) for n in ('Tronco', 'Hera', 'Folha', 'Folha2')}
source = bpy.data.meshes.new('SyntyUVStub'); source.uv_layers.new(name='UVMap')
def veg_src(*args): return source, []
for name in ('face_pt', 'ivy'):
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    if name == 'ivy':
        if '--candidate' in sys.argv:
            fn = ast.parse((ROOT / '.boss/hera/nova_ivy_01b.py').read_text(encoding='utf-8')).body[0]
        fn.body.append(ast.parse('capture(locals())').body[0])
        ast.fix_missing_locations(fn)
    exec(compile(ast.Module(body=[fn], type_ignores=[]), '<actual ivy>', 'exec'))

def capture(data):
    global captured
    captured = data

def covered_at(points, data):
    covered = np.zeros(len(points), dtype=bool)
    coords = np.array([[(v-data['base']).dot(data['tangent']),v.z] for v in data['vertices']])
    for indices, material in zip(data['faces'], data['face_mats']):
        if material == 0: continue
        a,b,c = coords[list(indices)]
        select = (~covered) & (points[:,0]>=min(a[0],b[0],c[0])) & (points[:,0]<=max(a[0],b[0],c[0]))
        select &= (points[:,1]>=min(a[1],b[1],c[1])) & (points[:,1]<=max(a[1],b[1],c[1]))
        ix = np.flatnonzero(select)
        if not len(ix): continue
        p = points[ix]
        def cross(v,w): return v[...,0]*w[...,1]-v[...,1]*w[...,0]
        x,y,z = cross(b-a,p-a),cross(c-b,p-b),cross(a-c,p-c)
        covered[ix] |= ((x>=0)&(y>=0)&(z>=0)) | ((x<=0)&(y<=0)&(z<=0))
    return covered

def coverage(data):
    # Sample the actual leaf triangles in wall coordinates, without branch ribbons.
    zs = np.linspace(data['bottom'] + .025, data['top'] - .025, 180)
    fractions = np.linspace(.025, .975, 50)
    points = np.array([(lo + (hi-lo)*f,z) for z in zs
                       for lo,hi in [data['band'](float(z))] for f in fractions])
    covered = covered_at(points, data)
    lower = points[:,1] < data['z0'] + (data['z1']-data['z0'])*2/3
    return dict(lower=float(covered[lower].mean()), upper=float(covered[~lower].mean()))

def bare_branches(data):
    # Trace each ribbon centre in the wall plane at <=5 mm intervals. A leaf
    # anywhere over it interrupts the exposed run; no branch can hide a gap.
    groups, group = [], []
    for face,mat in zip(data['faces'],data['face_mats']):
        if mat==0:
            group.append(face)
        elif group:
            groups.append(group); group=[]
    if group: groups.append(group)
    longest = 0
    for group in groups:
        points, steps = [], []
        for i in range(0,len(group),2):
            indices=sorted(set(group[i]) | set(group[i+1]))
            p,q=[sum((data['vertices'][k] for k in pair),Vector())*.5
                 for pair in (indices[:2],indices[2:])]
            p=np.array([(p-data['base']).dot(data['tangent']),p.z])
            q=np.array([(q-data['base']).dot(data['tangent']),q.z])
            length=float(np.linalg.norm(q-p)); n=max(1,math.ceil(length/.005))
            for k in range(n):
                points.append(p+(q-p)*(k+.5)/n); steps.append(length/n)
        covered=covered_at(np.array(points),data)
        run=0
        for hit,step in zip(covered,steps):
            run=0 if hit else run+step
            longest=max(longest,run)
    return longest

VEG, HOUSE_FP = [], []
SPECS = {
 'Casa_Pequena': (2.5,3,1.2,[('F',2.35,.3,3.2)]),
 'Casa_Grande': (3.25,3.5,1.4,[('F',-1,.2,4.6),('F',-3.1,.2,3.5)]),
 'Casa_Roda_Dagua': (3,3,1.6,[]),
 'Casa_Pequena_Destruida': (2.5,3,1.2,[('F',-2.3,.3,3.2),('B',.8,.3,3),('L',-2.4,.3,2.9)]),
 'Casa_Grande_Destruida': (3.25,3.5,1.4,[('F',-1,.2,4.6),('F',-3.1,.2,2.8),('R',-2.8,.2,4),('B',1,.2,4.4)]),
 'Casa_Roda_Dagua_Destruida': (3,3,1.6,[('F',-2.5,1.7,3.4),('B',0,.3,3.4)]),
}
report = {}
for house,(hw,hd,bh,strips) in SPECS.items():
    HOUSE_FP[:] = [(0,0,hw,hd,bh)]
    result = dict(leaves=0,strips=[],min_wall_distance=None,min_stone_clearance=None)
    for face,u,z0,z1 in strips:
        random.seed(919)
        expected = random.Random(); expected.setstate(random.getstate())
        z=z0
        while z<z1:
            for _ in range(4): expected.random()
            expected.choice('abcd'); expected.choice('abc'); z+=.3
        ivy(face,hw,hd,u,z0,z1)
        assert random.getstate()==expected.getstate(), 'global RNG consumption differs'
        data = captured; me=VEG[-1].data
        assert [m.name for m in me.materials]==['Tronco','Hera','Folha','Folha2']
        assert me.uv_layers.active.name=='UVMap'
        assert not any(p.use_smooth for p in me.polygons)
        assert min(p.normal.dot(data['normal']) for p in me.polygons)>0
        leaf_indices = {i for p in me.polygons if p.material_index for i in p.vertices}
        leaves = [me.vertices[i].co for i in leaf_indices]
        assert len(leaf_indices)==len(data['leaf_records'])*7
        distances=[(v-data['base']).dot(data['normal']) for v in leaves]
        clearance=[d-(.09 if v.z<bh+.05 else 0) for v,d in zip(leaves,distances)]
        assert min(distances)>=.029999 and min(clearance)>=.029999
        for v in leaves:
            a=(v-data['base']).dot(data['tangent']); lo,hi=data['band'](v.z)
            assert lo-1e-6<=a<=hi+1e-6, (house,face,u,a,lo,hi)
            assert z0-.050001<=v.z<=z1+.100001
        upward = min(p.normal.z for p in me.polygons if p.material_index)
        assert upward>0, ('downward leaf face',upward)
        counts = {n:sum(p.material_index==i for p in me.polygons)//6 for i,n in enumerate(('Tronco','Hera','Folha','Folha2')) if i}
        c = dict(face=face,u=u,leaves=len(data['leaf_records']),tris=len(me.polygons),
                 min_wall_distance=min(distances),min_stone_clearance=min(clearance),
                 min_leaf_upward_dot=upward,materials=counts,coverage=coverage(data),
                 max_bare_branch=bare_branches(data))
        assert c['coverage']['lower']>=.85 and c['coverage']['upper']>=.70
        assert c['max_bare_branch']<=.15, ('bare branch >15 cm',house,c)
        if house.startswith('Casa_Grande') and face=='F' and u==-1:
            us=[(v-data['base']).dot(data['tangent']) for v in leaves]
            c['min_abs_u'],c['max_abs_u']=min(map(abs,us)),max(map(abs,us))
            assert c['min_abs_u']>=.70 and c['max_abs_u']<=1.30
        digest=[tuple(v.co) for v in me.vertices]
        ivy(face,hw,hd,u,z0,z1)
        assert digest==[tuple(v.co) for v in VEG[-1].data.vertices], 'not deterministic'
        result['leaves']+=c['leaves']; result['strips'].append(c)
        for key in ('min_wall_distance','min_stone_clearance'):
            result[key]=min(result[key],c[key]) if result[key] is not None else c[key]
        print('STRIP PASS',house,json.dumps(c),flush=True)
    report[house]=result
    print('HOUSE PASS',house,json.dumps(result),flush=True)
(ROOT/'.boss/hera/auditoria-01b.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('AUDIT ALL PASS',flush=True)
