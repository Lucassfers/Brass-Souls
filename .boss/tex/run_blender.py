"""Blender headless, logs e temporários desta tarefa no disco D:."""
from pathlib import Path
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
script, label, *args = sys.argv[1:]
with (ROOT / '.boss/tex' / (label + '.log')).open('w', encoding='utf-8') as log:
    subprocess.run([
        'D:/Steam/steamapps/common/Blender/blender.exe', '-b', '--factory-startup',
        '--threads', '4', '--python-exit-code', '1', '--python', str(ROOT / script),
        '--', *args,
    ], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True,
        env=dict(os.environ, TEMP=str(ROOT / '.boss/tex'), TMP=str(ROOT / '.boss/tex')))
print('OK', label, flush=True)
