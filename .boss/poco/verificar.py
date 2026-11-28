"""Valida escopo, RANDSTATE, nomes/hierarquia, slots de material e meta."""
from pathlib import Path
import json, re, hashlib, difflib

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / '.boss/poco'
source = (ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py').read_text(encoding='utf8')
before = (D / 'gerador-antes.py').read_text(encoding='utf8')
for marker, side in (('# 5) Poço', 0), ('# 6) Ponte de pedra em arco', 1)):
    assert source.split(marker)[side] == before.split(marker)[side], 'Mudança fora do poço'
(D / 'diff-poco.patch').write_text(''.join(difflib.unified_diff(
    before.splitlines(keepends=True), source.splitlines(keepends=True),
    fromfile='gerador-antes.py', tofile='gerar_vilarejo.py')), encoding='utf8')
pattern = r'RANDSTATE (SM_\w+) ([a-f0-9]{12})'
reference = dict(re.findall(pattern, (ROOT / '.boss/det/head-randstate.txt').read_text()))
raw = (D / 'build.log').read_bytes()
log = raw.decode('utf-16') if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else raw.decode('utf8')
states = re.findall(pattern, log)
expected = list(reference)[:list(reference).index('SM_Poco') + 1]
assert [name for name, state in states] == expected, states
for name, state in states:
    assert state == reference[name], (name, state, reference[name])
    print('RANDSTATE OK', name, state)
(D / 'randstate.txt').write_text('\n'.join('RANDSTATE ' + n + ' ' + s for n, s in states) + '\n')
a, b = [json.loads((D / (v + '-audit.json')).read_text()) for v in ('antes', 'depois')]
def identity(audit):
    return [{k: v for k, v in obj.items() if k != 'tris'} for obj in audit['objects']]
assert identity(a) == identity(b), 'Nomes/hierarquia/slots mudaram'
assert a['materials'] == b['materials'], 'Materiais mudaram'
assert a['protected_geometry'] == b['protected_geometry'], 'Pedras/estrutura/eixo/telhado/musgo/água/manivela mudaram'
meta_hash = hashlib.sha256((ROOT / 'Assets/Art/Models/Vilarejo/SM_Poco.fbx.meta').read_bytes()).hexdigest()
assert meta_hash == '97197c725a43c66cec0ef014de5923c3a10790d363b5077cf55b81d864ead611'
for label, audit in (('ANTES', a), ('DEPOIS', b)):
    print(label, 'objetos:', ', '.join(o['name'] for o in audit['objects']))
    print(label, 'materiais:', ', '.join(audit['materials']))
    print(label, 'tris:', audit['tris'])
print('ESCOPO / RANDSTATE / NOMES / HIERARQUIA / MATERIAIS / META: OK')
print('TRIS', a['tris'], '->', b['tris'])
