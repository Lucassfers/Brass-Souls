from pathlib import Path
import subprocess, hashlib, json

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'
DEST = Path(__file__).resolve().parent
LOG = '    print("RANDSTATE", "SM_" + name, hashlib.sha1(repr(random.getstate()).encode()).hexdigest()[:12])\n'

def instrument(source):
    source = source.replace('import bpy, bmesh, math, random, os, sys', 'import bpy, bmesh, math, random, os, sys, hashlib', 1)
    return source.replace('    global CUR, SOCK\n', '    global CUR, SOCK\n' + LOG, 1)

current = SRC.read_text(encoding='utf-8')
head = subprocess.check_output(['git', 'show', 'HEAD:Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'], cwd=ROOT).decode('utf-8')
(DEST / 'gerar_antes.py').write_text(instrument(current), encoding='utf-8')
(DEST / 'gerar_head.py').write_text(instrument(head), encoding='utf-8')
manifest = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (ROOT / 'Assets/Art/Models/Vilarejo').rglob('*') if p.is_file()}
(DEST / 'arquivos-antes.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
names = ['SM_Casa_' + n + s + '.fbx' for s in ('', '_Destruida') for n in ('Pequena', 'Grande', 'Roda_Dagua')] + ['SM_Moinho_Vento.fbx']
(DEST / 'head-fbx').mkdir(exist_ok=True)
for name in names:
    (DEST / 'head-fbx' / name).write_bytes(subprocess.check_output(['git', 'show', 'HEAD:Assets/Art/Models/Vilarejo/' + name], cwd=ROOT))
print('Prepared HEAD, current snapshot, seven HEAD FBX and hash manifest')
