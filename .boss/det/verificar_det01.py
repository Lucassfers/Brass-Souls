import bpy, json, re, hashlib, ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DET = ROOT / '.boss/det'
ASSETS = ROOT / 'Assets/Art/Models/Vilarejo'
BUILD = ASSETS / 'Fonte~/_det_build'
names = ['SM_Casa_' + n + s for s in ('', '_Destruida') for n in ('Pequena', 'Grande', 'Roda_Dagua')] + ['SM_Moinho_Vento']
states = {}
for version in ('head', 'antes', 'depois'):
    raw = (DET / (version + '.log')).read_bytes()
    # Windows PowerShell redirection uses UTF-16; support UTF-8 shells as well.
    log = raw.decode('utf-16' if raw.startswith(b'\xff\xfe') else 'utf-8-sig')
    states[version] = re.findall(r'RANDSTATE (\S+) ([a-f0-9]{12})', log)
assert states['head'] and states['head'] == states['antes'] == states['depois'], states
print('RANDSTATE: all', len(states['head']), 'models identical across HEAD / before / after', flush=True)

# Protected functions/registration must remain byte-for-byte equivalent as AST.
old = ast.parse((DET / 'gerar_antes.py').read_text(encoding='utf-8'))
new = ast.parse((ASSETS / 'Fonte~/gerar_vilarejo.py').read_text(encoding='utf-8'))
for name in ('ivy', '_open'):
    a = next(n for n in old.body if isinstance(n, ast.FunctionDef) and n.name == name)
    b = next(n for n in new.body if isinstance(n, ast.FunctionDef) and n.name == name)
    assert ast.dump(a) == ast.dump(b), name
def registrations(tree):
    return [ast.dump(n) for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == '_open']
assert registrations(old) == registrations(new)
def ruin_door(tree):
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'door_at')
    return next(n for n in fn.body if isinstance(n, ast.If) and isinstance(n.test, ast.Name) and n.test.id == 'RUIN')
assert ast.dump(ruin_door(old)) == ast.dump(ruin_door(new)), 'Ruined door branch changed'

tris = {}
for version, folder in (('head', DET / 'head-fbx'), ('depois', BUILD / 'depois')):
    for name in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=str(folder / (name + '.fbx')))
        meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        counts = {}
        for o in meshes:
            o.data.calc_loop_triangles()
            counts[o.name] = len(o.data.loop_triangles)
        tris.setdefault(name, {})[version] = dict(total=sum(counts.values()), meshes=counts)
        print('TRIS', version, name, sum(counts.values()), flush=True)

# Compare actual ivy buffers, including UVs, not just the random state.
# Append only leaf meshes so verification never loads the whole village scene.
ivy = {}
for version in ('antes', 'depois'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(BUILD / version / 'Fonte~/Vilarejo_Steampunk.blend')) as (source, target):
        target.objects = [name for name in source.objects if name.endswith('_Hera')]
    ivy[version] = {}
    for o in target.objects:
        if o.type == 'MESH' and o.name.endswith('_Hera'):
            payload = repr(([(tuple(v.co)) for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons],
                            [tuple(uv.uv) for uv in o.data.uv_layers.active.data]))
            ivy[version][o.name] = hashlib.sha256(payload.encode()).hexdigest()
assert ivy['antes'] == ivy['depois'], 'Ivy geometry/UVs changed'
report = dict(randstate=dict(count=len(states['head']), identical=True, values=states['head']), tris=tris,
              protected_functions=True, open_registrations=True, ivy_identical=ivy['antes'])
(DET / 'verificacao-det01.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('PASS: protected ivy, OPEN registrations, ivy mesh/UV buffers and RNG', flush=True)
