"""Executa uma inspeção/render Blender em background, preservando stdout UTF-8."""
from pathlib import Path
import os, subprocess, sys
ROOT=Path(__file__).resolve().parents[2]
script,label,*args=sys.argv[1:]
with (ROOT/'.boss/roda'/f'{label}.log').open('w',encoding='utf-8') as log:
    subprocess.run(['D:/Steam/steamapps/common/Blender/blender.exe','-b','--factory-startup',
                    '--threads','4','--python-exit-code','1','--python',str(ROOT/'.boss/roda'/script),
                    '--',*args],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,
                   env=dict(os.environ,TEMP=str(ROOT/'.boss/roda'),TMP=str(ROOT/'.boss/roda')))
print('OK',label,flush=True)
