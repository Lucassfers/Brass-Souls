"""Copiar somente os dois FBX após todas as provas, preservar demais assets e limpar OUT."""
from pathlib import Path
import ast, hashlib, json, shutil
ROOT=Path(__file__).resolve().parents[2]
A=ROOT/'Assets/Art/Models/Vilarejo'
D=ROOT/'.boss/roda'
BUILD=A/'Fonte~/_det_build'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
expected=(ROOT/'.boss/det/head-randstate.txt').read_text().splitlines()
for mode in ('head','final'):
    actual=[s for s in (D/(mode+'.log')).read_text(encoding='utf-8').splitlines() if s.startswith('RANDSTATE ')]
    assert actual==expected and len(actual)==27
iteration=[s for s in (D/'iteracao.log').read_text(encoding='utf-8').splitlines() if s.startswith('RANDSTATE ')]
assert iteration==[s for s in expected if s.split()[1] in ('SM_Casa_Roda_Dagua','SM_Casa_Roda_Dagua_Destruida')]
current=(A/'Fonte~/gerar_vilarejo.py').read_text(encoding='utf-8')
assert hashlib.sha256(current.encode()).hexdigest()==(D/'iteracao-fonte.sha256').read_text()
full=(D/'fonte-build-completo.py').read_text(encoding='utf-8')
def functions(code):
    return {n.name:ast.dump(n) for n in ast.parse(code).body if isinstance(n,ast.FunctionDef)}
old,new=functions(full),functions(current)
assert [k for k in old if old[k]!=new[k]]==['build_casa_roda']
for mode in ('blend','fbx'):
    checks=json.loads((D/('folgas-'+mode+'.json')).read_text())
    assert len(checks)==2 and all(not c['roda'] and not c['bomba'] for c in checks.values())
inspection=json.loads((D/'inspecao.json').read_text())
for shot in ('a-face','b-conjunto','c-boca','d-bomba','e-ruina'):
    assert (ROOT/'.boss/renders'/('roda01-'+shot+'.png')).is_file()
before=json.loads((D/'manifesto-antes.json').read_text())
names=['SM_Casa_Roda_Dagua','SM_Casa_Roda_Dagua_Destruida']
for n in names:
    assert sha(A/(n+'.fbx'))==before[n+'.fbx'], 'FBX mudou durante a tarefa'
allowed={'Fonte~\\gerar_vilarejo.py','Fonte~\\gerar_texturas_vaso.py','Materiais\\Pedra_Tanque.png'}
for rel,h in before.items():
    if rel not in allowed:
        assert sha(A/rel)==h, ('Asset não autorizado alterado',rel)
for n in names:
    shutil.copy2(BUILD/'revisado'/(n+'.fbx'),A/(n+'.fbx'))
    assert sha(A/(n+'.fbx'))==sha(BUILD/'revisado'/(n+'.fbx'))
allowed |= {n+'.fbx' for n in names}
after={str(p.relative_to(A)):sha(p) for p in A.rglob('*') if p.is_file() and '_det_build' not in p.parts}
# Limpar somente bytecode criado por esta tarefa (o snapshot registra preexistentes).
for rel in list(after):
    if '__pycache__' in Path(rel).parts and rel not in before:
        (A/rel).unlink(); after.pop(rel)
assert not set(before)-set(after)
changed=[p for p in after if after[p]!=before.get(p)]
assert set(changed)<=allowed,changed
assert all(sha(A/rel)==h for rel,h in before.items() if rel not in allowed)
summary={'randstate':'27/27 iguais ao HEAD e à referência','changed':changed,
         'geometry':inspection,'clearance':checks,'hashes':{n:sha(A/(n+'.fbx')) for n in names}}
(D/'resultado.json').write_text(json.dumps(summary,indent=2))
(D/'randstate-verificado.txt').write_text('\n'.join(expected)+'\n')
# Alvo absoluto e validado antes da exclusão recursiva, inteiramente no OUT autorizado.
resolved=BUILD.resolve()
assert resolved== (ROOT/'Assets/Art/Models/Vilarejo/Fonte~/_det_build').resolve()
assert ROOT.resolve() in resolved.parents
shutil.rmtree(resolved)
print('OK: somente 2 FBX publicados; demais assets preservados; OUT temporário removido')
print('Arquivos alterados:',changed)
