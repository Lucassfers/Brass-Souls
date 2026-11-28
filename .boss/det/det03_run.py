from pathlib import Path
import subprocess, sys, os, shutil, hashlib, json

ROOT = Path(__file__).resolve().parents[2]
DET = ROOT / '.boss/det'
ASSETS = ROOT / 'Assets/Art/Models/Vilarejo'
BUILD = ASSETS / 'Fonte~/_det_build/det03'
SOURCE = ASSETS / 'Fonte~/gerar_vilarejo.py'
BLENDER = 'D:/Steam/steamapps/common/Blender/blender.exe'
NAMES = ['SM_Casa_Pequena', 'SM_Casa_Pequena_Destruida', 'SM_Casa_Grande', 'SM_Casa_Grande_Destruida', 'SM_Casa_Roda_Dagua', 'SM_Casa_Roda_Dagua_Destruida', 'SM_Floreira']

def run(script, args, log):
    print('START', log, flush=True)
    with (DET / log).open('w', encoding='utf-8') as stream:
        subprocess.run([BLENDER, '-b', '--factory-startup', '--threads', '4', '--python-exit-code', '1', '--python', str(script), '--', *map(str, args)], cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, check=True, env=dict(os.environ, PYTHONUNBUFFERED='1'))
    print('DONE', log, flush=True)

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'prepare':
        assert shutil.disk_usage(ROOT).free > 3 * 1024**3
        BUILD.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SOURCE, DET / 'det03_antes.py')
        head = subprocess.check_output(['git', 'show', 'HEAD:Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'], cwd=ROOT).decode('utf-8')
        if 'import hashlib' not in head:
            head = 'import hashlib\n' + head
        if 'print("RANDSTATE"' not in head:
            head = head.replace('    global CUR, SOCK', '    global CUR, SOCK\n    print("RANDSTATE", "SM_" + name, hashlib.sha1(repr(random.getstate()).encode()).hexdigest()[:12])')
        (DET / 'det03_head.py').write_text(head, encoding='utf-8')
        backup = DET / 'det03-before-fbx'
        backup.mkdir(exist_ok=True)
        for name in NAMES:
            shutil.copy2(ASSETS / (name + '.fbx'), backup / (name + '.fbx'))
        hashes = {str(p.relative_to(ASSETS)): hashlib.sha256(p.read_bytes()).hexdigest() for p in ASSETS.rglob('*') if p.is_file() and '_det_build' not in p.parts}
        (DET / 'det03-manifest-before.json').write_text(json.dumps(hashes, indent=2), encoding='utf-8')
    elif mode == 'baseline':
        for version in ('antes', 'head'):
            run(DET / ('det03_' + version + '.py'), [BUILD / version], 'det03-' + version + '.log')
    elif mode == 'after':
        run(SOURCE, [BUILD / 'depois'], 'det03-depois.log')
    elif mode == 'render':
        for version in ('antes', 'depois'):
            for shot in ('solta', 'cima', 'janela', 'cortina'):
                run(DET / 'det03_render.py', [version, shot], 'det03-render-' + version + '-' + shot + '.log')
    elif mode == 'verify':
        run(DET / 'det03_verify.py', [], 'det03-verificacao.log')
