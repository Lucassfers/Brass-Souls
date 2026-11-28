"""Publish only the seven reviewed FBX, then remove this task's temporary output."""
from pathlib import Path
import hashlib, json, shutil, sys

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'Assets/Art/Models/Vilarejo'
BUILD = ASSETS / 'Fonte~/_det_build'
DET = ROOT / '.boss/det'
report = json.loads((DET / 'verificacao-det01.json').read_text(encoding='utf-8'))
assert report['randstate']['identical'] and report['protected_functions'] and report['open_registrations']
names = list(report['tris'])
assert len(names) == 7
renders = list((ROOT / '.boss/renders').glob('det01-*.png'))
assert len(renders) >= 6
before = json.loads((DET / 'arquivos-retomada.json').read_text(encoding='utf-8'))
allowed = {'Assets/Art/Models/Vilarejo/' + name + '.fbx' for name in names}
allowed.add('Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py')
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
for relative, sha in before.items():
    if relative not in allowed:
        assert digest(ROOT / relative) == sha, 'Unrelated file changed: ' + relative
if '--audit-only' not in sys.argv:
    for name in names:
        shutil.copy2(BUILD / 'depois' / (name + '.fbx'), ASSETS / (name + '.fbx'))
        assert digest(ASSETS / (name + '.fbx')) == digest(BUILD / 'depois' / (name + '.fbx'))

# Validate this exact absolute directory before recursively removing it.
resolved = BUILD.resolve()
assert resolved == (ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/_det_build').resolve()
assert resolved.is_relative_to((ROOT / 'Assets/Art/Models/Vilarejo/Fonte~').resolve())
if '--audit-only' not in sys.argv:
    shutil.rmtree(resolved)
assert not resolved.exists()
after = {p.relative_to(ROOT).as_posix(): digest(p) for p in ASSETS.rglob('*') if p.is_file()}
assert set(after) == set(before), 'Unexpected added/removed file under Vilarejo'
changed = [relative for relative in after if after[relative] != before[relative]]
expected = allowed - {'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'}
assert expected.issubset(changed) and set(changed).issubset(allowed), changed
(DET / 'arquivos-alterados-det01.json').write_text(json.dumps(changed, indent=2), encoding='utf-8')
print('Only the seven FBX published; reviewed source and all other assets/meta preserved; temporary build removed.')
for name, counts in report['tris'].items():
    print(name, counts['head']['total'], '->', counts['depois']['total'])
