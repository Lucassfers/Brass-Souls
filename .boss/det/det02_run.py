from pathlib import Path
import hashlib, os, subprocess, sys

ROOT = Path(__file__).resolve().parents[2]
DET = ROOT / '.boss/det'
BUILD = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/_det_build'
BLENDER = 'D:/Steam/steamapps/common/Blender/blender.exe'

def run(script, args, log):
    command = [BLENDER, '-b', '--factory-startup', '--threads', '2', '--python-exit-code', '1',
               '--python-expr', 'import sys; sys.stdout.reconfigure(line_buffering=True)',
               '--python', str(script), '--', *map(str, args)]
    print('START', log, flush=True)
    with (DET / log).open('w', encoding='utf-8') as stream:
        stream.write('SOURCE_SHA256 ' + hashlib.sha256(Path(script).read_bytes()).hexdigest() + '\n')
        stream.flush()
        subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                       env=dict(os.environ, PYTHONUNBUFFERED='1'), check=True)
    print('DONE', log, flush=True)

if sys.argv[1] == 'baseline':
    for version in ('antes', 'head'):
        run(DET / ('det02_' + version + '.py'), [BUILD / version], 'det02-' + version + '.log')
elif sys.argv[1] == 'after':
    run(ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py', [BUILD / 'depois'], 'det02-depois.log')
elif sys.argv[1] in ('render', 'render-after'):
    for version in (('antes', 'depois') if sys.argv[1] == 'render' else ('depois',)):
        for shot in ('janela', 'roda', 'solta', 'destruida', 'porta', 'calha'):
            run(DET / 'det02_render.py', [version, shot], 'det02-render-' + version + '-' + shot + '.log')
    run(DET / 'det02_render.py', ['combine'], 'det02-combine.log')
elif sys.argv[1] == 'verify':
    run(DET / 'det02_verify.py', [], 'det02-verificacao.log')
