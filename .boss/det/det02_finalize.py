"""Copia só os oito FBX aprovados, depois de validar provas e arquivos preservados."""
from pathlib import Path
import difflib, hashlib, json, shutil

ROOT = Path(__file__).resolve().parents[2]
DET = ROOT / '.boss/det'
ART = ROOT / 'Assets/Art/Models/Vilarejo'
BUILD = ART / 'Fonte~/_det_build'
report = json.loads((DET / 'det02-verificacao.json').read_text(encoding='utf-8'))
before = json.loads((DET / 'det02_manifesto_antes.json').read_text(encoding='utf-8'))
names = list(report['tris'])
assert len(names) == 8 and report['randstate']['identical']
assert report['source_sha256'] == hashlib.sha256((ART / 'Fonte~/gerar_vilarejo.py').read_bytes()).hexdigest()
allowed = {'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py',
           'Assets/Art/Models/Vilarejo/Fonte~/gerar_flores.py',
           'Assets/Art/Models/Vilarejo/Materiais/Flor_Atlas.png'}
allowed.update('Assets/Art/Models/Vilarejo/' + name + '.fbx' for name in names)

def manifest():
    return {str(p.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in ART.rglob('*') if p.is_file() and BUILD not in p.parents}

before = {p.replace('\\', '/'): v for p, v in before.items()}
current = manifest()
assert all(current.get(p) == v for p, v in before.items() if p not in allowed), 'Protected asset changed'
assert set(current) - set(before) <= allowed, set(current) - set(before) - allowed
for name in names:
    assert hashlib.sha256((ART / (name + '.fbx')).read_bytes()).hexdigest() == before['Assets/Art/Models/Vilarejo/' + name + '.fbx'], 'FBX changed by another task'
    shutil.copy2(BUILD / 'depois' / (name + '.fbx'), ART / (name + '.fbx'))
after = manifest()
changed = sorted(p for p, v in after.items() if before.get(p) != v)
assert set(changed) <= allowed
assert all(after.get(p) == v for p, v in before.items() if p not in allowed)
(DET / 'det02-arquivos-alterados.json').write_text(json.dumps(changed, indent=2), encoding='utf-8')
(DET / 'det02-alteracoes.diff').write_text(''.join(difflib.unified_diff(
    (DET / 'det02_antes.py').read_text(encoding='utf-8').splitlines(True),
    (ART / 'Fonte~/gerar_vilarejo.py').read_text(encoding='utf-8').splitlines(True),
    fromfile='antes-det02', tofile='depois-det02')), encoding='utf-8')
print('COPIED 8 FBX; other FBX, .blend, .meta and materials unchanged')
for name in names:
    t = report['tris'][name]
    print(name + ': ' + str(t['antes']['total']) + ' -> ' + str(t['depois']['total']))
