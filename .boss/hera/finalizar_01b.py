"""Copy only the six approved houses after both FBX gates and all renders pass."""
from pathlib import Path
import ast, hashlib, json, shutil, subprocess

ROOT=Path(__file__).resolve().parents[2]
ASSETS=ROOT/'Assets/Art/Models/Vilarejo'
SOURCE=ASSETS/'Fonte~/_hera_depois'
TASK=ROOT/'.boss/hera'
NAMES=['SM_Casa_'+n+s for s in ('','_Destruida') for n in ('Pequena','Grande','Roda_Dagua')]
allowed={'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py',
         *('Assets/Art/Models/Vilarejo/'+n+'.fbx' for n in NAMES)}
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
before={rel.replace('\\','/'):digest for rel,digest in
        json.loads((TASK/'hashes-iniciais-01b.json').read_text()).items()}
for mode in ('a','b'):
    gate=json.loads((TASK/f'comparacao-{mode}.json').read_text())
    assert gate['passed'] and len(gate['houses'])==6
    assert all(not h['differences'] for h in gate['houses'].values())
audit=json.loads((TASK/'auditoria-01b.json').read_text())
assert len(audit)==6
assert 'AUDIT ALL PASS' in (TASK/'auditoria-01b.log').read_text()
assert 'RENDER ALL DONE' in (TASK/'renderizar.log').read_text()
assert 'NIGHT RENDER DONE' in (TASK/'renderizar-noite.log').read_text()
renders=['hera-'+n.removeprefix('SM_').lower().replace('_','-')+'.png' for n in NAMES]
renders+=['hera-geral.png','hera-noite-casa-grande.png']
for name in renders:
    image=ROOT/'.boss/renders'/name
    assert image.is_file() and image.stat().st_size>10000
    assert image.stat().st_mtime>(TASK/'hashes-iniciais-01b.json').stat().st_mtime
for rel,digest in before.items():
    if rel not in allowed:
        assert sha(ROOT/rel)==digest, 'unrelated file changed: '+rel
for name in NAMES:
    source=SOURCE/(name+'.fbx')
    assert source.is_file()
    shutil.copyfile(source,ASSETS/source.name)
    assert sha(source)==sha(ASSETS/source.name)

report=dict(a_passed=True,b_passed=True,houses={},copied_hashes={},renders=renders)
tris=json.loads((TASK/'comparacao-b.json').read_text())['houses']
old_counts=json.loads((TASK/'folhas-hera01.json').read_text())
for name in NAMES:
    data=audit[name.removeprefix('SM_')]
    report['houses'][name]=dict(leaves=data['leaves'],
        hera01_leaves=old_counts[name.removeprefix('SM_')],
        vegetation_tris=tris[name]['vegetation_tris'],
        min_wall_distance=data['min_wall_distance'],min_stone_clearance=data['min_stone_clearance'])
    if name in ('SM_Casa_Grande','SM_Casa_Grande_Destruida'):
        strip=next(s for s in data['strips'] if s['face']=='F' and s['u']==-1)
        report['houses'][name].update(min_abs_u=strip['min_abs_u'],max_abs_u=strip['max_abs_u'])
    report['copied_hashes'][name+'.fbx']=sha(ASSETS/(name+'.fbx'))
    print('FINAL HOUSE',name,json.dumps(report['houses'][name]),flush=True)

# Explicitly verify each absolute deletion target stays within Fonte~.
base=(ASSETS/'Fonte~').resolve()
for folder in ('_hera_antes','_hera_depois'):
    path=(base/folder).resolve()
    assert path.parent==base and path.is_relative_to(ROOT.resolve())
    assert path.name in ('_hera_antes','_hera_depois') and not path.is_symlink()
    print('REMOVE TEMP',str(path),flush=True)
    shutil.rmtree(path)
for rel,digest in before.items():
    if rel not in allowed: assert sha(ROOT/rel)==digest,rel
after={p.relative_to(ROOT).as_posix() for p in ASSETS.rglob('*') if p.is_file()}
assert after==set(before),'unexpected asset files added or removed'
status=subprocess.check_output(['git','status','--porcelain','--','Assets/Art/Models/Vilarejo'],text=True)
lines=status.splitlines()
assert len(lines)==7 and all(line[:3]==' M ' and line[3:] in allowed for line in lines),status
report.update(only_seven_village_files_modified=True,unrelated_hashes_unchanged=True,
              temporary_folders_removed=True,status=status)
(TASK/'verificacao-final-01b.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(status)
print('FINAL ALL PASS',flush=True)
