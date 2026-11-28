from pathlib import Path
import hashlib, json, shutil, subprocess

ROOT = Path(__file__).resolve().parents[2]
DET = ROOT / '.boss/det'
ART = ROOT / 'Assets/Art/Models/Vilarejo'
BUILD = ART / 'Fonte~/_det_build'
assert shutil.disk_usage(ROOT).free > 5 * 1024**3
assert not BUILD.exists(), 'Do not overwrite another task build'
BUILD.mkdir(parents=True)
current = (ART / 'Fonte~/gerar_vilarejo.py').read_text(encoding='utf-8')
(DET / 'det02_antes.py').write_text(current, encoding='utf-8')
head = subprocess.check_output(['git', 'show', 'HEAD:Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'], cwd=ROOT).decode('utf-8')
head = head.replace('import bpy, bmesh, math, random, os, sys', 'import bpy, bmesh, math, random, os, sys, hashlib', 1)
head = head.replace('    global CUR, SOCK\n', '    global CUR, SOCK\n    print("RANDSTATE", "SM_" + name, hashlib.sha1(repr(random.getstate()).encode()).hexdigest()[:12])\n', 1)
(DET / 'det02_head.py').write_text(head, encoding='utf-8')
names = ['SM_Casa_' + n + s for n in ('Pequena', 'Grande', 'Roda_Dagua') for s in ('', '_Destruida')] + ['SM_Moinho_Vento', 'SM_Floreira']
before = BUILD / 'fbx-antes'
before.mkdir()
for name in names:
    shutil.copy2(ART / (name + '.fbx'), before / (name + '.fbx'))
manifest = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in ART.rglob('*') if p.is_file() and BUILD not in p.parents}
(DET / 'det02_manifesto_antes.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
print('Prepared snapshots and 8 original FBX; free GiB:', shutil.disk_usage(ROOT).free / 1024**3)
