import ast, bpy, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
A=ROOT/'Assets/Art/Models/Vilarejo'
D=ROOT/'.boss/roda'
BUILD=A/('Fonte~/_det_build/'+(sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'revisado'))
names=['SM_Casa_Roda_Dagua','SM_Casa_Roda_Dagua_Destruida']
def inspect(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path),use_anim=False)
    root=next(o for o in bpy.context.scene.objects if not o.parent)
    tris=0; children={}; water={}; pivots={}; preserved={}
    for o in bpy.context.scene.objects:
        if o.type!='MESH': continue
        o.data.calc_loop_triangles(); tris+=len(o.data.loop_triangles)
        children[o.name]=len(o.data.loop_triangles)
        if o.name.endswith(('_Giratorio','_Bomba')):
            pivots[o.name]=list(o.matrix_world.translation-root.matrix_world.translation)
        if o.name.endswith(('_Agua','_AguaTanque')):
            water[o.name]={'vertices':len(o.data.vertices),'faces':len(o.data.polygons),
                           'z':sorted({round((o.matrix_world @ v.co-root.matrix_world.translation).z,4) for v in o.data.vertices}),
                           'materials':[m.name for m in o.data.materials],
                           'uv_layers':len(o.data.uv_layers)}
        if o.name.endswith(('_Hera','_Flores','_FolhasVaso','_Vegetacao')):
            data=([list(v.co) for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons],
                  [[list(v.uv) for v in uv.data] for uv in o.data.uv_layers],
                  [p.material_index for p in o.data.polygons], [m.name for m in o.data.materials])
            preserved[o.name]=hashlib.sha256(repr(data).encode()).hexdigest()
    return {'tris':tris,'meshes':children,'children':sorted(o.name for o in root.children),
            'water':water,'pivots':pivots,'preserved':preserved}
result={}
for n in names:
    before=inspect(D/('antes-'+n+'.fbx'))
    after=inspect(BUILD/(n+'.fbx'))
    assert before['preserved']==after['preserved'],('Folhagem alterada',n)
    assert n+'_AguaTanque' in after['water']
    assert (n+'_Agua' in after['water'])==('Destruida' not in n)
    assert (any('Cascata' in c for c in after['children']))==('Destruida' not in n)
    assert (any('Bica' in c for c in after['children']))==('Destruida' not in n)
    for suffix,pivot in (('_Giratorio',(-4.8,.9,2.4)),('_Bomba',(-3.45,4.07,.70))):
        assert all(abs(a-b)<1e-4 for a,b in zip(after['pivots'][n+suffix],pivot)),after['pivots']
    expected_z=.40 if 'Destruida' in n else .62
    assert after['water'][n+'_AguaTanque']['z']==[expected_z]
    assert all(w['uv_layers'] for w in after['water'].values())
    result[n]={'before':before,'after':after}
    print('TRIS',n,before['tris'],'->',after['tris'],flush=True)
    print('FILHOS',after['children'],flush=True)
old=ast.parse((D/'antes-gerar_vilarejo.py').read_text(encoding='utf-8'))
new=ast.parse((A/'Fonte~/gerar_vilarejo.py').read_text(encoding='utf-8'))
def functions(tree):
    return {n.name:ast.dump(n) for n in tree.body if isinstance(n,ast.FunctionDef)}
old,new=functions(old),functions(new)
changed=[n for n in old if old[n]!=new[n]]
assert set(changed)=={'finish_model','build_casa_roda'},changed
result['changed_functions']=changed
(D/'inspecao.json').write_text(json.dumps(result,indent=2))
print('OK: hera, OPEN e todas as outras funções preservadas; folhagem idêntica nos FBX')
