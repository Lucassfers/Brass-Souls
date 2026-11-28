"""Build das duas casas da roda usando as fronteiras RNG comprovadas do HEAD.
Uso pelo blender_task.py: iterar.py iteracao <nome-da-pasta-no-OUT>.
Mantém exatamente o empacotamento/exportação do gerador, sem alterar outros modelos.
"""
import ast, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
A=ROOT/'Assets/Art/Models/Vilarejo'
D=ROOT/'.boss/roda'
out=A/'Fonte~/_det_build'/sys.argv[sys.argv.index('--')+1]
assert out.resolve().is_relative_to((A/'Fonte~/_det_build').resolve())
source=(A/'Fonte~/gerar_vilarejo.py').read_text(encoding='utf-8')
sys.argv=[str(A/'Fonte~/gerar_vilarejo.py'),'--',str(out)]
sys.stdout.reconfigure(line_buffering=True)
ns={'__name__':'__iteration__'}
exec(compile(source.split('for _ruin in (False, True):')[0],'<generator helpers>','exec'),ns)
states=json.loads((D/'estados-rng.json').read_text())
for ruin,key,expected in ((False,'intacta','4c7780920bbc'),(True,'ruina','f52de8fd7f60')):
    record=states[key]
    raw=record['state']; state=(raw[0],tuple(raw[1]),raw[2])
    assert hashlib.sha1(repr(state).encode()).hexdigest()[:12]==record['hash']
    ns['random'].setstate(state)
    ns['build_casa_roda'](ruin)
    actual=hashlib.sha1(repr(ns['random'].getstate()).encode()).hexdigest()[:12]
    assert actual==expected,(key,actual)
export=source.split('# exportar cada modelo na origem')[1].split('# vitrine: lado a lado no .blend')[0]
exec(compile(export,'<generator export>','exec'),ns)
ns['bpy'].ops.wm.save_as_mainfile(filepath=str(out/'Fonte~/Vilarejo_Steampunk.blend'))
(D/'iteracao-fonte.sha256').write_text(hashlib.sha256(source.encode()).hexdigest())
print('OK: dois modelos com RNG exato; exportador original')
