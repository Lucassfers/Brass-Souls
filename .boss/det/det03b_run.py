"""Serial Blender runs, no rendering; verification precedes publication."""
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
BUILD = ASSETS / 'Fonte~/_det_build'
SOURCE = ASSETS / 'Fonte~/gerar_vilarejo.py'
NAMES = ['SM_Casa_Pequena', 'SM_Casa_Pequena_Destruida', 'SM_Casa_Grande',
         'SM_Casa_Grande_Destruida', 'SM_Casa_Roda_Dagua',
         'SM_Casa_Roda_Dagua_Destruida', 'SM_Floreira']

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def manifest():
    return {str(p.relative_to(ASSETS)): digest(p) for p in ASSETS.rglob('*')
            if p.is_file() and '_det_build' not in p.parts}

def run(script, args, label):
    with (DET / (label + '.log')).open('w', encoding='utf-8') as log:
        subprocess.run(['D:/Steam/steamapps/common/Blender/blender.exe', '-b',
                        '--factory-startup', '--threads', '2', '--python-exit-code', '1',
                        '--python', str(script), '--', *map(str, args)],
                       cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True,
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
        # Cleanup was denied by execution policy. Earlier runs used nested folders;
        # this run writes its fresh outputs directly in the authorized build root.
        BUILD.mkdir(parents=True, exist_ok=True)
        (DET / 'det03b-manifest-before.json').write_text(json.dumps(manifest(), indent=2))
        shutil.copy2(SOURCE, DET / 'det03b-source-before.py')
        head = subprocess.check_output(['git', 'show', 'HEAD:Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'], cwd=ROOT).decode('utf-8')
        head = 'import hashlib\n' + head
        assert 'print("RANDSTATE"' not in head
        head = head.replace('    global CUR, SOCK', '    global CUR, SOCK\n    print("RANDSTATE", "SM_" + name, hashlib.sha1(repr(random.getstate()).encode()).hexdigest()[:12])')
        (DET / 'det03b_head.py').write_text(head, encoding='utf-8')
    elif mode == 'build':
        run(SOURCE, [BUILD], 'det03b-build')
    elif mode == 'head':
        run(DET / 'det03b_head.py', [BUILD / 'head'], 'det03b-head')
        assert states('det03b-build') == states('det03b-head'), 'RANDSTATE mismatch'
        print('RANDSTATE: 27/27 identical')
    elif mode == 'verify':
        run(DET / 'det03b_verify.py', [BUILD], 'det03b-verify')
    elif mode == 'publish':
        assert states('det03b-build') == states('det03b-head')
        result = json.loads((DET / 'det03b-verification.json').read_text())
        assert result['passed']
        before = json.loads((DET / 'det03b-manifest-before.json').read_text())
        assert all(digest(ASSETS / (n + '.fbx')) == before[n + '.fbx'] for n in NAMES)
        for name in NAMES:
            shutil.copy2(BUILD / (name + '.fbx'), ASSETS / (name + '.fbx'))
            assert digest(ASSETS / (name + '.fbx')) == digest(BUILD / (name + '.fbx'))
        after = manifest()
        changed = [p for p in after if before.get(p) != after[p]]
        allowed = {n + '.fbx' for n in NAMES} | {'Fonte~\\gerar_vilarejo.py'}
        assert set(changed) <= allowed, changed
        assert not set(before) - set(after)
        (DET / 'det03b-published.json').write_text(json.dumps({'changed': changed, 'sha256': {n: after[n + '.fbx'] for n in NAMES}}, indent=2))
        print('Published exactly 7 FBX; other assets preserved:', changed)
