import ast,bpy,pathlib,random,math,json
from mathutils import Vector
ROOT=pathlib.Path(__file__).resolve().parents[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
MATS={n:bpy.data.materials.new(n) for n in ('Tronco','Hera','Folha','Folha2')}
source=bpy.data.meshes.new('uv_stub'); source.uv_layers.new(name='UVMap')
def veg_src(*args): return source,[]
tree=ast.parse((ROOT/'.boss/hera/gerar_vilarejo-hera01.py').read_text(encoding='utf-8'))
for name in ('face_pt','ivy'):
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
    exec(compile(ast.Module(body=[fn],type_ignores=[]),'<hera01>','exec'))
spec=ast.parse((ROOT/'.boss/hera/auditar_01b.py').read_text(encoding='utf-8'))
exec(compile(ast.Module(body=[next(n for n in spec.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SPECS' for t in n.targets))],type_ignores=[]),'<spec>','exec'))
VEG,HOUSE_FP=[],[]
counts={}
for name,(hw,hd,bh,strips) in SPECS.items():
    HOUSE_FP[:]=[(0,0,hw,hd,bh)]
    count=0
    for face,u,z0,z1 in strips:
        ivy(face,hw,hd,u,z0,z1)
        count+=sum(p.material_index>0 for p in VEG[-1].data.polygons)//6
    counts[name]=count
print('HERA01 LEAVES',counts,flush=True)
(ROOT/'.boss/hera/folhas-hera01.json').write_text(json.dumps(counts,indent=2))
