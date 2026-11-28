from pathlib import Path
import hashlib, json, shutil, subprocess

ROOT = Path(__file__).resolve().parents[2]
A = ROOT / 'Assets/Art/Models/Vilarejo'
D = ROOT / '.boss/roda'
assert shutil.disk_usage(ROOT).free > 3 * 2**30
assert not (A / 'Fonte~/_det_build').exists()
(A / 'Fonte~/_det_build').mkdir()
manifest = {str(p.relative_to(A)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in A.rglob('*') if p.is_file() and '_det_build' not in p.parts}
(D / 'manifesto-antes.json').write_text(json.dumps(manifest, indent=2))
for name in ('gerar_vilarejo.py', 'gerar_texturas_vaso.py'):
    shutil.copy2(A / 'Fonte~' / name, D / ('antes-' + name))
for name in ('SM_Casa_Roda_Dagua', 'SM_Casa_Roda_Dagua_Destruida'):
    shutil.copy2(A / (name + '.fbx'), D / ('antes-' + name + '.fbx'))
head = subprocess.check_output(['git', 'show', 'HEAD:Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'], cwd=ROOT).decode('utf-8')
head = 'import hashlib\n' + head
head = head.replace('    global CUR, SOCK', '    global CUR, SOCK\n    print("RANDSTATE", "SM_" + name, hashlib.sha1(repr(random.getstate()).encode()).hexdigest()[:12])')
(ROOT / '.boss/det/roda01-head.py').write_text(head, encoding='utf-8')
print('Backups e manifesto salvos; D: livre', round(shutil.disk_usage(ROOT).free / 2**30, 1), 'GiB')
