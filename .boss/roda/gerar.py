"""Geração isolada, logs e prova do RNG; sem publicar os FBX."""
from pathlib import Path
import os, subprocess, sys
ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'Assets/Art/Models/Vilarejo/Fonte~/_det_build'
mode=sys.argv[1]
source={'final': ROOT/'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py',
        'depois': ROOT/'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py',
        'antes': ROOT/'.boss/roda/antes-gerar_vilarejo.py',
        'head': ROOT/'.boss/det/roda01-head.py'}[mode]
with (ROOT/f'.boss/roda/{mode}.log').open('w',encoding='utf-8') as log:
    subprocess.run(['D:/Steam/steamapps/common/Blender/blender.exe','-b','--factory-startup',
                    '--threads','4','--python-exit-code','1','--python',str(ROOT/'.boss/roda/entry.py'),
                    '--',str(source),str(BUILD/mode)],
                   cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,
                   env=dict(os.environ,PYTHONUNBUFFERED='1',TEMP=str(ROOT/'.boss/roda'),TMP=str(ROOT/'.boss/roda')))
lines=[l for l in (ROOT/f'.boss/roda/{mode}.log').read_text(encoding='utf-8').splitlines() if l.startswith('RANDSTATE ')]
expected=(ROOT/'.boss/det/head-randstate.txt').read_text().splitlines()
assert len(lines)==27 and lines==expected, [(a,b) for a,b in zip(lines,expected) if a!=b]
print(mode,'RANDSTATE 27/27 OK',flush=True)
