"""One background Blender process at a time, with UTF-8 logs and checked exits."""
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
DET = ROOT / '.boss/det'
BUILD = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/_det_build'
BLENDER = Path('D:/Steam/steamapps/common/Blender/blender.exe')

def run(script, arguments, logfile):
    command = [str(BLENDER), '-b', '--factory-startup', '--threads', '2', '--python-exit-code', '1',
               '--python-expr', 'import sys; sys.stdout.reconfigure(line_buffering=True)',
               '--python', str(script), '--', *map(str, arguments)]
    print('START', logfile, flush=True)
    with (DET / logfile).open('w', encoding='utf-8') as log:
        subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                       env=dict(os.environ, PYTHONUNBUFFERED='1'), check=True)
    print('DONE', logfile, flush=True)

if sys.argv[1] == 'build':
    for version, script in [('depois', ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py'),
                            ('head', DET / 'gerar_head.py'), ('antes', DET / 'gerar_antes.py')]:
        run(script, [BUILD / version], version + '.log')
elif sys.argv[1] == 'render':
    for version in ('antes', 'depois'):
        for shot in ('frente-casa-grande', 'janela-floreira', 'cantoneira-condutor', 'porta-moinho', 'casa-destruida', 'porta-roda-condutor'):
            run(DET / 'renderizar_det01b.py', [version, shot], 'render-' + version + '-' + shot + '.log')
elif sys.argv[1] == 'verify':
    run(DET / 'verificar_det01.py', [], 'verificacao-det01.log')
    run(DET / 'auditar_geometria_det01.py', [], 'encaixes-det01.log')
elif sys.argv[1] == 'combine':
    run(DET / 'renderizar_det01b.py', ['combine'], 'render-combine.log')
else:
    raise ValueError(sys.argv[1])
