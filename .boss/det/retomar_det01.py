"""Prepare the interrupted detail build without touching unrelated project assets."""
from pathlib import Path
import ast
import hashlib
import json
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
DET = ROOT / '.boss/det'
ASSETS = ROOT / 'Assets/Art/Models/Vilarejo'
BUILD = ASSETS / 'Fonte~/_det_build'
SOURCE = ASSETS / 'Fonte~/gerar_vilarejo.py'
NAMES = ['SM_Casa_' + n + s for s in ('', '_Destruida')
         for n in ('Pequena', 'Grande', 'Roda_Dagua')] + ['SM_Moinho_Vento']
LOG = '    print("RANDSTATE", "SM_" + name, hashlib.sha1(repr(random.getstate()).encode()).hexdigest()[:12])\n'

assert subprocess.check_output(['git', 'branch', '--show-current'], cwd=ROOT, text=True).strip() == 'feat/otimizacao-de-desempenho'
assert shutil.disk_usage(ROOT).free > 4 * 1024**3
assert (DET / 'gerar_antes.py').exists(), 'Keep the original pre-detail snapshot'
before = ast.parse((DET / 'gerar_antes.py').read_text(encoding='utf-8'))
current = ast.parse(SOURCE.read_text(encoding='utf-8'))
for name in ('ivy', '_open'):
    def function(tree):
        return next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name)
    assert ast.dump(function(before)) == ast.dump(function(current)), name
def registrations(tree):
    return [ast.dump(n) for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == '_open']
assert registrations(before) == registrations(current)

# Manifest excludes the disposable directory and includes every existing .meta.
manifest = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in ASSETS.rglob('*') if p.is_file() and not p.is_relative_to(BUILD)}
(DET / 'arquivos-retomada.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')

# Resolve and verify the exact absolute target before a native recursive delete.
resolved = BUILD.resolve()
assert resolved == (ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/_det_build').resolve()
assert resolved.is_relative_to((ASSETS / 'Fonte~').resolve())
if resolved.exists():
    shutil.rmtree(resolved)
BUILD.mkdir()

head = subprocess.check_output(['git', 'show', 'HEAD:Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'], cwd=ROOT).decode('utf-8')
head = head.replace('import bpy, bmesh, math, random, os, sys', 'import bpy, bmesh, math, random, os, sys, hashlib', 1)
head = head.replace('    global CUR, SOCK\n', '    global CUR, SOCK\n' + LOG, 1)
assert head.count(LOG.strip()) == 1
(DET / 'gerar_head.py').write_text(head, encoding='utf-8')
(DET / 'head-fbx').mkdir(exist_ok=True)
for name in NAMES:
    (DET / 'head-fbx' / (name + '.fbx')).write_bytes(subprocess.check_output(
        ['git', 'show', 'HEAD:Assets/Art/Models/Vilarejo/' + name + '.fbx'], cwd=ROOT))
print('Prepared; protected functions/OPEN unchanged; D: free GiB:', round(shutil.disk_usage(ROOT).free / 1024**3, 1))
