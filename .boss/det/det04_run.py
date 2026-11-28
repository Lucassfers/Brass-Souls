"""Build serially, compare RNG, inspect exported FBX, publish only authorized models."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DET = ROOT / '.boss/det'
ASSETS = ROOT / 'Assets/Art/Models/Vilarejo'
SOURCE = ASSETS / 'Fonte~/gerar_vilarejo.py'
BUILD = ASSETS / 'Fonte~/_det_build'
NAMES = ['SM_Casa_Pequena', 'SM_Casa_Pequena_Destruida',
         'SM_Casa_Grande', 'SM_Casa_Grande_Destruida',
         'SM_Casa_Roda_Dagua', 'SM_Casa_Roda_Dagua_Destruida', 'SM_Moinho_Vento']

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def manifest():
    return {str(p.relative_to(ASSETS)): digest(p) for p in ASSETS.rglob('*')
            if p.is_file() and '_det_build' not in p.parts}

def run(script, args, label):
    with (DET / (label + '.log')).open('w', encoding='utf-8') as log:
        subprocess.run(['D:/Steam/steamapps/common/Blender/blender.exe', '-b',
                        '--factory-startup', '--threads', '2', '--python-exit-code', '1',
                        '--python', str(script), '--', *map(str, args)], cwd=ROOT,
                       stdout=log, stderr=subprocess.STDOUT, check=True,
                       env=dict(os.environ, PYTHONUNBUFFERED='1'))
    print('OK', label, flush=True)

def states(label):
    lines = (DET / (label + '.log')).read_text(encoding='utf-8').splitlines()
    result = [line.strip() for line in lines if line.startswith('RANDSTATE ')]
    assert len(result) == 27, (label, len(result))
    return result

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'prepare':
        assert shutil.disk_usage(ROOT).free > 3 * 1024**3
        assert not BUILD.exists(), 'Existing build directory: preserve and inspect first'
        BUILD.mkdir(parents=True)
        (DET / 'det04-manifest-before.json').write_text(json.dumps(manifest(), indent=2))
        shutil.copy2(SOURCE, DET / 'det04-source-before.py')
        head = subprocess.check_output(['git', 'show', 'HEAD:Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'], cwd=ROOT).decode('utf-8')
        assert 'print("RANDSTATE"' not in head
        head = 'import hashlib\n' + head
        head = head.replace('    global CUR, SOCK', '    global CUR, SOCK\n    print("RANDSTATE", "SM_" + name, hashlib.sha1(repr(random.getstate()).encode()).hexdigest()[:12])')
        (DET / 'det04_head.py').write_text(head, encoding='utf-8')
        print('Prepared; free space:', shutil.disk_usage(ROOT).free)
    elif mode == 'build':
        run(SOURCE, [BUILD], 'det04-build')
    elif mode == 'head':
        run(DET / 'det04_head.py', [BUILD / 'head'], 'det04-head')
        assert states('det04-build') == states('det04-head'), 'RANDSTATE mismatch'
        print('RANDSTATE: 27/27 identical')
    elif mode == 'verify':
        run(DET / 'det04_verify.py', [BUILD], 'det04-verify')
    elif mode == 'publish':
        assert states('det04-build') == states('det04-head')
        result = json.loads((DET / 'det04-verification.json').read_text())
        assert result['passed']
        before = json.loads((DET / 'det04-manifest-before.json').read_text())
        assert all(digest(ASSETS / (n + '.fbx')) == before[n + '.fbx'] for n in NAMES)
        for name in NAMES:
            shutil.copy2(BUILD / (name + '.fbx'), ASSETS / (name + '.fbx'))
            assert digest(ASSETS / (name + '.fbx')) == digest(BUILD / (name + '.fbx'))
        after = manifest()
        changed = [p for p in after if before.get(p) != after[p]]
        allowed = {n + '.fbx' for n in NAMES} | {'Fonte~\\gerar_vilarejo.py'}
        assert set(changed) <= allowed, changed
        assert not set(before) - set(after)
        (DET / 'det04-published.json').write_text(json.dumps({'changed': changed, 'triangles': result['triangles']}, indent=2))
        print('Published only 7 FBX; all other village assets preserved:', changed)
